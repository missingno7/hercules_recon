"""Finite observable effects of five recovered PC leaves under Unicorn x86.

Run from the repository root with ``python work/pk17/fixtures/gte_raster/gte_raster_fixture.py``.
``--vc5-cache work/pk17/tu_artifacts`` reuses the lane's input-verified fresh VC5 objects.
The checked-in u9 differential provides the older case seeds. No native image is loaded
into a Windows process. Only each target's bounded instructions may execute in Unicorn.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import struct
import subprocess
import sys

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / 'recovery.json').is_file())
sys.path.insert(0, str(ROOT / 'scripts'))
import differential
from coff import COFF
from pe import PE
import match
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

CODE = 0x50000000
INPUT = 0x61000000
OUTPUT = INPUT + 0x10000
PIXELS = INPUT + 0x20000
TEXTURE = INPUT + 0x40000
BACKING_SIZE = 0x60000
GTE = 0xa8e708
SHADE = 0x91c488
BLEND = 0x92e3d0
ORACLE_SHA = '587ae2e90fd2d1827dab6a2745340240e500846f974f718278e2a50199769c1d'
OLD_FIXTURE = ROOT / 'evidence/campaign_s_u9_differential.json'
TARGETS = {
    '0b320': ('src/pc/host_gte_0b2f0.c', 272),
    '0b9e0': ('src/pc/host_gte_0b2f0.c', 288),
    '0c700': ('src/pc/host_raster_0c2e0.c', 496),
    '0c8f0': ('src/pc/host_raster_0c2e0.c', 448),
    '0cab0': ('src/pc/host_raster_0c2e0.c', 416),
}
DATA = {
    '_g_host_gte': GTE, '_g_exe_4361cc': 0x4361cc,
    '_g_tpage_abr': 0xa8e6f8, '_g_exe_ba01f0': 0xba01f0,
    '_g_exe_ba0210': 0xba0210, '_g_exe_ba0214': 0xba0214,
    '_g_exe_43a590': 0x43a590, '_g_raster_clip_y1': 0x43a48c,
    '_g_raster_x': 0xa909b8, '_g_raster_y': 0xa909c8,
    '_g_raster_u': 0xa909d8, '_g_raster_v': 0xa909e8,
    '_g_raster_texture': 0xa909fc, '_g_raster_color': 0xa90a00,
    '_g_raster_w': 0xa90a0c, '_g_raster_h': 0xa90a10,
    '_g_host_graphics_tables_52c490': 0x92c490,
    '_g_host_graphics_shade_51c488': SHADE,
    '_g_row_dest': 0xa90944, '_g_blend_table': 0xa90948,
    '_g_shade_table': 0xa909ac,
}
DOMAINS = {
    '0b320': 'Three signed-short vertices, signed-short Q12 rotations, signed-long translation and projection offsets in one 0x78-byte GTE view. Includes negative, zero and positive depth, translation narrowing and screen narrowing. Seeded cases keep intermediate signed-long arithmetic in range.',
    '0b9e0': 'The current u9 cases. One aligned 8-byte signed-short angle vector and one disjoint 64-byte output prefix containing a 32-byte matrix. Signed table contains 4096 original or seeded extreme values. Angles cover signed-short boundaries and 36 deterministic vectors.',
    '0c700': 'The current u9 sprite cases plus transparent and nonzero texture seeds and varied pitch. Four blend tables and one shade table, each 256 by 256. Bounded signed dimensions, clipping against the 320-pixel width and seeded lower edge, 256-row wrap, full framebuffer and texel backing.',
    '0c8f0': 'Same clipping and 256-row wrapping cases as c700 with all four blend modes, zero and nonzero texels, and varied pitch. Four 256-by-256 blend tables and full framebuffer backing.',
    '0cab0': 'The current u9 opaque sprite cases plus transparent and nonzero texture seeds and varied pitch. Bounded signed dimensions, clipping at all edges, 256-row wrap, and full framebuffer and texel backing.',
}
PIXEL_SEED = bytes((index * 29 + 11) & 255 for index in range(400 * 244))
TEXEL_SEED = bytes((index * 13 + index // 256) & 255 for index in range(65536))
SHADE_SEED = bytes(((index >> 8) * 7 + (index & 255) * 3) & 255 for index in range(65536))
BLEND_SEED = bytes(((index >> 8) + 3 * (index & 255) + 5 * (index >> 16)) & 255
                   for index in range(4 * 65536))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    return sha256(path.read_bytes())


def put32(machine, addr, value):
    machine.mem_write(addr, struct.pack('<I', value & 0xffffffff))


def s16(value):
    return (value + 0x8000) % 0x10000 - 0x8000


def gte_cases():
    identity = [4096, 0, 0, 0, 4096, 0, 0, 0, 4096]
    cases = [
        dict(name='depths', vertices=[3, -9, 17, -11, 27, -31, -256, 0, 255],
             rotation=identity, translation=[3, -1, 0], h=160, offset=[160, 120]),
        dict(name='depth-narrowing', vertices=[32767, -32768, 0, -32768, 32767, -1, 3, 4, 5],
             rotation=identity, translation=[65535, -65535, 32763], h=5, offset=[32767, -32768]),
        dict(name='near-zero-depth', vertices=[1, 0, 1, -1, 0, 1, -1, 0, 1],
             rotation=identity, translation=[0, 0, 0], h=32767, offset=[0, 0]),
        dict(name='zero-projection', vertices=[1, -2, 3, -5, 6, -7, 9, -10, 11],
             rotation=[0, 4096, 0, 0, 0, 4096, 4096, 0, 0],
             translation=[0, 0, 0], h=0, offset=[65535, -65535]),
    ]
    # Keep the C signed products defined, including the zero-depth projection.
    rng = random.Random(0xb320)
    for sample in range(48):
        cases.append(dict(name=f'q12-{sample:02d}',
                          vertices=[rng.randint(-4096, 4096) for _ in range(9)],
                          rotation=[rng.randint(-8192, 8192) for _ in range(9)],
                          translation=[rng.randint(-50000, 50000) for _ in range(3)],
                          h=rng.choice([1, 7, 40, 255]),
                          offset=[rng.randint(-65535, 65535) for _ in range(2)]))
    for case in cases:
        for column in range(3):
            x, y, z = [s16((sum(case['rotation'][3 * row + k] * case['vertices'][3 * k + column]
                                 for k in range(3)) >> 12) + case['translation'][row])
                       for row in range(3)]
            h = case['h'] << 16
            q = h if not z else (h // abs(z)) * (-1 if z < 0 else 1)
            assert all(-0x80000000 <= q * coord < 0x80000000 for coord in (x, y)), case
    return cases


def raster_state(machine, case):
    def put(sym, value):
        put32(machine, DATA[sym], value)

    pitch = case.get('pitch', 336)
    put('_g_exe_ba0210', 0 if case.get('null') else PIXELS)
    put('_g_exe_ba0214', pitch)
    machine.mem_write(DATA['_g_exe_ba01f0'], bytes([case.get('enabled', 1)]))
    machine.mem_write(DATA['_g_exe_43a590'], b'\x39')
    put('_g_raster_clip_y1', case.get('clip', 240))
    for field in ('x', 'y'):
        put(f'_g_raster_{field}', case[field])
    for field in ('w', 'h'):
        machine.mem_write(DATA[f'_g_raster_{field}'], struct.pack('<h', case[field]))
    put('_g_raster_u', case.get('u', 5))
    put('_g_raster_v', case.get('v', 2))
    put('_g_raster_texture', TEXTURE)
    put('_g_raster_color', case.get('color', 0x80))
    put('_g_tpage_abr', case.get('abr', 0))
    machine.mem_write(0xa9091c, b'\xa7' * 0x94)
    machine.mem_write(PIXELS, PIXEL_SEED[:pitch * 244])
    texture = TEXEL_SEED
    if case.get('texture') == 'zero':
        texture = bytes(65536)
    elif case.get('texture') == 'opaque':
        texture = bytes(255 if not value else value for value in TEXEL_SEED)
    machine.mem_write(TEXTURE, texture)
    machine.mem_write(SHADE, SHADE_SEED)
    machine.mem_write(BLEND, BLEND_SEED)


def seed(machine, target, case, image):
    if target == '0b320':
        machine.mem_write(GTE, bytes((i * 13 + 19) & 255 for i in range(0x78)))
        for offset, fmt, values in ((0, '<9h', case['vertices']),
                                    (0x44, '<3i', [*case['offset'], case['h']]),
                                    (0x54, '<9h', case['rotation']),
                                    (0x68, '<3i', case['translation'])):
            machine.mem_write(GTE + offset, struct.pack(fmt, *values))
        return []
    if target == '0b9e0':
        machine.mem_write(INPUT, struct.pack('<4h', *case['angles'], -2345))
        machine.mem_write(OUTPUT, b'\x97' * 64)
        put32(machine, DATA['_g_exe_4361cc'], INPUT + 0x2000)
        if case['table'] == 'extreme':
            table = struct.pack('<4096h', *[((i * 17077 + 77) & 65535) - 32768
                                             for i in range(4096)])
        else:
            table = image.read_rva(0x37480, 8192)
        machine.mem_write(INPUT + 0x2000, table)
        return [INPUT, OUTPUT]
    raster_state(machine, case)
    return []


def relocate(obj, target):
    section = COFF(obj).function('_host_' + target)
    body = bytearray(section['data'])
    bindings = []
    for rel in section['relocations']:
        name, offset = rel['symbol'], rel['offset']
        # VC5 suffixes identify compiler-local statics in the same TU.
        base_name = name.split('$S', 1)[0]
        address = DATA[base_name]
        assert rel['type'] == 6, rel
        addend, = struct.unpack_from('<I', body, offset)
        struct.pack_into('<I', body, offset, (address + addend) & 0xffffffff)
        bindings.append(dict(offset=offset, symbol=name, address=hex(address), addend=addend))
    return bytes(body), bindings


def snapshot(machine, regions):
    return [bytes(machine.mem_read(address, size)) for address, size in regions]


def execute(image, init_sections, regions, target, case, source_code=None):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    image_size = image.pe.OPTIONAL_HEADER.SizeOfImage
    machine.mem_map(image.image_base, differential.align(image_size))
    for address, contents in init_sections:
        machine.mem_write(address, contents)
    machine.mem_map(INPUT, BACKING_SIZE)
    machine.mem_map(differential.STACK, differential.STACK_SIZE)
    if source_code is None:
        entry = image.image_base + int(target, 16)
        extent = TARGETS[target][1]
    else:
        machine.mem_map(CODE, differential.align(len(source_code)))
        machine.mem_write(CODE, source_code)
        entry, extent = CODE, len(source_code)
    args = seed(machine, target, case, image)
    machine.mem_write(differential.SP - 0x1000, b'\xbc' * 0x1100)
    machine.mem_write(differential.SP, struct.pack('<' + 'I' * (1 + len(args)), differential.STOP, *args))
    for name, value in differential.ENTRY_REGS.items():
        machine.reg_write(differential.REGISTERS[name], value)
    machine.reg_write(UC_X86_REG_ESP, differential.SP)
    instructions = 0
    outside = []

    def watch_code(uc, address, size, _):
        nonlocal instructions
        if entry <= address and address + size <= entry + extent:
            instructions += 1
            return
        outside.append(('code', hex(address), size))
        uc.emu_stop()

    def watch_write(uc, access, address, size, value, _):
        if (differential.STACK <= address and address + size <= differential.SP + 4 + 4 * len(args)
                or any(start <= address and address + size <= start + count for start, count in regions)):
            return
        outside.append(('store', hex(address), size))
        uc.emu_stop()

    machine.hook_add(UC_HOOK_CODE, watch_code)
    machine.hook_add(UC_HOOK_MEM_WRITE, watch_write)
    try:
        machine.emu_start(entry, differential.STOP, count=1000000)
    except Exception as error:
        raise RuntimeError(f'{target} {case} at {machine.reg_read(UC_X86_REG_EIP):#x}: {error}') from error
    assert not outside, (target, case, outside)
    assert machine.reg_read(UC_X86_REG_EIP) == differential.STOP, ('instruction cap', target, case)
    assert machine.reg_read(UC_X86_REG_ESP) == differential.SP + 4, ('stack', target, case)
    assert all(machine.reg_read(differential.REGISTERS[name]) == value
               for name, value in differential.NONVOLATILE.items()), ('nonvolatile', target, case)
    result = machine.reg_read(UC_X86_REG_EAX) if target == '0b9e0' else None
    return dict(instructions=instructions, external_calls=[], result=result,
                memory=snapshot(machine, regions))


def comparison(reference, actual, regions):
    result = dict(instructions=actual['instructions'], result=actual['result'],
                  external_calls=actual['external_calls'],
                  memory_sha256=[sha256(bytes_) for bytes_ in actual['memory']])
    result['equal'] = (reference['memory'] == actual['memory'] and reference['result'] == actual['result']
                       and reference['external_calls'] == actual['external_calls'])
    if not result['equal']:
        for (start, _), n, s in zip(regions, reference['memory'], actual['memory']):
            if n == s:
                continue
            first = next(i for i, pair in enumerate(zip(n, s)) if pair[0] != pair[1])
            result['first_memory_difference'] = dict(address=hex(start + first),
                                                     native=n[first:first + 16].hex(),
                                                     candidate=s[first:first + 16].hex())
            break
    return result


def vc5_object(source, target, cache):
    if cache:
        diagnostics = json.loads((cache.parent / 'funcdiff.json').read_bytes())
        row = next(item for item in diagnostics['rows'] if item['rva'] == hex(int(target, 16)))
        key = row['tu_artifact_key']
        obj = cache / 'objects' / (key + '.obj')
        bundle = json.loads((cache / 'bundles' / (key + '.json')).read_bytes())
        assert file_hash(source) == row['source_sha256'], source
        assert file_hash(obj) == row['object_sha256'], obj
        return obj, bundle['command'], dict(cache_key=key, cache_bundle_sha256=file_hash(cache / 'bundles' / (key + '.json')))
    obj, command = match.compile_source(source, ['/O2'])
    return obj, command, {}


def modern_object(source, out, event_dir):
    obj = out / (source.stem + '_modern.obj')
    deps = obj.with_suffix('.deps.json')
    vc = differential.MODERN_CL.parents[3]
    sdk = differential.MODERN_SDK
    command = [str(differential.MODERN_CL), '/nologo', '/c', '/O2', '/Gy', '/GS-', '/TC',
               *('/I' + str(directory) for directory in
                 [vc / 'include', vc / 'atlmfc/include', sdk / 'um', sdk / 'shared', sdk / 'ucrt', source.parent]),
               '/sourceDependencies', str(deps), '/Fo' + str(obj), str(source)]
    env = os.environ.copy()
    for name in ('CL', '_CL_', 'INCLUDE', 'LIB'):
        env.pop(name, None)
    result = subprocess.run(command, cwd=out, env=env, capture_output=True, timeout=90)
    (event_dir / f'{source.stem}_modern.json').write_bytes(json.dumps(
        dict(command=command, return_code=result.returncode), indent=2).encode() + b'\n')
    if result.returncode or not obj.is_file():
        raise RuntimeError((result.stdout + result.stderr).decode(errors='replace'))
    dep_record = json.loads(deps.read_text(encoding='utf-8-sig'))['Data']
    assert Path(dep_record['Source']).resolve() == source
    return obj, command, dict(include_sha256={path: file_hash(Path(path)) for path in dep_record['Includes']})


def instruction_diagnostic(code, origin):
    insns = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, origin))
    assert sum(insn.size for insn in insns) == len(code), (origin, len(code))
    assert all(not insn.mnemonic.startswith('call') for insn in insns), 'unexpected external call'
    return dict(size=len(code), sha256=sha256(code), decoded_instructions=len(insns),
                branches=[[hex(insn.address - origin), insn.mnemonic, hex(int(insn.op_str, 0) - origin)]
                          for insn in insns if insn.mnemonic.startswith('j') and insn.op_str.startswith('0x')],
                returns=[hex(insn.address - origin) for insn in insns if insn.mnemonic == 'ret'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vc5-cache', type=Path)
    parser.add_argument('--oracle', type=Path, default=Path('D:/Prog/hercules_recon/work/discs/pc_install/HERCULES.EXE'))
    parser.add_argument('--out', type=Path, default=ROOT / 'work/pk17/fixtures/gte_raster')
    parser.add_argument('targets', choices=[*TARGETS, 'all'], nargs='*')
    args = parser.parse_args()
    selected = list(TARGETS) if not args.targets or 'all' in args.targets else args.targets
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'work'), out
    out.mkdir(parents=True, exist_ok=True)
    events_dir = out / 'compiler_events'
    events_dir.mkdir(exist_ok=True)
    os.environ['HERCULES_COMPILE_METRICS_DIR'] = str(events_dir)
    assert file_hash(args.oracle) == ORACLE_SHA
    inputs = [OLD_FIXTURE, ROOT / 'toolchains/manifest.json', ROOT / 'scripts/pe.py',
              ROOT / 'scripts/match.py', ROOT / 'scripts/coff.py', ROOT / 'scripts/differential.py']
    runtime = differential.verify_runtime(differential.ux, differential.UNICORN_DEPS)
    pins = {}
    modern_toolchain = differential.modern_toolchain(pins)
    image = PE(args.oracle)
    init_sections = [(image.image_base + section['virtual_address'],
                      image.read_rva(section['virtual_address'], section['raw_size']))
                     for section in image.sections if section['raw_size']]
    regions = [(image.image_base + section['virtual_address'], max(section['virtual_size'], section['raw_size']))
               for section in image.sections if section['characteristics'] & 0x80000000]
    regions.append((INPUT, BACKING_SIZE))
    old_fixture = json.loads(OLD_FIXTURE.read_bytes())
    for source in set(TARGETS[target][0] for target in selected):
        assert file_hash(ROOT / source) == old_fixture['source_hashes'][source], source
    cases = {target: [item['scenario'] for item in old_fixture['cases'] if item['rva'] == hex(int(target, 16))]
             for target in selected}
    if '0b320' in selected:
        cases['0b320'] = gte_cases()
    if '0c8f0' in selected:
        cases['0c8f0'] = [item['scenario'] for item in old_fixture['cases'] if item['rva'] == '0xc700']
    for target in set(selected) & {'0c700', '0c8f0', '0cab0'}:
        cases[target] += [dict(x=0, y=0, w=8, h=3, v=255, abr=1, pitch=320, texture='zero'),
                          dict(x=319, y=239, w=4, h=4, v=255, u=0, abr=3, pitch=400, texture='opaque')]
    report = dict(scope=__doc__, script_sha256=file_hash(Path(__file__)), oracle_sha256=ORACLE_SHA,
                  runtime=runtime, modern_toolchain=modern_toolchain, vc5_toolchain=match.verify_toolchain(match.DEFAULT_TOOLCHAIN),
                  inputs={path.relative_to(ROOT).as_posix(): file_hash(path) for path in inputs},
                  regions=[dict(address=hex(address), size=size) for address, size in regions],
                  methods=['Full writable PE sections and full synthetic backing, compared byte for byte before hashing.',
                           'No external calls in any body. Static decode and runtime control flow enforce this; ordered transcripts are empty.',
                           'Compare declared return, stack restoration, and nonvolatile registers. Stack scratch and store order are excluded.',
                           'Modern /GS- isolates source behavior from stack-cookie runtime support.'],
                  builds={}, functions={})
    last_source = None
    for target in selected:
        source_name, native_size = TARGETS[target]
        source = ROOT / source_name
        if source != last_source:
            vc5, vc5_command, vc5_inputs = vc5_object(source, target, None if args.vc5_cache is None else args.vc5_cache.resolve())
            modern, modern_command, modern_inputs = modern_object(source, out, events_dir)
            report['builds'][source_name] = dict(source_sha256=file_hash(source),
                                                vc5=dict(command=vc5_command, object_sha256=file_hash(vc5), **vc5_inputs),
                                                modern=dict(command=modern_command, object_sha256=file_hash(modern), **modern_inputs))
            last_source = source
        bodies = {mode: relocate(obj, target) for mode, obj in [('vc5', vc5), ('modern', modern)]}
        native_extent = image.read_rva(int(target, 16), native_size)
        diagnostics = {'native': instruction_diagnostic(native_extent, image.image_base + int(target, 16))}
        for mode, (body, bindings) in bodies.items():
            diagnostics[mode] = dict(**instruction_diagnostic(body, CODE), bindings=bindings)
        result = dict(id='exe.host_' + target, rva=hex(int(target, 16)), domain=DOMAINS[target],
                      source=source_name, diagnostics=diagnostics, cases=[])
        for case in cases[target]:
            native = execute(image, init_sections, regions, target, case)
            compared = dict(case=case, native=comparison(native, native, regions))
            for mode, (body, _) in bodies.items():
                compiled = execute(image, init_sections, regions, target, case, body)
                compared[mode] = comparison(native, compiled, regions)
            result['cases'].append(compared)
        result['passes'] = {mode: sum(row[mode]['equal'] for row in result['cases']) for mode in bodies}
        result['case_count'] = len(result['cases'])
        report['functions'][target] = result
        (out / 'gte_raster_receipt.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
        print(target, result['case_count'], result['passes'], flush=True)


if __name__ == '__main__':
    main()
