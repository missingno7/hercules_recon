"""Fresh direct operand/HIGHLOW inventory for own6; no allocation-end inference."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
import env
import capstone
from pe import PE

WINDOWS = [(0x71370, 0x713c8), (0x72860, 0x72864),
           (0x73494, 0x73498), (0x734e0, 0x734e4),
           (0x5cee0, 0x5d548)]


def sha(value):
    return hashlib.sha256(value).hexdigest()


def write(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_bytes((json.dumps(value, indent=2) + '\n').encode())


def audit():
    pe = PE(ROOT / 'assets/pc/HERCULES/ENG1.DLL')
    assert sha(pe.data) == '01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    native = {}
    with sqlite3.connect(f'file:{ROOT / "work/archaeology.sqlite"}?mode=ro', uri=True) as db:
        for at, size in db.execute("select rva,size from instructions where module='ENG1.DLL' order by rva"):
            ins = list(md.disasm(pe.read_rva(at, size), pe.image_base + at))
            if len(ins) == 1 and ins[0].size == size:
                native[at] = ins[0]
    ledger = json.loads((ROOT / 'recovery.json').read_bytes())['functions']
    for row in ledger:
        if row['target'].endswith('ENG1.DLL'):
            at = int(row['rva'], 0)
            for ins in md.disasm(pe.read_rva(at, row['size']), pe.image_base + at):
                native[ins.address - pe.image_base] = ins
    rels = {e.rva: struct.unpack('<I', pe.read_rva(e.rva, 4))[0] - pe.image_base
            for block in pe.pe.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type == 3}
    relevant = {f: t for f, t in rels.items() if any(lo <= t < hi for lo, hi in WINDOWS)}
    accesses = []
    for at, ins in sorted(native.items()):
        for oi, op in enumerate(ins.operands):
            if op.type == capstone.x86.X86_OP_MEM:
                target = (op.mem.disp - pe.image_base) & 0xffffffff
                field = at + ins.disp_offset if ins.disp_size == 4 else None
                kind = 'address' if ins.mnemonic == 'lea' else 'memory'
                base, index = ins.reg_name(op.mem.base), ins.reg_name(op.mem.index)
                scale = op.mem.scale
            elif op.type == capstone.x86.X86_OP_IMM:
                target = (op.imm - pe.image_base) & 0xffffffff
                field = at + ins.imm_offset if ins.imm_size == 4 else None
                kind, base, index, scale = 'address_or_immediate', '', '', None
            else:
                continue
            if not any(lo <= target < hi for lo, hi in WINDOWS):
                continue
            role = None
            if at in (0x28320, 0x28380) and target == 0x71370:
                role = 'exclusive end of separate 20-pointer command table at71320; not callback-cell access'
            if at == 0x398f and target == 0x5d544:
                role = 'exclusive end of stride20 residency-field scan, not resource allocation endpoint'
            accesses.append(dict(rva=hex(at), size=ins.size, sha256=sha(bytes(ins.bytes)),
                instruction=ins.mnemonic + ' ' + ins.op_str, operand=oi,
                target_rva=hex(target), kind=kind, width=op.size,
                read=bool(op.access & capstone.CS_AC_READ), write=bool(op.access & capstone.CS_AC_WRITE),
                base=base, index=index, scale=scale,
                highlow_field=hex(field) if field in rels else None, role=role))
    covered = {int(a['highlow_field'], 16) for a in accesses if a['highlow_field']}
    uncovered = []
    for field in sorted(set(relevant) - covered):
        sec = next(s for s in pe.sections if s['virtual_address'] <= field < s['virtual_address'] + s['raw_size'])
        if sec['characteristics'] & 0x20000000:
            uncovered.append(hex(field))
    assert not uncovered, uncovered
    roots = sorted({int(a['target_rva'], 16) for a in accesses if a['kind'] == 'memory'})
    cells = []
    for root in roots:
        uses = [a for a in accesses if int(a['target_rva'], 16) == root]
        sec = next(s for s in pe.sections if s['virtual_address'] <= root < s['virtual_address'] + s['virtual_size'])
        raw_end = sec['virtual_address'] + sec['raw_size']
        cells.append(dict(rva=hex(root), accesses=uses,
            widths=sorted({a['width'] for a in uses if a['kind'] == 'memory'}),
            writers=[a['rva'] for a in uses if a['kind'] == 'memory' and a['write']],
            highlow_fields=[hex(f) for f, t in relevant.items() if t == root],
            initializer=dict(kind='loader_zero' if root >= raw_end else 'file_backed',
                section=sec['name'], raw_end_rva=hex(raw_end), virtual_end_rva=hex(sec['virtual_address'] + sec['virtual_size']))))
    contexts = []
    for name, at, size in [
        ('configuration_scatter', 0x280f0, 0x1a0),
        ('pool_allocation_writer', 0x1f0f0, 0x80),
        ('normal_startup_sweep', 0x274e0, 0x40),
        ('normal_initializer', 0x27520, 0xc0),
        ('normal_callback_stride_and_reload', 0x25823, 0xbd),
        ('middle_callback_stride_and_reload', 0x25773, 0xb0),
        ('alternate_callback_stride_and_reload', 0x256e0, 0x93),
        ('resource_reset_scan', 0x33e0, 0x30),
        ('resource_scheduled_state_dword', 0x35a0, 0x38),
        ('resource_state_scan_bound', 0x3910, 0xa0),
        ('resource_record_writer', 0x3540, 0x170)]:
        instructions = list(md.disasm(pe.read_rva(at, size), pe.image_base + at))
        raw = b''.join(bytes(i.bytes) for i in instructions)
        contexts.append(dict(name=name, rva=hex(at), size=len(raw), sha256=sha(raw),
            instructions=[dict(rva=hex(i.address - pe.image_base), size=i.size,
                instruction=i.mnemonic + ' ' + i.op_str) for i in instructions]))
    rows = []
    for i in range(9):
        at = 0x68af0 + 72 * i
        raw = pe.read_rva(at, 72)
        rows.append(dict(index=i, rva=hex(at), sha256=sha(raw),
            words=list(struct.unpack_from('<12H', raw)),
            pointer_rvas=[hex(x - pe.image_base) if x else None for x in struct.unpack_from('<12I', raw, 24)]))
    assert rows[-1]['words'][0] == 999
    resources = []
    for i in range(81):
        at = 0x5cee0 + 20 * i
        raw = pe.read_rva(at, 20)
        path_va, count, unknown6, length, backing, state, auxiliary = struct.unpack('<IHHIIHH', raw)
        path_rva = path_va - pe.image_base
        path = bytearray()
        for j in range(1024):
            pos = path_rva + j
            sec = next(s for s in pe.sections if s['virtual_address'] <= pos < s['virtual_address'] + s['virtual_size'])
            b = b'\0' if pos >= sec['virtual_address'] + sec['raw_size'] else pe.read_rva(pos, 1)
            path.extend(b)
            if b == b'\0':
                break
        else:
            raise ValueError('Unterminated resource path')
        assert rels[at] == path_rva
        resources.append(dict(index=i, rva=hex(at), sha256=sha(raw), path_rva=hex(path_rva),
            path_size=len(path), path_sha256=sha(path), entry_count=count,
            unknown_006=unknown6, file_length=length, backing=backing,
            residency_state=state, auxiliary=auxiliary))
    return dict(schema=1, target='assets/pc/HERCULES/ENG1.DLL', target_sha256=sha(pe.data),
        scope='Every decoded direct operand and HIGHLOW targeting the declared windows, with independent ledger-entry re-decode. This is not a computed-alias closure or original allocation/contribution certificate.',
        database_sha256=sha((ROOT / 'work/archaeology.sqlite').read_bytes()),
        recovery_sha256=sha((ROOT / 'recovery.json').read_bytes()),
        native_symbol_metadata=dict(pointer_to_coff_symbol_table=pe.pe.FILE_HEADER.PointerToSymbolTable,
            coff_symbol_count=pe.pe.FILE_HEADER.NumberOfSymbols,
            debug_directory_entries=[dict(type=e.struct.Type, size=e.struct.SizeOfData)
                for e in getattr(pe.pe, 'DIRECTORY_ENTRY_DEBUG', [])]),
        windows=[[hex(lo), hex(hi)] for lo, hi in WINDOWS],
        cells=cells, address_uses=[a for a in accesses if a['kind'] != 'memory'],
        highlow=[dict(field=hex(f), target=hex(t), decoded_operand=f in covered) for f, t in sorted(relevant.items())],
        uncovered_code_relocations=uncovered, contexts=contexts,
        configuration_rows=rows, resource_records=resources,
        exact_original_allocation_extents=False)


if __name__ == '__main__':
    report = audit()
    write('native_accesses.json', report)
    print(json.dumps(dict(cells=len(report['cells']), accesses=sum(len(c['accesses']) for c in report['cells']),
        highlow=len(report['highlow']), uncovered_code_relocations=report['uncovered_code_relocations'])))
