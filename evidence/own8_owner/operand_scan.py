"""own8: list every original ENG1 .text HIGHLOW operand whose target lies in the given RVA ranges.

Read-only. Usage: python -B operand_scan.py <original ENG1.DLL> <output.json> <lo-hi> [<lo-hi> ...]
Instruction boundaries come from capstone linear decoding of each function extent in the
existing completion map (work/completion/map.json is an input lead only); every reported
operand is re-decoded from original bytes and must contain exactly one base-relocation cell.
"""
import bisect, collections, hashlib, json, sys
from pathlib import Path
import capstone, pefile

ORACLE = '01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'


def main():
    dll, out = Path(sys.argv[1]), Path(sys.argv[2])
    ranges = [tuple(int(x, 16) for x in r.split('-')) for r in sys.argv[3:]]
    data = dll.read_bytes()
    assert hashlib.sha256(data).hexdigest() == ORACLE, 'not the measured ENG1.DLL'
    pe = pefile.PE(data=data)
    base = pe.OPTIONAL_HEADER.ImageBase
    text = next(s for s in pe.sections if s.Name.rstrip(b'\0') == b'.text')
    tlo, thi = text.VirtualAddress, text.VirtualAddress + text.Misc_VirtualSize
    cells = {}
    for blk in pe.DIRECTORY_ENTRY_BASERELOC:
        for e in blk.entries:
            if e.type == 3 and tlo <= e.rva < thi:
                cells[e.rva] = pe.get_dword_at_rva(e.rva) - base
    wanted = sorted((c, t) for c, t in cells.items() if any(lo <= t < hi for lo, hi in ranges))
    root = Path(__file__).resolve().parents[2]
    mapping = Path('D:/Prog/hercules_recon/work/completion/map.json')
    rows = json.loads(mapping.read_bytes())['rows']
    funcs = sorted((r['rva'] if isinstance(r['rva'], int) else int(r['rva'], 16), r['size'], r['id'])
                   for r in rows if r['kind'] == 'function' and r['module'] == 'ENG1.DLL' and r['size'])
    starts = [f[0] for f in funcs]
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    operands = []
    for cell, target in wanted:
        i = bisect.bisect_right(starts, cell) - 1
        f = funcs[i] if i >= 0 and funcs[i][0] <= cell < funcs[i][0] + funcs[i][1] else None
        rec = dict(target=hex(target), cell=hex(cell), function=f[2] if f else None, function_rva=hex(f[0]) if f else None)
        if f:
            for ins in md.disasm(pe.get_data(f[0], f[1]), f[0]):
                if not ins.address <= cell < ins.address + ins.size:
                    continue
                inside = [c for c in cells if ins.address <= c < ins.address + ins.size]
                for index, op in enumerate(ins.operands):
                    if op.type == capstone.x86.X86_OP_MEM and op.mem.disp & 0xffffffff == target + base:
                        rec.update(operand=index, access_bytes=op.size, form='memory',
                                   base=md.reg_name(op.mem.base) if op.mem.base else None,
                                   index=md.reg_name(op.mem.index) if op.mem.index else None, scale=op.mem.scale)
                    elif op.type == capstone.x86.X86_OP_IMM and op.imm & 0xffffffff == target + base:
                        rec.update(operand=index, access_bytes=None, form='address immediate')
                raw = bytes(ins.bytes)
                rec.update(instruction_rva=hex(ins.address), instruction=f'{ins.mnemonic} {ins.op_str}', size=ins.size,
                           sha256=hashlib.sha256(raw).hexdigest(), relocation_cells_in_instruction=len(inside))
                break
        operands.append(rec)
    by = collections.Counter(o['target'] for o in operands)
    doc = dict(schema=1, tool='evidence/own8_owner/operand_scan.py', oracle={'path': 'assets/pc/HERCULES/ENG1.DLL', 'sha256': ORACLE},
               image_base=hex(base), ranges=[[hex(a), hex(b)] for a, b in ranges],
               scope='Every .text HIGHLOW base-relocation cell whose 32-bit value targets the ranges, decoded in its original instruction. '
                     'Address identity only; no type, extent, grouping or ownership claim.',
               function_map_input='work/completion/map.json (instruction-boundary lead only)',
               targets={t: by[t] for t in sorted(by)}, operands=operands)
    out.write_text(json.dumps(doc, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(doc['targets']))


if __name__ == '__main__':
    main()
