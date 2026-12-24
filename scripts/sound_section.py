"""The one plan object the natural link may compile without /Gy: the ENG3 sound file.

Owner ruling 2026-12-24: allowed "only for the sound file with evidence". Every other object is compiled with /Gy,
which gives each function its own 16-aligned COMDAT section. The original sound code is not built that way: its
functions follow each other without alignment (ENG3 0xaf65, 0xb059, 0xb313 ...). The evidence is not a recorded
claim; `check` repeats it on every build. The object must hold one ordinary code section of the original extent,
equal to the original in every byte outside its relocation fields, with an original base fixup at exactly each
absolute field. This admits a compiler profile only. Each function still needs its complete linked bytes at its
original address (scripts/linked.py), and standalone matching (scripts/match.py) always uses /Gy.
"""
import os
from pathlib import Path
import subprocess
import tempfile

from coff import COFF
from match import DEFAULT_TOOLCHAIN, ROOT, verify_toolchain

PROFILE = 'one-section-without-gy-v1'
# (module, source): the exact flags and the original extent of the section.
UNITS = {('ENG3.DLL', 'src/eng1/sound_od.c'): dict(flags=['/Od', '/DENGINE3'], rva=0xae00, size=0x247f)}
DIR32, REL32, HIGHLOW = 6, 20, 3


def unit(module, item):
    """The admitted unit of a plan object, None for an ordinary object; any other request refuses."""
    if 'code_sections' not in item:
        return None
    known = UNITS.get((module.upper(), item['source']))
    if known is None or item['code_sections'] != PROFILE or list(item.get('flags') or []) != known['flags']:
        raise ValueError('Only the reviewed sound unit may be compiled without /Gy: ' + str(item['source']))
    return known


def compile_unit(source, flags, toolchain=DEFAULT_TOOLCHAIN):
    """match.compile_source without /Gy."""
    verify_toolchain(toolchain)
    scratch = ROOT / 'build/match'
    scratch.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix='compile-', dir=scratch))
    obj = output / 'candidate.obj'
    env = {k: v for k, v in os.environ.items() if k.upper() not in ('CL', '_CL_')}
    env.update(PATH=str(toolchain / 'bin') + os.pathsep + env.get('PATH', ''), INCLUDE=str(toolchain / 'include'),
               LIB=str(toolchain / 'lib'))
    command = [str(toolchain / 'bin/cl.exe'), '/nologo', '/c', *flags, '/Fo' + str(obj), str(Path(source).resolve())]
    result = subprocess.run(command, env=env, cwd=output, capture_output=True, text=True)
    (output / 'compile.log').write_text(result.stdout + result.stderr)
    if result.returncode or not obj.is_file():
        raise RuntimeError(f"Historical compiler failed ({result.returncode}); see {output / 'compile.log'}")
    return obj, command


def check(obj, known, original):
    """Repeat the evidence for one fresh object against the original image."""
    code = [s for s in COFF(obj).sections if s['flags'] & 0x20000020]
    if len(code) != 1 or code[0]['name'] != '.text' or code[0]['flags'] & 0x1000:
        raise ValueError('The sound unit must compile to one ordinary code section')
    section, rva, size = code[0], known['rva'], known['size']
    if section['size'] != size or len(section['data']) != size:
        raise ValueError('The sound unit has another extent than the original code')
    native, mine = bytearray(original.read_rva(rva, size)), bytearray(section['data'])
    absolute, fields = set(), set()
    for item in section['relocations']:
        at = item['offset']
        if item['type'] not in (DIR32, REL32) or not 0 <= at <= size - 4 or fields & set(range(at, at + 4)):
            raise ValueError('Unsupported relocation in the sound unit')
        fields.update(range(at, at + 4))
        if item['type'] == DIR32:
            absolute.add((rva + at, HIGHLOW))
        native[at:at + 4] = mine[at:at + 4] = bytes(4)
    if native != mine:
        raise ValueError('The sound unit differs from the original outside its relocations')
    if set(original.relocations_in(rva, rva + size)) != absolute:
        raise ValueError('The sound unit has other absolute references than the original')
