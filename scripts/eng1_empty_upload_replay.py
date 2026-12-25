"""Bounded A710 versus the active host wrapper/backend; no original OS load."""
import sys, struct, json, argparse
from pathlib import Path
sys.path[:0] = ['scripts', 'C:/tools/hercules/renderer-oracle-python']
import differential as d
from legacy_replay import ReplayToolchain, add_compiler_arguments, dispatch_both
from refinery_forms import function_text
from coff import COFF
from pe import PE
import unicorn as ux
from unicorn.x86_const import *
from unit_parts import part
ROOT=Path.cwd(); MEM=0x62000000; SP=MEM+0x8000; STOP=MEM+0xf000
pack=lambda n:struct.pack('<I',n&0xffffffff)

def build(out, kind):
    c=ReplayToolchain(kind,out)
    canonical=ROOT/'port/title_host.c'
    c.inputs[str(canonical)]=d.file_digest(canonical)
    c.inputs[str(Path(__file__).resolve())]=d.file_digest(Path(__file__))
    text='''typedef unsigned long uintptr_t;
#include <string.h>
typedef struct HERC_TEX_RECT16 {short x,y,width,height;} HERC_TEX_RECT16;
typedef struct HostRect {short x,y,w,h;} HostRect;
extern unsigned char *arena;
extern unsigned long arena_bytes;
extern int unsupported_service_exit;
extern int upload_rect_supported(const HERC_TEX_RECT16 *);
extern void stop_host(const char *,const char *,int);
extern void port_renderer_upload_rect(void *,unsigned long *);
'''+function_text(canonical.read_text(),'upload_title_rect').replace('static int __cdecl upload_title_rect','int __cdecl upload_title_rect',1)+'\n'
    fixture=out/'wrapper.c';fixture.write_bytes(text.encode())
    rows=[];objects={};funcs={};symbols={'_g_host_vram':0x96e6e0,'_host_invoke_callback_zero':0x40bd80,
        '_arena':MEM+0x3000,'_arena_bytes':MEM+0x3004,'_unsupported_service_exit':MEM+0x3008,
        '_upload_rect_supported':STOP+0x100,'_stop_host':STOP+0x200,'_memcpy':STOP+0x300}
    for source,name,addr in [(fixture,'_upload_title_rect',0x70000000),
                            (part('src/pc/host_gpu_0a3a0.c'),'_host_0a710',0x70010000)]:
        obj,_=c.compile_source(source,['/O2']);co=COFF(obj);key=(str(source),('/O2',));objects[key]=co
        row=dict(id=name,symbol=name,source=str(source),flags=['/O2']);rows.append(row)
        funcs[name]=(addr,co.function(name));symbols[name]=addr
        for sym in co.symbols.values():
            if sym['name'].startswith('??_C@'):symbols[sym['name']]=MEM+0x4000
    symbols['_port_renderer_upload_rect']=symbols['_host_0a710']
    code=d.relocate_contributions(rows,objects,funcs,symbols,kind,0x70020000)
    return c.receipt(),code

def run(code,native,rect):
    pe=PE(ROOT/'assets/pc/HERCULES/HERCULES.EXE');base=pe.image_base
    u=ux.Uc(ux.UC_ARCH_X86,ux.UC_MODE_32);size=d.align(pe.pe.OPTIONAL_HEADER.SizeOfImage)
    u.mem_map(base,size);u.mem_write(base,pe.pe.get_memory_mapped_image().ljust(size,b'\0'))
    u.mem_map(MEM,0x10000);u.mem_write(MEM,bytes([0x55])*0x10000)
    for addr,data in code.values():u.mem_map(addr,d.align(len(data)));u.mem_write(addr,data)
    u.mem_write(MEM+0x1000,struct.pack('<4h',*rect))
    # Pixel pointer is deliberately unmapped: zero/negative height must never read it.
    u.mem_write(SP,pack(STOP)+pack(MEM+0x1000)+pack(0xdeadc000))
    u.mem_write(MEM+0x3000,pack(MEM+0x2000)+pack(0x100)+pack(2))
    regs=[UC_X86_REG_EBX,UC_X86_REG_EBP,UC_X86_REG_ESI,UC_X86_REG_EDI]
    for i,r in enumerate(regs):u.reg_write(r,0x11223344+i)
    u.reg_write(UC_X86_REG_ESP,SP);calls=[];writes=[]
    def hook(uc,a,n,data):
        if a==0x40bd80:
            calls.append('BD80');sp=uc.reg_read(UC_X86_REG_ESP)
            uc.reg_write(UC_X86_REG_EIP,int.from_bytes(uc.mem_read(sp,4),'little'))
            uc.reg_write(UC_X86_REG_ESP,sp+4);uc.reg_write(UC_X86_REG_EAX,0x12345678)
        elif native:assert base+0xa710<=a<base+0xa8e5,hex(a)
        else:assert any(v<=a<v+len(b) for v,b in code.values()),hex(a)
    def write(uc,access,a,n,v,data):
        if not MEM+0x7000<=a<SP+12:writes.append((a,n,v))
    u.hook_add(ux.UC_HOOK_CODE,hook);u.hook_add(ux.UC_HOOK_MEM_WRITE,write)
    u.emu_start(base+0xa710 if native else code['_upload_title_rect'][0],STOP,count=10000)
    result=dict(callbacks=calls,writes=writes,esp=u.reg_read(UC_X86_REG_ESP),
                preserved=[u.reg_read(r) for r in regs],rect=bytes(u.mem_read(MEM+0x1000,8)).hex())
    assert calls==['BD80'] and not writes
    assert result['esp']==SP+4 and result['preserved']==[0x11223344+i for i in range(4)]
    return result

def main():
    p=argparse.ArgumentParser();add_compiler_arguments(p);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();status=dispatch_both(a,'report.json')
    if status is not None:return status
    a.output.mkdir(parents=True,exist_ok=True);runtime=d.verify_runtime(ux,d.UNICORN_DEPS)
    proof,code=build(a.output,a.compiler);cases=[]
    for y in (-32768,0,255,256,511,512,1023,32767):
        for width in (-32768,1,32767):
            for height in (0,-1,-32768):
                rect=(127,y,width,height)
                assert run(code,True,rect)==run(code,False,rect),rect
                cases.append(dict(rect=rect,equal=True))
    report=dict(schema=1,all_equal=True,cases=cases,compiler=proof,emulator=runtime,
        harness_sha256=d.file_digest(Path(__file__)),oracle_sha256=d.file_digest(ROOT/'assets/pc/HERCULES/HERCULES.EXE'),
        scope='72 finite signed-nonpositive-height original A710 / fresh canonical upload_title_rect + host_0a710 cases. Both original branches skip all pixel and VRAM accesses and invoke the BD80 recorder exactly once. Preserved registers, ESP, rectangle and non-stack writes agree; dead cdecl argument slots are excluded. Return EAX is ignored by the native caller and is outside this claim. No original host execution or matching acceptance.')
    (a.output/'report.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());print('PASS',len(cases),a.compiler)
if __name__=='__main__':raise SystemExit(main())
