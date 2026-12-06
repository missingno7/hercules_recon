"""Original camera alias probes and source consumer-frontier regression.

Synthetic alias counts test instruction dependencies, not original-game count
reachability. Both compilers must stop before any FX-prefix read. This retained
frontier is the scope of the modern sound prefix's irrelevance claim.
"""
from pathlib import Path
import sys,struct,json,argparse,hashlib
sys.path[:0]=['scripts','C:/tools/hercules/renderer-oracle-python']
import differential as d
from legacy_replay import ReplayToolchain,add_compiler_arguments,dispatch_both
from pe import PE
from coff import COFF
import unicorn as ux
from unicorn.x86_const import *
ROOT=Path.cwd();B=0x10000000;STACK=0x62000000;DATA=0x50000000;SP=STACK+0x8000;STOP=STACK+0xf000

def build(out,kind,image):
 compiler=ReplayToolchain(kind,out);source=ROOT/'src/eng1/camera_smoothing_26730.c'
 obj,_=compiler.compile_source(source,['/O2']);co=COFF(obj);im=COFF(image)
 symbols={s['name']:B+s['value'] for s in im.symbols.values() if s['section']>0}
 symbols.update(_eng1_native_code_target_00f0a0=B+0xf0a0,_eng1_native_code_target_00f180=B+0xf180,_follow_attachment_scale=B+0x1e810,_eng1_color_grid_update_5a60=B+0x5a60,_eng1_incomplete_behavior=B+0x70000)
 objects={(str(source.relative_to(ROOT)),('/O2',)):co};rows=[];funcs={};addr=0x70000000;readonly={}
 for s in co.symbols.values():
  if s['section']>0 and s['type']&0x20:
   row=dict(id=s['name'],symbol=s['name'],source=str(source.relative_to(ROOT)),flags=['/O2']);rows.append(row);funcs[row['id']]=(addr,co.function(row['symbol']));symbols[s['name']]=addr;addr+=0x1000
 for s in co.symbols.values():
  if s['section']>0 and not s['type']&0x20 and (s['name']=='_color_order' or s['name'].startswith(('??_C@','$SG'))):
   va=0x71000000+len(readonly)*0x1000;symbols[s['name']]=va;readonly[s['name']]=(va,co.sections[s['section']-1]['data'][s['value']:])
 code=d.relocate_contributions(rows,objects,funcs,symbols,kind,addr);code.readonly.update(readonly)
 return compiler.receipt(),code

def run(case,code=None):
 pe=PE(ROOT/'assets/pc/HERCULES/ENG1.DLL');u=ux.Uc(ux.UC_ARCH_X86,ux.UC_MODE_32);image=pe.pe.get_memory_mapped_image();u.mem_map(B,d.align(len(image)));u.mem_write(B,image)
 u.mem_map(STACK,0x10000);u.mem_map(DATA,0x1000)
 if code is not None:
  for va,data in [*code.values(),*code.readonly.values()]:u.mem_map(va,d.align(len(data)));u.mem_write(va,data)
 def w(a,v):u.mem_write(a,struct.pack('<I',v&0xffffffff))
 u.mem_write(DATA,bytes([case.get('level',7)]));w(B+0x70f24,DATA);w(SP,STOP)
 for r in (0x71ca0,0x71740,0x71720):u.mem_write(B+r,b'\0\0')
 w(B+0x71680,0);w(B+0x717b4,0);w(B+0x71ae0,1);w(B+0x71ae4,DATA+0x200)
 size=4 if case['base']==0x71680 else 2
 u.mem_write(B+case['base'],int(case['count']).to_bytes(size,'little',signed=True))
 w(B+0x721e0,0x40004000);w(B+0x721e4,0x20002000)
 u.reg_write(UC_X86_REG_ESP,SP);reads=[];guarded=False;returned=False;writes=[]
 def read(uc,access,a,n,v,_):
  if B+0x721e0<=a<B+0x721e8:reads.append(dict(rva=hex(uc.reg_read(UC_X86_REG_EIP)-B),address_rva=hex(a-B),width=n))
 def write(uc,access,a,n,v,_):
  if B+0x70cbc<=a<B+0x70d1c:writes.append(hex(a-B))
 def hook(uc,a,n,_):
  nonlocal guarded,returned
  if a==B+0x70000:guarded=True;uc.emu_stop()
  if a==B+0x5a60:
   sp=uc.reg_read(UC_X86_REG_ESP);uc.reg_write(UC_X86_REG_EIP,int.from_bytes(uc.mem_read(sp,4),'little'));uc.reg_write(UC_X86_REG_ESP,sp+4)
  if a==STOP:returned=True;uc.emu_stop()
 u.hook_add(ux.UC_HOOK_MEM_READ,read,begin=B+0x721e0,end=B+0x721e7);u.hook_add(ux.UC_HOOK_MEM_WRITE,write);u.hook_add(ux.UC_HOOK_CODE,hook)
 entry=B+0x26730 if code is None else code['_eng1_call_26730'][0]
 u.emu_start(entry,STOP,count=100000)
 if u.reg_read(UC_X86_REG_EIP)==STOP:returned=True
 return dict(reads=reads,guarded=guarded,returned=returned,camera_writes=writes)

def main():
 ap=argparse.ArgumentParser(description=__doc__);add_compiler_arguments(ap);ap.add_argument('--build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
 args=ap.parse_args();status=dispatch_both(args,'report.json')
 if status is not None:return status
 args.output.mkdir(parents=True,exist_ok=True);proof,code=build(args.output,args.compiler,args.build/'eng1-compat/section-image/section_image.obj')
 cases=[]
 for base,threshold,reader in ((0x71ca0,672,0x26765),(0x71740,1360,0x26811),(0x71720,1376,0x268df),(0x71680,728,0x269df)):
  for offset in ((0,4) if base==0x71680 else (0,2,4,6)):
   case=dict(base=base,count=threshold+offset//(4 if base==0x71680 else 2),offset=offset)
   native=run(case);modern=run(case,code)
   assert native['returned'] and any(r['rva']==hex(reader) and r['address_rva']==hex(0x721e0+offset) for r in native['reads']),(case,native)
   assert modern['guarded'] and not modern['reads'] and not modern['camera_writes'],(case,modern)
   cases.append(dict(**case,native=native,source=modern))
 case=dict(base=0x71680,count=729,level=6);value=run(case,code)
 assert value['guarded'] and not value['reads'] and not value['camera_writes'];cases.append(dict(**case,source=value))
 report=dict(passed=True,all_equal=True,comparison='Every observation equals its static expected relation: native aliases read the specified bytes, compiled entries guard before them. Native/source traces intentionally differ outside the admitted frontier.',cases=cases,compiler=proof,harness_sha256=d.file_digest(Path(__file__)),camera_source_sha256=d.file_digest(ROOT/'src/eng1/camera_smoothing_26730.c'),scope=__doc__)
 (args.output/'report.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());print('PASS',len(cases),args.compiler)
if __name__=='__main__':raise SystemExit(main())
