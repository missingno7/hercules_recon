"""Fixture-only config row adapter around the unchanged shared bounded interpreter."""
import argparse, inspect, json, os, sys, tempfile
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'recovery.json').is_file())
sys.path[:0] = [str(ROOT/'scripts'), 'C:/tools/hercules/python', 'C:/tools/hercules/renderer-oracle-python']
import differential as d

def adapt():
    # Config-only functions are not accepted ledger entries. Their exact config
    # records and independently reviewed native extents travel in each fixture.
    source = inspect.getsource(d.run)
    old = 'rows = [ledger[name] for name in ids]'
    new = 'rows = [ledger[name] if name in ledger else spec["fixture_rows"][name] for name in ids]'
    assert source.count(old) == 1
    exec(compile(source.replace(old,new), d.__file__, 'exec'), d.__dict__)

def main():
    p=argparse.ArgumentParser(); p.add_argument('fixture',type=Path); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--compiler',default='both'); p.add_argument('--source-override',action='append',default=[]); a=p.parse_args()
    adapt(); a.output.parent.mkdir(parents=True,exist_ok=True)
    fixture=a.fixture.resolve(); spec=json.loads(fixture.read_bytes())
    pins={str(Path(__file__).resolve()):d.file_digest(Path(__file__)),str(ROOT/'config/eng1/sources.json'):d.file_digest(ROOT/'config/eng1/sources.json')}
    os.environ['HERCULES_COMPILE_METRICS_DIR']=str(ROOT/'work/px16/compiler_events')
    (ROOT/'work/px16').mkdir(parents=True,exist_ok=True)
    extraction=None
    try:
        with tempfile.TemporaryDirectory(prefix='replay-',dir=ROOT/'work/px16') as scratch:
            if spec.get('fixture_extract'):
                from refinery_forms import function_text
                pins[str(ROOT/'scripts/refinery_forms.py')]=d.file_digest(ROOT/'scripts/refinery_forms.py')
                x=spec['fixture_extract']; canonical=ROOT/x['source']; text=canonical.read_text()
                bodies={name:function_text(text,name) for name in x['functions']}
                payload=text[:text.index(x['prefix_end'])]+'\n'+x['declarations']+'\n'+'\n\n'.join(bodies.values())+'\n'
                extracted=Path(scratch)/'exact_target_texts.c'; extracted.write_bytes(payload.encode())
                assert all(function_text(payload,k)==v for k,v in bodies.items())
                a.source_override.append(x['source']+'='+extracted.relative_to(ROOT).as_posix())
                extraction={'canonical_sha256':d.file_digest(canonical),'extracted_sha256':d.file_digest(extracted),'functions':{k:d.digest(v.encode()) for k,v in bodies.items()},'scope':'Exact target function texts and canonical prefix; external helper body omitted to hold the observed call boundary fixed.'}
            r=d.run(spec['family'],fixture,Path(scratch),Path('D:/Prog/hercules_recon'),a.compiler,a.source_override)
        r['config_row_adapter']={'scope':'Fixture metadata only; no ledger writes or acceptance', 'pins':pins,'rows':spec.get('fixture_rows',{})}
        r['fixture_extraction']=extraction
        assert all(d.file_digest(Path(k))==v for k,v in pins.items())
    except Exception as e:
        r={'error':type(e).__name__+': '+str(e),'pins':pins}
    a.output.write_bytes((json.dumps(r,indent=2)+'\n').encode())
    print(json.dumps({k:r.get(k) for k in ['passed','cases_run','first_divergence','error','compiler_calls']}))
    if 'compilers' in r:
        print(json.dumps({k:{n:v.get(n) for n in ['passed','cases_run','first_divergence','error','compiler_calls']} for k,v in r['compilers'].items()}))
if __name__=='__main__':main()
