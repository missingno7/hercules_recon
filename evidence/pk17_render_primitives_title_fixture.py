"""Finite TITLE rendering comparisons in the pinned x86 interpreter."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import struct
import subprocess
import sys
import time

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / 'recovery.json').is_file())
OUT = ROOT / 'work/pk17/fixtures/title_renderer'
sys.path[:0] = [str(ROOT / 'scripts'), r'C:\tools\hercules\python']

from coff import COFF
from differential import (CODE, ENTRY_REGS, MODERN_CL, MODERN_SDK, NONVOLATILE,
                          REGISTERS, SP, STACK, STACK_SIZE, STOP, UNICORN_DEPS,
                          file_digest, modern_toolchain, verify_runtime)
from match import DEFAULT_TOOLCHAIN, compile_inputs, verify_toolchain
import pefile
import unicorn as ux


BASE = 0x10000000
ORACLE = ROOT / 'assets/pc/HERCULES/TITLE.DLL'
ORACLE_SHA = 'b17a37fb1bd5002c54cedb6dba1509bc1ca2d8483fa9724d8e4ade04fe79188b'
SOURCE = ROOT / 'src/title/u17cb0.cpp'
ABI = ROOT / 'port/compat/title_context.h'
EARLIER = ROOT / 'tests/title_render_differential.c'
BUILD = OUT / 'build'
BUILD_RECEIPT = BUILD / 'receipt.json'
INPUT = 0x61000000
INPUT_SIZE = 0x10000
BUFFER, OBJECT, SCRATCH = INPUT, INPUT + 0x1800, INPUT + 0x1C00
STREAM, POOL, PAIRS, UV = INPUT + 0x2000, INPUT + 0x2400, INPUT + 0x2800, INPUT + 0x2C00
STORAGE, CONTEXT, COPY = INPUT + 0x3000, INPUT + 0x3800, INPUT + 0x3C00
HANDLERS = 0x51000000
TARGETS = {
    0x17F50: (656, 'One, two, or three quads, signed stream offsets, flip flag, mixed cell continuation bits, bounded depths/indices and seeded scratch translation.'),
    0x181E0: (736, 'One, two, or three quads with depth override, selection save/restore, render transform state, colour return, signed depth offset, and mixed cell continuation.'),
    0x186E0: (704, 'One, two, or three direct quads, signed positions and stream offsets, flip flag, cell continuation and seeded colour return.'),
    0x18BF0: (912, 'Up to three polygon records in two bounded groups and 64 synthetic vertices. Includes depth bands, double depth, transforms, positive and negative clip responses, inline/table UV, busy exit, and bounded continuation copy.'),
}
DATA = {f'_g_{rva:x}': BASE + rva for rva in (
    0x260C0, 0x264F8, 0x260F0, 0x2CC04, 0x2DF40, 0x2DFA0, 0x2D340,
    0x2D328, 0x2CBEC, 0x2CBF4, 0x2ACF4, 0x2BB28, 0x2BB20)}
DATA['_g_engine_interface'] = BASE + 0x2BB40
# Argument descriptors identify fully initialized fields of stack structures.
SERVICES = {
    '_title_0c7d0': (0xC7D0, ('scalar',)),
    '_title_0c7f0': (0xC7F0, ('scalar',)),
    '_title_0c7e0': (0xC7E0, ('scalar',)),
    '_title_0c770': (0xC770, ('vertex', 'vertex', 'vertex')),
    '_title_0c7c0': (0xC7C0, ()),
    '_title_0c820': (0xC820, ('scalar',)),
    '_title_0c760': (0xC760, ('vertex',)),
    '_title_0c7b0': (0xC7B0, ()),
    '_title_0c810': (0xC810, ('scalar',)),
    '_title_01dd0': (0x1DD0, ('scalar', 'scalar')),
    '_title_196f0': (0x196F0, ('scalar', 'scalar')),
    '_title_0c790': (0xC790, ()),
    '_make_colour': (0x189A0, ('scalar',)),
    '_title_193e0': (0x193E0, ('scalar', 'scalar')),
    '_title_0c740': (0xC740, ('scalar', 'scalar', 'scalar')),
    '_title_0c7a0': (0xC7A0, ()),
    '_title_0c800': (0xC800, ('clip_output',)),
    '_title_0c830': (0xC830, ('scalar',)),
}


def dump(path, values):
    path.write_bytes((json.dumps(values, indent=2) + '\n').encode())


def compile_pair():
    BUILD.mkdir(parents=True, exist_ok=True)
    events = OUT / 'compiler_events'
    events.mkdir(exist_ok=True)
    tools = {'vc5': {'id': verify_toolchain(DEFAULT_TOOLCHAIN),
                    'manifest_sha256': file_digest(ROOT / 'toolchains/manifest.json')},
             'modern-msvc': modern_toolchain({})}
    entries = {}
    env = os.environ.copy()
    for key in ('CL', '_CL_', 'INCLUDE', 'LIB'):
        env.pop(key, None)
    for kind in tools:
        obj = BUILD / f'{kind}.obj'
        deps = obj.with_suffix('.deps.json')
        build_env = env.copy()
        if kind == 'vc5':
            compiler = DEFAULT_TOOLCHAIN / 'bin/cl.exe'
            flags = ['/nologo', '/c', '/Gy', '/O2']
            build_env['PATH'] = str(DEFAULT_TOOLCHAIN / 'bin') + os.pathsep + env.get('PATH', '')
            build_env['INCLUDE'] = str(DEFAULT_TOOLCHAIN / 'include')
            build_env['LIB'] = str(DEFAULT_TOOLCHAIN / 'lib')
            pins = compile_inputs(SOURCE, ['/O2'], DEFAULT_TOOLCHAIN)
        else:
            vc = MODERN_CL.parents[3]
            compiler = MODERN_CL
            flags = ['/nologo', '/c', '/O2', '/Gy', '/GS-', '/Ob0', '/TP', '/std:c++17', '/FI' + str(ABI)]
            flags.extend('/I' + str(directory) for directory in (
                vc / 'include', vc / 'atlmfc/include', MODERN_SDK / 'um',
                MODERN_SDK / 'shared', MODERN_SDK / 'ucrt', SOURCE.parent))
            flags += ['/sourceDependencies', str(deps)]
            pins = {SOURCE: file_digest(SOURCE), ABI: file_digest(ABI)}
        command = [str(compiler), *flags, '/Fo' + str(obj), str(SOURCE)]
        result = subprocess.run(command, cwd=BUILD, env=build_env, capture_output=True, timeout=90)
        event = dict(source=SOURCE.relative_to(ROOT).as_posix(), source_sha256=pins[SOURCE],
                     command=command, returncode=result.returncode, kind=kind)
        dump(events / f'{time.time_ns()}.json', event)
        if result.returncode or not obj.is_file():
            raise RuntimeError((result.stdout + result.stderr).decode(errors='replace'))
        if kind == 'modern-msvc':
            dependencies = json.loads(deps.read_text(encoding='utf-8-sig'))['Data']
            assert Path(dependencies['Source']).resolve() == SOURCE
            pins.update((Path(name), file_digest(Path(name))) for name in dependencies['Includes'])
        assert all(file_digest(path) == digest for path, digest in pins.items())
        entries[kind] = dict(event, object=str(obj), object_sha256=file_digest(obj),
                             inputs={str(path): digest for path, digest in pins.items()})
    receipt = dict(toolchains=tools, entries=entries, compiler_calls=2)
    dump(BUILD_RECEIPT, receipt)
    return receipt


def load_build():
    build = json.loads(BUILD_RECEIPT.read_bytes())
    assert build['toolchains']['vc5']['id'] == verify_toolchain(DEFAULT_TOOLCHAIN)
    assert build['toolchains']['modern-msvc'] == modern_toolchain({})
    for entry in build['entries'].values():
        assert file_digest(Path(entry['object'])) == entry['object_sha256']
        assert all(file_digest(Path(path)) == digest for path, digest in entry['inputs'].items())
    return build


def pack32(value):
    return struct.pack('<I', value & 0xFFFFFFFF)


def read32(machine, address):
    return struct.unpack('<I', machine.mem_read(address, 4))[0]


def put32(machine, address, value):
    machine.mem_write(address, pack32(value))


def put16(machine, address, value):
    machine.mem_write(address, struct.pack('<H', value & 0xFFFF))


def map_size(size):
    return (size + 0xFFF) & ~0xFFF


def observation_sha(observation):
    data = json.dumps(observation, sort_keys=True, separators=(',', ':')).encode()
    return sha256(data).hexdigest()


def relocate(obj, symbol):
    section = obj.function(symbol)
    code = bytearray(section['data'])
    destinations = {**DATA, **{name: BASE + rva for name, (rva, _) in SERVICES.items()}}
    for reloc in section['relocations']:
        position, name = reloc['offset'], reloc['symbol']
        try:
            address = destinations[name]
        except KeyError as error:
            raise ValueError(f'No TITLE fixture binding for {name}') from error
        if reloc['type'] == 20:
            address -= CODE + position + 4
        else:
            assert reloc['type'] == 6, reloc
        code[position:position + 4] = pack32(address + struct.unpack_from('<I', code, position)[0])
    return bytes(code), section['relocations']


def emit_cases():
    for count in (1, 2, 3):
        for variant in range(16):
            flags = variant & 3
            if variant & 1:
                flags |= 0x10
            if variant & 2:
                flags |= 0x2000
            if variant & 4:
                flags |= 0x10000
            if variant & 8:
                flags |= 0x40000
            yield dict(count=count, flags=flags, render_mode=variant >> 2 & 1,
                       seed=0x6C8E9CF5 ^ (count * 37 + variant))


def mesh_cases():
    for variant in range(24):
        yield dict(seed=0x9E3779B9 ^ variant, busy=variant in (4, 15),
                   transform=variant in (1, 4, 17), depth=(-31, 1, 128, 0x4FF)[variant % 4],
                   double_z=variant % 2, alternate_uv=variant // 2 % 2,
                   polygon_mode=(0, 9, 12, 0x40)[variant // 4 % 4],
                   ignore_skip=variant in (10, 11), clips=-1 if variant == 13 else (0, 30, -1)[variant % 3],
                   second_clip=0 if variant % 2 else -7, groups=2 if variant >= 20 else 1,
                   polygons=1 + variant % 3, handler=variant % 8, table_offset=variant % 5 - 2)


def seed_common(machine, rng):
    for address, count in [(BUFFER, 0x1478), (OBJECT, 0x134), (SCRATCH, 0x134),
                           (STREAM, 128), (POOL, 40 * 12), (PAIRS, 256), (UV, 128),
                           (STORAGE, 0x218), (CONTEXT, 0x100), (COPY, 128)]:
        machine.mem_write(address, rng.randbytes(count))
    for rva, address in [(0x2CC04, BUFFER), (0x2DF40, POOL), (0x2DFA0, SCRATCH),
                         (0x2CBEC, PAIRS), (0x2CBF4, UV), (0x2BB20, COPY)]:
        put32(machine, BASE + rva, address)
    # 256 typed cell records: all four continuation words remain in this prefix.
    cells = bytearray()
    for row in range(256):
        mask, page = rng.randrange(65536), rng.randrange(65536)
        next_words = [((row + 1 + salt * 31) & 255) * 16 + (row * 7 + salt) % 16
                      for salt in range(4)]
        cells.extend(struct.pack('<6H', mask, page, *next_words))
    machine.mem_write(BASE + 0x2D340, bytes(cells))


def prepare(machine, rva, case):
    rng = random.Random(case['seed'])
    seed_common(machine, rng)
    if rva != 0x18BF0:
        for offset, value in [(0x10, rng.randrange(0, 32)), (0x3E, rng.randrange(32, 63)),
                              (0x46, rng.randrange(4096)), (0x1E, rng.randrange(256)),
                              (0x4A, rng.randrange(65536))]:
            put16(machine, OBJECT + offset, value)
        put32(machine, OBJECT + 0x54, case['flags'])
        put32(machine, BASE + 0x2D328, case['render_mode'])
        # A nonnegative h and bounded y keep signed shifts defined in these seeds.
        put16(machine, OBJECT + 0x0C, rng.randrange(0, 1200))
        put16(machine, OBJECT + 0x0E, rng.randrange(1024, 2048))
        stream = bytearray(rng.randbytes(128))
        for index in range(case['count']):
            stream[2 + 4 * index] = (stream[2 + 4 * index] & 127) | (128 if (index + case['seed']) & 1 else 0)
            stream[3 + 4 * index] &= 127
        stream[2 + 4 * case['count']] = 0
        machine.mem_write(STREAM, bytes(stream))
        return [STREAM, OBJECT, case['count']]

    put16(machine, OBJECT + 0x10, case['depth'])
    machine.mem_write(OBJECT + 0x23, bytes([case['handler']]))
    put32(machine, OBJECT + 0x54, 0x40 if case['double_z'] else 0)
    put32(machine, BASE + 0x2BB44, CONTEXT)
    put32(machine, BASE + 0x2BB50, STORAGE)
    put32(machine, CONTEXT + 0x40, int(case['busy']))
    put32(machine, BASE + 0x2ACF4, int(case['ignore_skip']))
    put32(machine, BASE + 0x2BB28, COPY + 4)
    put32(machine, BASE + 0x2CBEC, PAIRS + 32)
    for index in range(8):
        put32(machine, BASE + 0x260F0 + 4 * index, HANDLERS + 16 * index)
    for index in range(64):
        put32(machine, STORAGE + 0x18 + 8 * index, rng.getrandbits(32))
        put32(machine, STORAGE + 0x1C + 8 * index, rng.randrange(-128, 0x5000))
    skip = case['seed'] & 1
    put32(machine, STREAM, skip << 16 | case['table_offset'] & 0xFFFF)
    put32(machine, STREAM + 4, 0x258 if case['transform'] else 0)
    stream_cursor = STREAM + 10 + skip * 8
    pair_cursor = PAIRS + 32 + 4 * case['table_offset']
    for group in range(case['groups']):
        count = (case['seed'] + group) % 3
        put16(machine, stream_cursor, count)
        stream_cursor += 4 + count * 4
        more = 0x101 if group + 1 < case['groups'] else 0
        put32(machine, pair_cursor, more << 16 | case['polygons'])
        pair_cursor += 4
        for index in range(case['polygons']):
            key = rng.getrandbits(24) | case['polygon_mode'] << 24
            uv = (0x80000000 | rng.randrange(65536)) if case['alternate_uv'] else 4 * index
            put32(machine, pair_cursor, key)
            put32(machine, pair_cursor + 4, uv)
            pair_cursor += 8
        if more:
            machine.mem_write(pair_cursor, bytes([13, 0xB7, 0xB7, 0xB7]))
            pair_cursor += 4
    return [OBJECT, STREAM, 0x52AB6714 ^ case['seed']]


class Image:
    def __init__(self):
        if not ORACLE.is_file():
            candidate = Path('D:/Prog/hercules_recon/assets/pc/HERCULES/TITLE.DLL')
        else:
            candidate = ORACLE
        assert file_digest(candidate) == ORACLE_SHA
        module = pefile.PE(str(candidate))
        assert module.OPTIONAL_HEADER.ImageBase == BASE
        self.size = map_size(module.OPTIONAL_HEADER.SizeOfImage)
        self.data = module.get_memory_mapped_image()
        self.writable = [(BASE + section.VirtualAddress,
                          max(section.Misc_VirtualSize, section.SizeOfRawData))
                         for section in module.sections if section.Characteristics & 0x80000000]
        self.writable.append((INPUT, INPUT_SIZE))


def run(image, rva, case, contribution=None):
    machine = ux.Uc(ux.UC_ARCH_X86, ux.UC_MODE_32)
    machine.mem_map(BASE, image.size)
    machine.mem_write(BASE, image.data)
    machine.mem_map(INPUT, INPUT_SIZE)
    machine.mem_map(STACK, STACK_SIZE)
    machine.mem_map(HANDLERS, 0x1000)
    entry, extent = BASE + rva, TARGETS[rva][0]
    if contribution is not None:
        entry, extent = CODE, len(contribution)
        machine.mem_map(CODE, map_size(extent))
        machine.mem_write(CODE, contribution)
    args = prepare(machine, rva, case)
    machine.mem_write(SP - 0x1000, bytes([0xA7]) * 0x1100)
    machine.mem_write(SP, pack32(STOP) + b''.join(pack32(value) for value in args))
    for name, value in {**ENTRY_REGS, 'esp': SP}.items():
        machine.reg_write(REGISTERS[name], value)
    services = {BASE + address: (name, roles) for name, (address, roles) in SERVICES.items()}
    services.update((HANDLERS + 16 * index, (f'handler_{index}', ('scalar', 'scalar', 'scalar')))
                    for index in range(8))
    calls = []
    instructions = 0
    clips_taken = 0

    def snapshot():
        return [sha256(machine.mem_read(address, length)).hexdigest() for address, length in image.writable]

    def check_write(_machine, _access, address, width, _value, _unused):
        if SP - 0x1000 <= address and address + width <= SP + 4 + 4 * len(args):
            return
        if any(base <= address and address + width <= base + length for base, length in image.writable):
            return
        raise ValueError(f'Write outside declared region at {address:#x} ({width} bytes)')

    def on_code(_machine, address, _width, _unused):
        nonlocal instructions, clips_taken
        instructions += 1
        if entry <= address < entry + extent:
            return
        if address == STOP:
            machine.emu_stop()
            return
        if address not in services:
            raise ValueError(f'Unexpected code outside selected extent at {address:#x}')
        name, roles = services[address]
        sp = machine.reg_read(REGISTERS['esp'])
        values = []
        stack_output = None
        for index, role in enumerate(roles):
            arg = read32(machine, sp + 4 + index * 4)
            if role == 'vertex':
                assert SP - 0x1000 <= arg and arg + 6 <= SP
                values.append(dict(xyz=struct.unpack('<3h', machine.mem_read(arg, 6))))
            elif role == 'clip_output':
                assert SP - 0x1000 <= arg and arg + 4 <= SP
                stack_output = arg
                values.append(dict(stack_output='i32'))
            else:
                values.append(arg)
        result = 0x2E00AB79 ^ (case['seed'] & 0xFFFF) if name == '_make_colour' else 0x76543210
        event = dict(target=name, address=hex(address), args=values, return_value=result,
                     writable_sha256=snapshot())
        if stack_output is not None:
            clip = case['clips'] if clips_taken % 2 == 0 else case['second_clip']
            put32(machine, stack_output, clip)
            clips_taken += 1
            event['stack_output'] = clip
        calls.append(event)
        machine.reg_write(REGISTERS['eax'], result)
        machine.reg_write(REGISTERS['ecx'], 0xCCCCCCCC)
        machine.reg_write(REGISTERS['edx'], 0xDDDDDDDD)
        machine.reg_write(REGISTERS['esp'], sp + 4)
        machine.reg_write(REGISTERS['eip'], read32(machine, sp))

    machine.hook_add(ux.UC_HOOK_CODE, on_code)
    machine.hook_add(ux.UC_HOOK_MEM_WRITE, check_write)
    try:
        machine.emu_start(entry, STOP, count=50000)
    except ux.UcError as error:
        raise RuntimeError(f'{error} at EIP {machine.reg_read(REGISTERS["eip"]):#x}') from error
    assert machine.reg_read(REGISTERS['eip']) == STOP, 'instruction cap'
    assert machine.reg_read(REGISTERS['esp']) == SP + 4, 'stack unbalanced'
    assert all(machine.reg_read(REGISTERS[name]) == value for name, value in NONVOLATILE.items())
    final = dict(calls=calls, writable_sha256=snapshot(), pool_cursor=read32(machine, BASE + 0x2DF40))
    if rva == 0x18BF0:
        final['result'] = machine.reg_read(REGISTERS['eax'])
    return final, instructions, machine


def first_difference(image, native, source):
    for address, length in image.writable:
        original = native.mem_read(address, length)
        compared = source.mem_read(address, length)
        if original != compared:
            for index, (left, right) in enumerate(zip(original, compared)):
                if left != right:
                    return dict(address=hex(address + index), native=left, source=right)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--rva', type=lambda text: int(text, 16), action='append')
    args = parser.parse_args()
    runtime = verify_runtime(ux, UNICORN_DEPS)
    image = Image()
    build = compile_pair() if args.build else load_build()
    objects = {kind: COFF(x['object']) for kind, x in build['entries'].items()}
    receipts = {}
    for rva in args.rva or TARGETS:
        symbol = f'_title_{rva:x}'
        name = f'title.{symbol[1:]}'
        extent, domain = TARGETS[rva]
        contributions, bindings = {}, {}
        for kind, obj in objects.items():
            raw, relocations = relocate(obj, symbol)
            contributions[kind] = raw
            bindings[kind] = dict(size=len(raw), relocations=relocations, relocated_sha256=sha256(raw).hexdigest())
        cases = []
        for scenario in mesh_cases() if rva == 0x18BF0 else emit_cases():
            item = dict(scenario=scenario, compilers={})
            try:
                native, count, original = run(image, rva, scenario)
            except Exception as error:
                item['native_error'] = str(error)
                cases.append(item)
                continue
            item.update(native=native, native_instruction_count=count, native_observation_sha256=observation_sha(native))
            for kind, code in contributions.items():
                try:
                    candidate, count, machine = run(image, rva, scenario, code)
                    observation = dict(equal=candidate == native, instruction_count=count,
                                       observation_sha256=observation_sha(candidate))
                    if not observation['equal']:
                        observation.update(observed=candidate,
                                           first_final_difference=first_difference(image, original, machine))
                except Exception as error:
                    observation = dict(equal=False, harness_error=str(error))
                item['compilers'][kind] = observation
            cases.append(item)
        all_equal = all(len(x['compilers']) == len(objects) and all(y['equal'] for y in x['compilers'].values())
                        for x in cases)
        receipts[name] = dict(rva=hex(rva), native_size=extent, domain=domain, case_count=len(cases),
                              native_sha256=sha256(image.data[rva:rva + extent]).hexdigest(),
                              all_equal=all_equal, bindings=bindings, cases=cases)
        print(f'{name}: {len(cases)} cases, all_equal={all_equal}', flush=True)
    dump(OUT / 'title_fixture.json', dict(
        oracle_sha256=ORACLE_SHA, state_layout_source=EARLIER.relative_to(ROOT).as_posix(),
        state_layout_sha256=file_digest(EARLIER), script_sha256=file_digest(Path(__file__)), runtime=runtime,
        build=build, observable_memory=[dict(address=hex(address), bytes=length) for address, length in image.writable],
        limits=[
            'Only requested entry instructions are interpreted. All called routines and dispatch-table targets are modeled with explicit hooks.',
            'Stack pointer arguments are compared by their initialized coordinates or typed output role, excluding frame locations and uninitialized padding.',
            'The full writable module sections and synthetic memory are compared at entry to each hook and after the function returns. Ordered intra-function stores are unobserved.',
            'Modern /Ob0 preserves source call boundaries and /GS- avoids the compiler security-cookie runtime in this fixture.',
        ], entries=receipts))
    return 0 if all(row['all_equal'] for row in receipts.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
