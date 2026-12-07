"""Compile complete data units and compare candidate storage, without repinning."""
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
import env
from coff import COFF
from match import compile_source, compile_inputs, DEFAULT_TOOLCHAIN, verify_toolchain
from resource_data_evidence import audit as resource_audit
from audit import sha, write


def signature(obj):
    c = COFF(obj)
    def target(name):
        rows = [s for s in c.symbols.values() if s['name'] == name]
        assert len(rows) == 1, (name, rows)
        s = rows[0]
        # Local string/compiler label spellings can move after declarations;
        # their actual section+offset referent must remain byte-identical.
        if s['section'] > 0 and not name.startswith('_'):
            return ['local', s['section'], s['value']]
        return [s['name'], s['section'], s['value'], s['type'], s['storage']]
    return dict(sections=[dict(name=s['name'], size=s['size'], flags=s['flags'], sha256=sha(s['data']),
        relocations=[dict(offset=r['offset'], type=r['type'], target=target(r['symbol'])) for r in s['relocations']])
        for s in c.sections], commons=sorted([s['name'], s['value']] for s in c.symbols.values()
        if s['section'] == 0 and s['storage'] == 2 and s['value'] > 0),
        functions=sorted(s['name'] for s in c.symbols.values() if s['type'] & 0x20 and s['section'] > 0))


def summarize(storage):
    return dict(complete_storage_sha256=sha(json.dumps(storage, sort_keys=True, separators=(',', ':')).encode()),
        sections=[dict(name=s['name'], size=s['size'], flags=s['flags'], sha256=s['sha256'],
            relocation_count=len(s['relocations']),
            ordered_relocations_sha256=sha(json.dumps(s['relocations'], sort_keys=True, separators=(',', ':')).encode()))
            for s in storage['sections']], commons=storage['commons'], functions=storage['functions'])


def run():
    builds = []
    for source in ['src/eng1/actor_storage.c', 'src/eng1/frame_data.c', 'src/shared/resource_data.c']:
        candidate = ROOT / 'work/own6/package/candidates' / source
        pair = []
        for path in [ROOT / source, candidate]:
            flags = ['/O2', '/I' + str((ROOT / source).parent)]
            inputs = {str(p): h for p, h in compile_inputs(path, flags, DEFAULT_TOOLCHAIN).items()}
            obj, command = compile_source(path, flags)
            try:
                pair.append(dict(source=str(path.relative_to(ROOT)), source_sha256=sha(path.read_bytes()),
                    inputs=inputs, command=command, object_sha256=sha(obj.read_bytes()),
                    storage=signature(obj)))
            finally:
                scratch = obj.parent.resolve()
                assert scratch.is_relative_to((ROOT / 'build/match').resolve())
                shutil.rmtree(scratch)
        assert pair[0]['storage'] == pair[1]['storage'], source
        assert not pair[0]['storage']['functions'], source
        for item in pair:
            item['storage'] = summarize(item['storage'])
        builds.append(dict(source=source, same_complete_storage=True, builds=pair))
    resource = resource_audit()
    obj = ROOT / resource['object']
    scratch = obj.parent.resolve()
    assert scratch.is_relative_to((ROOT / 'build/match').resolve())
    shutil.rmtree(scratch)
    # This fixture tests the canonical projection direction. The reverse
    # historical alias is intentionally not forced into this source profile.
    probe = ROOT / 'work/own6/owner_type_probe.cpp'
    probe.write_bytes(b'extern "C" {\n#include "actor_pool_owner.h"\n#include "actor_region.h"\n'
        b'#define g_frame_owner_72860 g_normal_actor_pool\n#include "cluster_view.h"\n'
        b'typedef char normal_stride[sizeof(Actor)==0x134?1:-1];\n'
        b'typedef char cluster_stride[sizeof(ClusterActor)==0x134?1:-1];\n'
        b'Actor *read_owner(void) { return g_normal_actor_pool; }\n'
        b'ClusterActor *read_view(void) { return g_frame_owner_72860; }\n}\n')
    obj, command = compile_source(probe, ['/O2', '/I' + str(ROOT / 'src/eng1')])
    try:
        type_probe = dict(source=str(probe.relative_to(ROOT)), source_sha256=sha(probe.read_bytes()),
            command=command, object_sha256=sha(obj.read_bytes()), storage=signature(obj),
            passed=True, domain='Actor owner and ClusterActor consumer compile together; both observed element views have stride0x134. No original typedef or allocation-boundary claim.')
    finally:
        scratch = obj.parent.resolve()
        assert scratch.is_relative_to((ROOT / 'build/match').resolve())
        shutil.rmtree(scratch)
    report = dict(schema=1, compiler_calls=8, toolchain=verify_toolchain(DEFAULT_TOOLCHAIN),
        scope='Whole data-unit storage parity and fresh native initialized-content audit; candidate definitions are integration inputs, not published acceptance.',
        builds=builds, native_resource_payload=resource, owner_type_probe=type_probe)
    write('candidate_storage.json', report)
    print(json.dumps(dict(compiler_calls=8, storage_pairs=len(builds), resource_records=resource['rows'], owner_type_probe=True)))


if __name__ == '__main__':
    run()
