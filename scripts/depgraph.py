"""Derive original-backed dependency families from existing evidence and the PC inventory."""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict, deque
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

# Both staged lane files and their eventual scripts/ copies use the same code.
ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / 'recovery.json').is_file())
sys.path.insert(0, str(ROOT / 'scripts'))
import archaeology
import closure
import consistency
import convergence
import function_map
from pe import PE

MODULES = ('HERCULES.EXE', 'TITLE.DLL', 'ENG1.DLL', 'ENG3.DLL')
SHORT = dict(zip(MODULES, ('EXE', 'TITLE', 'ENG1', 'ENG3')))
WORK = ROOT / 'work/progress'
INTERFACE = 'evidence/interface_slot_review_2026_10_26.json'
RESOURCE = 'evidence/resource_writer_layout.json'
STARTUP = 'evidence/exe_gui_crt_selection_2026_10_11.json'
MFC = 'evidence/exe_mfc_runtime_review_2026_10_26.json'
POP2 = 'work/research_1201/pop2_reloc/measurements.json'


def load(path):
    return convergence.load(ROOT / path)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fingerprint():
    tracked = subprocess.check_output(['git', 'ls-files', '-z', '--', 'src', 'config/eng1', 'config/title', 'toolchains'], cwd=ROOT)
    scripts = ['match', 'coff', 'pe', 'consistency', 'cv4_sizes', 'eng1_behavioral', 'title_behavioral', 'title_link', 'function_map']
    paths = sorted({p for p in tracked.decode().split('\0') if p} | {f'scripts/{name}.py' for name in scripts})
    return sha256(json.dumps({p: digest(ROOT / p) if (ROOT / p).is_file() else None for p in paths},
                             sort_keys=True).encode()).hexdigest()


def head():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


def write(path, document):
    path = path.resolve()
    if not path.is_relative_to(ROOT / 'work'):
        raise ValueError('Derived output belongs under work/')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=1) + '\n', encoding='utf-8', newline='\n')


def number(value):
    return int(value, 0) if isinstance(value, str) else value


def address(module, rva):
    return f'{SHORT[module]}:{rva:05x}'


def inventory(rows):
    """Use recorded extents and partition only the remaining diagnostic spans."""
    maps, functions = {}, {}
    for module in MODULES:
        mapping = function_map.build(module)
        maps[module] = mapping
        ledger = {int(row['rva'], 0): row for row in rows if convergence.key(row)[0] == module}
        config_path = ROOT / f'config/{SHORT[module].lower()}/sources.json'
        providers = {number(row['rva']): row for row in load(config_path).get('functions', [])} if config_path.is_file() else {}
        spans = {number(span['rva']): span for span in mapping['functions']}
        starts = sorted(spans.keys() | ledger.keys())
        covered_until = 0
        functions[module] = found = {}
        for rva in starts:
            row, span, provider = ledger.get(rva), spans.get(rva), providers.get(rva)
            if row is None and rva < covered_until:
                continue
            if row:
                size = row['size']
                covered_until = rva + size
            else:
                next_start = bisect_right(starts, rva)
                next_rva = starts[next_start] if next_start < len(starts) else rva + span['size']
                size = min(span['size'], next_rva - rva)
            found[rva] = dict(kind='function', module=module, rva=rva, size=size,
                              row=row['id'] if row else None, status=row['status'] if row else None,
                              source=(row or provider or {}).get('source'),
                              symbol=(row or provider or {}).get('symbol'),
                              config_provider=provider['source'] if provider else None,
                              boundary='ledger' if row else 'function-map lead')
    return maps, functions


def section_at(image, rva):
    return next((section for section in image.sections if section['virtual_address'] <= rva <
                 section['virtual_address'] + section['virtual_size']), None)


class Graph:
    def __init__(self):
        self.nodes = {}
        self.edges = set()
        self.roots = {}

    def node(self, module, rva, kind, **metadata):
        key = address(module, rva)
        entry = self.nodes.setdefault(key, dict(module=module, rva=rva, kind=kind))
        if entry['kind'] in ('data_cell', 'code_target') and kind in ('data', 'function', 'library_code'):
            entry['kind'] = kind
        entry.update(metadata)
        return key

    def edge(self, source, target, kind, site=None, evidence=None):
        if source and target:
            self.edges.add((source, target, kind, site, evidence))

    def root(self, label, node):
        if node:
            self.roots[label] = node


def containing(intervals, starts, rva):
    at = bisect_right(starts, rva) - 1
    while at >= 0 and starts[at] >= rva - intervals.max_size:
        base = starts[at]
        if rva < base + intervals[base]:
            return base
        at -= 1
    return None


class Intervals(dict):
    @property
    def max_size(self):
        return self._max_size

    def __init__(self, values):
        super().__init__(values)
        self._max_size = max(self.values(), default=0)


def native_graph(rows, functions, data, links):
    graph = Graph()
    images = {m: PE(archaeology.evidence_path(m)) for m in MODULES}
    image_hashes = {m: sha256(image.data).hexdigest() for m, image in images.items()}
    if any(row['target_sha256'] != image_hashes[convergence.key(row)[0]] for row in rows):
        raise ValueError('Ledger oracle and graph oracle differ')
    libraries = load('work/library_map/library_map.json')['contributions']
    review = load(INTERFACE)
    startup = load(STARTUP)
    for module, item in review['inputs'].items():
        if image_hashes[module] != item['sha256']:
            raise ValueError('Interface review oracle changed')

    with closing(archaeology.open_verified(archaeology.DEFAULT_DB)) as db:
        for module, image in images.items():
            for entry in functions[module].values():
                metadata = {k: v for k, v in entry.items() if k not in ('module', 'rva', 'kind')}
                graph.node(module, entry['rva'], 'function', **metadata)
            for entry in data.get(module, {}).get('objects', []):
                graph.node(module, entry['rva'], 'data', **{k: v for k, v in entry.items() if k != 'rva'})
            for item in libraries[module]:
                at = number(item['rva'])
                if address(module, at) not in graph.nodes and item['size'] > 16:
                    graph.node(module, at, 'library_code', size=item['size'])
            if module == MODULES[0]:
                for item in startup['native_library_chain']:
                    at = number(item['rva'])
                    if sha256(image.read_rva(at, item['bytes'])).hexdigest() != item['target_span_sha256']:
                        raise ValueError(f'Startup witness changed at {at:#x}')
                    graph.node(module, at, 'library_code', size=item['bytes'], label=item['symbol'])

            first_party = Intervals({rva: row['size'] for rva, row in functions[module].items()})
            function_starts = sorted(first_party)
            lib = Intervals({v['rva']: v['size'] for v in graph.nodes.values()
                             if v['module'] == module and v['kind'] == 'library_code'})
            lib_starts = sorted(lib)
            owners = Intervals({v['rva']: v['covered_size'] for v in graph.nodes.values()
                                if v['module'] == module and v['kind'] == 'data' and v.get('covered_size')})
            owner_starts = sorted(owners)

            def code_owner(rva):
                at = containing(first_party, function_starts, rva)
                if at is None:
                    at = containing(lib, lib_starts, rva)
                return address(module, at) if at is not None else None

            def target(rva, entry=False):
                section = section_at(image, rva)
                if section is None:
                    return None
                if section['characteristics'] & 0x20000000:
                    exact = address(module, rva)
                    if exact in graph.nodes:
                        return exact
                    owner = code_owner(rva)
                    if entry:
                        return graph.node(module, rva, 'code_target', containing_span=owner)
                    return owner
                at = containing(owners, owner_starts, rva)
                if at is not None:
                    return address(module, at)
                return graph.node(module, rva, 'data_cell', section=section['name'])

            for name, record in links.get(module, {}).items():
                if len(record['native_rvas']) != 1:
                    continue
                at = number(next(iter(record['native_rvas'])))
                section = section_at(image, at)
                if section is None:
                    continue
                if section['characteristics'] & 0x20000000:
                    node = target(at, entry=True)
                else:
                    node = graph.node(module, at, 'data_cell', section=section['name'])
                    owner = target(at)
                    if node != owner:
                        graph.edge(node, owner, 'storage_owner', at, 'qualified data interval')
                graph.nodes[node].setdefault('unresolved_link_names', []).append(name)

            for row in db.execute('select source_rva,target_rva,kind from refs where module=? order by source_rva,target_rva,kind', (module,)):
                site, dest, kind = row
                source = code_owner(site)
                if kind == 'linear_call' and source:
                    raw = image.read_rva(site, 5)
                    if raw[:1] == b'\xe8' and site + 5 + int.from_bytes(raw[1:], 'little', signed=True) == dest:
                        graph.edge(source, target(dest, entry=True), 'direct_call', site, 'verified E8 operand')
                elif kind == 'linear_branch' and source:
                    # Inter-span JMPs are separate leads. Conditional branches can be internal labels.
                    raw = image.read_rva(site, 1)
                    branch = target(dest)
                    if raw in (b'\xe9', b'\xeb') and branch and source != branch and graph.nodes[branch]['rva'] == dest:
                        graph.edge(source, branch, 'tail_jump', site, 'indexed decoded branch')
                elif kind == 'pe_highlow_pointer':
                    if int.from_bytes(image.read_rva(site, 4), 'little') != image.image_base + dest:
                        raise ValueError(f'Stale HIGHLOW at {module}:{site:#x}')
                    origin = source or target(site)
                    linked = target(dest, entry=not source)
                    if origin != linked:
                        graph.edge(origin, linked, 'code_relocation' if source else 'initialized_pointer', site, 'PE HIGHLOW')
                elif kind in ('linear_memory', 'linear_immediate') and source:
                    section = section_at(image, dest)
                    if section and not section['characteristics'] & 0x20000000:
                        graph.edge(source, target(dest), 'absolute_operand', site, kind)
                    elif module == MODULES[0] and kind == 'linear_immediate' and address(module, dest) in graph.nodes:
                        graph.edge(source, address(module, dest), 'code_address_operand', site, 'decoded immediate, use unreviewed')

            # String runs are leads. Their contents are not required for the graph.
            for at, size, encoding in db.execute('select rva,byte_length,encoding from strings where module=?', (module,)):
                section = section_at(image, at)
                if section and section['name'] in ('.data', '.rdata'):
                    node = target(at)
                    graph.nodes[node].setdefault('string_runs', []).append([at, size, encoding])

            entry = image.pe.OPTIONAL_HEADER.AddressOfEntryPoint
            graph.root(f'{SHORT[module]} PE entry', target(entry, entry=True))
            for export in image.metadata()['exports']:
                graph.root(f'{SHORT[module]} export {export["name"] or export["ordinal"]}', target(export['rva'], entry=True))

    host = images[MODULES[0]]
    loader = review['loader']
    table = loader['table_rva']
    table_bytes = host.read_rva(table, loader['table_size'])
    if sha256(table_bytes).hexdigest() != loader['table_sha256'] or len(table_bytes) != 1000:
        raise ValueError('Interface table changed')
    host_table = graph.node(MODULES[0], table, 'data', size=1000, label='host interface table')
    dispatch = address(MODULES[0], 0x5cd0)
    graph.root('Host engine selection', dispatch)
    for module, entry in review['modules'].items():
        export = address(module, entry['export_rva'])
        copied = graph.node(module, entry['root_rva'], 'data', size=1000, label='copied interface table')
        graph.edge(dispatch, export, 'engine_export_dispatch', loader['dispatch_rva'], INTERFACE)
        graph.edge(export, copied, 'initialize_interface', entry['copy_rva'], INTERFACE)
        graph.edge(copied, host_table, 'copy_interface_storage', entry['copy_rva'], INTERFACE)
    for offset in range(0, len(table_bytes), 4):
        raw = int.from_bytes(table_bytes[offset:offset + 4], 'little')
        slot = f'{host_table}/slot/{offset // 4}'
        reviewed = review['slots'].get(hex(offset))
        graph.nodes[slot] = dict(kind='interface_slot', module=MODULES[0], rva=table + offset,
                                 index=offset // 4, offset=offset, value=raw, reviewed=bool(reviewed))
        graph.edge(slot, host_table, 'storage_owner', table + offset, INTERFACE)
        if reviewed:
            at = reviewed['provider_rva']
            if raw != host.image_base + at:
                raise ValueError(f'Interface slot target changed at {offset:#x}')
            provider = graph.node(MODULES[0], at, 'code_target')
            graph.edge(slot, provider, 'reviewed_slot_provider', table + offset, INTERFACE)
        elif raw:
            at = raw - host.image_base
            section = section_at(host, at)
            if section:
                candidate = graph.node(MODULES[0], at, 'code_target' if section['characteristics'] & 0x20000000 else 'data_cell')
                graph.edge(slot, candidate, 'slot_address_value', table + offset, 'raw table value, role unreviewed')
    for wrapper in review['wrappers'].values():
        if wrapper['verdict'] != 'agree':
            continue
        source = graph.node(wrapper['module'], wrapper['rva'], 'code_target')
        slot = f'{host_table}/slot/{wrapper["slot"] // 4}'
        graph.edge(source, slot, 'reviewed_interface_callback', wrapper['rva'] + wrapper['offset'], INTERFACE)

    # EXE is fixed-base and ships without HIGHLOW entries. The bounded CRT
    # constructor ranges are independently witnessed in __cinit / __initterm.
    if (ROOT / POP2).is_file():
        crt = load(POP2)['crt_endpoint_witness']
        start = number(crt['rva'])
        if sha256(host.read_rva(start, crt['bytes'])).hexdigest() != crt['native_sha256']:
            raise ValueError('EXE CRT initializer witness changed')
        init = graph.node(MODULES[0], start, 'library_code', size=crt['bytes'], label='__cinit')
        for label, witness in crt['initializer_intervals'].items():
            at = number(witness['start'])
            table = graph.node(MODULES[0], at, 'data', label=f'CRT {label} initializer table',
                               witnessed_extent=witness['bytes'])
            graph.edge(init, table, 'crt_initializer_table', start, POP2)
            for site in range(at, number(witness['end_exclusive']), 4):
                value = int.from_bytes(host.read_rva(site, 4), 'little')
                if value:
                    dest = value - host.image_base
                    section = section_at(host, dest)
                    if not section or not section['characteristics'] & 0x20000000:
                        raise ValueError('EXE CRT initializer slot is outside code')
                    graph.edge(table, graph.node(MODULES[0], dest, 'code_target'), 'crt_initializer_callback', site, POP2)

    mfc = load(MFC)
    if mfc['module']['sha256'] != image_hashes[MODULES[0]]:
        raise ValueError('EXE MFC review oracle changed')
    for symbol, record in mfc['objects'].items():
        at = record['rva']
        payload = host.read_rva(at, record['extent'])
        if sha256(payload).hexdigest() != record['payload_sha256']:
            raise ValueError(f'EXE MFC object changed at {at:#x}')
        fields = record['fields']
        source = graph.node(MODULES[0], at, 'data', label=symbol, witnessed_extent=record['extent'])
        if record['kind'] == 'CRuntimeClass' and fields['m_pfnCreateObject_rva']:
            provider = graph.node(MODULES[0], fields['m_pfnCreateObject_rva'], 'code_target')
            graph.edge(source, provider, 'mfc_class_factory', at + 12, MFC)
        elif record['kind'] == 'AFX_MSGMAP':
            table = fields['lpEntries_rva']
            extent = record['entry_table_extent_including_terminator']
            if sha256(host.read_rva(table, extent)).hexdigest() != record['entry_table_sha256']:
                raise ValueError(f'EXE MFC message table changed at {table:#x}')
            entries = graph.node(MODULES[0], table, 'data', witnessed_extent=extent)
            graph.edge(source, entries, 'mfc_message_map', at + 4, MFC)
            for index, row in enumerate(record['entry_table_rows']):
                if row['pfn_rva']:
                    provider = graph.node(MODULES[0], row['pfn_rva'], 'code_target')
                    graph.edge(entries, provider, 'mfc_message_callback', table + index * 24 + 20, MFC)

    for label, module, rva in [('TITLE menu', 'TITLE.DLL', 0x5fb0),
                               ('ENG1 setup', 'ENG1.DLL', 0x20300),
                               ('ENG1 gameplay frame', 'ENG1.DLL', 0x1f0f0),
                               ('ENG1 gameplay continuation', 'ENG1.DLL', 0x1f320)]:
        graph.root(label, graph.node(module, rva, 'code_target'))
    resource = load(RESOURCE)
    module = 'ENG1.DLL'
    if resource['target_sha256'] != image_hashes[module]:
        raise ValueError('Resource layout oracle changed')
    for name in ('resource_records', 'token_rows', 'link_rows'):
        table_record = resource[name]
        at = number(table_record['base_rva'])
        node = graph.node(module, at, 'data', label=name,
                          witnessed_extent=table_record['count'] * table_record['stride'])
        site = number(table_record.get('initializer_rva', '0x259b1'))
        origin = next((address(module, start) for start, row in functions[module].items()
                       if start <= site < start + row['size']), None)
        graph.edge(origin, node, 'resource_initialization' if 'initializer_rva' in table_record else 'resource_record_walk', site, RESOURCE)
    return graph, image_hashes


def components(adjacency):
    """Iterative Kosaraju traversal, including isolated nodes and deep call chains."""
    reverse = {node: [] for node in adjacency}
    for source, targets in adjacency.items():
        for target in targets:
            reverse[target].append(source)
    done, order = set(), []
    for node in sorted(adjacency):
        if node in done:
            continue
        done.add(node)
        pending = [(node, iter(sorted(adjacency[node])))]
        while pending:
            current, children = pending[-1]
            child = next(children, None)
            if child is None:
                order.append(current)
                pending.pop()
            elif child not in done:
                done.add(child)
                pending.append((child, iter(sorted(adjacency[child]))))
    done.clear()
    result = []
    for node in reversed(order):
        if node in done:
            continue
        group, pending = [], [node]
        done.add(node)
        while pending:
            current = pending.pop()
            group.append(current)
            for parent in reverse[current]:
                if parent not in done:
                    done.add(parent)
                    pending.append(parent)
        result.append(sorted(group))
    return sorted(result, key=lambda group: group[0])


def distances(adjacency, root):
    found, pending = {root: 0}, deque([root])
    while pending:
        node = pending.popleft()
        for target in adjacency[node]:
            if target not in found:
                found[target] = found[node] + 1
                pending.append(target)
    return found


def lane_index(rows):
    found = defaultdict(set)
    rvas = {row['id']: address(*convergence.key(row)) for row in rows}
    ranges = {
        'u1': [('ENG1.DLL', 0x10f0, 0x5ea0), ('ENG3.DLL', 0x1010, 0xae00)],
        'u2': [('ENG1.DLL', 0x11fc0, 0x16790)], 'u3': [('ENG1.DLL', 0x18900, 0x1aba0)],
        'u4': [('ENG1.DLL', 0x1ae00, 0x1f0e0)], 'u5': [('ENG1.DLL', 0x1f220, 0x22b60)],
        'u6': [('ENG1.DLL', 0x26730, 0x33620)], 'u7': [('ENG1.DLL', 0x407b0, 0x464e0)],
        'u8': [('ENG3.DLL', 0xdc20, 0xe020), ('ENG3.DLL', 0x1c010, 0x222c0)],
    }
    names = {**{short: module for module, short in SHORT.items()}, **{m: m for m in MODULES}}
    for i in range(1, 10):
        lane = f'u{i}'
        path = ROOT / f'work/campaign_s/{lane}/claims.txt'
        if path.is_file():
            for match in re.finditer(r'(?im)^(\S+)\s+(0x[0-9a-f]+)\b', path.read_text()):
                module = names.get(match[1].upper())
                if module:
                    found[address(module, number(match[2]))].add(lane)
    for rva in (0x9410, 0xa640, 0xac60, 0xb9e0, 0xc700, 0xcab0, 0x10a20):
        found[address(MODULES[0], rva)].add('u9')
    for lane in ('r1', 'r3'):
        path = ROOT / f'work/velocity_q/{lane}/package.json'
        if not path.is_file():
            continue
        package = load(path)
        for key in ('selected_rows', 'expected_rows'):
            for item in package.get(key, []):
                row = item.get('id') if isinstance(item, dict) else item
                if row in rvas:
                    found[rvas[row]].add(lane)
    if (ROOT / 'work/velocity_q/r1/package.json').is_file():
        for rva in (0x1ab50, 0x64474, 0x64478, 0x707ec, 0x707f0):
            found[address('ENG1.DLL', rva)].add('r1')
    return found, ranges


def rank(graph, rows, links):
    adjacency = {node: set() for node in graph.nodes}
    function_keys = {row['id']: address(*convergence.key(row)) for row in rows}
    callers = defaultdict(set)
    for source, target, kind, _, _ in graph.edges:
        # A stored code address can support potential reachability. An unreviewed
        # interface word or immediate alone supplies no execution edge.
        if kind in ('slot_address_value', 'code_address_operand'):
            continue
        adjacency[source].add(target)
        if graph.nodes[source].get('row'):
            callers[target].add(graph.nodes[source]['row'])
    scc = components(adjacency)
    paths = {name: distances(adjacency, root) for name, root in graph.roots.items()}
    owners, ranges = lane_index(rows)
    unresolved = defaultdict(set)
    ambiguous = []
    for module, names in links.items():
        for name, record in names.items():
            rvas = record['native_rvas']
            node = address(module, number(next(iter(rvas)))) if len(rvas) == 1 else None
            if node in graph.nodes:
                unresolved[node].add(name)
            else:
                ambiguous.append(dict(module=module, symbol=name, candidates=list(rvas)))
    candidates = {key for key, node in graph.nodes.items()
                  if (node['kind'] == 'function' and not node.get('row') and not node.get('config_provider'))
                  or key in unresolved or node.get('owner_issue')}
    result = []
    # Keep mutually dependent SCCs, neighboring missing bodies and qualified
    # member views of the same storage owner in the same assignment.
    parent = {node: node for node in graph.nodes}

    def representative(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def join(left, right):
        a, b = sorted((representative(left), representative(right)))
        parent[b] = a

    for component in scc:
        for node in component[1:]:
            join(component[0], node)
    for source, target, kind, _, evidence in graph.edges:
        if kind == 'storage_owner' and evidence == 'qualified data interval':
            join(source, target)
    for key in candidates:
        item = graph.nodes[key]
        if item['kind'] == 'function' and not item.get('source'):
            successor = address(item['module'], item['rva'] + item['size'])
            following = graph.nodes.get(successor, {})
            if successor in candidates and following['kind'] == 'function' and not following.get('source'):
                join(key, successor)
    grouped = defaultdict(list)
    for component in scc:
        grouped[representative(component[0])].extend(component)
    unresolved_by_row = defaultdict(set)
    for node in unresolved:
        for rid in callers[node]:
            unresolved_by_row[rid].add(node)
    private_clusters = {module: closure.build(module, 3)['bss_clusters'] for module in MODULES}
    for component in grouped.values():
        pending = sorted(candidates.intersection(component))
        if not pending:
            continue
        missing = [key for key in pending if graph.nodes[key]['kind'] == 'function' and not graph.nodes[key].get('source')]
        names = sorted({f'{graph.nodes[key]["module"]}:{name}' for key in pending for name in unresolved[key]})
        reached = {root: min(path[key] for key in pending if key in path) for root, path in paths.items()
                   if any(key in path for key in pending)}
        clients = sorted(set().union(*(callers[key] for key in pending)))
        cleared = [rid for rid in clients if unresolved_by_row[rid] and unresolved_by_row[rid] <= set(pending)]
        lanes = set()
        for key in pending:
            node = graph.nodes[key]
            lanes.update(owners[key])
            if key in missing:
                lanes.update(lane for lane, spans in ranges.items() for module, start, end in spans
                             if node['module'] == module and start <= node['rva'] < end)
        context_lanes = sorted(set().union(*(owners[key] for key in component)) - lanes)
        client_lanes = sorted(set().union(*(owners[function_keys[rid]] for rid in clients)))
        size = sum(graph.nodes[key]['size'] for key in missing)
        # A transparent work-size proxy. One body or owner per obligation, plus each 512 source bytes.
        effort = len(pending) + (size + 511) // 512
        result.append(dict(id=pending[0], members=pending, component_members=sorted(component),
                           link_symbols=names, link_closure_gain=len(names), root_distance=reached,
                           existing_row_clients=clients, observed_link_clients_unblocked=cleared,
                           missing_functions=len(missing), missing_bytes=size,
                           effort_units=effort, lane_overlap=sorted(lanes), scc_context_lanes=context_lanes,
                           direct_client_lanes=client_lanes,
                           member_details={key: graph.nodes[key] for key in pending}))
    result.sort(key=lambda f: (-f['link_closure_gain'], -len(f['root_distance']),
                              -len(f['observed_link_clients_unblocked']), -len(f['existing_row_clients']),
                              -f['missing_bytes'], f['effort_units'], min(f['root_distance'].values(), default=sys.maxsize), f['id']))
    return scc, result, ambiguous, private_clusters


def build(rows, data=None, links=None):
    maps, functions = inventory(rows)
    graph, oracles = native_graph(rows, functions, data or {}, links or {})
    components, families, ambiguous, private_clusters = rank(graph, rows, links or {})
    return maps, graph, components, families, ambiguous, oracles, private_clusters


def family_markdown(report):
    lines = [
        '# Reconstruction families', '', f"HEAD `{report['head']}`", '',
        'Each family groups strongly connected nodes, adjacent missing spans, or qualified member views of one storage owner. '
        'The order uses observed link-name gain, entrypoint reach, caller rows with all observed blockers inside the family, '
        'recorded clients, missing code bytes and a work-size proxy. Link gains are ceilings. ENG1 gains come from the r1 repaired projection.', '',
        '| Rank | Family | Link names | Roots | Rows potentially unblocked / clients | Bodies / bytes | Effort | Lane members | Lane context |',
        '| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |',
    ]
    for rank_, family in enumerate(report['families'], 1):
        lanes = ', '.join(family['lane_overlap']) or 'none'
        context = ', '.join(sorted(set(family['scc_context_lanes']) | set(family['direct_client_lanes']))) or 'none'
        lines.append(f"| {rank_} | `{family['id']}` | {family['link_closure_gain']} | {len(family['root_distance'])} | "
                     f"{len(family['observed_link_clients_unblocked'])} / {len(family['existing_row_clients'])} | "
                     f"{family['missing_functions']} / {family['missing_bytes']:,} | {family['effort_units']} | {lanes} | {context} |")
    lines += ['', 'Highest-ranked family IDs in each module across the complete graph.', '']
    for module, families in report['highest_ranked_by_module'].items():
        ids = ', '.join(f'`{family}`' for family in families) or 'none'
        lines.append(f'- {module} {ids}')
    lines += ['', 'Member RVAs, recorded callers, observed names, evidence scopes and root distances are in [families.json](families.json).', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metrics', type=Path, default=WORK / 'metrics.json')
    parser.add_argument('--output', type=Path, default=WORK / 'graph.json')
    parser.add_argument('--families', type=Path, default=WORK / 'families.json')
    args = parser.parse_args()
    ledger_path = ROOT / 'recovery.json'
    before = digest(ledger_path)
    revision = head()
    metrics = load(args.metrics) if args.metrics.is_file() else {}
    if metrics and metrics['recovery_sha256'] != before:
        parser.error('Metrics use another ledger snapshot. Refresh progress first.')
    if metrics and metrics['head'] != revision:
        parser.error('Metrics use another Git revision. Refresh progress first.')
    if metrics and metrics['source_fingerprint'] != fingerprint():
        parser.error('Configured build inputs changed. Refresh progress first.')
    _, graph, scc, families, ambiguous, oracles, private_clusters = build(load(ledger_path)['functions'],
                                                         metrics.get('data'), metrics.get('ranking_links'))
    if digest(ledger_path) != before or head() != revision:
        raise ValueError('Checkout changed during graph derivation')
    provenance = dict(head=revision, recovery_sha256=before, oracles=oracles,
                      ranking_link_scope=metrics.get('ranking_link_scope', {}),
                      inputs={p: digest(ROOT / p) for p in (INTERFACE, RESOURCE, STARTUP, MFC, POP2, 'work/archaeology.sqlite',
                                                           'work/library_map/library_map.json') if (ROOT / p).is_file()})
    write(args.output, dict(**provenance, nodes=graph.nodes, roots=graph.roots,
        edges=[dict(source=s, target=t, kind=k, site=at, evidence=e) for s,t,k,at,e in
               sorted(graph.edges, key=lambda edge: (*edge[:3], edge[3] or 0, edge[4] or ''))],
        components=scc, edge_counts=dict(Counter(edge[2] for edge in graph.edges))))
    report = dict(**provenance, scope='SCC, adjacent missing spans and shared-storage planning leads. Link gain counts uniquely mapped observed names. '
        'A client may have other blockers. Reachability can include conditional and potential targets.',
        private_bss_clusters=private_clusters, unranked_link_identities=ambiguous,
        eligible_families=len(families), families=families[:40],
        highest_ranked_by_module={SHORT[m]: [f['id'] for f in families if any(detail['module'] == m
                                 for detail in f['member_details'].values())][:5] for m in MODULES})
    write(args.families, report)
    args.families.resolve().with_suffix('.md').write_text(family_markdown(report), encoding='utf-8', newline='\n')
    print(f'{len(graph.nodes):,} nodes, {len(graph.edges):,} edges, {len(scc):,} SCCs, {len(families):,} open families')


if __name__ == '__main__':
    main()
