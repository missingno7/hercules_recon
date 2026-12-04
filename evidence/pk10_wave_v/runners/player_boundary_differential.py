from __future__ import annotations
import json, os, struct, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
from legacy_replay import ReplayToolchain, sha
from coff import COFF
from pe import PE
from title_link import read_map
sys.path.insert(0, 'C:/tools/hercules/renderer-oracle-python')
import unicorn
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP

ORACLE=ROOT/'assets/pc/HERCULES/ENG1.DLL'
ORACLE_SHA='01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
SOURCE=ROOT/'src/eng1/player_boundary_19c30.c'
DATA=0x61000000; ACTOR=DATA+0x200; HEADER=DATA+0x1000
STACK=0x62000000; SP=STACK+0x8000; STOP=STACK+0xf000
SAVED=[UC_X86_REG_EBX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP]
SEEDS=[0x12345678,0x23456789,0x3456789a,0x456789ab]
pack=lambda value:struct.pack('<I',value&0xffffffff)

class ToolProxy:
    def __init__(self,replay): self.replay=replay
    def __truediv__(self,item):
        if item=='bin': return self
        if item in ('bin/link.exe','link.exe'): return self.replay.linker
        raise ValueError(item)
    def __str__(self): return str(self.replay.executable.parent)

def build(kind,out):
    out.mkdir(parents=True,exist_ok=True)
    replay=ReplayToolchain(kind,out)
    (out/'fixture_globals.c').write_text('''void *g_normal_actor_pool;\nshort g_camera_flags_70d10;\nsigned char g_active_category_70cfe;\nunsigned char *g_root_group_rows_70d5c[16];\nshort g_rebuilt_row_offsets_70e0c[32];\n''',encoding='ascii')
    objects=[];commands=[];sizes={}
    for source in (SOURCE,out/'fixture_globals.c'):
        obj,cmd=replay.compile_source(source,['/O2'])
        objects.append(obj);commands.append(cmd)
        if source==SOURCE:
            coff=COFF(obj)
            for name in ('_eng1_19c30','_eng1_19d30'):
                sizes[name]=coff.function(name)['size']
    image=out/'fixture.dll';mapfile=out/'fixture.map'
    command=[str(replay.linker),'/NOLOGO','/DLL','/NOENTRY','/NODEFAULTLIB','/INCREMENTAL:NO','/OPT:NOREF','/BASE:0x45000000','/OUT:'+str(image),'/MAP:'+str(mapfile),*map(str,objects)]
    old_env=os.environ.copy()
    try:
        for key in ('CL','_CL_','LINK','_LINK_','INCLUDE','LIB'): os.environ.pop(key,None)
        os.environ.update(replay.environment())
        result=subprocess.run(command,cwd=out,env=os.environ.copy(),capture_output=True,text=True,timeout=60)
    finally:
        os.environ.clear();os.environ.update(old_env)
    (out/'link.log').write_text(result.stdout+result.stderr,encoding='utf-8')
    if result.returncode: raise RuntimeError(result.stdout+result.stderr)
    return replay,PE(image),read_map(mapfile),sizes,dict(commands=commands+[command],object_sha256=[sha(x) for x in objects],image_sha256=sha(image))

def cases():
    q=1<<22
    offsets=[0]*32
    yield dict(name='camera-early-return',function='eng1_19c30',camera=1,width=10,height=6,x=0,y=0,offsets=offsets)
    for name,x,width,off0,off16 in [
        ('x-low-negative',-1,10,0,0),('x-low-edge',q,10,0,0),('x-low-above',q+1,10,0,0),
        ('x-upper-edge',9*q,10,0,0),('x-upper-over',9*q+1,10,0,0),
        ('x-inner-lower-clamp',4*q,10,8,2),('x-inner-stays',4*q,10,8,0),
        ('x-inner-upper-store-asymmetry',4*q,10,4,0),('x-three-quarter-edge',7*q,10,4,0),
        ('x-small-header',3*q+1,4,4,0),('x-wrapped-small-header',3*q+1,2,4,0)]:
        row=offsets.copy();row[0]=off0;row[16]=off16
        yield dict(name=name,function='eng1_19c30',camera=0,width=width,height=6,x=x,y=2*q,z=-7,offsets=row)
    for name,y,height in [('y-low-negative',-1,6),('y-low-edge',q,6),('y-low-above',q+1,6),
                          ('y-upper-edge',6*q,6),('y-upper-over',6*q+1,6),('y-zero-height',1,0)]:
        yield dict(name=name,function='eng1_19d30',camera=0,width=10,height=height,x=0x12345678,y=y,z=-7,offsets=offsets)

def execute(pe,symbols,sizes,case,original):
    u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.image_base
    extent=(pe.pe.OPTIONAL_HEADER.SizeOfImage+0xfff)&~0xfff
    u.mem_map(base,extent);u.mem_write(base,pe.pe.get_memory_mapped_image().ljust(extent,b'\0'))
    u.mem_map(DATA,0x5000);u.mem_map(STACK,0x10000)
    entry_name=case['function'];rva=0x19c30 if entry_name=='eng1_19c30' else 0x19d30
    entry=base+rva if original else symbols['_'+entry_name]
    size=(192 if entry_name=='eng1_19c30' else 64) if original else sizes['_'+entry_name]
    def addr(symbol,native_rva): return base+native_rva if original else symbols['_'+symbol]
    pool=addr('g_normal_actor_pool',0x72860);camera=addr('g_camera_flags_70d10',0x70d10)
    category=addr('g_active_category_70cfe',0x70cfe);rows=addr('g_root_group_rows_70d5c',0x70d5c)
    offsets=addr('g_rebuilt_row_offsets_70e0c',0x70e0c)
    u.mem_write(ACTOR,struct.pack('<III',case['x']&0xffffffff,case['y']&0xffffffff,case.get('z',0)&0xffffffff))
    u.mem_write(HEADER,b'\0'*4+struct.pack('<HH',case['width']&0xffff,case['height']&0xffff))
    u.mem_write(pool,pack(ACTOR));u.mem_write(camera,struct.pack('<h',case['camera']))
    u.mem_write(category,struct.pack('<b',0));u.mem_write(rows,pack(HEADER)+pack(0)*15)
    u.mem_write(offsets,struct.pack('<32h',*case['offsets']))
    frame=pack(STOP)+bytes([0x93])*32;u.mem_write(SP,frame);u.reg_write(UC_X86_REG_ESP,SP)
    for reg,value in zip(SAVED,SEEDS):u.reg_write(reg,value)
    writes=[]
    def code(uc,address,n,user):
        if address==STOP: uc.emu_stop();return
        assert entry<=address<entry+size,hex(address)
    def write(uc,access,address,n,value,user):
        if STACK<=address and address+n<=STACK+0x10000:return
        if ACTOR<=address and address+n<=ACTOR+12:
            writes.append([address-ACTOR,n,value&((1<<(8*n))-1)]);return
        raise AssertionError(('unexpected write',hex(address),n,hex(value&0xffffffff)))
    u.hook_add(UC_HOOK_CODE,code);u.hook_add(UC_HOOK_MEM_WRITE,write)
    u.emu_start(entry,STOP+1,count=30000)
    assert u.reg_read(UC_X86_REG_EIP)==STOP and u.reg_read(UC_X86_REG_ESP)==SP+4
    assert [u.reg_read(r) for r in SAVED]==SEEDS
    assert bytes(u.mem_read(SP,4))==pack(STOP) and bytes(u.mem_read(SP+4,32))==bytes([0x93])*32
    return dict(actor=bytes(u.mem_read(ACTOR,12)).hex(),global_cells=[bytes(u.mem_read(p,sz)).hex() for p,sz in ((pool,4),(camera,2),(category,1),(rows,64),(offsets,64))],header=bytes(u.mem_read(HEADER,8)).hex(),writes=sorted(writes))

def run_one(kind):
    out=ROOT/'work'/'pk10'/'player_boundary'/kind
    replay,candidate,symbols,sizes,build_receipt=build(kind,out)
    native=PE(ORACLE);assert sha(ORACLE)==ORACLE_SHA
    results=[]
    for case in cases():
        a=execute(native,{},sizes,case,True);b=execute(candidate,symbols,sizes,case,False)
        assert a==b,dict(case=case,native=a,source=b)
        results.append(dict(case=case,result=a))
    receipt=dict(compiler=kind,all_equal=True,case_count=len(results),by_function={name:sum(1 for r in results if r['case']['function']==name) for name in ('eng1_19c30','eng1_19d30')},scope='Finite original/source Unicorn comparison for camera early return, signed coordinate clamps, width/height edges and X upper-store asymmetry. Synthetic writable actor/header and measured globals only; no row/callback capacity or universal claim.',build=build_receipt,compile_replay=replay.receipt(),cases_sha256=__import__('hashlib').sha256(json.dumps(results,sort_keys=True).encode()).hexdigest(),scenarios=results)
    (out/'report.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    return receipt

def main():
    reports=[run_one(kind) for kind in ('vc5','modern')]
    aggregate=dict(schema='pk10.boundary_fixture.v1',target_ids=['eng1.19c30','eng1.19d30'],all_equal=all(r['all_equal'] for r in reports),compiler_calls=sum(r['compile_replay']['compiler_calls'] for r in reports),reports=[dict(compiler=r['compiler'],cases=r['case_count'],sha256=sha(ROOT/'work'/'pk10'/'player_boundary'/r['compiler']/'report.json')) for r in reports])
    path=ROOT/'work'/'pk10'/'player_boundary_both.json';path.write_text(json.dumps(aggregate,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:aggregate[k] for k in ('target_ids','all_equal','compiler_calls')}))
if __name__=='__main__':main()

