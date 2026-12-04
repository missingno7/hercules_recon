import json,copy,subprocess,sys
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"recovery.json").is_file())
LANE=Path(__file__).resolve().parent
fixture=json.loads((LANE/'spec_call.json').read_text())
fixture.pop('_fixture_gen',None)
fixture['family']='pkau_slot388_argument2_highword_regression'
fixture['scope']='Original host 0xbf20 with a populated 16-entry synthetic bank table and one 0x200-byte bank prefix. For each low-WORD program {0,1,127,128,65535}, vary the incoming upper WORD over {0,0x5007,0xffff}. The live path reads only AX at 0xbf38, checks AX, then sign-extends AX at 0xbf50. The reached host_0c160 loads the voice DWORD at 0xc168 but reduces it with movsx eax,cx at 0xc174; volumes use WORD reads at 0xc16c/0xc177. Recording observes those effective widths. No production capacity is inferred.'
fixture['regions'][0]['writes']=[[0,'u32',0x50080000]]
fixture['regions'].append(dict(name='populated_bank_prefix_200',va='0x50080000',size=0x200,kind='buffer',initial={'fill':0},writable=True,writes=[[0x44,'u16',5],[0x46,'u16',6],[0x142,'u16',132],[0x144,'u8',96],[0x145,'u8',100],[0x1c3,'u8',110]]))
fixture['stubs']['host_0c160']['args']=['u16','u16','u16']
for policy in fixture['stubs'].values():
    policy['observe']=[r['name'] for r in fixture['regions']]
    policy['observe_sha256']=True
fixture['cases']=[dict(name=f'program_{low:04x}_upper_{high:04x}',entry='exe.host_0bf20',args=[0,(high<<16)|low,0,60,0,40,60],returns=['eax:u16'],pop=0) for low in (0,1,127,128,0xffff) for high in (0,0x5007,0xffff)]
fixture['random_cases']=[]
spec=ROOT/'work/pkau/replay/spec_slot388_highword.json'
spec.parent.mkdir(parents=True,exist_ok=True)
spec.write_bytes((json.dumps(fixture,indent=2)+'\n').encode())
results=[]
for mode,suffix in [('vc5','vc5'),('modern-msvc','ms')]:
    output=ROOT/'work/pkau/replay'/('slot388_highword_'+suffix+'.json')
    p=subprocess.run([sys.executable,str(LANE/'replay.py'),'exe.host_0bf20',str(spec),mode,str(output)],cwd=ROOT,capture_output=True,text=True,timeout=290)
    assert p.returncode==0,p.stdout+p.stderr
    r=json.loads(output.read_text());assert r['passed']==r['cases_run']==15 and r['first_divergence'] is None
    for low in (0,1,127,128,0xffff):
        cases=[c for c in r['cases'] if c['case'].startswith(f'program_{low:04x}_')]
        for side in ('original','candidate'):
            assert all(c[side]==cases[0][side] for c in cases),f'{mode} {low} {side}'
    results.append(dict(compiler=mode,cases=15,passed=15,upper_word_invariance=True,compiler_calls=r['compiler_calls'],report=output.relative_to(ROOT).as_posix()))
    print(json.dumps(results[-1]),flush=True)
(ROOT/'work/pkau/replay/highword_regression.json').write_bytes((json.dumps(results,indent=2)+'\n').encode())
