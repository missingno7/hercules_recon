"""Freshly pin both complete peer contributions and source/include context."""
import json
import shutil
import sys
from audit import ROOT, OUT, sha, save
sys.path.insert(0,str(ROOT/'scripts'))
from match import compile_source, compile_inputs, verify_toolchain, DEFAULT_TOOLCHAIN
from coff import COFF
from masked import masked_compare
from similar import masked_identity


def run():
    flags=['/O2','/I'+str(ROOT/'src/eng1')]
    row=next(r for r in json.loads((ROOT/'recovery.json').read_bytes())['functions'] if r['id']=='eng1.dispatch_local_156a0')
    builds=[];parts=[]
    for source in [ROOT/row['source'],OUT/'candidate/simulation_iteration.c']:
        inputs={str(p):h for p,h in compile_inputs(source,flags,DEFAULT_TOOLCHAIN).items()}
        obj,command=compile_source(source,flags)
        try:
            part=COFF(obj).function(row['symbol']);parts.append(part)
            result=masked_compare(obj,row['symbol'],ROOT/row['target'],int(row['rva'],0),row['size'])
            mask=masked_identity(obj,row['symbol'])
            assert result['masked_equal'] and mask==row['proof']['masked_sha256']
            builds.append(dict(source=source.relative_to(ROOT).as_posix(),source_sha256=sha(source.read_bytes()),
                inputs=inputs,command=command,object_sha256=sha(obj.read_bytes()),
                contribution_size=len(part['data']),contribution_sha256=sha(part['data']),
                ordered_relocations=part['relocations'],masked_sha256=mask,masked_equal=True))
        finally:
            target=obj.parent.resolve();assert target.is_relative_to((ROOT/'build/match').resolve());shutil.rmtree(target)
    assert parts[0]['data']==parts[1]['data'] and parts[0]['relocations']==parts[1]['relocations']
    save('candidate_preservation.json',dict(schema=1,compiler_calls=2,earlier_unhashed_control_compiler_calls=2,
        row=row['id'],toolchain=verify_toolchain(DEFAULT_TOOLCHAIN),
        complete_contribution_equal=True,ordered_relocations_equal=True,builds=builds,
        scope='Complete existing224-byte masked peer contribution preserved. No new function or reference acceptance.'))
    print('Pinned complete masked peer preserved; two fresh compiles')


if __name__=='__main__':run()
