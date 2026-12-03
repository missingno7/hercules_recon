"""Regenerate the completion map, candidate registry and queue (planning only).

No original program is launched and no acceptance state is written. The universe
is the union of ledger extents, recorded function-map leads, config entries and
observed data identities/cells; it is NOT a complete partition of image bytes.
Run: python scripts/completion.py --output work/completion/
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict, deque
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
MODULES = {'exe': 'HERCULES.EXE', 'title': 'TITLE.DLL',
           'eng1': 'ENG1.DLL', 'eng3': 'ENG3.DLL'}
SHORT = {v: k for k, v in MODULES.items()}
STRICT = {'FUNCTION_MATCH', 'FUNCTION_MATCH_RAW', 'FUNCTION_MATCH_RELOCATED', 'LINKED_MATCH'}
SCOPE = 'Planning only; recovery.json alone grants function acceptance.'
PRUNE = {'.git', 'scratch', 'node_modules', '__pycache__', 'objects', 'obj',
         'build', 'rehearsal', 'rehearsal_2', 'rehearsal_3', 'compiler_events'}
FORMULA = ('1000*equivalence_failure + 900*frame_difference + 250*level_stop '
           '+ 40*levels + 8*link_symbols + 4*rows_freed + min(100,dependents) '
           '+ (min(100,dependents) if owner/type unknown else 0) '
           '- min(40,ceil(size/128)) - min(40,2*circular_group_size)')
ID_RE = re.compile(r'\b(?:exe|title|eng1|eng3)\.[A-Za-z0-9_]+\b')
ADDR_RE = re.compile(r'\b(HERCULES(?:\.EXE)?|EXE|PC|TITLE(?:\.DLL)?|ENG[13](?:\.DLL)?)'
                     r'\s*[:| ]\s*(0x[0-9a-fA-F]+|[0-9a-fA-F]{4,8})\b', re.I)


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=1, ensure_ascii=False) + '\n').encode('utf-8')


def num(value):
    return int(value, 0) if isinstance(value, str) else int(value)


def norm(value):
    return str(value).replace('\\', '/')


def module_of(row):
    module = row.get('module') or Path(norm(row.get('target', ''))).name.upper()
    return module if module in SHORT else MODULES.get(row.get('id', '').split('.')[0])


def key(module, rva):
    return f'{SHORT[module].upper()}:{num(rva):05x}'


def walk(root, base):
    """Never enter disposable full checkouts; frozen package inputs stay visible."""
    for directory, dirs, files in os.walk(root / base, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in PRUNE and not d.startswith(('build-', 'rehearsal_'))
                         and not (Path(directory) / d).is_symlink())
        for name in sorted(files):
            yield (Path(directory) / name).relative_to(root).as_posix()


class Inputs:
    def __init__(self, root):
        self.root = root
        self.hashes = {}
        self.gaps = set()
        self._bytes = {}

    def path(self, name):
        p = (self.root / norm(name)).resolve()
        return p  # Reads may verify absolute compiler/include pins outside the checkout.

    def blob(self, name):
        name = norm(name)
        if name not in self._bytes:
            p = self.path(name)
            try:
                data = p.read_bytes() if p and p.is_file() else None
            except OSError:
                data = None
                self.gaps.add('Unreadable pinned input: ' + name)
            self.hashes[name] = sha256(data).hexdigest() if data is not None else None
            self._bytes[name] = data
        return self._bytes[name]

    def digest(self, name):
        self.blob(name)
        return self.hashes[norm(name)]

    def read(self, name, optional=True):
        data = self.blob(name)
        if data is None:
            if not optional:
                self.gaps.add('Missing input: ' + norm(name))
            return {}
        try:
            return json.loads(data.decode('utf-8-sig'))
        except (ValueError, UnicodeError) as error:
            self.gaps.add(f'Unreadable JSON {name}: {type(error).__name__}')
            return {}

    def pins(self, pins):
        return bool(pins) and all(self.digest(p) == h for p, h in pins.items())


def claims(inputs, files):
    """Claims remain excluded until explicitly released, including inactive lanes."""
    held = defaultdict(set)
    releases = []
    for name in sorted(f for f in files if f.endswith(('claims.txt', 'ownership.md'))):
        text = (inputs.blob(name) or b'').decode('utf-8-sig', errors='replace')
        released_section = False
        for line in text.splitlines():
            if line.startswith('#'):
                released_section = 'released' in line.lower()
            is_release = released_section or bool(re.match(r'\s*(?:released|release)\b', line, re.I))
            ids = ID_RE.findall(line)
            addresses = []
            for mod, at in ADDR_RE.findall(line):
                short = mod.lower().split('.')[0]
                short = 'exe' if short in ('hercules', 'pc') else short
                addresses.append(key(MODULES[short], int(at, 16)))
            if is_release:
                # Table: Address | From | To | Date. Release only the old owner,
                # never a subsequent claim by the new owner.
                columns = [c.strip() for c in line.strip('|').split('|')]
                old = columns[1].split()[0] if len(columns) >= 4 and columns[1] else None
                releases.extend((token, old) for token in ids + addresses)
            else:
                for token in ids + addresses:
                    held[token].add(name)
                # Ownership tables also explicitly reserve source files/directories.
                for token in re.findall(r'(?:src|scripts|port|config)/[\w./-]+', line):
                    held[token].add(name)
    for token, old in releases:
        held[token] = {p for p in held[token] if old and f'/{old}/' not in p}
    return held


def source_state(row, inputs):
    if not row.get('source') or inputs.digest(row['source']) is None:
        return 'missing'
    status = row.get('status')
    return 'strict' if status in STRICT else status if status in {'RECONSTRUCTED', 'CODEGEN_SIMILAR'} else 'RECONSTRUCTED'


def universe(inputs, ledger):
    rows = {}
    configs = {}
    for mod in MODULES.values():
        led = {num(r['rva']): r for r in ledger if module_of(r) == mod}
        path = f'work/realignment/census/function_map_{mod.lower()}.json'
        spans = {num(r['rva']): r for r in inputs.read(path, False).get('functions', [])}
        config_path = f'config/{"pc" if mod == "HERCULES.EXE" else SHORT[mod]}/sources.json'
        config = inputs.read(config_path)
        configs[mod] = config
        providers = {num(r['rva']): r for r in config.get('functions', []) if r.get('rva') is not None}
        starts = sorted(set(led) | set(spans) | set(providers))
        covered = 0
        for index, at in enumerate(starts):
            if at not in led and at < covered:
                continue
            original = led.get(at, {})
            span = spans.get(at, {})
            provider = providers.get(at, {})
            size = original.get('size', span.get('size', provider.get('size', 0)))
            if original:
                covered = at + size
            elif index + 1 < len(starts):
                size = min(size, starts[index + 1] - at)
            source = original.get('source') or provider.get('source')
            k = key(mod, at)
            rows[k] = dict(id=original.get('id', k), address=k, module=mod, rva=at,
                           kind='function', size=size, ledger_status=original.get('status'),
                           source=source, source_state=source_state(dict(original, source=source), inputs),
                           symbol=original.get('symbol', provider.get('symbol')),
                           provider=provider or None, config=config_path,
                           universe_evidence=['recovery.json'] if original else [path] if span else [config_path],
                           boundary='ledger' if original else 'diagnostic lead')
    graph_path = 'work/campaign_s/b1/graph.json'
    graph = inputs.read(graph_path, False)
    data_path = 'work/campaign_s/b1/data.json'
    audit = inputs.read(data_path, False)
    objects = {(m, num(r['rva'])): r for m, v in audit.get('data', {}).items()
               for r in v.get('objects', []) if r.get('rva') is not None}
    audited = set(objects)
    for k, n in graph.get('nodes', {}).items():
        if n.get('kind') in {'data', 'data_cell'} and n.get('module') in SHORT:
            objects.setdefault((n['module'], num(n['rva'])), n)
    for (mod, at), obj in sorted(objects.items()):
        k = key(mod, at)
        # A conflicting code/data identity must not erase the function row.
        if k in rows:
            k += ':data'
        owners = obj.get('owners', [])
        rows[k] = dict(id=k, address=key(mod, at), module=mod, rva=at, kind='data',
                       size=obj.get('size', 0), names=obj.get('names', []), owners=owners,
                       source=None, source_state='RECONSTRUCTED' if owners else 'missing',
                       provider=None, owner_state='recorded' if owners else 'unknown',
                       type_state='unknown', owner_issue=obj.get('owner_issue'),
                       universe_evidence=[data_path if (mod, at) in audited else graph_path],
                       boundary='observed identity/cell; aggregate boundaries may be unknown')
    # Data owner source profiles are independently recorded in binding evidence.
    accepted_bindings = {r['id']: r for r in ledger if r.get('status') == 'FUNCTION_MATCH_RELOCATED'}
    names = defaultdict(list)
    for row in rows.values():
        for name in row.get('names', []):
            names[(row['module'], name)].append(row)
    for path in sorted(walk(inputs.root, 'evidence')):
        if not path.endswith('.json') or path.startswith('evidence/behavior/'):
            continue
        doc = inputs.read(path)
        if not isinstance(doc, dict):
            continue
        functions = doc.get('functions', {})
        if not isinstance(functions, dict):
            continue
        for fid, binding in functions.items():
            if not isinstance(binding, dict):
                continue
            mod = MODULES.get(fid.split('.')[0])
            accepted = accepted_bindings.get(fid, {})
            proof = accepted.get('proof', {})
            bound = (norm(proof.get('bindings_path', '')) == path and
                     sha256(json.dumps(binding, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                     == proof.get('bindings_sha256'))
            for name, info in binding.get('symbols', {}).items():
                if not isinstance(info, dict):
                    continue
                owner = info.get('source') or info.get('owner_source') or (info.get('owner') or {}).get('source')
                if bound and info.get('kind') in {'data', 'bss'} and info.get('rva') is not None:
                    address = key(mod, info['rva'])
                    data_key = address + ':data' if address in rows and rows[address]['kind'] == 'function' else address
                    if data_key not in rows:
                        rows[data_key] = dict(id=data_key, address=address, module=mod, rva=num(info['rva']),
                            kind='data', size=info.get('size', 0), names=[name], owners=[], source=None,
                            source_state='missing', provider=None, owner_state='unknown', type_state='unknown',
                            universe_evidence=[path], boundary='accepted reference identity; aggregate type may be unknown')
                        names[(mod, name)].append(rows[data_key])
                    elif name not in rows[data_key].get('names', []):
                        rows[data_key].setdefault('names', []).append(name)
                        names[(mod, name)].append(rows[data_key])
                if owner:
                    for row in names[(mod, name)]:
                        if inputs.digest(owner):
                            row.setdefault('owner_sources', []).append(dict(source=owner, evidence=path))
                            row['source'] = owner
                            row['source_state'] = 'RECONSTRUCTED'
                            row['owner_state'] = 'source_profile_recorded'
                            row['type_state'] = 'extent_known_type_unknown' if info.get('size') else 'unknown'
                            row['size'] = max(row['size'], info.get('size', 0))
    for row in rows.values():
        if row['kind'] != 'data':
            continue
        selection = configs.get(row['module'], {})
        for unit in selection.get('additional_sources', []):
            if isinstance(unit, dict) and unit.get('source') == row.get('source'):
                row['provider'] = unit
                break
        row['names'] = sorted(set(row.get('names', [])))
        row['owner_sources'] = sorted({(v['source'], v['evidence']) for v in row.get('owner_sources', [])})
    return rows, graph, audit


def behavior(inputs, files):
    result = defaultdict(list)
    for path in sorted(files):
        if not path.endswith('.json'):
            continue
        if not (path.startswith('evidence/behavior/') or any(
                path.startswith('work/campaign_s/' + lane + '/') for lane in ('eqv', 'eqvfx', 'eoT'))):
            continue
        if any('/' + part + '/' in path for part in ('inputs', 'fixtures', 'accounting', 'active')):
            continue
        doc = inputs.read(path)
        if not isinstance(doc, dict):
            continue
        symbolic = 'result' in doc and 'query_sha256' in doc
        finite = 'cases_run' in doc and 'passed' in doc
        frame = doc.get('kind') in {'frame_exact', 'frame_comparison', 'frame_difference'}
        if not (symbolic or finite or frame):
            continue
        funcs = doc.get('functions', [])
        entries = {c.get('entry') for c in doc.get('cases', []) if isinstance(c, dict)}
        ids = ([doc['id']] if symbolic and 'id' in doc else
               sorted(entries - {None}) if entries else
               [f['id'] for f in funcs if isinstance(f, dict) and 'id' in f])
        if frame:
            ids = doc.get('function_ids', ids)
        if symbolic:
            success = (doc.get('result') == 'unsat' and doc.get('input_domain_satisfiable') == 'sat'
                       and doc.get('termination_coverage') == 'unsat')
            outcome = 'pass' if success else 'failure' if doc.get('result') == 'sat' else 'unknown'
            build = doc.get('build', {})
            context = build.get('context', doc.get('inputs_sha256', {}))
            source = build.get('source', doc.get('source', ''))
            sources = {norm(source): doc.get('source_sha256') or
                       context.get(source, context.get(norm(source).replace('/', '\\')))}
        elif frame:
            outcome = ('pass' if doc.get('equal') is True else 'failure' if doc.get('equal') is False
                       or doc.get('kind') == 'frame_difference' else 'unknown')
            sources = doc.get('source_sha256', {})
            context = doc.get('context_sha256', sources)
        else:
            success = bool(doc.get('cases_run')) and doc.get('passed') == doc['cases_run'] and not doc.get('first_divergence')
            outcome = 'pass' if success else 'failure' if doc.get('cases_run', 0) > doc.get('passed', 0) else 'unknown'
            builds = doc.get('builds', [])
            sources = {norm(b['source']): b.get('source_sha256') for b in builds if b.get('source')}
            context = doc.get('provenance', {}).get('source_sha256', {})
            if not isinstance(context, dict):
                context = {}
        prov = doc.get('provenance', {})
        oracle = doc.get('original_image_sha256', doc.get('target_sha256', prov.get('target_sha256')))
        for fid in ids:
            toolchain = prov.get('toolchain', {})
            result[fid].append(dict(evidence=path, kind='symbolic' if symbolic else 'frame' if frame else 'finite',
                                    outcome=outcome, sources=sources, context=context,
                                    target_sha256=oracle, cases=doc.get('cases_run'),
                                    scope=doc.get('scope'), compiler=doc.get('compiler') or (toolchain.get('kind') if isinstance(toolchain, dict) else toolchain),
                                    first_divergence=doc.get('first_divergence')))
    return result


def attach_behavior(inputs, receipt, source, digest, target_hash):
    r = dict(receipt)
    source_ok = bool(digest) and r['sources'].get(norm(source or '')) == digest
    # Context is validated separately: an unchanged top-level C file alone does
    # not make an old include-dependent result current.
    context = {p: h for p, h in r['context'].items() if norm(p) != norm(source or '') and
               not norm(p).endswith('/' + norm(source or ''))}
    context_ok = not context or inputs.pins(context)
    r['freshness'] = ('current_source_and_oracle' if source_ok and context_ok and
                      r['target_sha256'] == target_hash else 'stale_or_unpinned')
    return r


def enrich(inputs, rows, graph, audit, receipts, ledger):
    by_id = {r['id']: r for r in rows.values()}
    original = {r['id']: r for r in ledger}
    for r in rows.values():
        r.update(behavior=[], need=dict(levels=[], title_to_level='unknown', production_link=[]),
                 blocking=[], dependents=dict(callers=[], data_users=[], waiting_rows=[], families=[], unlock_count=0),
                 circular_class_a=dict(state='unavailable', groups=[]))
        for rec in receipts.get(r['id'], []):
            r['behavior'].append(attach_behavior(inputs, rec, r.get('source'),
                inputs.digest(r['source']) if r.get('source') else None,
                original.get(r['id'], {}).get('target_sha256')))
    coverage_path = 'work/campaign_s/eqv/coverage.json'
    coverage = inputs.read(coverage_path, False)
    for f in coverage.get('functions', []):
        r = by_id.get(f['id'])
        if r:
            r['need']['levels'] = [dict(level=level, **v, evidence=coverage_path)
                                   for level, v in sorted(f.get('levels', {}).items()) if v.get('hits', 0) > 0]
    adjacency = defaultdict(set)
    for e in graph.get('edges', []):
        source, target = e['source'], e['target']
        if e['kind'] not in {'slot_address_value', 'code_address_operand'}:
            adjacency[source].add(target)
        if target in rows:
            r = rows[target]
            group = 'callers' if r['kind'] == 'function' else 'data_users'
            r['dependents'][group].append(source)
    # Reachability is a static may-path, never evidence of execution.
    frontier = deque(v for label, v in graph.get('roots', {}).items()
                     if any(s in label.lower() for s in ('title', 'entry', 'level')))
    visited = set(frontier)
    while frontier:
        for target in adjacency[frontier.popleft()]:
            if target not in visited:
                visited.add(target)
                frontier.append(target)
    for address in visited & rows.keys():
        rows[address]['need']['title_to_level'] = 'static_may_path'
    for r in rows.values():
        r['dependents']['evidence'] = ['work/campaign_s/b1/graph.json', 'work/blockers/queue_now.json']
        for group in ('callers', 'data_users'):
            r['dependents'][group] = sorted(set(r['dependents'][group]))
    family_path = 'work/campaign_s/b1/families.json'
    for f in inputs.read(family_path).get('families', []):
        for address in f.get('members', []):
            if address in rows:
                rows[address]['dependents']['families'].append(f['id'])
    # SCCs of the native graph are not consistency class-A groups.
    consistency_path = 'work/campaign_s/F1/final_consistency.json'
    consistency = inputs.read(consistency_path)
    for r in rows.values():
        grade = consistency.get('grades', {}).get(r['id'])
        r['circular_class_a']['recorded_grade'] = grade
        r['circular_class_a']['evidence'] = consistency_path
    groups = consistency.get('circular_class_a_groups', [])
    for group in groups:
        members = group.get('members', [])
        for member in members:
            if member in by_id:
                by_id[member]['circular_class_a'].update(state='recorded', groups=[
                    dict(id=group['id'], size=len(members), evidence=consistency_path)])
    if not groups:
        inputs.gaps.add('Consistency reports expose grades but no circular class-A membership; native SCCs are not substituted.')
    blocker_path = 'work/blockers/queue_now.json'
    blockers = inputs.read(blocker_path)
    symbols = defaultdict(set)
    for address, r in rows.items():
        for name in r.get('names', []) + ([r['symbol']] if r.get('symbol') else []):
            symbols[(r['module'], name)].add(address)
    for b in blockers.get('rows', []):
        if original.get(b.get('id'), {}).get('status') in STRICT:
            continue
        for ref in b.get('refs', []):
            if ref['kind'] in {'local', 'import', 'known', 'function_accepted', 'function_shape_equal'}:
                continue
            for address in symbols[(b['module'], ref['symbol'])]:
                rows[address]['dependents']['waiting_rows'].append(b['id'])
    for r in rows.values():
        waiting = sorted(set(r['dependents']['waiting_rows']))
        r['dependents']['waiting_rows'] = waiting
        r['dependents']['unlock_count'] = len(waiting)
    # Config-selected production receipts, not probe diagnostic closure.
    for short in ('title', 'eng1'):
        path = f'work/campaign_s/b1/{short}-build.json'
        doc = inputs.read(path).get('receipt', {})
        current = (doc.get('recovery_sha256') == inputs.digest('recovery.json') and
                   inputs.pins(doc.get('context_sha256', {})) and
                   doc.get('config_sha256') == inputs.digest(f'config/{short}/sources.json'))
        for name in doc.get('unresolved', []):
            for address in symbols[(MODULES[short], name)]:
                rows[address]['need']['production_link'].append(dict(symbol=name, evidence=path, current=current))
        if not current:
            inputs.gaps.add(f'Production closure {path} is recorded/stale, not current.')
    return by_id, symbols


def stops(inputs, files, ledger=()):
    result = []
    # A results.json per lane is the authoritative summary within that lane;
    # capture receipts are used only when that summary is unavailable.
    for lane in ('lv1', 'e3up'):
        selected = [p for p in files if p.startswith(f'work/campaign_s/{lane}/') and
                    p.endswith(('results.json', 'handoff.json', 'capture.json'))]
        summary = f'work/campaign_s/{lane}/results.json'
        if summary in selected:
            selected = [summary]
        else:
            # Explicit numbered captures supersede earlier diagnostic frontiers.
            # Choose per level; latest.json alone names only the last level run.
            newest = {}
            for path in selected:
                ordinal = re.search(r'/(?:runs|sweeps)/(\d+)/level(\d+)/capture.json$', path)
                if ordinal:
                    run, level = map(int, ordinal.groups())
                    if level not in newest or newest[level][0] < run:
                        newest[level] = (run, path)
            if newest:
                selected = [path for _, path in sorted(newest.values())]
        for path in sorted(selected):
            doc = inputs.read(path)
            levels = doc.get('levels', []) if isinstance(doc, dict) else []
            if isinstance(levels, dict):
                levels = [dict(v, level=k) for k, v in levels.items() if isinstance(v, dict)]
            if doc.get('first_stop'):
                levels = [doc]
            elif 'stop' in doc:
                stop = doc['stop']
                if isinstance(stop, list):
                    stop = stop[0] if stop else None
                selection = doc.get('settings', doc.get('selection', {}))
                levels = [dict(level=selection.get('level', path), first_stop=stop)]
            for level in levels:
                stop = level.get('first_stop')
                if not isinstance(stop, dict):
                    continue
                at = stop.get('original_rva')
                mod = 'ENG1.DLL' if lane == 'lv1' else 'ENG3.DLL'
                identity_evidence = None
                if at is None:
                    caller = stop.get('name') if stop.get('kind') == 'function' else stop.get('caller', {}).get('name')
                    caller = caller or stop.get('terminal_host_call', {}).get('caller', {}).get('name')
                    caller = (caller or '').lstrip('_').split('@')[0]
                    identities = [r for r in ledger if module_of(r) == mod and
                                  r.get('symbol', '').lstrip('_').split('@')[0] == caller]
                    if len(identities) == 1:
                        at = identities[0]['rva']
                        identity_evidence = 'recovery.json:' + identities[0]['id']
                result.append(dict(level=level.get('level', level.get('name', path)), module=mod,
                                   address=key(mod, at) if at else None, stop=stop, evidence=path,
                                   identity_evidence=identity_evidence))
        if not selected:
            inputs.gaps.add(f'No structured current level stop receipt for {lane}; handoff prose is not parsed as proof.')
    return result


def frame_runs(inputs, files, rows):
    """Preserve whole-run frame evidence without granting per-function equivalence."""
    runs = []
    for path in sorted(p for p in files if p.endswith('/capture_comparison.json')):
        doc = inputs.read(path)
        if not isinstance(doc, dict) or 'original_identical' not in doc:
            continue
        originals = doc.get('original_capture_provenance', [])
        projection = doc.get('build', {})
        item = dict(evidence=path, scope=doc.get('scope'), settings=doc.get('settings'),
                    original_frames_equal=doc['original_identical'], first_divergence=doc.get('first_divergence'),
                    original_capture_provenance=originals, build=projection,
                    frame_count=len(doc.get('frame_tape', [])), function_equivalence=False)
        runs.append(item)
        source_hash = doc.get('candidate_sha256')
        for row in rows.values():
            if row.get('source') and source_hash and inputs.digest(row['source']) == source_hash:
                row.setdefault('frame_runs', []).append(dict(evidence=path, association='source hash in compared build; execution per function unproved',
                    frames_equal=doc['original_identical'], function_equivalence=False))
    return runs


def candidate_rank(candidate):
    measured = candidate.get('comparison', {})
    similarity = measured.get('masked_similarity')
    return (int(candidate.get('accepted_status') in STRICT),
            similarity if similarity is not None else -1,
            int(any(r['outcome'] == 'pass' and r['freshness'] == 'current_source_and_oracle'
                    for r in candidate.get('behavior', []))))


def choose(candidates):
    ordered = sorted(candidates, key=lambda c: (tuple(-v for v in candidate_rank(c)),
                                               c['origin'] != 'canonical', c['path']))
    best = candidate_rank(ordered[0])
    for c in ordered:
        c['winner'] = c is ordered[0]
        c['rank'] = list(candidate_rank(c))
        c['reason'] = ('highest strict/similarity/behavior rank; canonical then path breaks ties'
                       if c['winner'] else 'lower measured rank' if candidate_rank(c) < best
                       else 'equal evidence; deterministic canonical/path tie break')
    return ordered


def include_context(inputs, path, canonical):
    pending = [path]
    context = {}
    while pending:
        name = pending.pop()
        if name in context:
            continue
        blob = inputs.blob(name)
        if blob is None:
            continue
        context[name] = inputs.digest(name)
        for header in re.findall(r'^\s*#\s*include\s*"([^"]+)"', blob.decode('utf-8', errors='replace'), re.M):
            for parent in (Path(name).parent, Path(canonical).parent, Path('src/shared')):
                target = norm(parent / header)
                p = inputs.path(target)
                if p and p.is_file():
                    pending.append(target)
                    break
    return context


def compile_candidate(inputs, row, candidate, cache):
    import match
    flags = list(row.get('flags', []))
    if norm(candidate['path']) != norm(row['source']):
        flags.append('/I' + str((inputs.root / row['source']).parent))
    if not candidate.get('comparison_cacheable', True):
        from types import FunctionType
        compile_fn = FunctionType(match.compile_source.__code__, dict(match.compile_source.__globals__, ROOT=cache),
                                  argdefs=match.compile_source.__defaults__)
        obj, command = compile_fn(inputs.root / candidate['path'], flags)
        return obj, command, False
    from tu_artifacts import build_bundle
    bundle, hit = build_bundle(inputs.root / candidate['path'], flags,
                               toolchain=match.DEFAULT_TOOLCHAIN,
                               cache_root=inputs.root / 'work/tu_artifacts')
    return bundle['object_path'], bundle['command'], hit


def measure(inputs, row, candidate, cache, object_path=None):
    """Complete COFF contribution comparison, never reference acceptance."""
    from coff import COFF
    from masked import _compare_section
    from pe import PE
    obj = object_path or compile_candidate(inputs, row, candidate, cache)[0]
    coff = COFF(obj)
    pe = PE(inputs.root / row['target'])
    section = coff.function(row['symbol'])
    result = _compare_section(coff, section, coff.sections.index(section) + 1, pe, num(row['rva']), row['size'])
    width = max(result['compiled_size'], result['target_size'])
    result['masked_similarity'] = round(1 - result['differing_bytes'] / width, 6) if width else 0
    result['diagnostic'] = 'masked operand bytes; independent references unproved'
    result['raw_bytes_equal'] = section['data'] == pe.read_rva(num(row['rva']), row['size'])
    result['compiler_call_count'] = 1
    # Object/logs are regenerable; only the compact comparison survives.
    import shutil
    scratch = Path(obj).parent.resolve()
    if object_path is None and scratch.is_relative_to((cache / 'build').resolve()):
        shutil.rmtree(scratch)
    return result


def registry(inputs, ledger, files, receipts, output, budget):
    by_source = defaultdict(list)
    by_id = {r['id']: r for r in ledger}
    candidates = defaultdict(dict)
    unresolved = []

    def add(fid, path, origin, manifest=None, expected=None):
        path = norm(path)
        if fid not in by_id:
            return
        digest = inputs.digest(path)
        if digest is None:
            unresolved.append(dict(id=fid, path=path, manifest=manifest, reason='candidate absent'))
            return
        if expected and digest != expected:
            unresolved.append(dict(id=fid, path=path, manifest=manifest, reason='frozen hash mismatch'))
            return
        existing = candidates[fid].get(path)
        if existing:
            if manifest:
                existing['manifests'] = sorted(set(existing['manifests'] + [manifest]))
            return
        row = by_id[fid]
        accepted = row['status'] if origin == 'canonical' and digest == row.get('proof', {}).get('source_sha256', row.get('source_sha256')) else None
        candidates[fid][path] = dict(path=path, sha256=digest, origin=origin,
                                    manifests=[manifest] if manifest else [], accepted_status=accepted,
                                    comparison={}, behavior=[attach_behavior(inputs, r, row['source'], digest,
                                        row['target_sha256']) for r in receipts.get(fid, [])])

    for r in ledger:
        by_source[norm(r['source'])].append(r['id'])
        add(r['id'], r['source'], 'canonical')
    overlay_path = 'work/campaign_s/F1/init/probe_overlay/files.json'
    for f in inputs.read(overlay_path).get('files', []):
        for fid in by_source[norm(f['source'])]:
            add(fid, f['candidate'], 'probe_overlay', overlay_path, f.get('sha256'))
    for manifest in sorted(p for p in files if p.endswith('/package.json')):
        doc = inputs.read(manifest)
        if not isinstance(doc, dict):
            continue
        selected = doc.get('selected_rows', doc.get('expected_rows', {}))
        if not isinstance(selected, dict):
            selected = {}
        frozen = doc.get('inputs', {})
        if not isinstance(frozen, dict):
            continue
        parent = Path(manifest).parent
        for source, fids in by_source.items():
            relevant = [fid for fid in fids if fid in selected]
            # Additive data-only packages can change a TU without selected_rows.
            relevant = relevant or fids
            matches = [p for p in frozen if Path(norm(p)).name == Path(source).name
                       and Path(p).suffix.lower() in {'.c', '.cpp', '.cc'}
                       and not Path(p).name.startswith('base_')]
            for name in matches:
                for fid in relevant:
                    add(fid, (parent / norm(name)).as_posix(), 'package', manifest, frozen[name])
    # Behavioral receipts sometimes froze an intermediate better candidate that
    # differs from both its eventual package and the canonical source.
    for manifest in sorted(p for p in files if p.endswith('/source_snapshots.json')):
        doc = inputs.read(manifest)
        if not isinstance(doc, dict):
            continue
        for original_path, frozen in doc.items():
            if not isinstance(frozen, dict) or not frozen.get('frozen'):
                continue
            canonical_sources = [s for s in by_source if Path(s).name == Path(norm(original_path)).name]
            if len(canonical_sources) == 1:
                for fid in by_source[canonical_sources[0]]:
                    add(fid, frozen['frozen'], 'behavior_snapshot', manifest, frozen.get('sha256'))
    # Loose candidates are associated by unique definition spelling, never by
    # an address-looking filename. Declarations and call sites do not qualify.
    symbols = defaultdict(set)
    for r in ledger:
        if r.get('symbol'):
            symbols[r['symbol'].lstrip('_').split('@')[0]].add(r['id'])
    for path in sorted(p for p in files if p.startswith('candidates/') and Path(p).suffix.lower() in {'.c', '.cpp'}):
        text = (inputs.blob(path) or b'').decode('utf-8', errors='replace')
        for symbol in re.findall(r'\b([A-Za-z_]\w*)\s*\([^;{}]*\)\s*\{', text):
            for fid in symbols.get(symbol, ()):
                add(fid, path, 'loose_candidate')
    census_path = 'work/realignment/census/recorded.json'
    census = inputs.read(census_path)
    groups = {(g['source'], tuple(g.get('flags', []))): g for g in census.get('compile_group_results', [])}
    for rec in census.get('rows', []):
        row = by_id.get(rec.get('id'))
        if not row:
            continue
        group = groups.get((rec.get('source'), tuple(rec.get('flags', []))), {})
        for c in candidates[row['id']].values():
            if (group.get('source_sha256') == c['sha256'] and rec.get('target_sha256') == row['target_sha256']
                    and tuple(rec.get('flags', [])) == tuple(row.get('flags', []))):
                # Census lacks complete include pins. Retain the result as
                # recorded-only; never rank it as a current comparison.
                c['recorded_comparison'] = dict(evidence=census_path, category=rec.get('category'),
                    masked_equal=rec.get('masked_equal'), differing_bytes=rec.get('differing_bytes'),
                    freshness='source_and_oracle_match_include_context_unpinned')
                blob = inputs.blob(c['path']) or b''
                header_free = not re.search(rb'^\s*#\s*include\b', blob, re.M)
                if (header_free and not any(str(f).upper().startswith('/FI') for f in row.get('flags', []))
                        and group.get('source_sha256_after') == c['sha256']
                        and rec.get('target_size') == row['size'] and rec.get('rva') == row['rva']
                        and isinstance(rec.get('differing_bytes'), int)):
                    width = max(rec.get('compiled_size', 0), rec['target_size'])
                    c['comparison'] = dict(evidence=census_path, masked_equal=rec.get('masked_equal'),
                        masked_similarity=round(1 - rec['differing_bytes'] / width, 6) if width else 0,
                        compiler_call_count=0, freshness='hash_pinned_header_free_census',
                        diagnostic='recorded complete masked contribution, no include dependency')
    cache = output / '.cache'
    cache.mkdir(parents=True, exist_ok=True)
    tool_context = {p: inputs.digest(p) for p in ('scripts/completion.py', 'scripts/masked.py',
                    'scripts/coff.py', 'scripts/pe.py', 'scripts/match.py',
                    'scripts/tu_artifacts.py', 'toolchains/manifest.json')}
    # Fixed first-N profiles, including cached profiles, make repeated runs
    # deterministic. The planner does not gradually change rank by filling a
    # different subset on each invocation.
    profiles = {}
    for fid, cs in sorted(candidates.items()):
        if len({c['sha256'] for c in cs.values()}) < 2:
            continue
        for c in cs.values():
            if c['comparison'] or c['accepted_status'] in STRICT:
                continue
            row = by_id[fid]
            context = include_context(inputs, c['path'], row['source'])
            flags = list(row.get('flags', []))
            if norm(c['path']) != norm(row['source']):
                flags.append('/I' + str((inputs.root / row['source']).parent))
            try:
                import match
                from tu_artifacts import content_key, input_identity
                tu_identity = input_identity(inputs.root / c['path'], flags, match.DEFAULT_TOOLCHAIN)
                cacheable = True
                identity_error = None
            except Exception as exc:
                # Unsupported modes may use the legacy compiler path, but are
                # not persisted under a potentially incomplete input identity.
                tu_identity = None
                cacheable = False
                identity_error = f'{type(exc).__name__}: {exc}'
                from tu_artifacts import content_key
            identity = dict(source=c['sha256'], path=c['path'], includes=context,
                            preprocessed_input_identity=tu_identity['identity'] if tu_identity else None,
                            input_identity_error=identity_error, flags=row.get('flags', []),
                            target=row['target_sha256'], tools=tool_context,
                            diagnostic_cacheable=cacheable)
            token = content_key('completion-profile-comparison-v1', identity, schema=2)
            profiles.setdefault(token, []).append((fid, c, identity))
    calls = 0
    tokens_by_fid = defaultdict(list)
    for token, members in profiles.items():
        for fid, c, _ in members:
            tokens_by_fid[fid].append((c['origin'] != 'canonical', c['origin'] != 'probe_overlay', token))
    coverage = inputs.read('work/campaign_s/eqv/coverage.json')
    levels = {r['id']: sum(v.get('hits', 0) > 0 for v in r.get('levels', {}).values())
              for r in coverage.get('functions', [])}
    selected_profiles = []
    for fid in sorted(tokens_by_fid, key=lambda fid: (
            not any(c['origin'] == 'probe_overlay' for c in candidates[fid].values()),
            any(c['accepted_status'] in STRICT for c in candidates[fid].values()),
            -levels.get(fid, 0), by_id[fid]['size'], fid)):
        for _, _, token in sorted(tokens_by_fid[fid]):
            if token not in selected_profiles and len(selected_profiles) < budget:
                selected_profiles.append(token)
    for token in selected_profiles:
        saved_path = cache / (token + '.json')
        profile_cacheable = all(identity.get('diagnostic_cacheable', True)
                                for _, _, identity in profiles[token])
        for _, candidate, _ in profiles[token]:
            candidate['comparison_cacheable'] = profile_cacheable
        saved = json.loads(saved_path.read_bytes()) if profile_cacheable and saved_path.is_file() else {}
        changed = False
        object_path = None
        error = None
        def row_signature(fid):
            row = by_id[fid]
            return dict(rva=num(row['rva']), size=row['size'], symbol=row['symbol'])

        def cached(fid):
            return fid in saved and saved[fid].get('row_signature') == row_signature(fid)

        first_id = profiles[token][0][0]
        target_ok = inputs.digest(by_id[first_id]['target']) == by_id[first_id]['target_sha256']
        if any(not cached(fid) for fid, _, _ in profiles[token]):
            fid, candidate, _ = profiles[token][0]
            row = by_id[fid]
            try:
                if not target_ok:
                    raise ValueError('original image hash mismatch or absent')
                built = compile_candidate(inputs, row, candidate, cache)
                object_path = built[0]
                artifact_hit = built[2] if len(built) > 2 else False
                calls += int(not artifact_hit)
            except Exception as exc:
                error = f'{type(exc).__name__}: {exc}'.split('; see ')[0]
        for fid, c, identity in profiles[token]:
            row = by_id[fid]
            if not cached(fid):
                try:
                    if error:
                        raise ValueError(error)
                    saved[fid] = measure(inputs, row, c, cache, object_path)
                except Exception as exc:
                    saved[fid] = dict(error=f'{type(exc).__name__}: {exc}'.split('; see ')[0], compiler_call_count=1)
                saved[fid]['row_signature'] = row_signature(fid)
                changed = True
            c['comparison'] = dict(saved[fid], cache_key=token)
            if not target_ok:
                c['comparison'] = dict(error='original image hash mismatch or absent', cache_key=token)
        if object_path:
            import shutil
            scratch = Path(object_path).parent.resolve()
            if scratch.is_relative_to((cache / 'build').resolve()):
                shutil.rmtree(scratch)
        if changed and profile_cacheable:
            saved_path.write_bytes(encoded(saved))
        for _, candidate, _ in profiles[token]:
            candidate.pop('comparison_cacheable', None)
    registry_rows = []
    for fid, cs in sorted(candidates.items()):
        if len(cs) < 2:
            continue
        ordered = choose(list(cs.values()))
        canonical = next((c for c in ordered if c['origin'] == 'canonical'), None)
        probes = [c for c in ordered if c['origin'] == 'probe_overlay']
        drift = bool(canonical and any(candidate_rank(c) > candidate_rank(canonical) for c in probes))
        distinct = len({c['sha256'] for c in ordered}) > 1
        registry_rows.append(dict(id=fid, candidates=ordered, winner=ordered[0]['path'], drift=drift,
                                  conflict=distinct, selection_complete=all(c.get('accepted_status') in STRICT or
                                  'masked_similarity' in c['comparison'] for c in ordered),
                                  probe_source_differs=bool(canonical and any(c['sha256'] != canonical['sha256'] for c in probes))))
    deferred = sum(not c['comparison'] and c['accepted_status'] not in STRICT
                   for r in registry_rows for c in r['candidates'])
    return dict(scope=SCOPE, ranking='strict > current masked similarity > current behavior; canonical/path tie break',
                rows=registry_rows, unresolved=unresolved, deferred_comparisons=deferred,
                compiler_budget=budget, cache_profiles=selected_profiles,
                limitations=['Unknown comparisons do not establish superiority.',
                             'Different TU hashes flag potential conflict, not a proved function-body conflict.',
                             'Probe overlay manifests establish selected sources, not identity of a running binary.']), calls


def score(kind, row, levels=0):
    dep = row.get('dependents', {})
    users = len(set(dep.get('callers', []) + dep.get('data_users', [])))
    links = len(row.get('need', {}).get('production_link', []))
    groups = row.get('circular_class_a', {}).get('groups', [])
    terms = dict(bug=1000 * (kind == 'equivalence_failure') + 900 * (kind == 'frame_difference') +
                 250 * (kind == 'level_stop'), levels=40 * levels, link_symbols=8 * links,
                 rows_freed=4 * dep.get('unlock_count', 0), dependents=min(100, users),
                 uncertainty=min(100, users) if kind in {'missing_data_owner', 'unknown_type_or_table'} else 0,
                 size_cost=-min(40, (row.get('size', 0) + 127) // 128),
                 circular_cost=-min(40, 2 * sum(g.get('size', 0) for g in groups)))
    return sum(terms.values()), terms


def queue(inputs, rows, held, level_stops, registry_doc):
    items, excluded = [], []
    lanes = dict(level_stop='runtime_semantics', missing_function='source_recovery',
                 missing_data_owner='data_ownership', unknown_type_or_table='type_table_recovery',
                 link_unresolved='link_closure', equivalence_gap='equivalence_fixture',
                 equivalence_failure='semantic_bug', frame_difference='classic_frame_debug',
                 strict_promotion_candidate='strict_matching', candidate_drift='integration')

    def add(kind, row, evidence, detail=None, levels=None):
        claim_files = set(held.get(row['id'], ())) | set(held.get(row['address'], ()))
        for token, sources in held.items():
            if '/' in token and row.get('source') and (row['source'] == token or row['source'].startswith(token.rstrip('/') + '/')):
                claim_files.update(sources)
        item = dict(kind=kind, id=row['id'], address=row['address'], evidence=sorted(set(evidence)),
                    lane_kind=lanes[kind], detail=detail)
        item['score'], item['score_terms'] = score(kind, row,
            len(row['need']['levels']) if levels is None else levels)
        if claim_files:
            excluded.append(dict(item, claims=sorted(claim_files)))
        else:
            items.append(item)
    for row in rows.values():
        evidence = row['universe_evidence']
        if row['source_state'] == 'missing':
            add('missing_function' if row['kind'] == 'function' else 'missing_data_owner', row, evidence)
        if row['kind'] == 'data' and row.get('type_state') == 'unknown':
            add('unknown_type_or_table', row, evidence, 'Extent/type not present in the consumed inventories; inspect before assigning.')
        current = [r for r in row['behavior'] if r['freshness'] == 'current_source_and_oracle']
        for outcome, kind in [('failure', 'equivalence_failure')]:
            bad = [r for r in current if r['outcome'] == outcome]
            if bad:
                add(kind, row, [r['evidence'] for r in bad], 'Failure only for pinned source/compiler/scope; other variants retained in map.')
        frames = [r for r in current if r['kind'] == 'frame' and r['outcome'] == 'failure']
        if frames:
            add('frame_difference', row, [r['evidence'] for r in frames])
        if row['kind'] == 'function' and row['source_state'] != 'strict' and row['need']['levels'] and not any(r['outcome'] == 'pass' and r['kind'] != 'frame' for r in current):
            add('equivalence_gap', row, ['work/campaign_s/eqv/coverage.json'], 'Observed entry; no current pinned passing receipt.')
        for link in row['need']['production_link']:
            if link['current']:
                add('link_unresolved', row, [link['evidence']], link['symbol'])
    by_id = {r['id']: r for r in rows.values()}
    for item in items + excluded:
        by_id[item['id']]['blocking'].append(dict(kind=item['kind'], evidence=item['evidence']))
    stops_by_address = defaultdict(list)
    for stop in level_stops:
        stops_by_address[stop['address']].append(stop)
    for address, grouped in sorted(stops_by_address.items(), key=lambda p: p[0] or ''):
        row = next((r for r in rows.values() if r['address'] == address and r['kind'] == 'function'), None)
        if not row:
            row = dict(id='runtime:' + str(address or grouped[0]['module'] + ':' + str(grouped[0]['level'])),
                       address=address or 'unattributed', size=0, need=dict(levels=[], production_link=[]), blocking=[])
        if row:
            add('level_stop', row, [s['evidence'] for s in grouped], grouped, len({s['level'] for s in grouped}))
            row['blocking'].append(dict(kind='level_stop', evidence=sorted({s['evidence'] for s in grouped}),
                                        levels=sorted({s['level'] for s in grouped}, key=str)))
    for entry in registry_doc['rows']:
        row = by_id.get(entry['id'])
        if not row:
            continue
        if entry['drift']:
            add('candidate_drift', row, sorted({p for c in entry['candidates'] for p in c['manifests']}), entry['winner'])
        if row['source_state'] != 'strict' and any(c['comparison'].get('masked_equal') for c in entry['candidates']):
            add('strict_promotion_candidate', row, [c['path'] for c in entry['candidates'] if c['comparison'].get('masked_equal')],
                'Diagnostic instruction equality only; fresh independent reference preflight required.')
    items.sort(key=lambda i: (-i['score'], i['kind'], i['id'], str(i['detail'])))
    return dict(scope=SCOPE, formula=FORMULA, items=items, excluded_claimed=excluded,
                limitations=['Stale closure symbols stay in the map but do not enter link_unresolved queue.',
                             'Unknown inventory types are discovery leads; absence of a type field does not prove a source defect.'])


def _obligation_rows(inputs, report_path):
    if report_path is None:
        return None
    path = Path(report_path)
    if not path.is_absolute():
        path = inputs.root / path
    path = path.resolve()
    try:
        name = path.relative_to(inputs.root.resolve()).as_posix()
    except ValueError:
        name = str(path)
    report = inputs.read(name, optional=False)
    report_hash = inputs.digest(name)
    recovery_hash = inputs.digest('recovery.json')
    if report.get('recovery_sha256') != recovery_hash:
        return {'current': False, 'rows': [], 'sha256': report_hash}
    return {'current': True, 'rows': report.get('rows', []), 'sha256': report_hash}


def _native_task_listing(inputs, row):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from pe import PE
    target = inputs.path(row['target'])
    if target is None or not target.is_file() or inputs.digest(row['target']) != row['target_sha256']:
        return None
    pe = PE(target)
    rva = num(row['rva'])
    raw = pe.read_rva(rva, int(row['size']))
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = list(decoder.disasm(raw, rva))
    listing = [dict(offset=f'{item.address-rva:#x}', bytes=bytes(item.bytes).hex(),
                    instruction=item.mnemonic + (' ' + item.op_str if item.op_str else ''))
               for item in instructions]
    decoded = sum(item.size for item in instructions)
    if decoded < len(raw):
        listing.append(dict(offset=f'{decoded:#x}', bytes=raw[decoded:].hex(),
                            instruction='<undecoded tail; inline data may be present>'))
    return listing


def _attach_obligations(inputs, queue_doc, ledger, report, packet_count=0):
    if not report:
        return
    rows_by_id = {row.get('id'): row for row in report.get('rows', []) if row.get('id')}
    ledger_by_id = {row['id']: row for row in ledger}
    examples = report.get('rows', [])
    from tu_artifacts import compact_task_packet, evidence_slice
    for index, item in enumerate(queue_doc['items']):
        diff = rows_by_id.get(item['id']) if report.get('current') else None
        row = ledger_by_id.get(item['id'])
        current = bool(diff and row and
                       (not diff.get('source_sha256') or inputs.digest(row['source']) == diff['source_sha256']) and
                       (not diff.get('target_sha256') or diff['target_sha256'] == row['target_sha256']))
        obligation = diff.get('obligation') if current else None
        if obligation:
            item['obligation'] = obligation
            item['tu_artifact_key'] = diff.get('tu_artifact_key')
            item['preprocessed_input_identity'] = diff.get('preprocessed_input_identity')
            if obligation.get('instruction_equal'):
                item['lane_kind'] = 'reference_work'
                item['next_work'] = 'Close independent references, relocation roles, and exact extent.'
            else:
                item['next_work'] = 'Review the first typed body residue and decode coverage.'
        elif report.get('current'):
            item['obligation'] = dict(schema_version=1, kind='unknown', instruction_equal=False,
                                      route='body_residue_review',
                                      basis='No current funcdiff row is attached.',
                                      first_divergence=None, decode_coverage={})
        if index >= packet_count or not row:
            continue
        target_listing = _native_task_listing(inputs, row)
        omissions = []
        if not current:
            omissions.append('No current hash-matched funcdiff obligation is attached.')
        if target_listing is None:
            omissions.append('Hash-pinned target image is absent or stale; target listing omitted.')
            target_listing = []
        else:
            omissions.append('Target listing is linear and may include inline data or tables.')
        raw_types = (diff or {}).get('referenced_types', [])
        types = [evidence_slice('referenced_types', raw_types, limit=16)] if raw_types else []
        if not raw_types:
            omissions.append('No referenced native/source type slice is attached.')
        raw_bindings = [dict(reloc, origin='candidate_coff_relocation')
                        for reloc in (diff or {}).get('compiled_relocations', [])]
        bindings = [evidence_slice('candidate_coff_relocations', raw_bindings, limit=8)] if raw_bindings else []
        if raw_bindings:
            omitted = bindings[0]['omitted']
            if omitted:
                omissions.append(f'{omitted} candidate relocation entries omitted; full-list SHA-256 {bindings[0]["all_entries_sha256"]}.')
        else:
            omissions.append('No candidate relocation records are attached; independent reference bindings remain open.')
        kind = (obligation or {}).get('kind', 'unknown')
        resolved = []
        if report.get('current'):
            for example in examples:
                example_obligation = example.get('obligation') or {}
                if example_obligation.get('kind') != kind or example.get('status') not in STRICT:
                    continue
                example_ledger = ledger_by_id.get(example.get('id'))
                if not example_ledger:
                    continue
                if (example.get('source_sha256') and
                        inputs.digest(example_ledger['source']) != example['source_sha256']):
                    continue
                if (example.get('target_sha256') and
                        inputs.digest(example_ledger['target']) != example['target_sha256']):
                    continue
                resolved.append(dict(id=example.get('id'), status=example.get('status'),
                                     evidence=example_ledger.get('proof', {}).get('scope'),
                                     first_divergence=example_obligation.get('first_divergence')))
                if len(resolved) == 2:
                    break
        item['task_packet'] = compact_task_packet(
            task=dict(id=row['id'], status=row['status'], source=row['source'],
                      target=row['target'], target_sha256=row['target_sha256'],
                      rva=row['rva'], size=row['size'], symbol=row['symbol'], flags=row.get('flags', []),
                      tu_artifact_key=(diff or {}).get('tu_artifact_key'),
                      preprocessed_input_identity=(diff or {}).get('preprocessed_input_identity')),
            target_listing=target_listing,
            compact_diff=dict(classes=(diff or {}).get('classes', {}), family=(diff or {}).get('family'),
                              first_real_difference=(diff or {}).get('first_real_difference')),
            referenced_types=types, bindings=bindings, first_obligation=obligation or item.get('obligation'),
            resolved_examples=resolved, explicit_omissions=omissions)


def build(root, output, budget=4, obligation_report=None, packet_count=0, packet_ids=None):
    inputs = Inputs(root)
    ledger = inputs.read('recovery.json', False)['functions']
    files = set()
    for base in ('evidence/behavior', 'work/campaign_s', 'work/campaign_m', 'candidates'):
        files.update(walk(root, base))
    rows, graph, audit = universe(inputs, ledger)
    receipts = behavior(inputs, files)
    enrich(inputs, rows, graph, audit, receipts, ledger)
    claim_files = {p for p in walk(root, 'work') if p.endswith(('claims.txt', 'ownership.md'))}
    held = claims(inputs, claim_files)
    level_stops = stops(inputs, files, ledger)
    frames = frame_runs(inputs, files, rows)
    registry_doc, calls = registry(inputs, ledger, files, receipts, output, budget)
    queue_doc = queue(inputs, rows, held, level_stops, registry_doc)
    current_report = _obligation_rows(inputs, obligation_report)
    _attach_obligations(inputs, queue_doc, ledger, current_report, packet_count)
    explicit_packets = []
    if packet_ids:
        ledger_by_id = {row['id']: row for row in ledger}
        missing = [ident for ident in packet_ids if ident not in ledger_by_id]
        if missing:
            raise ValueError('Unknown packet recovery IDs: ' + ', '.join(missing))
        packet_queue = dict(items=[dict(id=ident, kind='strict_promotion_candidate',
                                        address=ledger_by_id[ident].get('address', ident),
                                        lane_kind='strict_matching') for ident in packet_ids])
        _attach_obligations(inputs, packet_queue, ledger, current_report, len(packet_ids))
        explicit_packets = [item['task_packet'] for item in packet_queue['items']]
    states = Counter(r['source_state'] for r in rows.values())
    inputs.gaps.add('Data universe includes address-backed leads/cells, not a complete byte partition or proved aggregate/type census.')
    inputs.gaps.add('Recorded graph/data/family snapshots may predate canonical source; data owner/type state is recorded, not acceptance.')
    inputs.gaps.add('No frame-exact original/source run can be inferred from repeated source-built tick hashes.')
    inputs.gaps.add(f'{registry_doc["deferred_comparisons"]} candidate comparisons deferred by fixed compiler budget/context requirements.')
    manifest = dict(sorted(inputs.hashes.items()))
    provenance = dict(scope=SCOPE, input_sha256=sha256(encoded(manifest)).hexdigest(), inputs=manifest)
    map_doc = dict(**provenance, universe=dict(definition=__doc__.split('Run:')[0].strip(),
                   functions=sum(r['kind'] == 'function' for r in rows.values()),
                   data_items=sum(r['kind'] == 'data' for r in rows.values()), states=dict(states)),
                   rows=sorted(rows.values(), key=lambda r: (r['module'], r['rva'], r['kind'])),
                   level_stops=level_stops, frame_runs=frames, gaps=sorted(inputs.gaps))
    registry_doc.update(provenance)
    queue_doc.update(provenance)
    output.mkdir(parents=True, exist_ok=True)
    for name, value in [('map.json', map_doc), ('candidates.json', registry_doc), ('queue.json', queue_doc)]:
        (output / name).write_bytes(encoded(value))
    if explicit_packets:
        (output / 'packets.json').write_bytes(encoded(dict(schema_version=1, diagnostic_only=True,
            source_report_sha256=(current_report or {}).get('sha256'), packets=explicit_packets)))
    else:
        (output / 'packets.json').unlink(missing_ok=True)
    summary = ['# Completion map', '', SCOPE, '',
               f'Universe: {len(rows)} rows; {map_doc["universe"]["functions"]} functions, '
               f'{map_doc["universe"]["data_items"]} observed data identities/cells.', '',
               'Functions: current recovery.json + recorded census function maps + config selections, '
               'with ledger extents taking precedence. Data: b1/data.json objects + b1/graph.json data/cell nodes. '
               'Diagnostic leads have uncertain boundaries. This is not a complete game-byte census.', '',
               'States: ' + ', '.join(f'{k}={v}' for k, v in sorted(states.items())), '',
               f'Queue: {len(queue_doc["items"])} eligible; {len(queue_doc["excluded_claimed"])} claimed items excluded.', '',
               '## Evidence gaps', ''] + ['- ' + g for g in sorted(inputs.gaps)]
    (output / 'map.md').write_text('\n'.join(summary) + '\n', encoding='utf-8', newline='\n')
    lines = ['# Completion queue (top 100)', '', SCOPE, '', 'Score: `' + FORMULA + '`.', '',
             'Ties: kind, function/data ID, detail. All score terms and excluded claims are in queue.json. '
             'Unknown quantities contribute zero; missing measurements remain explicit.', '',
             '| Rank | Score | Kind | ID | Lane | Evidence |', '|---:|---:|---|---|---|---|']
    for index, item in enumerate(queue_doc['items'][:100], 1):
        lines.append(f'| {index} | {item["score"]} | {item["kind"]} | {item["id"]} | '
                     f'{item["lane_kind"]} | ' + ', '.join(item['evidence']) + ' |')
    (output / 'queue.md').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    return dict(rows=len(rows), states=dict(states), queue=len(queue_doc['items']),
                drift=sum(r['drift'] for r in registry_doc['rows']), compiler_calls=calls,
                packets=len(explicit_packets))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('work/completion'))
    parser.add_argument('--max-compiler-calls', type=int, default=4,
                        help='Fixed first N candidate profiles, cached by all inputs; 0 is read-only diagnostics')
    parser.add_argument('--check-determinism', action='store_true',
                        help='Generate twice and require identical bytes for all five artifacts')
    parser.add_argument('--obligations', type=Path, help='current funcdiff JSON report for typed queue routing')
    parser.add_argument('--packet-count', type=int, default=0,
                        help='attach compact packets to the first N queue items (requires --obligations)')
    parser.add_argument('--packet-ids', nargs='+',
                        help='emit compact packets for explicit recovery IDs (requires --obligations)')
    args = parser.parse_args(argv)
    output = (ROOT / args.output).resolve()
    if not output.is_relative_to((ROOT / 'work').resolve()):
        parser.error('Output must remain under repository work/')
    if not 0 <= args.max_compiler_calls <= 100:
        parser.error('Compiler budget must be between 0 and 100')
    if args.packet_count < 0 or args.packet_count > 100:
        parser.error('--packet-count must be between 0 and 100')
    if args.packet_count and not args.obligations:
        parser.error('--packet-count requires --obligations')
    if args.packet_ids and not args.obligations:
        parser.error('--packet-ids requires --obligations')
    started = time.perf_counter()
    result = build(ROOT, output, args.max_compiler_calls, args.obligations, args.packet_count, args.packet_ids)
    if args.check_determinism:
        names = ('map.json', 'map.md', 'candidates.json', 'queue.json', 'queue.md')
        before = {name: sha256((output / name).read_bytes()).hexdigest() for name in names}
        before_docs = {name: json.loads((output / name).read_bytes()) for name in names if name.endswith('.json')}
        replay = build(ROOT, output, args.max_compiler_calls)
        after = {name: sha256((output / name).read_bytes()).hexdigest() for name in names}
        if before != after:
            details = {}
            for name, old in before_docs.items():
                new = json.loads((output / name).read_bytes())
                details[name] = dict(changed_keys=[k for k in old if old[k] != new.get(k)],
                    changed_inputs=[k for k in old['inputs'].keys() | new['inputs'].keys()
                                    if old['inputs'].get(k) != new['inputs'].get(k)])
            raise SystemExit('Determinism check failed: ' + json.dumps(details, sort_keys=True))
        result['determinism'] = 'identical bytes across two runs'
        result['compiler_calls'] += replay['compiler_calls']
    print(json.dumps(dict(result, seconds=round(time.perf_counter() - started, 3)), sort_keys=True))


if __name__ == '__main__':
    main()
