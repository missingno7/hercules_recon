"""Finite observable-effect comparison for the PC movie step at RVA 0x37a0.

Run with ``python work/pk17/fixtures/movie_player/movie_fixture.py`` or add
``--vc5-cache work/pk17/tu_artifacts`` to replay the first pk17 VC5 artifact.
Only the selected game function body is interpreted. All reached services are
recording hooks with seeded outcomes. Private function stack layout is ignored.
"""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / 'recovery.json').is_file())
sys.path.insert(0, str(ROOT / 'scripts'))
import differential
import match
from coff import COFF
from pe import PE
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_FP0,
                               UC_X86_REG_FPCW, UC_X86_REG_FPSW, UC_X86_REG_FPTAG)

RVA = 0x37a0
SIZE = 944
SOURCE = 'src/pc/host_movie_player_03140.cpp'
ORACLE_SHA = '587ae2e90fd2d1827dab6a2745340240e500846f974f718278e2a50199769c1d'
CODE = 0x50000000
CONSTANTS = 0x51000000
ARENA = 0x61000000
ARENA_SIZE = 0x10000
PALETTE_SLOT = ARENA + 0x100
DS_OBJECT, DS_OBJECT2, DS_VT = ARENA + 0x300, ARENA + 0x304, ARENA + 0x400
API = 0x63000000
BUFFER = 0x4a3b80
BUFFER_STRIDE = 0xaf000
PACKET, ALT_PACKET = BUFFER + 0x10000, BUFFER + 0x20000
THUNK_FTOL = 0x410d90
GAME = {'stop': (0x403680, 0), 'audio': (0x4035d0, 1),
        'palette': (0x402130, 1), 'decode': (0x4021e0, 2)}
IMPORTS = {'clock': (0xba5b24, '__imp__timeGetTime@0', 0),
           'sleep': (0xba58b0, '__imp__Sleep@4', 1),
           'resume': (0xba5768, '__imp__ResumeThread@4', 1)}
METHODS = {'status': (0x24, 2), 'volume': (0x3c, 2),
           'position': (0x34, 2), 'play': (0x30, 4)}
ADDR = {'chunks': 0x4a3820, 'frame': 0x4a3828, 'epoch': 0x4a382c,
        'late': 0x4a3830, 'header': 0x4a3838, 'total': 0x4a3844,
        'chunk_frames': 0x4a3848, 'due': 0x601b80, 'screen': 0x601b88,
        'reset': 0x615ba8, 'start': 0x615ba0, 'initialized': 0x615b88,
        'stride': 0x615b8c, 'sound': 0x615b9c, 'remaining': 0x615bac,
        'volume': 0x615bb0, 'thread': 0x615bbc, 'ready': 0x615bc0,
        'bank': 0x615bc4, 'packet': 0x615bc8, 'error': 0x615bcc}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    return sha256(path.read_bytes())


def pack32(value):
    return struct.pack('<I', value & 0xffffffff)


def get32(machine, addr):
    return struct.unpack('<I', machine.mem_read(addr, 4))[0]


def signed32(value):
    return (value + 0x80000000) % 0x100000000 - 0x80000000


def compile_objects(out, cache, reuse_modern):
    source = ROOT / SOURCE
    events_dir = out / 'compiler_events'
    events_dir.mkdir(exist_ok=True)
    os.environ['HERCULES_COMPILE_METRICS_DIR'] = str(events_dir)
    vc5_toolchain = match.verify_toolchain(match.DEFAULT_TOOLCHAIN)
    vc5_inputs = {}
    if cache:
        diagnostics = json.loads((cache.parent / 'funcdiff.json').read_bytes())
        row = next(item for item in diagnostics['rows'] if item['id'] == 'exe.host_037a0')
        key = row['tu_artifact_key']
        bundle_path = cache / 'bundles' / (key + '.json')
        bundle = json.loads(bundle_path.read_bytes())
        vc5 = cache / 'objects' / (key + '.obj')
        assert bundle['flags'] == ['/O2'] and bundle['input_identity']['compiler']['id'] == vc5_toolchain
        assert file_hash(vc5) == row['object_sha256'] == bundle['object_sha256']
        assert file_hash(source) == row['source_sha256']
        for pin in bundle['input_identity']['include_closure']:
            assert file_hash(Path(pin['path'])) == pin['sha256'], pin['path']
            vc5_inputs[pin['path']] = pin['sha256']
        vc5_command = bundle['command']
    else:
        vc5, vc5_command = match.compile_source(source, ['/O2'])
    tool_pins = {}
    modern_toolchain = differential.modern_toolchain(tool_pins)
    modern = out / 'movie_modern.obj'
    deps = modern.with_suffix('.deps.json')
    vc = differential.MODERN_CL.parents[3]
    sdk = differential.MODERN_SDK
    old_dsound = match.DEFAULT_TOOLCHAIN / 'include/dsound.h'
    assert any(line.split()[:3] == ['#define', 'DSBCAPS_CTRLDEFAULT', '0x000000E0']
               for line in old_dsound.read_text(encoding='latin-1').splitlines())
    modern_command = [str(differential.MODERN_CL), '/nologo', '/c', '/O2', '/Gy', '/GS-', '/TP', '/std:c++17',
                      '/DDSBCAPS_CTRLDEFAULT=0x000000E0',
                      *('/I' + str(directory) for directory in
                        [vc / 'include', vc / 'atlmfc/include', sdk / 'um', sdk / 'shared', sdk / 'ucrt', source.parent]),
                      '/sourceDependencies', str(deps), '/Fo' + str(modern), str(source)]
    env = os.environ.copy()
    for name in ('CL', '_CL_', 'INCLUDE', 'LIB'):
        env.pop(name, None)
    build_path = out / 'modern_build.json'
    if reuse_modern:
        build = json.loads(build_path.read_bytes())
        assert build['command'] == modern_command and build['toolchain'] == modern_toolchain
        assert file_hash(modern) == build['object_sha256'] and file_hash(source) == build['source_sha256']
        assert all(file_hash(Path(path)) == digest for path, digest in build['inputs'].items())
    else:
        execution = subprocess.run(modern_command, cwd=out, env=env, capture_output=True, timeout=90)
        (events_dir / f'{time.time_ns()}-modern.json').write_bytes(json.dumps(
            dict(command=modern_command, return_code=execution.returncode), indent=2).encode() + b'\n')
        if execution.returncode or not modern.is_file():
            raise RuntimeError((execution.stdout + execution.stderr).decode(errors='replace'))
        dependency_report = json.loads(deps.read_text(encoding='utf-8-sig'))['Data']
        assert Path(dependency_report['Source']).resolve() == source
        build = dict(toolchain=modern_toolchain, command=modern_command, object_sha256=file_hash(modern),
                     source_sha256=file_hash(source), inputs={path: file_hash(Path(path))
                                                             for path in [*dependency_report['Includes'], str(old_dsound)]})
        build_path.write_bytes((json.dumps(build, indent=2) + '\n').encode())
    builds = dict(source=SOURCE, source_sha256=file_hash(source),
                  vc5=dict(toolchain=vc5_toolchain, command=vc5_command, object_sha256=file_hash(vc5), inputs=vc5_inputs),
                  modern=build)
    return builds, {'vc5': vc5, 'modern': modern}


def relocate(obj):
    coff = COFF(obj)
    section = coff.function('_host_037a0')
    body = bytearray(section['data'])
    addresses = {f'_g_exe_{addr:x}': addr for addr in [*ADDR.values(), BUFFER]}
    addresses.update({name: addr for addr, name, _ in IMPORTS.values()})
    addresses.update({'_host_03680': GAME['stop'][0], '_audio_native_035d0': GAME['audio'][0],
                      '_host_02130': GAME['palette'][0], '_host_021e0': GAME['decode'][0], '__ftol': THUNK_FTOL})
    local_sections = {}
    bindings = []
    for rel in section['relocations']:
        symbol = rel['symbol']
        offset = rel['offset']
        if symbol in addresses:
            target = addresses[symbol]
        else:
            # Only compiler-local, read-only, relocation-free constants are admitted.
            candidates = [s for s in coff.symbols.values() if s['name'] == symbol and s['section'] > 0]
            if len(candidates) != 1:
                raise ValueError(f'Unresolved compiler reference {symbol!r} in {obj.name}')
            record, = candidates
            idx = record['section'] - 1
            local = coff.sections[idx]
            assert local['name'].startswith('.rdata') and not local['relocations'], (symbol, local['name'])
            if idx not in local_sections:
                local_sections[idx] = (CONSTANTS + 0x1000 * len(local_sections), local['data'])
            target = local_sections[idx][0] + record['value']
        assert rel['type'] in (6, 20)
        addend, = struct.unpack_from('<I', body, offset)
        value = addend + target - (CODE + offset + 4 if rel['type'] == 20 else 0)
        body[offset:offset + 4] = pack32(value)
        bindings.append(dict(offset=offset, type=rel['type'], symbol=symbol, target=hex(target), addend=addend))
    return bytes(body), list(local_sections.values()), bindings


def scenarios():
    def case(name, **values):
        return dict(name=name, **values)

    return [case('empty', remaining=0), case('stored-error', error=0xffffffff),
            case('delay-no-sleep', due=1003, clock=[1000]), case('delay-sleep', due=1013, clock=[1000]),
            case('steady', clock=[1000, 1000]), case('late', clock=[1000, 2000]),
            case('already-late', late=1, clock=[1000, 2000]),
            case('frame-one', frame=1, clock=[1000, 2000]),
            case('last-frame', frame=32, total=32, clock=[1000, 2000]),
            case('first-frame', start=1, clock=[1000, 1100, 1200]),
            case('clock-rebase', reset=1, clock=[1000, 1010, 1100], late=1),
            case('clock-rebase-via-audio', audio_sets_reset=True, clock=[1000, 1010, 1100], chunk_frames=17),
            case('unsigned-clock-wrap', epoch=0xfffffff0, due=20, clock=[20, 0x80000020], chunk_frames=32),
            case('palette-null-slot', palette=1, palette_output=False, clock=[1000, 2000]),
            case('palette-out', palette=2, clock=[1000, 2000]),
            case('palette-reloads-packet', palette=1, move_packet=True, clock=[1000, 1100]),
            case('flip-bank', chunks=[0, 9], ready=1, resume=[1]),
            case('flip-bank-zero', chunks=[9, 0], bank=1, ready=1, resume=[1]),
            case('ready-after-sleep', chunks=[0, 9], ready=0, ready_after=3, resume=[1]),
            case('wait-timeout', chunks=[0, 9], ready=0),
            case('resume-retry', chunks=[0, 9], ready=1, resume=[0, 0, 1], move_thread=True),
            case('resume-timeout', chunks=[0, 9], ready=1, resume=[0]),
            case('playing-same-volume', sound=1, playing=1, volume=-128, previous_volume=-128),
            case('playing-new-volume', sound=1, playing=1, volume=-32768),
            case('restart-sound', sound=1, playing=0, volume=32767, stride=0x20000, frame=3),
            case('sound-reloads-owner', sound=1, playing=0, volume=-25, move_sound=True),
            case('fraction-below-half', chunk_frames=32, frame=1, reset=1, clock=[1000, 1010, 1100]),
            case('fraction-half', chunk_frames=16, frame=1, reset=1, clock=[1000, 1010, 1100]),
            case('fraction-above-half', chunk_frames=17, frame=1, reset=1, clock=[1000, 1010, 1100])]


def program_state(machine, case):
    def write(addr, value):
        machine.mem_write(addr, pack32(value))

    initial = {
        'frame': 3, 'epoch': 1000, 'late': 0, 'total': 32, 'chunk_frames': 8,
        'due': 1000, 'reset': 0, 'start': 0, 'initialized': 0x1234,
        'stride': 128, 'remaining': 19, 'thread': 0xdeadf00d,
        'ready': 1, 'bank': 0, 'error': 0,
    }
    for field, value in initial.items():
        write(ADDR[field], case.get(field, value))
    for field, value in [('sound', DS_OBJECT if case.get('sound') else 0), ('packet', PACKET)]:
        write(ADDR[field], value)
    machine.mem_write(ADDR['chunks'], b''.join(map(pack32, case.get('chunks', [64, 64]))))
    machine.mem_write(ADDR['volume'], struct.pack('<h', case.get('previous_volume', -300)))
    write(PALETTE_SLOT, 0x9badcafe)
    write(DS_OBJECT, DS_VT)
    write(DS_OBJECT2, DS_VT)
    packet = pack32(0x2500) + bytes([case.get('palette', 0)])
    starts = [PACKET, ALT_PACKET]
    input_offset = case.get('stride', 128) * case.get('chunk_frames', 8)
    if input_offset < BUFFER_STRIDE - 0x2500:
        starts += [BUFFER + input_offset, BUFFER + BUFFER_STRIDE + input_offset]
    ordered_starts = sorted(starts)
    assert all(one + 0x2500 <= other for one, other in zip(ordered_starts, ordered_starts[1:]))
    for start in starts:
        machine.mem_write(start, packet + bytes((i * 13 + 19) & 255 for i in range(0x2500 - len(packet))))
    machine.mem_write(ADDR['screen'], bytes((i * 19 + 27) & 255 for i in range(0x14000)))
    return [PALETTE_SLOT if case.get('palette_output', True) else 0, case.get('volume', -200)]


def instruction_diagnostic(body, entry):
    insns = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(body, entry))
    assert sum(insn.size for insn in insns) == len(body)
    return dict(extent=len(body), sha256=sha256(body), instruction_count=len(insns),
                calls=[[hex(insn.address - entry), insn.op_str] for insn in insns if insn.mnemonic == 'call'],
                branches=[[hex(insn.address - entry), insn.mnemonic, hex(int(insn.op_str, 0) - entry)]
                          for insn in insns if insn.mnemonic.startswith('j') and insn.op_str.startswith('0x')])


def run_case(image, initialized, regions, case, variant=None):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(image.image_base, differential.align(image.pe.OPTIONAL_HEADER.SizeOfImage))
    for addr, contents in initialized:
        machine.mem_write(addr, contents)
    machine.mem_map(ARENA, ARENA_SIZE)
    machine.mem_map(API, 0x1000)
    machine.mem_map(differential.STACK, differential.STACK_SIZE)
    if variant:
        body, constants, _ = variant
        machine.mem_map(CODE, differential.align(len(body)))
        machine.mem_write(CODE, body)
        for address, contents in constants:
            machine.mem_map(address, 0x1000)
            machine.mem_write(address, contents)
        entry, extent = CODE, len(body)
    else:
        entry, extent = image.image_base + RVA, SIZE
    args = program_state(machine, case)
    endpoints = {address: (role, argc, 0) for role, (address, argc) in GAME.items()}
    for i, (role, (iat, _, argc)) in enumerate(IMPORTS.items()):
        address = API + i * 0x10
        machine.mem_write(iat, pack32(address))
        endpoints[address] = (role, argc, argc * 4)
    for i, (role, (offset, argc)) in enumerate(METHODS.items()):
        address = API + 0x100 + i * 0x10
        machine.mem_write(DS_VT + offset, pack32(address))
        endpoints[address] = (role, argc, argc * 4)
    machine.mem_write(differential.SP - 0x1000, b'\xa7' * 0x1100)
    machine.mem_write(differential.SP, b''.join(map(pack32, [differential.STOP, *args])))
    for name, value in differential.ENTRY_REGS.items():
        machine.reg_write(differential.REGISTERS[name], value)
    machine.reg_write(UC_X86_REG_ESP, differential.SP)
    machine.reg_write(UC_X86_REG_FPCW, 0x27f)
    machine.reg_write(UC_X86_REG_FPTAG, 0xffff)
    calls = []
    conversions = []
    counts = Counter()
    failures = []
    instructions = 0
    memory_version = 0
    last_version = -1
    last_digest = None

    def boundary():
        nonlocal last_version, last_digest
        if last_version != memory_version:
            digest = hashlib.sha256()
            for start, size in regions:
                digest.update(machine.mem_read(start, size))
            last_version, last_digest = memory_version, digest.hexdigest()
        return last_digest

    def store(addr, value):
        nonlocal memory_version
        machine.mem_write(addr, pack32(value))
        if not differential.STACK <= addr < differential.STACK + differential.STACK_SIZE:
            memory_version += 1

    def finish_call(sp, cleanup, value, *, helper=False):
        machine.reg_write(UC_X86_REG_EAX, value & 0xffffffff)
        if helper:
            # The pinned 39-byte VC5 helper pops ST0, restores FPCW, and returns EDX:EAX.
            machine.reg_write(UC_X86_REG_EDX, (value >> 32) & 0xffffffff)
        else:
            machine.reg_write(UC_X86_REG_ECX, 0xdeadbeef)
            machine.reg_write(UC_X86_REG_EDX, 0xcafebabe)
        machine.reg_write(UC_X86_REG_EIP, get32(machine, sp))
        machine.reg_write(UC_X86_REG_ESP, sp + 4 + cleanup)

    def convert(sp):
        status = machine.reg_read(UC_X86_REG_FPSW)
        top = (status >> 11) & 7
        significand, exponent = machine.reg_read(UC_X86_REG_FP0 + top)
        shift = (exponent & 0x7fff) - 16383 - 63
        magnitude = significand << shift if shift >= 0 else significand >> -shift
        value = -magnitude if exponent & 0x8000 else magnitude
        assert -(1 << 63) <= value < (1 << 63)
        machine.reg_write(UC_X86_REG_FPTAG, machine.reg_read(UC_X86_REG_FPTAG) | (3 << (2 * top)))
        machine.reg_write(UC_X86_REG_FPSW, (status & ~0x3800) | (((top + 1) & 7) << 11))
        conversions.append(value)
        finish_call(sp, 0, value, helper=True)

    def hook(uc, address, width, _):
        nonlocal instructions
        instructions += 1
        if entry <= address and address + width <= entry + extent:
            return
        sp = uc.reg_read(UC_X86_REG_ESP)
        if address == THUNK_FTOL:
            convert(sp)
            return
        if address not in endpoints:
            failures.append(hex(address))
            uc.emu_stop()
            return
        role, argc, cleanup = endpoints[address]
        vals = [get32(uc, sp + 4 + i * 4) for i in range(argc)]
        counts[role] += 1
        before = boundary()
        effect = {}
        value = 0
        if role == 'clock':
            times = case.get('clock', [1000, 1001, 1002, 1003])
            value = times[min(len(times), counts[role]) - 1]
        elif role == 'sleep':
            if vals[0] == 2 and counts[role] == case.get('ready_after'):
                store(ADDR['ready'], 1)
                effect['ready'] = 1
            if counts['resume'] == 1 and case.get('move_thread'):
                store(ADDR['thread'], 0xaabbccdd)
                effect['thread'] = 0xaabbccdd
        elif role == 'resume':
            returns = case.get('resume', [1])
            value = returns[min(len(returns), counts[role]) - 1]
        elif role == 'audio' and case.get('audio_sets_reset'):
            store(ADDR['reset'], 1)
            effect['reset'] = 1
        elif role == 'palette' and case.get('move_packet'):
            store(ADDR['packet'], ALT_PACKET)
            effect['packet'] = ALT_PACKET
        elif role == 'status':
            assert differential.SP - 0x1000 <= vals[1] and vals[1] + 4 <= differential.SP + 12
            status_flags = 3 if case.get('playing') else 2
            store(vals[1], status_flags)
            vals[1] = 'status-out-dword'
            effect['status'] = status_flags
            if case.get('move_sound'):
                store(ADDR['sound'], DS_OBJECT2)
                effect['sound'] = DS_OBJECT2
        calls.append(dict(target=role, coordinate=hex(address), args=vals, result=value, effects=effect,
                          before_sha256=before, after_sha256=boundary()))
        finish_call(sp, cleanup, value)

    def watch_write(uc, access, addr, size, _, data):
        nonlocal memory_version
        if differential.SP - 0x1000 <= addr and addr + size <= differential.SP + 12:
            return
        if any(start <= addr and addr + size <= start + count for start, count in regions):
            memory_version += 1
            return
        failures.append(f'write {addr:#x}+{size:#x}')
        uc.emu_stop()

    machine.hook_add(UC_HOOK_CODE, hook)
    machine.hook_add(UC_HOOK_MEM_WRITE, watch_write)
    try:
        machine.emu_start(entry, differential.STOP, count=500000)
    except Exception as error:
        raise RuntimeError(f"{case['name']} at {machine.reg_read(UC_X86_REG_EIP):#x}: {error}") from error
    assert not failures, (case['name'], failures)
    assert machine.reg_read(UC_X86_REG_EIP) == differential.STOP, (case['name'], 'instruction cap')
    assert machine.reg_read(UC_X86_REG_ESP) == differential.SP + 4
    assert all(machine.reg_read(differential.REGISTERS[name]) == value
               for name, value in differential.NONVOLATILE.items())
    assert machine.reg_read(UC_X86_REG_FPTAG) == 0xffff
    memory = [bytes(machine.mem_read(start, size)) for start, size in regions]
    return dict(result=signed32(machine.reg_read(UC_X86_REG_EAX)), instructions=instructions,
                external_calls=calls, conversions=conversions, memory=memory)


def summarize(results):
    report = {**{k: results[k] for k in ('result', 'instructions', 'conversions')},
              'memory_sha256': [sha256(value) for value in results['memory']]}
    calls = results['external_calls']
    if len(calls) <= 64:
        report['external_calls'] = calls
    else:
        # Repeated wait-boundary observations remain fully reconstructable.
        events = []
        indexes = {}
        sequence = []
        for event in calls:
            key = json.dumps(event, sort_keys=True)
            if key not in indexes:
                indexes[key] = len(events)
                events.append(event)
            sequence.append(indexes[key])
        report['external_calls'] = dict(events=events, order=sequence)
    return report


def assert_coverage(case, reference):
    by_name = {
        'steady': (18, 0, 0), 'late': (-18, 0, 0), 'already-late': (18, 0, 0),
        'frame-one': (18, 0, 0), 'last-frame': (18, 0, 0), 'unsigned-clock-wrap': (-18, 0, 0),
        'palette-out': (18, 1, 0), 'wait-timeout': (0, 0, 1500), 'resume-timeout': (0, 0, 1500),
    }
    if case['name'] in by_name:
        counts = Counter(call['target'] for call in reference['external_calls'])
        assert (reference['result'], counts['palette'], counts['sleep']) == by_name[case['name']], case


def compare(native, compiled, regions, kind):
    same = all(native[key] == compiled[key] for key in ('result', 'external_calls', 'memory'))
    if kind == 'vc5':
        same = same and native['conversions'] == compiled['conversions']
    if same:
        return dict(equal=True, instructions=compiled['instructions'], conversions=compiled['conversions'])
    result = dict(equal=False, observed=summarize(compiled))
    for i, (reference, candidate) in enumerate(zip(native['external_calls'], compiled['external_calls'])):
        if reference != candidate:
            result['first_call_difference'] = dict(index=i, native=reference, compiled=candidate)
            break
    for (start, _), n, s in zip(regions, native['memory'], compiled['memory']):
        if n != s:
            offset = next(i for i, (x, y) in enumerate(zip(n, s)) if x != y)
            result['first_memory_difference'] = dict(address=hex(start + offset),
                                                     native=n[offset:offset + 16].hex(),
                                                     compiled=s[offset:offset + 16].hex())
            break
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vc5-cache', type=Path)
    parser.add_argument('--reuse-modern', action='store_true')
    parser.add_argument('--oracle', type=Path, default=Path('D:/Prog/hercules_recon/work/discs/pc_install/HERCULES.EXE'))
    parser.add_argument('--out', type=Path, default=ROOT / 'work/pk17/fixtures/movie_player')
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'work')
    out.mkdir(parents=True, exist_ok=True)
    assert file_hash(args.oracle) == ORACLE_SHA
    runtime = differential.verify_runtime(differential.ux, differential.UNICORN_DEPS)
    image = PE(args.oracle)
    assert image.image_base == 0x400000
    initialized = [(image.image_base + section['virtual_address'],
                    image.read_rva(section['virtual_address'], section['raw_size']))
                   for section in image.sections if section['raw_size']]
    regions = [(image.image_base + section['virtual_address'], max(section['virtual_size'], section['raw_size']))
               for section in image.sections if section['characteristics'] & 0x80000000]
    regions.append((ARENA, ARENA_SIZE))
    builds, objects = compile_objects(out, None if args.vc5_cache is None else args.vc5_cache.resolve(), args.reuse_modern)
    code = {kind: relocate(obj) for kind, obj in objects.items()}
    native = instruction_diagnostic(image.read_rva(RVA, SIZE), image.image_base + RVA)
    compiler_diagnostics = {kind: dict(**instruction_diagnostic(body, CODE), bindings=bindings,
                                       local_constants=[dict(address=hex(address), size=len(value), sha256=sha256(value))
                                                        for address, value in constants])
                            for kind, (body, constants, bindings) in code.items()}
    report = dict(id='exe.host_037a0', rva=hex(RVA), oracle_sha256=ORACLE_SHA,
                  runtime=runtime, script_sha256=file_hash(Path(__file__)), builds=builds,
                  diagnostics=dict(native=native, **compiler_diagnostics),
                  inputs={p: file_hash(ROOT / p) for p in ['scripts/coff.py', 'scripts/pe.py', 'scripts/match.py',
                                                           'scripts/differential.py', 'toolchains/manifest.json',
                                                           'renderer_contract/tests/oracle_common.py']},
                  observable_regions=[dict(address=hex(start), size=size) for start, size in regions],
                  abi_helper=dict(address=hex(THUNK_FTOL), bytes_sha256=sha256(image.read_rva(THUNK_FTOL - image.image_base, 39)),
                                  behavior='VC5 x87 truncation to EDX:EAX, pop ST0 and preserve FPCW. Recorded separately from external game calls because modern compilation can inline it.'),
                  domain='Synthetic movie header with 8, 16, 17 or 32 frames per chunk, valid read prefixes with or without palette, bounded frame and chunk counts, two chunk banks, nonzero packet lengths, and optional output and audio objects. Seeded service outcomes exercise thread readiness, retries and timeout, volume, playing status, unsigned time checks, and callbacks changing the packet, thread, or audio owner. No service implementations or concurrent worker threads execute.',
                  exclusions='No malformed chunk parsing or real concurrent service semantics. Stack-local status out pointer normalized by role with its written DWORD recorded. Modern /GS- isolates source behavior from stack-cookie runtime support.',
                  cases=[])
    count = Counter()
    for case in scenarios():
        reference = run_case(image, initialized, regions, case)
        assert_coverage(case, reference)
        result = dict(case=case, native=summarize(reference))
        for kind, variant in code.items():
            candidate = run_case(image, initialized, regions, case, variant)
            result[kind] = compare(reference, candidate, regions, kind)
            count[kind] += result[kind]['equal']
        report['cases'].append(result)
        print(case['name'], {kind: result[kind]['equal'] for kind in code}, flush=True)
    report['cases_run'] = len(report['cases'])
    report['passes'] = dict(count)
    print(report['cases_run'], report['passes'])
    (out / 'movie_receipt.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())


if __name__ == '__main__':
    main()
