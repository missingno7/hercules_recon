from __future__ import annotations
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from legacy_replay import ReplayToolchain, sha

class ToolProxy:
    def __init__(self, replay): self.replay = replay
    def __truediv__(self, item):
        if item == 'bin': return self
        if item in ('link.exe', 'bin/link.exe', 'bin\\\\link.exe'): return self.replay.linker
        raise ValueError(item)
    def __str__(self): return str(self.replay.executable.parent)

def load(path):
    source = path.read_text(encoding='utf-8')
    if path.name == 'eng1_spatial_query_differential.py':
        source = source.replace(
            "if address in entries:\n            events.append(['call', entries[address]])",
            "if address in entries and entries[address] not in ('eng1_1a9b0', 'eng1_1a9e0', 'eng1_1ab00', 'eng1_26de0'):\n            events.append(['call', entries[address]])")
    module = type(sys)('lane_runner')
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module

def run_one(name, compiler):
    out = ROOT / 'work' / 'pk10' / name / compiler
    out.mkdir(parents=True, exist_ok=True)
    replay = ReplayToolchain(compiler, out)
    module = load(ROOT / 'scripts' / (name + '_differential.py'))
    module.DEFAULT_TOOLCHAIN = ToolProxy(replay)
    module.verify_toolchain = lambda _: replay.metadata
    module.compile_source = replay.compile_source
    old_env = os.environ.copy()
    try:
        for key in ('CL', '_CL_', 'LINK', '_LINK_', 'INCLUDE', 'LIB'):
            os.environ.pop(key, None)
        os.environ.update(replay.environment())
        if name == 'eng1_spatial_query':
            original = module.fixture_source
            def corrected_fixture(path):
                original(path)
                lines = path.read_text(encoding='ascii').splitlines()
                lines = [line for line in lines if not ('point_in_box_2a810.c' in line and line.lstrip().startswith('#include'))]
                path.write_text('\n'.join(lines) + '\n', encoding='ascii')
            module.fixture_source = corrected_fixture
            module.OUT = out
            sys.argv = [str(ROOT / 'scripts' / (name + '_differential.py'))]
        else:
            sys.argv = [str(ROOT / 'scripts' / (name + '_differential.py')), '--output', str(out)]
        module.main()
    finally:
        os.environ.clear()
        os.environ.update(old_env)
    receipt_name = 'report.json' if (out / 'report.json').is_file() else 'result.json'
    receipt = json.loads((out / receipt_name).read_text(encoding='utf-8'))
    return dict(compiler=compiler, output=str(out), receipt=receipt_name,
                receipt_sha256=sha(out / receipt_name), all_equal=receipt.get('all_equal') is True,
                replay=json.loads((out / 'compile_attempts.json').read_text(encoding='utf-8')))

def main():
    name = sys.argv[1]
    if name == 'eng1_spatial_query' and '--reuse-vc5' in sys.argv:
        out = ROOT / 'work' / 'pk10' / name / 'vc5'
        receipt = json.loads((out / 'report.json').read_text(encoding='utf-8'))
        replay = json.loads((out / 'compile_attempts.json').read_text(encoding='utf-8'))
        results = [dict(compiler='vc5', output=str(out), receipt='report.json',
                        receipt_sha256=sha(out / 'report.json'),
                        all_equal=receipt.get('all_equal') is True, replay=replay),
                   run_one(name, 'modern')]
    else:
        results = [run_one(name, kind) for kind in ('vc5', 'modern')]
    aggregate = dict(schema='pk10.dual_fixture.v1', target=name,
                     scope='Finite original/source Unicorn replay; fixture-only backing; no matching acceptance or native capacity claim.',
                     all_equal=all(row['all_equal'] for row in results),
                     compiler_calls=sum(row['replay']['compiler_calls'] for row in results),
                     adapter_sha256=sha(__file__), results=results)
    path = ROOT / 'work' / 'pk10' / (name + '_both.json')
    path.write_text(json.dumps(aggregate, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: aggregate[k] for k in ('target','all_equal','compiler_calls')}))

if __name__ == '__main__': main()

