"""Compile the pk17 graphics fixture inputs with pinned x86 compilers."""

import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / 'recovery.json').is_file())
OUT = ROOT / 'work/pk17/fixtures/gpu_tables'
sys.path[:0] = [str(ROOT / 'scripts'), r'C:\tools\hercules\python']

from differential import (MODERN_CL, MODERN_SDK, file_digest, modern_toolchain)
from match import DEFAULT_TOOLCHAIN, compile_inputs, verify_toolchain

SOURCES = {'gpu': 'src/pc/host_gpu_0a3a0.c',
           'tables': 'src/pc/host_graphics_tables.cpp'}


def dump(path, values):
    path.write_bytes((json.dumps(values, indent=2) + '\n').encode())


def compile_pair(unit):
    source = ROOT / SOURCES[unit]
    output = OUT / 'build'
    events = OUT / 'compiler_events'
    output.mkdir(parents=True, exist_ok=True)
    events.mkdir(exist_ok=True)
    modern_pins = {}
    toolchains = {
        'vc5': {'id': verify_toolchain(DEFAULT_TOOLCHAIN),
                'manifest_sha256': file_digest(ROOT / 'toolchains/manifest.json')},
        'modern-msvc': modern_toolchain(modern_pins),
    }
    env = os.environ.copy()
    for key in ('CL', '_CL_', 'INCLUDE', 'LIB'):
        env.pop(key, None)
    entries = {}
    for kind in toolchains:
        obj = output / f'{unit}-{kind}.obj'
        deps = obj.with_suffix('.deps.json')
        build_env = env.copy()
        if kind == 'vc5':
            compiler = DEFAULT_TOOLCHAIN / 'bin/cl.exe'
            flags = ['/nologo', '/c', '/Gy', '/O2']
            build_env['PATH'] = str(DEFAULT_TOOLCHAIN / 'bin') + os.pathsep + env.get('PATH', '')
            build_env['INCLUDE'] = str(DEFAULT_TOOLCHAIN / 'include')
            build_env['LIB'] = str(DEFAULT_TOOLCHAIN / 'lib')
            pins = compile_inputs(source, ['/O2'], DEFAULT_TOOLCHAIN)
        else:
            compiler = MODERN_CL
            flags = ['/nologo', '/c', '/O2', '/Oi', '/Gy', '/GS-', '/D_NO_CRT_STDIO_INLINE']
            flags += ['/TP', '/std:c++17'] if source.suffix == '.cpp' else ['/TC']
            vc = MODERN_CL.parents[3]
            flags.extend('/I' + str(directory) for directory in (
                vc / 'include', vc / 'atlmfc/include', MODERN_SDK / 'um',
                MODERN_SDK / 'shared', MODERN_SDK / 'ucrt', source.parent))
            flags += ['/sourceDependencies', str(deps)]
            pins = {source: file_digest(source)}
        command = [str(compiler), *flags, '/Fo' + str(obj), str(source)]
        result = subprocess.run(command, cwd=output, env=build_env,
                                capture_output=True, timeout=90)
        event = dict(source=SOURCES[unit], source_sha256=pins[source],
                     command=command, returncode=result.returncode, kind=kind)
        dump(events / f'{time.time_ns()}.json', event)
        if result.returncode or not obj.is_file():
            raise RuntimeError((result.stdout + result.stderr).decode(errors='replace'))
        if kind == 'modern-msvc':
            dependencies = json.loads(deps.read_text(encoding='utf-8-sig'))['Data']
            assert Path(dependencies['Source']).resolve() == source
            pins.update((Path(name), file_digest(Path(name))) for name in dependencies['Includes'])
        for path, digest in pins.items():
            assert file_digest(path) == digest, path
        entries[kind] = dict(event, object=str(obj), object_sha256=file_digest(obj),
                             inputs={str(path): digest for path, digest in pins.items()})
    result = dict(entries=entries, toolchains=toolchains, compiler_calls=2)
    dump(output / f'{unit}.json', result)
    return result


def load_pair(unit):
    entry = json.loads((OUT / 'build' / f'{unit}.json').read_bytes())
    verify_toolchain(DEFAULT_TOOLCHAIN)
    assert entry['toolchains']['modern-msvc'] == modern_toolchain({})
    for build in entry['entries'].values():
        assert file_digest(Path(build['object'])) == build['object_sha256']
        assert all(file_digest(Path(path)) == sha for path, sha in build['inputs'].items())
    return entry


if __name__ == '__main__':
    for unit in sys.argv[1:]:
        compile_pair(unit)
