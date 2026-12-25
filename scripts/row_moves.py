"""Reviewed moves of ledger rows to the unit their function belongs to (reviewed-row-moves-v1; used by repin.py).

A unit reconstruction takes a function out of one canonical source and puts it into another. The re-pin that
changes those sources names a hash-pinned review in evidence/ under plan["row_moves"]; the ledger rows, the sources
and the source selection then change in one journaled transaction, so that no published state has two providers of a
function, or none. The review holds, and the transaction may change, exactly:

  moves            {row id: {"from_source", "to_source", "from_symbol", "to_symbol"}}. The row keeps its id, module,
                   address, size, flags, status and target bytes. FUNCTION_MATCH and FUNCTION_MATCH_RELOCATED rows
                   move with their proof: source hash and include context are those of the new unit, everything else
                   is verified again. CODEGEN_SIMILAR and RECONSTRUCTED rows move when their function compiles to the
                   same masked bytes and relocations in both units; stages of similar.py restage them afterwards.
                   A RECONSTRUCTED function may also differ from its old compilation when its new unit reproduces
                   the original's complete masked bytes; the row keeps its status until such a stage.
                   "to_flags" (optional) names the new unit's profile when it is the row's profile with exactly one
                   plain macro appended (reviewed-append-define-v1), as /DHERCULES_ENGINE3 of a shared unit.
                   A LINKED_MATCH row moves only together with its module's link plan (link_plans). It may also stay
                   in its unit and take a new name there (from_source == to_source): the same fresh link proves it.
                   So may a CODEGEN_SIMILAR or RECONSTRUCTED row, under the same comparison as a moved one.
                   Refused: retained RAW proofs, and rows whose proof covers their complete old unit
                   (unit_inventory_sha256) unless that unit disappears and the row is its only one: the row then
                   keeps an ordinary strict RAW proof, compiled and compared afresh in the new unit.
  created_sources  {path: sha256}: new canonical units and headers (plan["created_sources"] names the candidates).
  removed_sources  {path: sha256}: canonical files that nothing names any more: no row, no accepted storage owner,
                   no include, no linked module. Their pins in old evidence read the preserved snapshot.
  link_plans       {config/<module>/link_plan.json: sha256}: the companion that replaces the module's reviewed link
                   plan. Only its objects differ: they may gain created sources and lose removed ones; a source in
                   both keeps its flags. Every linked row of the module is proved again: the fresh natural link with
                   the new plan reproduces its complete recorded bytes at its original address (linked_repin.Gate).
                   Accepted rows that pin the old plan as evidence read its snapshot, as in link_plan_revision.py.

plan["companions"] {path: {"before_sha256", "candidate", "candidate_sha256"}} are files under config/, port/, dropin_renderer/ or tests/ that
select providers by source name (config/<module>/sources.json, link_plan.json). They are published and restored
with the ledger; they are never proof inputs.

A different to_symbol is a declared rename of the function at the same address. A reference that the new unit
spells differently is declared where every re-pin declares it, in the plan's binding_review (renames, rebinds,
storage_renames), and is accepted only with an identical record: kind, address, extent, uses.

What the after gate adds to the unchanged strict verification of every accepted row (Moves.verify):
the complete contribution, the ordered relocations and all findings of a moved row equal those before; no row of
the module, whatever its status, still refers to an old name; the old unit no longer defines the function unless
another module's row records it there; and the module's source selection has one provider, the new unit.
"""
import copy
import hashlib
from pathlib import Path
import re
import shutil
import tempfile

from env import ROOT
from evidence_keys import HEX, confined_path, load_json, repository_key

PROFILE = 'reviewed-row-moves-v1'
STRICT = ('FUNCTION_MATCH', 'FUNCTION_MATCH_RELOCATED')
DIAGNOSTIC = ('CODEGEN_SIMILAR', 'RECONSTRUCTED')
SOURCE_SUFFIXES = ('.c', '.cpp', '.h', '.inc')
UNIT_SUFFIXES = ('.c', '.cpp')
COMPANION_ROOTS = ('config', 'port', 'dropin_renderer', 'tests')
SYMBOL = re.compile(r'[_?@$A-Za-z][\w@?$]*')
SELECTIONS = {'HERCULES.EXE': 'pc'}      # config/<directory>/sources.json; other modules use their lower-case stem
PARTIAL = {'HERCULES.EXE'}               # selections that do not list every unit of the module yet
KEYS = ('from_source', 'to_source', 'from_symbol', 'to_symbol')
LINKED = 'LINKED_MATCH'
UNIT_PROOF = ('unit_inventory_sha256', 'unit_inventory_portable_sha256', 'context_sha256')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identifier(symbol):
    """The C identifier inside a COFF name (_name, ?name@@...), as it is spelled in source text."""
    found = re.match(r'[_?@]?\??(\w+)', symbol)
    return found[1] if found else symbol


def module_of(row):
    return Path(row['target']).name.upper()


def canonical(name, roots, exists):
    """The path of one repository file, spelled exactly as it is recorded; no links, no aliases."""
    try:
        path = confined_path(ROOT, name.split('/')) if repository_key(name) == name else None
    except (AttributeError, ValueError):
        path = None
    if path is None or not any(path.is_relative_to((ROOT / root).resolve()) for root in roots):
        raise ValueError('Not a canonical file under %s: %s' % ('/, '.join(roots) + '/', name))
    if exists and (not path.is_file() or path.relative_to(ROOT.resolve()).as_posix() != name):
        raise ValueError('Missing canonical file: ' + name)
    if not exists and (path.exists() or not path.parent.is_dir()):
        raise ValueError('A created file must be absent, in an existing directory: ' + name)
    return path


def candidate_bytes(item):
    path = (ROOT / item['candidate']).resolve()
    if not path.is_relative_to(ROOT / 'work'):
        raise ValueError('Candidates must be local work files')
    data = path.read_bytes()
    if sha(data) != item['candidate_sha256']:
        raise ValueError('Preservation failed: candidate identity ' + item['candidate'])
    return data


def appended_define(before, after):
    """Whether after is the profile before with exactly one new plain macro, the only change repin.py reviews."""
    return (isinstance(after, list) and len(after) == len(before) + 1 and after[:-1] == before and
            isinstance(after[-1], str) and re.fullmatch(r'/D[A-Za-z_][A-Za-z0-9_]*', after[-1]) is not None and
            after[-1] not in before)


def check_plan_revision(before, after, created, removed):
    """A move replaces nothing of a link plan but its list of objects, and that only by whole reviewed sources."""
    if {k: v for k, v in before.items() if k != 'objects'} != {k: v for k, v in after.items() if k != 'objects'}:
        raise ValueError('A move changes only the objects of a link plan')
    old, new = ({o['source']: o for o in plan['objects']} for plan in (before, after))
    if len(new) != len(after['objects']):
        raise ValueError('The new link plan names a source twice')
    if set(new) - set(old) - set(created) or set(old) - set(new) - set(removed):
        raise ValueError('A link plan gains only created and loses only removed sources: %s' % sorted(
            set(new) - set(old) - set(created) | set(old) - set(new) - set(removed)))
    for source in set(old) & set(new):
        if any(old[source].get(k) != new[source].get(k) for k in set(old[source]) | set(new[source])
               if k not in ('first_rva', 'evidence')):
            raise ValueError('A linked object keeps its profile and role: ' + source)


def _hashes(value, label):
    if not isinstance(value, dict) or any(not isinstance(k, str) or not isinstance(v, str) or not HEX.fullmatch(v)
                                          for k, v in value.items()):
        raise ValueError(label + ' must map paths to sha256')
    return value


class AfterTree:
    """src/ as the plan leaves it, in a scratch directory: include closures of units before they are published."""

    def __init__(self, directory, writes, removed):
        self.directory, self.writes, self.removed = directory, writes, removed

    def __enter__(self):
        self.scratch = tempfile.TemporaryDirectory(prefix='row-moves-', dir=self.directory)
        self.root = Path(self.scratch.name).resolve()
        shutil.copytree(ROOT / 'src', self.root / 'src')
        apply_tree(self.root, {path.relative_to(ROOT): data for path, data in self.writes.items()},
                   [path.relative_to(ROOT) for path in self.removed])
        return self

    def __exit__(self, *_):
        self.scratch.cleanup()

    def context(self, source, flags):
        """{evidence key: sha256} of the unit's compile inputs, as match.context_proof records them."""
        import match
        inputs = match.compile_inputs(self.root / source, self.flags(flags), match.DEFAULT_TOOLCHAIN)
        return {p.relative_to(self.root).as_posix() if p.is_relative_to(self.root) else str(p): h
                for p, h in inputs.items()}

    def flags(self, flags):
        """The profile with include directories of this checkout re-pointed at the scratch tree."""
        out, value = [], False
        for flag in flags:
            prefix = '' if value else flag[:2]
            if value or prefix in ('/I', '-I') and len(flag) > 2:
                path = Path(flag[len(prefix):].strip('"'))
                if path.is_absolute() and path.is_relative_to(ROOT):
                    flag = prefix + str(self.root / path.relative_to(ROOT))
            value = flag in ('/I', '-I')
            out.append(flag)
        return out


def apply_tree(root, writes, removed):
    """Write and delete repository-relative files below root."""
    for path, data in writes.items():
        (root / path).write_bytes(data)
    for path in removed:
        (root / path).unlink()


class Moves:
    """One validated review; false when the plan has none, and then every method is a no-op."""

    def __init__(self):
        self.rows, self.review = {}, None
        self.created, self.removed, self.companions = {}, {}, {}   # path -> bytes; companions: path -> (before, after)
        self.guard = {}
        self.diagnostic = {}    # id -> what a masked or reconstructed function compiled to in its old unit
        self.closed = []        # reconstructed rows whose new unit gives the original's masked bytes
        self.names = {}         # target -> {old symbol: new symbol} of the moved rows
        self.contexts = {}
        self.plans = {}         # link plan path -> (before, after)
        self.origins = {}       # linked row id -> its old source

    def __bool__(self):
        return self.review is not None

    # ---- before anything is written

    def place(self, state):
        """Re-point the rows at their new source. Their own symbol follows in rename()."""
        ids = {row['id']: row for row in state['functions']}
        if len(ids) != len(state['functions']):
            raise ValueError('Duplicate ledger row IDs')
        gone = {path.relative_to(ROOT).as_posix() for path in self.removed}
        for row_id, move in self.rows.items():
            row = ids.get(row_id)
            if row is None:
                raise ValueError('Unknown moved row: ' + row_id)
            if row['source'] != move['from_source'] or row['symbol'] != move['from_symbol']:
                raise ValueError('A move names the row as the ledger records it: ' + row_id)
            linked = row['status'] == LINKED and self.link_plan(module_of(row)) in self.plans
            if row['status'] not in STRICT + DIAGNOSTIC and not linked or row.get('prior_raw_proof'):
                raise ValueError('Linked or retained RAW rows do not move here: ' + row_id)
            if move['from_source'] == move['to_source'] and not linked and row['status'] not in DIAGNOSTIC:
                raise ValueError('An accepted row is renamed in its unit by the binding review: ' + row_id)
            if 'unit_inventory_sha256' in row.get('proof', {}) and not (
                    row['status'] == 'FUNCTION_MATCH' and row['source'] in gone and
                    [r['id'] for r in state['functions'] if r['source'] == row['source']] == [row_id]):
                raise ValueError('The proof covers the complete old unit; it cannot move: ' + row_id)
            if move['to_source'] in gone:
                raise ValueError('A row moves into a removed source: ' + row_id)
            if 'to_flags' in move and (linked or not appended_define(row['flags'], move['to_flags'])):
                raise ValueError('A move may only append one plain macro define: ' + row_id)
            peers = [r for r in state['functions'] if r['source'] == move['to_source'] and r['target'] == row['target']
                     and r['id'] not in self.rows]
            if any(r['flags'] != move.get('to_flags', row['flags']) for r in peers):
                raise ValueError('The new unit is compiled with another profile in this module: ' + row_id)
            if move['to_symbol'] != move['from_symbol']:
                names = self.names.setdefault(row['target'], {})
                if names.setdefault(move['from_symbol'], move['to_symbol']) != move['to_symbol']:
                    raise ValueError('One old name moves to two new names: ' + move['from_symbol'])
        profiles = {}
        for row_id, move in self.rows.items():
            key, flags = (move['to_source'], ids[row_id]['target']), move.get('to_flags', ids[row_id]['flags'])
            if profiles.setdefault(key, flags) != flags:
                raise ValueError('One unit has one profile in a module: ' + row_id)
        for row_id, move in self.rows.items():
            row = ids[row_id]
            if row['status'] == LINKED:
                self.origins[row_id] = row['source']
            history = dict(review=self.review['path'], review_sha256=self.review['sha256'], source=row['source'])
            if move['to_symbol'] != move['from_symbol']:
                history['symbol'] = row['symbol']
            if 'unit_inventory_sha256' in row.get('proof', {}):
                history['proof'] = copy.deepcopy(row['proof'])
            if 'to_flags' in move:
                row.setdefault('compiler_profile_history', []).append(dict(
                    review=dict(self.review), before=list(row['flags']), after=list(move['to_flags'])))
                row['flags'] = list(move['to_flags'])
            row.setdefault('source_history', []).append(history)
            row['source'] = move['to_source']
        for row in state['functions']:
            if row['source'] in gone:
                raise ValueError('A removed source is still named by %s: %s' % (row['id'], row['source']))

    @staticmethod
    def link_plan(module):
        return (ROOT / 'config' / SELECTIONS.get(module, Path(module).stem.lower()) / 'link_plan.json').resolve()

    def redirect_plans(self, state, document):
        """Accepted rows that pin a replaced link plan as historical evidence read its preserved bytes."""
        if not self.plans:
            return
        from link_plan_revision import redirect
        from repin import snapshot
        revised = {path.relative_to(ROOT).as_posix(): sha(before) for path, (before, _) in self.plans.items()}
        changes = redirect(state, revised, document)
        for path, (before, _) in self.plans.items():
            snapshot(path.relative_to(ROOT).as_posix(), before)
        for row in state['functions']:
            if row['id'] in changes:
                proof = row['proof']
                proof['reference_snapshots'] = {**proof.get('reference_snapshots', {}), **changes[row['id']]}

    def renew(self, row, hashes):
        """The proof fields of one moved strict row that name its unit."""
        proof = row['proof']
        if 'unit_inventory_sha256' in proof:     # place() admitted it: the unit it covered is gone, history keeps the proof
            for key in UNIT_PROOF:
                proof.pop(key, None)
        proof['source_sha256'] = hashes[row['source']]
        if isinstance(proof.get('context_sha256'), dict):
            proof['context_sha256'] = dict(self.contexts[row['source'], tuple(row['flags'])])

    def closures(self, state, directory, writes):
        """Include contexts of the moved rows' units, and proof that nothing includes a removed file."""
        if not self:
            return
        gone = {path.relative_to(ROOT).as_posix() for path in self.removed}
        with AfterTree(directory, writes, self.removed) as tree:
            for row in state['functions']:
                key = row['source'], tuple(row['flags'])
                if row['id'] in self.rows and key not in self.contexts:
                    self.contexts[key] = tree.context(*key)
        for row in state['functions']:
            context = row.get('proof', {}).get('context_sha256')
            if gone and row['id'] not in self.rows and isinstance(context, dict) and gone & set(context):
                raise ValueError('An accepted row still includes a removed file: ' + row['id'])

    def rename(self, state, renames):
        """Give the moved rows their new symbols; renames (binding_rename.Plan) then compares by the new names."""
        from binding_rename import Split
        for target, names in self.names.items():
            known = renames.callee_names.setdefault(target, {})
            if set(names) & set(known) or set(names.values()) & set(known.values()):
                raise ValueError('A moved definition is also renamed by the binding review: ' + target)
            known.update(names)
        if self:   # verify() looks for callers left behind of every definition this transaction renames
            self.names = {target: dict(names) for target, names in renames.callee_names.items() if names}
        for row in state['functions']:
            move = self.rows.get(row['id'])
            if not move:
                continue
            if move['to_symbol'] != move['from_symbol']:
                renames.definitions[row['id']] = move['to_symbol']
                row['symbol'] = move['to_symbol']
            changes = renames.rows.get(row['id'], {})
            if changes and row.get('link_symbols'):
                document = renames.binding_document(row['proof']['bindings_path'])
                bound = document['functions'][row['id']]['symbols']
                links = {}
                for name, address in row['link_symbols'].items():
                    if isinstance(changes.get(name), Split):
                        raise ValueError('A moved row cannot split its storage in the same step: %s %s' % (row['id'], name))
                    new, delta = changes.get(name, (name, 0))
                    if name in changes and int(address, 16) != bound[new]['rva'] + delta:
                        raise ValueError('A renamed reference has another address: %s %s' % (row['id'], name))
                    if delta:
                        address = hex(bound[new]['rva'])
                    if links.setdefault(new, address) != address:
                        raise ValueError('Two references share one new name: %s %s' % (row['id'], new))
                row['link_symbols'] = links
        for target in {row['target'] for row in state['functions'] if row['id'] in self.rows}:
            taken = {}
            for row in state['functions']:
                if row['target'] == target and taken.setdefault(row['symbol'], row['id']) != row['id'] and (
                        row['id'] in self.rows or taken[row['symbol']] in self.rows):
                    raise ValueError('Two rows of one module name the same symbol: ' + row['symbol'])

    def check_owners(self, state, document_of):
        """No accepted binding may leave its storage owner in a removed source."""
        gone = {path.relative_to(ROOT).as_posix() for path in self.removed}
        if not gone:
            return
        for row in state['functions']:
            path = row.get('proof', {}).get('bindings_path')
            if row['status'] != 'FUNCTION_MATCH_RELOCATED' or not path:
                continue
            for name, record in document_of(path)['functions'][row['id']].get('symbols', {}).items():
                if (record.get('owner') or {}).get('source') in gone:
                    raise ValueError('A removed source still owns accepted storage: %s %s' % (row['id'], name))

    def open_gate(self, gate, state):
        """Admit exactly the reviewed created and removed files into the linked gate's frozen source inventory."""
        if self.plans and not gate.enabled:
            raise ValueError('A link plan revision needs linked rows that prove it')
        if not self or not gate.enabled:
            return
        import linked
        import linked_repin
        modules = sorted({module_of(r) for r in state['functions'] if r['status'] == linked.STATUS})
        if set(self.plans) - {self.link_plan(module) for module in modules}:
            raise ValueError('A link plan revision needs linked rows that prove it')
        for module in modules:
            link_plan, _ = linked.load_plan(module, linked.plan_path(module))
            if self.link_plan(module) in self.plans:    # the revised plan need not name a removed source any more
                kept = [o for o in link_plan['objects'] if (ROOT / o['source']).resolve() not in self.removed]
                link_plan = dict(link_plan, objects=kept)
            closure, _ = linked_repin.include_inputs(link_plan)
            read = {(ROOT / o['source']).resolve() for o in link_plan['objects']} | set(closure)
            before = gate.modules.get(module, {})
            read |= {Path(p) for o, r in zip(before.get('plan', {}).get('objects', []), before.get('dependencies', []))
                     if o in link_plan['objects'] for p in r['compile_inputs']}
            if read & set(self.removed):
                raise ValueError('A removed source is an input of the linked module ' + module)
            if self.link_plan(module) in self.plans:
                gate.revise(module, self.link_plan(module), *self.plans[self.link_plan(module)],
                            created=set(self.created), removed=set(self.removed))
        for path, data in self.created.items():
            gate.repository[path] = gate.inputs[path] = sha(data)
        for path in self.removed:
            for inventory in (gate.repository, gate.inputs, gate.guard):
                inventory.pop(path, None)

    def compile_before(self, old_state):
        """What the masked and reconstructed rows compile to in their old units."""
        for row in old_state['functions']:
            if row['id'] in self.rows and row['status'] in DIAGNOSTIC:
                self.diagnostic[row['id']] = _masked(_object(row['source'], row['flags']), row['symbol'])

    def check_base(self):
        """Nothing this transaction creates, removes or replaces changed since the plan was read."""
        for path, before in [(p, None) for p in self.created] + list(self.removed.items()) + [
                (p, b) for p, (b, _) in self.companions.items()]:
            if (path.read_bytes() if path.exists() else None) != before:
                raise ValueError('Concurrent edit of a moved, removed or companion file: ' + str(path))

    # ---- inside the transaction, after the ordinary strict verification

    def verify(self, state, old_state, original_root):
        if not self:
            return None
        ids = {row['id']: row for row in state['functions']}
        for row_id, before in self.diagnostic.items():
            row = ids[row_id]
            after = _masked(_object(row['source'], row['flags']), row['symbol'])
            if after != before:
                if row['status'] != 'RECONSTRUCTED' or not _masked_equal(row, original_root):
                    raise ValueError('Preservation failed: a moved diagnostic function compiles differently: ' + row_id)
                self.closed.append(row_id)
        self._old_providers(state, old_state)
        self._old_names(state)
        selections = {module: check_selection(module, state, self) for module in
                      sorted({module_of(ids[i]) for i in self.rows})}
        for path, (_, data) in self.companions.items():
            if path.read_bytes() != data:
                raise ValueError('Preservation failed: companion changed during verification: ' + str(path))
        return dict(review=self.review, moves=self.rows,
                    created={p.relative_to(ROOT).as_posix(): sha(d) for p, d in self.created.items()},
                    removed={p.relative_to(ROOT).as_posix(): sha(d) for p, d in self.removed.items()},
                    companions={p.relative_to(ROOT).as_posix(): [None if b is None else sha(b), sha(a)]
                                for p, (b, a) in self.companions.items()}, selections=selections, closed=sorted(self.closed))

    def _old_providers(self, state, old_state):
        """The old unit may keep the function only as the recorded function of another module."""
        profiles = {row['id']: row['flags'] for row in old_state['functions']}
        for row_id, move in self.rows.items():
            if (ROOT / move['from_source']).resolve() in self.removed or move['from_source'] == move['to_source']:
                continue
            if move['from_symbol'] not in _defined(_object(move['from_source'], profiles[row_id])):
                continue
            target = next(r['target'] for r in state['functions'] if r['id'] == row_id)
            if not any(r['source'] == move['from_source'] and r['symbol'] == move['from_symbol'] and
                       r['target'] != target for r in state['functions']):
                raise ValueError('Two providers: the old unit still defines %s: %s' % (move['from_symbol'], row_id))

    def _old_names(self, state):
        """No recorded function of the module, accepted or not, may still refer to an old name."""
        from coff import COFF
        for target, names in self.names.items():
            words = re.compile(rb'\b(?:%s)\b' % b'|'.join(sorted({identifier(n).encode() for n in names})))
            texts, groups = {}, {}
            for row in state['functions']:
                if row['target'] == target:
                    groups.setdefault((row['source'], tuple(row['flags'])), []).append(row)
            for (source, flags), rows in sorted(groups.items()):
                import match
                for path in match.compile_inputs(ROOT / source, list(flags), match.DEFAULT_TOOLCHAIN):
                    if path not in texts:
                        texts[path] = bool(words.search(path.read_bytes()))
                    if texts[path]:
                        break
                else:
                    continue
                coff = COFF(_object(source, list(flags)))
                for row in rows:
                    used = {r['symbol'] for r in coff.function(row['symbol'])['relocations']} & set(names)
                    if used:
                        raise ValueError('A caller still refers to the old name: %s %s' % (row['id'], sorted(used)))


def _object(source, flags):
    import match
    return match.compile_source(ROOT / source, list(flags))[0]


def _defined(obj):
    from coff import COFF
    return {s['name'] for s in COFF(obj).symbols.values() if s['section'] > 0 and s['type'] & 0x20}


def _masked(obj, symbol):
    """Bytes outside relocation fields, the addends in them, and relocation offsets and types.

    Names of references are left to the restage, which checks every implied address.
    """
    from coff import COFF
    section = COFF(obj).function(symbol)
    return dict(size=section['size'], flags=section['flags'], sha256=sha(bytes(section['data'])),
                relocations=[(r['offset'], r['type']) for r in section['relocations']])


def _masked_equal(row, original_root):
    """Whether the function in its new unit equals the original's complete extent outside relocation fields."""
    from masked import masked_compare
    target = (Path(original_root) if original_root else ROOT) / row['target']
    if sha(target.read_bytes()) != row['target_sha256']:
        raise ValueError('Original target changed: ' + row['id'])
    return masked_compare(_object(row['source'], row['flags']), row['symbol'], target,
                          int(row['rva'], 16), row['size'])['masked_equal']


def expected_moved(result, after_object):
    """The before findings of a moved row; an alias receipt counts the functions of the unit it now stands in."""
    from repin import invariant
    expected = copy.deepcopy(invariant(result))
    for check in expected.get('source_alias_checks', {}).values():
        if check.get('functions'):
            check['functions'] = len(_defined(after_object))
    return expected


def selected_units(module, state, config):
    """[(source, flags)] that provide code for one module: the reviewed objects, else its rows and extra units.

    A partial list of reviewed objects is completed by the units of the module's rows.
    """
    units = {(u['source'], tuple(u['flags'])): None for u in config.get('objects', [])}
    if len(units) != len(config.get('objects', [])):
        raise ValueError('The source selection names one object twice: ' + module)
    if units and module not in PARTIAL:
        return list(units)
    units.update(dict.fromkeys((r['source'], tuple(r['flags'])) for r in state['functions'] if module_of(r) == module))
    for unit in config.get('additional_sources', []):
        if isinstance(unit, dict) and (ROOT / unit['source']).suffix in UNIT_SUFFIXES:
            units.setdefault((unit['source'], tuple(unit.get('flags') or ['/O2'])))
    return list(units)


def check_selection(module, state, moves):
    """The module's source selection defines each moved function once, in the unit its row names.

    A selection with explicit objects (ENG3) is projected exactly as eng3_behavioral.py projects it, and every ledger
    row of the module is checked. Another selection is its ledger units and additional sources less the functions it
    omits; there the moved rows are checked, as they are in a partial list of objects (the EXE), whose every entry
    must still exist.
    """
    from eng3_behavioral import project
    path = ROOT / 'config' / SELECTIONS.get(module, Path(module).stem.lower()) / 'sources.json'
    if not path.is_file():
        return None
    config = load_json(path.read_bytes())
    complete = 'objects' in config and module not in PARTIAL
    missing = [u['source'] for u in config.get('objects', []) if not (ROOT / u['source']).is_file()]
    if missing:
        raise ValueError('The source selection of %s names a missing file: %s' % (module, missing[0]))
    if complete:
        link_plan = path.with_name('link_plan.json')
        if link_plan.is_file() and load_json(link_plan.read_bytes())['objects'] != config['objects']:
            raise ValueError('Selection and link plan disagree: ' + module)
    rows = [r for r in state['functions'] if module_of(r) == module and (complete or r['id'] in moves.rows)]
    omissions = {source: {'_' + item['function'] for item in items}
                 for source, items in config.get('omit_functions', {}).items()}
    words = re.compile(r'\b(?:%s)\b' % '|'.join(sorted({identifier(r['symbol']) for r in rows})))
    providers = {}
    with tempfile.TemporaryDirectory(prefix='row-moves-selection-', dir=ROOT / 'work') as scratch:
        for index, (source, flags) in enumerate(selected_units(module, state, config)):
            text = (ROOT / source).read_text(encoding='utf-8')
            if not complete:
                if words.search(text):
                    for name in _defined(_object(source, flags)) - omissions.get(source, set()):
                        if source not in providers.setdefault(name, []):    # one unit in two profiles is one provider
                            providers[name].append(source)
                continue
            projected, compiled, options = project(text, source, config), source, list(flags)
            if projected != text:
                compiled = Path(scratch) / ('%03d_%s' % (index, Path(source).name))
                compiled.write_bytes(projected.encode('utf-8'))
                options.append('/I' + str((ROOT / source).parent))
            for name in _defined(_object(compiled, options)):
                providers.setdefault(name, []).append(source)
    for row in rows:
        found = providers.get(row['symbol'], [])
        if found != [row['source']]:
            raise ValueError('%s: %s must have one provider, %s; the selection has %s' %
                             (module, row['id'], row['source'], found or 'none'))
    return dict(rows=len(rows), config_sha256=sha(path.read_bytes()))


def load(plan):
    """Validate the plan's move declaration against its durable review and the files on disk."""
    moves = Moves()
    declared = {key: plan.get(key) or {} for key in ('created_sources', 'removed_sources', 'companions')}
    if 'row_moves' not in plan:
        if any(declared.values()):
            raise ValueError('Created, removed and companion files need a reviewed row move')
        return moves
    item = plan['row_moves']
    if not isinstance(item, dict) or set(item) != {'path', 'sha256'}:
        raise ValueError('row_moves must name {path, sha256}')
    path = canonical(item['path'], ('evidence',), True)
    raw = path.read_bytes()
    if sha(raw) != item['sha256']:
        raise ValueError('Row move review hash mismatch')
    review = load_json(raw)
    if (not isinstance(review, dict) or review.get('schema') != 1 or review.get('profile') != PROFILE or
            set(review) - {'schema', 'profile', 'reason', 'moves', 'created_sources', 'removed_sources', 'link_plans'} or
            not isinstance(review.get('reason'), str) or not review['reason'].strip() or
            not isinstance(review.get('moves'), dict) or not review['moves']):
        raise ValueError('Invalid row move review')
    for row_id, move in review['moves'].items():
        if (not isinstance(move, dict) or set(move) - {'to_flags'} != set(KEYS) or
                any(not isinstance(move[k], str) for k in KEYS) or
                (move['from_source'], move['from_symbol']) == (move['to_source'], move['to_symbol']) or
                move['from_source'] == move['to_source'] and 'to_flags' in move or not SYMBOL.fullmatch(move['to_symbol'])):
            raise ValueError('Invalid row move: ' + row_id)
        if Path(move['to_source']).suffix not in UNIT_SUFFIXES:
            raise ValueError('Rows move into C or C++ units: ' + row_id)
    moves.review, moves.rows = dict(item), copy.deepcopy(review['moves'])
    moves.guard[path] = raw
    created = _hashes(review.get('created_sources', {}), 'created_sources')
    if created != {n: v.get('candidate_sha256') for n, v in declared['created_sources'].items()}:
        raise ValueError('Created sources differ from their review')
    for name, entry in declared['created_sources'].items():
        target = canonical(name, ('src',), False)
        if target.suffix not in SOURCE_SUFFIXES or name in plan['sources']:
            raise ValueError('Only new canonical C/C++ units and headers are created: ' + name)
        moves.created[target] = candidate_bytes(entry)
    removed = _hashes(review.get('removed_sources', {}), 'removed_sources')
    if removed != declared['removed_sources']:
        raise ValueError('Removed sources differ from their review')
    for name, expected in removed.items():
        target = canonical(name, ('src',), True)
        data = target.read_bytes()
        if target.suffix not in SOURCE_SUFFIXES or name in plan['sources'] or sha(data) != expected:
            raise ValueError('A removed source must be unchanged and not revised by the same plan: ' + name)
        moves.removed[target] = data
    for name, entry in declared['companions'].items():
        before = entry.get('before_sha256')
        target = canonical(name, COMPANION_ROOTS, before is not None)
        data = None if before is None else target.read_bytes()
        if data is not None and sha(data) != before:
            raise ValueError('Preservation failed: companion base ' + name)
        moves.companions[target] = data, candidate_bytes(entry)
    for name, expected in _hashes(review.get('link_plans', {}), 'link_plans').items():
        path = canonical(name, ('config',), True)
        if path != moves.link_plan(path.parent.name) or path not in moves.companions or sha(
                moves.companions[path][1]) != expected:
            raise ValueError('A link plan revision is the reviewed companion of its module: ' + name)
        before, after = moves.companions[path]
        check_plan_revision(load_json(before), load_json(after), declared['created_sources'], removed)
        moves.plans[path] = before, after
    for move in moves.rows.values():
        target = (ROOT / move['to_source']).resolve()
        if target not in moves.created:
            canonical(move['to_source'], ('src',), True)
        canonical(move['from_source'], ('src',), True)
    return moves


def restorable(path):
    """Journal destinations outside src/, evidence/ and the ledger that a move may have written."""
    return any(path.is_relative_to((ROOT / root).resolve()) for root in COMPANION_ROOTS)
