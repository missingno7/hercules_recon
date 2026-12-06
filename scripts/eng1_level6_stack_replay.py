"""Replay the level-6 deferred callback stack in bounded Unicorn fixtures.

No original module is started. F180 grid lookup is a recording return boundary;
F0a0 runs real native20b50 to observe its saved-ECX and weight writes. Native299d0 runs
its real empty-list path; the source recorder supplies that path's observed
0x7fff result and zero support pointer. Final comparisons stop before 5a60.
"""
import sys,struct,json,re,argparse
from pathlib import Path
sys.path[:0]=['scripts','C:/tools/hercules/renderer-oracle-python']
import differential as d
from legacy_replay import ReplayToolchain,add_compiler_arguments,dispatch_both
from coff import COFF
from pe import PE
import unicorn as ux
from unicorn.x86_const import *
ROOT=Path.cwd();BASE=0x10000000;STACK=0x62000000;SP=STACK+0x8000;STOP=STACK+0xf000
pack=lambda n:struct.pack('<I',n&0xffffffff)

def build(out,kind):
 c=ReplayToolchain(kind,out);objects={};rows=[];funcs={};symbols={};addr=0x70000000
 sources=[('src/eng1/actor_pipeline_255f0.cpp','src/eng1/actor_pipeline_255f0.cpp'),('src/eng1/camera_smoothing_26730.c','src/eng1/camera_smoothing_26730.c'),('src/eng1/spatial_effects.c','src/eng1/spatial_effects.c'),('src/eng1/effect_handlers.c','src/eng1/effect_handlers.c')]
 for canonical,source in sources:
  obj,cmd=c.compile_source(ROOT/source,['/O2','/I'+str(ROOT/'src/eng1')]);co=COFF(obj);key=(canonical,('/O2',));objects[key]=co
  for sym in co.symbols.values():
   if sym['section']<=0 or not sym['type']&0x20:continue
   if canonical.endswith('actor_pipeline_255f0.cpp') and sym['name']!='_dispatch_local_25d00':continue
   if canonical.endswith('spatial_effects.c') and sym['name'] not in ('_eng1_native_code_target_00f180','_eng1_native_code_target_00f0a0','_project_effect','_sub_bits','_add_bits','_projection_scale_delta','_sub_word','_add_word'):continue
   if canonical.endswith('effect_handlers.c') and sym['name']!='_follow_attachment_scale':continue
   row={'id':sym['name'],'source':canonical,'flags':['/O2'],'symbol':sym['name']};rows.append(row)
   funcs[row['id']]=(addr,co.function(row['symbol']));symbols[row['symbol']]=addr;addr+=0x1000
 readonly={}
 for co in objects.values():
  for sy in co.symbols.values():
   if sy['section']>0 and sy['name'].startswith('??_C@'):
    va=0x71000000+len(readonly)*0x1000;symbols[sy['name']]=va;readonly[sy['name']]=(va,co.sections[sy['section']-1]['data'][sy['value']:])
 aliases={'_g_engine_interface':0x70f20,'_g_normal_actor_pool':0x72860,'_g_middle_actor_pool':0x73494,'_g_alternate_actor_pool':0x734e0,'_g_collision_context':0x7217c,'_eng1_profile_rows_5df08':0x5df08,'_actor_bounds_2a880':0x2a880,'_g_level_profiles_5df08':0x5df08,'_eng1_color_grid_update_5a60':0x5a60,'_eng1_incomplete_behavior':0x70000,'_eng1_native_dep_020b50':0x20b50,'_eng1_native_dep_0299d0':0x299d0}
 for co in objects.values():
  for s in co.symbols.values():
   name=s['name']
   if name in symbols or s['section']>0:continue
   if name in aliases:symbols[name]=BASE+aliases[name]
   elif re.search(r'_([0-9a-f]{5,6})$',name):symbols[name]=BASE+int(re.search(r'_([0-9a-f]{5,6})$',name)[1],16)
 code=d.relocate_contributions(rows,objects,funcs,symbols,kind,addr)
 code.readonly.update(readonly)
 return c.receipt(),code

def run(code,seed,native,colors,count=0,pending=False,grid=0,guard_variant=None,tail=None):
 pe=PE(ROOT/'assets/pc/HERCULES/ENG1.DLL');u=ux.Uc(ux.UC_ARCH_X86,ux.UC_MODE_32);size=d.align(pe.pe.OPTIONAL_HEADER.SizeOfImage)
 u.mem_map(BASE,size);u.mem_write(BASE,pe.pe.get_memory_mapped_image().ljust(size,b'\0'))
 u.mem_map(STACK,0x10000);u.mem_write(STACK,bytes([seed])*0x10000);u.mem_write(SP,pack(STOP))
 if not native:
  for va,data in [*code.values(),*code.readonly.values()]:u.mem_map(va,d.align(len(data)));u.mem_write(va,data)
 def put(r,v):u.mem_write(BASE+r,pack(v))
 u.mem_write(STACK+0x100,b'\x06');put(0x70f24,STACK+0x100);u.mem_write(STACK+0x1000,bytes(0x200))
 put(0x7217c,STACK+0x1000);put(0x7200c,STACK+0x1000)
 for r in (0x71378,0x713a8,0x713aa,0x713a0,0x7138c,0x713b6,0x713b4,0x71432,0x713ba):u.mem_write(BASE+r,b'\0\0')
 # The actual level-6 deferred tail: kinds 2024/2030 at alternate slots 10/13.
 put(0x7139c,BASE+0x585c0);put(0x734e0,STACK+0x3000)
 u.mem_write(BASE+0x7138c,b'\x0a\0');u.mem_write(BASE+0x713b6,b'\x11\0')
 u.mem_write(STACK+0x3000,bytes(17*0x94));u.mem_write(STACK+0x5000,bytes(0x134))
 sequence={'one':[36],'three':[36,35,48],'three35':[36,35,35],'four':[36,35,35,48],'seven':[36,35,48,35,48,48,48],'leaves':[36,48,48]}.get(tail)
 for index,kind in ([(10+i,0x2000+k) for i,k in enumerate(sequence)] if sequence else [(10,0x2024),(13,0x2023 if tail else 0x2030)]):
  a=STACK+0x3000+index*0x94;u.mem_write(a+0x2e,struct.pack('<H',kind));u.mem_write(a+0x50,pack(0x10000));u.mem_write(a+0x5c,pack(STACK+0x5000))
 if tail:
  # Explicit backing for two grid cells, row tables, and one distinct parent.
  parent_y={'early':0,'flag':64<<16,'normal':64<<16,'actual':64167033,'three':64<<16,'three35':64<<16,'four':64<<16,'seven':64<<16,'leaves':64<<16,'one':64<<16}[tail]
  u.mem_write(STACK+0x5000,pack(146935808 if tail=='actual' else 0)+pack(parent_y)+pack(8388608 if tail=='actual' else 0))
  u.mem_write(BASE+0x70d01,bytes([255 if tail=='flag' else 0]))
  u.mem_write(BASE+0x70ece,b'\x02' if tail=='actual' else b'\x01')
  u.mem_write(BASE+0x70d14,struct.pack('<H',18 if tail=='actual' else 1))
  for i in range(2):
   u.mem_write(BASE+0x70e2c+2*i,b'\0\0');u.mem_write(BASE+0x70e0c+2*i,struct.pack('<H',80 if tail=='actual' else 1))
   put(0x70dcc+4*i,STACK+0x9000)
  u.mem_write(STACK+0x9000,bytes(0x3000))
 if not native:
  put(0x585c0+35*8+4,code['_eng1_native_code_target_00f0a0'][0])
  put(0x585c0+36*8+4,code['_eng1_native_code_target_00f180'][0]);put(0x585c0+48*8+4,code['_follow_attachment_scale'][0])
 u.mem_write(BASE+0x71440,bytes(0x8c0));put(0x70cbc,0);put(0x6fea0,STACK+0x2000 if pending else 0)
 u.mem_write(STACK+0x2000,colors);u.mem_write(BASE+0x5a7b0,colors);u.mem_write(BASE+0x5a7b8,colors)
 put(0x71ae0,count)
 for i in range(count):put(0x71ae4+4*i,STACK+0x2000)
 u.reg_write(UC_X86_REG_ESP,SP)
 for reg in (UC_X86_REG_EBX,UC_X86_REG_EBP,UC_X86_REG_ESI,UC_X86_REG_EDI):u.reg_write(reg,(seed*0x01010101)&0xffffffff)
 writes={};lanes=[];calls=[];flag=None;P=SP-16;module_writes=set();guard_before=None;guarded=False;services=[]
 def wh(uc,access,a,n,v,data):
  if BASE<=a<BASE+size:module_writes.update(range(a,a+n))
  if P-0x40<=a<P:writes[a]={'rva':hex(uc.reg_read(UC_X86_REG_EIP)-BASE),'value':v&((1<<(8*n))-1)}
 def ret(uc):
  sp=uc.reg_read(UC_X86_REG_ESP);uc.reg_write(UC_X86_REG_EIP,struct.unpack('<I',uc.mem_read(sp,4))[0]);uc.reg_write(UC_X86_REG_ESP,sp+4)
 def hook(uc,a,n,data):
  nonlocal flag,guard_before,guarded
  if not native and a==code['_eng1_call_26730'][0] and guard_variant:
   if guard_variant=='spatial_count':put(0x714c0,1)
   elif guard_variant=='deferred_count':put(0x71ce0,8)
   elif guard_variant=='active_kind':u.mem_write(STACK+0x1000+0x2e,b'\x01\0')
   elif guard_variant=='first_kind':u.mem_write(STACK+0x3000+10*0x94+0x2e,b'\x01\0')
   elif guard_variant=='last_kind':u.mem_write(STACK+0x3000+13*0x94+0x2e,b'\x01\0')
   elif guard_variant=='first_callback':put(0x585c0+36*8+4,BASE+0xc720)
   elif guard_variant=='last_callback':put(0x585c0+48*8+4,BASE+0xc720)
   elif guard_variant=='null_parent':u.mem_write(STACK+0x3000+13*0x94+0x5c,pack(0))
   elif guard_variant=='trailing_parent_alias':u.mem_write(STACK+0x3000+11*0x94+0x5c,pack(STACK+0x3000+12*0x94))
   elif guard_variant=='parent_flag':u.mem_write(STACK+0x5000+0x50,pack(8))
   elif guard_variant=='parent_alias':u.mem_write(STACK+0x3000+13*0x94+0x5c,pack(STACK+0x3000+13*0x94))
   elif guard_variant=='exceptional_y':u.mem_write(STACK+0x5000+4,pack(0x5f1c0000))
   elif guard_variant=='partial_overlap':put(0x6fea0,BASE+0x5a7b1)
   elif guard_variant=='negative_color_count':put(0x71ae0,-1)
   elif guard_variant=='large_color_count':put(0x71ae0,136)
   elif guard_variant=='large_camera_count':put(0x71680,416)
   else:raise AssertionError(guard_variant)
   guard_before=bytes(u.mem_read(BASE,size))
  if a==BASE+0x70000:
   assert guard_variant and guard_before==bytes(u.mem_read(BASE,size))
   guarded=True;uc.emu_stop();return
  if a==BASE+0x5a60:
   sp=uc.reg_read(UC_X86_REG_ESP);calls.append(list(struct.unpack('<6i',uc.mem_read(sp+4,24))));uc.emu_stop();return
  if a in (BASE+0x20b50,BASE+0x299d0,BASE+0x2a880):
   arity={BASE+0x20b50:4,BASE+0x299d0:1,BASE+0x2a880:3}[a];sp=uc.reg_read(UC_X86_REG_ESP)
   services.append({'rva':hex(a-BASE),'args':list(struct.unpack('<'+'I'*arity,uc.mem_read(sp+4,arity*4)))})
  if a==BASE+0x20b50 and not (tail and native and struct.unpack('<I',uc.mem_read(uc.reg_read(UC_X86_REG_ESP),4))[0]==BASE+0xf12f):uc.reg_write(UC_X86_REG_EAX,0x7fff7fff if tail and (not native) and len([q for q in services if q['rva']=='0x20b50'])>1 else grid);ret(uc);return
  if not native and a==BASE+0x299d0:module_writes.update(range(BASE+0x6fed8,BASE+0x6fedc));uc.mem_write(BASE+0x6fed8,pack(0));uc.reg_write(UC_X86_REG_EAX,0x7fff);ret(uc);return
  if not native and a==BASE+0x2a880:uc.reg_write(UC_X86_REG_EAX,0);ret(uc);return
  if native:
   assert any(BASE+x<=a<BASE+y for x,y in [(0x25d00,0x26040),(0x26730,0x26cd0),(0x2a880,0x2a950),(0x30e40,0x30e5a),(0xf0a0,0xf380),(0x20b50,0x20d30),(0x1e810,0x1e870),(0x299d0,0x29b80)]),hex(a)
   if a==BASE+0x26b45:
    sp=uc.reg_read(UC_X86_REG_ESP);i=uc.reg_read(UC_X86_REG_ECX)
    rd=lambda off:struct.unpack('<H',uc.mem_read(sp+i+off,2))[0]
    lanes.append({'lane':i//4,'target':rd(0x14),'current':rd(0x34),'target_writer':writes.get(sp+i+0x14),'current_writer':writes.get(sp+i+0x34)})
   if a==BASE+0x26c71:flag=uc.reg_read(UC_X86_REG_EDX)
  else:assert any(v<=a<v+len(b) for v,b in code.values()),hex(a)
 u.hook_add(ux.UC_HOOK_CODE,hook);u.hook_add(ux.UC_HOOK_MEM_WRITE,wh)
 u.emu_start(BASE+0x25d00 if native else code['_dispatch_local_25d00'][0],STOP,count=100000)
 state={hex(r):bytes(u.mem_read(BASE+r,n)).hex() for r,n in [(0x70cbc,4),(0x5a7b0,6),(0x5a7b8,6),(0x6fea0,4),(0x71440,0x8c0),(0x6fec0,6),(0x71376,2)]}
 state['alt']=bytes(u.mem_read(STACK+0x3000,17*0x94)).hex()
 state['parent']=bytes(u.mem_read(STACK+0x5000,0x134)).hex()
 state['module_write_bytes']={hex(a-BASE):bytes(u.mem_read(a,1)).hex() for a in sorted(module_writes)}
 return {'calls':calls,'state':state,'guarded':guarded,'services':services}, {'lanes':lanes,'flag':flag}

def main():
 a=argparse.ArgumentParser();add_compiler_arguments(a);a.add_argument('--output',type=Path,required=True);args=a.parse_args();status=dispatch_both(args,'report.json')
 if status is not None:return status
 args.output.mkdir(parents=True,exist_ok=True)
 assert d.file_digest(ROOT/'assets/pc/HERCULES/ENG1.DLL')=='01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
 runtime=d.verify_runtime(ux,d.UNICORN_DEPS);proof,code=build(args.output,args.compiler);cases=[]
 for seed in [0,1,0x55,0xaa,0xff]:
  for colors in [bytes([0,0,0,128,128,128]),bytes([255,1,2,3,4,5])]:
   for count,pending,grid in [(0,False,0),(0,False,256),(0,True,257),(0,True,0x7fff),(1,False,0),(3,True,0),(127,False,0)]:
    left,stack=run(code,seed,True,colors,count,pending,grid);right,_=run(code,seed,False,colors,count,pending,grid)
    assert left==right,(seed,count,pending,{k:(str(left['state'][k])[:250],str(right['state'][k])[:250]) for k in left['state'] if left['state'][k]!=right['state'][k]},left['calls'],right['calls'])
    assert stack['lanes'][7]['current']==0x5f1a and stack['lanes'][7]['target']==0xf21c
    if count==0:assert stack['flag']==1
    cases.append({'seed':seed,'colors':colors.hex(),'count':count,'pending':pending,'grid':grid,'equal':True,'flag':stack['flag']})
 for tail in ('early','flag','normal','actual','three','three35','four','seven','leaves','one'):
  for seed in (0,1,0x55,0xaa,0xff):
   colors=bytes([0,0,0,128,128,128])
   left,stack=run(code,seed,True,colors,tail=tail);right,_=run(code,seed,False,colors,tail=tail)
   assert left==right,(tail,seed,{k:(left[k],right[k]) for k in left if left[k]!=right[k]})
   lane=stack['lanes'][7]
   assert lane['current']==0x5f1a and stack['flag']==1,(tail,stack)
   expected={'early':0xfffe,'flag':62,'normal':32,'actual':32,'three':32,'three35':32,'four':32,'seven':32,'leaves':0xf21c,'one':0xf21c}[tail]
   assert lane['target']==expected,(tail,lane)
   cases.append({'tail':tail,'seed':seed,'equal':True,'flag':1,'eighth_lane':lane})
 guards=[]
 for variant in ['spatial_count','deferred_count','active_kind','first_kind','last_kind','first_callback','last_callback','partial_overlap','negative_color_count','large_color_count','large_camera_count']:
  result,_=run(code,0,False,bytes([0,0,0,128,128,128]),guard_variant=variant)
  assert result['guarded'] and not result['calls'],variant
  guards.append(variant)
 for variant in ('parent_flag','parent_alias','exceptional_y','null_parent','trailing_parent_alias'):
  result,_=run(code,0,False,bytes([0,0,0,128,128,128]),guard_variant=variant,tail='three' if variant=='trailing_parent_alias' else 'normal')
  assert result['guarded'] and not result['calls'],variant
  guards.append(variant)
 report={'schema':1,'harness_sha256':d.file_digest(Path(__file__)),'oracle_sha256':d.file_digest(ROOT/'assets/pc/HERCULES/ENG1.DLL'),'guard_cases':guards,'all_equal':True,'cases':cases,'compiler':proof,'emulator':runtime,'stack_example':run(code,0,True,bytes([0,0,0,128,128,128]))[1],'scope':'120 finite cases of the actual f180/1e810 deferred tail, real native25d00/2a880/30e40/f180/299d0/1e810/26730 versus fresh canonical source composition. The f0a0 tail runs real native20b50 with early flag/Y exits and an in-bounds zero-cell row, including actual tick40 geometry and the tick98 three-callback tail. Saved ECX/weight stack writes are observed. F180 grid scan return recorder covers 0,256,257,32767; empty spatial list query source recorder supplies original-backed 0x7fff/zero support pointer. Type-zero collision prefix bounds source recorder returns zero. Ordered bounds/grid/height call arguments, all machine writes to module data, actor and parent buffers, pending/color records and six 5a60 arguments are compared; sixteen source-only guards leave engine data unchanged. No oracle startup, matching acceptance or full gameplay equivalence claim.'}
 (args.output/'report.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());print('PASS',len(cases),args.compiler)
if __name__=='__main__':raise SystemExit(main())
