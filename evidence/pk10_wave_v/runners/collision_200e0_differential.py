from __future__ import annotations
import hashlib,json,os,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from legacy_replay import ReplayToolchain,sha
from coff import COFF
from pe import PE
from title_link import read_map
sys.path.insert(0,'C:/tools/hercules/renderer-oracle-python')
import unicorn
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_EAX,UC_X86_REG_EIP,UC_X86_REG_ESP,UC_X86_REG_EBX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP

ORACLE=ROOT/'assets/pc/HERCULES/ENG1.DLL';ORACLE_SHA='01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
SOURCE=ROOT/'src/eng1/collision_query.c';DATA=0x61000000;AREA=DATA+0x100;ACTOR=DATA+0x200
STACK=0x62000000;SP=STACK+0x8000;STOP=STACK+0xf000
NV=[UC_X86_REG_EBX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP];SEEDS=[0x12345678,0x23456789,0x3456789a,0x456789ab]
pack=lambda value:struct.pack('<I',value&0xffffffff)

class ToolProxy:
    def __init__(self,replay):self.replay=replay
    def __truediv__(self,item):
        if item=='bin':return self
        if item in ('bin/link.exe','link.exe'):return self.replay.linker
        raise ValueError(item)
    def __str__(self):return str(self.replay.executable.parent)

def build(kind,out):
    out.mkdir(parents=True,exist_ok=True);replay=ReplayToolchain(kind,out)
    service=out/'actor_bounds_service.c'
    service.write_text('''#include "actor_bounds_2a880.h"\nint __cdecl actor_bounds_2a880(void *actor, Query2a170Bounds *bounds, unsigned long mode) { (void)actor; (void)bounds; (void)mode; return 0; }\n''',encoding='ascii')
    objects=[];commands=[];sizes={}
    for source in (SOURCE,service):
        obj,cmd=replay.compile_source(source,['/O2','/I'+str(ROOT/'src/eng1')]);objects.append(obj);commands.append(cmd)
        if source==SOURCE:sizes['_eng1_200e0']=COFF(obj).function('_eng1_200e0')['size']
    image=out/'fixture.dll';mapfile=out/'fixture.map';command=[str(replay.linker),'/NOLOGO','/DLL','/NOENTRY','/NODEFAULTLIB','/INCREMENTAL:NO','/OPT:NOREF','/BASE:0x45000000','/OUT:'+str(image),'/MAP:'+str(mapfile),*map(str,objects)]
    old_env=os.environ.copy()
    try:
        for key in ('CL','_CL_','LINK','_LINK_','INCLUDE','LIB'):os.environ.pop(key,None)
        os.environ.update(replay.environment());result=subprocess.run(command,cwd=out,env=os.environ.copy(),capture_output=True,text=True,timeout=60)
    finally:os.environ.clear();os.environ.update(old_env)
    (out/'link.log').write_text(result.stdout+result.stderr,encoding='utf-8')
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    return replay,PE(image),read_map(mapfile),sizes,dict(commands=commands+[command],objects=[dict(source=str(s),sha256=sha(o)) for s,o in zip((SOURCE,service),objects)],image_sha256=sha(image))

def cases():
    base_area=[0,0,0,10,10,10];base_bounds=[0,0,0,10,10,10]
    yield dict(name='helper-zero',area=base_area,bounds=[100,-100,0,0,0,0],helper_result=0)
    yield dict(name='fully-touching',area=base_area,bounds=base_bounds,helper_result=1)
    planes=[
      ('actor-y-below-area',[0,0,0,10,10,10],[0,-1,0,10,-1,10]),
      ('actor-z-below-area',[0,0,0,10,10,10],[0,0,-1,10,10,-1]),
      ('area-x-below-actor',[0,0,0,0,10,10],[1,0,0,10,10,10]),
      ('area-z-below-actor',[0,0,0,10,10,0],[0,0,1,10,10,10]),
      ('area-y-below-actor',[0,0,0,10,0,10],[0,1,0,10,10,10]),
      ('actor-x-below-area',[0,0,0,10,10,10],[-1,0,0,-1,10,10]),
    ]
    for name,area,bounds in planes:yield dict(name='gap-'+name,area=area,bounds=bounds,helper_result=1)
    touches=[
      ('actor-y-touch',[0,0,0,10,10,10],[0,0,0,10,0,10]),
      ('actor-z-touch',[0,0,0,10,10,10],[0,0,0,10,10,0]),
      ('area-x-touch',[0,0,0,0,10,10],[0,0,0,10,10,10]),
      ('area-z-touch',[0,0,0,10,10,0],[0,0,0,10,10,10]),
      ('area-y-touch',[0,0,0,10,0,10],[0,0,0,10,10,10]),
      ('actor-x-touch',[0,0,0,10,10,10],[0,0,0,0,10,10]),
    ]
    for name,area,bounds in touches:yield dict(name=name,area=area,bounds=bounds,helper_result=1)
    for delta in (-2049,-2048,-2047,2047,2048,2049):
        area=[delta,0,0,delta+10,10,10]
        yield dict(name=f'x-delta-{delta}',area=area,bounds=base_bounds,helper_result=1)
    edge_cases=[
      ('signed-min-area',[-32768,-32768,-32768,-32760,32767,32767],[-32768,-32768,-32768,32767,32767,32767]),
      ('signed-max-area',[32760,-32768,-32768,32767,32767,32767],[32760,-32768,-32768,32767,32767,32767]),
      ('signed-min-actor',[-32768,0,0,-32760,10,10],[-32768,0,0,-32760,10,10]),
      ('signed-mixed-touch',[32767,-32768,1,32767,32767,20],[32767,-32768,1,32767,32767,20]),
    ]
    for name,area,bounds in edge_cases:yield dict(name=name,area=area,bounds=bounds,helper_result=1)
    for result in (1,2,0x80000000):yield dict(name=f'helper-truthy-{result:08x}',area=base_area,bounds=[0,0,0,10,10,10],helper_result=result)

def execute(pe,symbols,size,case,original):
    u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.image_base;extent=(pe.pe.OPTIONAL_HEADER.SizeOfImage+0xfff)&~0xfff
    u.mem_map(base,extent);u.mem_write(base,pe.pe.get_memory_mapped_image().ljust(extent,b'\0'));u.mem_map(DATA,0x4000);u.mem_map(STACK,0x10000)
    u.mem_write(DATA,bytes(0x4000));u.mem_write(STACK,bytes([0xc7])*0x10000)
    area_ptr=AREA;actor_ptr=ACTOR;u.mem_write(area_ptr,struct.pack('<6h',*case['area']));u.mem_write(actor_ptr,bytes(12))
    entry=base+0x200e0 if original else symbols['_eng1_200e0'];service=base+0x2a880 if original else symbols['_actor_bounds_2a880']
    frame=pack(STOP)+pack(area_ptr)+pack(actor_ptr)+bytes([0x93])*32;u.mem_write(SP,frame);u.reg_write(UC_X86_REG_ESP,SP)
    for reg,value in zip(NV,SEEDS):u.reg_write(reg,value)
    events=[]
    def read32(at):return struct.unpack('<I',u.mem_read(at,4))[0]
    def code(uc,address,n,user):
        if address==STOP:uc.emu_stop();return
        if address==service:
            sp=uc.reg_read(UC_X86_REG_ESP);actor=read32(sp+4);out=read32(sp+8);mode=read32(sp+12)
            before=bytes(uc.mem_read(out,12));area_before=list(struct.unpack('<6h',uc.mem_read(area_ptr,12)))
            assert actor==actor_ptr and mode==0 and STACK<=out and out+12<=SP
            result=case['helper_result']
            if result:uc.mem_write(out,struct.pack('<6h',*case['bounds']))
            after=bytes(uc.mem_read(out,12))
            events.append(dict(target='actor_bounds_2a880',arguments=[actor,'stack-local',mode],area_at_call=area_before,output_before=before.hex(),output_after=after.hex(),result=result))
            uc.reg_write(UC_X86_REG_EAX,result&0xffffffff);uc.reg_write(UC_X86_REG_EIP,read32(sp));uc.reg_write(UC_X86_REG_ESP,sp+4);return
        if original:assert base+0x200e0<=address<base+0x200e0+208,hex(address)
        else:
            section=next(s for s in pe.pe.sections if int(s.Characteristics)&0x20000000)
            lo=base+int(section.VirtualAddress);hi=lo+max(int(section.Misc_VirtualSize),int(section.SizeOfRawData))
            assert lo<=address<hi,hex(address)
    def write(uc,access,address,n,value,user):
        if STACK<=address and address+n<=STACK+0x10000:return
        if AREA<=address and address+n<=AREA+12:return
        raise AssertionError(('unmodeled write',hex(address),n))
    u.hook_add(UC_HOOK_CODE,code);u.hook_add(UC_HOOK_MEM_WRITE,write);u.emu_start(entry,STOP+1,count=30000)
    assert u.reg_read(UC_X86_REG_EIP)==STOP and u.reg_read(UC_X86_REG_ESP)==SP+4
    assert [u.reg_read(r) for r in NV]==SEEDS
    assert bytes(u.mem_read(SP,4))==pack(STOP) and bytes(u.mem_read(SP+12,32))==bytes([0x93])*32
    return dict(result=u.reg_read(UC_X86_REG_EAX),events=events,area_after=list(struct.unpack('<6h',u.mem_read(area_ptr,12))),actor_after=bytes(u.mem_read(actor_ptr,12)).hex())

def run_one(kind):
    out=ROOT/'work'/'pk10'/'collision_200e0'/kind;replay,candidate,symbols,sizes,build_receipt=build(kind,out);native=PE(ORACLE);assert sha(ORACLE)==ORACLE_SHA
    results=[]
    for case in cases():
        a=execute(native,{},208,case,True);b=execute(candidate,symbols,sizes['_eng1_200e0'],case,False)
        assert a==b,dict(case=case,native=a,source=b)
        results.append(dict(case=case,result=a))
    receipt=dict(compiler=kind,all_equal=True,case_count=len(results),scope='24 finite original/source Unicorn comparisons: helper EAX false/truthy values, six signed separation planes, six touching planes, x-delta thresholds ±2049/±2048/±2047, signed WORD extremes, modeled helper arguments and stack-local output bytes at call boundaries, final area memory, actor memory, EAX, ESP and callee-saved registers. The actor-bounds producer is modeled identically; no actor extent or resource behavior claim.',oracle_sha256=ORACLE_SHA,source_sha256=sha(SOURCE),build=build_receipt,compile_replay=replay.receipt(),cases=results)
    (out/'report.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');return receipt

def main():
    reports=[run_one(kind) for kind in ('vc5','modern')]
    aggregate=dict(schema='pk10.collision_fixture.v1',target_ids=['ENG1:200e0'],all_equal=all(r['all_equal'] for r in reports),case_count=min(r['case_count'] for r in reports),compiler_calls=sum(r['compile_replay']['compiler_calls'] for r in reports),reports=[dict(compiler=r['compiler'],case_count=r['case_count'],sha256=sha(ROOT/'work'/'pk10'/'collision_200e0'/r['compiler']/'report.json')) for r in reports])
    path=ROOT/'work'/'pk10'/'collision_200e0_both.json';path.write_text(json.dumps(aggregate,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:aggregate[k] for k in ('target_ids','all_equal','case_count','compiler_calls')}))
if __name__=='__main__':main()

