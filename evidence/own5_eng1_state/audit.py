"""Read-only original access survey; measured views are not allocation bounds."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'work/own5'
sys.path.insert(0, str(ROOT / 'scripts'))
import env
import capstone
from pe import PE

CELLS = {
    0x72110: ('eng1_sim_state_72110', 4, 'unsigned long', 'src/eng1/simulation_storage.c'),
    0x72108: ('eng1_sim_state_72108', 2, 'unsigned short', 'src/eng1/simulation_storage.c'),
    0x7216a: ('g_eng1_setup_word_7216a', 2, 'unsigned short', 'src/eng1/setup_shared_state.c'),
    0x7216c: ('g_eng1_setup_dword_7216c', 4, 'unsigned long', 'src/eng1/setup_shared_state.c'),
    0x72014: ('g_eng1_setup_dword_72014', 4, 'unsigned long', 'src/eng1/setup_shared_state.c'),
    0x7201c: ('g_eng1_setup_dword_7201c', 4, 'unsigned long', 'src/eng1/setup_shared_state.c'),
    0x6ef88: ('g_eng1_setup_dword_6ef88', 4, 'unsigned long', 'src/eng1/setup_shared_state.c'),
    0x6ef90: ('g_eng1_setup_word_6ef90', 2, 'unsigned short', 'src/eng1/setup_shared_state.c'),
    0x6efa0: ('g_eng1_setup_dword_6efa0', 4, 'unsigned long', 'src/eng1/setup_shared_state.c'),
}
WINDOWS = [(0x72000, 0x72174), (0x6ef70, 0x6efb8)]
sha = lambda b: hashlib.sha256(b).hexdigest()


def save(name, value):
    (OUT / name).write_bytes((json.dumps(value, indent=2) + '\n').encode())


def run():
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    rows = json.loads((ROOT / 'recovery.json').read_bytes())['functions']
    db = sqlite3.connect(f'file:{ROOT / "work/archaeology.sqlite"}?mode=ro', uri=True)
    modules, accesses, fields = [], [], []
    for module in ['ENG1.DLL', 'ENG3.DLL', 'TITLE.DLL', 'HERCULES.EXE']:
        pe = PE(ROOT / 'assets/pc/HERCULES' / module)
        native = {}
        for at, size in db.execute('select rva,size from instructions where module=? order by rva', (module,)):
            ins = list(md.disasm(pe.read_rva(at, size), pe.image_base + at))
            if len(ins) == 1 and ins[0].size == size:
                native[at] = ins[0]
        for row in rows:
            if not row['target'].endswith(module):
                continue
            at = int(row['rva'], 0)
            for ins in md.disasm(pe.read_rva(at, row['size']), pe.image_base + at):
                native[ins.address - pe.image_base] = ins
        rels = {e.rva: struct.unpack('<I', pe.read_rva(e.rva, 4))[0] - pe.image_base
                for block in getattr(pe.pe, 'DIRECTORY_ENTRY_BASERELOC', []) for e in block.entries if e.type == 3}
        local = []
        for at, ins in sorted(native.items()):
            for oi, op in enumerate(ins.operands):
                if op.type == capstone.x86.X86_OP_MEM:
                    dest = (op.mem.disp - pe.image_base) & 0xffffffff
                    field = at + ins.disp_offset if ins.disp_size == 4 else None
                    kind = 'memory'
                    base, index = ins.reg_name(op.mem.base), ins.reg_name(op.mem.index)
                    scale = op.mem.scale
                elif op.type == capstone.x86.X86_OP_IMM:
                    dest = (op.imm - pe.image_base) & 0xffffffff
                    field = at + ins.imm_offset if ins.imm_size == 4 else None
                    kind, base, index, scale = 'address_or_immediate', '', '', None
                else:
                    continue
                if any(lo <= dest < hi for lo, hi in WINDOWS):
                    local.append(dict(module=module, rva=hex(at), size=ins.size, bytes=bytes(ins.bytes).hex(),
                        sha256=sha(bytes(ins.bytes)), instruction=ins.mnemonic + ' ' + ins.op_str,
                        operand=oi, target_rva=hex(dest), kind=kind, width=op.size, base=base, index=index,
                        scale=scale, read=bool(op.access & capstone.CS_AC_READ),
                        write=bool(op.access & capstone.CS_AC_WRITE),
                        highlow_field=hex(field) if field in rels else None))
        relevant = []
        for f, target in sorted(rels.items()):
            if not any(lo <= target < hi for lo, hi in WINDOWS):
                continue
            code = any(s['characteristics'] & 0x20000000 and s['virtual_address'] <= f <
                       s['virtual_address'] + s['raw_size'] for s in pe.sections)
            relevant.append(dict(module=module, field=hex(f), target=hex(target), code=code,
                decoded=any(a['highlow_field'] == hex(f) for a in local)))
        imports = [dict(dll=d.dll.decode(), symbols=[i.name.decode() if i.name else i.ordinal for i in d.imports])
                   for d in getattr(pe.pe, 'DIRECTORY_ENTRY_IMPORT', [])]
        exports = [dict(name=e.name.decode() if e.name else None, rva=hex(e.address))
                   for e in getattr(getattr(pe.pe, 'DIRECTORY_ENTRY_EXPORT', None), 'symbols', [])]
        modules.append(dict(module=module, sha256=sha(pe.data), image_base=hex(pe.image_base),
            coff_symbol_count=pe.pe.FILE_HEADER.NumberOfSymbols,
            coff_symbol_table_file_offset=pe.pe.FILE_HEADER.PointerToSymbolTable,
            imports=imports, exports=exports, debug_directory=[dict(type=d.struct.Type,
                size=d.struct.SizeOfData, rva=hex(d.struct.AddressOfRawData))
                for d in getattr(pe.pe, 'DIRECTORY_ENTRY_DEBUG', [])],
            local_window_operands=len(local), local_window_highlow=len(relevant),
            identity='All RVAs and relocations here refer to this module only; equal DLL preferred bases do not share storage.'))
        if module == 'ENG1.DLL':
            accesses = local
            fields = relevant
    db.close()
    pe = PE(ROOT / 'assets/pc/HERCULES/ENG1.DLL')
    owners = []
    for at, (name, width, ctype, source) in CELLS.items():
        uses = [a for a in accesses if int(a['target_rva'], 16) == at]
        section = next(s for s in pe.sections if s['virtual_address'] <= at < s['virtual_address'] + s['virtual_size'])
        assert section['virtual_address'] + section['raw_size'] <= at
        owners.append(dict(id=f'ENG1:{at:x}', rva=hex(at), symbol='_' + name, source=source,
            source_sha256=sha((ROOT / source).read_bytes()), element_type=ctype,
            logical_accessed_width=width, element_stride=None, exact_native_extent=None,
            physical_read_widths=sorted({a['width'] for a in uses if a['read']}),
            physical_write_widths=sorted({a['width'] for a in uses if a['write']}),
            address_escapes=[a for a in uses if a['kind'] != 'memory' or a['instruction'].startswith('lea ')],
            indexed_uses=[a for a in uses if a['index'] or a['base']], accesses=uses,
            writers=[a['rva'] for a in uses if a['write']], initial_bytes=bytes(width).hex(),
            initialization='PE loader-zero virtual .data tail',
            zero_tail_start=hex(section['virtual_address'] + section['raw_size']),
            neighbouring_cells_same_object='Unproved. No bulk operation or address escape at this root establishes grouping.',
            blocker='No independent native allocation endpoints; no computed-alias closure. Existing typed scalar definition is a measured view, not a complete-owner-member certificate.'))
    save('native_accesses.json', dict(schema=1, base=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip(),
        target_sha256=sha(pe.data), database_sha256=sha((ROOT / 'work/archaeology.sqlite').read_bytes()),
        scope='Fresh indexed plus ledger-entry instruction decode; complete HIGHLOW inventory in two windows. All modules import/export/debug inventories. No original process execution. Not exhaustive computed-alias analysis.',
        windows=[[hex(a), hex(b)] for a,b in WINDOWS], modules=modules, owners=owners,
        adjacent_accesses=[a for a in accesses if int(a['target_rva'], 16) not in CELLS],
        relocation_fields=fields, uncovered_code_relocations=[f for f in fields if f['code'] and not f['decoded']]))
    print(json.dumps(dict(owners=len(owners), accesses=sum(len(o['accesses']) for o in owners),
        uncovered=[f for f in fields if f['code'] and not f['decoded']])) )


if __name__ == '__main__':
    run()
