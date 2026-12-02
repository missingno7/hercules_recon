/* Diagnostic only: no instruction patches, source-engine hooks or alternate
 * engine TUs. Read-only arena pages fault on stores; NOACCESS VRAM pages with
 * uncovered bytes fault during the unchanged classic rasterizer. TF restores
 * protection after exactly one instruction (including individual REP steps).
 * This records writes, not arbitrary register taint. See README.md. */
#include "vram_validity.h"
#include "../indexed_texture.h"
#include <windows.h>
#include <SDL3/SDL.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uintptr_t low,high,arena_start,arena_end,vlow,vhigh;
static uintptr_t opened[VD_ARENA_BYTES/4096+2]; static unsigned opened_count;
static PVOID handler;
static DWORD thread;
static bool draw;
static uintptr_t bad_pages[VD_VRAM_BYTES/4096+2];static unsigned bad_count;
static uint8_t vbad[VD_VRAM_BYTES/4096+2];
static bool string_break;
static uint8_t *read_snapshot;
static unsigned long long emulated_reads,stepped_reads;
static uintptr_t pending_destination,pending_source,pending_pc;
static unsigned pending_bytes;
static unsigned pending_unit;

static uintptr_t page(uintptr_t p) { return p&~(uintptr_t)4095; }
static void protect(uintptr_t p,DWORD mode) { DWORD old;if(!VirtualProtect((void *)p,4096,mode,&old)) {fprintf(stderr,"VD VirtualProtect %lu error %lu\n",(unsigned long)p,GetLastError());ExitProcess(2);} }
static void die(CONTEXT *c,uintptr_t address)
{
    const unsigned char *p=(const unsigned char *)(uintptr_t)c->Eip;
    fprintf(stderr,"VD unsupported store pc=%08lx address=%08lx bytes=%02x %02x %02x %02x %02x %02x %02x %02x\n",c->Eip,(unsigned long)address,p[0],p[1],p[2],p[3],p[4],p[5],p[6],p[7]);
    ExitProcess(2);
}
/* Only memory-destination instructions are admitted. Unknown instructions stop
 * the run, rather than silently granting coverage to an arbitrary byte range. */
static unsigned store_width(CONTEXT *c,uintptr_t *source)
{
    const uint8_t *p=(const uint8_t *)(uintptr_t)c->Eip; unsigned word=4,prefix=0,op,reg;
    *source=0;
    while(*p==0x66 || *p==0xf2 || *p==0xf3 || *p==0xf0 || *p==0x2e || *p==0x3e || *p==0x26 || *p==0x36 || *p==0x64 || *p==0x65) {
        if(*p==0x66)word=2;
        if(*p==0xf2 || *p==0xf3)prefix=*p;
        ++p;
    }
    op=*p++;
    switch(op) {
    case 0xa4:*source=c->Esi;return 1;
    case 0xa5:*source=c->Esi;return word;
    case 0xaa:return 1;case 0xab:return word;
    case 0x88:case 0xc6:case 0xa2:case 0x86:return 1;
    case 0x89:case 0xc7:case 0xa3:case 0x87:return word;
    /* Read-modify-write instructions establish only written-byte coverage;
     * they do not prove that the loaded value was defined. */
    case 0x00:case 0x08:case 0x10:case 0x18:case 0x20:case 0x28:case 0x30:
    case 0x80:case 0xc0:case 0xd0:case 0xd2:case 0xfe:return 1;
    case 0x01:case 0x09:case 0x11:case 0x19:case 0x21:case 0x29:case 0x31:
    case 0x81:case 0x83:case 0xc1:case 0xd1:case 0xd3:return word;
    case 0xff:reg=(*p>>3)&7;return reg<2?word:0;
    case 0xf6:reg=(*p>>3)&7;return reg==2 || reg==3?1:0;
    case 0xf7:reg=(*p>>3)&7;return reg==2 || reg==3?word:0;
    case 0xd9:reg=(*p>>3)&7;return reg==2 || reg==3?4:0;
    case 0xdd:reg=(*p>>3)&7;return reg==2 || reg==3?8:0;
    case 0xdb:reg=(*p>>3)&7;return reg==1 || reg==2 || reg==3?4:reg==7?10:0;
    case 0xdf:reg=(*p>>3)&7;return reg==1 || reg==2 || reg==3?2:reg==7?8:0;
    case 0x0f:
        op=*p++;
        switch(op) {
        case 0x11:return prefix==0xf3?4:prefix==0xf2?8:16;
        case 0x29:return 16; /* MOVAPS/MOVAPD are both 128-bit stores. */
        case 0x7f:return word==2 || prefix==0xf3?16:8;
        case 0x13:case 0x17:case 0xd6:return 8;
        case 0x7e:return prefix==0xf3?0:4;
        case 0xb0:case 0xc0:return 1;
        case 0xb1:case 0xc1:return word;
        default:return 0;
        }
    default:return 0;
    }
}
static bool vram_page_bad(uintptr_t p)
{
    uintptr_t begin=p<(uintptr_t)indexed_vram?(uintptr_t)indexed_vram:p;
    uintptr_t end=p+4096>(uintptr_t)indexed_vram+VD_VRAM_BYTES?(uintptr_t)indexed_vram+VD_VRAM_BYTES:p+4096;
    const uint8_t *mask=vd_coverage();uintptr_t i;
    for(i=begin;i<end;++i)if(!mask[i-(uintptr_t)indexed_vram])return true;
    return false;
}
static void restore(uintptr_t p)
{
    if(p>=low && p<high) protect(p,vd_page_uncovered(p)?PAGE_READONLY:PAGE_READWRITE);
    else if(p>=vlow && p<vhigh) protect(p,draw && vbad[(p-vlow)/4096]?PAGE_NOACCESS:PAGE_READWRITE);
}
static DWORD *reg32(CONTEXT *c,unsigned n)
{
    switch(n){case 0:return &c->Eax;case 1:return &c->Ecx;case 2:return &c->Edx;case 3:return &c->Ebx;
    case 4:return &c->Esp;case 5:return &c->Ebp;case 6:return &c->Esi;default:return &c->Edi;}
}
static uintptr_t store_destination(CONTEXT *c)
{
    const uint8_t *p=(const uint8_t *)(uintptr_t)c->Eip;uint32_t a=0,d;unsigned op,mod,rm;
    while(*p==0x66 || *p==0xf2 || *p==0xf3 || *p==0xf0 || *p==0x2e || *p==0x3e || *p==0x26 || *p==0x36)++p;
    op=*p++;
    if(op==0xa4 || op==0xa5 || op==0xaa || op==0xab)return c->Edi;
    if(op==0xa2 || op==0xa3){memcpy(&d,p,4);return d;}
    if(op==0x0f)++p;
    mod=*p>>6;rm=*p++&7;if(mod==3)return 0;
    if(rm==4){unsigned sib=*p++,base=sib&7,index=(sib>>3)&7;
        if(index!=4)a=*reg32(c,index)<<(sib>>6);
        if(base==5 && !mod){memcpy(&d,p,4);a+=d;p+=4;}else a+=*reg32(c,base);
    }else if(rm==5 && !mod){memcpy(&d,p,4);a=d;p+=4;}else a=*reg32(c,rm);
    if(mod==1)a+=(int8_t)*p;else if(mod==2){memcpy(&d,p,4);a+=d;}
    return a;
}
/* MOV r8,[mem] / MOVZX r32,[mem] are the canonical inner-loop texture
 * accesses. Supply exactly their register effect from an immutable byte copy
 * of CURRENT VRAM. No code bytes, flags or source engine state are modified.
 * Decode only instruction length/destination; the CPU supplied the read EA. */
static bool read_byte(CONTEXT *c,uintptr_t address)
{
    const uint8_t *begin=(const uint8_t *)(uintptr_t)c->Eip,*p=begin;
    unsigned op,mod,rm,dest;DWORD *reg;uint8_t value;
    if(address<(uintptr_t)indexed_vram || address-(uintptr_t)indexed_vram>=VD_VRAM_BYTES)return false;
    op=*p++;
    if(op==0x0f){if(*p++!=0xb6)return false;op=0xb6;}
    else if(op!=0x8a)return false;
    mod=*p>>6;dest=(*p>>3)&7;rm=*p++&7;
    if(mod==3)return false;
    if(rm==4){unsigned base=*p++&7;if(mod==0 && base==5)p+=4;}
    else if(mod==0 && rm==5)p+=4;
    if(mod==1)++p;else if(mod==2)p+=4;
    value=read_snapshot[address-(uintptr_t)indexed_vram];
    if(op==0xb6)*reg32(c,dest)=value;
    else if(dest<4){reg=reg32(c,dest);*reg=(*reg&0xffffff00U)|value;}
    else {reg=reg32(c,dest-4);*reg=(*reg&0xffff00ffU)|((DWORD)value<<8);}
    c->Eip+=(DWORD)(p-begin);++emulated_reads;return true;
}
static LONG CALLBACK exception(EXCEPTION_POINTERS *e)
{
    CONTEXT *c=e->ContextRecord;EXCEPTION_RECORD *r=e->ExceptionRecord;unsigned i;
    if(GetCurrentThreadId()!=thread)return EXCEPTION_CONTINUE_SEARCH;
    if(r->ExceptionCode==EXCEPTION_SINGLE_STEP && opened_count) {
        if(pending_bytes) {
            if(pending_source)for(i=0;i<pending_bytes;i+=pending_unit)vd_store(pending_destination+i,pending_unit,pending_pc,pending_source+i);
            else vd_store(pending_destination,pending_bytes,pending_pc,0);
        }
        pending_bytes=0;
        for(i=0;i<opened_count;++i)restore(opened[i]);
        opened_count=0;c->EFlags&=~0x100U;
        if(string_break){c->Dr0=0;c->Dr7=0;c->Dr6=0;string_break=false;}
        return EXCEPTION_CONTINUE_EXECUTION;
    }
    if(r->ExceptionCode==EXCEPTION_ACCESS_VIOLATION && r->NumberParameters>=2) {
        uintptr_t address=(uintptr_t)r->ExceptionInformation[1],pg=page(address);
        bool a=pg>=low && pg<high, v=pg>=vlow && pg<vhigh;
        if(!a && !v)return EXCEPTION_CONTINUE_SEARCH;
        if(opened_count>=VD_ARENA_BYTES/4096+2)die(c,address);
        if(a && r->ExceptionInformation[0]==1 && !pending_bytes) {
            unsigned n=store_width(c,&pending_source);if(!n)die(c,address);
            pending_destination=store_destination(c);pending_bytes=n;pending_unit=n;pending_pc=c->Eip;
            if(!pending_destination)die(c,address);
            /* Batch REP MOVS/STOS without modifying its instructions. A
             * temporary execution breakpoint at the following instruction
             * restores page permissions; TF would trap every REP iteration. */
            if(*(uint8_t *)(uintptr_t)c->Eip==0xf3 && pending_destination==c->Edi && !(c->EFlags&0x400U) && c->Ecx && !c->Dr7) {
                uintptr_t begin=c->Edi,end=begin+(size_t)n*c->Ecx,p;
                if(end>begin && begin>=arena_start && end<=arena_end) {
                    pending_bytes=n*c->Ecx;
                    for(p=page(begin);p<page(end+4095);p+=4096){protect(p,PAGE_READWRITE);opened[opened_count++]=p;}
                    c->Dr0=c->Eip+2;c->Dr7=1;c->Dr6=0;string_break=true;
                    return EXCEPTION_CONTINUE_EXECUTION;
                }
            }
        }
        if(v && r->ExceptionInformation[0]==0 && address>=(uintptr_t)indexed_vram && address-(uintptr_t)indexed_vram<VD_VRAM_BYTES) {
            vd_read(address,1,c->Eip); /* All canonical texture fetches are bytes. */
            if(read_byte(c,address))return EXCEPTION_CONTINUE_EXECUTION;
            ++stepped_reads;
        }
        protect(pg,PAGE_READWRITE);opened[opened_count++]=pg;c->EFlags|=0x100U;
        return EXCEPTION_CONTINUE_EXECUTION;
    }
    return EXCEPTION_CONTINUE_SEARCH;
}
void vd_watch_start(void *arena,size_t bytes)
{
    arena_start=(uintptr_t)arena;arena_end=arena_start+bytes;low=page(arena_start);high=page(arena_end+4095);
    vlow=page((uintptr_t)indexed_vram);vhigh=page((uintptr_t)indexed_vram+VD_VRAM_BYTES+4095);
    if(!(high<=vlow || vhigh<=low)){fprintf(stderr,"VD page ownership overlaps\n");exit(2);}
    thread=GetCurrentThreadId();handler=AddVectoredExceptionHandler(1,exception);if(!handler)exit(2);
    read_snapshot=VirtualAlloc(NULL,VD_VRAM_BYTES,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);if(!read_snapshot)exit(2);
}
void vd_watch_refresh(uintptr_t address,size_t bytes)
{
    uintptr_t p,end;if(!handler || !bytes || address<arena_start || address>=arena_end)return;
    end=page(address+bytes+4095);for(p=page(address);p<end;p+=4096)restore(p);
}
void vd_watch_stop(void)
{
    uintptr_t p;if(!handler)return;draw=false;
    for(p=low;p<high;p+=4096)protect(p,PAGE_READWRITE);
    for(p=vlow;p<vhigh;p+=4096)protect(p,PAGE_READWRITE);
    RemoveVectoredExceptionHandler(handler);handler=NULL;
    VirtualFree(read_snapshot,0,MEM_RELEASE);read_snapshot=NULL;
    fprintf(stderr,"VD byte_loads=%llu fallback_reads=%llu\n",emulated_reads,stepped_reads);
}
void vd_watch_draw(bool enable)
{
    uintptr_t p;unsigned i;if(!handler || draw==enable)return;draw=enable;
    if(enable) {
        memcpy(read_snapshot,indexed_vram,VD_VRAM_BYTES);
        bad_count=0;for(p=vlow;p<vhigh;p+=4096){vbad[(p-vlow)/4096]=vram_page_bad(p);if(vbad[(p-vlow)/4096]){bad_pages[bad_count++]=p;protect(p,PAGE_NOACCESS);}}
    } else for(i=0;i<bad_count;++i)protect(bad_pages[i],PAGE_READWRITE);
}
void vd_watch_io(void *destination,size_t bytes,bool begin)
{
    uintptr_t a=(uintptr_t)destination,p,end;
    if(!handler || !bytes || a<arena_start || a>=arena_end)return;
    end=page(a+bytes+4095);for(p=page(a);p<end;p+=4096) {if(begin)protect(p,PAGE_READWRITE);else restore(p);}
}
size_t vd_read_io(SDL_IOStream *stream,void *destination,size_t bytes)
{
    size_t n;vd_watch_io(destination,bytes,true);n=SDL_ReadIO(stream,destination,bytes);
    vd_external_write(destination,n);vd_watch_io(destination,bytes,false);return n;
}
