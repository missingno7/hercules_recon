"""Bounded L7 actor-sound stack replay; no original host/module process.

Native25d00/21d10, bounds queries, alternate factories/initializers and the
original EXE04260/4280 RNG execute under Unicorn. Lock/unlock and channel
start are declared cdecl recording boundaries. Compare all ENG1 .data and
the declared actor/resource/context buffers at return from75e3.
"""
from pathlib import Path
import sys,struct,json,hashlib
sys.path[:0]=['scripts','C:/tools/hercules/renderer-oracle-python']
import differential as d
from pe import PE
from coff import COFF
from legacy_replay import ReplayToolchain,add_compiler_arguments,dispatch_both
import argparse
import unicorn as ux
from unicorn.x86_const import *
root=Path.cwd()
eng=PE(root/'assets/pc/HERCULES/ENG1.DLL');host=PE(root/'assets/pc/HERCULES/HERCULES.EXE')
B=eng.image_base;H=host.image_base;STACK=0x62000000;SP=STACK+0x8000;DATA=0x50000000
def run(seed,rng,valid_bounds=False,collision=False,code=None,channel=0,stereo=0,mute=0,variant=None):
 u=ux.Uc(ux.UC_ARCH_X86,ux.UC_MODE_32)
 for pe,base in [(eng,B),(host,H)]:
  size=d.align(pe.pe.OPTIONAL_HEADER.SizeOfImage);u.mem_map(base,size);u.mem_write(base,pe.pe.get_memory_mapped_image().ljust(size,b'\0'))
 
 if code is not None:
  for va,data in [*code.values(),*code.readonly.values()]:u.mem_map(va,d.align(len(data)));u.mem_write(va,data)
 u.mem_map(STACK,0x10000);u.mem_write(STACK,bytes([seed])*0x10000);u.mem_map(DATA,0x20000)
 def w(a,fmt,*v):u.mem_write(a,struct.pack('<'+fmt,*v))
 def put(r,v):w(B+r,'I',v)
 source=DATA+0x134;ctx=DATA+0x8000;alt=DATA+0x10000
 w(ctx,'B',7);put(0x70f24,ctx);w(H+0x361bc,'I',ctx);w(ctx+0x48,'II',rng,1)
 put(0x70fb4,H+0x4260);put(0x72860,DATA);put(0x7217c,DATA);put(0x734e0,alt)
 put(0x71370,B+0x59720);put(0x7139c,DATA+0x6000);put(0x713a4,DATA+0x4000)
 for r in (0x713a0,0x713aa,0x7138c,0x713ba,0x71376):w(B+r,'H',0)
 for r,v in [(0x71378,1),(0x713a8,2),(0x713b4,2),(0x713b6,16)]:w(B+r,'H',v)
 for kind,init in [(42,0x22b90),(43,0x22d20)]:w(DATA+0x6000+kind*8,'I',B+init)
 w(source,'iii',0x400000,0x2d80000,0x4c0000);w(source+0x2e,'H',0x34);w(source+0x34,'H',1);w(source+0x22,'B',1);w(source+0x50,'I',2);w(source+0x68,'I',1)
 w(B+0x5cee0+20+4,'H',0)
 if valid_bounds:
  refs=DATA+0xa000;meta=refs+16*4+8
  w(B+0x5cee0+20+4,'H',16);w(B+0x5cee0+20+12,'I',refs);w(B+0x5cee0+20+16,'H',3)
  for index in range(1,17):w(meta+index*4,'I',0x10000)
  w(meta+0x100,'BBbbbbbb',0,1,-8,-8,-8,8,8,8);w(source+0x3a,'H',256)
  if collision:
   w(DATA,'iii',0x400000,0x2d80000,0x4c0000);w(DATA+0x22,'B',1);w(DATA+0x34,'H',1);w(DATA+0x3a,'H',256)
 for idx in range(0x800):w(ctx+0x2f0+idx*3,'BBB',0,0,127)
 w(ctx+4,'B',mute);w(ctx+0x1b24,'I',stereo);w(B+0x6eeb8,'II',0xdeadbeef,0x12345678);w(ctx+0x1b18,'I',127);w(SP,'I',STACK+0xf000)
 u.reg_write(UC_X86_REG_ESP,SP)
 for r in (UC_X86_REG_EBX,UC_X86_REG_EBP,UC_X86_REG_ESI,UC_X86_REG_EDI):u.reg_write(r,seed*0x01010101)
 writers={};reads=[];calls=[];ended=False;guarded=False;guard_before=None;services=[]
 def wh(uc,access,a,n,v,_):
  if STACK<=a<STACK+0x10000:
   for i in range(n):writers[a+i]=dict(rva=hex(uc.reg_read(UC_X86_REG_EIP)-B),address=hex(a-SP),size=n,value=v&((1<<(8*n))-1))
 def ret(uc,result=0):
  sp=uc.reg_read(UC_X86_REG_ESP);pc=struct.unpack('<I',uc.mem_read(sp,4))[0];uc.reg_write(UC_X86_REG_ESP,sp+4);uc.reg_write(UC_X86_REG_EAX,result);uc.reg_write(UC_X86_REG_EIP,pc)
 def hook(uc,a,n,_):
  nonlocal ended,guarded,guard_before
  if a in (B+0x2c650,B+0x2c660):services.append([hex(a-B)]);ret(uc);return
  if a==B+0x2cb80:
   esp=uc.reg_read(UC_X86_REG_ESP);args=list(struct.unpack('<7I',uc.mem_read(esp+4,28)))
   args[0]&=0xffff;args[1]&=0xffff
   for i in (5,6):args[i]=struct.unpack('<h',struct.pack('<H',args[i]&0xffff))[0]
   services.append(['channel',*args]);ret(uc,channel&0xffffffff);return
  if a==B+0x70000:guarded=True;uc.emu_stop();return
  if a==B+0x75e3:
   sp=uc.reg_read(UC_X86_REG_ESP)
   if variant=='level':w(ctx,'B',6)
   elif variant=='kind':w(source+0x2e,'H',0x35)
   elif variant=='owner_kind':w(int.from_bytes(uc.mem_read(sp+8,4),'little')+0x2e,'H',0x202a)
   elif variant=='normal_range':w(B+0x71378,'H',2)
   elif variant=='callback':w(B+0x59720+0x34*12+8,'I',B+0x21c00)
   elif variant=='source_flags':w(source+0x50,'I',0)
   elif variant=='effect':w(sp+4,'I',0x59e5)
   calls.append(list(struct.unpack('<III',uc.mem_read(sp+4,12))))
   if code is not None:
    guard_before=bytes(uc.mem_read(B+0x4d000,0x27658))+bytes(uc.mem_read(DATA,0x20000))
    uc.reg_write(UC_X86_REG_EIP,code['_play_actor_sound'][0]);return
  if a in (B+0x7ae3,B+0x7af2):
   ebp=uc.reg_read(UC_X86_REG_EBP);p=ebp-(0x50 if a==B+0x7ae3 else 0x4c)
   reads.append(dict(read_rva=hex(a-B),value=int.from_bytes(uc.mem_read(p,4),'little'),writers=[writers.get(p+i) for i in range(4)]))
  if a==B+0x21e8b:ended=True;uc.emu_stop()
  if a==B+0x21ea1 and not calls:uc.emu_stop()
 u.hook_add(ux.UC_HOOK_CODE,hook);u.hook_add(ux.UC_HOOK_MEM_WRITE,wh)
 u.emu_start(B+0x25d00,STACK+0xf000,count=100000)
 module=bytes(u.mem_read(B+0x4d000,0x27658));data=bytes(u.mem_read(DATA,0x20000))
 state=dict(module=hashlib.sha256(module).hexdigest(),data=hashlib.sha256(data).hexdigest(),services=services,calls=calls)
 diagnostic=dict(seed=seed,rng=rng,valid_bounds=valid_bounds,collision=collision,sound_reached=ended,guarded=guarded,reads=reads,row_prefix=bytes(u.mem_read(B+0x721e0,8)).hex(),guard_unchanged=(module+data)==guard_before if guarded else None)
 return state,diagnostic

def build(out,kind,source,image_path):
 compiler=ReplayToolchain(kind,out)
 obj,cmd=compiler.compile_source(source,['/O2','/I'+str(root/'src/eng1')]);co=COFF(obj)
 image=COFF(image_path)
 symbols={s['name']:B+s['value'] for s in image.symbols.values() if s['section']>0}
 symbols.update(_tick_spinning_particle=B+0x21d10,_count_active_fx_id=B+0x6613,_dispatch_engine_2cb80=B+0x2cb80,_title_0c6f0=B+0x2c650,_title_0c700=B+0x2c660,_eng1_incomplete_behavior=B+0x70000)
 readonly={}
 for sy in co.symbols.values():
  if sy['section']>0 and sy['name'].startswith('??_C@'):
   va=0x71000000+len(readonly)*0x1000;symbols[sy['name']]=va;readonly[sy['name']]=(va,co.sections[sy['section']-1]['data'][sy['value']:])
 row=dict(id='_play_actor_sound',source='src/eng1/audio_behavior.c',flags=['/O2'],symbol='_play_actor_sound')
 objects={(row['source'],('/O2',)):co};functions={row['id']:(0x70000000,co.function(row['symbol']))};symbols[row['symbol']]=0x70000000
 code=d.relocate_contributions([row],objects,functions,symbols,kind,0x70010000)
 code.readonly.update(readonly)
 return compiler.receipt(),code

def main():
 ap=argparse.ArgumentParser(description=__doc__);add_compiler_arguments(ap);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--source',type=Path,default=root/'src/eng1/audio_behavior.c');ap.add_argument('--build',type=Path,default=root/'work/checkpoint/build',help='Source smoke build containing the generated ENG1 section-image object')
 args=ap.parse_args();status=dispatch_both(args,'report.json')
 if status is not None:return status
 args.output.mkdir(parents=True,exist_ok=True)
 assert d.file_digest(root/'assets/pc/HERCULES/ENG1.DLL')=='01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
 assert d.file_digest(root/'assets/pc/HERCULES/HERCULES.EXE')=='b3ab3ee9e5c973bb245d8eed795e8e7065d7dfc371e412e602b2059af894a551'
 image_path=args.build/'eng1-compat/section-image/section_image.obj'
 runtime=d.verify_runtime(ux,d.UNICORN_DEPS);proof,code=build(args.output,args.compiler,args.source.resolve(),image_path);cases=[]
 for rng in (2,3,9,17):
  for seed in (0,0x55,0xff):
   for channel in (-1,0,23):
    for stereo in (0,1):
     opts=dict(valid_bounds=seed!=0,collision=seed==0xff,channel=channel,stereo=stereo,mute=int(seed==0xff))
     left,trace=run(seed,rng,**opts);right,other=run(seed,rng,code=code,**opts)
     assert trace['sound_reached'] and other['sound_reached'],(seed,rng,trace,other)
     assert left==right,(seed,rng,channel,stereo,left,right)
     if channel>=0:assert [x['value'] for x in trace['reads']]==[0,2]
     cases.append(dict(seed=seed,rng=rng,channel=channel,stereo=stereo,mute=opts['mute'],equal=True,stack_reads=trace['reads']))
 guards=[]
 for variant in ('level','kind','owner_kind','normal_range','callback','source_flags','effect'):
  state,trace=run(0,3,code=code,variant=variant)
  assert trace['guarded'] and trace['guard_unchanged'] and not any(s[0]=='channel' for s in state['services']),(variant,state,trace)
  guards.append(variant)
 report=dict(schema=1,all_equal=True,cases=cases,guards=guards,compiler=proof,emulator=runtime,source_sha256=d.file_digest(args.source.resolve()),harness_sha256=d.file_digest(Path(__file__)),section_image_sha256=d.file_digest(image_path),scope='72 finite composed native/VC5 or native/modern prefix comparisons; complete ENG1 .data and declared actor/asset/context buffers, ordered lock/unlock/channel arguments. Original EXE RNG executes in Unicorn. Bounds rejected/valid and collision/no-collision controls, 3 stack seeds, all4 effect IDs, mono/stereo, mute, channels-1/0/23. Seven source-only history guards reject before channel start without changing data. Not matching acceptance or full gameplay equivalence.')
 (args.output/'report.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());print('PASS',len(cases),args.compiler)
if __name__=='__main__':raise SystemExit(main())
