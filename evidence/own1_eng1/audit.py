"""Bounded, read-only ENG1 owner access audit; no inferred aggregate acceptance."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import env
import capstone
from pe import PE

OWNERS = {
    0x72110: ('src/eng1/simulation_storage.c', '_eng1_sim_state_72110', 4),
    0x71370: ('src/eng1/frame_data.c', '_g_configuration_dword_71370', 4),
    0x7139c: ('src/eng1/frame_data.c', '_g_configuration_dword_7139c', 4),
    0x72108: ('src/eng1/simulation_storage.c', '_eng1_sim_state_72108', 2),
    0x73484: ('src/eng1/frame_data.c', '_g_frame_global_73484', 4),
    0x6ef90: ('src/eng1/setup_shared_state.c', '_g_eng1_setup_word_6ef90', 2),
    0x72014: ('src/eng1/setup_shared_state.c', '_g_eng1_setup_dword_72014', 4),
    0x7201c: ('src/eng1/setup_shared_state.c', '_g_eng1_setup_dword_7201c', 4),
    0x7216a: ('src/eng1/setup_shared_state.c', '_g_eng1_setup_word_7216a', 2),
    0x72194: ('src/eng1/setup_shared_state.c', '_g_eng1_setup_word_72194', 2),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')


def audit():
    db = sqlite3.connect(f'file:{ROOT / "work/archaeology.sqlite"}?mode=ro', uri=True)
    indexed = list(db.execute("select rva,size from instructions where module='ENG1.DLL' order by rva"))
    pe = PE(ROOT / 'assets/pc/HERCULES/ENG1.DLL')
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    native = {}
    # Re-decode indexed instructions from immutable PE bytes, never database hex.
    for rva, size in indexed:
        raw = pe.read_rva(rva, size)
        ins = list(decoder.disasm(raw, pe.image_base + rva))
        if len(ins) == 1 and ins[0].size == size:
            native[rva] = ins[0]
    # The linear database desynchronizes at inline tables. Re-decode complete
    # ledger entries too; these override linear entry attribution, not PE bytes.
    rows = json.loads((ROOT / 'recovery.json').read_bytes())['functions']
    supplemental = []
    for row in rows:
        if not row['target'].endswith('ENG1.DLL'):
            continue
        at = int(row['rva'], 0)
        for ins in decoder.disasm(pe.read_rva(at, row['size']), pe.image_base + at):
            pos = ins.address - pe.image_base
            if pos not in native:
                supplemental.append(dict(rva=hex(pos), entry=row['id']))
            native[pos] = ins
    relocs = {e.rva: struct.unpack('<I', pe.read_rva(e.rva, 4))[0] - pe.image_base
              for block in pe.pe.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type == 3}
    regions = [(0x71300, 0x71440), (0x72000, 0x721b0), (0x6ef70, 0x6efb8), (0x73478, 0x734a0)]
    relevant = {field: dest for field, dest in relocs.items() if any(lo <= dest < hi for lo, hi in regions)}
    uncovered = []
    for field in relevant:
        candidates = [native[at] for at in range(max(0, field - 14), field + 1)
                      if at in native and field + 4 <= at + native[at].size]
        if any((ins.disp_size == 4 and ins.address - pe.image_base + ins.disp_offset == field) or
               (ins.imm_size == 4 and ins.address - pe.image_base + ins.imm_offset == field) for ins in candidates):
            continue
        sec = next(s for s in pe.sections if s['virtual_address'] <= field < s['virtual_address'] + s['raw_size'])
        if sec['characteristics'] & 0x20000000:
            uncovered.append(dict(field=hex(field), target=hex(relevant[field]), reason='Indexed decoder did not cover relocation; indirect alias review remains open.'))
    access = []
    for at, ins in native.items():
        for oi, op in enumerate(ins.operands):
            if op.type == capstone.x86.X86_OP_MEM:
                dest = (op.mem.disp - pe.image_base) & 0xffffffff
                field = at + ins.disp_offset if ins.disp_size == 4 else None
                kind = 'memory'
                base, index = ins.reg_name(op.mem.base), ins.reg_name(op.mem.index)
            elif op.type == capstone.x86.X86_OP_IMM:
                dest = (op.imm - pe.image_base) & 0xffffffff
                field = at + ins.imm_offset if ins.imm_size == 4 else None
                kind, base, index = 'address_or_immediate', '', ''
            else:
                continue
            if not any(lo <= dest < hi for lo, hi in regions):
                continue
            access.append(dict(rva=hex(at), size=ins.size, sha256=sha(bytes(ins.bytes)),
                               instruction=ins.mnemonic + ' ' + ins.op_str, operand=oi,
                               target_rva=hex(dest), kind=kind, width=op.size,
                               read=bool(op.access & capstone.CS_AC_READ),
                               write=bool(op.access & capstone.CS_AC_WRITE),
                               base=base, index=index, scale=op.mem.scale if kind == 'memory' else None,
                               highlow_field=hex(field) if field in relocs else None))
    owners = []
    for root, (source, symbol, size) in OWNERS.items():
        uses = [a for a in access if int(a['target_rva'], 16) == root]
        fields = [dict(field=hex(f), code=any(s['characteristics'] & 0x20000000 and s['virtual_address'] <= f < s['virtual_address'] + s['raw_size'] for s in pe.sections))
                  for f, target in relocs.items() if target == root]
        owners.append(dict(id=f'ENG1:{root:x}', rva=hex(root), source=source, symbol=symbol,
                           source_sha256=sha((ROOT / source).read_bytes()), declared_size=size,
                           flags=['/O2'], accesses=uses, relocation_fields=fields,
                           direct_widths=sorted({a['width'] for a in uses if a['kind'] == 'memory'}),
                           address_uses=[a['rva'] for a in uses if a['kind'] != 'memory'],
                           native_initial='loader zero; no file payload',
                           disposition='Provisional original allocation extent/grouping; observed cell width and existing source owner only.'))
    modules = []
    paths = [ROOT / 'assets/pc/HERCULES' / n for n in ('ENG1.DLL', 'ENG3.DLL', 'TITLE.DLL')]
    paths.append(ROOT / 'work/discs/pc_install/HERCULES.EXE')
    for path in paths:
        p = PE(path)
        modules.append(dict(module=path.name, sha256=sha(p.data),
                            exports=[dict(name=e.name.decode() if e.name else None, rva=hex(e.address)) for e in getattr(getattr(p.pe, 'DIRECTORY_ENTRY_EXPORT', None), 'symbols', [])],
                            imported_modules=[x.dll.decode() for x in getattr(p.pe, 'DIRECTORY_ENTRY_IMPORT', [])]))
    rows = []
    for n in range(32):
        at = 0x68af0 + 72 * n
        raw = pe.read_rva(at, 72)
        rows.append(dict(index=n, rva=hex(at), tag=struct.unpack_from('<H', raw)[0],
                         normal_cell=hex(struct.unpack_from('<I', raw, 0x1c)[0]),
                         alternate_cell=hex(struct.unpack_from('<I', raw, 0x2c)[0]), sha256=sha(raw)))
        if rows[-1]['tag'] == 999:
            break
    contexts = []
    for label, at, size in [('normal_callback_stride', 0x271a4, 36),
                            ('alternate_callback_stride', 0x27c95, 40),
                            ('counter_overread_and_mask', 0x159a6, 51),
                            ('cursor_command', 0x2c6d, 52),
                            ('command_slot_reset', 0x282e0, 32),
                            ('command_initialize_bound', 0x28310, 25),
                            ('command_lookup_bound', 0x28368, 36)]:
        raw = pe.read_rva(at, size)
        instructions = list(decoder.disasm(raw, pe.image_base + at))
        assert instructions and at in native
        assert all(i.address - pe.image_base in native and
                   native[i.address - pe.image_base].size == i.size for i in instructions)
        size = sum(i.size for i in instructions)
        raw = pe.read_rva(at, size)
        contexts.append(dict(name=label, rva=hex(at), size=size, sha256=sha(raw),
                             instructions=[dict(rva=hex(i.address - pe.image_base), size=i.size,
                                                instruction=i.mnemonic + ' ' + i.op_str)
                                           for i in instructions]))
    return dict(schema=1, scope='Fresh PE instruction accesses and complete HIGHLOW inventory for the declared windows. Computed aliases and original allocation boundaries are not proved.',
                target_sha256=sha(pe.data), database_sha256=sha((ROOT / 'work/archaeology.sqlite').read_bytes()),
                modules=modules, sections=pe.sections, owners=owners,
                adjacent_accesses=[a for a in access if int(a['target_rva'], 16) not in OWNERS],
                uncovered_code_relocations=uncovered,
                supplemental_instructions=supplemental,
                focused_native_contexts=contexts,
                selected_rows_initializer=rows)


if __name__ == '__main__':
    report = audit()
    write(ROOT / 'evidence/own1_eng1/native_accesses.json', report)
    print(json.dumps(dict(owners=len(report['owners']), uncovered=len(report['uncovered_code_relocations']),
                         primary_accesses=sum(len(o['accesses']) for o in report['owners']),
                         initializer_rows=len(report['selected_rows_initializer']))))
