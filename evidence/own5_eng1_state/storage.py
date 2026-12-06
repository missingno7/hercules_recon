"""Fresh typed source storage and loader-zero footprint checks, not exact endpoints."""
import json
import shutil
import sys
from audit import ROOT, OUT, CELLS, sha, save
sys.path.insert(0,str(ROOT/'scripts'))
from match import compile_source, compile_inputs, DEFAULT_TOOLCHAIN, verify_toolchain
from zero_storage import verify_common, verify_native


def run():
    native=json.loads((OUT/'native_accesses.json').read_bytes())
    from pe import PE
    pe=PE(ROOT/'assets/pc/HERCULES/ENG1.DLL')
    builds=[];owners=[]
    for source in sorted({c[3] for c in CELLS.values()}):
        path=ROOT/source
        inputs={str(p):h for p,h in compile_inputs(path,['/O2'],DEFAULT_TOOLCHAIN).items()}
        obj,command=compile_source(path,['/O2'])
        try:
            builds.append(dict(source=source,source_sha256=sha(path.read_bytes()),inputs=inputs,
                command=command,object_sha256=sha(obj.read_bytes())))
            for at,(symbol,width,ctype,src) in CELLS.items():
                if src!=source:continue
                verify_common(obj,'_'+symbol,width)
                owner=next(o for o in native['owners'] if o['rva']==hex(at))
                use=next(a for a in owner['accesses'] if a['kind']=='memory' and a['width']<=width
                    and a['instruction'].startswith('mov ') and not a['base'] and not a['index'])
                anchor=dict(rva=int(use['rva'],16),size=use['size'],operand=use['operand'],sha256=use['sha256'])
                zero=verify_native(pe,at,width,anchor,0,0)
                owners.append(dict(symbol='_'+symbol,rva=hex(at),size=width,source=source,
                    source_sha256=sha(path.read_bytes()),kind='zero',storage='COMMON',element_type=ctype,
                    source_storage_size=width,native_extent_claim='minimum accessed view',exact_native_extent=None,
                    evidence='Decoded original operands and independent PE loader-zero mapping; original C allocation/grouping remains unknown.',
                    payload_sha256=sha(bytes(width)),native_witnesses=[anchor],native_zero_check=zero,
                    access_inventory='evidence/own5_eng1_state/native_accesses.json',
                    acceptance='No new reference/member-owner acceptance; not an original allocation certificate.'))
        finally:
            target=obj.parent.resolve();assert target.is_relative_to((ROOT/'build/match').resolve());shutil.rmtree(target)
    save('owners.json',dict(schema=1,scope='Typed existing source storage and minimum original scalar views. No new complete-owner/member binding.',
        oracle={'path':'assets/pc/HERCULES/ENG1.DLL','sha256':sha(pe.data)},
        toolchain=verify_toolchain(DEFAULT_TOOLCHAIN),compiler_calls=len(builds),builds=builds,owners=owners))
    print(len(owners),'cells',len(builds),'compiler calls')


if __name__=='__main__':run()
