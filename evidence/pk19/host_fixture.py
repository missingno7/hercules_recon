"""Reuse existing host file/archive generators, freshly check targeted contributions.
Only interpreted x86 with modeled I/O; no original host process is launched.
"""
import sys,os,json,copy,subprocess,hashlib,importlib,inspect,types
from pathlib import Path
R=next(p for p in Path(__file__).resolve().parents if(p/'scripts/match.py').is_file());L=R/'work/pk19'
sys.path[:0]=[str(R/'scripts'),'C:/tools/hercules/python','C:/tools/hercules/renderer-oracle-python']
import match,differential
from coff import COFF
os.environ['HERCULES_COMPILE_METRICS_DIR']='work/pk19/compiler_events'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
dump=lambda p,v:Path(p).write_text(json.dumps(v,indent=2)+'\n')
cached={x['source']:x for x in json.loads((L/'diagnostics.json').read_bytes())['builds']if'error'not in x}
def compile_source(p,flags):
 key=Path(p).resolve().relative_to(R).as_posix();x=cached.get(key)
 if x and x['source_sha256']==sha(p) and Path(x['object']).is_file():return Path(x['object']),x['command']
 return match.compile_source(p,flags)
pins={};tool=differential.modern_toolchain(pins);modern_calls=0
def modern(p):
 global modern_calls
 p=Path(p);obj=L/('host_modern_'+p.stem+'.obj');vc=differential.MODERN_CL.parents[3]
 cmd=[str(differential.MODERN_CL),'/nologo','/c','/O2','/Gy','/GS-','/D_NO_CRT_STDIO_INLINE','/TC',*[('/I'+str(q))for q in[vc/'include',vc/'atlmfc/include',differential.MODERN_SDK/'um',differential.MODERN_SDK/'shared',differential.MODERN_SDK/'ucrt',p.parent]],'/Fo'+str(obj),str(p)]
 deps=obj.with_suffix('.deps.json');cmd[1:1]=['/sourceDependencies',str(deps)];env=os.environ.copy()
 for k in['CL','_CL_','INCLUDE','LIB']:env.pop(k,None)
 modern_calls+=1;r=subprocess.run(cmd,cwd=L,env=env,capture_output=True,timeout=60);assert r.returncode==0,(r.stdout+r.stderr).decode(errors='replace')
 dep_pins={str(Path(k).resolve()):sha(k) for k in json.loads(deps.read_text(encoding='utf-8-sig'))['Data']['Includes']};pins.update({Path(k):v for k,v in dep_pins.items()})
 event_dir=L/'modern_events';event_dir.mkdir(exist_ok=True);dump(event_dir/(str(__import__('time').time_ns())+'.json'),dict(source=str(p),command=cmd,returncode=r.returncode))
 return dict(source=str(p),source_sha256=sha(p),object=str(obj),object_sha256=sha(obj),command=cmd,includes=dep_pins)
if __name__=='__main__':
 sys.argv=['host_fixture','--output',str(L/'host_callbacks')]
 h=importlib.import_module('host_file_callbacks_differential');h.compile_source=compile_source
 text=inspect.getsource(h.execute)
 text=text.replace(' trace=[];counts={}'," def boundary():\n  return [hashlib.sha256(bytes(u.mem_read(at,n))).hexdigest() for at,n in [(TABLE,1000),(SCALAR,4),(FILENAME,512),(DEST,0x10000)]+[(at,SIZE)for at in CONTEXTS]]\n trace=[];counts={}")
 text=text.replace("event=dict(call='diagnostic',format=fmt)","event=dict(call='diagnostic',format=fmt,boundary_state=boundary())")
 text=text.replace('number=counts[role]\n',"number=counts[role]\n   trace.append(dict(boundary='before',role=role,state=boundary()))\n")
 text=text.replace('effect(role);pc=',"effect(role);trace.append(dict(boundary='after',role=role,state=boundary()));pc=")
 exec(compile(text,'<pk19 call-boundary instrumentation>','exec'),h.__dict__)
 b=h.build(h.args.source.resolve(),h.args.formats.resolve(),L/'host_callbacks/build');plan=h.prepare(b);cases=[]
 for s in h.scenarios():
  if s['role']not in['open_only','async','progress','length','pipeline']:continue
  n=h.execute(True,b,plan,s);v=h.execute(False,b,plan,s);assert n==v,s
  cases.append(dict(scenario=s,native=n,vc5_equal=True))
 report=dict(scope=__doc__,build=b,modern_toolchain=tool,case_count=len(cases),cases=cases)
 try:
  mb=copy.deepcopy(b)
  for i,x in enumerate(mb['compiles'][:6]):mb['compiles'][i]=modern(x['source'])
  for x in mb['measurements']:
   co=next(COFF(z['object'])for z in mb['compiles'][:6]if any(t['name']==x['symbol']and t['section']>0 for t in COFF(z['object']).symbols.values()))
   x['compiled_size']=co.function(x['symbol'])['size']
  mp=h.prepare(mb)
  for case in cases:
   v=h.execute(False,mb,mp,case['scenario']);case['modern_equal']=v==case['native']
   if not case['modern_equal']:case['modern']=v
  report['modern_build']=mb
 except Exception as e:report['modern_blocker']=repr(e)
 report['modern_calls']=modern_calls;report['modern_inputs']={str(k):v for k,v in pins.items()};dump(L/'host_callbacks.json',report);print(dict(cases=len(cases),modern_blocker=report.get('modern_blocker')))
 # Archive normalizer + seek: existing pipeline fixture, read-only actual FS.
 h=types.ModuleType('pk19_archive_adapter');original=R/'scripts/host_archive_pipeline_differential.py';h.__file__=str(original)
 old_text=original.read_text();new_text=old_text.replace("['src/pc/archive_storage.c']","['calibration/archive_storage.c']");assert old_text!=new_text
 exec(compile(new_text,str(original),'exec'),h.__dict__);h.compile_source=compile_source
 oracle=Path('D:/Prog/hercules_recon/work/discs/pc_install/HERCULES.EXE');archive=(R/'assets/pc/HERCULES/HERCULES.FS').read_bytes();b=h.build(oracle,L/'archive/build');plan=h.prepare(b);cases=[]
 for s in h.scenarios(archive)[0]:
  n=h.execute(True,b,plan,oracle,archive,s);v=h.execute(False,b,plan,oracle,archive,s);assert n==v,s
  cases.append(dict(scenario=s,native=n,vc5_equal=True))
 dump(L/'archive.json',dict(scope=__doc__,build=b,case_count=len(cases),cases=cases,modern_blocker='Existing archive linker assumes VC5 inlined CRT copy and its declared library extraction; modern CRT/SIMD and local constant data require a separate supported link profile.'))
 print(dict(archive_cases=len(cases)))
