"""Bounded original/active-provider renderer identity replay; no OS oracle load."""
import sys,json,struct,argparse,random
from pathlib import Path
sys.path[:0]=['scripts','C:/tools/hercules/renderer-oracle-python']
import differential as d
from legacy_replay import ReplayToolchain,add_compiler_arguments,dispatch_both
from coff import COFF
from refinery_forms import replace_function
from pe import PE
import unicorn as ux
from unicorn.x86_const import *
ROOT=Path.cwd();BASE=0x10000000;MEM=0x61000000;STACK=0x62000000;SP=STACK+0x8000;STOP=STACK+0xf000
pack=lambda n:struct.pack('<I',n&0xffffffff)
SOURCE='src/eng1/render_unit_30010.cpp'
TARGETS={'_eng1_31a70':(0x31a70,336),'_eng1_31a20':(0x31a20,80),'_eng1_31bc0':(0x31bc0,368)}
HELPERS={'_title_18f80':0x318d0,'_title_0c810':0x2c760,'_title_0c840':0x2c7a0,'_title_0c760':0x2c690,'_title_0c7b0':0x2c6e0}
def build(out,kind):
 c=ReplayToolchain(kind,out)
 for path in [ROOT/SOURCE,ROOT/'config/eng1/sources.json',Path(__file__).resolve()]:c.inputs[str(path)]=d.file_digest(path)
 config=json.load(open('config/eng1/sources.json'));text=(ROOT/SOURCE).read_text()
 for row in config.get('omit_functions',{}).get(SOURCE,[]):
  from refinery_forms import function_text
  body=function_text(text,row['function']);text=replace_function(text,row['function'],body.split('{',1)[0].rstrip()+';')
 for change in config['source_adaptations'].get(SOURCE,[]):
  assert text.count(change['before'])==change.get('count',1)
  text=text.replace(change['before'],change['after'])
 fixture=out/'active.cpp';fixture.write_bytes(text.encode());obj,cmd=c.compile_source(fixture,['/O2','/I'+str(ROOT/'src/eng1')]);co=COFF(obj)
 symbols={k:BASE+v for k,v in HELPERS.items()};symbols.update({'_g_70840':BASE+0x70840,'_g_70c44':BASE+0x70c44,'_g_engine_interface':BASE+0x70f20,'_g_header_pointer_70d2c':BASE+0x70d2c})
 rows=[];functions={};addr=0x70000000
 for name in TARGETS:
  rows.append({'id':name,'symbol':name,'source':SOURCE,'flags':['/O2']});symbols[name]=addr;functions[name]=(addr,co.function(name));addr+=0x1000
 code=d.relocate_contributions(rows,{(SOURCE,('/O2',)):co},functions,symbols,kind,addr)
 return c.receipt(),code

def execute(code,case,native):
 pe=PE(ROOT/'assets/pc/HERCULES/ENG1.DLL');u=ux.Uc(ux.UC_ARCH_X86,ux.UC_MODE_32);size=d.align(pe.pe.OPTIONAL_HEADER.SizeOfImage)
 u.mem_map(BASE,size);u.mem_write(BASE,pe.pe.get_memory_mapped_image().ljust(size,b'\0'))
 u.mem_map(MEM,0x10000);u.mem_map(STACK,0x10000)
 if not native:
  for va,data in [*code.values(),*code.readonly.values()]:u.mem_map(va,d.align(len(data)));u.mem_write(va,data)
 actor=MEM+0x100;vals=MEM+0x1000;src=MEM+0x2000;header=MEM+0x3000;output=MEM+0x4000
 if case.get('entry') in ('_eng1_31a20','_eng1_31bc0'):
  stream=MEM+0x6000;u.mem_write(actor+0x5c,pack(stream))
  payload=bytearray([case['count']])
  for i in range(case['count']):payload.extend([0 if case['mutation'] else (i*3)%8,(i*5)%8])
  if case.get('entry')=='_eng1_31bc0':
   skip=case.get('skip','none')
   payload=bytearray({'none':[0,255],'first':[0,0,3,255],'interior':[0,min(1,case['count']-1),5,255],'two':[0,0,1,3,7,255]}[skip])
  u.mem_write(stream,bytes(payload))
  for i in range(8):u.mem_write(BASE+0x70840+8*i,pack((0x90203040 if case['mutation'] else 0x10203040)+i*0x10203)+pack(0x88776655-i*0x103))
 u.mem_write(actor+0x4c,pack(case['t']));u.mem_write(actor+0x36,struct.pack('<H',case['frame']))
 u.mem_write(BASE+0x70f30,pack(output));u.mem_write(BASE+0x70d2c,pack(header));u.mem_write(BASE+0x70c44,pack(src if case['cache'] else 0))
 at=header+case['frame']*4;offset=0x100;u.mem_write(at,pack(offset));q=header+offset+case['frame']*4+2
 u.mem_write(q,bytes([case['prefix']]));header_src=q+case['prefix']*8+0xa
 for i,value in enumerate(case['a']):u.mem_write(vals+4*i,pack(value))
 for i,value in enumerate(case['b']):u.mem_write(src+4*i,pack(value));u.mem_write(header_src+4*i,pack(value))
 u.mem_write(output,b'\xa5'*256);u.mem_write(SP,b''.join(pack(v) for v in [STOP,actor,vals,case['count']]))
 u.reg_write(UC_X86_REG_ESP,SP)
 for r,v in [(UC_X86_REG_EBX,0x12345678),(UC_X86_REG_EBP,0x456789ab),(UC_X86_REG_ESI,0x23456789),(UC_X86_REG_EDI,0x3456789a)]:u.reg_write(r,v)
 calls=[];engine_writes=set();last=0
 def ret(uc):
  s=uc.reg_read(UC_X86_REG_ESP);uc.reg_write(UC_X86_REG_EIP,int.from_bytes(uc.mem_read(s,4),'little'));uc.reg_write(UC_X86_REG_ESP,s+4)
 def write(uc,access,a,n,v,data):
  if BASE<=a<BASE+size:engine_writes.update(range(a,a+n))
 def hook(uc,a,n,data):
  nonlocal last
  if a in [BASE+x for x in HELPERS.values()]:
   sp=uc.reg_read(UC_X86_REG_ESP);p=int.from_bytes(uc.mem_read(sp+4,4),'little')
   rva=a-BASE
   if rva==0x318d0:calls.append({'rva':hex(rva),'args':list(struct.unpack('<3I',uc.mem_read(sp+4,12)))})
   elif rva==0x2c690:
    pair=list(struct.unpack('<2i',uc.mem_read(p,8)));calls.append({'rva':hex(rva),'pair':pair});last=(pair[0]^pair[1])&0xffffffff
   elif rva in (0x2c760,0x2c7a0):
    calls.append({'rva':hex(rva),'output_offset':p-output});uc.mem_write(p,pack(last^(rva&0xffff)))
   else:calls.append({'rva':hex(rva)})
   if case['mutation'] and len(calls)==1:
    # Declared helper-side effects probe entry captures/reloads; no production implementation.
    uc.mem_write(actor+0x4c,pack(17));uc.mem_write(BASE+0x70c44,pack(MEM+0x5000))
    if BASE+0x70c44 not in engine_writes:engine_writes.update(range(BASE+0x70c44,BASE+0x70c48))
   ret(uc);return
  if native:assert any(BASE+r<=a<BASE+r+n for r,n in TARGETS.values()),hex(a)
  else:assert any(v<=a<v+len(b) for v,b in code.values()),hex(a)
 u.hook_add(ux.UC_HOOK_CODE,hook);u.hook_add(ux.UC_HOOK_MEM_WRITE,write)
 name=case.get('entry','_eng1_31a70');u.emu_start(BASE+TARGETS[name][0] if native else code[name][0],STOP,count=100000)
 assert u.reg_read(UC_X86_REG_ESP)==SP+4
 for r,v in [(UC_X86_REG_EBX,0x12345678),(UC_X86_REG_EBP,0x456789ab),(UC_X86_REG_ESI,0x23456789),(UC_X86_REG_EDI,0x3456789a)]:assert u.reg_read(r)==v
 return {'calls':calls,'memory':bytes(u.mem_read(MEM,0x7000)).hex(),'cursor':bytes(u.mem_read(BASE+0x70c44,4)).hex(),'writes':sorted(a-BASE for a in engine_writes)}

def main():
 p=argparse.ArgumentParser();add_compiler_arguments(p);p.add_argument('--output',type=Path,required=True);a=p.parse_args();status=dispatch_both(a,'report.json')
 if status is not None:return status
 a.output.mkdir(parents=True,exist_ok=True);runtime=d.verify_runtime(ux,d.UNICORN_DEPS)
 assert d.file_digest(ROOT/'assets/pc/HERCULES/ENG1.DLL')=='01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
 build_receipt,code=build(a.output,a.compiler);cases=[];rng=random.Random(31070)
 for t in (0,1,128,255,256,-1,512):
  for cache in (False,True):
   for count in (1,2,7):
    for mutation in (False,True):
     case=dict(t=t,cache=cache,count=count,frame=3,prefix=2,mutation=mutation,a=[rng.getrandbits(32) for _ in range(count+2)],b=[rng.getrandbits(32) for _ in range(count+2)])
     left=execute(code,case,True);right=execute(code,case,False);assert left==right,(t,cache,count,mutation,'divergence')
     cases.append({k:v for k,v in case.items() if k not in ('a','b')}|{'equal':True})
 for count in (1,2,7):
  for mutation in (False,True):
   case=dict(entry='_eng1_31a20',t=0,cache=False,count=count,frame=0,prefix=0,mutation=mutation,a=[0]*(count+2),b=[0]*(count+2))
   left=execute(code,case,True);right=execute(code,case,False);assert left==right,('31a20',count)
   assert not left['calls']
   cases.append(case|{'equal':True})
 for t in (0,1,128,255,256,-1,512):
  for cache in (False,True):
   for count in (1,2,7):
    for skip in ('none','first','interior','two'):
     case=dict(entry='_eng1_31bc0',t=t,cache=cache,count=count,frame=3,prefix=2,mutation=True,skip=skip,a=[rng.getrandbits(32) for _ in range(count+2)],b=[rng.getrandbits(32) for _ in range(count+2)])
     left=execute(code,case,True);right=execute(code,case,False);assert left==right,('31bc0',t,cache,count,skip)
     cases.append({k:v for k,v in case.items() if k not in ('a','b')}|{'equal':True})
 report=dict(schema=1,harness_sha256=d.file_digest(Path(__file__)),oracle_sha256=d.file_digest(ROOT/'assets/pc/HERCULES/ENG1.DLL'),all_equal=True,cases=cases,compiler=build_receipt,emulator=runtime,source_sha256=d.file_digest(ROOT/SOURCE),scope='84 finite31a70,6 finite31a20 and168 finite31bc0 active-provider/original cases, both source branches, original cache/header selection, complete helper argument/order transcript, callbacks, memory, cursor, module write set, ESP and preserved registers. Helpers are declared recording boundaries, not renderer implementations. No matching acceptance or original OS module startup.')
 (a.output/'report.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());print('PASS',len(cases),a.compiler)
if __name__=='__main__':raise SystemExit(main())
