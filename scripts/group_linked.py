"""Deterministic, receipt-only GROUP_LINKED candidate verifier.

GROUP_LINKED is deliberately separate from recovery.json.  Compiler relocation
fields are resolved only in private Python bytearrays; those buffers are never
written as objects, mapped executable, or run.
"""
from __future__ import annotations

import argparse
import copy
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import contextmanager
import hashlib
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import consistency as c  # noqa: E402
import depgraph  # noqa: E402
import evidence_keys as _evidence_keys  # noqa: E402
import match  # noqa: E402
from env import ROOT  # noqa: E402

OUT = ROOT / 'work' / 'a4'
MODULES = ('HERCULES.EXE', 'TITLE.DLL', 'ENG1.DLL', 'ENG3.DLL')
SCHEMA = 'hercules.group-linked.v1'
WITNESS_POLICY = 'proof-local-native-witness-v2-2026-12-05'
REVIEWED_IMPORT_ALIASES = {}
_IMPORT_LIBRARY_CACHE = {}
_BASE_UNIT_DEFINITIONS = c.unit_definitions
_BASE_EXTERNAL_PARTS = _evidence_keys.external_parts


class Refusal(ValueError):
    """A deterministic first proof blocker."""


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      default=lambda item: list(item) if isinstance(item, tuple) else str(item)).encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    return digest(Path(path).read_bytes())


def _group_linked_unit_definitions(module, source, flags, unit):
    """Add A4-only COFF contribution coordinates to shared consistency definitions."""
    definitions = _BASE_UNIT_DEFINITIONS(module, source, flags, unit)
    for symbol in unit.coff.symbols.values():
        if symbol['storage'] not in (c.EXTERNAL, c.STATIC) or symbol['type'] & 0x20:
            continue
        if symbol['section'] < 0 or symbol['name'].startswith('.'):
            continue
        if symbol['section'] == 0 and not symbol['value']:
            continue
        key = c.key_of(module, source, flags, symbol)
        found = definitions.get(key, ())
        if not found:
            continue
        section = symbol['section']
        contribution = ((module, source, tuple(flags), section) if section > 0 else
                        (module, source, tuple(flags), 'common', symbol['name']))
        contribution_size = unit.coff.sections[section - 1]['size'] if section > 0 else None
        for definition in found:
            definition.update(contribution=contribution,
                              offset=symbol['value'] if section > 0 else 0,
                              contribution_size=contribution_size)
    return definitions


def _group_linked_external_parts(name, base):
    """Resolve slash/case variants of SDK keys only inside the A4 verification scope."""
    exact = _BASE_EXTERNAL_PARTS(name, base)
    if exact is not None:
        return exact
    base_text = Path(base).as_posix().replace('\\', '/').rstrip('/')
    normalized_name = name.replace('\\', '/')
    prefix = base_text + '/'
    if not normalized_name.casefold().startswith(prefix.casefold()):
        return None
    return _evidence_keys._components(normalized_name[len(prefix):], '/', name)


@contextmanager
def _group_linked_sdk_key_paths():
    """Opt in to A4's historical mixed-slash SDK aliases during match.py verification."""
    original = _evidence_keys.external_parts
    _evidence_keys.external_parts = _group_linked_external_parts
    try:
        yield
    finally:
        _evidence_keys.external_parts = original


def _enrich_group_linked_images(evidence):
    """Keep import provenance and native relocation kinds local to the A4 checker."""
    for image in evidence.images.values():
        raw = image.pe.pe
        entries = [entry for block in getattr(raw, 'DIRECTORY_ENTRY_BASERELOC', [])
                   for entry in block.entries if entry.type]
        fixup_types = {entry.rva: entry.type for entry in entries}
        if len(fixup_types) != len(entries):
            raise Refusal('duplicate native relocation field')
        image.fixup_types = fixup_types
        image.import_identities = {}
        for entry in getattr(raw, 'DIRECTORY_ENTRY_IMPORT', []):
            dll = entry.dll.decode('ascii', 'replace') if isinstance(entry.dll, bytes) else str(entry.dll)
            for item in entry.imports:
                slot = item.address - image.base
                name = item.name.decode('ascii') if item.name else None
                image.import_identities[slot] = dict(
                    dll=dll, name=name, ordinal=item.ordinal if name is None else None)


def _group_linked_payload_local(image, base, definition):
    """Reuse consistency's payload comparison and apply A4's native-kind requirement."""
    reason = c.payload_local(image, base, definition)
    if reason or not image.relocated:
        return reason
    if any(image.fixup_types.get(base + reference['offset']) != c.HIGHLOW
           for reference in definition['refs']):
        return 'payload fixup relocation kind differs'
    return None


def key_text(key):
    return canonical(key).decode('ascii')


def key_from_text(value):
    def freeze(item):
        return tuple(freeze(part) for part in item) if isinstance(item, list) else item
    return freeze(json.loads(value))


def node_function(row_id):
    return 'F|' + row_id


def node_data(key):
    return 'D|' + key_text(key)


def group_id(module, members, data_keys):
    body = dict(module=module, members=sorted(members), data_keys=sorted(key_text(k) for k in data_keys))
    return 'GL-' + module.replace('.', '-').replace('_', '-') + '-' + digest(canonical(body))[:16]


def seal_certificate(value):
    result = dict(value)
    result.setdefault('witness_policy', WITNESS_POLICY)
    result.pop('certificate_sha256', None)
    result['certificate_sha256'] = digest(canonical(result))
    return result


def certificate_hash_valid(certificate):
    claimed = certificate.get('certificate_sha256')
    unsigned = dict(certificate)
    unsigned.pop('certificate_sha256', None)
    return isinstance(claimed, str) and claimed == digest(canonical(unsigned))


def _cert_dependencies(certificate):
    return sorted({row['group_id'] for row in certificate.get('predecessors', [])})


def verify_certificate_dag(certificates, current_fingerprint, verify_one=None):
    """Validate certificate hashes, acyclicity, freshness, and transitive dependencies.

    ``verify_one`` independently re-derives a group's proof from the current-run
    compiler snapshot.  It is called only after every predecessor has passed.
    """
    if not callable(verify_one):
        raise Refusal('independent certificate re-verification callback required')
    by_id = {}
    for certificate in certificates:
        if (certificate.get('schema') != SCHEMA or not certificate_hash_valid(certificate) or
                certificate.get('witness_policy') != WITNESS_POLICY):
            raise Refusal('stale predecessor certificate: certificate hash/schema')
        ident = certificate.get('group_id')
        if not ident or ident in by_id:
            raise Refusal('stale predecessor certificate: duplicate or missing group id')
        by_id[ident] = certificate
    adjacency = {ident: set() for ident in by_id}
    for ident, certificate in by_id.items():
        for predecessor in certificate.get('predecessors', []):
            dependency = predecessor['group_id']
            if dependency not in by_id:
                raise Refusal('stale predecessor certificate: missing dependency ' + dependency)
            adjacency[ident].add(dependency)
    for component in depgraph.components(adjacency):
        if len(component) > 1 or (component and component[0] in adjacency[component[0]]):
            raise Refusal('cyclic predecessor-certificate anchor: ' + ', '.join(component))
    for ident, certificate in by_id.items():
        for predecessor in certificate.get('predecessors', []):
            dependency = predecessor['group_id']
            if predecessor.get('certificate_sha256') != by_id[dependency].get('certificate_sha256'):
                raise Refusal('stale predecessor certificate: dependency hash changed for ' + dependency)
    done, active, ordered = set(), set(), []

    def visit(ident):
        if ident in active:
            raise Refusal('cyclic predecessor-certificate anchor: ' + ident)
        if ident in done:
            return
        active.add(ident)
        for predecessor in sorted(adjacency[ident]):
            visit(predecessor)
        active.remove(ident)
        done.add(ident)
        ordered.append(by_id[ident])

    for ident in sorted(by_id):
        visit(ident)
    valid = {}
    for certificate in ordered:
        ident = certificate['group_id']
        if certificate.get('input_fingerprint') != current_fingerprint:
            raise Refusal('stale predecessor certificate: inputs changed for ' + ident)
        for predecessor in _cert_dependencies(certificate):
            if predecessor not in valid:
                raise Refusal('stale predecessor certificate: invalid dependency ' + predecessor)
        if not verify_one(certificate, valid):
            raise Refusal('stale predecessor certificate: independent re-verification failed for ' + ident)
        valid[ident] = certificate
    return valid


class _CompileRoot:
    """Keep the existing VC5 compiler's disposable objects below the receipt directory."""
    def __init__(self, repository, scratch):
        self.repository = repository
        self.scratch = scratch

    def __truediv__(self, value):
        if str(value).replace('\\', '/').strip('/') == 'build/match':
            return self.scratch
        return self.repository / value

    def __fspath__(self):
        return os.fspath(self.repository)

    def resolve(self):
        return self.repository.resolve()


def gather_fresh(output_dir, jobs=4):
    """Run consistency.gather once, retaining its fresh object units and exact call count."""
    output_dir.mkdir(parents=True, exist_ok=True)
    compiler_dir = output_dir / 'compiler'
    if compiler_dir.exists():
        import shutil
        if not compiler_dir.resolve().is_relative_to((ROOT / 'work').resolve()):
            raise Refusal('compiler scratch escaped work/')
        shutil.rmtree(compiler_dir)
    compiler_dir.mkdir(parents=True, exist_ok=True)
    units, unit_lock, call_lock = {}, threading.Lock(), threading.Lock()
    calls = {'compiler_calls': 0, 'by_profile': Counter()}
    thread_profile = threading.local()
    original_unit = c.compile_unit
    original_unit_definitions = c.unit_definitions
    original_subprocess_run = match.subprocess.run
    original_root = match.ROOT

    def capture_unit(source, flags):
        profile = (source, tuple(flags))
        previous = getattr(thread_profile, 'profile', None)
        thread_profile.profile = profile
        try:
            result = original_unit(source, flags)
            with unit_lock:
                units[profile] = result
            return result
        finally:
            thread_profile.profile = previous

    def count_run(*args, **kwargs):
        with call_lock:
            calls['compiler_calls'] += 1
            profile = getattr(thread_profile, 'profile', None)
            if profile is not None:
                calls['by_profile'][profile] += 1
            if calls['compiler_calls'] % 100 == 0:
                print('fresh compiler calls:', calls['compiler_calls'], flush=True)
        return original_subprocess_run(*args, **kwargs)

    c.compile_unit = capture_unit
    c.unit_definitions = _group_linked_unit_definitions
    match.subprocess.run = count_run
    match.ROOT = _CompileRoot(ROOT, compiler_dir)
    try:
        evidence = c.gather(jobs=jobs)
        _enrich_group_linked_images(evidence)
    finally:
        c.compile_unit = original_unit
        c.unit_definitions = original_unit_definitions
        match.subprocess.run = original_subprocess_run
        match.ROOT = original_root
    return evidence, units, calls['compiler_calls'], dict(calls['by_profile'])


def accepted_function_anchors(evidence, ledger, strict_verified_ids=(), consistency_result=None):
    """Only strict rows freshly verified in this run may anchor implementations."""
    statuses = {row['id']: row['status'] for row in ledger}
    strict_verified_ids = set(strict_verified_ids)
    consistency_result = consistency_result or {}
    blocked = set(consistency_result.get('accepted_failing', ())) | set(
        consistency_result.get('accepted_disagreement', ()))
    blocked.update(evidence.scope.get('independence_failed_rows', {}))
    found = defaultdict(list)
    for key, entries in evidence.functions.items():
        if key in evidence.anchor_conflicts:
            continue
        if any(row_id in blocked and statuses.get(row_id) in c.ACCEPTED | {'LINKED_MATCH'}
               for _, row_id, _ in entries):
            continue
        for rva, row_id, equal in entries:
            if (equal and statuses.get(row_id) in c.ACCEPTED | {'LINKED_MATCH'}
                    and row_id in strict_verified_ids and row_id not in blocked):
                found[key].append(dict(rva=rva, size=next((r['size'] for r in ledger if r['id'] == row_id), 0),
                                       kind='function', row=row_id, authority='accepted strict row'))
    out = {}
    for key, records in found.items():
        addresses = {record['rva'] for record in records}
        if len(addresses) == 1:
            out[key] = sorted(records, key=lambda record: record['row'])[0]
    return out


def accepted_anchor_closure(evidence, ledger, strict_verified_ids, consistency_result):
    """Return usable strict anchors and per-key reasons for an unverified closure."""
    by_id = {row['id']: row for row in ledger}
    blocked_ids = set(consistency_result.get('accepted_failing', ())) | set(
        consistency_result.get('accepted_disagreement', ()))
    blocked_ids.update(evidence.scope.get('independence_failed_rows', {}))
    verified = set(strict_verified_ids)
    anchors = accepted_function_anchors(evidence, ledger, verified, consistency_result)
    failures = {}
    for key, entries in evidence.functions.items():
        accepted = [rid for _, rid, _ in entries if rid in by_id and
                    by_id[rid]['status'] in c.ACCEPTED | {'LINKED_MATCH'}]
        if not accepted or key in anchors:
            continue
        independent_errors = evidence.scope.get('independence_failed_rows', {})
        if any(rid in independent_errors for rid in accepted):
            reason = next(independent_errors[rid] for rid in accepted if rid in independent_errors)
        elif any(rid in blocked_ids for rid in accepted):
            reason = 'accepted row failed fresh consistency evaluation'
        elif any(rid not in verified for rid in accepted):
            reason = 'accepted row was not freshly strict-verified'
        else:
            reason = 'accepted row is not instruction-equal in this collection'
        failures[key] = reason
    return anchors, failures


def prepare_binding_witnesses(evidence, ledger, units):
    """Freeze accepted records once per fresh collection; never an acceptance cache."""
    snapshot = match.ReferenceSnapshot(_original_evidence_root())
    bindings = {}
    with _group_linked_sdk_key_paths():
        for row in ledger:
            if row['status'] == 'FUNCTION_MATCH_RELOCATED':
                bindings[row['id']], _, _ = match.reference_inputs(
                    row['proof']['bindings_path'], row, snapshot=snapshot)
    snapshot.assert_unchanged()
    evidence.binding_witnesses = bindings
    evidence.witness_units = units
    evidence.proof_local_cache = {}


def prune_dependent_binding_anchors(evidence, ledger, units, selected_ids=()):
    """Apply existing binding/extent rules to this proof's selected pending closure.

    The default preparation pass has no selected callers. It still rejects
    minimum extents and unsupported records. Strict matching is unchanged.
    """
    selected_ids = set(selected_ids)
    selected = [row for row in ledger if row['id'] in selected_ids and
                row['status'] not in c.ACCEPTED | {'LINKED_MATCH'}]
    votes = defaultdict(list)
    # The scoped copy has already lost selection-independent bad anchors.
    # Keep their reasons and transitive failures; a second pass cannot erase them.
    bad_rows = dict(evidence.scope.get('independence_failed_rows', {}))
    rejected = dict(evidence.scope.get('excluded_binding_anchors', {}))
    evidence.witness_units = units
    if not hasattr(evidence, 'binding_witnesses'):
        prepare_binding_witnesses(evidence, ledger, units)

    def overlap(row, spans):
        for at, size in spans:
            if type(at) is not int or type(size) is not int or at < 0 or size <= 0:
                return 'unsupported native identity extent'
            for other in selected:
                if module_identity(other['target']) != module_identity(row['target']):
                    continue
                start = int(other['rva'], 0)
                if at < start + other['size'] and start < at + size:
                    return 'native identity witness overlaps selected caller ' + other['id']
        return None

    with _group_linked_sdk_key_paths():
        for row in ledger:
            if row['status'] != 'FUNCTION_MATCH_RELOCATED':
                continue
            binding = evidence.binding_witnesses[row['id']]
            for name, record in binding.get('symbols', {}).items():
                if record.get('kind') not in ('data', 'bss'):
                    continue
                keys, reason = binding_record_keys(evidence, row, name, record)
                spans = []
                try:
                    if record.get('data_profile') == 'file-data-owner-v1':
                        from file_data_owner import anchor_spans
                        spans.extend(anchor_spans(record))
                        if record['file_data'].get('extent_claim') != 'exact':
                            reason = 'accepted data record proves only a minimum native extent'
                    if record.get('kind') == 'bss' or 'identity' in record:
                        identity = record['identity']
                        spans.append((identity['rva'], identity['size']))
                    if record.get('owner_storage') == 'complete-owner-member-v1':
                        from member_storage import profile
                        _, member = profile(record, name)
                        identity = member['identity']
                        spans.append((identity['rva'], identity['size']))
                    if 'fixed_disp32' in record:
                        boundary = record['fixed_disp32']['boundary']
                        spans.append((boundary['rva'], boundary['size']))
                    reason = reason or overlap(row, spans)
                except (KeyError, TypeError, ValueError):
                    reason = reason or 'unsupported native identity provenance'
                for key in keys:
                    votes[key].append(dict(row=row['id'], reason=reason, spans=spans))
                if reason:
                    bad_rows[row['id']] = reason + ': ' + name
            for callback in binding.get('indirect_calls', []):
                if callback.get('profile') in ('fixed-slot-v1', 'opaque-indirect-call-v1', 'opaque-tail-jump-v1'):
                    continue  # These have separate reviewed fixed-base inventories, not rooted witnesses.
                from callback_transfer import identity_span
                _, reason = binding_record_keys(evidence, row, callback.get('root'), {})
                reason = reason or overlap(row, [identity_span(callback)])
                if reason:
                    bad_rows[row['id']] = reason + ': callback identity'
    for key, records in votes.items():
        if any(record['reason'] is None for record in records):
            continue
        anchor = evidence.anchors.pop(key, None)
        reason = records[0]['reason']
        rejected[key_text(key)] = dict(reason=reason, records=records)
        evidence.anchor_conflicts.setdefault(key, dict(reason=reason, category='independence', records=records))
        if anchor is not None:
            evidence.opaque_pins.append(((key[0], 'excluded GROUP_LINKED witness', key_text(key)),
                                         anchor['rva'], anchor['size']))
    # Invalidate accepted implementation anchors through both calls and data
    # pointer payloads. An old accepted status is never an independence waiver.
    accepted_ids = {row['id'] for row in ledger if row['status'] in c.ACCEPTED | {'LINKED_MATCH'}}
    while True:
        added = {}
        for rid in sorted(accepted_ids - bad_rows.keys()):
            todo = [ref['key'] for ref in evidence.rows.get(rid, {}).get('refs', [])]
            seen = set()
            while todo:
                key = todo.pop()
                if key in seen:
                    continue
                seen.add(key)
                if key_text(key) in rejected:
                    added[rid] = 'depends on excluded data identity: ' + key_text(key)
                    break
                if any(target in bad_rows for _, target, _ in evidence.functions.get(key, [])):
                    added[rid] = 'depends on non-independent accepted function: ' + key_text(key)
                    break
                for definition in evidence.definitions.get(key, []):
                    todo.extend(ref['key'] for ref in definition.get('refs') or [])
        if not added:
            break
        bad_rows.update(added)
    evidence.scope['excluded_binding_anchors'] = rejected
    evidence.scope['independence_failed_rows'] = bad_rows


def module_identity(target):
    """The same module identity for pruning, inventory and closure-cache inputs."""
    return Path(target).name


def binding_data_key(evidence, row, name, record=None):
    """Resolve from the actual COFF unit, including pre-member-rewrite names."""
    if record and record.get('owner_storage') == 'complete-owner-member-v1':
        from member_storage import profile
        owner, _ = profile(record, name)
        # consistency.binding_records uses scope_name=owner['symbol']; its
        # freshly qualified member interface rewrites this to a module external.
        return module_identity(row['target']), owner['symbol']
    if not hasattr(evidence, 'witness_units'):
        raise Refusal('accepted binding COFF units are not prepared')
    unit = evidence.witness_units.get((row['source'], tuple(row['flags'])))
    symbol = unit.unique(name) if unit is not None else None
    if symbol is None:
        raise Refusal('accepted binding key unresolved: ' + row['id'] + ': ' + name)
    return c.key_of(module_identity(row['target']), row['source'], row['flags'], symbol)


def binding_record_keys(evidence, row, name, record):
    """Resolve one record, or retain conservative refusal-only linker keys."""
    try:
        return [binding_data_key(evidence, row, name, record)], None
    except (Refusal, KeyError, TypeError, ValueError) as error:
        # key_of has exactly these external/file-local forms. These candidates
        # never grant an anchor: they retain the failed vote and dependency edge
        # when the actual COFF symbol is missing or ambiguous.
        owner = record.get('owner')
        owner_name = owner.get('symbol') if isinstance(owner, dict) else None
        names = {n for n in (name, owner_name) if isinstance(n, str)}
        keys = {(module_identity(row['target']), n) for n in names}
        keys.update((module_identity(row['target']), row['source'], tuple(row['flags']), n) for n in names)
        reason = 'accepted binding key unresolved: ' + row['id'] + ': ' + str(name) + ': ' + str(error)
        return sorted(keys, key=key_text), reason


def _reference_closure_inventory(evidence, ledger):
    """Index the existing collector once; no compiles or native identity inference."""
    if not hasattr(evidence, 'binding_witnesses') or not hasattr(evidence, 'witness_units'):
        raise Refusal('accepted binding witnesses and COFF units are not prepared')
    missing = {r['id'] for r in ledger if r['status'] == 'FUNCTION_MATCH_RELOCATED'} - evidence.binding_witnesses.keys()
    if missing:
        raise Refusal('accepted binding witness records are not prepared: ' + sorted(missing)[0])
    # Detect changed records and collected references, including mutations between
    # snapshot phases. Never cache an empty inventory from missing preparation.
    signature = digest(canonical(dict(
        bindings=evidence.binding_witnesses,
        rows=[(rid, row.get('refs', ())) for rid, row in sorted(evidence.rows.items())],
        definitions=[(key, [d.get('refs') for d in definitions])
                     for key, definitions in sorted(evidence.definitions.items(), key=lambda item: key_text(item[0]))],
        functions=sorted(evidence.functions.items(), key=lambda item: key_text(item[0])),
        ledger=[(r['id'], module_identity(r['target']), r['rva'], r['size'], r['status']) for r in ledger])))
    previous = getattr(evidence, 'reference_closure_inventory', None)
    if previous is not None and previous['signature'] == signature:
        return previous
    evidence.proof_local_cache = {}
    by_id = {row['id']: row for row in ledger}
    pending = {rid for rid, row in by_id.items() if row['status'] not in c.ACCEPTED | {'LINKED_MATCH'}}
    row_edges, row_keys = {}, {}
    for rid in by_id:
        keys, todo, targets = set(), [ref['key'] for ref in evidence.rows.get(rid, {}).get('refs', ())], set()
        while todo:
            key = todo.pop()
            if key in keys:
                continue
            keys.add(key)
            targets.update(target for _, target, _ in evidence.functions.get(key, ()))
            for definition in evidence.definitions.get(key, ()):
                todo.extend(ref['key'] for ref in definition.get('refs') or ())
        row_edges[rid], row_keys[rid] = targets, keys
    witnesses, witness_edges, data_witnesses = [], defaultdict(set), defaultdict(set)
    for rid, binding in evidence.binding_witnesses.items():
        row = by_id[rid]
        records = [(name, record) for name, record in binding.get('symbols', {}).items()
                   if record.get('kind') in ('data', 'bss')]
        records += [('callback identity', callback) for callback in binding.get('indirect_calls', ())
                    if callback.get('profile') not in ('fixed-slot-v1', 'opaque-indirect-call-v1', 'opaque-tail-jump-v1')]
        for name, record in records:
            spans = []
            try:
                if record.get('data_profile') == 'file-data-owner-v1':
                    from file_data_owner import anchor_spans
                    spans.extend(anchor_spans(record))
                if 'identity' in record:
                    spans.append((record['identity']['rva'], record['identity']['size']))
                if record.get('owner_storage') == 'complete-owner-member-v1':
                    from member_storage import profile
                    _, member = profile(record, name)
                    identity = member['identity']
                    spans.append((identity['rva'], identity['size']))
                if 'fixed_disp32' in record:
                    boundary = record['fixed_disp32']['boundary']
                    spans.append((boundary['rva'], boundary['size']))
                if any(type(at) is not int or type(size) is not int or at < 0 or size <= 0 for at, size in spans):
                    spans = []
            except (KeyError, TypeError, ValueError):
                # The base pruner retains this unsupported record's exclusion;
                # its key and digest must still participate in the closure.
                spans = []
            hosts = {other for other in pending if module_identity(by_id[other]['target']) == module_identity(row['target']) and
                     any(at < int(by_id[other]['rva'], 0) + by_id[other]['size'] and
                         int(by_id[other]['rva'], 0) < at + size for at, size in spans)}
            witness_edges[rid].update(hosts)
            key_name = record.get('root') if name == 'callback identity' else name
            data_keys, resolution_error = binding_record_keys(evidence, row, key_name, record)
            if name == 'callback identity':
                data_keys = [None]
            for data_key in data_keys:
                if data_key is not None:
                    data_witnesses[data_key].update(hosts)
                witness = dict(row=rid, symbol=name, record_sha256=digest(canonical(record)),
                               spans=[list(span) for span in spans], pending_hosts=sorted(hosts),
                               data_key=key_text(data_key) if data_key is not None else None)
                if resolution_error:
                    witness['resolution_error'] = resolution_error
                witnesses.append(witness)
    graph = {rid: row_edges[rid] | witness_edges[rid] |
             set().union(*(data_witnesses[key] for key in row_keys[rid])) for rid in by_id}
    components = depgraph.components(graph)
    cycles = [set(component) for component in components
              if len(component) > 1 or component[0] in graph[component[0]]]
    result = dict(signature=signature, rows=by_id, pending=pending, row_edges=row_edges, row_keys=row_keys,
                  witnesses=witnesses, cycles=cycles,
                  hosts={host for item in witnesses for host in item['pending_hosts']})
    evidence.reference_closure_inventory = result
    return result


def proof_reference_closure(group, evidence, ledger, group_anchors=None):
    """Calls, jumps, payloads, accepted bodies and rederived predecessor closures.

    Witness edges detect cycles back to this proof's pending assumptions; they
    never turn unrelated native code into an implementation dependency.
    """
    inventory = _reference_closure_inventory(evidence, ledger)
    by_id, pending = inventory['rows'], inventory['pending']
    group_anchors = group_anchors or {}
    rows, keys, todo, predecessors = set(), set(group.get('data_keys', ())), list(group['members']), {}
    seen_keys = set()
    while todo or keys - seen_keys:
        if todo:
            rid = todo.pop()
            if rid in rows:
                continue
            if rid not in by_id:
                raise Refusal('stale predecessor certificate: unknown closure row ' + rid)
            rows.add(rid)
            todo.extend(inventory['row_edges'][rid])
            keys.update(inventory['row_keys'][rid])
        else:
            key = next(iter(keys - seen_keys))
            seen_keys.add(key)
            todo.extend(rid for _, rid, _ in evidence.functions.get(key, ()))
            for definition in evidence.definitions.get(key, ()):
                keys.update(ref['key'] for ref in definition.get('refs') or ())
            anchor = group_anchors.get(key, {})
            if anchor.get('predecessor'):
                closure = anchor.get('reference_closure')
                if (not isinstance(closure, dict) or closure.get('policy') != WITNESS_POLICY or
                        closure.get('sha256') != digest(canonical({k: v for k, v in closure.items() if k != 'sha256'}))):
                    raise Refusal('stale predecessor certificate: missing or changed witness closure')
                predecessors[anchor['predecessor']] = closure['sha256']
                todo.extend(closure['rows'])
                keys.update(key_from_text(k) for k in closure['data_keys'])
    cycle_rows = set().union(*(component & pending for component in inventory['cycles']
                              if component & rows & pending))
    witnesses = [item for item in inventory['witnesses'] if item['row'] in rows or
                 item['data_key'] is not None and key_from_text(item['data_key']) in keys]
    closure = dict(policy=WITNESS_POLICY, rows=sorted(rows), data_keys=sorted(key_text(k) for k in keys),
                   selected_pending_rows=sorted((rows & pending) | cycle_rows),
                   witness_cycle_rows=sorted(cycle_rows), predecessors=predecessors,
                   reference_sha256=digest(canonical({rid: dict(
                       source=by_id[rid].get('source'), flags=by_id[rid].get('flags'),
                       rva=by_id[rid].get('rva'), size=by_id[rid].get('size'),
                       refs=evidence.rows.get(rid, {}).get('refs', ())) for rid in sorted(rows)})),
                   witnesses=witnesses)
    closure['sha256'] = digest(canonical(closure))
    return closure


def proof_local_anchors(group, evidence, ledger, units, group_anchors):
    if not hasattr(evidence, 'strict_verified_ids') or not hasattr(evidence, 'strict_verification_errors'):
        raise Refusal('fresh strict anchor verification context required')
    closure = proof_reference_closure(group, evidence, ledger, group_anchors)
    unresolved = [w['resolution_error'] for w in closure['witnesses'] if w.get('resolution_error')]
    if unresolved:
        raise Refusal(unresolved[0])
    missing = sorted({w['row'] for w in closure['witnesses']} - set(evidence.strict_verified_ids))
    if missing:
        raise Refusal('accepted binding owner not freshly strict-verified: ' + missing[0])
    selected = tuple(closure['selected_pending_rows'])
    # Only overlap outcomes affect pruning/evaluation. Other closure inputs are
    # still pinned in each proof, and independently rederived on certificate use.
    inventory = evidence.reference_closure_inventory
    hosts = inventory['hosts']
    cache_key = (inventory['signature'], tuple(sorted(set(selected) & hosts)),
                 tuple(sorted(evidence.strict_verified_ids)), digest(canonical(evidence.strict_verification_errors)))
    cache = evidence.proof_local_cache
    if cache_key not in cache:
        scoped = copy.copy(evidence)
        scoped.anchors, scoped.anchor_conflicts = dict(evidence.anchors), dict(evidence.anchor_conflicts)
        scoped.opaque_pins, scoped.scope = list(evidence.opaque_pins), dict(evidence.scope)
        prune_dependent_binding_anchors(scoped, ledger, units, selected)
        result = c.evaluate(scoped)
        anchors, failures = accepted_anchor_closure(scoped, ledger, evidence.strict_verified_ids, result)
        for key, entries in evidence.functions.items():
            errors = [evidence.strict_verification_errors[rid] for _, rid, _ in entries
                      if rid in evidence.strict_verification_errors]
            if errors and key not in anchors:
                failures[key] = 'strict re-verification failed: ' + errors[0]
        cache[cache_key] = scoped, result, anchors, failures
    scoped, result, anchors, failures = cache[cache_key]
    # A predecessor was independent for its own selection. Recheck that
    # independence in the consumer's larger closure before borrowing it.
    failed_rows = set(scoped.scope['independence_failed_rows'])
    failed_rows.update(result.get('accepted_failing', ()))
    failed_rows.update(result.get('accepted_disagreement', ()))
    for anchor in group_anchors.values():
        if anchor.get('predecessor') not in closure['predecessors']:
            continue
        prior = anchor['reference_closure']
        bad = sorted(set(prior['rows']) & failed_rows)
        bad_keys = sorted(key for key in prior['data_keys'] if
                          scoped.anchor_conflicts.get(key_from_text(key), {}).get('category') == 'independence')
        if bad or bad_keys:
            raise Refusal('predecessor certificate has a non-independent witness in consumer closure: ' +
                          anchor['predecessor'] + ': ' + (bad[0] if bad else bad_keys[0]))
    return scoped, result, anchors, failures, closure


def required_accepted_anchor_rows(evidence, ledger):
    """Accepted rows whose function entries are actually referenced by this collection."""
    rows_by_id = {row['id']: row for row in ledger}
    pending_ids = {row['id'] for row in ledger
                   if row['status'] not in c.ACCEPTED | {'LINKED_MATCH'}}
    referenced, data_todo, seen_data = set(), [], set()
    for rid in pending_ids:
        rowdata = evidence.rows.get(rid, {})
        for ref in rowdata.get('refs', ()):
            if ref.get('function') and not ref.get('name', '').startswith('__imp_'):
                referenced.add(ref['key'])
            elif not ref.get('function') and not ref.get('name', '').startswith('__imp_'):
                data_todo.append(ref['key'])
    while data_todo:
        key = data_todo.pop()
        if key in seen_data:
            continue
        seen_data.add(key)
        for definition in evidence.definitions.get(key, ()):
            for ref in definition.get('refs') or ():
                if ref.get('function') and not ref.get('name', '').startswith('__imp_'):
                    referenced.add(ref['key'])
                elif not ref.get('function') and not ref.get('name', '').startswith('__imp_'):
                    data_todo.append(ref['key'])
    accepted = {row['id']: row for row in match.accepted_rows(ledger)}
    for row in ledger:
        if row['status'] == 'LINKED_MATCH':
            accepted.setdefault(row['id'], row)  # Keep a freshly verifiable retained RAW alternative.
    required = set()
    for key in referenced:
        for _, rid, _ in evidence.functions.get(key, ()):
            if rid in accepted:
                required.add(rid)
    # Freshly verify the accepted implementation closure too, not only its
    # first function entry. Payload references are already part of this index.
    inventory = _reference_closure_inventory(evidence, ledger)
    # Data/bss records and callback witnesses also need their provider rows
    # freshly verified, even when no member calls that provider function.
    keys = set().union(*(inventory['row_keys'][rid] for rid in pending_ids))
    processed = set()
    while True:
        todo = required - processed
        if not todo:
            owners = {w['row'] for w in inventory['witnesses'] if w['data_key'] is not None
                      and key_from_text(w['data_key']) in keys}
            new = (owners & accepted.keys()) - required
            if not new:
                break
            required.update(new)
            todo = new
        for rid in todo:
            processed.add(rid)
            keys.update(inventory['row_keys'][rid])
            required.update(target for target in inventory['row_edges'][rid] if target in accepted)
    return [accepted[rid] for rid in sorted(required)]


def verify_accepted_anchor_rows(rows):
    """Run match.py's strict verifier once for the required accepted-anchor closure."""
    if not rows:
        return set(), 0, {}
    calls = {'count': 0}
    original_run = match.subprocess.run

    def count_run(*args, **kwargs):
        calls['count'] += 1
        return original_run(*args, **kwargs)

    match.subprocess.run = count_run
    try:
        verified, failures = set(), {}
        profiles = defaultdict(list)
        for row in rows:
            profiles[(row['source'], tuple(row['flags']))].append(row)
        for profile in sorted(profiles):
            members = profiles[profile]
            try:
                with _group_linked_sdk_key_paths():
                    results, _ = match.verify_rows(members, original_root=_original_evidence_root())
                verified.update(result['id'] for result in results)
            except Exception as error:
                reason = str(error).splitlines()[0]
                failures.update((row['id'], reason) for row in members)
        return verified, calls['count'], failures
    finally:
        match.subprocess.run = original_run


def verify_linked_anchor_rows(rows, output_dir):
    """Use the existing fresh natural-link verifier, never a binding-name shortcut."""
    import linked
    rows = [row for row in rows if row['status'] == 'LINKED_MATCH']
    verified, failures, reports = set(), {}, {}
    calls = 0
    original_run = match.subprocess.run

    def count_run(command, *args, **kwargs):
        nonlocal calls
        if Path(command[0]).name.casefold() == 'cl.exe':
            calls += 1
        return original_run(command, *args, **kwargs)

    match.subprocess.run = count_run
    try:
        for module in sorted({Path(row['target']).name for row in rows}):
            members = [row for row in rows if Path(row['target']).name == module]
            build_dir = output_dir / 'linked-anchors' / Path(module).stem.lower()
            try:
                # LINKED_MATCH proves the complete raw function extent, its
                # source and mapped identity in a fresh natural link. Its
                # whole-image digest is a reproducibility diagnostic, not an
                # acceptance condition (linked.SCOPE; docs/group_proofs.md 2,5).
                # Historical promotions can even retain different image pins
                # within one module. Keep reporting that drift; freshly check
                # every anchor and its independent closure below as before.
                linked.verify(module, out=build_dir,
                              original_root=_original_evidence_root())
                report = json.loads((build_dir / 'report.json').read_bytes())
                verified.update(row['id'] for row in members)
                reports[module] = report
            except (SystemExit, OSError, ValueError) as error:
                failures.update((row['id'], 'fresh LINKED_MATCH verification failed: ' + str(error))
                                for row in members)
    finally:
        match.subprocess.run = original_run
    return verified, calls, failures, reports


def _row_status(evidence, rid, ledger_by_id):
    if rid in evidence.rows:
        return 'instruction-equal'
    return 'not instruction-equal: ' + evidence.refused.get(rid, 'candidate absent')


def _function_index(evidence):
    index = defaultdict(list)
    for key, entries in evidence.functions.items():
        for rva, rid, equal in entries:
            index[key].append(dict(row=rid, rva=rva, equal=equal))
    return index


def candidate_graph(evidence, ledger):
    """Fresh SCCs from collected rows and typed data-pointer dependencies."""
    by_id = {row['id']: row for row in ledger}
    fn_index = _function_index(evidence)
    accepted_data = {key for key, anchor in evidence.anchors.items() if anchor.get('kind') == 'data'}
    module_nodes, node_rows, node_keys = {}, {}, {}
    all_groups = []
    for module in sorted(evidence.images):
        adjacency = {}
        for row in ledger:
            if Path(row['target']).name != module or row['status'] in c.ACCEPTED | {'LINKED_MATCH'}:
                continue
            node = node_function(row['id'])
            adjacency[node] = set()
            node_rows[node] = row['id']
        # A data node is included only when a pending row reaches it and no accepted
        # exact-size binding already makes it a terminal external anchor.
        needed_data = set()

        def add_data(key, seen):
            if key in accepted_data or key in seen:
                return
            definitions = evidence.definitions.get(key, [])
            if not definitions:
                return
            seen.add(key)
            needed_data.add(key)
            for definition in definitions:
                if definition.get('refs') is None:
                    continue
                for pointer in definition['refs']:
                    if not pointer.get('function'):
                        add_data(pointer['key'], seen)

        for node, rid in list(node_rows.items()):
            if node not in adjacency or rid not in evidence.rows:
                continue
            rowdata = evidence.rows[rid]
            for ref in rowdata['refs']:
                if not ref['function'] and not ref['name'].startswith('__imp_'):
                    add_data(ref['key'], set())
        for key in sorted(needed_data, key=key_text):
            node = node_data(key)
            adjacency[node] = set()
            node_keys[node] = key
        for node, rid in list(node_rows.items()):
            if node not in adjacency or rid not in evidence.rows:
                continue
            for ref in evidence.rows[rid]['refs']:
                if ref['function']:
                    targets = [item['row'] for item in fn_index.get(ref['key'], [])
                               if item['row'] in node_rows.values() and by_id[item['row']]['status'] not in c.ACCEPTED | {'LINKED_MATCH'}]
                    if len(targets) == 1:
                        adjacency[node].add(node_function(targets[0]))
                elif not ref['name'].startswith('__imp_') and ref['key'] in needed_data:
                    adjacency[node].add(node_data(ref['key']))
        for key in needed_data:
            source_node = node_data(key)
            for definition in evidence.definitions.get(key, []):
                for pointer in definition.get('refs') or []:
                    target = pointer['key']
                    if pointer.get('function'):
                        targets = [item['row'] for item in fn_index.get(target, [])
                                   if item['row'] in node_rows.values() and by_id[item['row']]['status'] not in c.ACCEPTED | {'LINKED_MATCH'}]
                        if len(targets) == 1:
                            adjacency[source_node].add(node_function(targets[0]))
                    elif target in needed_data:
                        adjacency[source_node].add(node_data(target))
        components = depgraph.components(adjacency)
        component_of = {node: i for i, component in enumerate(components) for node in component}
        module_nodes[module] = dict(adjacency=adjacency, components=components, component_of=component_of)
        for component in components:
            members = sorted(node_rows[node] for node in component if node in node_rows)
            data_keys = [node_keys[node] for node in component if node in node_keys]
            if not members:
                continue
            all_groups.append(dict(module=module, members=members, data_keys=data_keys,
                                   group_id=group_id(module, members, data_keys), dependencies=[],
                                   nodes=component,
                                   cyclic=len(component) > 1 or any(n in adjacency[n] for n in component)))
    # Project the SCC condensation DAG through data-only components. If a function
    # references a data table whose pointer targets another SCC, that target must
    # certify before the caller can borrow its entry as an external anchor.
    for module, inventory in module_nodes.items():
        adjacency, components, component_of = (inventory['adjacency'], inventory['components'],
                                                inventory['component_of'])
        component_edges = {index: set() for index in range(len(components))}
        for source, targets in adjacency.items():
            source_component = component_of[source]
            for target in targets:
                target_component = component_of[target]
                if target_component != source_component:
                    component_edges[source_component].add(target_component)
        module_groups = [group for group in all_groups if group['module'] == module]
        component_group = {component_of[group['nodes'][0]]: group for group in module_groups}
        for group in module_groups:
            source_component = component_of[group['nodes'][0]]
            dependencies, seen, pending = set(), set(), list(component_edges[source_component])
            while pending:
                current = pending.pop()
                if current in seen:
                    continue
                seen.add(current)
                target_group = component_group.get(current)
                if target_group is not None:
                    dependencies.add(target_group['group_id'])
                    continue
                pending.extend(component_edges[current] - seen)
            group['dependencies'] = sorted(dependencies)
    return module_nodes, sorted(all_groups, key=lambda group: (group['module'], len(group['members']),
                                                               sum(by_id[r]['size'] for r in group['members']),
                                                               group['group_id']))


def dependency_order(groups):
    """Stable target-before-caller order for SCC group certificates."""
    by_id = {group['group_id']: group for group in groups}
    known = set(by_id)
    adjacency = {ident: set(group['dependencies']) & known for ident, group in by_id.items()}
    for component in depgraph.components(adjacency):
        if len(component) > 1 or (component and component[0] in adjacency[component[0]]):
            raise Refusal('cyclic group dependency graph: ' + ', '.join(component))
    remaining = set(by_id)
    ordered = []
    while remaining:
        ready = [by_id[ident] for ident in remaining if not (adjacency[ident] & remaining)]
        if not ready:
            raise Refusal('cyclic group dependency graph')
        ready.sort(key=lambda group: (group['module'], len(group['members']), group['group_id']))
        for group in ready:
            ordered.append(group)
            remaining.remove(group['group_id'])
    return ordered


def predecessor_certificates_for(used_keys, group_anchors):
    return sorted({group_anchors[key].get('predecessor') for key in used_keys
                   if key in group_anchors and group_anchors[key].get('predecessor')})


def normalize_refusal(reason):
    text = reason.lower()
    rules = (
        ('stale predecessor certificate', 'stale predecessor certificate'),
        ('unanchored cycle', 'unanchored cycle'),
        ('unanchored external data', 'unanchored external data'),
        ('group data has no independently accepted exact extent', 'data extent unknown'),
        ('data extent', 'data extent unknown'),
        ('data definition missing or conflicting', 'data extent unknown'),
        ('unsupported data definition or bss extent', 'data extent unknown'),
        ('unanchored external function', 'unanchored external function'),
        ('wrong pointer cell target', 'pointer-table target unresolved'),
        ('pointer-table target', 'pointer-table target unresolved'),
        ('wrong callee entry', 'callee entry mismatch'),
        ('function/import reference with nonzero addend', 'function addend unsupported'),
        ('shifted data base', 'data base mismatch'),
        ('unreviewed alias', 'unreviewed alias or shared storage'),
        ('data or iat intervals overlap', 'data extent overlap'),
        ('data payload', 'data payload/fixup mismatch'),
        ('payload differs', 'data payload/fixup mismatch'),
        ('private linked bytes differ', 'private linked bytes differ'),
        ('consistency obligation', 'consistency obligation failed'),
        ('fixup overlap', 'fixup overlap'),
        ('unsupported relocation', 'unsupported relocation'),
    )
    for needle, label in rules:
        if needle in text:
            return label
    return reason.split(':', 1)[0].strip() or 'unspecified refusal'


def _group_used_keys(group, evidence):
    used, data_todo, seen_data = set(), [], set()
    for rid in group['members']:
        for ref in evidence.rows.get(rid, {}).get('refs', []):
            used.add(ref['key'])
            if not ref['function'] and not ref['name'].startswith('__imp_'):
                data_todo.append(ref['key'])
    while data_todo:
        key = data_todo.pop()
        if key in seen_data:
            continue
        seen_data.add(key)
        for definition in evidence.definitions.get(key, []):
            for pointer in definition.get('refs') or []:
                used.add(pointer['key'])
                if not pointer.get('function') and not pointer['name'].startswith('__imp_'):
                    data_todo.append(pointer['key'])
    return used


def refusal_unlock_objects(group, reason, evidence, ledger, group_anchors, accepted_functions):
    """Return typed unresolved objects that are concrete prerequisites for this group."""
    category = normalize_refusal(reason)
    module, keys = group['module'], set()
    if category in ('unanchored external data', 'data extent unknown', 'data base mismatch',
                    'data extent overlap', 'data payload/fixup mismatch', 'pointer-table target unresolved'):
        for rid in group['members']:
            for ref in evidence.rows.get(rid, {}).get('refs', []):
                if not ref['function'] and not ref['name'].startswith('__imp_'):
                    try:
                        anchor = _resolve_data(ref['key'], evidence, group_anchors)
                    except Refusal:
                        anchor = None
                    definitions = evidence.definitions.get(ref['key'], [])
                    exact = (anchor is not None and len(definitions) == 1
                             and definitions[0].get('size') == anchor.get('size'))
                    if not exact or category in ('data base mismatch', 'data extent overlap',
                                                   'data payload/fixup mismatch'):
                        keys.add(ref['key'])
        keys.update(group['data_keys'])
        for key in list(keys):
            for definition in evidence.definitions.get(key, []):
                for pointer in definition.get('refs') or []:
                    if not pointer.get('function') and not pointer['name'].startswith('__imp_'):
                        try:
                            anchor = _resolve_data(pointer['key'], evidence, group_anchors)
                        except Refusal:
                            anchor = None
                        if anchor is None or pointer['key'] in evidence.anchor_conflicts:
                            keys.add(pointer['key'])
    elif category in ('unanchored external function', 'callee entry mismatch', 'function addend unsupported'):
        for rid in group['members']:
            for ref in evidence.rows.get(rid, {}).get('refs', []):
                if ref['function'] or ref['name'].startswith('__imp_'):
                    try:
                        target = _resolve_function(ref['key'], module, {}, evidence,
                                                   accepted_functions, group_anchors)
                    except Refusal:
                        target = None
                    if target is None or category != 'unanchored external function':
                        keys.add(ref['key'])
    records = []
    for key in sorted(keys, key=key_text):
        if category in ('unanchored external function', 'callee entry mismatch', 'function addend unsupported'):
            kind = 'function'
            unlock = 'independently accepted function entry or freshly verified predecessor certificate'
        else:
            kind = 'data'
            unlock = 'accepted data owner, exact extent, complete initializer/fixup evidence'
        records.append(dict(kind=kind, object_id=key_text(key), module=key[0],
                            symbol=key[-1] if isinstance(key[-1], str) else key_text(key[-1]),
                            owner_source=key[1] if len(key) > 3 and isinstance(key[1], str) else None,
                            refusal_reason=category, unlock_condition=unlock))
    if not records:
        records.append(dict(kind='group', object_id=group['group_id'], module=module,
                            symbol=group['group_id'], refusal_reason=category,
                            unlock_condition=('independent external anchor outside the SCC'
                                              if category == 'unanchored cycle'
                                              else 'resolve the first proof obligation')))
    return records


def aggregate_refusal_objects(groups_by_id, refused_by_group, evidence, ledger,
                              group_anchors, accepted_functions):
    objects = {}
    by_id = {group['group_id']: group for group in groups_by_id}
    row_by_id = {row['id']: row for row in ledger}
    for ident, reason in refused_by_group.items():
        if reason is None or ident not in by_id:
            continue
        group = by_id[ident]
        group_bytes = sum(row_by_id[rid]['size'] for rid in group['members'])
        for item in refusal_unlock_objects(group, reason, evidence, ledger,
                                           group_anchors, accepted_functions):
            key = item['kind'], item['object_id'], item['refusal_reason']
            record = objects.setdefault(key, dict(**item, groups=set(), bytes_unlocked=0, rows_unlocked=0))
            if ident not in record['groups']:
                record['groups'].add(ident)
                record['bytes_unlocked'] += group_bytes
                record['rows_unlocked'] += len(group['members'])
    ranked = []
    for item in objects.values():
        ranked.append(dict(item, groups_referencing=len(item['groups']),
                           groups=sorted(item['groups'])))
        ranked[-1].pop('groups', None)
    return sorted(ranked, key=lambda item: (-item['bytes_unlocked'],
                                             -item['groups_referencing'],
                                             item['module'], item['object_id']))[:20]


def _anchor_lookup(key, accepted_functions, evidence, group_anchors):
    if key in evidence.anchor_conflicts:
        return None
    anchor = evidence.anchors.get(key)
    if anchor and anchor.get('kind') in ('data', 'bss') and key not in evidence.anchor_conflicts:
        return dict(anchor, authority='accepted data binding')
    if key in group_anchors:
        return group_anchors[key]
    if key in accepted_functions:
        return accepted_functions[key]
    return None


def _parse_import_coff_member(data):
    """Use the shared path-based COFF parser through a private, short-lived A4 file."""
    scratch = ROOT / 'work' / 'a4' / 'import_members'
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix='member-', suffix='.obj', dir=scratch,
                                     delete=False) as stream:
        stream.write(data)
        path = Path(stream.name)
    try:
        return c.COFF(path)
    finally:
        path.unlink(missing_ok=True)


def _import_library_symbol_members(dll):
    """Read exact COFF import symbols from the pinned VC5 archive for one DLL."""
    from crt_copy_evidence import members as archive_members
    stem = Path(str(dll).replace('\\', '/')).name.rsplit('.', 1)[0].upper()
    directory = match.DEFAULT_TOOLCHAIN / 'lib'
    choices = [path for path in directory.iterdir()
               if path.is_file() and path.suffix.casefold() == '.lib'
               and path.stem.casefold() == stem.casefold()]
    if len(choices) != 1:
        raise Refusal('pinned import library unavailable or ambiguous for ' + str(dll))
    path = choices[0]
    data = path.read_bytes()
    identity = (str(path.resolve()), digest(data))
    if identity not in _IMPORT_LIBRARY_CACHE:
        records = defaultdict(set)
        try:
            for index, member in enumerate(archive_members(data)):
                if len(member) < 20:
                    continue
                try:
                    obj = _parse_import_coff_member(member)
                except (ValueError, KeyError, struct.error):
                    continue
                names = {symbol['name'] for symbol in obj.symbols.values()}
                if '__IMPORT_DESCRIPTOR_' + stem not in names:
                    continue
                for name in names:
                    if name.startswith('__imp_'):
                        records[name].add(index)
        except ValueError as error:
            raise Refusal('invalid pinned import library: ' + str(error))
        _IMPORT_LIBRARY_CACHE[identity] = dict(records)
    return path, _IMPORT_LIBRARY_CACHE[identity]


def _resolve_import(key, module, evidence):
    symbol = key[-1] if isinstance(key, tuple) else ''
    if not isinstance(symbol, str) or not symbol.startswith('__imp_'):
        return None
    image = evidence.images[module]
    wanted = c.import_name(symbol)
    if wanted is None:
        raise Refusal('unsupported COFF import symbol identity: ' + symbol)
    identities = getattr(image, 'import_identities', {})
    valid_slots = []
    for slot, identity in identities.items():
        dll = identity.get('dll', '')
        if not dll or identity.get('name') != wanted:
            continue
        _, records = _import_library_symbol_members(dll)
        alias_key = (dll.casefold(), symbol)
        library_symbol = REVIEWED_IMPORT_ALIASES.get(alias_key, symbol)
        if library_symbol in records:
            valid_slots.append(slot)
    if not valid_slots:
        raise Refusal('COFF import identity absent from pinned import library: ' + symbol)
    if len(valid_slots) != 1:
        raise Refusal('import DLL/name provenance is ambiguous: ' + symbol)
    return dict(rva=valid_slots[0], size=4, kind='import', authority='pinned import-library COFF symbol')


def _resolve_function(key, module, group_rows, evidence, accepted_functions, group_anchors):
    if key in group_rows:
        if key in evidence.anchor_conflicts:
            raise Refusal('accepted function binding conflict: ' + key_text(key))
        accepted = accepted_functions.get(key)
        if accepted and accepted['rva'] != group_rows[key]:
            raise Refusal('group member conflicts with accepted function entry')
        return dict(rva=group_rows[key], size=0, kind='function', authority='group member')
    anchor = _function_implementation_anchor(key, accepted_functions, evidence, group_anchors)
    if anchor and anchor.get('kind') == 'function':
        aliases = [other for other, value in {**accepted_functions, **group_anchors}.items()
                   if other != key and other[0] == key[0]
                   and value.get('kind') == 'function' and value.get('rva') == anchor['rva']]
        if aliases:
            raise Refusal('unreviewed function alias at ' + hex(anchor['rva']))
        return anchor
    plain = key[-1] if isinstance(key, tuple) else ''
    if isinstance(plain, str) and plain.startswith('__imp_'):
        return _resolve_import(key, module, evidence)
    return None


def _function_implementation_anchor(key, accepted_functions, evidence, group_anchors):
    """Function identities in binding pins are not accepted implementation anchors."""
    if key in evidence.anchor_conflicts:
        return None
    predecessor = group_anchors.get(key)
    if predecessor and predecessor.get('kind') == 'function':
        return predecessor
    accepted = accepted_functions.get(key)
    if accepted and accepted.get('kind') == 'function' and accepted.get('authority') == 'accepted strict row':
        return accepted
    return None


def _resolve_data(key, evidence, group_anchors, contribution_anchors=None):
    anchor = _anchor_lookup(key, {}, evidence, group_anchors)
    if anchor and anchor.get('kind') in ('data', 'bss'):
        result = dict(anchor)
        result['kind'] = 'data'
        return result
    if contribution_anchors and key in contribution_anchors:
        return dict(contribution_anchors[key])
    if key in evidence.anchor_conflicts:
        raise Refusal('accepted data binding conflict: ' + evidence.anchor_conflicts[key]['reason'])
    return None


def _solve_data_contribution_bases(definition_keys, evidence, group_anchors):
    """Solve one RVA base per real COFF section contribution before replay."""
    definitions_by_key, bases = {}, {}
    for key in sorted(definition_keys, key=key_text):
        definitions = evidence.definitions.get(key, [])
        if len(definitions) != 1:
            raise Refusal('data definition missing or conflicting: ' + key_text(key))
        definition = definitions[0]
        if definition.get('refs') is None:
            raise Refusal('unsupported data definition or BSS extent: ' + key_text(key))
        contribution = definition.get('contribution')
        offset, size, contribution_size = (definition.get('offset'), definition.get('size'),
                                           definition.get('contribution_size'))
        if contribution is None or type(offset) is not int or type(size) is not int or size <= 0:
            raise Refusal('data contribution identity or extent unknown: ' + key_text(key))
        if contribution_size is not None and (type(contribution_size) is not int or offset < 0 or
                                                offset + size > contribution_size):
            raise Refusal('data symbol exceeds COFF contribution extent: ' + key_text(key))
        anchor = _resolve_data(key, evidence, group_anchors)
        if anchor is not None:
            if anchor.get('size', 0) != size:
                raise Refusal('data extent differs from accepted exact size')
            base = anchor['rva'] - offset
            previous = bases.get(contribution)
            if previous is not None and previous != base:
                raise Refusal('inconsistent COFF data contribution base: ' + key_text(key))
            bases[contribution] = base
        definitions_by_key[key] = (definition, anchor)
    selected_contributions = {definition['contribution']
                              for definition, _ in definitions_by_key.values()}
    # A contribution cannot be split just because one of its other symbols is
    # not referenced by this member. Any independently reviewed sibling pin in
    # the same COFF section must imply the same linker base as well.
    for key, definitions in evidence.definitions.items():
        for definition in definitions:
            contribution = definition.get('contribution')
            if contribution not in selected_contributions:
                continue
            anchor = _resolve_data(key, evidence, group_anchors)
            if anchor is None:
                continue
            if len(definitions) != 1:
                raise Refusal('data definition missing or conflicting: ' + key_text(key))
            offset = definition.get('offset')
            if type(offset) is not int:
                raise Refusal('data contribution identity or extent unknown: ' + key_text(key))
            if definition.get('size', 0) and anchor.get('size', 0) != definition['size']:
                raise Refusal('data extent differs from accepted exact size')
            base = anchor['rva'] - offset
            previous = bases.get(contribution)
            if previous is not None and previous != base:
                raise Refusal('inconsistent COFF data contribution base: ' + key_text(key))
            bases[contribution] = base
    resolved = {}
    for key, (definition, anchor) in definitions_by_key.items():
        contribution, offset = definition['contribution'], definition['offset']
        # Candidate COFF offsets do not establish original contribution ownership.
        # Even a pinned sibling plus equal bytes/zeros cannot identify this symbol
        # or prove its native extent. Every key needs its own accepted record.
        if anchor is None:
            raise Refusal('group data has no independently accepted exact extent: ' + key_text(key))
        rva = bases[contribution] + offset
        if anchor is not None and anchor['rva'] != rva:
            raise Refusal('inconsistent COFF data contribution base: ' + key_text(key))
        resolved[key] = dict(anchor)
        resolved[key]['rva'] = rva
        resolved[key]['size'] = definition['size']
        resolved[key]['kind'] = 'data'
    return definitions_by_key, resolved


def _validate_native_data_fixups(image, anchor, definition):
    """Check data relocation positions and reject overlapping COFF fields."""
    offsets = [reference['offset'] for reference in definition.get('refs') or ()]
    if not c.disjoint_fields(offsets, 0, definition['size']):
        raise Refusal('fixup overlap in data definition')
    if not image.relocated:
        return
    expected = {anchor['rva'] + offset for offset in offsets}
    fields = c.touching(image, anchor['rva'], definition['size'])
    if fields != expected:
        raise Refusal('data payload fixup positions differ')


def _check_data_intervals(module, evidence, keys, group_anchors=None):
    image = evidence.images[module]
    intervals = []
    for key, anchor in evidence.anchors.items():
        if key[0] == module and anchor.get('kind') == 'data' and anchor.get('size', 0):
            intervals.append((anchor['rva'], anchor['rva'] + anchor['size'], key, anchor, 'accepted'))
    for opaque, start, size in evidence.opaque_pins:
        if opaque[0] == module and size:
            intervals.append((start, start + size, opaque, {}, 'opaque'))
    for slot in image.imports:
        intervals.append((slot, slot + 4, (module, '__iat__', slot), {}, 'iat'))
    for key, anchor in (group_anchors or {}).items():
        if (key[0] == module and key not in evidence.anchors
                and anchor.get('kind') == 'data' and anchor.get('size', 0)):
            intervals.append((anchor['rva'], anchor['rva'] + anchor['size'], key, anchor, 'certificate'))
    selected = set(keys)
    intervals.sort(key=lambda item: (item[0], item[1], key_text(item[2])))
    starts = [item[0] for item in intervals]
    for i, left in enumerate(intervals):
        if left[2] not in selected:
            continue
        stop = bisect_left(starts, left[1])
        for j in range(stop):
            if j == i:
                continue
            right = intervals[j]
            if left[1] <= right[0] or right[1] <= left[0]:
                continue
            exact = left[:2] == right[:2]
            reviewed = (left[3].get('alias_of') == right[2] or right[3].get('alias_of') == left[2])
            if exact and reviewed and left[4] in ('accepted', 'certificate') and right[4] in ('accepted', 'certificate'):
                continue
            if exact:
                raise Refusal('unreviewed alias or shared storage')
            raise Refusal('data or IAT intervals overlap')


def _collect_data_keys(group, evidence):
    pending, found, visited = [], set(), set()
    for rid in group['members']:
        for ref in evidence.rows[rid]['refs']:
            if not ref['function'] and not ref['name'].startswith('__imp_'):
                pending.append(ref['key'])
    pending.extend(group['data_keys'])
    while pending:
        key = pending.pop()
        if key in visited:
            continue
        visited.add(key)
        found.add(key)
        definitions = evidence.definitions.get(key, [])
        if not definitions:
            continue
        for definition in definitions:
            for pointer in definition.get('refs') or []:
                if not pointer.get('function'):
                    pending.append(pointer['key'])
    return found


def _replay_data(key, anchor, definition, module, group_rows, evidence,
                 accepted_functions, group_anchors, active=None, contribution_anchors=None):
    if active is None:
        active = set()
    if key in active:
        return dict(key=key_text(key), rva=anchor['rva'], size=anchor['size'], recursive=True)
    active.add(key)
    image = evidence.images[module]
    reason = _group_linked_payload_local(image, anchor['rva'], definition)
    if reason:
        raise Refusal('data payload: ' + reason)
    if definition['size'] != anchor['size']:
        raise Refusal('data extent differs from accepted exact size')
    if definition['refs'] is None:
        raise Refusal('unsupported data fixup set')
    if definition['payload'] is None:
        candidate = bytearray(definition['size'])
    else:
        candidate = bytearray(definition['payload'])
    offsets = [pointer['offset'] for pointer in definition['refs']]
    if not c.disjoint_fields(offsets, 0, definition['size']):
        raise Refusal('fixup overlap in data definition')
    for pointer in definition['refs']:
        target_key = pointer['key']
        addend = struct.unpack_from('<i', definition['payload'], pointer['offset'])[0]
        if pointer['function'] or pointer['name'].startswith('__imp_'):
            if addend:
                raise Refusal('function pointer with nonzero addend')
            target = _resolve_function(target_key, module, group_rows, evidence,
                                       accepted_functions, group_anchors)
            if not target:
                raise Refusal('wrong or unanchored pointer-table callee')
            if target['kind'] not in ('function', 'import'):
                raise Refusal('pointer-table target kind is not a function/import')
            target_rva = target['rva']
        else:
            target = _resolve_data(target_key, evidence, group_anchors, contribution_anchors)
            if not target:
                raise Refusal('pointer cell target is not independently anchored')
            target_rva = target['rva']
            if addend < 0 or addend >= target.get('size', 0):
                raise Refusal('data pointer addend outside exact target extent')
        struct.pack_into('<I', candidate, pointer['offset'], (image.base + target_rva + addend) & 0xffffffff)
    native = (bytes(anchor['size']) if image.zone(anchor['rva'], anchor['size']) == 'zero'
              else image.read(anchor['rva'], anchor['size']))
    if bytes(candidate) != native:
        raise Refusal('reconstructed data differs at byte ' + hex(next(i for i, (a, b) in enumerate(zip(candidate, native)) if a != b)))
    active.remove(key)
    return dict(key=key_text(key), rva=anchor['rva'], size=anchor['size'],
                kind='bss' if definition['payload'] is None else 'initialized',
                candidate_sha256=digest(candidate), native_sha256=digest(native))


def _row_cells(row, unit, image, decoder):
    """Return switch-table fields recognized by consistency's own table decoder."""
    section = unit.coff.function(row['symbol'])
    number = unit.coff.sections.index(section) + 1
    rva, size = int(row['rva'], 16), row['size']
    native_fields = {base - rva for base in c.touching(image, rva, size)} if image.relocated else set()
    absolute = {rel['offset'] for rel in section['relocations'] if rel['type'] == c.DIR32}
    shared = native_fields & absolute
    pointers = {}
    for rel in section['relocations']:
        if rel['offset'] not in shared or rel['type'] != c.DIR32:
            continue
        symbol = unit.unique(rel['symbol'])
        if symbol and symbol['section'] == number and symbol['storage'] in (c.STATIC, c.LABEL) and not symbol['type'] & 0x20:
            addend = struct.unpack_from('<i', section['data'], rel['offset'])[0]
            target = (struct.unpack_from('<I', image.read(rva, size), rel['offset'])[0]
                      - image.base - rva) & 0xffffffff
            if target == symbol['value'] + addend and target < size:
                pointers[rel['offset']] = target
    return c.switch_cells(decoder, image.read(rva, size), rva, pointers)


def _replay_code(row, rowdata, unit, image, module, group_rows, evidence,
                 accepted_functions, group_anchors, decoder, contribution_anchors=None):
    section = unit.coff.function(row['symbol'])
    rva, size = int(row['rva'], 16), row['size']
    if len(section['data']) != size:
        raise Refusal('compiled contribution extent differs from native row')
    fields = [rel['offset'] for rel in section['relocations']]
    if not c.disjoint_fields(fields, 0, size):
        raise Refusal('fixup overlap or field outside contribution')
    cells = _row_cells(row, unit, image, decoder)
    candidate = bytearray(section['data'])
    member_keys = set(group_rows)
    for rel in section['relocations']:
        offset, name, kind = rel['offset'], rel['symbol'], rel['type']
        symbol = unit.unique(name)
        if symbol is None:
            raise Refusal('ambiguous COFF symbol ' + name)
        addend = struct.unpack_from('<i', section['data'], offset)[0]
        if symbol['section'] > 0 and symbol['section'] == unit.coff.sections.index(section) + 1:
            target_rva = rva + symbol['value']
            if symbol['type'] & 0x20 and (target_rva != rva or addend):
                raise Refusal('own function reference is not its entry')
        else:
            key = c.key_of(module, row['source'], row['flags'], symbol)
            if symbol['type'] & 0x20:
                target = _resolve_function(key, module, group_rows, evidence,
                                           accepted_functions, group_anchors)
                if target is None:
                    raise Refusal('unanchored external function: ' + name)
                if addend:
                    raise Refusal('function/import reference with nonzero addend')
                target_rva = target['rva']
                if offset in cells and image.zone(target_rva, 1) != 'code':
                    raise Refusal('pointer-table target is not a code entry')
            elif name.startswith('__imp_'):
                target = _resolve_function(key, module, group_rows, evidence,
                                           accepted_functions, group_anchors)
                if target is None or target['kind'] != 'import':
                    raise Refusal('import does not resolve to its exact IAT slot')
                if addend:
                    raise Refusal('function/import reference with nonzero addend')
                target_rva = target['rva']
            else:
                target = _resolve_data(key, evidence, group_anchors, contribution_anchors)
                if target is None:
                    raise Refusal('unanchored external data: ' + name)
                if addend < 0 or addend >= target.get('size', 0):
                    raise Refusal('data addend outside accepted exact extent')
                target_rva = target['rva']
        site = rva + offset
        if kind == c.REL32:
            if symbol['type'] & 0x20 and addend:
                raise Refusal('branch target has a nonzero addend')
            value = (target_rva + addend - (site + 4)) & 0xffffffff
        elif kind == c.DIR32:
            value = (image.base + target_rva + addend) & 0xffffffff
        else:
            raise Refusal('unsupported relocation type ' + str(kind))
        struct.pack_into('<I', candidate, offset, value)
    native = image.read(rva, size)
    if bytes(candidate) != native:
        offset = next(i for i, (a, b) in enumerate(zip(candidate, native)) if a != b)
        raise Refusal('private linked bytes differ at ' + hex(offset))
    return dict(row=row['id'], rva=rva, size=size, candidate_sha256=digest(candidate),
                native_sha256=digest(native), relocation_fields=len(fields), switch_cells=len(cells))


def _proof_predecessors(direct_predecessors, closure):
    """Certificates a proof depends on: the direct ones plus every one its closure traversed.

    The reference closure follows a predecessor's own closure into groups the member references never name
    directly. Independent re-verification only supplies anchors for the certificates a certificate lists, so
    the list must contain all of them or the re-derived closure (and proof_sha256) cannot equal the original.
    """
    return sorted(set(direct_predecessors) | set(closure['predecessors']))


def verify_group(group, evidence, ledger, units, consistency_result, accepted_functions,
                 group_anchors, input_fingerprint, predecessor_certificates=(),
                 accepted_anchor_failures=None):
    """Verify one exact current SCC; return a proof payload or its first refusal."""
    by_id = {row['id']: row for row in ledger}
    if not group['members']:
        raise Refusal('empty function SCC')
    for rid in group['members']:
        if rid not in evidence.rows:
            raise Refusal(_row_status(evidence, rid, by_id))
    if not hasattr(evidence, 'strict_verified_ids') or not hasattr(evidence, 'strict_verification_errors'):
        raise Refusal('fresh strict anchor verification context required')
    evidence, consistency_result, accepted_functions, accepted_anchor_failures, closure = proof_local_anchors(
        group, evidence, ledger, units, group_anchors)
    accepted_anchor_failures = accepted_anchor_failures or {}
    group_rows = {}
    for rid in group['members']:
        rowdata = evidence.rows[rid]
        own = rowdata.get('own')
        if own is None:
            raise Refusal('member has no unique linker symbol: ' + rid)
        if own in group_rows and group_rows[own] != int(by_id[rid]['rva'], 16):
            raise Refusal('function symbol maps to several member entries')
        group_rows[own] = int(by_id[rid]['rva'], 16)
    for key, entry in group_rows.items():
        if evidence.images[key[0]].zone(entry, 1) != 'code':
            raise Refusal('member entry is outside native code')
    if len(set(group_rows.values())) != len(group_rows):
        raise Refusal('unreviewed function alias: two member symbols share one entry')
    # Every reference is either internal to this exact SCC or has one independently
    # accepted (or freshly reverified predecessor certificate) anchor.
    anchors_used, definition_keys, independent_anchor_count = {}, _collect_data_keys(group, evidence), 0
    pending_data_refs = []
    for rid in group['members']:
        rowdata = evidence.rows[rid]
        module = rowdata['module']
        for ref in rowdata['refs']:
            key = ref['key']
            if ref['function'] or ref['name'].startswith('__imp_'):
                if ref['addend']:
                    raise Refusal('function/import reference with nonzero addend: ' + ref['name'])
                if key in accepted_anchor_failures:
                    raise Refusal('accepted anchor closure cannot be verified fresh: ' + accepted_anchor_failures[key])
                target = _resolve_function(key, module, group_rows, evidence,
                                           accepted_functions, group_anchors)
                if target is None:
                    raise Refusal('unanchored external function: ' + ref['name'])
                if target['rva'] != ref['base']:
                    raise Refusal('wrong callee entry: ' + ref['name'])
                anchors_used[key_text(key)] = dict(rva=target['rva'], kind=target['kind'],
                                                   authority=target.get('authority'))
                independent_anchor_count += target.get('authority') != 'group member'
            else:
                definition_keys.add(key)
                pending_data_refs.append((ref, module))
    definitions_by_key, contribution_anchors = _solve_data_contribution_bases(
        definition_keys, evidence, group_anchors)
    all_data_anchors = dict(group_anchors)
    all_data_anchors.update(contribution_anchors)
    for ref, module in pending_data_refs:
        target = _resolve_data(ref['key'], evidence, group_anchors, contribution_anchors)
        if target is None:
            raise Refusal('unanchored external data: ' + ref['name'])
        if target['rva'] != ref['base']:
            raise Refusal('shifted data base: ' + ref['name'])
        if ref['addend'] < 0 or ref['addend'] + ref['width'] > target.get('size', 0):
            raise Refusal('data addend exceeds accepted exact extent: ' + ref['name'])
        anchors_used[key_text(ref['key'])] = dict(rva=target['rva'], size=target['size'], kind='data',
                                                  authority=target.get('authority'))
        independent_anchor_count += target.get('authority') != 'group member'
    if independent_anchor_count == 0 and group.get('cyclic') and not group.get('control'):
        raise Refusal('unanchored cycle: no independent external anchor')
    _check_data_intervals(group['module'], evidence, definition_keys, all_data_anchors)
    definitions_proved = []
    definition_map = {}
    for key, (definition, _) in definitions_by_key.items():
        anchor = contribution_anchors[key]
        if anchor.get('size', 0) != definition['size']:
            raise Refusal('data extent differs from accepted exact size')
        definition_map[key] = (anchor, definition)
    for key, (anchor, definition) in definition_map.items():
        for pointer in definition.get('refs') or []:
            if pointer['function'] or pointer['name'].startswith('__imp_'):
                if pointer['key'] in accepted_anchor_failures:
                    raise Refusal('accepted anchor closure cannot be verified fresh: ' +
                                  accepted_anchor_failures[pointer['key']])
                target = _resolve_function(pointer['key'], group['module'], group_rows,
                                           evidence, accepted_functions, group_anchors)
                if target is None:
                    raise Refusal('wrong pointer cell target: ' + pointer['name'])
            elif _resolve_data(pointer['key'], evidence, group_anchors,
                               contribution_anchors) is None:
                raise Refusal('wrong pointer cell target: ' + pointer['name'])
    # Reuse the shared consistency payload verifier before constructing independent
    # private linked buffers. It supplies exact native extent and loader-zero rules.
    for key, (anchor, definition) in definition_map.items():
        _validate_native_data_fixups(evidence.images[group['module']], anchor, definition)
        reason = _group_linked_payload_local(evidence.images[group['module']],
                                              anchor['rva'], definition)
        if reason:
            raise Refusal('data payload: ' + reason)
        definitions_proved.append(_replay_data(key, anchor, definition, group['module'], group_rows,
                                                evidence, accepted_functions, group_anchors,
                                                contribution_anchors=contribution_anchors))
    for rid in group['members']:
        if rid in consistency_result.get('reasons', {}):
            raise Refusal('consistency obligation: ' + '; '.join(consistency_result['reasons'][rid]))
    try:
        import capstone
    except ImportError as error:
        raise Refusal('decoder unavailable: ' + str(error))
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    code_proved = []
    for rid in group['members']:
        row = by_id[rid]
        unit = units.get((row['source'], tuple(row['flags'])))
        if not isinstance(unit, c.Unit):
            raise Refusal('fresh compiler unit missing: ' + rid)
        code_proved.append(_replay_code(row, evidence.rows[rid], unit,
                                        evidence.images[group['module']], group['module'],
                                        group_rows, evidence, accepted_functions,
                                        group_anchors, decoder, contribution_anchors))
    pred = _proof_predecessors(predecessor_certificates, closure)
    proof = dict(schema=SCHEMA, group_id=group['group_id'], module=group['module'],
                 reference_inventory_scope=(
                     'candidate COFF inventory corroborated by native HIGHLOW fields'
                     if evidence.images[group['module']].relocated else
                     'conditional on candidate COFF inventory; fixed-base native image has no fixups'),
                 members=[dict(id=rid, rva=int(by_id[rid]['rva'], 16), size=by_id[rid]['size'],
                               symbol=by_id[rid]['symbol'], key=key_text(evidence.rows[rid]['own']))
                          for rid in sorted(group['members'])],
                 data_keys=sorted(key_text(key) for key in definition_keys),
                 anchors=anchors_used, code=code_proved, data=definitions_proved,
                 predecessors=pred, input_fingerprint=input_fingerprint,
                 witness_policy=WITNESS_POLICY, reference_closure=closure,
                 strict_verified_witness_owner_rows=sorted({w['row'] for w in closure['witnesses']}),
                 scope='verification-only; no recovery.json status or production module')
    proof['proof_sha256'] = digest(canonical(proof))
    return proof


def diagnose_group(group, evidence, ledger, units, group_anchors):
    """Collect independent obligations with the real checks; never issue a proof.

    Failed prerequisites stay unresolved. Byte replays gated by those prerequisites
    are explicitly deferred, never replayed using inferred or hypothetical pins.
    Per-key contribution checks expose every missing owner before the joint check.
    """
    failures, references, deferred = [], [], []

    def check(stage, key, operation):
        try:
            return operation()
        except Refusal as error:
            failures.append(dict(stage=stage, key=key_text(key) if key else None,
                                 reason=str(error)))
            return None

    scoped = check('closure', None, lambda: proof_local_anchors(
        group, evidence, ledger, units, group_anchors))
    if scoped is None:
        refs = [(rid, ref) for rid in group['members'] for ref in evidence.rows[rid]['refs']]
        for key in sorted(_collect_data_keys(group, evidence), key=key_text):
            refs.extend((key_text(key), ref) for definition in evidence.definitions.get(key, ())
                        for ref in definition.get('refs') or ())
        return dict(group_id=group['group_id'], module=group['module'], members=group['members'],
                    bytes=sum(row['size'] for row in ledger if row['id'] in group['members']),
                    dependencies=group['dependencies'], cyclic=group.get('cyclic', False),
                    failures=failures, references=[dict(host=host, key=key_text(ref['key']),
                        name=ref['name'], function=ref['function'] or ref['name'].startswith('__imp_'),
                        targets=sorted(rid for _, rid, _ in evidence.functions.get(ref['key'], ())))
                        for host, ref in refs], full_verifier_passed=False,
                    deferred=['all checks requiring proof-local anchors'])
    evidence, result, functions, anchor_failures, closure = scoped
    by_id = {row['id']: row for row in ledger}
    own = {evidence.rows[rid]['own']: int(by_id[rid]['rva'], 16) for rid in group['members']}
    keys = _collect_data_keys(group, evidence)
    resolved = {}
    for key in sorted(keys, key=key_text):
        solved = check('data-owner', key, lambda key=key: _solve_data_contribution_bases(
            {key}, evidence, group_anchors))
        if solved is not None:
            resolved.update(solved[1])
    check('joint-contributions', None, lambda: _solve_data_contribution_bases(
        keys, evidence, group_anchors))
    all_data = dict(group_anchors)
    all_data.update(resolved)
    for key in sorted(keys, key=key_text):
        check('intervals', key, lambda key=key: _check_data_intervals(
            group['module'], evidence, {key}, all_data))

    def reference(ref, host, pointer=False):
        key = ref['key']
        function = ref['function'] or ref['name'].startswith('__imp_')
        references.append(dict(host=host, key=key_text(key), function=function,
                               pointer=pointer, name=ref['name'],
                               targets=sorted(rid for _, rid, _ in evidence.functions.get(key, ()))))
        def verify():
            if function:
                if key in anchor_failures:
                    raise Refusal('accepted anchor closure cannot be verified fresh: ' + anchor_failures[key])
                if ref.get('addend', 0):
                    raise Refusal('function/import reference with nonzero addend: ' + ref['name'])
                target = _resolve_function(key, group['module'], own, evidence, functions, group_anchors)
                if target is None:
                    raise Refusal('unanchored external function: ' + ref['name'])
            else:
                target = _resolve_data(key, evidence, group_anchors, resolved)
                if target is None:
                    raise Refusal('unanchored external data: ' + ref['name'])
                if ref.get('addend', 0) < 0 or ref.get('addend', 0) + ref.get('width', 1) > target['size']:
                    raise Refusal('data addend exceeds accepted exact extent: ' + ref['name'])
            if not pointer and target['rva'] != ref['base']:
                raise Refusal(('wrong callee entry: ' if function else 'shifted data base: ') + ref['name'])
            return target
        return check('reference', key, verify)

    for rid in sorted(group['members']):
        for ref in evidence.rows[rid]['refs']:
            reference(ref, rid)
        for reason in result.get('reasons', {}).get(rid, ()):
            failures.append(dict(stage='consistency', key=None, reason=reason, row=rid))
    for key in sorted(keys, key=key_text):
        definitions = evidence.definitions.get(key, ())
        for definition in definitions:
            for pointer in definition.get('refs') or ():
                reference(dict(pointer, addend=struct.unpack_from(
                    '<i', definition['payload'], pointer['offset'])[0]), key_text(key), pointer=True)
        if key not in resolved or len(definitions) != 1:
            deferred.append('data replay: ' + key_text(key))
            continue
        definition, anchor = definitions[0], resolved[key]
        check('data-fixups', key, lambda: _validate_native_data_fixups(
            evidence.images[group['module']], anchor, definition))
        check('data-replay', key, lambda: _replay_data(
            key, anchor, definition, group['module'], own, evidence, functions,
            group_anchors, contribution_anchors=resolved))
    # Full replay still uses the production gate, including internal bijection,
    # independent cycle anchors and complete private code bytes. Its first
    # refusal complements the per-reference and per-owner independent checks.
    import capstone
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    for rid in sorted(group['members']):
        row = by_id[rid]
        unit = units.get((row.get('source'), tuple(row.get('flags', ()))))
        if isinstance(unit, c.Unit):
            check('code-replay', evidence.rows[rid]['own'], lambda: _replay_code(
                row, evidence.rows[rid], unit, evidence.images[group['module']], group['module'],
                own, evidence, functions, group_anchors, decoder, resolved))
    passed = check('full-verifier', None, lambda: verify_group(
        group, evidence, ledger, units, result, functions, group_anchors, 'diagnostic-only'))
    if failures:
        deferred.append('complete linked code replay after all reference/owner prerequisites pass')
    unique = {canonical(item): item for item in failures}
    return dict(group_id=group['group_id'], module=group['module'], members=group['members'],
                bytes=sum(by_id[rid]['size'] for rid in group['members']),
                dependencies=group['dependencies'], cyclic=group.get('cyclic', False),
                failures=[unique[key] for key in sorted(unique)], references=references,
                full_verifier_passed=passed is not None,
                closure=closure, deferred=sorted(deferred),
                scope='diagnostic obligations only; no certificate or acceptance')


def _input_snapshot(ledger_bytes, ledger, units=None, evidence=None, groups=()):
    """Validate and hash every input used by collection, replay, and strict anchors."""
    profiles, objects = {}, {}
    profile_set = {(row['source'], tuple(row['flags'])) for row in ledger}
    linked_plans, linked_profiles = {}, set()
    import linked
    for module in sorted({Path(row['target']).name for row in ledger if row['status'] == 'LINKED_MATCH'}):
        path = linked.plan_path(module)
        plan, raw = linked.load_plan(module, path)
        linked_plans[path.relative_to(ROOT).as_posix()] = digest(raw)
        linked_profiles.update((obj['source'], tuple(obj.get('flags') or ['/O2']))
                               for obj in plan['objects'])
    profile_set.update(linked_profiles)
    try:
        profile_set.update((source, tuple(flags)) for _, source, flags, _ in c.data_units(ledger))
    except (OSError, ValueError, KeyError) as error:
        raise Refusal('data-unit input inventory is incomplete: ' + str(error))
    unit_map = units or {}
    for source, flags in sorted(profile_set, key=lambda item: (item[0], item[1])):
        profile_key = source + '\0' + canonical(flags).decode('ascii')
        try:
            context = match.compile_inputs(ROOT / source, list(flags), match.DEFAULT_TOOLCHAIN)
            profiles[profile_key] = {
                (path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)): value
                for path, value in context.items()}
        except (OSError, ValueError, RuntimeError) as error:
            unit = unit_map.get((source, flags))
            if isinstance(unit, c.Unit) or (source, flags) in linked_profiles:
                raise Refusal('successful compiler profile inputs are not completely pinned: ' +
                              source + ': ' + str(error))
            profiles[profile_key] = dict(source_sha256=file_hash(ROOT / source),
                                         compile_inputs_unresolved=str(error).splitlines()[0])
        unit = unit_map.get((source, flags))
        if isinstance(unit, c.Unit):
            objects[profile_key] = digest(unit.coff.data)

    targets = {}
    for row in ledger:
        target = (ROOT / row['target']).resolve()
        expected = row.get('target_sha256')
        if not isinstance(expected, str) or file_hash(target) != expected:
            raise Refusal('oracle target hash mismatch: ' + row['target'])
        if target in targets and targets[target] != expected:
            raise Refusal('conflicting oracle target identities: ' + row['target'])
        targets[target] = expected

    try:
        with _group_linked_sdk_key_paths():
            reference_snapshot = match.ReferenceSnapshot(_original_evidence_root())
            for row in ledger:
                if row.get('status') == 'FUNCTION_MATCH_RELOCATED':
                    path = row.get('proof', {}).get('bindings_path')
                    if not path:
                        raise ValueError('missing accepted reference binding path: ' + row['id'])
                    match.reference_inputs(path, row, snapshot=reference_snapshot)
            reference_snapshot.assert_unchanged()
    except (OSError, ValueError, KeyError) as error:
        raise Refusal('reference-evidence closure is not fresh: ' + str(error))
    reference_files = {str(path): sha for path, sha in reference_snapshot.files.items()}

    scripts = ROOT / 'scripts'
    checker = {path.relative_to(ROOT).as_posix(): file_hash(path)
               for path in sorted(scripts.glob('*.py')) if path.is_file()}
    decoders = {}
    for package in ('capstone', 'pefile'):
        try:
            module = importlib.import_module(package)
            package_path = Path(module.__file__).resolve().parent
            files = [package_path / Path(module.__file__).name] if package == 'pefile' else [
                path for path in package_path.rglob('*')
                if path.is_file() and path.suffix.casefold() in ('.py', '.pyd', '.dll')]
            for path in sorted(set(files)):
                decoders[str(path)] = file_hash(path)
            try:
                decoders[package + ':version'] = importlib.metadata.version(package)
            except importlib.metadata.PackageNotFoundError:
                decoders[package + ':version'] = getattr(module, '__version__', 'unknown')
        except (ImportError, OSError) as error:
            raise Refusal('verification decoder/parser is unavailable: ' + package + ': ' + str(error))
    import_libraries = {}
    library_dir = match.DEFAULT_TOOLCHAIN / 'lib'
    for path in sorted(library_dir.glob('*.lib')):
        import_libraries[path.name.casefold()] = file_hash(path)

    toolchain_id = match.verify_toolchain(match.DEFAULT_TOOLCHAIN)
    snapshot = dict(schema=SCHEMA, witness_policy=WITNESS_POLICY,
                    reference_closures={group['group_id']: proof_reference_closure(group, evidence, ledger)['sha256']
                                        for group in groups} if evidence is not None else {},
                    fresh_object_identity='complete raw COFF bytes, including relocation symbol indices and timestamp',
                    recovery_sha256=digest(ledger_bytes), profiles=profiles,
                    linked_plans=linked_plans,
                    fresh_object_sha256=objects, reference_evidence=reference_files,
                    modules={path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path): sha
                             for path, sha in targets.items()},
                    checker=checker, decoders=decoders, import_libraries=import_libraries,
                    toolchain_id=toolchain_id,
                    toolchain_manifest_sha256=file_hash(ROOT / 'toolchains' / 'manifest.json'),
                    python=sys.version.split()[0])
    snapshot['input_fingerprint'] = digest(canonical(snapshot))
    return snapshot


def _original_evidence_root():
    """Find the canonical checkout that owns worktree-routed original assets."""
    def owns_assets(candidate):
        assets = candidate / 'assets'
        # A worktree junction routes to the canonical evidence owner; selecting
        # that junction as the owner would fail evidence_keys' link confinement.
        return assets.is_dir() and assets.resolve() == assets.absolute()
    for candidate in ROOT.parents:
        if candidate != ROOT and (candidate / 'recovery.json').is_file() and owns_assets(candidate):
            return candidate
    if owns_assets(ROOT):
        return ROOT
    raise Refusal('canonical original-evidence root is unavailable')


def _load_certificates(directory):
    out = []
    directory.mkdir(parents=True, exist_ok=True)
    for path in sorted(directory.glob('*.json')):
        try:
            out.append(json.loads(path.read_bytes()))
        except (OSError, json.JSONDecodeError) as error:
            raise Refusal('stale predecessor certificate: cannot read ' + path.name + ': ' + str(error))
    return out


def _partition_certificates_by_fingerprint(certificates, current_fingerprint):
    """Treat prior-run certificates as cache entries, never as refusal evidence."""
    current, discarded = [], []
    for certificate in certificates:
        (current if certificate.get('input_fingerprint') == current_fingerprint else discarded).append(certificate)
    return current, discarded


def _certificate_from_proof(proof, known_certificates):
    """Export only addresses and payload fields present in the re-derived proof."""
    anchor_data = sorted((dict(key=item['key'], rva=item['rva'], size=item['size'])
                          for item in proof['data']), key=lambda item: item['key'])
    predecessors = []
    for predecessor_id in proof['predecessors']:
        predecessor = known_certificates.get(predecessor_id)
        if predecessor is None:
            raise Refusal('stale predecessor certificate: missing derived predecessor ' + predecessor_id)
        predecessors.append(dict(group_id=predecessor_id,
                                 certificate_sha256=predecessor['certificate_sha256']))
    return seal_certificate(dict(
        schema=SCHEMA, group_id=proof['group_id'], module=proof['module'],
        witness_policy=proof['witness_policy'], reference_closure=proof['reference_closure'],
        members=proof['members'], anchor_data=anchor_data, predecessors=predecessors,
        input_fingerprint=proof['input_fingerprint'], proof_sha256=proof['proof_sha256'],
        proof=proof, scope='verification-only; separate from strict matching'))


def _certificate_envelope_matches_proof(certificate, proof, known_certificates):
    """Require every exported envelope field to be byte-for-byte proof-derived."""
    try:
        expected = _certificate_from_proof(proof, known_certificates)
    except (KeyError, Refusal, TypeError):
        return False
    return certificate == expected


def _independently_verify_old(cert, valid, groups_by_id, evidence, ledger, units,
                              consistency_result, accepted_functions, fingerprint,
                              accepted_anchor_failures=None, proof_cache=None):
    group = groups_by_id.get(cert['group_id'])
    if group is None or cert.get('module') != group.get('module'):
        return False
    group_anchors = {}
    for predecessor_id in _cert_dependencies(cert):
        predecessor = valid.get(predecessor_id)
        if predecessor is None:
            return False
        predecessor_proof = predecessor.get('proof', {})
        for member in predecessor_proof.get('members', []):
            group_anchors[key_from_text(member['key'])] = dict(rva=member['rva'], size=0,
                                                           kind='function', authority='GROUP_LINKED predecessor',
                                                           reference_closure=predecessor_proof['reference_closure'],
                                                           predecessor=predecessor_id)
        for item in predecessor_proof.get('data', []):
            group_anchors[key_from_text(item['key'])] = dict(rva=item['rva'], size=item['size'],
                                                         kind='data', authority='GROUP_LINKED predecessor',
                                                         reference_closure=predecessor_proof['reference_closure'],
                                                         predecessor=predecessor_id)
    try:
        proof = verify_group(group, evidence, ledger, units, consistency_result,
                             accepted_functions, group_anchors, fingerprint,
                             predecessor_certificates=_cert_dependencies(cert),
                             accepted_anchor_failures=accepted_anchor_failures)
    except Refusal:
        return False
    recorded_proof = cert.get('proof')
    if (not isinstance(recorded_proof, dict) or
            recorded_proof.get('strict_verified_witness_owner_rows') != proof['strict_verified_witness_owner_rows']):
        return False
    if not _certificate_envelope_matches_proof(cert, proof, valid):
        return False
    if proof_cache is not None:
        proof_cache[cert['group_id']] = proof
    return True


def run_pilot(output_dir=OUT, jobs=4, all_mode=False, diagnose_only=False, obligations=False):
    started = time.perf_counter()
    all_mode = all_mode or diagnose_only
    if not output_dir.resolve().is_relative_to((ROOT / 'work').resolve()):
        raise Refusal('GROUP_LINKED receipts and certificates must stay under work/')
    output_dir.mkdir(parents=True, exist_ok=True)
    cert_dir = output_dir / 'certificates'
    cert_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = ROOT / 'recovery.json'
    ledger_bytes = ledger_path.read_bytes()
    ledger = json.loads(ledger_bytes)['functions']
    pre_collection_snapshot = _input_snapshot(ledger_bytes, ledger)
    evidence, units, compiler_calls, compiler_calls_by_profile = gather_fresh(output_dir, jobs)
    prune_dependent_binding_anchors(evidence, ledger, units)
    collection_compiler_calls = compiler_calls
    if ledger_path.read_bytes() != ledger_bytes:
        raise Refusal('recovery.json changed during fresh collection')
    post_collection_snapshot = _input_snapshot(ledger_bytes, ledger)
    if post_collection_snapshot != pre_collection_snapshot:
        raise Refusal('inputs changed during fresh collection')
    consistency_result = c.evaluate(evidence)
    module_index, groups = candidate_graph(evidence, ledger)
    snapshot = _input_snapshot(ledger_bytes, ledger, units, evidence, groups)
    fingerprint = snapshot['input_fingerprint']
    groups_by_id = {group['group_id']: group for group in groups}
    strict_anchor_rows = required_accepted_anchor_rows(evidence, ledger)
    strict_verified_ids, strict_compiler_calls, strict_verification_errors = verify_accepted_anchor_rows(
        [row for row in strict_anchor_rows if row['status'] != 'LINKED_MATCH'])
    linked_verified_ids, linked_compiler_calls, linked_errors, linked_reports = verify_linked_anchor_rows(
        strict_anchor_rows, output_dir)
    strict_verified_ids.update(linked_verified_ids)
    strict_verification_errors.update(linked_errors)
    evidence.strict_verified_ids = strict_verified_ids
    evidence.strict_verification_errors = strict_verification_errors
    accepted_functions, accepted_anchor_failures = accepted_anchor_closure(
        evidence, ledger, strict_verified_ids, consistency_result)
    if strict_verification_errors:
        for key, entries in evidence.functions.items():
            failed = [strict_verification_errors[rid] for _, rid, _ in entries
                      if rid in strict_verification_errors]
            if failed and key not in accepted_functions:
                accepted_anchor_failures[key] = 'strict re-verification failed: ' + failed[0]
    compiler_calls += strict_compiler_calls + linked_compiler_calls

    loaded_certificates = [] if diagnose_only else _load_certificates(cert_dir)
    if all_mode:
        old_certificates, discarded_old_certificates = _partition_certificates_by_fingerprint(
            loaded_certificates, fingerprint)
    else:
        old_certificates, discarded_old_certificates = loaded_certificates, []
    stale_old_reason = None
    derived_old_proofs = {}
    try:
        validated_old = verify_certificate_dag(
            old_certificates, fingerprint,
            verify_one=lambda cert, valid: _independently_verify_old(
                cert, valid, groups_by_id, evidence, ledger, units, consistency_result,
                accepted_functions, fingerprint, accepted_anchor_failures,
                derived_old_proofs)) if old_certificates else {}
    except Refusal as error:
        # A stale or cyclic predecessor is never used as an anchor. Keep unrelated
        # pilot work moving and report the invalidation; a dependent group below
        # receives the specific stale-certificate refusal.
        validated_old = {}
        derived_old_proofs.clear()
        stale_old_reason = str(error)
    group_anchors, certificates = {}, dict(validated_old)
    new_certificates = {}
    for cert_id, proof in derived_old_proofs.items():
        for member in proof['members']:
            group_anchors[key_from_text(member['key'])] = dict(rva=member['rva'], size=0,
                                                           kind='function', authority='GROUP_LINKED predecessor',
                                                           reference_closure=proof['reference_closure'],
                                                           predecessor=cert_id)
        for item in proof.get('data', []):
            group_anchors[key_from_text(item['key'])] = dict(rva=item['rva'], size=item['size'],
                                                         kind='data', authority='GROUP_LINKED predecessor',
                                                         reference_closure=proof['reference_closure'],
                                                         predecessor=cert_id)

    # Candidate collection is shared. In all-population mode, run a proof for every
    # SCC whose complete member set just passed fresh instruction equality.
    complete_groups = [group for group in groups
                       if all(rid in evidence.rows for rid in group['members'])]
    pilot_groups = {}
    for module in MODULES:
        choices = [group for group in complete_groups if group['module'] == module]
        if choices:
            pilot_groups[module] = choices[0]
    proof_groups = (complete_groups if all_mode else list(pilot_groups.values()))
    ordered_groups = dependency_order(proof_groups)
    refused_by_group = {ident: None for ident in certificates}
    for index, group in enumerate([] if diagnose_only else ordered_groups, 1):
        ident = group['group_id']
        if ident in validated_old:
            refused_by_group[ident] = None
            continue
        try:
            # Include predecessors reached through accepted implementations,
            # not only references emitted directly by this SCC's members.
            used_keys = {key_from_text(key) for key in
                         proof_reference_closure(group, evidence, ledger)['data_keys']}
            own_keys = ({evidence.rows[rid]['own'] for rid in group['members']}
                        | set(group['data_keys']))
            predecessor_ids = predecessor_certificates_for(used_keys - own_keys, group_anchors)
            proof = verify_group(group, evidence, ledger, units, consistency_result,
                                 accepted_functions, group_anchors, fingerprint,
                                 predecessor_certificates=predecessor_ids,
                                 accepted_anchor_failures=accepted_anchor_failures)
            certificate = _certificate_from_proof(proof, certificates)
            certificates[ident] = certificate
            new_certificates[ident] = certificate
            for member in proof['members']:
                group_anchors[key_from_text(member['key'])] = dict(rva=member['rva'], size=0,
                                                                    kind='function', authority='GROUP_LINKED predecessor',
                                                                    reference_closure=proof['reference_closure'],
                                                                    predecessor=ident)
            for item in proof['data']:
                group_anchors[key_from_text(item['key'])] = dict(rva=item['rva'], size=item['size'],
                                                                  kind='data', authority='GROUP_LINKED predecessor',
                                                                  reference_closure=proof['reference_closure'],
                                                                  predecessor=ident)
            refused_by_group[ident] = None
        except Refusal as error:
            refused_by_group[ident] = str(error)
        if all_mode and index % 50 == 0:
            print(f'population proofs processed: {index}/{len(ordered_groups)}', flush=True)
    if certificates:
        # All certificates, including same-run predecessors, cross the real
        # independent proof callback before remaining usable as anchors.
        reverified_proofs = {}
        verify_certificate_dag(
            json.loads(canonical(list(certificates.values()))), fingerprint,
            verify_one=lambda cert, valid: _independently_verify_old(
                cert, valid, groups_by_id, evidence, ledger, units, consistency_result,
                accepted_functions, fingerprint, accepted_anchor_failures, reverified_proofs))

    pending_rows = [row for row in ledger if row['status'] not in c.ACCEPTED | {'LINKED_MATCH'}]
    blocker_counts = Counter(evidence.refused.get(row['id'], 'candidate absent')
                             for row in pending_rows if row['id'] not in evidence.rows)
    candidate_rows = [row for row in pending_rows if row['id'] in evidence.rows]
    candidate_bytes = sum(row['size'] for row in candidate_rows)
    total_sccs = sum(len(item['components']) for item in module_index.values())
    reachable = dict(modules=len(module_index), pending_rows=len(pending_rows),
                     pending_bytes=sum(row['size'] for row in pending_rows),
                     complete_instruction_equal_rows=len(candidate_rows),
                     complete_instruction_equal_bytes=candidate_bytes,
                     complete_instruction_equal_sccs=sum(
                         1 for group in groups if all(rid in evidence.rows for rid in group['members'])),
                     pending_sccs=total_sccs,
                     blocked_rows=len(pending_rows) - len(candidate_rows),
                     blocked_bytes=sum(row['size'] for row in pending_rows if row['id'] not in evidence.rows),
                     first_blockers=[dict(reason=reason, rows=count) for reason, count in blocker_counts.most_common(20)],
                     scope='candidate collection only; no full proofs are inferred from these counts')

    # A tiny already-strict-accepted control exercises the same fresh collector and
    # private replay path. It is reported separately and never emitted as a new status.
    strict_controls = [row for row in ledger if Path(row['target']).name in MODULES
                       and row['status'] in c.ACCEPTED | {'LINKED_MATCH'} and row['id'] in evidence.rows]
    strict_controls.sort(key=lambda row: (row['size'], row['id']))
    control = None
    control_refusal = 'no freshly instruction-equal strict-accepted control found'
    for row in strict_controls:
        group = dict(module=Path(row['target']).name, members=[row['id']], data_keys=[], control=True,
                     group_id='CONTROL-' + row['id'])
        try:
            result = verify_group(group, evidence, ledger, units, consistency_result,
                                  accepted_functions, {}, fingerprint,
                                  accepted_anchor_failures=accepted_anchor_failures)
            control = dict(id=row['id'], status='verified', bytes=row['size'],
                           code=result['code'], anchors=result['anchors'])
            control_refusal = None
            break
        except Refusal as error:
            control_refusal = str(error)
    if control is None:
        control = dict(status='refused', first_refusal=control_refusal)

    def profile_calls_for(members):
        profiles = sorted({(next(row for row in ledger if row['id'] == rid)['source'],
                            tuple(next(row for row in ledger if row['id'] == rid)['flags']))
                           for rid in members})
        records = [dict(source=source, flags=list(flags),
                        compiler_calls=compiler_calls_by_profile.get((source, flags), 0))
                   for source, flags in profiles]
        return records, sum(item['compiler_calls'] for item in records)

    if control.get('status') == 'verified':
        control_profiles, control_calls = profile_calls_for([control['id']])
        control['compiler_calls'] = control_calls
        control['compiler_profiles'] = control_profiles
        control['shared_collection_compiler_calls'] = collection_compiler_calls

    pilots = []
    for module in MODULES:
        group = pilot_groups.get(module)
        if group is None:
            pilots.append(dict(module=module, status='refused', first_refusal='no complete instruction-equal SCC'))
            continue
        reason = refused_by_group.get(group['group_id']) or 'verified'
        profile_records, group_calls = profile_calls_for(group['members'])
        pilots.append(dict(module=module, group_id=group['group_id'], status='verified' if reason == 'verified' else 'refused',
                           first_refusal=None if reason == 'verified' else reason,
                           members=[dict(id=rid, rva=by_row['rva'], bytes=by_row['size'])
                                    for rid in group['members'] for by_row in [next(r for r in ledger if r['id'] == rid)]],
                           bytes=sum(next(r['size'] for r in ledger if r['id'] == rid) for rid in group['members']),
                           anchors_used=(certificates[group['group_id']]['proof']['anchors']
                                         if group['group_id'] in certificates else {}),
                           predecessor_certificates=(certificates[group['group_id']]['predecessors']
                                                     if group['group_id'] in certificates else []),
                           compiler_calls=group_calls, compiler_profiles=profile_records,
                           shared_collection_compiler_calls=collection_compiler_calls))

    verified_by_module = {module: dict(groups=0, rows=0, bytes=0) for module in sorted(evidence.images)}
    refused_histogram = Counter()
    predecessor_groups, predecessor_required = set(), set()
    for group in proof_groups:
        ident = group['group_id']
        if group['dependencies']:
            predecessor_required.add(ident)
        reason = refused_by_group.get(ident)
        if reason is None and ident in certificates:
            stats = verified_by_module[group['module']]
            stats['groups'] += 1
            stats['rows'] += len(group['members'])
            stats['bytes'] += sum(next(row['size'] for row in ledger if row['id'] == rid)
                                  for rid in group['members'])
            if certificates[ident].get('predecessors'):
                predecessor_groups.add(ident)
        elif reason:
            refused_histogram[normalize_refusal(reason)] += 1
    unlock_objects = aggregate_refusal_objects(
        groups, {ident: refused_by_group.get(ident) for ident in (group['group_id'] for group in proof_groups)},
        evidence, ledger, group_anchors, accepted_functions)
    population = dict(candidate_groups=len(proof_groups), verified_by_module=verified_by_module,
                      verified_groups=sum(item['groups'] for item in verified_by_module.values()),
                      verified_rows=sum(item['rows'] for item in verified_by_module.values()),
                      verified_bytes=sum(item['bytes'] for item in verified_by_module.values()),
                      refused_groups=sum(refused_histogram.values()),
                      refused_groups_by_first_reason=[dict(reason=reason, groups=count)
                                                      for reason, count in refused_histogram.most_common()],
                      verifications_using_predecessor_certificate=len(predecessor_groups),
                      verifications_with_candidate_group_dependency=len(predecessor_required),
                      top_unlock_objects=unlock_objects)
    diagnostics = None
    if diagnose_only or obligations:
        diagnostics = []
        for index, group in enumerate(ordered_groups, 1):
            diagnostics.append(diagnose_group(group, evidence, ledger, units, group_anchors))
            if index % 50 == 0:
                print(f'obligation diagnostics processed: {index}/{len(ordered_groups)}', flush=True)
    runtime_seconds = time.perf_counter() - started
    receipt = dict(schema=SCHEMA, witness_policy=WITNESS_POLICY, status='completed', mode='diagnostic-only' if diagnose_only else ('all' if all_mode else 'pilot'),
                   input_fingerprint=fingerprint,
                   input_snapshot=snapshot, compiler_calls=compiler_calls,
                   strict_anchor_rows=len(strict_anchor_rows),
                   strict_anchor_rows_verified=len(strict_verified_ids),
                   strict_anchor_compiler_calls=strict_compiler_calls,
                   linked_anchor_compiler_calls=linked_compiler_calls,
                   linked_anchor_reports=linked_reports,
                   strict_anchor_verification_errors=strict_verification_errors,
                   pre_collection_snapshot_sha256=pre_collection_snapshot['input_fingerprint'],
                   runtime_seconds=round(runtime_seconds, 3),
                   invalidated_existing_certificates=dict(
                       reason=(stale_old_reason or
                               ('input fingerprint differs from current run'
                                if discarded_old_certificates else None)),
                       groups=sorted({certificate.get('group_id', 'unknown')
                                      for certificate in discarded_old_certificates}
                                     | ({certificate.get('group_id', 'unknown')
                                        for certificate in old_certificates}
                                        if stale_old_reason else set())),
                       discarded=len(discarded_old_certificates)),
                   collection_evaluation_scope='shared base after selection-independent pruning; before proof-local pruning',
                   candidate_graph_scope='shared base after selection-independent pruning; before proof-local pruning',
                   consistency=dict(scope='shared base, not proof-local results', equal_rows=len(evidence.rows), refused_rows=len(evidence.refused),
                                    evaluation_conflicts=len(consistency_result['conflicts']),
                                    evaluation_defects=len(consistency_result['defects']),
                                    compile_failures=evidence.scope.get('compile_failures', [])),
                   control=control, pilots=pilots, reachable_population=reachable,
                   population_summary=population if all_mode else None,
                   dependency_order=[group['group_id'] for group in ordered_groups],
                   all_group_results=[dict(group_id=group['group_id'], module=group['module'],
                                           members=group['members'], bytes=sum(next(r['size'] for r in ledger if r['id'] == rid)
                                                                           for rid in group['members']),
                                           status='verified' if refused_by_group.get(group['group_id']) is None
                                           and group['group_id'] in certificates else 'refused',
                                           first_refusal=refused_by_group.get(group['group_id']),
                                           compiler_calls=profile_calls_for(group['members'])[1],
                                           predecessors=certificates[group['group_id']].get('predecessors', [])
                                               if group['group_id'] in certificates else [],
                                           shared_collection_compiler_calls=collection_compiler_calls)
                                      for group in proof_groups],
                   mutation_suite='see tests/test_group_linked.py and tests/test_group_linked_soundness.py',
                   no_recovery_status_changes=True)
    if diagnostics is not None:
        receipt['obligation_diagnostics'] = diagnostics
        inventory = _reference_closure_inventory(evidence, ledger)
        receipt['implementation_edges'] = {rid: sorted(edges) for rid, edges in sorted(inventory['row_edges'].items())}
        receipt['candidate_group_inventory'] = [dict(
            group_id=g['group_id'], module=g['module'], members=g['members'],
            cyclic=g['cyclic'], dependencies=g['dependencies'],
            non_instruction_equal_members={rid: evidence.refused.get(rid, 'candidate absent')
                                           for rid in g['members'] if rid not in evidence.rows}) for g in groups]
    if ledger_path.read_bytes() != ledger_bytes:
        raise Refusal('recovery.json changed before GROUP_LINKED publication')
    publication_snapshot = _input_snapshot(ledger_bytes, ledger, units, evidence, groups)
    if publication_snapshot != snapshot:
        raise Refusal('input or verifier implementation changed before GROUP_LINKED publication')
    for ident, certificate in sorted(new_certificates.items()):
        cert_path = cert_dir / (ident + '.json')
        cert_path.write_text(json.dumps(certificate, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    if all_mode:
        for certificate in discarded_old_certificates:
            ident = certificate.get('group_id')
            if ident and ident not in new_certificates:
                (cert_dir / (ident + '.json')).unlink(missing_ok=True)
    out_path = output_dir / ('population_receipt.json' if all_mode else 'receipt.json')
    out_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    # Compiler outputs are disposable; their exact object identities are pinned above.
    import shutil
    shutil.rmtree(output_dir / 'compiler', ignore_errors=True)
    shutil.rmtree(output_dir / 'linked-anchors', ignore_errors=True)
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=OUT)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--all', action='store_true',
                        help='verify every complete instruction-equal candidate SCC and write population_receipt.json')
    parser.add_argument('--diagnose', action='store_true',
                        help='collect all independent obligations; emit no certificates (implies --all)')
    parser.add_argument('--obligations', action='store_true',
                        help='also collect non-certifying obligation diagnostics after normal verification')
    args = parser.parse_args(argv)
    try:
        receipt = run_pilot(args.output_dir.resolve(), args.jobs, all_mode=args.all or args.diagnose,
                            diagnose_only=args.diagnose, obligations=args.obligations)
    except (Refusal, OSError, ValueError, KeyError) as error:
        parser.exit(2, 'GROUP_LINKED refused: ' + str(error) + '\n')
    receipt_name = 'population_receipt.json' if args.all or args.diagnose else 'receipt.json'
    print('GROUP_LINKED ' + ('diagnostic-only' if args.diagnose else ('all-population' if args.all else 'pilot')) + ' receipt: ' +
          str((args.output_dir / receipt_name).resolve()))
    print('Fresh compiler calls: ' + str(receipt['compiler_calls']))
    if args.diagnose:
        print('Diagnostic groups: ' + str(len(receipt['obligation_diagnostics'])) + '; no certificates emitted')
    elif args.all:
        summary = receipt['population_summary']
        print(f"Verified {summary['verified_groups']}/{summary['candidate_groups']} groups; "
              f"{summary['verified_rows']} rows, {summary['verified_bytes']} bytes")
        print(f"Runtime: {receipt['runtime_seconds']:.3f}s")
    else:
        for pilot in receipt['pilots']:
            print(f"{pilot['module']}: {pilot['status']}" +
                  (f" — {pilot['first_refusal']}" if pilot['first_refusal'] else ''))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
