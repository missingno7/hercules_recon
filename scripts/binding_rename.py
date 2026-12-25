"""Reviewed binding renames for accepted rows (reviewed-binding-rename-v1; used by repin.py).

A source re-pin may rename a symbol that accepted rows use. This module derives, from one
hash-pinned review in evidence/, everything that may differ, and nothing else:

  definitions  {row_id: {"before", "after"}}: an accepted RAW/RELOCATED row's own symbol is
               renamed in place in its changed unit (same contribution, new name).
  bindings     {row_id: {"bindings_path", "bindings_sha256", ...}}: an accepted
               RELOCATED caller in a changed unit names a symbol differently.
      renames  {old: new}: the record is identical; only its key changes (function, import or
               file-backed data records, and local code/table records between compiler labels
               $L<digits>). A label is scoped to its row, a
               permutation within one row is allowed. The table declaration that names the label
               (tables[].symbol) follows the rename, and so do byte-table receipts in the gate's
               findings; a label named anywhere else in its binding is refused.
               The record of a file-data owner (file-data-owner-v1) also names its owner object: owner.symbol
               follows the key and nothing else changes, so address, extent, payload hash, owner source and
               flags, native anchor and uses stay. The owner unit must be a changed source; it is compiled fresh
               before and after, and the two complete objects may differ in the reviewed names only. Every
               accepted record of the module that names the cell must be renamed by the same review, always from
               the same owner, and afterwards the cell has one name and the name one cell.
      rebinds  {old: {"symbol": new, "from": {"row", "bindings_path", "bindings_sha256"}}}: the
               new record is the accepted owner record of `from.row` verbatim (without its
               references); the caller's uses keep offset and type, and each addend is re-expressed
               so that rva + addend, the native destination, is unchanged and inside the owner.
      storage_renames
               {old: {"symbol": new, "owner_source": source, "owner_flags": optional flags}}: rename
               a same-name bss owner and its uses throughout one module. Only the key and owner name
               move, plus the source and optionally the flags when moving to another unit. A move to
               another unit may keep the name (new == old). Both
               complete objects must pass the parent's storage profile and have equal COFF identities.
               The descendant pins the verified new owner's compile inputs. Member owners cannot use
               this form. A record that names the cell through a source_alias needs "drop_alias": true:
               caller and owner then share the one new name and the alias proof ends, because the fresh
               caller refers to the owner directly. Address, extent, uses and native anchor stay, and the
               owner object behind both names must keep its identity. An optional section_member declaration (offset, section_size
               and ordered offsets) transitions COMMON to zero-section-member-v1. The old exact
               COMMON and the new strong .bss object's exact CodeView type independently prove
               the same size. The inverse fixes the RVA, extent, uses and native evidence, and
               the after gate rechecks both the new object and the original native anchor.
               An existing section member can be renamed while preserving its COFF identity.
               A unit reconstruction (scripts/row_moves.py) collects cells of several provider files in the .bss
               of one unit: the same declaration also takes a zero-section-v1 or zero-section-member-v1 owner to
               its place in the new layout, or to its new place in a provider that lost other cells. Both layouts
               are then proved complete, each by its own profile. The new owner unit may be one the plan creates.
               No transition back to COMMON is permitted.
               A rooted callback proof (indirect_calls, rooted-callback-v1) that starts at the cell names
               it as its root; the root follows the rename, and so does the finding the gate reports.
      storage_splits
               {old: [{"symbol": new, "offset": n, "size": n, "owner_source": source,
               "owner_flags": optional flags, "identity": native anchor}, ...]}: one COMMON owner turns out
               to be several separate variables. The cells are ascending, disjoint and inside the old
               extent; every use of the row lies inside exactly one of its cells and keeps its offset, type
               and native destination (addend minus the cell offset), and every cell is used. A cell needs
               its own native anchor: an instruction outside the caller whose operand is that cell. All
               accepted users of the old owner in the module must be split by the same review, with one
               owner, offset and size per cell. Each new owner is compiled fresh and must be one complete COMMON
               object of exactly the cell size; the after gate verifies every new record and anchor like
               any other binding. Nothing else of the row changes.

  owner_revisions
               {source: {"before", "after", "rows": {row_id: {"bindings_path", "bindings_sha256"}}}}: a
               canonical src/ C/C++ loader-zero (bss) or file-data owner source, or a canonical src/ header in
               the include closure of such an owner, is revised. Its pin in the rows' binding documents moves
               from `before` to `after`, in the derived descendant manifests only; the rows' own binding
               records stay verbatim. Every accepted RELOCATED row whose binding has an owner record in that
               source (for a header: an owner record whose source, compiled with its own flags, has the header
               in its literal include closure, as match.compile_inputs computes it) must be listed. The owner
               records are not rewritten: the after gate recompiles the new owner source and re-verifies names,
               sizes and capacities. A header may also be in the context of accepted caller rows that are not
               listed; repin handles those through their context pins and snapshots, exactly as without a review.
      caller_rows
               [row_id, ...], only for a C/C++ unit: the unit is also the source of accepted rows. Without this
               declaration such a unit is refused. It must name exactly the accepted rows (match.accepted_rows:
               RAW, retained RAW proofs and RELOCATED) whose ledger source is the unit. Their source and context pins stay with repin's ordinary source
               path; only the listed owner users' manifest pins move here, so each pin has one writer. A caller
               row that uses the unit as its own owner must also be listed in `rows` (completeness, below); a
               caller row that does not keeps its manifest and reads the old pin through its snapshot.
      context_additions
               {header: sha256}, optional: the revised owner's literal include closure gains exactly these
               canonical src/ or pinned SDK headers (the closure of a new #include). They must exist now with the
               declared hashes, agree exactly with the re-pin plan's context_additions of the source, and are
               added as pins to the listed rows' descendant manifests only (a parent pin of the same header must
               already carry the same hash). The re-pin after gate requires every owner context to be exactly the
               before context with the changed sources' new hashes plus these headers, and every owner symbol's
               complete COFF identity to be unchanged; match.py then re-verifies every pin as usual.

Each reviewed parent manifest gets one immutable descendant evidence/rename_<parent>_<review>.json
holding the derived bindings; the parent and the review are pinned in its evidence_files and the
parent stays as provenance. Every derived binding is checked against its parent by undoing exactly
the reviewed changes. The re-pin after gate then re-verifies every accepted row strictly.
"""
import copy
import hashlib
import json
import re

from env import ROOT
from evidence_keys import canonical_keys, confined_path, equivalent_keys, external_parts, load_json, repository_key

PROFILE = 'reviewed-binding-rename-v1'
IDENTIFIER = re.compile(r'[_?@$A-Za-z][\w@?$]*')
ACCEPTED = ('FUNCTION_MATCH', 'FUNCTION_MATCH_RELOCATED')
RELOCATED = 'FUNCTION_MATCH_RELOCATED'
RENAMEABLE_KINDS = ('function', 'import', 'data')
LABEL = re.compile(r'\$L\d+')  # VC5 compiler-local label; 'local' records are renamed between these only
STORAGE_KINDS = ('bss', 'data')
OWNER_INCLUDE_SUFFIXES = ('.h', '.inc')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reference_digest(value):
    return digest(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


class Split(tuple):
    """The reviewed cells of one former owner in one row: ((symbol, offset, size), ...)."""

    def at(self, addend):
        for name, start, size in self:
            if start <= addend < start + size:
                return name, -start
        raise ValueError('A use lies outside every reviewed cell of its split owner: %d' % addend)


def moved(change, addend):
    """(new name, addend delta) of one use under one reviewed change"""
    return change.at(addend) if isinstance(change, Split) else change


def new_names(change):
    return [name for name, _, _ in change] if isinstance(change, Split) else [change[0]]


def reexpressed(changes):
    """Do these changes alter an addend field of the contribution?"""
    return any(any(start for _, start, _ in c) if isinstance(c, Split) else c[1] for c in changes.values())


class Plan:
    """Validated outcome: per-row record maps, row symbol renames and descendant manifests."""

    def __init__(self):
        self.definitions = {}  # row id -> new own symbol
        self.callee_names = {}  # target -> {old definition name: new}
        self.rows = {}  # row id -> {old name: (new name, addend delta)}
        self.manifests = {}  # parent path -> (new path, document)
        self.parents = {}  # row id -> (parent path, parent sha256)
        self.owner_rows = {}  # row id -> revised owner sources its binding pins
        self.owner_pins = {}  # parent path -> {source: (before, after)}
        self.caller_rows = {}  # revised owner unit -> reviewed accepted rows whose source it is
        self.rebind_pins = {}  # parent path -> {name: sha256} added from rebound owners' manifests
        self.context_pins = {}  # parent path -> {header: sha256} added by reviewed owner context additions
        self.context_additions = {}  # revised owner source -> {header: sha256}
        self.storage_renames = {}  # row -> old -> (new, old/new identity, old/new compile context)
        self.storage_splits = {}  # row -> old -> (old identity, old context, {new: (identity, context)})
        self.storage_pins = {}  # parent -> {key: (parent hash or None, new hash)}
        self.review = None

    def __bool__(self):
        return bool(self.definitions or self.rows)

    def owner_revisions(self):
        """Receipt form: {source: {before, after, rows}} of the revised owner pins."""
        result = {}
        for row_id, sources in sorted(self.owner_rows.items()):
            for source in sources:
                pin = next(p[source] for p in self.owner_pins.values() if source in p)
                entry = result.setdefault(source, dict(before=pin[0], after=pin[1], rows=[]))
                entry['rows'].append(row_id)
        for source, rows in self.caller_rows.items():
            result[source]['caller_rows'] = list(rows)
        for source, additions in self.context_additions.items():
            result[source]['context_additions'] = dict(additions)
        return result

    def binding_path(self, row_id, current):
        parent = self.parents.get(row_id)
        return self.manifests[parent[0]][0] if parent else current

    def binding_document(self, path):
        for new_path, document in self.manifests.values():
            if new_path == path:
                return document
        return None


def _identifier(value):
    return isinstance(value, str) and IDENTIFIER.fullmatch(value) is not None


def _is_label(value):
    return isinstance(value, str) and LABEL.fullmatch(value) is not None


def _mentions(value, name):
    if isinstance(value, str):
        return value == name
    if isinstance(value, dict):
        return any(key == name or _mentions(item, name) for key, item in value.items())
    if isinstance(value, list):
        return any(_mentions(item, name) for item in value)
    return False


def _check_label_rename(binding, old, new, record):
    """A local record may change its key between compiler labels and nothing else.

    VC5 numbers a unit's labels after the whole unit, so adding functions renumbers the jump-table
    and case labels of unrelated accepted rows. The record (kind, role, rva, size, evidence, uses)
    is copied verbatim by the caller; here the names and every other mention are checked.
    """
    if not (_is_label(old) and _is_label(new)):
        raise ValueError('Local records are renamed between compiler labels ($L<digits>) only: %s -> %s' % (old, new))
    if record.get('role') not in ('code', 'table'):
        raise ValueError('Only code and table label records are renamed: ' + old)
    # A table declaration may name its label in exactly one place, tables[].symbol; that field follows the
    # reviewed rename (see _rename_table_labels). Any other mention (another record, an evidence string,
    # coff_identity, another field of a table) is still refused.
    rest = {key: value for key, value in binding.items() if key not in ('symbols', 'tables')}
    tables = [{k: v for k, v in table.items() if not (k == 'symbol' and v == old)} if isinstance(table, dict) else table
              for table in binding.get('tables', [])]
    others = [value for name, value in binding.get('symbols', {}).items() if name != old]
    if _mentions(rest, old) or _mentions(tables, old) or _mentions(others, old) or _mentions(record, old):
        raise ValueError('A renamed label is also referenced by name elsewhere in its binding: ' + old)


def _rename_table_labels(tables, labels):
    """tables[].symbol follows the reviewed label renames simultaneously; the result must stay unique
    and may not take a name that an unrenamed declaration still holds."""
    if not labels:
        return tables
    renamed = copy.deepcopy(tables)
    kept = {t.get('symbol') for t in tables if isinstance(t, dict) and t.get('symbol') not in labels}
    for table in renamed:
        if isinstance(table, dict) and table.get('symbol') in labels:
            new = labels[table['symbol']]
            if new in kept:
                raise ValueError('A renamed label collides with another table declaration: ' + new)
            table['symbol'] = new
    names = [t.get('symbol') for t in renamed if isinstance(t, dict) and 'symbol' in t]
    if len(names) != len(set(names)):
        raise ValueError('Table declarations would name one label twice')
    return renamed


def _rooted(call):
    return isinstance(call, dict) and call.get('kind') == 'rooted-callback-v1'


def _rename_roots(calls, names):
    """The roots of rooted callback proofs follow a renamed cell; nothing else of a record changes."""
    return [dict(call, root=names.get(call['root'], call['root'])) if _rooted(call) else call for call in calls]


def _accepted_binding(row, documents, path, sha):
    if row is None or row['status'] != RELOCATED or row.get('prior_raw_proof'):
        raise ValueError('Binding renames apply to accepted RELOCATED rows only')
    if row['proof'].get('bindings_path') != path or path not in documents:
        raise ValueError('Review names a different current binding manifest for ' + row['id'])
    raw, document = documents[path]
    if digest(raw) != sha:
        raise ValueError('Reviewed parent manifest changed: ' + path)
    binding = document['functions'][row['id']]
    if reference_digest(binding) != row['proof'].get('bindings_sha256'):
        raise ValueError('Accepted binding differs from its proof: ' + row['id'])
    return binding


def _rebound_record(old, template, row, name):
    """The owner template with the caller's uses re-expressed at the same destinations."""
    if old.get('kind') not in STORAGE_KINDS or template.get('kind') != old.get('kind'):
        raise ValueError('Rebinds re-express storage references of one kind only: ' + name)
    for key in ('rva', 'size'):
        if type(old.get(key)) is not int or type(template.get(key)) is not int:
            raise ValueError('Rebound records need integer rva and size: ' + name)
    delta = old['rva'] - template['rva']
    uses = []
    for use in old['references']:
        new = dict(use, addend=use['addend'] + delta)
        end = new['addend'] == template['size'] and use.get('one_past') is True
        if not (0 <= new['addend'] < template['size'] or end) or new['addend'] > 0x7fffffff:
            raise ValueError('A rebound use must stay inside its owner: ' + name)
        if use.get('one_past') is True and not end:
            raise ValueError('A one-past use must stay the owner end: ' + name)
        uses.append(new)
    record = copy.deepcopy({k: v for k, v in template.items() if k != 'references'})
    record['references'] = uses
    anchor = template.get('identity')
    if isinstance(anchor, dict) and type(anchor.get('rva')) is int and type(anchor.get('size')) is int:
        start, size = int(row['rva'], 16), row['size']
        if anchor['rva'] < start + size and start < anchor['rva'] + anchor['size']:
            raise ValueError('A rebound owner anchor lies inside the caller: ' + name)
    return record, delta


def derive(state, review, documents, review_path, review_sha, changed_sources, source_hashes=None,
           context_additions=None, owner_build=None):
    """Validate one review against the ledger and parent manifests; return a Plan.

    documents maps every parent manifest path the review names to (raw bytes, parsed).
    source_hashes maps each changed source to its (before, after) sha256 as the re-pin plan declares
    them; owner revisions must agree with it exactly. context_additions maps each changed source to the
    {repository key: sha256} include-context additions the re-pin plan declares for it (None: none).
    owner_build(side, source, flags) returns a fresh object path and its canonical compile-input
    hashes. It is required for storage renames and runs before the strict acceptance gate.
    """
    plan = Plan()
    plan.review = (review_path, review_sha)
    if (not isinstance(review, dict) or review.get('schema') != 1 or review.get('profile') != PROFILE or
            not isinstance(review.get('reason'), str) or not review['reason'].strip() or
            set(review) - {'schema', 'profile', 'reason', 'definitions', 'bindings', 'owner_revisions',
                           'evidence_files'}):
        raise ValueError('Invalid binding rename review')
    definitions, bindings = review.get('definitions', {}), review.get('bindings', {})
    revisions = review.get('owner_revisions', {})
    if (not isinstance(definitions, dict) or not isinstance(bindings, dict) or not isinstance(revisions, dict) or
            not (definitions or bindings or revisions)):
        raise ValueError('A binding rename review must declare definitions, bindings or owner revisions')
    rows = {r['id']: r for r in state['functions']}
    for row_id, item in sorted(definitions.items()):
        row = rows.get(row_id)
        if row is None or row['status'] not in ACCEPTED or row.get('prior_raw_proof'):
            raise ValueError('Definition renames apply to accepted RAW/RELOCATED rows only: ' + row_id)
        if (not isinstance(item, dict) or set(item) != {'before', 'after'} or item['before'] != row['symbol'] or
                not _identifier(item['after']) or item['after'] == item['before']):
            raise ValueError('Invalid definition rename: ' + row_id)
        if row['source'] not in changed_sources:
            raise ValueError('A renamed definition must be in a changed source: ' + row_id)
        names = plan.callee_names.setdefault(row['target'], {})
        if item['before'] in names or item['after'] in names.values():
            raise ValueError('Duplicate definition rename: ' + item['after'])
        names[item['before']] = item['after']
        plan.definitions[row_id] = item['after']
    for row in state['functions']:
        new = plan.definitions.get(row['id'], row.get('symbol'))
        if (row['id'] not in plan.definitions and row.get('symbol') in
                plan.callee_names.get(row['target'], {}).values()):
            raise ValueError('Definition rename collides with an existing symbol: ' + new)
    targets = {}
    created = {name for name, (before, _) in (source_hashes or {}).items() if before is None}
    for row_id, item in sorted(bindings.items()):
        row = rows.get(row_id)
        forms = ('renames', 'rebinds', 'members', 'storage_renames', 'storage_splits')
        if (not isinstance(item, dict) or set(item) - {'bindings_path', 'bindings_sha256', *forms} or
                any(not isinstance(item.get(form, {}), dict) for form in forms) or
                not any(item.get(form) for form in forms)):
            raise ValueError('Invalid binding rename: ' + row_id)
        binding = _accepted_binding(row, documents, item.get('bindings_path'), item.get('bindings_sha256'))
        storage_specs = item.get('storage_renames', {})
        same_name_transitions = (storage_specs and not (item.get('renames') or item.get('rebinds')) and
                                 all(isinstance(spec, dict) and 'section_member' in spec and spec.get('symbol') == old
                                     for old, spec in storage_specs.items()))
        if row['source'] not in changed_sources and not (item.get('members') or same_name_transitions):
            raise ValueError('A re-issued caller must be in a changed source: ' + row_id)
        symbols = binding.get('symbols', {})
        categories = [set(item.get(k, {})) for k in forms]
        if any(a & b for i, a in enumerate(categories) for b in categories[i + 1:]):
            raise ValueError('A name is renamed, rebound or migrated to a member exactly once: ' + row_id)
        derived = copy.deepcopy(binding)
        changes, renamed = {}, {}
        names = targets.setdefault(row['target'], dict(plan.callee_names.get(row['target'], {})))
        labels = set()  # compiler-local labels: scoped to this row, never part of the module-wide name map
        for old, new in item.get('renames', {}).items():
            record = symbols.get(old)
            if record is None or not _identifier(new) or new == old:
                raise ValueError('Invalid reviewed rename %s -> %s in %s' % (old, new, row_id))
            if record.get('kind') == 'local':
                _check_label_rename(binding, old, new, record)
                labels.add(old)
            elif record.get('kind') not in RENAMEABLE_KINDS:
                raise ValueError('Storage owner records require a reviewed rebind or storage rename: ' + old)
            elif _is_label(old) or _is_label(new):
                raise ValueError('Compiler label names belong to local records only: %s -> %s' % (old, new))
            renamed[new] = copy.deepcopy(record)
            if _is_file_data(record):
                renamed[new] = _renamed_file_data(binding, record, old, new, changed_sources)
            changes[old] = (new, 0)
        for old, spec in item.get('storage_renames', {}).items():
            record = _renamed_storage(symbols.get(old), old, spec, changed_sources, created)
            new = spec['symbol']
            if new in symbols and new != old:
                raise ValueError('A reviewed storage name collides with another bound symbol in ' + row_id)
            other_fields = {key: value for key, value in binding.items() if key != 'symbols'}
            if 'indirect_calls' in binding:     # a callback root follows its cell, below
                other_fields['indirect_calls'] = [{k: v for k, v in call.items() if k != 'root'} if _rooted(call) else call
                                                  for call in binding['indirect_calls']]
            if _mentions(other_fields, old) or any(_mentions(value, old) for name, value in symbols.items() if name != old):
                raise ValueError('A renamed storage owner is also referenced by name elsewhere in its binding: ' + old)
            renamed[new] = record
            changes[old] = (new, 0)
        for old, cells in item.get('storage_splits', {}).items():
            records, change = _split_storage(symbols.get(old), old, cells, row, review_path, changed_sources)
            other_fields = {key: value for key, value in binding.items() if key != 'symbols'}
            if _mentions(other_fields, old) or any(_mentions(value, old) for name, value in symbols.items() if name != old):
                raise ValueError('A split storage owner is also referenced by name elsewhere in its binding: ' + old)
            if set(records) & set(renamed):
                raise ValueError('A split cell collides with another reviewed name in ' + row_id)
            renamed.update(records)
            changes[old] = change
        for old, spec in item.get('rebinds', {}).items():
            record = symbols.get(old)
            if (record is None or not isinstance(spec, dict) or set(spec) != {'symbol', 'from'} or
                    not _identifier(spec['symbol']) or spec['symbol'] == old or not isinstance(spec['from'], dict) or
                    set(spec['from']) != {'row', 'bindings_path', 'bindings_sha256'}):
                raise ValueError('Invalid reviewed rebind of %s in %s' % (old, row_id))
            source_row = rows.get(spec['from']['row'])
            source = _accepted_binding(source_row, documents, spec['from']['bindings_path'],
                                       spec['from']['bindings_sha256'])
            template = source.get('symbols', {}).get(spec['symbol'])
            if template is None or source_row['target'] != row['target']:
                raise ValueError('The rebind owner record is not an accepted record of the same module: ' + old)
            renamed[spec['symbol']], delta = _rebound_record(record, template, row, old)
            changes[old] = (spec['symbol'], delta)
        for old, spec in item.get('members', {}).items():
            original = symbols.get(old)
            if (not isinstance(original, dict) or original.get('kind') != 'bss' or
                    'owner_storage' in original or 'source_alias' in original or 'alias_profile' in original or
                    not isinstance(spec, dict) or set(spec) != {'symbol', 'owner_symbol', 'member'} or
                    not _identifier(spec['symbol']) or not _identifier(spec['owner_symbol'])):
                raise ValueError('Invalid reviewed complete-owner member migration: ' + old)
            source = original.get('owner', {}).get('source')
            if source not in changed_sources or row_id not in revisions.get(source, {}).get('rows', {}):
                raise ValueError('Member migration requires its exact reviewed owner revision: ' + old)
            from member_storage import profile as member_profile, PROFILE as MEMBER_PROFILE
            record = copy.deepcopy(original)
            record['owner']['symbol'] = spec['owner_symbol']
            record['owner_storage'] = MEMBER_PROFILE
            record['member'] = copy.deepcopy(spec['member'])
            member_profile(record, spec['symbol'])
            renamed[spec['symbol']] = record
            changes[old] = (spec['symbol'], 0)
        for old, change in changes.items():
            if old not in labels and not isinstance(change, Split):  # _split_inventory checks the cells of a split
                new = change[0]
                if names.get(old, new) != new:
                    raise ValueError('One old name maps to two new names in one module: ' + old)
                names[old] = new
            del derived['symbols'][old]
        if (set(renamed) & set(derived['symbols']) or
                len(renamed) != sum(len(new_names(change)) for change in changes.values())):
            raise ValueError('A reviewed name collides with another bound symbol in ' + row_id)
        derived['symbols'].update(renamed)
        label_map = {old: changes[old][0] for old in labels}
        roots = {old: changes[old][0] for old in item.get('storage_renames', {})}
        if roots and 'indirect_calls' in derived:
            derived['indirect_calls'] = _rename_roots(derived['indirect_calls'], roots)
        if 'tables' in derived:
            derived['tables'] = _rename_table_labels(derived['tables'], label_map)
        # Independently undo exactly the reviewed changes: the parent binding must reappear.
        restored = copy.deepcopy(derived)
        if roots and 'indirect_calls' in restored:
            restored['indirect_calls'] = _rename_roots(restored['indirect_calls'], {n: o for o, n in roots.items()})
        if 'tables' in restored:
            restored['tables'] = _rename_table_labels(restored['tables'], {n: o for o, n in label_map.items()})
        for old, change in changes.items():
            if isinstance(change, Split):
                records = {name: restored['symbols'].pop(name) for name in new_names(change)}
                if not _undo_split(records, change, symbols[old]):
                    raise ValueError('Split cells differ from the original uses: ' + old)
                restored['symbols'][old] = copy.deepcopy(symbols[old])
        plain = {old: change for old, change in changes.items() if not isinstance(change, Split)}
        taken = {old: restored['symbols'].pop(new) for old, (new, _) in plain.items()}  # simultaneous: labels may permute
        for old, (new, delta) in plain.items():
            record = taken[old]
            if old in item.get('storage_renames', {}):
                if 'drop_alias' in item['storage_renames'][old]:
                    if set(record) & set(ALIAS_FIELDS):
                        raise ValueError('A dropped alias left its proof behind: ' + old)
                    record.update({k: copy.deepcopy(symbols[old][k]) for k in ALIAS_FIELDS if k in symbols[old]})
                original_owner = symbols[old]['owner']
                reviewed_owner = item['storage_renames'][old]
                expected = dict(source=reviewed_owner['owner_source'], symbol=new,
                                flags=reviewed_owner.get('owner_flags', original_owner['flags']))
                if record['owner'] != expected:
                    raise ValueError('Storage rename changed an unreviewed owner field: ' + old)
                record['owner'] = copy.deepcopy(original_owner)
                if 'section_member' in reviewed_owner:
                    from zero_section_member import PROFILE as ZERO_MEMBER
                    if (record.pop('owner_storage', None) != ZERO_MEMBER
                            or record.pop('section_member', None) != reviewed_owner['section_member']):
                        raise ValueError('Storage transition differs from its reviewed member layout: ' + old)
                    record.update({k: copy.deepcopy(symbols[old][k]) for k in ('owner_storage', 'section_member')
                                   if k in symbols[old]})
            elif old in item.get('members', {}):
                # The member constructor above changed only these exact fields;
                # all native identities, uses, widths and access profiles remain verbatim.
                expected = copy.deepcopy(symbols[old])
                expected['owner']['symbol'] = item['members'][old]['owner_symbol']
                expected['owner_storage'] = 'complete-owner-member-v1'
                expected['member'] = copy.deepcopy(item['members'][old]['member'])
                if record != expected:
                    raise ValueError('Member migration changed an unreviewed field: ' + old)
                record = copy.deepcopy(symbols[old])
            elif delta or old in item.get('rebinds', {}):
                record = copy.deepcopy(symbols[old]) if _undo_rebind(record, symbols[old], delta) else None
            elif _is_file_data(symbols[old]):   # a file-data owner: only owner.symbol followed the key
                if record['owner'] != dict(symbols[old]['owner'], symbol=new):
                    raise ValueError('File data rename changed an unreviewed owner field: ' + old)
                record['owner'] = copy.deepcopy(symbols[old]['owner'])
            restored['symbols'][old] = record
        if restored != binding:
            raise ValueError('Derived binding differs from its parent beyond the reviewed names: ' + row_id)
        plan.rows[row_id] = changes
        plan.parents[row_id] = (item['bindings_path'], item['bindings_sha256'])
        _manifest(plan, documents, item['bindings_path'], row_id, derived, review_path, review_sha,
                  [documents[spec['from']['bindings_path']][1] for spec in item.get('rebinds', {}).values()])
    if revisions:
        _revise_owners(plan, state, rows, revisions, documents, bindings, changed_sources, source_hashes,
                       review_path, review_sha, context_additions or {})
    if any(item.get('storage_splits') for item in bindings.values()):
        _verify_storage_splits(plan, rows, bindings, documents, source_hashes or {}, owner_build, review_path)
    if any(item.get('storage_renames') for item in bindings.values()):
        _verify_storage_renames(plan, rows, bindings, documents, source_hashes or {}, owner_build, review_path)
    if file_data_renames(review, documents):
        _verify_file_data_renames(plan, rows, bindings, documents, source_hashes or {}, owner_build, review_path)
    return plan


HEX = re.compile(r'[0-9a-f]{64}')


def _canonical_owner_source(name, created=()):
    """A revised source is an existing canonical C/C++ unit or header under src/, spelled exactly as it is pinned.

    created: units the same plan creates; a new storage owner may be one of them, still absent on disk."""
    if not isinstance(name, str) or not name:
        raise ValueError('Owner revisions name repository sources')
    try:
        path = confined_path(ROOT, name.split('/')) if repository_key(name) == name else None
    except ValueError:
        path = None
    if (path is None or not path.is_relative_to((ROOT / 'src').resolve()) or
            path.suffix not in ('.c', '.cpp', *OWNER_INCLUDE_SUFFIXES) or
            (path.exists() if name in created else not path.is_file()) or
            path.relative_to(ROOT.resolve()).as_posix() != name):
        raise ValueError('Only canonical src/ C/C++ owner sources and headers may be revised: ' + name)
    return path


def _is_file_data(record):
    from file_data_owner import PROFILE as FILE_DATA
    return isinstance(record, dict) and record.get('data_profile') == FILE_DATA


def file_data_renames(review, documents):
    """[(row id, old, new)] of the reviewed renames whose record is a file-data owner."""
    found = []
    for row_id, item in sorted(review.get('bindings', {}).items()):
        document = documents.get(item.get('bindings_path'), (None, {}))[1]
        symbols = document.get('functions', {}).get(row_id, {}).get('symbols', {})
        found += [(row_id, old, new) for old, new in item.get('renames', {}).items() if _is_file_data(symbols.get(old))]
    return found


def _renamed_file_data(binding, original, old, new, changed_sources):
    """The same file-data record under its new name: key and owner.symbol move together, nothing else."""
    from file_data_owner import owner_profile
    owner_profile(original, old, ROOT)
    if original['owner']['source'] not in changed_sources:
        raise ValueError('The re-pin must change the owner unit of a renamed file-data object: ' + old)
    rest = {key: value for key, value in binding.items() if key != 'symbols'}
    others = [value for name, value in binding['symbols'].items() if name != old]
    fields = {key: value for key, value in original.items() if key != 'owner'}
    if any(_mentions(value, old) for value in (rest, others, fields)):
        raise ValueError('A renamed file-data owner is also referenced by name elsewhere in its binding: ' + old)
    record = copy.deepcopy(original)
    record['owner']['symbol'] = new
    owner_profile(record, new, ROOT)
    return record


def _file_data_inventory(plan, rows, renames, documents):
    """Every accepted record of a renamed file-data cell is reviewed alike; one cell has one name.

    Returns {(target, old): (new, rva, size, sha256, owner source, owner flags)}.
    """
    import match
    cells, reviewed = {}, set()
    for row_id, old, new in renames:
        record = documents[plan.parents[row_id][0]][1]['functions'][row_id]['symbols'][old]
        cell = (new, record['rva'], record['size'], record['sha256'], record['owner']['source'],
                tuple(record['owner']['flags']))
        if cells.setdefault((rows[row_id]['target'], old), cell) != cell:
            raise ValueError('A renamed file-data object has another name, address, extent, payload or owner in ' +
                             row_id)
        reviewed.add((row_id, old))
    places, names = {}, {}
    for (target, old), (new, rva, *_) in cells.items():
        if names.setdefault((target, new), rva) != rva or places.setdefault((target, rva), new) != new:
            raise ValueError('Reviewed file-data renames collide at ' + new)
    for row in rows.values():
        if (row.get('target'), plan.definitions.get(row['id'], row.get('symbol'))) in names:
            raise ValueError('A renamed file-data object takes the name of a function: ' + row['id'])
    cache = {path: doc for path, (_, doc) in documents.items()}
    for row in match.accepted_rows(rows.values()):
        target, row_id = row['target'], row['id']
        if not any(target == t for t, _ in cells):
            continue
        if row['status'] != RELOCATED:
            continue
        path = row['proof']['bindings_path']
        if path not in cache:
            cache[path] = load_json((ROOT / path).read_bytes())
        parent = cache[path]['functions'][row_id]
        for old in [o for t, o in cells if t == target and (row_id, o) not in reviewed]:
            if _mentions(parent, old):
                raise ValueError('An accepted row also uses the renamed file data and is not reviewed: ' + row_id)
        final = plan.manifests[path][1]['functions'][row_id] if row_id in plan.parents else parent
        for name, record in final.get('symbols', {}).items():
            rva, size = record.get('rva'), record.get('size')
            for new in {name, (record.get('owner') or {}).get('symbol')}:
                if (target, new) in names and names[target, new] != rva:
                    raise ValueError('New file-data name already bound at another address: %s in %s' % (new, row_id))
            if places.get((target, rva), name) != name:
                raise ValueError('A renamed file-data object keeps another name: %s in %s' % (name, row_id))
            if (target, name) in names:
                cell = next(c for (t, _), c in cells.items() if t == target and c[0] == name)
                owner = record.get('owner') or {}
                if (size, record.get('sha256'), owner.get('source'), tuple(owner.get('flags', ()))) != cell[2:]:
                    raise ValueError('New file-data name has another extent, payload or owner: %s in %s' %
                                     (name, row_id))
    return cells


def _owner_unit(path, names=None):
    """The complete content of one data-only object with the reviewed names applied, without its source path."""
    from coff import COFF
    coff, names = COFF(path), names or {}
    named = lambda entry, key: dict(entry, **{key: names.get(entry[key], entry[key])})
    return dict(symbols=[named(s, 'name') for s in coff.symbols.values() if s['storage'] != 103],   # not .file
                sections=[dict(s, relocations=[named(r, 'symbol') for r in s['relocations']]) for s in coff.sections])


def _verify_file_data_renames(plan, rows, bindings, documents, hashes, owner_build, review_path):
    """Fresh owner objects of both sides: equal in everything but the reviewed names, with the pinned payload."""
    from repin import storage_rename_identity
    renames = file_data_renames(dict(bindings=bindings), documents)
    cells = _file_data_inventory(plan, rows, renames, documents)
    if owner_build is None:
        raise ValueError('Reviewed file-data renames require fresh before and after owner builds')
    units = {}
    for (target, old), (new, _, _, _, source, flags) in cells.items():
        units.setdefault((target, source, flags), {})[old] = new
    built = {}
    for (target, source, flags), names in sorted(units.items()):
        sides = []
        for side in (0, 1):
            obj, context = owner_build(side, source, flags)
            if source not in hashes or context.get(source) != hashes[source][side]:
                raise ValueError('File data owner build does not use its reviewed source hash: ' + source)
            sides.append((obj, context))
        if _owner_unit(sides[0][0], names) != _owner_unit(sides[1][0]):
            raise ValueError('A file-data rename changes more than the name in its owner object: ' + source)
        built[target, source, flags] = sides
    for row_id, old, new in renames:
        path = plan.parents[row_id][0]
        parent, descendant = documents[path][1], plan.manifests[path][1]
        records = parent['functions'][row_id]['symbols'][old], descendant['functions'][row_id]['symbols'][new]
        owner = records[0]['owner']
        (before, old_context), (after, new_context) = built[rows[row_id]['target'], owner['source'], tuple(owner['flags'])]
        identities = [storage_rename_identity(obj, record) for obj, record in zip((before, after), records)]
        if identities[0] != identities[1]:
            raise ValueError('File data rename changes complete COFF identity: %s -> %s' % (old, new))
        _check_old_context(parent, old_context)
        _pin_owner_context(plan, path, descendant, hashes, new_context)
        plan.storage_renames.setdefault(row_id, {})[old] = (new, *identities, old_context, new_context)
    for path in {plan.parents[row_id][0] for row_id, _, _ in renames}:
        canonical_keys(plan.manifests[path][1]['evidence_files'])
        _check_owner_undo(plan, documents, path, plan.owner_pins.get(path, {}), review_path)


ALIAS_FIELDS = ('source_alias', 'alias_profile')


def _renamed_storage(original, old, spec, changed_sources, created=()):
    from zero_section_member import PROFILE as ZERO_MEMBER, owner_profile as member_profile
    if isinstance(spec, dict) and 'drop_alias' in spec:
        from storage_alias import alias_names
        if (spec['drop_alias'] is not True or 'section_member' in spec or not isinstance(original, dict) or
                original.get('kind') != 'bss' or 'source_alias' not in original):
            raise ValueError('Only a reviewed bss source alias can be dropped: ' + old)
        if 'alias_profile' not in original:
            alias_names(original, old)
        elif (original.get('owner') or {}).get('symbol') == old:
            raise ValueError('A dropped alias names another symbol than its owner: ' + old)
        plain = {k: v for k, v in original.items() if k not in ALIAS_FIELDS}
        return _renamed_storage(plain, plain['owner']['symbol'], {k: v for k, v in spec.items() if k != 'drop_alias'},
                                changed_sources, created)
    if (not isinstance(original, dict) or original.get('kind') != 'bss' or
            original.get('owner_storage') not in (None, 'zero-section-v1', ZERO_MEMBER) or
            set(original) & {'source_alias', 'alias_profile', 'member'} or
            not isinstance(spec, dict) or set(spec) - {'owner_flags', 'section_member'} != {'symbol', 'owner_source'} or
            not _identifier(spec['symbol']) or _is_label(spec['symbol'])):
        raise ValueError('Invalid reviewed bss storage rename: ' + old)
    from zero_storage import owner_profile
    owner = original.get('owner', {})
    if not isinstance(owner, dict) or owner.get('symbol') != old:
        raise ValueError('A storage rename requires a same-name owner: ' + old)
    old_member = original.get('owner_storage') == ZERO_MEMBER
    (member_profile if old_member else owner_profile)(original, old, ROOT)
    transition = 'section_member' in spec
    before, after = owner['source'], spec['owner_source']
    if any(_canonical_owner_source(source, new).suffix not in ('.c', '.cpp')
           for source, new in ((before, ()), (after, created))):
        raise ValueError('Storage renames require canonical C/C++ owner units: ' + old)
    if before not in changed_sources or after not in changed_sources:
        raise ValueError('Both storage owner units must be named by the re-pin: ' + old)
    if spec['symbol'] == old and before == after and not transition:
        raise ValueError('A storage rename changes the name, the owner unit or both: ' + old)
    if before == after and 'owner_flags' in spec:
        raise ValueError('Owner flags may change only when moving storage: ' + old)
    record = copy.deepcopy(original)
    record['owner'] = dict(source=after, symbol=spec['symbol'], flags=spec.get('owner_flags', owner['flags']))
    if transition:
        if spec['section_member'] == original.get('section_member') and before == after:
            raise ValueError('A reviewed storage transition must change the owner layout: ' + old)
        record.update(owner_storage=ZERO_MEMBER, section_member=copy.deepcopy(spec['section_member']))
    (member_profile if old_member or transition else owner_profile)(record, spec['symbol'], ROOT)
    return record


def _split_storage(original, old, cells, row, review_path, changed_sources):
    """{new: record} of one COMMON owner that is several variables; see storage_splits above."""
    from zero_storage import owner_profile
    if (not isinstance(original, dict) or original.get('kind') != 'bss' or
            set(original) != {'kind', 'rva', 'size', 'owner', 'identity', 'evidence', 'references'} or
            original['owner'].get('symbol') != old):
        raise ValueError('Only a same-name COMMON owner can be split: ' + old)
    owner_profile(original, old, ROOT)
    if original['owner']['source'] not in changed_sources:
        raise ValueError('The re-pin must change the owner unit of a split object: ' + old)
    required = {'symbol', 'offset', 'size', 'owner_source', 'identity'}
    if not isinstance(cells, list) or len(cells) < 1 or any(
            not isinstance(c, dict) or set(c) - {'owner_flags'} != required or not _identifier(c['symbol']) or
            _is_label(c['symbol']) or c['symbol'] == old or type(c['offset']) is not int or
            type(c['size']) is not int or c['size'] <= 0 or not isinstance(c['identity'], dict) or
            set(c['identity']) != {'rva', 'size', 'operand', 'sha256'} for c in cells):
        raise ValueError('Invalid reviewed storage split: ' + old)
    end = 0
    for cell in cells:
        if cell['offset'] < end or cell['offset'] + cell['size'] > original['size']:
            raise ValueError('Split cells must be ascending, disjoint and inside the old object: ' + old)
        end = cell['offset'] + cell['size']
        if cell['size'] == original['size']:
            raise ValueError('A cell with the whole extent is a storage rename: ' + old)
    if len({c['symbol'] for c in cells}) != len(cells):
        raise ValueError('Split cells need distinct names: ' + old)
    change = Split((c['symbol'], c['offset'], c['size']) for c in cells)
    uses = {c['symbol']: [] for c in cells}
    for use in original['references']:
        if set(use) != {'offset', 'type', 'addend'}:
            raise ValueError('Only plain uses can move to a split cell: ' + old)
        name, delta = change.at(use['addend'])
        uses[name].append(dict(use, addend=use['addend'] + delta))
    records = {}
    for cell in cells:
        if not uses[cell['symbol']]:
            raise ValueError('A split names a cell the row does not use: ' + cell['symbol'])
        if _canonical_owner_source(cell['owner_source']).suffix not in ('.c', '.cpp'):
            raise ValueError('Split cells require canonical C/C++ owner units: ' + cell['symbol'])
        anchor = cell['identity']
        if any(type(anchor[k]) is not int for k in ('rva', 'size', 'operand')):
            raise ValueError('Invalid native anchor of a split cell: ' + cell['symbol'])
        start = int(row['rva'], 16)
        if anchor['rva'] < start + row['size'] and start < anchor['rva'] + anchor['size']:
            raise ValueError('A split cell anchor lies inside the caller: ' + cell['symbol'])
        record = dict(kind='bss', rva=original['rva'] + cell['offset'], size=cell['size'],
                      owner=dict(source=cell['owner_source'], symbol=cell['symbol'],
                                 flags=list(cell.get('owner_flags', original['owner']['flags']))),
                      identity=copy.deepcopy(anchor), evidence=[review_path], references=uses[cell['symbol']])
        owner_profile(record, cell['symbol'], ROOT)
        records[cell['symbol']] = record
    return records, change


def _undo_split(records, change, original):
    """True when the cells' uses, put back at their offsets, are exactly the original uses."""
    uses = [dict(u, addend=u['addend'] + start) for name, start, _ in change for u in records[name]['references']]
    places = [u['offset'] for u in uses]
    order = lambda items: sorted(items, key=lambda u: u['offset'])
    return (len(set(places)) == len(places) and order(uses) == order(original['references']) and
            all(records[name]['rva'] == original['rva'] + start for name, start, _ in change))


def _split_inventory(plan, rows, bindings, documents):
    """Every accepted user of a split owner is split alike, and no cell name has another address or extent."""
    import match
    owners, cells = {}, {}
    for row_id, item in bindings.items():
        target = rows[row_id]['target']
        parent = documents[plan.parents[row_id][0]][1]['functions'][row_id] if row_id in plan.parents else None
        for old, spec in item.get('storage_splits', {}).items():
            rva = parent['symbols'][old]['rva']
            if owners.setdefault((target, old), rva) != rva:
                raise ValueError('Accepted storage name identifies multiple addresses: ' + old)
            for cell in spec:
                key = rva + cell['offset'], cell['size'], cell['owner_source'], tuple(cell.get('owner_flags', ()))
                if cells.setdefault((target, cell['symbol']), key) != key:
                    raise ValueError('One split cell is reviewed in two ways: ' + cell['symbol'])
    spans = sorted((target, rva, size, name) for (target, name), (rva, size, *_) in cells.items())
    for (t, a, n, x), (u, b, _, y) in zip(spans, spans[1:]):
        if t == u and b < a + n:
            raise ValueError('Split cells of different rows overlap: %s, %s' % (x, y))
    cache = {path: doc for path, (_, doc) in documents.items()}
    for row in match.accepted_rows(rows.values()):
        target, row_id = row['target'], row['id']
        if (target, row.get('symbol')) in cells:
            raise ValueError('A split cell takes the name of a function: ' + row['symbol'])
        if row['status'] != RELOCATED:
            continue
        path = row['proof']['bindings_path']
        if path not in cache:
            cache[path] = load_json((ROOT / path).read_bytes())
        reviewed = bindings.get(row_id, {}).get('storage_splits', {})
        for name, record in cache[path]['functions'][row_id].get('symbols', {}).items():
            owner = (record.get('owner') or {}).get('symbol')
            for old in {name, owner}:
                if (target, old) in owners and name not in reviewed:
                    raise ValueError('An accepted row also uses the split storage and is not reviewed: ' + row_id)
                if (target, old) in cells and (record.get('rva'), record.get('size')) != cells[target, old][:2]:
                    raise ValueError('Split cell name already bound otherwise: %s in %s' % (old, row_id))


def _storage_inventory(plan, rows, bindings, documents):
    """Check all accepted users and occupied names in the affected modules."""
    from zero_section_member import PROFILE as ZERO_MEMBER, verify_disjoint
    inventory, destinations, member_claims = {}, {}, {}
    for row_id, item in bindings.items():
        target = rows[row_id]['target']
        parent = documents[plan.parents[row_id][0]][1]['functions'][row_id]
        for old, spec in item.get('storage_renames', {}).items():
            rva = parent['symbols'][old]['rva']
            names = inventory.setdefault(target, {})
            new = spec['symbol'], rva, spec['owner_source'] if 'section_member' in spec else None
            if names.setdefault(old, new) != new:
                raise ValueError('Accepted storage name identifies multiple addresses, names or owner units: ' + old)
            names = destinations.setdefault(target, {})
            # Two providers of one native cell may become its one name; two cells may not.
            if names.setdefault(spec['symbol'], rva) != rva:
                raise ValueError('Reviewed storage renames collide at ' + spec['symbol'])
            if 'section_member' in spec or parent['symbols'][old].get('owner_storage') == ZERO_MEMBER:
                member_claims.setdefault(target, [])
    cache = {path: doc for path, (_, doc) in documents.items()}
    import match
    for row in match.accepted_rows(rows.values()):
        target, row_id = row['target'], row['id']
        if target not in inventory:
            continue
        names = destinations[target]

        def check(name, rva):
            if name in names and rva != names[name]:
                raise ValueError('New storage name already bound at another address: %s in %s' % (name, row_id))

        check(row['symbol'], int(row['rva'], 16))
        check(plan.definitions.get(row_id), int(row['rva'], 16))
        if row['status'] != RELOCATED:
            continue
        path = row['proof']['bindings_path']
        if path not in cache:
            cache[path] = load_json((ROOT / path).read_bytes())
        parent = cache[path]['functions'][row_id]
        for name, record in parent.get('symbols', {}).items():
            owner = (record.get('owner') or {}).get('symbol')
            old_names = {name, owner} & inventory[target].keys()
            reviewed = bindings.get(row_id, {}).get('storage_renames', {})
            both = {name, owner} if 'drop_alias' in reviewed.get(name, {}) else {name}
            if old_names and (not old_names <= both or name not in reviewed):
                raise ValueError('An accepted row also uses the renamed storage and is not reviewed: ' + row_id)
            check(name, record.get('rva'))
            check(owner, record.get('rva'))
        if row_id in plan.parents:
            binding = plan.manifests[path][1]['functions'][row_id]
            for name, record in binding.get('symbols', {}).items():
                check(name, record.get('rva'))
                check((record.get('owner') or {}).get('symbol'), record.get('rva'))
        if target in member_claims:
            final = plan.manifests[path][1]['functions'][row_id] if row_id in plan.parents else parent
            member_claims[target].extend(final.get('symbols', {}).items())
    for records in member_claims.values():
        verify_disjoint(records)


def _input_keys(pins, name):
    from pathlib import Path
    if repository_key(name) is not None:
        return equivalent_keys(pins, name)
    return [key for key in pins if repository_key(key) is None and Path(key) == Path(name)]


def _pin_owner_context(plan, path, descendant, hashes, context):
    pins = descendant['evidence_files']
    for name, expected in sorted(context.items()):
        for key in _input_keys(pins, name) or [name]:
            if pins.get(key) == expected:
                continue
            prior = pins.get(key)
            if prior is not None and (name not in hashes or (prior, expected) != tuple(hashes[name])):
                raise ValueError('Conflicting new storage owner compile pin: ' + key)
            pins[key] = expected
            plan.storage_pins.setdefault(path, {})[key] = (prior, expected)


def _check_old_context(parent, context):
    for name, expected in context.items():
        keys = _input_keys(parent['evidence_files'], name)
        if not keys or any(parent['evidence_files'][key] != expected for key in keys):
            raise ValueError('Old storage owner compile input does not match the accepted pin: ' + name)


def _verify_storage_splits(plan, rows, bindings, documents, hashes, owner_build, review_path):
    """Fresh owners on both sides: the old complete COMMON, and one complete COMMON per cell."""
    from coff import COFF
    from repin import storage_rename_identity
    _split_inventory(plan, rows, bindings, documents)
    if owner_build is None:
        raise ValueError('Reviewed storage splits require fresh before and after owner builds')
    for row_id, item in bindings.items():
        path = plan.parents[row_id][0]
        parent, descendant = documents[path][1], plan.manifests[path][1]
        for old, cells in item.get('storage_splits', {}).items():
            record = parent['functions'][row_id]['symbols'][old]
            source = record['owner']['source']
            obj, old_context = owner_build(0, source, tuple(record['owner']['flags']))
            if old_context.get(source) != hashes[source][0]:
                raise ValueError('Storage owner build does not use its reviewed source hash: ' + source)
            before = storage_rename_identity(obj, record)
            _check_old_context(parent, old_context)
            found = {}
            for cell in cells:
                new = descendant['functions'][row_id]['symbols'][cell['symbol']]
                source = new['owner']['source']
                obj, context = owner_build(1, source, tuple(new['owner']['flags']))
                if source in hashes and context.get(source) != hashes[source][1]:
                    raise ValueError('Storage owner build does not use its reviewed source hash: ' + source)
                if any(s['name'] == old for s in COFF(obj).symbols.values()):
                    raise ValueError('The new owner unit still names the split object: ' + old)
                found[cell['symbol']] = storage_rename_identity(obj, new), context
                _pin_owner_context(plan, path, descendant, hashes, context)
            plan.storage_splits.setdefault(row_id, {})[old] = before, old_context, found
    for path in {plan.parents[row_id][0] for row_id in plan.storage_splits}:
        canonical_keys(plan.manifests[path][1]['evidence_files'])
        if not any(plan.parents[r][0] == path and bindings[r].get('storage_renames') for r in bindings):
            _check_owner_undo(plan, documents, path, plan.owner_pins.get(path, {}), review_path)


def _verify_storage_renames(plan, rows, bindings, documents, hashes, owner_build, review_path):
    from repin import storage_rename_identity
    from zero_section_member import PROFILE as ZERO_MEMBER
    _storage_inventory(plan, rows, bindings, documents)
    if owner_build is None:
        raise ValueError('Reviewed storage renames require fresh before and after owner builds')
    identities = {}
    for row_id, item in bindings.items():
        if not item.get('storage_renames'):
            continue
        path = plan.parents[row_id][0]
        parent = documents[path][1]
        descendant = plan.manifests[path][1]
        for old, spec in item['storage_renames'].items():
            new = spec['symbol']
            records = (parent['functions'][row_id]['symbols'][old],
                       descendant['functions'][row_id]['symbols'][new])
            evidence = []
            for side, record in enumerate(records):
                owner = record['owner']
                source, flags = owner['source'], tuple(owner['flags'])
                obj, context = owner_build(side, source, flags)
                if source not in hashes or context.get(source) != hashes[source][side]:
                    raise ValueError('Storage owner build does not use its reviewed source hash: ' + source)
                key = (obj, owner['symbol'], record['size'], record.get('owner_storage'))
                if record.get('owner_storage') == ZERO_MEMBER:
                    debug, debug_context = owner_build(side, source, flags, debug=True)
                    if debug_context != context:
                        raise ValueError('Storage owner CodeView context differs from ordinary build: ' + source)
                    identity = storage_rename_identity(obj, record, debug)
                else:
                    if key not in identities:
                        identities[key] = storage_rename_identity(obj, record)
                    identity = identities[key]
                evidence.append((identity, context))
            (before, old_context), (after, new_context) = evidence
            transition = 'section_member' in spec
            if transition and any(before[k] != after[k] for k in ('storage', 'type', 'aux')):
                raise ValueError('Storage transition changes external symbol attributes: ' + old)
            if not transition and before != after:
                raise ValueError('Storage rename changes complete COFF identity: %s -> %s' % (old, new))
            _check_old_context(parent, old_context)
            _pin_owner_context(plan, path, descendant, hashes, new_context)
            plan.storage_renames.setdefault(row_id, {})[old] = (new, before, after, old_context, new_context)
    for path in {plan.parents[row_id][0] for row_id in plan.storage_renames}:
        canonical_keys(plan.manifests[path][1]['evidence_files'])
        _check_owner_undo(plan, documents, path, plan.owner_pins.get(path, {}), review_path)


def include_closure(source, flags):
    """The literal include closure of one owner compile, exactly as the verifier computes it (match.compile_inputs)."""
    import match
    try:
        return match.compile_inputs(source, list(flags), match.DEFAULT_TOOLCHAIN)
    except (OSError, ValueError) as error:
        raise ValueError('The owner include closure cannot be computed: %s: %s' % (source, error))


def owner_records(binding, path, closure=include_closure):
    """{name: record} of the records of one binding whose compile owner is the source at `path`.

    For a header, the records whose owner source, compiled with the record's own flags, has the header in
    its literal include closure (`closure(source, flags)` -> {path: sha256}). An owner profile that does not
    declare a source and flags cannot be placed and is refused, never skipped.
    """
    found = {}
    for name, record in binding.get('symbols', {}).items():
        owner = record.get('owner') if isinstance(record, dict) else None
        if path.suffix not in OWNER_INCLUDE_SUFFIXES:
            if isinstance(owner, dict) and isinstance(owner.get('source'), str) and (ROOT / owner['source']).resolve() == path:
                found[name] = record
            continue
        if owner is None:
            continue
        flags = owner.get('flags') if isinstance(owner, dict) else None
        if (not isinstance(owner.get('source'), str) or not isinstance(flags, list) or
                any(not isinstance(flag, str) for flag in flags)):
            raise ValueError('Invalid owner compile profile: ' + name)
        if path in closure((ROOT / owner['source']).resolve(), tuple(flags)):
            found[name] = record
    return found


def _check_caller_rows(source, path, declared, callers):
    """A dual-role unit is admitted only with an exact reviewed list of the accepted rows it is the source of.

    Those rows keep repin's ordinary source path (source_sha256, context_sha256, snapshots of every other pin);
    the declaration makes the second role explicit and must agree with the ledger in both directions.
    """
    if path.suffix in OWNER_INCLUDE_SUFFIXES:
        raise ValueError('A header has no caller rows: ' + source)
    if (not isinstance(declared, list) or not declared or any(not isinstance(i, str) for i in declared) or
            len(set(declared)) != len(declared)):
        raise ValueError('Invalid reviewed caller rows: ' + source)
    if sorted(declared) != callers:
        raise ValueError('Reviewed caller rows differ from the accepted rows of the unit: ' + source)


def _is_owner_record(record):
    """An owner whose storage the strict gate proves from the recompiled source alone.

    A complete initialized owner that holds pointers also names its children, so it is not revisable.
    """
    if record.get('data_profile') == 'complete-initialized-owner-v1':
        return record.get('kind') == 'data' and 'pointer_payload' not in record
    return record.get('kind') == 'bss' or record.get('data_profile') == 'file-data-owner-v1'


def _owner_pin_key(document, source):
    """The one evidence_files key of a document that pins `source`, in whichever recorded spelling.

    Keys are compared only through the shared canonical spelling (evidence_keys); ambiguous aliases
    are refused, and so is any document with zero or several keys naming the source.
    """
    keys = equivalent_keys(document['evidence_files'], source)
    if len(keys) != 1:
        raise ValueError('Owner revision needs exactly one equivalent source pin: ' + source)
    return keys[0]


def _context_additions(source, item, declared, source_hashes=None):
    """The reviewed include-context additions of one revised owner source, checked against disk and the plan.

    A header the plan itself revises is reviewed at its after hash (source_hashes), not at the bytes on disk."""
    additions = item.get('context_additions', {})
    if 'context_additions' in item and (not isinstance(additions, dict) or not additions):
        raise ValueError('Invalid owner context additions: ' + source)
    import match
    for name, expected in additions.items():
        parts = external_parts(name, match.DEFAULT_TOOLCHAIN) if isinstance(name, str) else None
        path = (confined_path(match.DEFAULT_TOOLCHAIN, parts) if parts and parts[0] == 'include'
                else _canonical_owner_source(name))
        if path.suffix not in OWNER_INCLUDE_SUFFIXES or name == source or not path.is_file():
            raise ValueError('Owner context additions are canonical src/ headers or pinned SDK headers: %s' % name)
        if not isinstance(expected, str) or not HEX.fullmatch(expected):
            raise ValueError('Invalid owner context addition hash: ' + name)
        revised = (source_hashes or {}).get(name)
        if (revised[1] if revised else digest(path.read_bytes())) != expected:
            raise ValueError('Stale owner context addition: %s is not its reviewed hash' % name)
    if additions != declared.get(source, {}):
        raise ValueError('Owner context additions disagree with the re-pin plan: ' + source)
    return dict(additions)


def _add_context_pins(plan, location, document, additions):
    """Pin reviewed context additions in one descendant manifest; an existing pin must carry the same hash."""
    for name, expected in sorted(additions.items()):
        keys = _input_keys(document['evidence_files'], name)
        if keys:
            if len(keys) != 1 or document['evidence_files'][keys[0]] != expected:
                raise ValueError('Owner context addition is already pinned with another identity: %s in %s' %
                                 (name, location))
            continue
        document['evidence_files'][name] = expected
        plan.context_pins.setdefault(location, {})[name] = expected
    canonical_keys(document['evidence_files'])


def _revise_owners(plan, state, rows, revisions, documents, bindings, changed_sources, source_hashes,
                   review_path, review_sha, declared_additions=None):
    """Move the owner-source pin of every listed row's descendant manifest from `before` to `after`.

    Only that pin changes; each binding record is carried over verbatim (or with its reviewed renames,
    already derived above). The re-pin after gate recompiles the owner from the new source and verifies
    every owner record strictly, so nothing about acceptance is skipped here.
    """
    members = {}
    closures = {}

    def closure(owner, flags):  # one compile-input walk per (owner source, flags)
        if (owner, flags) not in closures:
            closures[owner, flags] = include_closure(owner, flags)
        return closures[owner, flags]
    for source, item in sorted(revisions.items()):
        path = _canonical_owner_source(source)
        if (not isinstance(item, dict) or set(item) - {'caller_rows', 'context_additions'} != {'before', 'after', 'rows'} or
                not isinstance(item['before'], str) or not HEX.fullmatch(item['before']) or
                not isinstance(item['after'], str) or not HEX.fullmatch(item['after']) or
                item['before'] == item['after'] or not isinstance(item['rows'], dict) or not item['rows']):
            raise ValueError('Invalid owner revision: ' + source)
        if source not in changed_sources:
            raise ValueError('A revised owner must be a changed source: ' + source)
        if source_hashes is None or tuple(source_hashes.get(source, ())) != (item['before'], item['after']):
            raise ValueError('Owner revision disagrees with the re-pin plan: ' + source)
        additions = _context_additions(source, item, declared_additions or {}, source_hashes)
        if additions:
            plan.context_additions[source] = additions
        # Every row the strict gate treats as accepted (retained RAW proofs and FUNCTION_MATCH_RAW included).
        import match
        callers = sorted(row['id'] for row in match.accepted_rows(state['functions']) if row['source'] == source)
        if 'caller_rows' in item:
            _check_caller_rows(source, path, item['caller_rows'], callers)
            plan.caller_rows[source] = callers
        elif callers:
            raise ValueError('A revised owner source may not also be an accepted caller unit '
                             'unless the review declares its caller_rows: ' + source)
        if path.suffix in OWNER_INCLUDE_SUFFIXES and digest(path.read_bytes()) != item['before']:
            raise ValueError('The revised header on disk is not its before hash: ' + source)
        for row_id, spec in sorted(item['rows'].items()):
            row = rows.get(row_id)
            if not isinstance(spec, dict) or set(spec) != {'bindings_path', 'bindings_sha256'}:
                raise ValueError('Invalid owner revision row: ' + row_id)
            binding = _accepted_binding(row, documents, spec['bindings_path'], spec['bindings_sha256'])
            document = documents[spec['bindings_path']][1]
            if document['evidence_files'][_owner_pin_key(document, source)] != item['before']:
                raise ValueError('Owner revision before-hash is not the pinned hash: %s in %s' % (source, row_id))
            users = owner_records(binding, path, closure)
            if not users or not all(_is_owner_record(record) for record in users.values()):
                raise ValueError('The row does not use %s only as a loader-zero or file-data owner: %s' % (source, row_id))
            members.setdefault(source, {})[row_id] = spec['bindings_path']
        # Completeness: a row left on the old pin would read a source it no longer matches.
        cache = {}
        for row in state['functions']:
            if row['status'] != RELOCATED or row.get('prior_raw_proof') or row['id'] in item['rows']:
                continue
            location = row['proof'].get('bindings_path')
            if location not in cache:
                cache[location] = load_json((ROOT / location).read_bytes())
            if owner_records(cache[location]['functions'].get(row['id'], {}), path, closure):
                raise ValueError('An accepted row also uses the revised owner and is not reviewed: ' + row['id'])
    for source, rows_of in sorted(members.items()):
        for row_id, location in rows_of.items():
            if row_id not in plan.parents:  # no rename of its own: the binding is carried over verbatim
                raw, parent = documents[location]
                _manifest(plan, documents, location, row_id, copy.deepcopy(parent['functions'][row_id]),
                          review_path, review_sha, [])
                plan.rows[row_id] = {}
                plan.parents[row_id] = (location, digest(raw))
            plan.owner_rows.setdefault(row_id, []).append(source)
            plan.owner_pins.setdefault(location, {})[source] = (revisions[source]['before'], revisions[source]['after'])
    for location, pins in plan.owner_pins.items():
        document = plan.manifests[location][1]
        for source, (before, after) in pins.items():
            key = _owner_pin_key(document, source)
            if document['evidence_files'][key] != before:
                raise ValueError('Owner pin conflict in %s: %s' % (location, source))
            document['evidence_files'][key] = after
        for source in sorted(pins):
            _add_context_pins(plan, location, document, plan.context_additions.get(source, {}))
        _check_owner_undo(plan, documents, location, pins, review_path)


def _check_owner_undo(plan, documents, location, pins, review_path):
    """Undo exactly the reviewed owner pins: the descendant must reduce to its parent.

    Besides the pins, the descendant may differ only by its provenance (parent and review pins, the
    review name) and by the reviewed renames of its re-issued rows (each already undone and checked
    against its parent per row); an owner-only row must equal its parent binding verbatim.
    """
    _, parent = documents[location]
    descendant = copy.deepcopy(plan.manifests[location][1])
    for key, (before, after) in plan.storage_pins.get(location, {}).items():
        if descendant['evidence_files'].get(key) != after:
            raise ValueError('Storage owner compile pin was not applied: ' + key)
        if before is None:
            del descendant['evidence_files'][key]
        else:
            descendant['evidence_files'][key] = before
    for source, (before, after) in pins.items():
        key = _owner_pin_key(descendant, source)
        if descendant['evidence_files'][key] != after:
            raise ValueError('Owner pin was not revised: ' + source)
        descendant['evidence_files'][key] = before
    for name, expected in plan.context_pins.get(location, {}).items():
        if name in parent['evidence_files'] or descendant['evidence_files'].get(name) != expected:
            raise ValueError('Owner context addition pin was not added exactly: %s in %s' % (name, location))
        del descendant['evidence_files'][name]
    for name in (location, review_path):
        descendant['evidence_files'].pop(name, None)
    descendant.pop('binding_rename_review', None)
    inherited = parent.get('binding_rename_review')
    if inherited is not None:
        # The parent is itself a descendant: its own review stays pinned (checked below with every parent pin)
        # and only the name of the latest review moves.
        if not isinstance(inherited, str) or inherited not in parent['evidence_files']:
            raise ValueError('The parent manifest does not pin its own rename review: ' + location)
        descendant['binding_rename_review'] = inherited
    identity = lambda document: {k: v for k, v in document.items() if k not in ('functions', 'evidence_files')}
    if identity(descendant) != identity(parent):
        raise ValueError('Derived manifest differs from its parent beyond the reviewed change: ' + location)
    for name, sha in parent['evidence_files'].items():
        if descendant['evidence_files'].get(name) != sha:
            raise ValueError('Derived manifest changed a pinned evidence hash: %s in %s' % (name, location))
    # A pin the parent lacks is allowed only as evidence a reviewed rebind copied from its owner's manifest.
    rebound = plan.rebind_pins.get(location, {})
    for name in set(descendant['evidence_files']) - set(parent['evidence_files']):
        if name not in rebound or rebound[name] != descendant['evidence_files'][name]:
            raise ValueError('Derived manifest adds an unreviewed evidence pin: %s in %s' % (name, location))
    if set(descendant['functions']) != set(parent['functions']):
        raise ValueError('Derived manifest changed its function set: ' + location)
    for row_id, binding in descendant['functions'].items():
        if binding != parent['functions'][row_id] and not plan.rows.get(row_id):
            raise ValueError('Owner revision changed a binding record: ' + row_id)


def _undo_rebind(record, original, delta):
    """True when a rebound record's uses re-expressed back equal the original uses."""
    uses = [dict(u, addend=u['addend'] - delta) for u in record['references']]
    return uses == original['references']


def _manifest(plan, documents, parent_path, row_id, binding, review_path, review_sha, sources):
    parent_raw, parent = documents[parent_path]
    parent_sha = digest(parent_raw)
    if parent_path not in plan.manifests:
        document = copy.deepcopy(parent)
        for name, sha in ((parent_path, parent_sha), (review_path, review_sha)):
            if document['evidence_files'].get(name, sha) != sha:
                raise ValueError('Conflicting immutable provenance in ' + parent_path)
            document['evidence_files'][name] = sha
        document['binding_rename_review'] = review_path
        plan.manifests[parent_path] = ('evidence/rename_%s_%s.json' % (parent_sha[:12], review_sha[:12]), document)
    document = plan.manifests[parent_path][1]
    for source in sources:  # the owner records cite evidence their own manifests pin
        for name, sha in source.get('evidence_files', {}).items():
            if document['evidence_files'].get(name, sha) != sha:
                raise ValueError('Conflicting pinned evidence for a rebound owner: ' + name)
            document['evidence_files'][name] = sha
            plan.rebind_pins.setdefault(parent_path, {})[name] = sha
    canonical_keys(document['evidence_files'])  # never publish ambiguous aliases of one file
    document['functions'][row_id] = binding


def manifest_payload(document):
    return (json.dumps(document, indent=2) + '\n').encode()


def proof_fields(document, row_id):
    """bindings_sha256 / reference_evidence_sha256 exactly as match.ReferenceSnapshot reads them."""
    identity = {k: v for k, v in document.items() if k not in ('functions', 'evidence_files')}
    return dict(bindings_sha256=reference_digest(document['functions'][row_id]),
                reference_evidence_sha256=reference_digest(dict(files=document['evidence_files'],
                                                                identity_sha256=reference_digest(identity))))


PROVENANCE = ('bindings_path', 'bindings_sha256', 'reference_evidence_sha256')


def reissued_provenance(proof):
    """The binding provenance a re-issued row must verify with: its descendant manifest's fields."""
    return {key: proof[key] for key in PROVENANCE}


def expected_findings(result, changes, compiled_sha256=None, provenance=None):
    """Old comparator findings as they must read after the reviewed renames (evidence aside).

    compiled_sha256 is the expected contribution digest when a rebind re-expresses an addend
    (the only bytes a reviewed rename may change are those relocation fields).
    provenance ({bindings_path, bindings_sha256, reference_evidence_sha256} of the descendant
    manifest, as the re-issued proof records them) replaces the parent's binding provenance, so
    the fresh result must name exactly the re-issued manifest. Without it the binding digest is
    dropped from the comparison (legacy callers).
    """
    result = copy.deepcopy(result)
    if not changes and provenance is None:
        return result
    if provenance is None:
        result.pop('bindings_sha256', None)
    else:
        if set(provenance) != set(PROVENANCE):
            raise ValueError('Re-issued provenance names exactly ' + ', '.join(PROVENANCE))
        result.update(provenance)
    if not changes:  # owner-only re-issue: just the manifest provenance moves; every receipt is compared as is
        return result
    if compiled_sha256 is not None:
        result['compiled_sha256'] = compiled_sha256
    for receipt in result.get('references', []):
        if receipt['symbol'] in changes:
            new, delta = moved(changes[receipt['symbol']], receipt['addend'])
            receipt.update(symbol=new, addend=receipt['addend'] + delta)
        receipt.pop('evidence', None)
    # The receipt of a file-data owner names the cell; its address, extent, anchor and payload hash must stay.
    for receipt in result.get('data_checks', []):
        if _is_file_data(dict(data_profile=receipt.get('profile'))) and receipt['symbol'] in changes:
            receipt['symbol'] = changes[receipt['symbol']][0]
    # Byte-table receipts name their table label; a reviewed label rename is the only change they may show.
    for receipt in result.get('byte_table_checks', []):
        if isinstance(receipt, dict) and _is_label(receipt.get('symbol')) and receipt['symbol'] in changes:
            receipt['symbol'] = changes[receipt['symbol']][0]
    if 'indirect_call_checks' in result:    # the root of a rooted callback is one of the row's references
        result['indirect_call_checks'] = _rename_roots(result['indirect_call_checks'], {
            old: change[0] for old, change in changes.items() if not isinstance(change, Split)})
    checks = result.get('source_alias_checks')
    if isinstance(checks, dict):
        for old in changes:
            checks.pop(old, None)
        if not checks:
            result.pop('source_alias_checks')
    return result


def observed_findings(result, changes, provenance=None):
    """New comparator findings in the same normalized form (provenance as in expected_findings)."""
    result = copy.deepcopy(result)
    if not changes:
        return result
    if provenance is None:
        result.pop('bindings_sha256', None)
    for receipt in result.get('references', []):
        receipt.pop('evidence', None)
    checks = result.get('source_alias_checks')
    if isinstance(checks, dict):
        for new in [name for change in changes.values() for name in new_names(change)]:
            checks.pop(new, None)
        if not checks:
            result.pop('source_alias_checks')
    return result


def expected_contribution(section, changes, callee_names):
    """The before contribution with reviewed names and re-expressed addend fields applied."""
    import struct
    data = bytearray(section['data'])
    relocations = []
    for relocation in section['relocations']:
        name = relocation['symbol']
        if name in changes:
            addend = struct.unpack_from('<i', data, relocation['offset'])[0]
            new, delta = moved(changes[name], addend)
            if delta:
                struct.pack_into('<i', data, relocation['offset'], addend + delta)
            name = new
        elif name in callee_names:
            name = callee_names[name]
        relocations.append(dict(relocation, symbol=name))
    return dict(size=section['size'], flags=section['flags'], sha256=digest(bytes(data)), relocations=relocations)


def load_review(plan_item):
    """The plan names the review by path and sha256; it must be durable evidence."""
    if not isinstance(plan_item, dict) or set(plan_item) != {'path', 'sha256'}:
        raise ValueError('binding_review must name {path, sha256}')
    path = (ROOT / plan_item['path']).resolve()
    if not path.is_relative_to((ROOT / 'evidence').resolve()):
        raise ValueError('Binding rename reviews belong under evidence/')
    raw = path.read_bytes()
    if digest(raw) != plan_item['sha256']:
        raise ValueError('Binding rename review hash mismatch')
    return load_json(raw), raw


def parent_documents(review):
    """Raw bytes and parsed content of every manifest the review names."""
    paths = set()
    for item in review.get('bindings', {}).values():
        paths.add(item.get('bindings_path'))
        for spec in item.get('rebinds', {}).values():
            paths.add(spec.get('from', {}).get('bindings_path'))
    for item in review.get('owner_revisions', {}).values():
        for spec in (item.get('rows', {}) if isinstance(item, dict) else {}).values():
            paths.add(spec.get('bindings_path') if isinstance(spec, dict) else None)
    documents = {}
    for name in sorted(p for p in paths if isinstance(p, str)):
        path = (ROOT / name).resolve()
        if not path.is_relative_to((ROOT / 'evidence').resolve()):
            raise ValueError('Binding manifests must be repository evidence: ' + name)
        raw = path.read_bytes()
        documents[name] = (raw, load_json(raw))
    return documents
