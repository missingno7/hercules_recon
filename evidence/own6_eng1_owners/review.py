"""Build compact owner decisions and direct-client qualifications from pinned inputs."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
from audit import sha, write


def run(wire=False):
    native = json.loads((OUT / 'native_accesses.json').read_bytes())
    cells = {int(c['rva'], 16): c for c in native['cells']}
    base = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    owners = []
    for rva, cell in cells.items():
        if not 0x71370 <= rva <= 0x713c4:
            continue
        size = cell['widths'][0]
        assert cell['widths'] == [size] and size in (2, 4)
        pipeline = rva in (0x71376, 0x713ae)
        symbol = f'_g_pipeline_word_{rva:x}' if pipeline else f'_g_configuration_{"word" if size == 2 else "dword"}_{rva:x}'
        source = 'src/eng1/actor_pipeline_storage.c' if pipeline else 'src/eng1/frame_data.c'
        semantics = {0x71370: 'normal callback-table address; 12-byte records, call slots+0,+4,+8',
            0x7137c: 'middle callback-table address; 8-byte records, call slots+0,+4',
            0x7139c: 'alternate callback-table address; 8-byte records, call slots+0,+4',
            0x71378: 'normal update interval begin', 0x713a8: 'normal update interval end / alternate normal allocation partition begin',
            0x713b4: 'normal allocation/sweep count', 0x713aa: 'middle partition begin',
            0x713a0: 'middle update interval end / allocation partition begin',
            0x7138c: 'alternate update interval begin', 0x713b6: 'alternate update interval end / alternate allocation partition begin',
            0x713b8: 'middle allocator cursor, mutable independently of713aa',
            0x71374: 'alternate allocator cursor', 0x713ac: 'middle allocator cursor',
            0x713c4: 'normal allocator cursor', 0x713ba: 'alternate allocation/sweep count'}
        row_offset = None
        # Source-row correspondence is separately instruction-reviewed in the
        # existing contract, not inferred from neighbouring destination cells.
        contract = json.loads((ROOT / 'evidence/frame_configuration_contract.json').read_bytes())['configuration']
        for item in contract['count_outputs']:
            if int(item['field_rva'], 16) == rva:
                row_offset = item['source_row_offset']
        for item in contract['other_outputs']:
            if hex(rva) in item['output_rvas']:
                row_offset = item['row_offset']
        owners.append(dict(id=f'ENG1:{rva:x}', rva=hex(rva), symbol=symbol, source=source,
            c_type='unsigned short' if size == 2 else 'unsigned long',
            measured_size=size, extent_kind='observed physical scalar footprint; exact original allocation/grouping unproved',
            native_initial='loader zero', semantics=semantics.get(rva, 'selected configuration address/value; pointee semantics remain the existing consumer views'),
            row_offset=row_offset, writers=cell['writers'],
            direct_memory_access_count=sum(a['kind'] == 'memory' for a in cell['accesses']),
            address_use_count=sum(a['kind'] != 'memory' for a in cell['accesses']),
            access_evidence='evidence/own6_eng1_owners/native_accesses.json#cells/' + hex(rva),
            identity_witness=next(a for a in cell['accesses'] if a['kind'] == 'memory'),
            complete_original_owner=False, pointee_extent=None))
    for rva, symbol, ctype, stride, count, writer, call, request in [
        (0x72860, '_g_normal_actor_pool', 'struct Actor *', 0x134, 0x713b4, 0x1f10d, 0x1f112, 'zero_extend(WORD[713b4]) * 308'),
        (0x73494, '_g_middle_actor_pool', 'struct MiddleActor *', 0xec, 0x71432, 0x1f139, 0x1f13e, 'zero_extend(WORD[71432]) * 236 + 308'),
        (0x734e0, '_g_alternate_actor_pool', 'struct AltActor *', 0x94, 0x713ba, 0x1f15e, 0x1f163, 'zero_extend(WORD[713ba]) * 148 + 308')]:
        owners.append(dict(id=f'ENG1:{rva:x}', rva=hex(rva), symbol=symbol, source='src/eng1/actor_storage.c',
            c_type=ctype, prior_c_type='void *', measured_size=4,
            extent_kind='observed pointer cell, not a recovered original contribution', native_initial='loader zero',
            element_stride=stride, count_cell=hex(count), allocation_request=request,
            initializer=dict(output_argument_push=hex(writer), allocator_call=hex(call), flags='0x10',
                mechanism='allocator writes indirectly through the passed output-slot address; no direct absolute MOV writer is present'),
            direct_access_count=len(cells[rva]['accesses']),
            consumer_views='Actor/MiddleActor/AltActor retain their native field views; ClusterActor is a cast of the loaded normal pointer, never another declaration of that cell',
            complete_original_owner=False, unknown='The additional308 bytes in middle/alternate requests have no recovered semantic role.'))
    owners.append(dict(id='ENG1:5cee0', rva='0x5cee0', symbol='_g_actor_resources', source='src/shared/resource_data.c',
        c_type='ActorResource[81]', element_stride=20, operational_records=81, measured_size=1620,
        extent_kind='complete operational81-record prefix, exact original allocation end unproved',
        fields=[dict(offset=o, width=w, view=v) for o, w, v in [
            (0, 4, 'relocated path pointer'), (4, 2, 'entry count'), (6, 2, 'unknown initialized content'),
            (8, 4, 'loaded file length'), (12, 4, 'combined resource buffer / leading short[2] reference rows'),
            (16, 2, 'residency state'), (18, 2, 'auxiliary state')]],
        overread='35a0 compares a DWORD at+16. The two WORD fields do not authorize replacing it with a WORD.',
        initializer='81 HIGHLOW path references; every other field initially zero except the per-row entry count; row0 path points to a loader-zero NUL at6ffc0',
        bounds=['3402 compares81 in reset', '391e/398b/398f scan WORD+16 at stride20 to exclusive field-address5d544',
                '259b1/259c2 snapshot81 state bytes'],
        writers={hex(rva - 0x5cee0): c['writers'] for rva, c in cells.items() if 0x5cee0 <= rva < 0x5d534 and c['writers']},
        computed_writer_evidence='3540..36b0 indexed row and reference-prefix allocation; 32b6/3532/3675/3732/3823/388b/38b6/38f8/61a2/61c4 state writes',
        complete_original_owner=False, pointee_extent='Per-resource dynamic buffer allocation, not81 fixed identical buffers; see existing resource_blob_allocation.json'))
    report = dict(schema=1, base=base, target=native['target'], target_sha256=native['target_sha256'],
        scope='Original-backed physical owner/view decisions and operational extents. No complete-owner-member acceptance, original C typedef identity or allocation-end inference.',
        native_accesses_sha256=sha((OUT / 'native_accesses.json').read_bytes()),
        existing_evidence=['evidence/own1_eng1/native_accesses.json', 'evidence/own4_eng1_extents/native_accesses.json',
            'evidence/actor_pool_layout.json', 'evidence/frame_configuration_contract.json', 'evidence/resource_writer_layout.json'],
        owners=owners, exact_owner_blocker='No original COFF/CodeView/contribution end or independent allocation-end certificate for the static cells or81-record resource prefix. Do not combine adjacent71370..713c8 cells into an invented aggregate.',
        normal_type_decision='Use Actor * as the sole normal pointer declaration/definition; ClusterActor * is a loaded-pointer consumer view with independently measured stride0x134.',
        audit_coordination='aud2 owns its projection/compile mechanism. The live port uses g_frame_owner_72860 -> g_normal_actor_pool, activating the cast branch of cluster_view.h. The opposite historical proof alias must not be injected into that same source-audit profile.',
        source_candidate_status='Three complete data-owner candidates are prepared under work/own6/package/candidates. Active hash-pinned definitions remain untouched until the integrator repin; new declaration headers and reviewed section-image metadata are installed.')
    write('ownership.json', report)
    blockers = json.loads((ROOT / 'work/own6/blockers.json').read_bytes())['items']
    root_ids = ['ENG1:71370', 'ENG1:7139c', 'ENG1:5cee0']
    direct = {x['id']: x['clients'] for x in blockers if x['id'] in root_ids}
    clients = set(sum(direct.values(), []))
    census = json.loads((ROOT / 'work/own6/completeness.json').read_bytes())['functions']
    ledger = {r['id']: r for r in json.loads((ROOT / 'recovery.json').read_bytes())['functions']}
    classes = []
    verified = {'eng1.dispatch_local_258e0', 'eng1.dispatch_local_25d00'}
    for f in sorted([f for f in census if f['address'] in clients], key=lambda f: (-f['original_code_bytes'], f['address'])):
        row = ledger.get(f['id'])
        cls, evidence, blocker = 'PROVISIONAL', 'evidence/own6_eng1_owners/ownership.json', 'Typed physical cells/operational prefix do not close this function\'s other call, pointer-shape, alias and state domains; no new dual-compiler full observable-effect domain.'
        if row is None:
            cls, blocker = 'UNSUPPORTED', 'No exact recovery.json function row at this census RVA; existing differential.py cannot select it. No neighbouring row or invented native extent substituted.'
        elif f['id'] in verified:
            cls, evidence, blocker = 'VERIFIED_BEHAVIOURAL', 'evidence/own6_eng1_owners/pipeline_both.json', 'Finite four-slot backing and modeled callees only; original allocation endpoints, arbitrary aliases and real callee implementations remain open.'
        elif row['status'] in ['FUNCTION_MATCH', 'FUNCTION_MATCH_RELOCATED']:
            cls, evidence, blocker = 'STRICT', 'work/own6/strict-before.json', 'Existing ledger acceptance only; ownership/dependency closure is separate.'
        if f['address'] == 'ENG1:0bc50':
            blocker = 'Highest-byte client: pk12 records109 unresolved trace obligations (77 callee contracts,21 globals,six return sequences,four pointer graphs,one extent). The owner view alone does not close these; no guessed fixture callbacks introduced.'
        if f['address'] == 'ENG1:06da0':
            blocker = 'Existing original-backed level7 audio stack-residue mechanism/domain remains separate; physical resource-table ownership does not validate the live sound path. No new audio transcript fixture.'
        classes.append(dict(id=f['id'], census_id=f['address'], rva=hex(f['rva']), original_code_bytes=f['original_code_bytes'],
            source=row['source'] if row else f['source'], census_source=f['source'],
            ledger_source=row['source'] if row else None, **{'class': cls}, evidence=evidence,
            blocker=blocker, owner_edges=[root for root, uses in direct.items() if f['address'] in uses]))
    result = dict(schema=1, base=base, scope='Every one of44 distinct direct incomplete/provisional clients of the three assigned census roots, descending bytes. Finite classifications never modify recovery.json.', rows=classes)
    write('classes.json', result)
    (ROOT / 'work/own6/classes.json').write_bytes((json.dumps(result, indent=2) + '\n').encode())
    if wire:
        path = ROOT / 'config/eng1/section_image.json'
        frozen = ROOT / 'work/own6/package/frozen_inputs/config/eng1/section_image.json'
        if not frozen.exists():
            frozen.parent.mkdir(parents=True, exist_ok=True)
            frozen.write_bytes(path.read_bytes())
        doc = json.loads(path.read_bytes())
        for owner in owners:
            names = [owner['symbol']]
            if owner['id'] in ('ENG1:71370', 'ENG1:7139c', 'ENG1:5cee0'):
                names += [r['symbol'] for r in doc['data_symbols'] if r['rva'] == owner['rva']]
            for name in set(names):
                existing = next((r for r in doc['data_symbols'] if r['symbol'] == name), None)
                if existing is None:
                    existing = dict(symbol=name, rva=owner['rva'])
                    doc['data_symbols'].append(existing)
                assert existing['rva'] == owner['rva']
                existing.update(evidence='evidence/own6_eng1_owners/ownership.json', size=owner['measured_size'],
                    source=owner['source'], c_type=owner['c_type'], extent_kind=owner['extent_kind'],
                    complete_original_owner=False)
        path.write_bytes((json.dumps(doc, indent=2) + '\n').encode())
    print(json.dumps(dict(owners=len(owners), clients=len(classes), counts={c: sum(r['class'] == c for r in classes) for c in sorted({r['class'] for r in classes})})))


if __name__ == '__main__':
    run('--wire-section' in sys.argv)
