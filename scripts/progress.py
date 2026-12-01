"""Report source, link, data, behavioral and runtime progress from scoped evidence."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager, closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory
from types import FunctionType

from depgraph import (MODULES, ROOT, SHORT, WORK, digest, fingerprint, head, inventory,
                      load, number, section_at, write)
import archaeology
import blocker_queue
import consistency
import convergence
import dependency_link
import eng1_behavioral
import match
from pe import PE
import source_status
import symbol_table
import title_behavioral

CONFIGS = {'TITLE.DLL': 'config/title/sources.json', 'ENG1.DLL': 'config/eng1/sources.json'}
BUILDERS = {'TITLE.DLL': title_behavioral, 'ENG1.DLL': eng1_behavioral}
PROVISIONAL = {'unimplemented_function', 'unimplemented_binding'}
HISTORICAL_LINK = ROOT / 'work/velocity_q/r1/baseline_link.json'
BASELINE_CACHE = ROOT / 'work/campaign_s/b1'
PLACEMENT_RECEIPT = 'work/research_1201/pop2_reloc/link_probe.json'
BEHAVIOR_ENTRIES = {
    'action_appender_runtime_2026_10_25.json': (0x2b070, 0x2b0d0),
    'boss_entry_runtime_2026_10_25.json': (0x25580, 0x26700),
    'entry_level_initializer_runtime_2026_10_25.json': (0x33e10,),
}


def count_bytes(rows):
    rows = list(rows)
    return dict(functions=len(rows), bytes=sum(row['size'] for row in rows))


def coverage(rows):
    maps, functions = inventory(rows)
    totals = {}
    for module in MODULES:
        recovered = [row for row in rows if convergence.key(row)[0] == module]
        starts = {number(row['rva']) for row in recovered}
        map_missing = [span for span in maps[module]['functions'] if number(span['rva']) not in starts]
        missing = [row for row in functions[module].values() if not row['row']]
        by_status = {status: count_bytes(row for row in recovered if row['status'] == status)
                     for status in sorted(source_status.ACCEPTED | {'CODEGEN_SIMILAR', 'RECONSTRUCTED'})}
        totals[module] = dict(recorded=count_bytes(recovered), by_status=by_status,
            strict=count_bytes(row for row in recovered if row['status'] in source_status.ACCEPTED),
            missing_map_raw=count_bytes(map_missing), missing_map=count_bytes(missing),
            missing_map_suspect=count_bytes(span for span in map_missing if not span['decoded'] or span['last'] not in ('ret', 'jmp')),
            missing_map_without_config_provider=count_bytes(row for row in missing if not row['config_provider']),
            file_absent_rows=[row['id'] for row in recovered if not (ROOT / row['source']).is_file()],
            missing_spans=missing, raw_spans_without_row=map_missing,
            map_scope=maps[module]['scope'], first_party_end=maps[module]['first_party_end'],
            extent_disagreements=[dict(rva=span['rva'], map_size=span['size'], row_size=functions[module][number(span['rva'])]['size'])
                                  for span in maps[module]['functions'] if number(span['rva']) in starts
                                  and span['size'] != functions[module][number(span['rva'])]['size']])
    return totals, functions


def link_run(module, output):
    """Use the existing source-only plan and keep transient VC5 objects under the cache."""
    builder = BUILDERS[module]
    with TemporaryDirectory(prefix='link-', dir=output) as directory:
        scratch = Path(directory)
        types = defaultdict(set)
        builds = 0
        original = match.compile_source
        redirected = FunctionType(original.__code__, dict(original.__globals__, ROOT=scratch),
                                  argdefs=original.__defaults__)
        previous = builder.compile_source

        def capture(source, flags):
            nonlocal builds
            builds += 1
            try:
                obj, command = redirected(source, flags)
            except RuntimeError as error:
                log = Path(str(error).rsplit('; see ', 1)[-1])
                if log.is_file():
                    (scratch / 'compile-failure.log').write_bytes(log.read_bytes())
                raise
            from coff import COFF
            for symbol in COFF(obj).symbols.values():
                if symbol['storage'] == 2 and symbol['section'] == 0 and not symbol['value']:
                    types[symbol['name']].add('function' if symbol['type'] & 0x20 else 'untyped_external')
            return obj, command

        builder.compile_source = capture
        try:
            try:
                builder.build(scratch)
            except (ValueError, RuntimeError) as error:
                if not (scratch / 'report.json').is_file():
                    return dict(build_failure=str(error), compiler_calls=builds)
            report = dependency_link.read(scratch / 'report.json')
            for name in ('link.log', 'compile-failure.log'):
                path = scratch / name
                if path.is_file():
                    report[name] = path.read_text(errors='replace')
            report['coff_undefined_types'] = {name: sorted(types[name]) for name in report.get('unresolved', [])}
            report['compiler_calls'] = builds
            return report
        finally:
            builder.compile_source = previous


def valid_context(context):
    return bool(context) and all((ROOT / path).is_file() and digest(ROOT / path) == expected
                                 for path, expected in context.items())


def link_metrics(rows, cache, revision, state_hash, fingerprint_, refresh):
    reports = {}
    identities = defaultdict(lambda: defaultdict(set))
    for row in rows:
        module, rva = convergence.key(row)
        identities[module][row['symbol']].add(rva)
        for symbol, at in row.get('link_symbols', {}).items():
            identities[module][symbol].add(number(at))
    for _, module, symbol, record in consistency.binding_records(rows):
        identities[module][symbol].add(record['rva'])
    for module in MODULES:
        if module not in BUILDERS:
            reports[module] = dict(state='production plan unavailable', unresolved=None, unresolved_counts=None)
            continue
        short = SHORT[module].lower()
        path = cache / f'{short}-build.json'
        if refresh:
            cache.mkdir(parents=True, exist_ok=True)
            result = link_run(module, cache)
            write(path, dict(head=revision, source_fingerprint=fingerprint_, receipt=result))
        config_hash = digest(ROOT / CONFIGS[module])
        report = None
        for candidate in dict.fromkeys((path, BASELINE_CACHE / path.name, ROOT / f'work/{short}_behavioral/build/report.json')):
            if not candidate.is_file():
                continue
            saved = load(candidate)
            if 'receipt' in saved:
                if saved['source_fingerprint'] != fingerprint_:
                    continue
                saved = saved['receipt']
                if saved.get('build_failure'):
                    report = saved
                    break
            if (saved.get('recovery_sha256') == state_hash and saved.get('config_sha256') == config_hash
                    and not saved.get('includes_provisional_functions') and valid_context(saved.get('context_sha256'))):
                report = saved
                break
        if report is None:
            reports[module] = dict(state='fresh receipt unavailable', unresolved=None, unresolved_counts=None)
            continue
        failure = report.get('compile_failure') or report.get('build_failure')
        if failure or report.get('link_exit_code') is None:
            reports[module] = dict(state='stopped before link', unresolved=None, unresolved_counts=None,
                                   compile_failure=failure, compile_log=report.get('compile-failure.log', '').splitlines()[:5],
                                   compiler_calls=report.get('compiler_calls'), receipt=str(candidate.relative_to(ROOT)))
            continue
        image = PE(archaeology.evidence_path(module))
        unresolved = {}
        for name in report['unresolved']:
            consumers = report.get('undefined_consumers', {}).get(name, [])
            types = set(report.get('coff_undefined_types', {}).get(name, [])) | {r['kind'] for r in consumers}
            sections = {hex(at): section['name'] for at in sorted(identities[module][name])
                        if (section := section_at(image, at))}
            executable = {at for at in sections if section_at(image, number(at))['characteristics'] & 0x20000000}
            kind = ('function' if 'function' in types or (sections and len(executable) == len(sections)) else
                    'data' if sections and not executable else 'untyped')
            unresolved[name] = dict(kind=kind, native_rvas=sections, consumers=consumers)
        reports[module] = dict(state='linked' if report['link_exit_code'] == 0 else 'link failed',
                               unresolved=unresolved, unresolved_counts=dict(Counter(record['kind'] for record in unresolved.values())),
                               compiler_calls=report.get('compiler_calls'), receipt=str(candidate.relative_to(ROOT)),
                               duplicate_providers=report.get('duplicate_providers', report.get('duplicates', [])),
                               reported_functions=report.get('compiled_function_count', report.get('compiled_provider_rva_count')),
                               compiled_definitions=report.get('compiled_function_definitions', {}))
    return reports, identities


def projection(state_hash, path):
    if not path.is_file():
        return None
    receipt = load(path)
    if receipt.get('ledger_sha256') != state_hash or not isinstance(receipt.get('unresolved'), dict):
        return None
    return dict(receipt=str(path.relative_to(ROOT)), scope='r1 repaired-source projection',
                counts=dict(Counter(row['kind'] for row in receipt['unresolved'].values())),
                duplicate_providers=receipt['duplicate_providers'], unresolved=receipt['unresolved'],
                config_sha256=receipt['projection_config_sha256'])


def reconcile(rows, functions, link, historical):
    module = 'ENG1.DLL'
    config = load(CONFIGS[module])
    aliases = {'_' + name: '_' + value['provider'] for name, value in config.get('symbol_aliases', {}).items()}
    manifest = load(config['incomplete_manifest'])['functions']
    recorded = {number(row['rva']): row for row in rows if convergence.key(row)[0] == module}
    providers = {number(row['rva']): row for row in config.get('functions', [])}
    unresolved = link['unresolved'] if link['unresolved'] is not None else (historical or {}).get('unresolved')
    definitions = link.get('compiled_definitions', {})
    entries, covered_names = [], set()
    for index, row in enumerate(manifest):
        item = dict(index=index, rva=row['rva'], kind=row['kind'], symbol=row.get('symbol'), evidence=row.get('evidence'))
        if row['kind'] not in PROVISIONAL:
            entries.append(dict(item, disposition='bounded guard or incomplete owner'))
            continue
        symbol = row['symbol']
        alias = aliases.get(symbol, symbol)
        at = number(row['rva'])
        recorded_row = recorded.get(at) or providers.get(at)
        exact = [name for name in {symbol, alias} if unresolved is not None and name in unresolved]
        covered_names.update(exact)
        provider = bool(recorded_row or symbol in definitions or alias in definitions)
        if exact:
            disposition = 'missing binding to sourced body' if provider else 'unresolved placeholder and missing body'
        elif provider and (symbol == (recorded_row or {}).get('symbol') or alias == (recorded_row or {}).get('symbol')
                           or symbol in definitions or alias in definitions):
            disposition = 'obsolete same-name or aliased provider'
        elif provider:
            disposition = 'sourced RVA under another name'
        else:
            disposition = 'missing body without this link name' if unresolved is not None else 'unmeasured missing body'
        entries.append(dict(item, disposition=disposition, link_names=sorted(exact), alias=alias,
                            row=(recorded_row or {}).get('id'), status=(recorded_row or {}).get('status'),
                            provider_symbol=(recorded_row or {}).get('symbol'), provider_source=(recorded_row or {}).get('source'),
                            has_mapped_span=at in functions[module], missing_body=not provider))
    return dict(entries=entries, manifest_kinds=dict(Counter(row['kind'] for row in manifest)),
                dispositions=dict(Counter(item['disposition'] for item in entries)),
                generated_diagnostic_entries=sum(row['kind'] in PROVISIONAL for row in manifest),
                distinct_manifest_body_rvas=len({row['rva'] for row in entries if row.get('missing_body')}),
                unresolved_link_names_matched=sorted(covered_names),
                unresolved_link_names_outside_manifest=None if unresolved is None else sorted(set(unresolved) - covered_names),
                link_scope='production' if link['unresolved'] is not None else (historical or {}).get('scope'))


def collisions(rows, identities):
    reviewed = blocker_queue.known_identities(rows)
    gh1_path = ROOT / 'work/research_1201/gh1/report.json'
    gh1 = load(gh1_path) if gh1_path.is_file() else {}
    results = {}
    for module in MODULES:
        image = PE(archaeology.evidence_path(module))
        table = symbol_table.build(module)
        multi, names_at, invalid = [], defaultdict(set), defaultdict(list)
        for name, rvas in identities[module].items():
            mapped = []
            for at in sorted(rvas):
                if section_at(image, at):
                    mapped.append(at)
                    names_at[at].add(name)
                else:
                    invalid[name].append(hex(at))
            if len(mapped) > 1:
                multi.append(dict(symbol=name, rvas=[hex(at) for at in mapped], accepted_name=(module, name) in reviewed))
        results[module] = dict(names_at_multiple_rvas=sorted(multi, key=lambda x: x['symbol']),
            multiple_names_at_rva={hex(at): sorted(names) for at, names in sorted(names_at.items()) if len(names) > 1},
            out_of_image_values=dict(sorted(invalid.items())), direct_table_problems=table['problems'],
            direct_table_alias_count=len(table['aliases']), gh1=gh1.get('modules', {}).get(module, {}).get('collisions'),
            gh1_recovery_sha256=gh1.get('recovery_sha256'))
    return results


@contextmanager
def data_compile_scratch(cache):
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='data-', dir=cache) as directory:
        original = consistency.compile_source
        consistency.compile_source = FunctionType(original.__code__, dict(original.__globals__, ROOT=Path(directory)),
                                                   argdefs=original.__defaults__)
        try:
            yield
        finally:
            consistency.compile_source = original


def intervals(spans, start, end):
    owned, gaps = [], []
    cursor = start
    for lo, hi in sorted(spans):
        lo, hi = max(start, lo), min(end, hi)
        if hi <= lo:
            continue
        if lo > cursor:
            gaps.append([cursor, lo])
        if owned and lo <= owned[-1][1]:
            owned[-1][1] = max(owned[-1][1], hi)
        else:
            owned.append([lo, hi])
        cursor = max(cursor, hi)
    if cursor < end:
        gaps.append([cursor, end])
    return owned, gaps


def reviewed_data_intervals(module, native):
    """Use complete independent placements when the source and oracle inputs still match."""
    placement = ROOT / PLACEMENT_RECEIPT
    if placement.is_file():
        for source, record in load(placement)['original_data_placements'].items():
            if not (ROOT / source).is_file() or digest(ROOT / source) != record['source_sha256']:
                continue
            for result in record['placements'].get(module, []):
                if result.get('rejected') or result['relocations']:
                    continue
                at, size = result['base_rva'], result['size']
                if sha256(native.read_rva(at, size)).hexdigest() == result['contribution_sha256']:
                    yield at, size, source, PLACEMENT_RECEIPT
    if module == 'ENG1.DLL':
        path = 'evidence/eng1_resource_initial_data.json'
        receipt = load(path)
        moved = load('evidence/source_layout_2026_10_25/review.json')['moves']
        source = moved.get(receipt['source'], receipt['source'])
        if (ROOT / source).is_file() and digest(ROOT / source) == receipt['source_sha256'] and receipt['result'] == 'PASS':
            layout = load('evidence/resource_writer_layout.json')['resource_records']
            at, size = number(layout['base_rva']), layout['count'] * layout['stride']
            if (receipt['oracle_sha256'] == sha256(native.data).hexdigest()
                    and receipt['native_table_sha256'] == sha256(native.read_rva(at, size)).hexdigest()
                    and receipt['local_strings_equal'] and receipt['non_pointer_field_bytes_equal']
                    and receipt['native_path_relocations']['count'] == receipt['candidate_path_relocations']['count']):
                yield at, size, source, path


def audit_data(evidence, result):
    """Count verified source intervals and record unmatched or structurally uncertain owners."""
    observations = defaultdict(set)
    for row in evidence.rows.values():
        for ref in row['refs']:
            if consistency.ref_kind(ref['name'], ref['function']) == 'data':
                observations[ref['key']].add(ref['base'])
    addresses = {key: next(iter(at)) for key, at in observations.items() if len(at) == 1}
    pinned = {key: pin['rva'] for key, pin in evidence.anchors.items() if key not in evidence.anchor_conflicts}
    defined_functions = {key: found[0][0] for key, found in evidence.functions.items()
                         if len({at for at, _, _ in found}) == 1}
    independent = defined_functions | pinned
    addresses.update(pinned)
    modules = {}
    for module in MODULES:
        image = evidence.images[module]
        native = PE(archaeology.evidence_path(module))
        regions = [section for section in native.sections if section['name'] in ('.data', '.rdata')]
        raw = {s['name']: native.read_rva(s['virtual_address'], min(s['virtual_size'], s['raw_size'])) for s in regions}
        entries = defaultdict(lambda: dict(names=set(), covered_size=0, size=0, owners=[]))
        defects = [item for item in result['defects'] if item.startswith(module + ' | ')]
        missing_keys, invalid = set(), []
        for key in sorted(addresses.keys() | evidence.definitions.keys(), key=str):
            if key[0] != module:
                continue
            anchor = evidence.anchors.get(key, {})
            if anchor and anchor['kind'] != 'data':
                continue
            base = addresses.get(key)
            definitions = evidence.definitions.get(key, [])
            if anchor.get('alias_of') and not definitions:
                definitions = evidence.definitions.get(anchor['alias_of'], [])
            problem = result['problems'].get(key, '')
            if 'initialized data without a definition' == problem:
                missing_keys.add(consistency.label(key))
            for definition in definitions or [{}]:
                payload, refs, size = definition.get('payload'), definition.get('refs'), definition.get('size', 0)
                placement = 'accepted binding' if key in pinned else 'observed reference'
                at = base
                if at is None and payload and not refs and consistency.literal_content(definition):
                    hits = []
                    for section in regions:
                        value = raw[section['name']]
                        index = value.find(payload)
                        if index >= 0:
                            hits.append(section['virtual_address'] + index)
                            if value.find(payload, index + 1) >= 0:
                                hits.append(-1)
                    if len(hits) == 1:
                        at, placement = hits[0], 'unique literal within .data/.rdata'
                section = section_at(native, at) if at is not None else None
                if not section or section['name'] not in raw:
                    continue
                entry = entries[at]
                entry['names'].add(key[-1])
                entry['size'] = max(entry['size'], anchor.get('size', 0), size)
                if not definitions:
                    label = consistency.label(key)
                    if not anchor.get('alias_of'):
                        missing_keys.add(label)
                        entry['owner_issue'] = 'observed identity has no compiled definition'
                    continue
                failure = consistency.payload_local(image, at, definition)
                if failure is None and refs:
                    for reference in refs:
                        offset = reference['offset']
                        recorded = independent.get(reference['key'])
                        addend = struct.unpack_from('<i', payload, offset)[0]
                        actual = int.from_bytes(native.read_rva(at + offset, 4), 'little')
                        if recorded is None or actual != (native.image_base + recorded + addend) & 0xffffffff:
                            failure = 'pointer target identity or addend unconfirmed'
                            break
                if failure:
                    invalid.append(dict(rva=at, symbol=key[-1], size=size, reason=failure))
                    if problem and consistency.label(key) + ' | ' + failure in defects:
                        entry['owner_issue'] = failure
                    continue
                if 'access beyond the definition' in problem:
                    entry['owner_issue'] = 'access beyond the definition'
                    continue
                if key in evidence.anchor_conflicts or len(definitions) > 1 or (key not in pinned and
                        (not payload or not consistency.literal_content(definition))):
                    continue
                entry['owners'].append(dict(symbol=key[-1], key=consistency.label(key), size=size, placement=placement))
                entry['covered_size'] = max(entry['covered_size'], size)
        for at, size, source, receipt in reviewed_data_intervals(module, native):
            entry = entries[at]
            entry['size'] = max(entry['size'], size)
            entry['covered_size'] = max(entry['covered_size'], size)
            entry['owners'].append(dict(source=source, size=size, placement=receipt))
        objects = [dict(entry, rva=at, names=sorted(entry['names'])) for at, entry in sorted(entries.items())]
        for entry in objects:
            if entry['covered_size']:
                entry.pop('owner_issue', None)
        sections = {}
        with closing(archaeology.open_verified(archaeology.DEFAULT_DB, module)) as db:
            for section in regions:
                start = section['virtual_address']
                backed = len(raw[section['name']])
                end = start + backed
                spans = [(entry['rva'], entry['rva'] + entry['covered_size']) for entry in objects if entry['covered_size']]
                owned, gaps = intervals(spans, start, end)
                scan = bytes(raw[section['name']])

                def covered(at, size):
                    return any(lo <= at and at + size <= hi for lo, hi in owned)

                pointers = [at for at, in db.execute('select source_rva from refs where module=? and kind=? '
                            'and source_rva>=? and source_rva<? order by source_rva', (module, 'pe_highlow_pointer', start, end))]
                strings = [[at, size, encoding] for at, size, encoding in db.execute(
                    'select rva,byte_length,encoding from strings where module=? and rva>=? and rva+byte_length<=? order by rva',
                    (module, start, end))]
                unknown = [at for at in pointers if not covered(at, 4)]
                zero, _ = intervals(spans, end, start + section['virtual_size'])
                sections[section['name']] = dict(start=start, file_backed=backed, raw_padding=section['raw_size'] - backed,
                    owned=sum(hi - lo for lo, hi in owned), unaccounted=sum(hi - lo for lo, hi in gaps),
                    unaccounted_nonzero=sum(sum(byte != 0 for byte in scan[lo-start:hi-start]) for lo, hi in gaps),
                    owned_intervals=owned, unaccounted_intervals=gaps,
                    zero_tail=section['virtual_size'] - backed, evidenced_zero_tail=sum(hi - lo for lo, hi in zero),
                    highlow_fields=len(pointers), unaccounted_highlow_fields=unknown, string_runs=len(strings),
                    unaccounted_string_runs=[entry for entry in strings if not covered(entry[0], entry[1])])
        modules[module] = dict(sections=sections, objects=objects, missing_owner_symbols=sorted(missing_keys),
            definition_defects=defects, unverified_definitions=invalid,
            consistency_conflicts=[v for v in result['conflicts'] if v.startswith(module + ' | ')],
            consistency_collisions=[v for v in result['collisions'] if v.startswith(module + ' | ')],
            inventory_scope='Compiled canonical source profiles. Coverage is the union of qualified placed definition intervals. '
            'Unaccounted bytes can include runtime/linker data, padding, source with unresolved placement, or missing source.')
    return modules


def current_data(cache, revision, state_hash, source_hash, refresh):
    path = cache / 'data.json'
    if refresh:
        with data_compile_scratch(cache):
            evidence = consistency.gather()
        measured = audit_data(evidence, consistency.evaluate(evidence))
        if source_hash != fingerprint() or state_hash != digest(ROOT / 'recovery.json'):
            raise ValueError('Inputs changed during data measurement')
        write(path, dict(head=revision, recovery_sha256=state_hash, source_fingerprint=source_hash,
                         data=measured, consistency_scope=evidence.scope))
    for candidate in dict.fromkeys((path, BASELINE_CACHE / path.name)):
        if candidate.is_file():
            document = load(candidate)
            if (document['recovery_sha256'], document['source_fingerprint']) == (state_hash, source_hash):
                return document['data']
    return {}


def behavior(rows):
    eligible = [row for row in rows if row['status'] in ('CODEGEN_SIMILAR', 'RECONSTRUCTED')]
    by_rva = {convergence.key(row): row for row in eligible}
    by_id = {row['id']: row for row in eligible}
    candidates = defaultdict(list)
    for row in rows:
        candidates[row['symbol']].append(row)
    found = defaultdict(list)
    moved = load('evidence/source_layout_2026_10_25/review.json')['moves']

    def normalized(raw):
        path = raw.replace('\\', '/')
        if ':' in path:
            prefix = ROOT.as_posix().rstrip('/') + '/'
            if path.lower().startswith(prefix.lower()):
                path = path[len(prefix):]
            else:
                return path
        return moved.get(path, path)

    def record(row, path, details, context, suite, cases=None):
        if row is None or row['id'] not in by_id:
            return
        pins = {normalized(name): value for name, value in context.items()}
        source = row['source']
        source_match = source in pins and (ROOT / source).is_file() and digest(ROOT / source) == pins[source]
        inputs_match = source_match and valid_context(pins)
        if isinstance(cases, list):
            cases = len(cases)
        found[row['id']].append(dict(receipt=path, scope=details, suite=suite, cases=cases,
                                     canonical_source_hash_matches=source_match, all_listed_inputs_current=inputs_match))

    for path in sorted((ROOT / 'evidence').glob('*.json')):
        document = load(path)
        if not isinstance(document, dict):
            continue
        name = path.relative_to(ROOT).as_posix()
        known_module = next((module for module, prefix in [('HERCULES.EXE', 'host_'), ('ENG1.DLL', 'eng1_'),
                         ('ENG3.DLL', 'eng3_'), ('TITLE.DLL', 'title_')] if path.name.startswith(prefix)), None)
        if path.name == 'title_behavioral_validation.json':
            for result in document['functions']:
                record(by_rva.get((result['module'], number(result['rva']))), name,
                       result['contract'] + ' ' + result['limits'], {}, 'reviewed TITLE fixture or differential', result.get('cases'))
        if path.name == 'eng1_native_behavioral_validation.json':
            for profile in ('color', 'actor_pipeline'):
                result = document[profile]
                for at in result['native_rvas']:
                    scope = ' '.join(result['limitations'])
                    if profile == 'color':
                        scope = 'Low-byte color semantics only. Raw callback DWORD has a recorded disagreement. ' + scope
                    record(by_rva.get(('ENG1.DLL', number(at))), name, scope,
                           result['context_sha256'], profile, result.get('native_states'))
        suites = [(None, document)] + [(part, document[part]) for part in ('differential', 'canonical_differential', 'after')
                                       if isinstance(document.get(part), dict)]
        for suite, result in suites:
            if result.get('all_equal') is not True:
                continue
            targets = set(BEHAVIOR_ENTRIES.get(path.name, ()))
            for key in ('by_entry', 'by_function'):
                for label in result.get(key, {}):
                    if label in by_id:
                        targets.add(convergence.key(by_id[label]))
                    elif re.fullmatch(r'0x[0-9a-f]+', label):
                        targets.add(number(label))
                    elif re.fullmatch(r'[A-Z0-9]+\.(?:DLL|EXE):0x[0-9a-f]+', label):
                        module, at = label.split(':')
                        targets.add((module, number(at)))
                    elif len(candidates[label]) == 1:
                        targets.add(convergence.key(candidates[label][0]))
            context = result.get('input_sha256', result.get('build', {}).get('input_sha256', {}))
            if not isinstance(context, dict):
                context = {}
            scope = {'summary': result.get('scope', document.get('scope')), 'limits': result.get('limits', result.get('limitations', document.get('limits')))}
            for target in sorted(targets, key=str):
                key = ('ENG1.DLL', target) if isinstance(target, int) else target
                record(by_rva.get(key), name, scope, context, suite or 'native/source differential', result.get('case_count', result.get('cases')))
        if known_module == 'HERCULES.EXE':
            # Host receipts put bounded comparison results next to an explicit native
            # function inventory. Prefer explicit executed roles when the receipt has them.
            for suite in ('validation', 'fixture'):
                result = document.get(suite)
                if not isinstance(result, dict) or not any(result.get(key) is True for key in
                        ('all_equal', 'all_normal_semantic_projections_equal')):
                    continue
                measurement = document.get('measurement', {})
                functions = (document.get('functions') or measurement.get('functions') or
                             ([document['function']] if isinstance(document.get('function'), dict) else []))
                if not isinstance(functions, list):
                    continue
                roles = next((result[key] for key in ('actual_roles', 'executed_actual_roles', 'executed_roles')
                              if isinstance(result.get(key), list)), [])
                source_list = document.get('sources', [])
                context = {r['path']: r['sha256'] for r in source_list if isinstance(r, dict)
                           and isinstance(r.get('path'), str) and isinstance(r.get('sha256'), str)}
                private = next((result.get(k) for k in ('report', 'receipt', 'private_receipt')
                                if isinstance(result.get(k), dict)), {})
                receipt = ROOT / normalized(private.get('path', ''))
                if private.get('sha256') and receipt.is_file() and digest(receipt) == private['sha256']:
                    measured = load(receipt)
                    inputs = measured.get('input_sha256', measured.get('build', {}).get('input_sha256', {}))
                    if isinstance(inputs, dict):
                        context.update(inputs)
                scope = dict(summary=document.get('scope'), limits=document.get('limits'),
                             compared=result.get('checks', result.get('compared')),
                             modeled=result.get('modeled_boundaries', result.get('models')),
                             projection_exclusions=result.get('projection_exclusions'))
                for item in functions:
                    if not isinstance(item, dict) or (roles and item.get('role') and item['role'] not in roles):
                        continue
                    at = item.get('rva', item.get('native_rva'))
                    matching = [r for r in candidates[item.get('symbol')] if convergence.key(r)[0] == known_module]
                    row = by_rva.get((known_module, number(at))) if at is not None else matching[0] if len(matching) == 1 else None
                    record(row, name, scope, context, 'bounded host native/source comparison',
                           result.get('case_count', result.get('cases', result.get('normal_cases'))))
    oracle_images = {}
    for path in sorted((ROOT / 'evidence/behavior').glob('*/receipts/*.json')):
        receipt = load(path)
        if not isinstance(receipt, dict) or receipt.get('result') != 'unsat':
            continue
        row = by_id.get(receipt['id'])
        if (row is None or receipt.get('input_domain_satisfiable') != 'sat'
                or receipt.get('termination_coverage') != 'unsat'
                or any(receipt[key] != row[key] for key in ('rva', 'size', 'symbol', 'source', 'target'))
                or receipt['build']['flags'] != row['flags']
                or receipt['original_image_sha256'] != row['target_sha256']):
            continue
        if row['target'] not in oracle_images:
            oracle_images[row['target']] = PE(ROOT / row['target'])
        image = oracle_images[row['target']]
        extent = image.read_rva(number(row['rva']), row['size'])
        query = path.with_suffix('.smt2')
        if (sha256(image.data).hexdigest() != row['target_sha256'] or
                sha256(extent).hexdigest() != receipt['original_extent_sha256'] or
                not query.is_file() or digest(query) != receipt['smt2_sha256']):
            continue
        record(row, path.relative_to(ROOT).as_posix(),
               dict(domain=receipt['scope'], comparison=receipt['comparison'], assumptions=receipt['binding_assumptions']),
               receipt['build']['context'], 'bounded symbolic UNSAT proof')
    return {row['id']: dict(module=convergence.key(row)[0], rva=row['rva'], size=row['size'], status=row['status'],
                            source=row['source'], receipts=found[row['id']]) for row in eligible if row['id'] in found}


def modern(path, revision):
    if not path.is_file():
        return dict(state='n2 report unavailable')
    document = load(path)
    recorded = document.get('repository_head', document.get('head', document.get('commit', document.get('base'))))
    units = document.get('units', document.get('files', []))
    if isinstance(units, dict):
        units = [dict(result, source=key) for key, result in units.items() if isinstance(result, dict)]
    if isinstance(document.get('results'), list):
        units = [*units, *document['results']]
    for phase in ('baseline', 'compat'):
        matrix = document.get(phase, {})
        if isinstance(matrix, dict) and isinstance(matrix.get('results'), list):
            units.extend(dict(result, phase=phase) for result in matrix['results'])
    per_module = defaultdict(Counter)
    outcomes = defaultdict(list)
    for unit in units:
        source = unit.get('source', unit.get('path', unit.get('unit', ''))).replace('\\', '/')
        match_ = re.search(r'(?:^|/)src/(pc|title|eng1|eng3|shared)/', source, re.I)
        if not match_:
            continue
        module = dict(pc='EXE', title='TITLE', eng1='ENG1', eng3='ENG3', shared='shared')[match_[1].lower()]
        results = unit.get('compilers', unit.get('results', unit))
        if isinstance(unit.get('compiler'), str):
            label = ' '.join(filter(None, (unit['compiler'], unit.get('phase', document.get('phase')))))
            results = {label: unit}
        for compiler, result in results.items():
            if compiler in ('path', 'source', 'module') or not isinstance(result, dict):
                continue
            outcome = result.get('ok', result.get('status'))
            if outcome in (True, 'ok', 'pass', 'passed'):
                outcomes[module, source, compiler].append(True)
            elif outcome in (False, 'fail', 'failed', 'error'):
                outcomes[module, source, compiler].append(False)
    for (module, _, compiler), values in outcomes.items():
        coverage = 'all profiles ok' if all(values) else 'some profiles ok' if any(values) else 'no profiles ok'
        per_module[module][compiler + ' ' + coverage] += 1
    return dict(state='current' if recorded == revision else 'historical or unpinned revision',
                receipt=str(path), head=recorded, counts={m: dict(v) for m, v in per_module.items()},
                reported_summary=document.get('summary', document.get('coverage')))


def closed_families(rows):
    result = convergence.build(dict(functions=rows), annotations=load('evidence/convergence_families.json'))
    families = result['research_families']
    return dict(codegen_closed=[f['id'] for f in families if not f['pending_codegen_functions']],
                strict_closed=[f['id'] for f in families if all(m['category'] in ('strict', 'relocated', 'linked_strict') for m in f['members'])],
                total=len(families), scope='Checked-in convergence families. Codegen closure admits CODEGEN_SIMILAR.')


def graph_family_closure(path, functions, data, links):
    if not path.is_file():
        return None
    baseline = load(path)
    states = {}
    for family in baseline['families']:
        pending, unmeasured = [], []
        for qualified in family['link_symbols']:
            module, symbol = qualified.split(':', 1)
            unresolved = links[module]['unresolved']
            if unresolved is None:
                unmeasured.append(qualified)
            elif symbol in unresolved:
                pending.append(qualified)
        for key, entry in family['member_details'].items():
            module, at = entry['module'], entry['rva']
            if entry['kind'] == 'function' and not entry.get('source') and not functions[module].get(at, {}).get('row'):
                pending.append(key + ' source')
            if entry.get('owner_issue'):
                if module not in data:
                    unmeasured.append(key + ' owner')
                elif not any(obj['rva'] <= at < obj['rva'] + obj['covered_size'] for obj in data[module]['objects']):
                    pending.append(key + ' owner')
        states[family['id']] = dict(state='open' if pending else 'unmeasured' if unmeasured else 'closed',
                                    pending=pending, unmeasured=unmeasured)
    return dict(baseline_head=baseline['head'], states=states,
                counts=dict(Counter(value['state'] for value in states.values())),
                scope='Named production link externals and baseline missing body and owner checks.')


def print_report(report):
    print(f"HEAD {report['head']}  recovery {report['recovery_sha256'][:12]}")
    print('Module  Missing funcs / bytes   Unresolved fn/data/?  Missing owners  Behavior receipts/current  Link')
    for module in MODULES:
        cover = report['coverage'][module]['missing_map']
        link = report['links'][module]
        values = link['unresolved_counts']
        unresolved = 'unmeasured' if values is None else '/'.join(str(values.get(k, 0)) for k in ('function', 'data', 'untyped'))
        data = report['data'].get(module)
        owners = len(data['missing_owner_symbols']) if data else 'unmeasured'
        tested = [row for row in report['behavior'].values() if row['module'] == module]
        current = sum(any(receipt['all_listed_inputs_current'] for receipt in row['receipts']) for row in tested)
        behavior_count = f'{len(tested)}/{current}'
        print(f"{SHORT[module]:6}  {cover['functions']:6,} / {cover['bytes']:9,}  {unresolved:20}  {str(owners):14}  {behavior_count:25}  {link['state']}")
    family = report['closed_families']
    print(f"Convergence families closed  {len(family['strict_closed'])} strict, {len(family['codegen_closed'])}/{family['total']} at codegen scope")
    if family_link := report.get('graph_family_closure'):
        print('Reconstruction-family closure  ' + ', '.join(f'{name} {count}' for name, count in sorted(family_link['counts'].items())))
    if report['eng1_projection']:
        counts = report['eng1_projection']['counts']
        print(f"ENG1 r1 repaired projection  {sum(counts.values())} unresolved names {counts}")
    toolchains = report['modern']
    print('Modern x86 compile coverage  ' + toolchains['state'])
    for module, outcomes in toolchains.get('counts', {}).items():
        print(f"  {module}  " + ', '.join(f'{name} {count}' for name, count in sorted(outcomes.items())))
    if not toolchains.get('counts') and toolchains.get('reported_summary'):
        print('  ' + str(toolchains['reported_summary']))
    for milestone in report['milestones']:
        print(f"Runtime  {milestone['name']}  [{milestone['status']}]  {milestone['scope']}")
    if not report['milestones']:
        print('Runtime  milestones configuration unavailable')
    print('Behavior counts cover scoped finite comparisons and bounded symbolic proofs on non-strict ledger rows.')
    print('Missing source uses diagnostic map extents. Rows without a ledger or configured source provider are listed in the JSON report.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=WORK)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--milestones', type=Path, default=ROOT / 'config/milestones.json')
    parser.add_argument('--modern', type=Path, default=ROOT / 'work/campaign_s/n2/report.json')
    parser.add_argument('--eng1-projection', type=Path, default=HISTORICAL_LINK)
    parser.add_argument('--family-baseline', type=Path, default=BASELINE_CACHE / 'families.json')
    parser.add_argument('--refresh-links', action='store_true', help='Run configured source-only links and cache the receipts')
    parser.add_argument('--refresh-data', action='store_true', help='Compile canonical consistency profiles and cache the data audit')
    args = parser.parse_args()
    cache = args.cache.resolve()
    if not cache.is_relative_to(ROOT / 'work'):
        parser.error('Cache belongs under ignored work/')
    revision, state_hash, source_hash = head(), digest(ROOT / 'recovery.json'), fingerprint()
    rows = load('recovery.json')['functions']
    cover, functions = coverage(rows)
    links, identities = link_metrics(rows, cache, revision, state_hash, source_hash, args.refresh_links)
    historical = projection(state_hash, args.eng1_projection.resolve())
    ranking = {module: link['unresolved'] for module, link in links.items() if link['unresolved'] is not None}
    ranking_scope = {module: 'configured source-only link' for module in ranking}
    if historical and 'ENG1.DLL' not in ranking:
        ranking['ENG1.DLL'] = historical['unresolved']
        ranking_scope['ENG1.DLL'] = historical['scope']
    data = current_data(cache, revision, state_hash, source_hash, args.refresh_data)
    report = dict(head=revision, recovery_sha256=state_hash, source_fingerprint=source_hash, coverage=cover,
                  links=links, data=data, graph_family_closure=graph_family_closure(args.family_baseline, functions, data, links),
                  collisions=collisions(rows, identities), behavior=behavior(rows), closed_families=closed_families(rows),
                  eng1_projection=historical, eng1_manifest=reconcile(rows, functions, links['ENG1.DLL'], historical),
                  ranking_links=ranking, ranking_link_scope=ranking_scope, modern=modern(args.modern, revision),
                  milestones=load(args.milestones)['milestones'] if args.milestones.is_file() else [])
    if (revision, state_hash, source_hash) != (head(), digest(ROOT / 'recovery.json'), fingerprint()):
        raise ValueError('Checkout changed during progress measurement')
    write(args.output or cache / 'metrics.json', report)
    print_report(report)


if __name__ == '__main__':
    main()
