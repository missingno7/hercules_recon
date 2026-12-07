"""own8: finite original ENG1 0x20d30 versus canonical grid_query_20d30 (VC5 and pinned modern MSVC).

Both sides run in one Unicorn mapping of the unpatched ENG1 image. The canonical function's COFF
contribution is relocated so that its data symbols resolve to the same native cells; fixture rows,
headers and sample programs live in fixture-only memory. The 0x5e0d0 coefficient table is the
original initialized PE data. No OS load, no original host execution, no matching acceptance.
"""
import argparse, json, random, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'scripts'), 'C:/tools/hercules/renderer-oracle-python']
import differential as d
from legacy_replay import ReplayToolchain, add_compiler_arguments, dispatch_both
from coff import COFF
from pe import PE
import unicorn as ux
from unicorn.x86_const import *

SOURCE = 'src/eng1/actor_handlers_mid.c'
SYMBOL = '_grid_query_20d30'
ORACLE_SHA = '01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
MEM = 0x61000000; HEADER = MEM + 0x1000; ROWS = MEM + 0x4000; STACK = 0x62000000; SP = STACK + 0x8000; STOP = STACK + 0xf000
CODE = 0x63000000
NV = [UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP]
SEEDS = [0x12345678, 0x23456789, 0x3456789a, 0x456789ab]
pack = lambda x: struct.pack('<I', x & 0xffffffff)
CELLS = {'_g_active_row_70d01': 0x70d01, '_g_group_count_70ece': 0x70ece, '_g_element_width_70d14': 0x70d14,
         '_g_rebuilt_row_offsets_70e0c': 0x70e0c, '_g_rebuilt_row_pointers_70dcc': 0x70dcc,
         '_g_header_pointer_70d40': 0x70d40, '_g_grid_query_coefficients_5e0d0': 0x5e0d0}


def build(out, kind, base):
    c = ReplayToolchain(kind, out)
    c.inputs[str(Path(__file__).resolve())] = d.file_digest(Path(__file__))
    obj, _ = c.compile_source(ROOT / SOURCE, ['/O2'])
    co = COFF(obj)
    symbols = {name: base + rva for name, rva in CELLS.items()}
    symbols[SYMBOL] = CODE
    rows = [dict(id=SYMBOL, symbol=SYMBOL, source=str(ROOT / SOURCE), flags=['/O2'])]
    code = d.relocate_contributions(rows, {(str(ROOT / SOURCE), ('/O2',)): co}, {SYMBOL: (CODE, co.function(SYMBOL))},
                                    symbols, 'vc5' if kind == 'vc5' else 'modern-msvc', CODE + 0x10000)
    return c.receipt(), code


def run(pe, code, case, native):
    base = pe.image_base
    u = ux.Uc(ux.UC_ARCH_X86, ux.UC_MODE_32)
    size = d.align(pe.pe.OPTIONAL_HEADER.SizeOfImage)
    u.mem_map(base, size); u.mem_write(base, pe.pe.get_memory_mapped_image().ljust(size, b'\0'))
    u.mem_map(MEM, 0x20000); u.mem_write(MEM, bytes((i * 31 + 7) & 255 for i in range(0x20000)))
    u.mem_map(STACK, 0x10000)
    if not native:
        for addr, data in list(code.values()) + list(code.readonly.values()):
            u.mem_map(addr & ~0xfff, d.align(len(data) + (addr & 0xfff))); u.mem_write(addr, data)
    w = lambda rva, data: u.mem_write(base + rva, data)
    w(0x70d01, bytes([case['active'] & 255])); w(0x70ece, bytes([case['groups'] & 255]))
    w(0x70d14, struct.pack('<h', case['width']))
    w(0x70e0c, struct.pack('<32H', *(case['extent'] + case['xbase'])))
    w(0x70dcc, b''.join(pack(ROWS + i * 0x800) for i in range(16)))
    w(0x70d40, pack(HEADER))
    for i in range(16):
        u.mem_write(ROWS + i * 0x800, b''.join(pack(v) for v in case['cells'][i]))
    # Header DWORD per record tag (1..127): relative offset to a WORD program, then sample bytes.
    for tag in range(1, 128):
        at = HEADER + tag * 4 - 4
        target = MEM + 0x8000 + tag * 0x80
        u.mem_write(at, pack(target - at))
        u.mem_write(target, struct.pack('<H', case['programs'][tag % len(case['programs'])]))
    u.mem_write(SP, pack(STOP) + b''.join(pack(v) for v in case['args']) + b'\x93' * 16)
    u.reg_write(UC_X86_REG_ESP, SP)
    for r, s in zip(NV, SEEDS):
        u.reg_write(r, s)
    u.reg_write(UC_X86_REG_EAX, case.get('eax', 0xc0ffee00))
    lo, hi = (base + 0x20d30, base + 0x20e96) if native else (CODE, CODE + len(code[SYMBOL][1]))
    reads, writes = [], []

    def hook(uc, a, n, data):
        if a == STOP:
            uc.emu_stop(); return
        assert lo <= a and a + n <= hi, hex(a)

    def mem(uc, access, a, n, v, data):
        if access == ux.UC_MEM_WRITE:
            assert STACK <= a < SP + 20, hex(a)
            if a >= SP:
                writes.append([a - SP, n])
        elif not STACK <= a < STACK + 0x10000:
            reads.append([a, n])
    u.hook_add(ux.UC_HOOK_CODE, hook)
    u.hook_add(ux.UC_HOOK_MEM_READ | ux.UC_HOOK_MEM_WRITE, mem)
    u.emu_start(base + 0x20d30 if native else CODE, STOP + 1, count=5000)
    assert u.reg_read(UC_X86_REG_EIP) == STOP
    assert u.reg_read(UC_X86_REG_ESP) == SP + 4 and [u.reg_read(r) for r in NV] == SEEDS
    assert bytes(u.mem_read(SP + 20, 16)) == b'\x93' * 16
    # Return type is short: AX is the result; the caller-visible upper EAX bits are not part of the contract.
    return dict(ax=u.reg_read(UC_X86_REG_EAX) & 0xffff, reads=sorted({tuple(x) for x in reads}))


def cases():
    rng = random.Random(0x20d30)
    # Native coefficient rows 0..4 are the measured 16-bit sample steps; program nibbles stay inside them.
    progs = [ix | iy << 4 | iz << 8 for ix in range(5) for iy in range(5) for iz in range(5)]
    for n in range(900):
        groups = rng.choice([1, 2, 3, 8, 16]) if n % 13 else rng.choice([0, -1, -128])
        width = rng.choice([1, 2, 3, 4, 7, 8])
        extent = [rng.randrange(1, 9) for _ in range(16)]
        xbase = [rng.randrange(0, 8) for _ in range(16)]
        layer_cap = max(1, min(16, groups if groups > 0 else 1))
        z = rng.choice([0, 0x3f, 0x40, 0xbf, 0xc0, 0x13f, 0x7ff, 0xffff, rng.getrandbits(32), rng.randrange(0, 0x80 * layer_cap)])
        layer = min(max(((z & 0xffff) + 0x40) >> 7, 0), layer_cap - 1)
        xc = rng.randrange(extent[layer] + 2) if n % 4 == 0 else rng.randrange(extent[layer])
        yc = rng.randrange(width + 2) if n % 4 == 1 else rng.randrange(width)
        x = (xbase[layer] * 64 + xc * 64 + rng.randrange(64)) + rng.choice([0, 0x10000, 0xfffe0000])
        y = (yc * 64 - 0x20 + rng.randrange(64)) + rng.choice([0, 0x30000])
        cells = [[(rng.choice([0, rng.randrange(1, 128), rng.randrange(1, 128)]) << 24) | rng.getrandbits(24) for _ in range(9 * 10)] for _ in range(16)]
        if groups <= 0:
            # Clamp reaches a negative layer only through the original's signed byte; keep reads inside fixture rows.
            continue
        yield dict(active=-1 if n % 31 == 0 else rng.randrange(0, 127), groups=groups, width=width, extent=extent, xbase=xbase,
                   cells=cells, programs=rng.sample(progs, 5), args=[x, y, z, rng.getrandbits(32)], eax=rng.getrandbits(32))


def main():
    p = argparse.ArgumentParser(); add_compiler_arguments(p); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--original-root', type=Path, default=ROOT)
    a = p.parse_args(); status = dispatch_both(a, 'report.json')
    if status is not None:
        return status
    a.output.mkdir(parents=True, exist_ok=True)
    runtime = d.verify_runtime(ux, d.UNICORN_DEPS)
    oracle = a.original_root / 'assets/pc/HERCULES/ENG1.DLL'
    assert d.file_digest(oracle) == ORACLE_SHA
    pe = PE(oracle)
    proof, code = build(a.output, a.compiler, pe.image_base)
    results, branches = [], {}
    for i, case in enumerate(cases()):
        native = run(pe, code, case, True); source = run(pe, code, case, False)
        assert native['ax'] == source['ax'], dict(i=i, native=native['ax'], source=source['ax'])
        results.append(dict(i=i, ax=native['ax']))
        key = 'inactive' if case['active'] == -1 else ('zero' if native['ax'] == 0 else 'sample')
        branches[key] = branches.get(key, 0) + 1
    report = dict(schema=1, all_equal=True, cases=len(results), branch_counts=branches, compiler=proof, emulator=runtime,
                  harness_sha256=d.file_digest(Path(__file__)), oracle_sha256=ORACLE_SHA,
                  results_sha256=d.digest(json.dumps(results).encode()),
                  scope='Finite original ENG1 0x20d30 / fresh canonical grid_query_20d30 cases: inactive row, layer clamp to group_count-1 '
                        '(1..16 layers), x/y column bounds (unsigned WORD compares, 16-bit wrap), record tag 0 and 1..127, header-relative '
                        'sample programs with all nibble combinations, original 0x5e0d0 coefficients. Compared: returned AX, ESP, '
                        'callee-saved registers, no non-stack writes, code confined to the function. Nonpositive group counts (negative '
                        'layer indices) are outside this finite domain. No owner extent or matching claim.')
    (a.output / 'report.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('PASS', len(results), a.compiler, branches)


if __name__ == '__main__':
    raise SystemExit(main())
