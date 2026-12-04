"""Fresh source-cell checks, deliberately distinct from allocation-owner recovery."""
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import env
from match import compile_inputs, compile_source, verify_toolchain, DEFAULT_TOOLCHAIN
from coff import COFF
from pe import PE
from zero_storage import verify_common, verify_native
from audit import sha, write


def run():
    report = json.loads((ROOT / 'evidence/own1_eng1/native_accesses.json').read_bytes())
    pe = PE(ROOT / 'assets/pc/HERCULES/ENG1.DLL')
    owners = report['owners']
    builds, cells = [], []
    for source in sorted({o['source'] for o in owners}):
        path = ROOT / source
        flags = ['/O2']
        inputs = {p.relative_to(ROOT).as_posix(): h for p, h in compile_inputs(path, flags, DEFAULT_TOOLCHAIN).items() if p.is_relative_to(ROOT)}
        obj, command = compile_source(path, flags)
        try:
            coff = COFF(obj)
            builds.append(dict(source=source, source_sha256=sha(path.read_bytes()), flags=flags,
                               inputs=inputs, command=command, object_sha256=sha(obj.read_bytes())))
            for o in owners:
                if o['source'] != source:
                    continue
                sym = verify_common(obj, o['symbol'], o['declared_size'])
                uses = [a for a in o['accesses'] if a['instruction'].startswith('mov ') and a['kind'] == 'memory' and a['width'] <= o['declared_size']]
                witness = uses[0]
                identity = {k: witness[k] for k in ('size', 'operand', 'sha256')}
                identity['rva'] = int(witness['rva'], 16)
                native = verify_native(pe, int(o['rva'], 16), o['declared_size'], identity, 0, 0)
                cells.append(dict(id=o['id'], symbol=o['symbol'], source=source, common_size=sym['value'],
                                  native_zero_check=native, identity=identity,
                                  kind='bss', rva=int(o['rva'], 16), size=o['declared_size'],
                                  owner=dict(source=source, flags=flags, symbol=o['symbol']),
                                  accepted=False,
                                  blocker='Complete original allocation extent and grouping not independently established. Native zero/COMMON equality proves only the declared scalar view.'))
        finally:
            # Only this invocation's private pinned-compiler directory.
            assert obj.parent.resolve().is_relative_to((ROOT / 'build/match').resolve())
            shutil.rmtree(obj.parent)
    return dict(schema=1, scope='Fresh VC5 existing scalar definitions + independent native HIGHLOW/loader-zero witnesses. This is not a complete-owner-member binding or matching acceptance.',
                compiler_calls=len(builds), toolchain=verify_toolchain(DEFAULT_TOOLCHAIN), builds=builds, cells=cells)


if __name__ == '__main__':
    receipt = run()
    write(ROOT / 'evidence/own1_eng1/storage_checks.json', receipt)
    print(json.dumps(dict(cells=len(receipt['cells']), compiler_calls=receipt['compiler_calls'])))
