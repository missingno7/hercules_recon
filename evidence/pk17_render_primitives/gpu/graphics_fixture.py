"""Compare isolated PE32 rendering routines with two compiled COFF contributions.

Unicorn interprets only the selected entry. Every game call crosses a recording
hook with a seeded return. Native and source share the same data coordinates.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from build import OUT, ROOT, SOURCES, dump, file_digest, load_pair
from coff import COFF
from differential import (CODE, ENTRY_REGS, NONVOLATILE, REGISTERS, SP, STACK,
                          STACK_SIZE, STOP, UNICORN_DEPS, verify_runtime)
from oracle_common import EXPECTED_EXE_SHA256
import pefile
import unicorn as ux


ORACLE = Path('D:/Prog/hercules_recon/work/discs/pc_install/HERCULES.EXE')
EARLIER = ROOT / 'evidence/campaign_s_u9_differential.json'
BASE = 0x400000
INPUT, INPUT_SIZE = 0x61000000, 0x10000
CONSTANTS = CODE + 0x10000
MEMCPY = CODE + 0x20000
VRAM, VRAM_PREFIX = 0x96E6E0, 0x120000
SHADE, TABLES = 0x91C488, 0x92C490
TARGETS = {
    0xA3F0: ('exe.host_0a3f0', '_host_0a3f0', 144, 16),
    0xA640: ('exe.host_0a640', '_host_0a640', 208, 16),
    0xA710: ('exe.host_0a710', '_host_0a710', 480, 0),
    0xA8F0: ('exe.host_0a8f0', '_host_0a8f0', 784, 32),
    0xAC60: ('exe.host_0ac60', '_host_0ac60', 1680, 0),
    0x71A0: ('exe.graphics_tables_initialize_71a0', '_graphics_native_071a0', 256, 0),
}
# Widths are the callee's declared x86 argument slots. Narrow arguments occupy
# 32-bit stack slots but only the declared low bits form the caller's value.
SERVICES = {
    '_host_zero_callback': (0xA340, ()),
    '_host_invoke_callback_zero': (0xBD80, ()),
    '_host_0a710': (0xA710, (32, 32)),
    '_host_0a8f0': (0xA8F0, (32, 32, 32)),
    '_graphics_native_06ee0': (0x6EE0, (8, 8, 8)),
    '_graphics_native_06ff0': (0x6FF0, ()),
    '_host_070c0': (0x70C0, (8,)),
    '_graphics_native_07140': (0x7140, ()),
    '_graphics_native_06620': (0x6620, ()),
    '_host_0e680': (0xE680, ()),
    '_host_0d420': (0xD420, ()),
    '_host_0c8f0': (0xC8F0, ()),
    '_host_0cab0': (0xCAB0, ()),
    '_graphics_native_06780': (0x6780, (16, 8, 8, 8)),
    '_graphics_native_069a0': (0x69A0, (8,)),
}
DATA = {
    '_g_host_vram': VRAM,
    '_g_host_engine_call_flag_7a01fc': 0xBA01FC,
    '_g_exe_96e698': 0x96E698,
    '_g_exe_96e699': 0x96E699,
    '_g_exe_96e69a': 0x96E69A,
    '_g_exe_96e69b': 0x96E69B,
    '_g_raster_clip_x0': 0xA909B0,
    '_g_raster_clip_y0': 0xA909B4,
    '_g_raster_clip_x1': 0x43A488,
    '_g_raster_clip_y1': 0x43A48C,
    '_g_raster_x': 0xA909B8,
    '_g_raster_y': 0xA909C8,
    '_g_raster_u': 0xA909D8,
    '_g_raster_v': 0xA909E8,
    '_g_raster_count': 0xA909F8,
    '_g_raster_texture': 0xA909FC,
    '_g_raster_color': 0xA90A00,
    '_g_raster_clut': 0xA90A04,
    '_g_raster_w': 0xA90A0C,
    '_g_raster_h': 0xA90A10,
    '_g_tpage_abr': 0xA8E6F8,
    '_g_tpage_direct': 0xA8E6FC,
    '_g_tpage_page': 0xA8E6F4,
    '_g_host_graphics_shade_51c488': SHADE,
    '_g_host_graphics_tables_52c490': TABLES,
}
DOMAINS = {
    0xA3F0: 'Four signed 32-bit texture-page inputs. Modes test one and two callback evaluations, with varying callback values. Coordinates include both Y mode bits and X truncation boundaries.',
    0xA640: 'Fifteen prior texture upload command seeds with a synthetic pixel prefix. Observe the complete eight-byte local rectangle passed to the hooked upload, both mode-callback decisions, and low 16 bits of EAX.',
    0xA710: 'Signed i16 x/y/w/h rectangle, nonnegative coordinates and widths, up to 33 words per row and four rows. Include low/high banks, empty rows, and same-page and cross-page copies. Distinct 1,536-byte upload prefix and seeded VRAM prefix.',
    0xA8F0: 'Signed i16 source rectangle and signed i32 destination x/y. Same synthetic VRAM prefix with nonoverlapping same-page copies, crossing either page, wrapped high bank rows, empty rows, and forward aliasing confined to explicit byte-copy path. Compare EAX.',
    0xAC60: 'Forty prior packet scenarios plus explicit setup and blank-mode seeds. Null-terminated list of 64-byte packet prefixes, with optional adjacent order-table cells. Opcode, suppression, packet mutation and draw/device callbacks are only observed at boundaries.',
    0x71A0: 'Two byte seeds over the complete 65,536-byte shade and 270,144-byte shared table/window backing. Compare all 257 palette/refresh calls and full writable PE memory. Palette and refresh are seeded leaf hooks.',
}


def pack32(value):
    return struct.pack('<I', value & 0xFFFFFFFF)


def read32(machine, address):
    return struct.unpack('<I', machine.mem_read(address, 4))[0]


def put32(machine, address, value):
    machine.mem_write(address, pack32(value))


def map_size(size):
    return (size + 0xFFF) & ~0xFFF


def observation_digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def relocate(obj, symbol):
    section = obj.function(symbol)
    code = bytearray(section['data'])
    destinations = {**DATA, '_memcpy': MEMCPY,
                    **{name: BASE + rva for name, (rva, _) in SERVICES.items()}}
    constants = bytearray()
    for reloc in section['relocations']:
        name = reloc['symbol']
        if name not in destinations:
            constant, = (s for s in obj.symbols.values() if s['name'] == name and s['section'] > 0)
            part = obj.sections[constant['section'] - 1]
            assert part['flags'] & 0xE0000000 == 0x40000000 and not part['relocations'], name
            while len(constants) & 15:
                constants.append(0)
            destinations[name] = CONSTANTS + len(constants) + constant['value']
            constants.extend(part['data'])
        offset, kind = reloc['offset'], reloc['type']
        value = destinations[name] + struct.unpack_from('<I', code, offset)[0]
        if kind == 20:
            value -= CODE + offset + 4
        else:
            assert kind == 6, reloc
        code[offset:offset + 4] = pack32(value)
    return bytes(code), bytes(constants)


def cases():
    earlier = json.loads(EARLIER.read_bytes())['cases']
    returns = [[0, 0], [1], [2, 2], [0, 2], [3, 1]]
    for args in ([0, 0, 0, 0], [2, 3, 0x3FF, 0x100], [3, 0, 0x40, 0x200],
                 [-1, -1, -65, -1], [4, -7, 0x7FFFFFFF, 0x80000000]):
        for values in returns:
            yield 0xA3F0, dict(args=args, returns=values)
    for prior in earlier:
        if int(prior['rva'], 16) == 0xA640:
            yield 0xA640, prior['scenario']
    rectangles = [(5, 0, 4, 1), (12, 0xFF, 17, 3), (126, 0xFF, 5, 3),
                  (127, 0x100, 1, 2), (128, 0x100, 17, 2), (254, 0x101, 33, 2),
                  (31, 0x200, 8, 4), (121, 0x2FE, 11, 4), (960, 0x3FF, 33, 3),
                  (127, 0, 0, 2), (128, 0x200, 0, 2), (1, 0, 12, 0)]
    for index, rect in enumerate(rectangles):
        yield 0xA710, dict(rect=rect, seed=index + 1)
    moves = [((3, 1, 8, 2), (41, 101)), ((11, 0xFF, 17, 3), (42, 0x120)),
             ((126, 0xFF, 5, 3), (11, 0x120)), ((11, 0x10, 5, 3), (126, 0x101)),
             ((123, 0x20, 33, 2), (251, 0x40)), ((128, 0x201, 4, 2), (7, 0x2FE)),
             ((124, 0x3FF, 9, 3), (252, 0x280)), ((960, 0x201, 33, 3), (1, 0x1FE)),
             ((123, 0x10, 33, 1), (125, 0x10)), ((124, 0x210, 8, 1), (123, 0x210)),
             ((127, 0, 0, 2), (9, 3)), ((11, 0x200, 8, 0), (7, 0x2FE))]
    for index, (rect, destination) in enumerate(moves):
        yield 0xA8F0, dict(rect=rect, destination=destination, seed=index + 1)
    for prior in earlier:
        if int(prior['rva'], 16) == 0xAC60:
            yield 0xAC60, prior['scenario']
    for suppress in [0, 1]:
        for clear_enable in [0, 1]:
            words = bytearray(64)
            words[7] = 0xF3
            struct.pack_into('<hhhh', words, 4, -5, 0x1FA, 0x145, -3)
            words[7] = 0xF3
            yield 0xAC60, dict(packets=[words.hex()], suppress=suppress, clear_enable=clear_enable)
    for seed in [0x5C, 0xA3]:
        yield 0x71A0, dict(seed=seed)


def byte_pattern(seed, size):
    """Use different values across pages as well as within a row."""
    return b''.join(bytes(((column * 13 + row * 11 + (row >> 8) * 17 + seed) & 255)
                          for column in range(256)) for row in range((size + 255) // 256))[:size]


def setup_inputs(machine, rva, scenario):
    if rva == 0xA3F0:
        return scenario['args']
    if rva == 0xA640:
        machine.mem_write(INPUT, bytes(range(64)))
        return [INPUT, *scenario['args']]
    if rva in (0xA710, 0xA8F0):
        seed = scenario['seed']
        machine.mem_write(INPUT, struct.pack('<4h', *scenario['rect']))
        machine.mem_write(INPUT + 0x100, byte_pattern(seed, 1536))
        machine.mem_write(VRAM, byte_pattern(seed + 83, VRAM_PREFIX))
        return [INPUT, INPUT + 0x100] if rva == 0xA710 else [INPUT, *scenario['destination']]
    if rva == 0xAC60:
        machine.mem_write(0xA9091C, bytes([0xA7]) * 0xF8)
        machine.mem_write(0xBA01FC, bytes([scenario.get('suppress', 0)]))
        machine.mem_write(0x96E698, bytes([scenario.get('clear_enable', 1), 17, 61, 239]))
        for address, value in [(0xA8E6F4, 3), (0xA8E6F8, 2), (0xA8E6FC, 0)]:
            put32(machine, address, value)
        packets, first = scenario['packets'], INPUT + 0x100
        put32(machine, INPUT, (INPUT + 4 if scenario.get('adjacent') else first) if packets else 0)
        put32(machine, INPUT + 4, first)
        for index, packet in enumerate(packets):
            raw = bytearray.fromhex(packet)
            raw[:4] = pack32(first + (index + 1) * 0x80 if index + 1 < len(packets) else 0)
            machine.mem_write(first + index * 0x80, bytes(raw))
        return [INPUT]
    assert rva == 0x71A0
    seed = scenario['seed']
    machine.mem_write(SHADE, bytes([seed]) * 0x10000)
    machine.mem_write(TABLES, bytes([seed ^ 255]) * 0x41F40)
    machine.mem_write(TABLES - 8, bytes([0xD7]) * 8)
    return []


class Image:
    def __init__(self):
        assert file_digest(ORACLE) == EXPECTED_EXE_SHA256
        pe = pefile.PE(str(ORACLE))
        assert pe.OPTIONAL_HEADER.ImageBase == BASE
        self.size = map_size(pe.OPTIONAL_HEADER.SizeOfImage)
        self.data = pe.get_memory_mapped_image()
        self.writable = [(BASE + section.VirtualAddress,
                          max(section.Misc_VirtualSize, section.SizeOfRawData))
                         for section in pe.sections if section.Characteristics & 0x80000000]
        self.writable.append((INPUT, INPUT_SIZE))

    def bytes_at(self, rva, size):
        return self.data[rva:rva + size]


def run(image, rva, scenario, contribution=None):
    _, _, extent, return_width = TARGETS[rva]
    machine = ux.Uc(ux.UC_ARCH_X86, ux.UC_MODE_32)
    machine.mem_map(BASE, image.size)
    machine.mem_write(BASE, image.data)
    machine.mem_map(INPUT, INPUT_SIZE)
    machine.mem_map(STACK, STACK_SIZE)
    entry = BASE + rva
    if contribution is not None:
        code, constants = contribution
        entry, extent = CODE, len(code)
        machine.mem_map(CODE, map_size(extent))
        machine.mem_write(CODE, code)
        if constants:
            machine.mem_map(CONSTANTS, map_size(len(constants)))
            machine.mem_write(CONSTANTS, constants)
        machine.mem_map(MEMCPY, 0x1000)
    args = setup_inputs(machine, rva, scenario)
    machine.mem_write(SP - 0x1000, bytes([0xA7]) * 0x1100)
    machine.mem_write(SP, pack32(STOP) + b''.join(pack32(value) for value in args))
    for name, value in {**ENTRY_REGS, 'esp': SP}.items():
        machine.reg_write(REGISTERS[name], value)
    services = {BASE + address: (name, widths) for name, (address, widths) in SERVICES.items()}
    events, instructions, helpers = [], 0, []
    dirty, hashes = set(range(len(image.writable))), [None] * len(image.writable)
    callback_returns = iter(scenario.get('returns', ()))

    def observe():
        for index in dirty:
            address, length = image.writable[index]
            hashes[index] = sha256(machine.mem_read(address, length)).hexdigest()
        dirty.clear()
        return hashes.copy()

    def allow_write(address, width):
        if SP - 0x1000 <= address and address + width <= SP + 4 + 4 * len(args):
            return
        for index, (base, length) in enumerate(image.writable):
            if base <= address and address + width <= base + length:
                dirty.add(index)
                return
        raise ValueError(f'Write outside declared region at {address:#x} ({width} bytes)')

    def on_write(_machine, _access, address, width, _value, _unused):
        allow_write(address, width)

    def return_from_call(sp, value):
        machine.reg_write(REGISTERS['eax'], value)
        machine.reg_write(REGISTERS['ecx'], 0xCCCCCCCC)
        machine.reg_write(REGISTERS['edx'], 0xDDDDDDDD)
        machine.reg_write(REGISTERS['esp'], sp + 4)
        machine.reg_write(REGISTERS['eip'], read32(machine, sp))

    def on_code(_machine, address, _width, _unused):
        nonlocal instructions
        instructions += 1
        if entry <= address < entry + extent:
            return
        if address == STOP:
            machine.emu_stop()
            return
        sp = machine.reg_read(REGISTERS['esp'])
        if address == MEMCPY and contribution is not None:
            # Modern lowering of memcpy. Native and VC5 inline this operation.
            dest, src, count = [read32(machine, sp + 4 + i * 4) for i in range(3)]
            before = observation_digest(observe())
            if count:
                assert 0 < count <= 66 and (dest + count <= src or src + count <= dest)
                allow_write(dest, count)
                machine.mem_write(dest, bytes(machine.mem_read(src, count)))
            after = observation_digest(observe())
            helpers.append(dict(target='_memcpy', args=[dest, src, count], result=dest,
                                writable_sha256=before, writable_sha256_after=after))
            return_from_call(sp, dest)
            return
        if address not in services:
            raise ValueError(f'Unexpected code outside selected extent at {address:#x}')
        name, widths = services[address]
        values = [read32(machine, sp + 4 + 4 * i) & ((1 << width) - 1)
                  for i, width in enumerate(widths)]
        if name == '_host_0a710':
            assert SP - 0x1000 <= values[0] and values[0] + 8 <= SP
            values[0] = {'stack_rect_bytes': bytes(machine.mem_read(values[0], 8)).hex()}
        value = next(callback_returns) if name == '_host_zero_callback' else 0x76543210
        events.append(dict(target_rva=hex(address - BASE), target=name, args=values,
                           result=value, writable_sha256=observe()))
        return_from_call(sp, value)

    machine.hook_add(ux.UC_HOOK_CODE, on_code)
    machine.hook_add(ux.UC_HOOK_MEM_WRITE, on_write)
    try:
        machine.emu_start(entry, STOP, count=10_000_000)
    except ux.UcError as error:
        raise RuntimeError(f'{error} at EIP {machine.reg_read(REGISTERS["eip"]):#x}') from error
    assert machine.reg_read(REGISTERS['eip']) == STOP, 'instruction cap'
    assert machine.reg_read(REGISTERS['esp']) == SP + 4, 'stack unbalanced'
    assert all(machine.reg_read(REGISTERS[name]) == value for name, value in NONVOLATILE.items())
    final = dict(events=events, writable_sha256=observe())
    if return_width:
        final['result'] = machine.reg_read(REGISTERS['eax']) & ((1 << return_width) - 1)
    return final, instructions, helpers, machine


def discrepancy(image, left, right):
    for address, length in image.writable:
        a = left.mem_read(address, length)
        b = right.mem_read(address, length)
        if a != b:
            for index, (native, source) in enumerate(zip(a, b)):
                if native != source:
                    return dict(address=hex(address + index), native=native, source=source)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('unit', choices=SOURCES)
    parser.add_argument('--rva', type=lambda text: int(text, 16), action='append')
    args = parser.parse_args()
    selected = args.rva or ([0x71A0] if args.unit == 'tables' else list(TARGETS)[:-1])
    runtime = verify_runtime(ux, UNICORN_DEPS)
    image = Image()
    build = load_pair(args.unit)
    objects = {kind: COFF(x['object']) for kind, x in build['entries'].items()}
    receipts = {}
    # Keep one function's cases together. No nested target code executes.
    for rva in selected:
        name, symbol, size, _ = TARGETS[rva]
        results, bindings = [], {}
        for kind, obj in objects.items():
            section = obj.function(symbol)
            bindings[kind] = dict(
                object_sha256=build['entries'][kind]['object_sha256'],
                source_sha256=build['entries'][kind]['source_sha256'],
                contributions_sha256=sha256(section['data']).hexdigest(),
                size=section['size'], relocations=section['relocations'])
        relocated = {kind: relocate(obj, symbol) for kind, obj in objects.items()}
        for case_rva, scenario in cases():
            if case_rva != rva:
                continue
            receipt = dict(scenario=scenario, compilers={})
            try:
                native, count, _, original = run(image, rva, scenario)
            except Exception as error:
                receipt['native_error'] = str(error)
                results.append(receipt)
                continue
            receipt.update(native=native, native_instruction_count=count,
                           native_observation_sha256=observation_digest(native))
            for kind, contribution in relocated.items():
                try:
                    observed, count, helpers, machine = run(image, rva, scenario, contribution)
                    record = dict(equal=observed == native, instruction_count=count,
                                  observation_sha256=observation_digest(observed))
                    if helpers:
                        record['compiler_runtime_calls'] = helpers
                    if not record['equal']:
                        record['observed'] = observed
                        record['first_final_difference'] = discrepancy(image, original, machine)
                except Exception as error:
                    record = dict(equal=False, harness_error=str(error))
                receipt['compilers'][kind] = record
            results.append(receipt)
        all_equal = all(len(x['compilers']) == len(objects) and all(y['equal'] for y in x['compilers'].values())
                        for x in results)
        receipts[name] = dict(rva=hex(rva), native_size=size,
                              native_sha256=sha256(image.bytes_at(rva, size)).hexdigest(),
                              domain=DOMAINS[rva], bindings=bindings, case_count=len(results),
                              all_equal=all_equal, cases=results)
        print(f'{name}: {len(results)} cases, all_equal={all_equal}', flush=True)
    dump(OUT / f'{args.unit}_fixture.json', dict(
        oracle_sha256=file_digest(ORACLE), previous_cases_sha256=file_digest(EARLIER),
        script_sha256=file_digest(Path(__file__)), build_script_sha256=file_digest(Path(__file__).with_name('build.py')),
        runtime=runtime, build=build,
        observable_memory=[dict(address=hex(a), bytes=n) for a, n in image.writable],
        fixture_limits=[
            'Executable and source instructions are only interpreted within selected function extents.',
            'Call arguments compare declared x86 values and the contents of the local rectangle passed by address.',
            'Writable sections, including zero-filled tails, and the complete synthetic input region are compared. Stack internals and write order are excluded.',
            'Modern /GS- and _NO_CRT_STDIO_INLINE isolate source semantics from unsupported compiler runtime code in this fixture.',
            'Game call transcripts contain ordered game endpoints, declared arguments, seeded return values and writable-memory digests at each boundary. Compiler-generated _memcpy calls are intercepted separately; each records arguments, return value, and pre/post writable-memory digests while the hook applies the byte-copy effect. These helpers occur only in modern source contributions and are absent from native and VC5 instruction streams.',
        ], entries=receipts))
    return 0 if all(row['all_equal'] for row in receipts.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
