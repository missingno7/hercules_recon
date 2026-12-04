"""Finite PC resource comparisons; original x86 interpreted, no game/OS execution.

External services are explicit models. Source COFF references receive ordinary
relocations into the native data coordinate system. Full writable module data
and synthetic buffers are compared at calls and return; stack layout is ignored.
"""
import sys,os,json,hashlib,struct,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]; L=R/'work/pk19'
sys.path[:0]=[str(R/'scripts'),'C:/tools/hercules/python','C:/tools/hercules/renderer-oracle-python']
import match,differential
from coff import COFF
from pe import PE
from title_behavioral import context_files
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
os.environ['HERCULES_COMPILE_METRICS_DIR']='work/pk19/compiler_events'
B=0x10000000; D=0x61000000; S=0x63000000; SP=S+0x8000; STOP=S+0xf000; CODE=0x20000000
ORACLE=R/'assets/pc/HERCULES/ENG1.DLL'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
pack=lambda v:struct.pack('<I',v&0xffffffff)
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n')
def rd(u,a):return struct.unpack('<I',u.mem_read(a,4))[0]
def put(u,a,v):u.mem_write(a,pack(v))
def word(u,a,v):u.mem_write(a,struct.pack('<H',v&65535))
def byte(u,a,v):u.mem_write(a,bytes([v&255]))
def a(rv):return B+rv
DATA={'g_actor_resources':0x5cee0,'g_active_resource_record':0x72864,'g_resource_context':0x70f24,'g_engine_interface':0x70f20,'g_actor_link_rows':0x72880,'g_mode_lookup_5df0b':0x5df0b,'g_loading_resource':0x4d7f8,'g_reported_total_bytes':0x6ee6c,'g_resource_start_tick':0x6ee70,'g_resource_suffix':0x4d914,'g_provider_bad_id_format':0x4d924,'g_camera_x_70ca0':0x70ca0,'g_frame_global_734f4':0x734f4,'g_frame_transition_flag_5ce48':0x5ce48,'g_frame_setup_callback_58a60':0x58a60,'eng1_descriptor_rows_5a690':0x5a690,'g_group_cumulative_70e4c':0x70e4c}
SERVICES={'dbg_printf':(0x1000,2),'resource_file_length':(0x2c2f0,2),'resource_allocate':(0x2c3c0,3),'resource_reclaim':(0x1f6a0,1),'resource_load_async':(0x2c230,5),'resource_load_sync':(0x2c390,4),'resource_cancel':(0x3870,1),'resource_load_complete':(0x3810,0),'resource_load_failed':(0x3830,0),'title_0c330':(0x2c2d0,1),'title_0c450':(0x2c3c0,3),'title_0c2a0':(0x2c230,5),'title_0c300':(0x2c280,0),'title_0c890':(0x2c7f0,2),'eng1_target_02c400':(0x2c400,2),'eng1_target_02c4f0':(0x2c4f0,1),'eng1_target_02c480':(0x2c480,2),'dispatch_local_1fb90':(0x1fb90,0),'dispatch_local_1fc60':(0x1fc60,0),'resource_select_group':(0x20830,1),'resource_rebuild_group_rows':(0x208f0,0)}
TARGETS={'provider':('src/shared/resource_provider.c','_resource_provider',0x3540,528),'links':('src/eng1/resource_link_initialization.c','_eng1_target_039b0',0x39b0,160),'loader':('src/eng1/resource_completion.c','_dispatch_local_1f9e0',0x1f9e0,432),'complete':('src/eng1/resource_completion.c','_dispatch_local_1fb90',0x1fb90,208),'upload':('src/eng1/resource_completion.c','_dispatch_local_1fc90',0x1fc90,144),'blob':('src/shared/resource_rebind.c','_resource_rebuild_blob',0x20670,448),'select':('src/shared/resource_rebind.c','_resource_select_group',0x20830,192),'rows':('src/shared/resource_rebind.c','_resource_rebuild_group_rows',0x208f0,160)}
DATA['g_resource_root']=0x70ed4
def resolve(name):
 if name.startswith('_'):name=name[1:]
 if name in DATA:return a(DATA[name])
 if name in SERVICES:return a(SERVICES[name][0])
 import re
 m=re.search(r'_([0-9a-f]{5})$',name)
 if m:return a(int(m[1],16))
 raise ValueError('Unbound source reference '+name)
def relocate(c,symbol,internal=None):
 sec=c.function(symbol); raw=bytearray(sec['data'])
 for r in sec['relocations']:
  target=(internal or {}).get(r['symbol']) or resolve(r['symbol']);off=r['offset'];assert r['type'] in (6,20)
  v=struct.unpack_from('<I',raw,off)[0]+target-(CODE+off+4 if r['type']==20 else 0)
  struct.pack_into('<I',raw,off,v&0xffffffff)
 return bytes(raw)
def snapshot(u):return bytes(u.mem_read(a(0x4d000),0x27000))+bytes(u.mem_read(D,0x10000))
def setup(u,case):
 kind=case['kind'];put(u,a(0x70f24),D+0x100);put(u,a(0x70ed4),D+0x2000)
 put(u,D+0x138,0x12345678);byte(u,a(0x70cfe),0);byte(u,a(0x70d01),0)
 put(u,a(0x734f4),D+0x500);put(u,D+0x500,0x78900000)
 put(u,a(0x70d48),D+0x4000);byte(u,a(0x70ecf),4);byte(u,a(0x5ce48),255)
 put(u,a(0x71e40),D+0x6000);word(u,D+0x4000,0x12);word(u,D+0x4002,2);word(u,D+0x4010,-2)
 if kind=='upload':
  for off,val in [(0x14,0x103),(0x18,0x207),(0x1c,0x444),(0x20,0x888)]:put(u,D+0x2000+off,val)
 elif kind=='links':u.mem_write(a(0x72880),bytes((i*37+case.get('seed',0))&255 for i in range(3072)))
 elif kind=='provider':
  row=a(0x5cee0);put(u,row,D+0x800);word(u,row+4,case.get('entries',2));put(u,row+8,case.get('length',0));word(u,row+16,case.get('state',0));put(u,a(0x72864),row)
  word(u,D+0x19c,case.get('mode',0));byte(u,D+0x1df,case.get('busy',0))
 elif kind=='loader':
  byte(u,a(0x70ecf),case.get('limit',4));word(u,D+0x4002,case.get('size',2));put(u,a(0x71e40),0 if case.get('empty') else D+0x6000)
 elif kind=='complete':
  byte(u,a(0x70c50),case.get('row',1));byte(u,a(0x5ce48),case.get('transition',255))
  for i in range(32):put(u,a(0x71e40)+i*4,D+0x6000+i*16 if i%3==0 else 0)
 elif kind=='select':
  row=D+0x2000;put(u,a(0x70d5c),row);byte(u,a(0x70ed0),case.get('root_count',1));byte(u,row,case.get('count',3));byte(u,row+2,2);word(u,row+4,0x1234);word(u,row+6,-2);word(u,row+10,-16)
  for i in range(32):put(u,row+12+i*4,0x10001+i)
  if case.get('alias')=='count':
   # Row sum 16 aliases count BYTE at 70ece, changing the loop bound.
   row=a(0x70e82);put(u,a(0x70d5c),row);byte(u,row,17);word(u,row+10,0)
   for i in range(16):put(u,row+12+i*4,0)
   # DWORD 16 aliases count, intentionally preserves initial low byte 17.
   put(u,row+12+16*4,17)
 elif kind=='rows':
  count=case.get('count',3);byte(u,a(0x70ece),count);word(u,a(0x70d14),case.get('width',2));block=D+0x6000
  if case.get('alias')=='offsets':block=a(0x70e0c)-2
  put(u,a(0x71e40),block);word(u,block,0x1234)
  for i in range(32):word(u,block+2+i*2,case.get('row_offset',i+1))
 elif kind=='blob':
  row=D+0x2000;count=case.get('count',1)
  byte(u,a(0x70cfe),127)
  for i,v in enumerate([count,2,3,4,5,6]):word(u,row+8+i*2,v)
  for i in range(2+count+4):put(u,row+0x24+i*4,0x100+i*4+3)
  put(u,row+0x2c,0x12345678)
 return case.get('args',[])
def execute(kind,case,c=None):
 pe=pefile.PE(str(ORACLE));u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(B,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(B,pe.get_memory_mapped_image());u.mem_map(D,0x10000);u.mem_map(S,0x10000);u.mem_map(CODE,0x10000)
 source,sym,rv,n=TARGETS[kind];internal={'_resource_select_group':CODE+0x1000} if kind=='blob'else {};raw=relocate(c,sym,internal) if c else None
 if raw:u.mem_write(CODE,raw)
 if c and kind=='blob':u.mem_write(CODE+0x1000,relocate(c,'_resource_select_group'))
 argv=setup(u,case);u.mem_write(SP,pack(STOP)+b''.join(pack(v)for v in argv));u.reg_write(UC_X86_REG_ESP,SP);u.reg_write(UC_X86_REG_EFLAGS,0x202)
 regs=[UC_X86_REG_EBX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP]
 for i,r in enumerate(regs):u.reg_write(r,0x11220000+i)
 events=[];boundaries=[];alloc_count=0;pending=[];bad=[];pc=CODE if c else a(rv)
 endpoints={a(v[0]):(k,v[1]) for k,v in SERVICES.items()}
 # Aliased wrappers have identical signatures; choose behavior by physical RVA.
 def hook(u,at,size,_):
  if at==STOP:u.emu_stop();return
  if at in endpoints and (c is not None or at!=a(rv)) and not(kind=='blob' and at==a(0x20830)):pending.append(at);u.emu_stop();return
  if not ((c is not None and (CODE<=at<CODE+len(raw) or kind=='blob' and CODE+0x1000<=at<CODE+0x1100)) or(c is None and (a(rv)<=at<a(rv+n) or kind=='blob' and a(0x20830)<=at<a(0x208f0)))):bad.append(hex(at));u.emu_stop()
 u.hook_add(UC_HOOK_CODE,hook)
 for _ in range(100):
  pending.clear()
  try:u.emu_start(pc,STOP,count=100000)
  except Exception as e:raise ValueError((kind,case,'source'if c else'native',hex(u.reg_read(UC_X86_REG_EIP)),str(e),{k:hex(u.reg_read(r))for k,r in [('eax',UC_X86_REG_EAX),('ecx',UC_X86_REG_ECX),('edx',UC_X86_REG_EDX)]})) from e
  if bad:raise ValueError(('unexpected code',bad,case))
  if u.reg_read(UC_X86_REG_EIP)==STOP:break
  if not pending:raise ValueError(('instruction cap',case))
  at=pending[-1];name,argc=endpoints[at];sp=u.reg_read(UC_X86_REG_ESP);args=[rd(u,sp+4+i*4)for i in range(argc)];effect={}
  if at==a(0x2c7f0):effect['rectangle']=bytes(u.mem_read(args[0],8)).hex();effect['texels']=args[1];args=[args[1]]
  before=snapshot(u);result=case.get('service_result',1)
  if at==a(0x2c3c0):
   alloc_count+=1;result=0 if alloc_count<=case.get('allocation_failures',0) else D+0x8000;put(u,args[0],result)
  if at==a(0x2c2f0):result=case.get('file_length',0x1234)
  if at==a(0x2c7f0) and case.get('move_root'):put(u,a(0x70ed4),D+0x2100)
  if at==a(0x20830) and case.get('mutate_selector'):byte(u,a(0x5ce48),2)
  if at==a(0x2c2f0) and case.get('move_active'):put(u,a(0x72864),a(0x5cee0)+20)
  events.append(dict(rva=hex(at-B),args=args,effect=effect,result=result));boundaries.append((before,snapshot(u)))
  pc=rd(u,sp);u.reg_write(UC_X86_REG_ESP,sp+4);u.reg_write(UC_X86_REG_EAX,result&0xffffffff);u.reg_write(UC_X86_REG_ECX,0xdeadbeef);u.reg_write(UC_X86_REG_EDX,0xcafebabe)
 else:raise ValueError('boundary cap')
 assert u.reg_read(UC_X86_REG_ESP)==SP+4
 assert all(u.reg_read(r)==0x11220000+i for i,r in enumerate(regs))
 value=u.reg_read(UC_X86_REG_EAX) if kind in ('provider','loader','upload') else None
 return dict(events=events,boundaries=boundaries,memory=snapshot(u),result=value)
def summarize(v):
 return dict(events=v['events'],boundaries=[{'before':hashlib.sha256(x).hexdigest(),'after':hashlib.sha256(y).hexdigest()}for x,y in v['boundaries']],memory_sha256=hashlib.sha256(v['memory']).hexdigest(),result=v['result'])
def cases():
 out=[]
 def add(kind,name,**kw):out.append(dict(kind=kind,name=name,**kw))
 for seed in [0,0xa5]:add('links','all256_'+str(seed),seed=seed)
 for move in [False,True]:add('upload','root_reload_'+str(move),move_root=move,args=[0xabcdef01])
 for count in [0,1,3,15,16,127,128,255]:add('rows','count_'+str(count),count=count,width=-2 if count==15 else 2)
 for count in [0,1,3,15,16,128,255]:add('select','count_'+str(count),count=count,args=[0])
 add('select','reject',args=[2]);add('select','count_alias',alias='count',args=[0])
 for count in [0,1,3,4]:add('blob','groups_'+str(count),count=count)
 for mode in [0,1]:
  for failures in [0,1,2]:add('provider',f'mode{mode}_fail{failures}',args=[0,mode],allocation_failures=failures)
 add('provider','bad_id',args=[81,0]);add('provider','resident',args=[0,0],state=3);add('provider','context_busy',args=[0,0],busy=1);add('provider','move_active',args=[0,1],move_active=True)
 for mode in [0,1]:
  for failures in [0,1,2]:add('loader',f'mode{mode}_fail{failures}',args=[0,mode],allocation_failures=failures)
 add('loader','signed_size',args=[0,1],size=0xffff);add('loader','reject',args=[4,0])
 add('complete','no_transition');add('complete','transition',transition=1);add('complete','selector_reload',transition=1,mutate_selector=True)
 return out
def main():
 assert sha(ORACLE)=='01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
 diag=json.loads((L/'diagnostics.json').read_bytes());built={x['source']:x for x in diag['builds'] if 'error'not in x}; pins={};tool=differential.modern_toolchain(pins);modern={};results=[]
 selected=sys.argv[1:] or list(TARGETS)
 for source in dict.fromkeys(TARGETS[k][0] for k in selected):
  obj=L/('modern_'+Path(source).stem+'.obj');receipt=obj.with_suffix('.build.json');old=json.loads(receipt.read_bytes()) if receipt.exists() else {}
  if old.get('source_sha256')==sha(R/source) and old.get('deps') and obj.exists() and old['object_sha256']==sha(obj) and all(sha(k)==v for k,v in old['deps'].items()):
   co=COFF(obj);pins.update({Path(k):v for k,v in old['deps'].items()})
  else:
   vc=differential.MODERN_CL.parents[3];cmd=[str(differential.MODERN_CL),'/nologo','/c','/O2','/Gy','/GS-','/TC',*[('/I'+str(q)) for q in [vc/'include',vc/'atlmfc/include',differential.MODERN_SDK/'um',differential.MODERN_SDK/'shared',differential.MODERN_SDK/'ucrt',(R/source).parent]],'/Fo'+str(obj),str(R/source)]
   deps=obj.with_suffix('.deps.json');cmd[1:1]=['/sourceDependencies',str(deps)];env=os.environ.copy()
   for key in ['CL','_CL_','INCLUDE','LIB']:env.pop(key,None)
   built_modern=subprocess.run(cmd,cwd=L,env=env,capture_output=True,timeout=60);assert built_modern.returncode==0,(built_modern.stdout+built_modern.stderr).decode(errors='replace');co=COFF(obj)
   dep_pins={str(Path(k).resolve()):sha(k) for k in json.loads(deps.read_text(encoding='utf-8-sig'))['Data']['Includes']};pins.update({Path(k):v for k,v in dep_pins.items()})
   dump(receipt,dict(command=cmd,source_sha256=sha(R/source),object_sha256=sha(obj),gs_disabled=True,deps=dep_pins))
   event_dir=L/'modern_events';event_dir.mkdir(exist_ok=True);dump(event_dir/(str(__import__('time').time_ns())+'.json'),dict(source=source,command=cmd,returncode=built_modern.returncode))
  for q in context_files(R/source):pins[q]=sha(q)
  modern[source]=co
 for case in cases():
  kind=case['kind']
  if kind not in selected:continue
  source=TARGETS[kind][0];assert built[source]['source_sha256']==sha(R/source);n=execute(kind,case);rec=dict(case=case,in_qualified_domain=not(kind=='rows'and case.get('count')==127 or kind=='select'and case.get('alias')=='count'),native=summarize(n),compilers={})
  for mode,co in [('vc5',COFF(built[source]['object'])),('modern-msvc',modern[source])]:
   v=execute(kind,case,co);equal=n==v;sub=dict(equal=equal,source=summarize(v))
   if n['memory']!=v['memory']:
    diffs=[i for i,(x,y)in enumerate(zip(n['memory'],v['memory']))if x!=y];sub['first_memory_difference']=dict(address=hex(a(0x4d000)+diffs[0] if diffs[0]<0x27000 else D+diffs[0]-0x27000),native=n['memory'][diffs[0]],source=v['memory'][diffs[0]],differing_bytes=len(diffs))
   rec['compilers'][mode]=sub
  results.append(rec);print(kind,case['name'],{k:v['equal']for k,v in rec['compilers'].items()},flush=True)
  dump(L/'resource_fixture.json',dict(scope=__doc__,oracle_sha256=sha(ORACLE),script_sha256=sha(__file__),source_sha256={s:sha(R/s)for s in modern},modern_toolchain=tool,modern_inputs={str(k):v for k,v in pins.items()},cases=results,limitations=['Modern /GS- isolates source behavior from compiler security-cookie runtime; no production security setting is changed.','Synthetic pointee backing and native data address mapping do not establish C allocation ownership or maximum capacities.','External service models compare call arguments and complete module/data state; do not establish nested dependency completeness.']))
if __name__=='__main__':main()
