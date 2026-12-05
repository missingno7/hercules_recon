"""Read-only native extent audit. Direct references are not an alias closure."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'evidence/own4_eng1_extents'
sys.path.insert(0, str(ROOT / 'scripts'))
import env
import capstone
from pe import PE

ROOTS = [int(x, 16) for x in '72110 71370 72108 7139c 5cee0 6ef90 73484 7201c 7216a 72014 72194 6ef88 70d04'.split()]
WINDOWS = [(0x71300, 0x71440), (0x72000, 0x721b0), (0x6ef70, 0x6efb8),
           (0x73478, 0x734a0), (0x5cee0, 0x5d548), (0x70cf8, 0x70d20)]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_bytes((json.dumps(value, indent=2) + '\n').encode())


def run():
    pe = PE(ROOT / 'assets/pc/HERCULES/ENG1.DLL')
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    native = {}
    db = sqlite3.connect(f'file:{ROOT / "work/archaeology.sqlite"}?mode=ro', uri=True)
    for rva, size in db.execute("select rva,size from instructions where module='ENG1.DLL' order by rva"):
        decoded = list(md.disasm(pe.read_rva(rva, size), pe.image_base + rva))
        if len(decoded) == 1 and decoded[0].size == size:
            native[rva] = decoded[0]
    db.close()
    ledger = json.loads((ROOT / 'recovery.json').read_bytes())['functions']
    current = json.loads(subprocess.check_output(['git', 'show', 'be1d5d7:recovery.json'], cwd=ROOT))['functions']
    for rows in [ledger, current]:
        for row in rows:
            if not row['target'].endswith('ENG1.DLL'):
                continue
            at = int(row['rva'], 0)
            for ins in md.disasm(pe.read_rva(at, row['size']), pe.image_base + at):
                native[ins.address - pe.image_base] = ins
    rels = {e.rva: struct.unpack('<I', pe.read_rva(e.rva, 4))[0] - pe.image_base
            for block in pe.pe.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type == 3}
    accesses = []
    for at, ins in sorted(native.items()):
        for oi, op in enumerate(ins.operands):
            if op.type == capstone.x86.X86_OP_MEM:
                dest = (op.mem.disp - pe.image_base) & 0xffffffff
                field = at + ins.disp_offset if ins.disp_size == 4 else None
                kind, base, index = 'memory', ins.reg_name(op.mem.base), ins.reg_name(op.mem.index)
            elif op.type == capstone.x86.X86_OP_IMM:
                dest = (op.imm - pe.image_base) & 0xffffffff
                field = at + ins.imm_offset if ins.imm_size == 4 else None
                kind, base, index = 'address_or_immediate', '', ''
            else:
                continue
            if any(lo <= dest < hi for lo, hi in WINDOWS):
                accesses.append(dict(rva=hex(at), size=ins.size, bytes=bytes(ins.bytes).hex(),
                                     instruction=ins.mnemonic + ' ' + ins.op_str,
                                     operand=oi, target_rva=hex(dest), kind=kind, width=op.size,
                                     read=bool(op.access & capstone.CS_AC_READ), write=bool(op.access & capstone.CS_AC_WRITE),
                                     base=base, index=index, highlow_field=hex(field) if field in rels else None))
    relevant = {f: t for f, t in rels.items() if any(lo <= t < hi for lo, hi in WINDOWS)}
    uncovered, fields = [], []
    for f, t in sorted(relevant.items()):
        code = any(s['characteristics'] & 0x20000000 and s['virtual_address'] <= f < s['virtual_address'] + s['raw_size'] for s in pe.sections)
        witnesses = [a for a in accesses if a['highlow_field'] == hex(f)]
        fields.append(dict(field=hex(f), target=hex(t), code=code, decoded=bool(witnesses)))
        if code and not witnesses:
            uncovered.append(hex(f))
    owners = []
    for root in ROOTS:
        uses = [a for a in accesses if int(a['target_rva'], 16) == root]
        owners.append(dict(id=f'ENG1:{root:x}', rva=hex(root), exact_extent=None,
                           direct_widths=sorted({a['width'] for a in uses if a['kind'] == 'memory'}),
                           accesses=uses, relocation_fields=[f for f in fields if int(f['target'], 16) == root],
                           initialized_sample=pe.read_rva(root, 16).hex() if root == 0x5cee0 else None,
                           initialization='file-backed' if root == 0x5cee0 else 'loader-zero tail; section interval only',
                           blocker='No independent original allocation/contribution endpoints or uniquely identifying whole-owner certificate. Computed aliases not closed.'))
    # Inventory actual accepted claims rather than assuming a source definition is a certificate.
    records = []
    def walk(v, path, key=''):
        if isinstance(v, dict):
            if v.get('kind') in ('data', 'bss') and type(v.get('rva')) is int and v['rva'] in ROOTS:
                claim = v.get('file_data', v.get('loader_zero_indexed', {})).get('extent_claim')
                records.append(dict(path=path, key=key, rva=hex(v['rva']), size=v.get('size'),
                                    profile=v.get('data_profile', v.get('owner_storage', 'legacy')),
                                    extent_claim=claim, owner=v.get('owner')))
            for k, x in v.items(): walk(x, path, k)
        elif isinstance(v, list):
            for x in v: walk(x, path, key)
    for p in (ROOT / 'evidence').glob('*.json'):
        try: walk(json.loads(p.read_bytes()), p.relative_to(ROOT).as_posix())
        except (ValueError, UnicodeError): pass
    census = Path('D:/Prog/hercules_recon/work/campaign_s/wave_v/blockers_6292df7.json')
    latest = census.with_name('blockers_244facf.json')
    original_items = [x for x in json.loads(census.read_bytes())['items'] if x['id'] in {f'ENG1:{r:x}' for r in ROOTS}]
    latest_items = [x for x in json.loads(latest.read_bytes())['items'] if x['id'] in {f'ENG1:{r:x}' for r in ROOTS}]
    items = original_items + latest_items
    clients = sorted({c for x in items for c in x['clients']})
    old = {int(x['rva'], 0): x for x in ledger if x['target'].endswith('ENG1.DLL')}
    new = {int(x['rva'], 0): x for x in current if x['target'].endswith('ENG1.DLL')}
    client_rows = []
    for c in clients:
        rva = int(c.split(':')[1], 16)
        a, b = old.get(rva), new.get(rva)
        client_rows.append(dict(id=c, rva=hex(rva), recovery_id=b['id'] if b else None,
                                status=a['status'] if a else None, earlier_status=b['status'] if b else None,
                                source=a['source'] if a else None,
                                local_row_equal=a == b,
                                source_bytes_equal=(subprocess.check_output(['git', 'show', 'be1d5d7:' + b['source']], cwd=ROOT) == (ROOT / b['source']).read_bytes()) if b else None,
                                in_244facf=any(c in x['clients'] for x in latest_items),
                                in_6292df7=any(c in x['clients'] for x in original_items),
                                owner_edges=sorted({x['id'] for x in items if c in x['clients']})))
    active_records=[]
    for row in ledger:
        if not row['target'].endswith('ENG1.DLL') or row['status'] not in ('FUNCTION_MATCH','FUNCTION_MATCH_RELOCATED','LINKED_MATCH'):
            continue
        binding=row.get('proof',{}).get('bindings_path')
        if not binding or not (ROOT/binding).is_file(): continue
        doc=json.loads((ROOT/binding).read_bytes())
        syms=doc.get('functions',{}).get(row['id'],{}).get('symbols',{})
        if not isinstance(syms,dict):continue
        for symbol,rec in syms.items():
            if not isinstance(rec,dict) or rec.get('rva') not in ROOTS:continue
            claim=rec.get('file_data',rec.get('loader_zero_indexed',{})).get('extent_claim')
            active_records.append(dict(id=row['id'],path=binding,symbol=symbol,rva=hex(rec['rva']),size=rec.get('size'),
                                       profile=rec.get('data_profile',rec.get('owner_storage','legacy')),
                                       extent_claim=claim,
                                       limit='Recorded binding/reference span is not an independent original object-end certificate.'))
    write('native_accesses.json', dict(schema=1, target_sha256=sha(pe.data), sections=pe.sections,
          scope='Complete HIGHLOW inventory in six declared windows and PE-redecoded indexed/ledger direct operands. This is not exhaustive computed pointer/alias analysis or exact owner recovery.',
          windows=[[hex(a), hex(b)] for a,b in WINDOWS], owners=owners,
          adjacent_accesses=[a for a in accesses if int(a['target_rva'], 16) not in ROOTS],
          relocation_fields=fields, uncovered_code_relocations=uncovered))
    write('client_inventory.json', dict(schema=1, census_sha256=sha(census.read_bytes()),latest_census_sha256=sha(latest.read_bytes()),
          local_head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip(),
          earlier_reviewed_head=subprocess.check_output(['git', 'rev-parse', 'be1d5d7'], cwd=ROOT).decode().strip(),
          revision_order='be1d5d7 is an ancestor of 244facf. Local HEAD and the 244facf census are the current authority; both client lists are retained.',
          binding_extent_records=records,accepted_binding_records=active_records, rows=client_rows))
    print(json.dumps(dict(owners=len(owners), clients=len(clients), uncovered=uncovered,
                          accesses=sum(len(x['accesses']) for x in owners), binding_records=len(records))))


if __name__ == '__main__': run()
