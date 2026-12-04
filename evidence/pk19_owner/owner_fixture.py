import sys,os,json,hashlib,inspect,importlib.util,subprocess
from pathlib import Path
R=Path('.').resolve();L=R/'work/pk19_owner';sys.path[:0]=[str(R/'scripts'),'C:/tools/hercules/python','C:/tools/hercules/renderer-oracle-python']
import match,differential
from coff import COFF
os.environ['HERCULES_COMPILE_METRICS_DIR']='work/pk19_owner/compiler_events'
sp=importlib.util.spec_from_file_location('pk19_fixture',R/'evidence/pk19/resource_fixture.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);m.ORACLE=Path('D:/Prog/hercules_recon/assets/pc/HERCULES/ENG1.DLL');m.DATA['g_resource_rebind_state_70d5c']=0x70d5c;m.DATA['g_resource_root']=0x70ed4
m.SERVICES['eng1_incomplete_behavior']=(0x55000000,2)
import struct
oldrelocate=m.relocate
bundle={}
def linked(c,sym):
 global bundle
 functions=[x['name']for x in c.symbols.values()if x['section']>0 and x['type']&0x20]
 internal={name:m.CODE+0x1000*(i+1)for i,name in enumerate(functions)if name!=sym};internal[sym]=m.CODE
 segments=[];locations={};cursor=m.CODE+0xc000
 for n,sec in enumerate(c.sections,1):
  if sec['name'] in ['.rdata','.data'] and sec['size']:
   locations[n]=cursor;cursor+=(sec['size']+15)&~15;segments.append((cursor-((sec['size']+15)&~15),sec))
 for symbol in c.symbols.values():
  if symbol['section'] in locations:internal[symbol['name']]=locations[symbol['section']]+symbol['value']
 def reloc(sec,at):
  raw=bytearray(sec['data'])
  for rel in sec['relocations']:
   dest=internal.get(rel['symbol']) or m.resolve(rel['symbol']);off=rel['offset'];assert rel['type']in[6,20]
   value=struct.unpack_from('<I',raw,off)[0]+dest-(at+off+4 if rel['type']==20 else 0);struct.pack_into('<I',raw,off,value&0xffffffff)
  return bytes(raw)
 bundle={internal[name]:reloc(c.function(name),internal[name])for name in functions}
 bundle.update({at:reloc(sec,at)for at,sec in segments})
 return bundle[m.CODE]
m.linked=linked;m.bundle=bundle
text=inspect.getsource(m.execute)
a="source,sym,rv,n=TARGETS[kind];internal={'_resource_select_group':CODE+0x1000} if kind=='blob'else {};raw=relocate(c,sym,internal) if c else None"
b="source,sym,rv,n=TARGETS[kind];raw=linked(c,sym) if c else None"
assert a in text;text=text.replace(a,b)
text=text.replace("if raw:u.mem_write(CODE,raw)\n if c and kind=='blob':u.mem_write(CODE+0x1000,relocate(c,'_resource_select_group'))","if c:\n  for at,data in linked.__globals__['bundle'].items():u.mem_write(at,data)")
text=text.replace("CODE<=at<CODE+len(raw) or kind=='blob' and CODE+0x1000<=at<CODE+0x1100","any(lo<=at<lo+len(data)for lo,data in linked.__globals__['bundle'].items())")
exec(compile(text,'<pk19 owner fixture execution>','exec'),m.__dict__)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):Path(p).write_bytes((json.dumps(v,indent=2)+'\n').encode())
vc5,cmd=match.compile_source(R/'src/shared/resource_rebind.c',['/O2']);pins={};tool=differential.modern_toolchain(pins);modern=L/'modern_rebind.obj';co,mc=differential.modern_object((R/'src/shared/resource_rebind.c').resolve(),(R/'src/shared/resource_rebind.c').resolve(),modern,pins)
# No local stack arrays/security instrumentation occur in these entries.
cases=[x for x in m.cases()if x['kind']in['select','rows','blob']]
cases.append(dict(kind='select',name='count127_live',count=127,args=[0]))
cases.append(dict(kind='select',name='pointer_reload',count=3,root_count=20,args=[20],reload_alias=True))
setup=m.setup
def newsetup(u,c):
 args=setup(u,c)
 if c.get('reload_alias'):
  m.put(u,m.a(0x70d5c)+20*4,m.D+0x2000);m.word(u,m.D+10,-4)
 return args
m.setup=newsetup
out=[]
for case in cases:
 native=m.execute(case['kind'],case);rec=dict(case=case,native=m.summarize(native),compilers={})
 for compiler,c in [('vc5',COFF(vc5)),('modern-msvc',co)]:
  source=m.execute(case['kind'],case,c);rec['compilers'][compiler]=dict(equal=native==source,source=m.summarize(source));print(case['kind'],case['name'],compiler,native==source,flush=True)
 out.append(rec)
 dump(L/'owner_fixture.json',dict(oracle_sha256=sha(m.ORACLE),source_sha256=sha(R/'src/shared/resource_rebind.c'),header_sha256={n:sha(R/n)for n in['src/eng1/group_layouts.h','src/eng1/resource_runtime_data.h']},vc5=dict(command=cmd,object_sha256=sha(vc5)),modern=dict(toolchain=tool,command=mc,object_sha256=sha(modern),inputs={str(k):v for k,v in pins.items()}),cases=out,all_equal=all(v['equal']for c in out for v in c['compilers'].values())))
