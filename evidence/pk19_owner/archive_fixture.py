"""Original/source archive initializer, complete16KiB owner; modeled CRT only."""
import sys,os,json,hashlib,struct
from pathlib import Path
R=Path(__file__).resolve().parents[2];L=R/'work/pk19_owner';sys.path[:0]=[str(R/'scripts'),'C:/tools/hercules/python','C:/tools/hercules/renderer-oracle-python']
import match,differential,pefile
from coff import COFF
from pe import PE
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
os.environ['HERCULES_COMPILE_METRICS_DIR']='work/pk19_owner/compiler_events'
B=0x400000;CODE=0x20000000;STACK=0x63000000;SP=STACK+0x8000;STOP=STACK+0xf000;MODEL=0x65000000;A=B+0x5177d0
ORACLE=Path('D:/Prog/hercules_recon/work/discs/pc_install/HERCULES.EXE');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
pack=lambda v:struct.pack('<I',v&0xffffffff)
def read(u,a):return struct.unpack('<I',u.mem_read(a,4))[0]
def string(u,a):
 out=bytearray()
 for i in range(128):
  b=u.mem_read(a+i,1)[0]
  if b==0:return out.decode('latin1')
  out.append(b)
 raise ValueError('string limit')
DATA={'_g_archive_array_state_5177d0':0x5177d0,'_g_archive_stream':0x51bbd0,'_g_archive_directory_count':0x51bbd4,'_g_archive_read_mode':0x35fe4,'_g_archive_filename':0x36618,'_g_archive_init_open_failure':0x36604,'_g_archive_init_read_failure':0x365f0,'_g_archive_init_sort_failure':0x365dc}
SERV={'_fopen':(0x10c30,2),'_fread':(0x10dc0,4),'_archive_fatal':(0x10460,1),'_memset':(MODEL-B,3)}
def link(c):
 sec=c.function('_archive_initialize');symbols={s:B+v for s,v in DATA.items()};symbols.update({s:B+v[0]for s,v in SERV.items()});segments=[];cursor=CODE+0x8000
 for n,s in enumerate(c.sections,1):
  if s['name']=='.rdata'and s['size']:
   for sym in c.symbols.values():
    if sym['section']==n:symbols[sym['name']]=cursor+sym['value']
   segments.append((cursor,bytes(s['data'])));cursor+=(s['size']+15)&~15
 raw=bytearray(sec['data'])
 for rel in sec['relocations']:
  off=rel['offset'];assert rel['type']in[6,20];value=struct.unpack_from('<I',raw,off)[0]+symbols[rel['symbol']]-(CODE+off+4 if rel['type']==20 else 0);struct.pack_into('<I',raw,off,value&0xffffffff)
 return [(CODE,bytes(raw)),*segments]
def state(u):return hashlib.sha256(bytes(u.mem_read(B+0x35000,0x7a7000-0x35000))).hexdigest()
def execute(case,c=None):
 pe=pefile.PE(str(ORACLE));u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(B,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(B,pe.get_memory_mapped_image());u.mem_map(CODE,0x10000);u.mem_map(STACK,0x10000);u.mem_map(MODEL,0x1000)
 if c:
  for at,raw in link(c):u.mem_write(at,raw)
 u.mem_write(A,bytes([0xa7])*0x4000);u.mem_write(B+0x51bbd0,pack(0x12345678)+pack(0xcafefeed));u.mem_write(SP,pack(STOP));u.reg_write(UC_X86_REG_ESP,SP);u.reg_write(UC_X86_REG_EFLAGS,0x202)
 regs=[UC_X86_REG_EBX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP]
 for i,r in enumerate(regs):u.reg_write(r,0x11220000+i)
 events=[];pending=[];bounds=[];endpoints={B+rv:(s,argc)for s,(rv,argc)in SERV.items()}
 def hook(u,a,n,_):pending.append(a);u.emu_stop()
 for at in [STOP,*endpoints]:u.hook_add(UC_HOOK_CODE,hook,begin=at,end=at)
 pc=CODE if c else B+0x5020;fatal=False
 for _ in range(12):
  pending.clear();u.emu_start(pc,STOP,count=20000000)
  if u.reg_read(UC_X86_REG_EIP)==STOP:break
  assert pending,('instruction cap',case);at=pending[-1];name,argc=endpoints[at];sp=u.reg_read(UC_X86_REG_ESP);args=[read(u,sp+4+i*4)for i in range(argc)];before=state(u)
  if name=='_fopen':
   events.append(dict(call=name,path=string(u,args[0]),mode=string(u,args[1])));ret=0 if case.get('open_fail')else 0x66000040
  elif name=='_fread':
   assert args==[A,0x3000,1,0x66000040];raw=case['header'];u.mem_write(A,raw);ret=0 if case.get('read_fail')else 1;events.append(dict(call=name,args=args,header_sha256=hashlib.sha256(raw).hexdigest(),result=ret))
  elif name=='_memset':
   dst,value,n=args;assert A<=dst and dst+n<=A+0x4000;u.mem_write(dst,bytes([value&255])*n);ret=dst
  else:
   events.append(dict(call=name,message=string(u,args[0])));bounds.append(dict(before=before,after=state(u)));fatal=True;break
  if name!='_memset':bounds.append(dict(before=before,after=state(u)))
  pc=read(u,sp);u.reg_write(UC_X86_REG_ESP,sp+4);u.reg_write(UC_X86_REG_EAX,ret);u.reg_write(UC_X86_REG_ECX,0xdeadbeef);u.reg_write(UC_X86_REG_EDX,0xcafebabe)
 else:raise ValueError('boundary cap')
 if not fatal:
  assert u.reg_read(UC_X86_REG_ESP)==SP+4 and all(u.reg_read(r)==0x11220000+i for i,r in enumerate(regs))
 return dict(events=events,boundaries=bounds,final=state(u),count=read(u,B+0x51bbd4),fatal=fatal)
def main():
 assert sha(ORACLE)=='587ae2e90fd2d1827dab6a2745340240e500846f974f718278e2a50199769c1d'
 source=R/'src/pc/archive_lifecycle.c';obj,cmd=match.compile_source(source,['/O2']);pins={};tool=differential.modern_toolchain(pins);modern=L/'modern_archive.obj';co,mc=differential.modern_object(source,source,modern,pins)
 cases=[]
 for n in [0,1,2,16,1023,1024]:
  keys=list(range(1,n+1))+[0]*(1024-n);header=b''.join(struct.pack('<III',key,0x2000+i*0x20,0x10)for i,key in enumerate(keys));cases.append(dict(name='ascending_'+str(n),header=header))
 for n in [2,1024]:
  keys=[1,1]+list(range(3,n+1))+[0]*(1024-n);cases.append(dict(name='duplicate_'+str(n),header=b''.join(struct.pack('<III',key,0,0)for key in keys)))
 cases.extend([dict(name='open_failure',open_fail=True,header=bytes(0x3000)),dict(name='read_failure',read_fail=True,header=bytes(0x3000))])
 out=[]
 for case in cases:
  n=execute(case);rec=dict(case={k:v for k,v in case.items()if k!='header'},header_sha256=hashlib.sha256(case['header']).hexdigest(),native=n,compilers={})
  for compiler,c in [('vc5',COFF(obj)),('modern-msvc',co)]:
   v=execute(case,c);rec['compilers'][compiler]=dict(equal=n==v,source=v);assert n==v,rec
  out.append(rec);print(case['name'],n['count'],n['fatal'],'PASS',flush=True)
  (L/'archive_fixture.json').write_bytes((json.dumps(dict(oracle_sha256=sha(ORACLE),source_sha256=sha(source),vc5=dict(command=cmd,object_sha256=sha(obj)),modern=dict(toolchain=tool,command=mc,object_sha256=sha(modern),inputs={str(k):v for k,v in pins.items()}),cases=out,all_equal=True),indent=2)+'\n').encode())
if __name__=='__main__':main()
