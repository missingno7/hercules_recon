import sys
sys.path.insert(0, 'scripts')
import eng1_spatial_queries_differential as base
from coff import COFF
from env import ROOT
from legacy_replay import ReplayToolchain, add_compiler_arguments, dispatch_both, sha
from pe import PE
from title_link import read_map
import argparse, hashlib, json, os, random, struct, subprocess
from pathlib import Path


def build(out, compiler):
    tool = ReplayToolchain(compiler, out)
    runtime = Path(base.unicorn.__file__).parent / 'lib/unicorn.dll'
    assert base.unicorn.__version__ == '2.1.4'
    assert sha(runtime) == '010d85dce84b8f6ffaec3d5420f1b5f7768f859eb831be574c7da23e656ee8f1'
    assert sha(base.ORACLE) == '01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
    inputs = {base.ORACLE, Path(__file__).resolve(), runtime, ROOT / 'toolchains/manifest.json'}
    for source in base.SOURCES:
        inputs.update(base.context_files(source))
    pins = {str(path): sha(path) for path in inputs}
    out.mkdir(parents=True, exist_ok=True)
    service = out / 'services.c'
    service.write_text('/* Fixture-only intercepted service. */\nint __cdecl actor_bounds_2a880(void*a,void*b,unsigned long m){for(;;){}}\n', encoding='utf-8')
    objects, commands, sizes = [], [], {}
    sources = [*base.SOURCES, service]
    for source in sources:
        obj, command = tool.compile_source(source, ['/O2'])
        objects.append(obj)
        commands.append(command)
        if source in base.SOURCES[:2]:
            entry = 0x2aea0 if source == base.SOURCES[0] else 0x2b5e0
            sizes[entry] = COFF(obj).function(f'_eng1_native_code_target_00{entry:05x}')['size']
    image = out / 'fixture.dll'
    mapfile = out / 'fixture.map'
    command = [str(tool.linker), '/NOLOGO', '/DLL', '/NOENTRY', '/NODEFAULTLIB',
               '/INCREMENTAL:NO', '/OPT:NOREF', '/BASE:0x45000000',
               '/OUT:' + str(image), '/MAP:' + str(mapfile), *map(str, objects)]
    env = tool.environment()
    result = subprocess.run(command, cwd=out, env=env, capture_output=True, text=True, timeout=60)
    (out / 'link.log').write_text(result.stdout + result.stderr, encoding='utf-8')
    assert result.returncode == 0, result.stdout + result.stderr
    assert all(sha(path) == digest for path, digest in pins.items())
    return dict(input_sha256=pins, commands=[*commands, command],
                objects=[dict(source=str(source), object=str(obj), object_sha256=sha(obj))
                         for source, obj in zip(sources, objects)], compiled_sizes=sizes,
                image_sha256=sha(image), compiler=tool.metadata,
                compiler_calls=len(tool.attempts)), PE(image), read_map(mapfile)


def run_one(out, compiler):
    built, candidate, symbols = build(out, compiler)
    native = PE(base.ORACLE)
    count, by_entry, rows = 0, {}, []
    for case in base.cases():
        if case['entry'] != 0x2aea0:
            continue
        original = base.execute(native, symbols, built['compiled_sizes'], case, True)
        source = base.execute(candidate, symbols, built['compiled_sizes'], case, False)
        assert original == source, dict(case=case, original=original, source=source)
        count += 1
        key = hex(case['entry'])
        by_entry[key] = by_entry.get(key, 0) + 1
        rows.append(dict(case=case, result=original))
    report = dict(scope='Finite original/source ENG1 spatial-query replay in Unicorn. ENG1 0x2aea0 is bounded to synthetic 0..8-entry worklists and the listed coordinate/limit cases; worklist capacity and data ownership are not established.',
                  compiler=compiler, all_equal=True, case_count=count, by_entry=by_entry,
                  cases_sha256=hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
                  build=built,
                  limitations=['The 0x2b5e0 bounds service is a recording fixture stub and is outside this target classification.',
                               'The synthetic worklist exercises tested slots only; no production capacity or matching acceptance is claimed.'])
    (out / 'cases.json').write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(compiler=compiler, cases=count, by_entry=by_entry, all_equal=True,
                         compiler_calls=built['compiler_calls'])))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_compiler_arguments(parser)
    parser.add_argument('--output', type=Path, default=ROOT / 'work/px22/spatial_queries')
    args = parser.parse_args()
    status = dispatch_both(args, 'report.json')
    if status is not None:
        return status
    out = args.output.resolve()
    if not out.is_relative_to((ROOT / 'work').resolve()):
        parser.error('Output must remain under repository work/')
    out.mkdir(parents=True, exist_ok=True)
    return run_one(out, args.compiler)


if __name__ == '__main__':
    raise SystemExit(main())


