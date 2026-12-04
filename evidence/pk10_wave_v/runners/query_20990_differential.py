from __future__ import annotations
import hashlib, json, os, struct, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from legacy_replay import ReplayToolchain,sha
from coff import COFF
from pe import PE
from title_link import read_map
sys.path.insert(0,'C:/tools/hercules/renderer-oracle-python')
import unicorn
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_EAX,UC_X86_REG_EIP,UC_X86_REG_ESP,UC_X86_REG_EBX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP

ORACLE=ROOT/'assets/pc/HERCULES/ENG1.DLL';ORACLE_SHA='01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
SOURCES=[ROOT/'src/eng1/query_20990.c',ROOT/'src/eng1/grid_query_data.c',ROOT/'src/eng1/payload_dispatch_data.c']
DATA=0x61000000;PROGRAM=DATA+0x1000;STACK=0x62000000;SP=STACK+0x8000;STOP=STACK+0xf000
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
    service=out/'incomplete_hook.c'
    service.write_text('void __cdecl eng1_incomplete_behavior(unsigned long rva,const char *reason) { (void)rva; (void)reason; for (;;) {} }\n',encoding='ascii')
    sources=[*SOURCES,service];objects=[];commands=[];sizes={}
    for source in sources:
        obj,cmd=replay.compile_source(source,['/O2']);objects.append(obj);commands.append(cmd)
        if source==SOURCES[0]:sizes['_query_decode_20990']=COFF(obj).function('_query_decode_20990')['size']
    image=out/'fixture.dll';mapfile=out/'fixture.map'
    command=[str(replay.linker),'/NOLOGO','/DLL','/NOENTRY','/NODEFAULTLIB','/INCREMENTAL:NO','/OPT:NOREF','/BASE:0x45000000','/OUT:'+str(image),'/MAP:'+str(mapfile),*map(str,objects)]
    old_env=os.environ.copy()
    try:
        for key in ('CL','_CL_','LINK','_LINK_','INCLUDE','LIB'):os.environ.pop(key,None)
        os.environ.update(replay.environment())
        result=subprocess.run(command,cwd=out,env=os.environ.copy(),capture_output=True,text=True,timeout=60)
    finally:os.environ.clear();os.environ.update(old_env)
    (out/'link.log').write_text(result.stdout+result.stderr,encoding='utf-8')
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    pe=PE(image);symbols=read_map(mapfile)
    return replay,pe,symbols,sizes,dict(commands=commands+[command],objects=[dict(source=str(s),sha256=sha(o)) for s,o in zip(sources,objects)],image_sha256=sha(image))

def base_data():
    scalar=bytearray(8);scalar[0]=0;scalar[1]=10;scalar[2]=30
    row=bytearray(8);row[0]=1;row[1]=4;row[2]=20
    two=bytearray(32);two[0]=0x16;two[1]=64
    return [
      dict(name='tag-0-scalar',x=32,y=0,program=scalar,expected=40),
      dict(name='tag-0-negative-sample',x=32,y=0,program=bytearray([0,255,30,0,0,0,0,0]),expected=0xffffffff),
      dict(name='tag-0-sentinel-64',x=32,y=0,program=bytearray([0,64,30,0,0,0,0,0]),expected=0),
      dict(name='tag-0-sentinel-65',x=32,y=0,program=bytearray([0,65,30,0,0,0,0,0]),expected=2),
      dict(name='tag-0-sentinel-127',x=32,y=0,program=bytearray([0,127,30,0,0,0,0,0]),expected=126),
      dict(name='tag-1-row',x=16,y=0,program=row,expected=24),
      dict(name='tag-1-sentinel-64',x=0,y=0,program=bytearray([1,64,20,0,0,0,0,0]),expected=0),
      dict(name='tag-1-sentinel-65',x=0,y=0,program=bytearray([1,65,20,0,0,0,0,0]),expected=2),
      dict(name='tag-1-sentinel-127',x=0,y=0,program=bytearray([1,127,20,0,0,0,0,0]),expected=126),
      dict(name='tag-16-sentinel-64',x=0,y=0,program=bytearray([0x16,64])+bytearray(30),expected=0),
      dict(name='tag-16-sentinel-65',x=0,y=0,program=bytearray([0x16,65])+bytearray(30),expected=2),
      dict(name='tag-16-sentinel-127',x=0,y=0,program=bytearray([0x16,127])+bytearray(30),expected=126),
      dict(name='tag-16-bilinear',x=2,y=16,program=bytearray([0x16,0,0,10,20,0,0,30,40,50])+bytearray(22),expected=32,sequence_mutations={0:16,4:3}),
      dict(name='tag-16-live-lane-2-update',x=2,y=16,program=bytearray([0x16,0,0,10,20,0,0,30,40,50])+bytearray(22),expected=30,sequence_mutations={0:0,4:3}),
      dict(name='tag-16-live-lane-3-stride-update',x=2,y=16,program=bytearray([0x16,0,0,10,20,0,0,30,40,50])+bytearray(22),expected=37,sequence_mutations={0:16,4:4}),
    ]

def execute(pe,symbols,size,case,original,expect_guard=False):
    u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.image_base;extent=(pe.pe.OPTIONAL_HEADER.SizeOfImage+0xfff)&~0xfff
    u.mem_map(base,extent);u.mem_write(base,pe.pe.get_memory_mapped_image().ljust(extent,b'\0'));u.mem_map(DATA,0x10000);u.mem_map(STACK,0x10000)
    entry=base+0x20990 if original else symbols['_query_decode_20990'];limit=(entry+448) if original else None
    if not original:
        executable=[]
        for section in pe.pe.sections:
            if int(section.Characteristics)&0x20000000:
                lo=base+int(section.VirtualAddress);hi=lo+max(int(section.Misc_VirtualSize),int(section.SizeOfRawData));executable.append((lo,hi))
    prefix=base+0x5e0d0 if original else symbols['_g_eng1_grid_query_coefficient_prefix_5e0d0']
    sequence=base+0x5e138 if original else symbols['_g_actor_group_sequence_5e138']
    original_seq=bytes(pe.read_rva(0x5e138,0x70)) if original else bytes(pe.read_rva(sequence-base,0x70))
    seq=bytearray(original_seq)
    for offset,value in case.get('sequence_mutations',{}).items():struct.pack_into('<I',seq,offset,value)
    u.mem_write(sequence,bytes(seq))
    program=bytearray(case['program']);program_address=PROGRAM
    u.mem_write(program_address,bytes(program))
    frame=pack(STOP)+pack(case['x'])+pack(case['y'])+pack(program_address)+bytes([0x93])*32
    u.mem_write(SP,frame);u.reg_write(UC_X86_REG_ESP,SP)
    for reg,value in zip(NV,SEEDS):u.reg_write(reg,value)
    reads=[];writes=[];guard=[]
    guard_address=None if original else symbols.get('_eng1_incomplete_behavior')
    def get32(at):return struct.unpack('<I',u.mem_read(at,4))[0]
    def code(uc,address,n,user):
        if address==STOP:uc.emu_stop();return
        if guard_address is not None and address==guard_address:
            sp=uc.reg_read(UC_X86_REG_ESP);guard.append(get32(sp+4));uc.emu_stop();return
        if original:assert entry<=address<limit,hex(address)
        else:assert any(lo<=address<hi for lo,hi in executable),hex(address)
    def read(uc,access,address,n,value,user):
        if program_address<=address and address+n<=program_address+len(program):
            at=address-program_address;reads.append(['program',at,n,bytes(uc.mem_read(address,n)).hex()]);return
        for name,start,length in (('prefix',prefix,104),('sequence',sequence,112)):
            if start<=address and address+n<=start+length:
                at=address-start;reads.append([name,at,n,bytes(uc.mem_read(address,n)).hex()]);return
        if STACK<=address and address+n<=STACK+0x10000:return
        raise AssertionError(('unmodeled read',hex(address),n))
    def write(uc,access,address,n,value,user):
        if STACK<=address and address+n<=STACK+0x10000:return
        raise AssertionError(('unmodeled write',hex(address),n))
    u.hook_add(UC_HOOK_CODE,code);u.hook_add(UC_HOOK_MEM_READ,read);u.hook_add(UC_HOOK_MEM_WRITE,write)
    u.emu_start(entry,STOP+1,count=30000)
    if guard:
        return dict(guard_rva=guard[0],reads=reads)
    assert u.reg_read(UC_X86_REG_EIP)==STOP and u.reg_read(UC_X86_REG_ESP)==SP+4
    assert [u.reg_read(r) for r in NV]==SEEDS
    assert bytes(u.mem_read(SP,4))==pack(STOP)
    assert bytes(u.mem_read(SP+16,32))==bytes([0x93])*32
    after=bytes(u.mem_read(sequence,112))
    return dict(result=u.reg_read(UC_X86_REG_EAX),reads=reads,sequence_after_sha256=hashlib.sha256(after).hexdigest(),sequence_unchanged=after==bytes(seq))

def run_one(kind):
    out=ROOT/'work'/'pk10'/'query_20990'/kind;replay,candidate,symbols,sizes,build_receipt=build(kind,out)
    native=PE(ORACLE);assert sha(ORACLE)==ORACLE_SHA
    prefix_native=native.read_rva(0x5e0d0,104);seq_native=native.read_rva(0x5e138,112)
    prefix_candidate=candidate.read_rva(symbols['_g_eng1_grid_query_coefficient_prefix_5e0d0']-candidate.image_base,104)
    seq_candidate=candidate.read_rva(symbols['_g_actor_group_sequence_5e138']-candidate.image_base,112)
    assert prefix_native==prefix_candidate and seq_native==seq_candidate
    results=[]
    for case in base_data():
        a=execute(native,{},448,case,True);b=execute(candidate,symbols,sizes['_query_decode_20990'],case,False)
        assert a==b,dict(case={k:v.hex() if isinstance(v,bytearray) else v for k,v in case.items()},native=a,source=b)
        assert a['result']==case['expected'] and a['sequence_unchanged']
        results.append(dict(case={k:v.hex() if isinstance(v,bytearray) else v for k,v in case.items()},native=a,source=b))
    # Caller-valid native cases are complete. The wrap and unsupported-owner paths are source-only controls.
    control=dict(name='source-wrap-control',x=0x7fffffff,y=0,program=bytearray([1,1,0,0,0,0,0,0]))
    control_result=execute(candidate,symbols,sizes['_query_decode_20990'],control,False)
    assert control_result['result']==2
    guards=[]
    for name,tag,expected in [('negative-tag-owner-guard',0xff,0x5e1c0),('index-13-lane-guard',13,0x5e1a8)]:
        case=dict(name=name,x=0,y=0,program=bytearray([tag,2,3])+bytearray(29))
        result=execute(candidate,symbols,sizes['_query_decode_20990'],case,False,True)
        assert result.get('guard_rva')==expected,(case,result,expected)
        guards.append(dict(name=name,guard_rva=hex(expected),reads=result['reads']))
    receipt=dict(compiler=kind,all_equal=True,case_count=len(results),scope='Fifteen caller-shaped original/source Unicorn comparisons: tag-zero and tag-one scalar branches, 0x16 bilinear branch, 64/65/127 sentinels, signed negative sample, shared coefficient-owner mutation/restoration, result, external call boundary (none), coefficient/program read transcript, stack, callee-saved registers and final sequence memory. Source-only wrap plus two measured-owner fail guards are separate.',oracle_sha256=ORACLE_SHA,source_sha256={str(s.relative_to(ROOT)):sha(s) for s in SOURCES},providers={'coefficient_prefix_rva':'0x5e0d0','coefficient_prefix_size':104,'sequence_alias_rva':'0x5e138','sequence_alias_size':112,'prefix_sha256':hashlib.sha256(prefix_native).hexdigest(),'sequence_sha256':hashlib.sha256(seq_native).hexdigest()},build=build_receipt,compile_replay=replay.receipt(),cases=results,source_only={'wrap_control':dict(result=control_result['result'],reads=control_result['reads']),'owner_guards':guards})
    (out/'report.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    return receipt

def main():
    reports=[run_one(kind) for kind in ('vc5','modern')]
    aggregate=dict(schema='pk10.query_decoder_fixture.v1',target_ids=['ENG1:20990'],all_equal=all(r['all_equal'] for r in reports),case_count=min(r['case_count'] for r in reports),source_only_controls=3,compiler_calls=sum(r['compile_replay']['compiler_calls'] for r in reports),reports=[dict(compiler=r['compiler'],case_count=r['case_count'],sha256=sha(ROOT/'work'/'pk10'/'query_20990'/r['compiler']/'report.json')) for r in reports])
    path=ROOT/'work'/'pk10'/'query_20990_both.json';path.write_text(json.dumps(aggregate,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:aggregate[k] for k in ('target_ids','all_equal','case_count','source_only_controls','compiler_calls')}))
if __name__=='__main__':main()
