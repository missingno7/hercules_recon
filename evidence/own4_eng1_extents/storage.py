"""Fresh source storage checks, expressly without native allocation endpoints."""
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import env
from match import compile_inputs, compile_source, DEFAULT_TOOLCHAIN, verify_toolchain
from coff import COFF
from pe import PE
from zero_storage import verify_common, verify_native
from resource_data_evidence import audit as resource_audit
from audit import sha, write


def run():
    native=json.loads((ROOT/'evidence/own4_eng1_extents/native_accesses.json').read_bytes())
    old=json.loads((ROOT/'evidence/own1_eng1/native_accesses.json').read_bytes())
    profiles={o['id']:(o['source'],o['symbol'],o['declared_size']) for o in old['owners']}
    profiles.update({'ENG1:6ef88':('src/eng1/setup_shared_state.c','_g_eng1_setup_dword_6ef88',4),
                     'ENG1:70d04':('src/eng1/camera_storage.c','_g_camera_adjust_y_70d04',2)})
    pe=PE(ROOT/'assets/pc/HERCULES/ENG1.DLL')
    builds=[]; cells=[]
    for source in sorted({p[0] for p in profiles.values()}):
        path=ROOT/source; flags=['/O2']
        inputs={str(p):h for p,h in compile_inputs(path,flags,DEFAULT_TOOLCHAIN).items()}
        obj,command=compile_source(path,flags)
        try:
            coff=COFF(obj)
            builds.append(dict(source=source, source_sha256=sha(path.read_bytes()),inputs=inputs,
                command=command,object_sha256=sha(obj.read_bytes()),
                common_objects=[dict(name=s['name'],size=s['value']) for s in coff.symbols.values() if s['storage']==2 and s['section']==0 and s['value']>0]))
            for oid,(src,symbol,size) in profiles.items():
                if src != source: continue
                sym=verify_common(obj,symbol,size)
                owner=next(o for o in native['owners'] if o['id']==oid)
                use=next(a for a in owner['accesses'] if a['instruction'].startswith('mov ') and a['kind']=='memory' and a['width']<=size and not a['base'] and not a['index'])
                identity=dict(rva=int(use['rva'],16),size=use['size'],operand=use['operand'],sha256=sha(bytes.fromhex(use['bytes'])))
                check=verify_native(pe,int(owner['rva'],16),size,identity,0,0)
                cells.append(dict(id=oid,symbol=symbol,source=source,compiled_common_size=sym['value'],
                                  native_zero_check=check,identity=identity,exact_native_extent=None,
                                  blocker='C COMMON symbols have declared sizes but no original TU contribution or native allocation end. This is not member-owner acceptance.'))
        finally:
            target=obj.parent.resolve()
            assert target.is_relative_to((ROOT/'build/match').resolve())
            shutil.rmtree(target)
    resource=resource_audit()
    obj=ROOT/resource['object'];target=obj.parent.resolve()
    assert target.is_relative_to((ROOT/'build/match').resolve())
    shutil.rmtree(target)
    write('storage_checks.json',dict(schema=1,compiler_calls=len(builds)+1,toolchain=verify_toolchain(DEFAULT_TOOLCHAIN),
          scope='Fresh full canonical data-unit compilation; exact COMMON sizes and native independent zero witnesses, plus initialized resource payload. Native allocation endpoints remain unproved.',
          builds=builds,cells=cells,resource_payload=resource))
    print(json.dumps(dict(compiler_calls=len(builds)+1,cells=len(cells),resource_rows=resource['rows'])))


if __name__=='__main__':run()
