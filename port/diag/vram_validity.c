#include "vram_validity.h"
#include "../indexed_texture.h"
#include "../cpu_video.h"
#include "hercules_packets.h"
#include "hercules_textures.h"
#include "hercules_quad_dispatch.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>
#include <bcrypt.h>

static uint8_t arena_covered[VD_ARENA_BYTES], covered[VD_VRAM_BYTES];
static uint32_t arena_allocation[VD_ARENA_BYTES], writer[VD_VRAM_BYTES];
static uint32_t missing[VD_ARENA_BYTES/4096+2];
static uintptr_t arena_base;
static uint32_t engine, tick, event_id, allocation_id, primitive;
static uint64_t stores, reads, hits, uploads;
static uint64_t certified_primitives,certificate_bytes;
static uint32_t page_offset;
static RendererDecodedPacket packet;
static FILE *events;
static char output[MAX_PATH];
static BCRYPT_ALG_HANDLE sha;
static uint8_t hash_object[1024];
static bool running, drawing;

static void fail(const char *s) { fprintf(stderr, "VRAM diagnostic: %s\n", s); exit(2); }
static void path(char *p, const char *name)
{ if(strlen(output)+strlen(name)+2>MAX_PATH)fail("output path too long");strcpy(p,output);strcat(p,"/");strcat(p,name); }
static void hash_bytes(const void *p, size_t n, char *out)
{
    BCRYPT_HASH_HANDLE h; uint8_t digest[32]; unsigned i;
    if (BCryptCreateHash(sha, &h, hash_object, sizeof(hash_object), NULL, 0, 0) ||
        BCryptHashData(h, (PUCHAR)p, (ULONG)n, 0) || BCryptFinishHash(h, digest, 32, 0)) fail("SHA256");
    BCryptDestroyHash(h);
    for (i=0;i<32;++i) sprintf(out+2*i, "%02x", digest[i]);
}
static void write_file(const char *name, const void *p, size_t n)
{
    char filename[MAX_PATH]; FILE *f; path(filename,name); f=fopen(filename,"wb");
    if (!f || fwrite(p,1,n,f)!=n || fclose(f)) fail("write dump");
}
static bool in_arena(uintptr_t p) { return p>=arena_base && p-arena_base<VD_ARENA_BYTES; }
bool vd_arena_byte(uintptr_t p) { return in_arena(p) && arena_allocation[p-arena_base] && arena_covered[p-arena_base]!=0; }
bool vd_page_uncovered(uintptr_t p) { return missing[(p-(arena_base&~(uintptr_t)4095))/4096]!=0; }
const uint8_t *vd_coverage(void) { return covered; }
VdRegionValidity vd_region(uint32_t offset, uint32_t bytes)
{
    VdRegionValidity r={bytes,0,UINT32_MAX,0}; uint32_t i;
    if (offset>VD_VRAM_BYTES || bytes>VD_VRAM_BYTES-offset) return r;
    for(i=0;i<bytes;++i) {
        if(covered[offset+i]) ++r.covered;
        else if(r.first_uncovered==UINT32_MAX) r.first_uncovered=offset+i;
        if(writer[offset+i]>r.last_event) r.last_event=writer[offset+i];
    }
    return r;
}
static uint32_t address(int high, int xbyte, int y)
{
    uint32_t row=high ? 0x1000U+((uint32_t)y&0x1ff) : ((y<256?0:0x800U)+((uint32_t)y&255));
    return (row<<8)+(((uint32_t)xbyte&0x700)<<8)+((uint32_t)xbyte&255);
}
VdRegionValidity vd_upload_region(int x,int y,int w,int h)
{
    VdRegionValidity r={0,0,UINT32_MAX,0}; int row,b,high=y>=512;
    if(w<0 || h<0) return r;
    for(row=0;row<h;++row) for(b=0;b<w*2;++b) {
        uint32_t o=address(high,x*2+b,y+row); ++r.bytes;
        if(o<VD_VRAM_BYTES) {
            if(covered[o]) ++r.covered;
            else if(r.first_uncovered==UINT32_MAX) r.first_uncovered=o;
            if(writer[o]>r.last_event) r.last_event=writer[o];
        }
    }
    return r;
}
void vd_start(void *arena,size_t bytes)
{
    const char *dir=getenv("HERCULES_VRAM_DIAG"); char p[MAX_PATH];
    if(!dir || !*dir) fail("set HERCULES_VRAM_DIAG to an existing output directory");
    if(bytes!=VD_ARENA_BYTES) fail("unexpected arena extent");
    if(strlen(dir)>MAX_PATH-48) fail("output path too long");
    strcpy(output,dir); path(p,"events.jsonl"); events=fopen(p,"wb"); if(!events) fail("open events");
    if(BCryptOpenAlgorithmProvider(&sha,BCRYPT_SHA256_ALGORITHM,NULL,0)) fail("SHA provider");
    arena_base=(uintptr_t)arena;
    /* PE zero-fill is real, but allocation begins a NEW lifetime. VRAM starts
     * uncovered until a source-covered upload or explicit clear supplies it. */
    memset(arena_covered,1,sizeof(arena_covered));
    fprintf(events,"{\"event\":\"start\",\"arena\":%lu,\"vram\":%lu,\"meaning\":\"current-allocation write coverage; not full taint\"}\n",(unsigned long)arena_base,(unsigned long)(uintptr_t)indexed_vram);
    running=true; vd_watch_start(arena,bytes); atexit(vd_stop);
}
void vd_stop(void)
{
    if(!running)return;
    vd_watch_stop(); running=false;
    fprintf(events,"{\"event\":\"summary\",\"stores\":%llu,\"uploads\":%llu,\"guarded_reads\":%llu,\"uncovered_reads\":%llu,\"certified_primitives\":%llu,\"certificate_bytes\":%llu}\n",(unsigned long long)stores,(unsigned long long)uploads,(unsigned long long)reads,(unsigned long long)hits,(unsigned long long)certified_primitives,(unsigned long long)certificate_bytes);
    fclose(events); events=NULL; BCryptCloseAlgorithmProvider(sha,0);
}
void vd_tick(unsigned e,uint32_t t) { engine=e;tick=t;primitive=0; }
void vd_allocate(void *payload,size_t bytes,uintptr_t owner,uint32_t flags)
{
    uintptr_t p=(uintptr_t)payload; uint32_t i;
    if(!running)return;
    if(!in_arena(p) || bytes>VD_ARENA_BYTES-(p-arena_base)) fail("allocation outside arena");
    ++allocation_id;
    for(i=0;i<bytes;++i) {
        if(arena_covered[p-arena_base+i]) ++missing[(p+i-(arena_base&~(uintptr_t)4095))/4096];
        arena_covered[p-arena_base+i]=0;arena_allocation[p-arena_base+i]=allocation_id;
    }
    fprintf(events,"{\"event\":\"allocate\",\"id\":%u,\"engine\":%u,\"tick\":%u,\"offset\":%lu,\"bytes\":%lu,\"owner\":%lu,\"flags\":%u}\n",allocation_id,engine,tick,(unsigned long)(p-arena_base),(unsigned long)bytes,(unsigned long)owner,flags);
    vd_watch_refresh(p,bytes);
}
void vd_store(uintptr_t p,size_t bytes,uintptr_t pc,uintptr_t source)
{
    size_t i; uint8_t input[16]; (void)pc;
    ++stores;
    if(source) {
        if(bytes>sizeof(input))fail("unbatched copy store");
        for(i=0;i<bytes;++i)input[i]=in_arena(source+i)?(uint8_t)vd_arena_byte(source+i):1;
    }
    for(i=0;i<bytes;++i) if(in_arena(p+i)) {
        uint8_t v=source?input[i]:1;
        uint8_t old=arena_covered[p+i-arena_base];
        if(old!=v) missing[(p+i-(arena_base&~(uintptr_t)4095))/4096]+=old?1:(uint32_t)-1;
        arena_covered[p+i-arena_base]=v;
    }
}
void vd_external_write(void *p,size_t bytes)
{
    if(!running || !bytes)return;
    vd_store((uintptr_t)p,bytes,0,0); vd_watch_refresh((uintptr_t)p,bytes);
}
void vd_upload(const void *rect,const void *source,unsigned slot)
{
    const short *r=rect; const uintptr_t src=(uintptr_t)source;
    int row,b; uint32_t n=0,invalid=0,id=++event_id;
    if(!running)return;
    vd_watch_draw(false);
    ++uploads;
    for(row=0;row<r[3];++row) for(b=0;b<r[2]*2;++b,++n) {
        uint32_t o=address(r[1]>=512,r[0]*2+b,r[1]+row);
        if(o>=VD_VRAM_BYTES) fail("upload outside VRAM shadow");
        covered[o]=vd_arena_byte(src+n); writer[o]=id; invalid+=!covered[o];
    }
    fprintf(events,"{\"event\":\"upload\",\"id\":%u,\"engine\":%u,\"tick\":%u,\"slot\":%u,\"rect\":[%d,%d,%d,%d],\"source\":%lu,\"source_offset\":%lu,\"allocation\":%u,\"bytes\":%u,\"uncovered\":%u}\n",id,engine,tick,slot,r[0],r[1],r[2],r[3],(unsigned long)src,(unsigned long)(src-arena_base),in_arena(src)?arena_allocation[src-arena_base]:0,n,invalid);
}
void vd_move(const void *rect,int x,int y)
{
    const short *r=rect; int row,b; uint32_t id=++event_id,chunk;
    if(!running)return;
    vd_watch_draw(false);
    /* Native forward DWORD chunks on the fast route, forward bytes otherwise.
     * Preserve overlap smearing, including a DWORD's simultaneous four loads. */
    for(row=0;row<r[3];++row) {
        bool fast=((((r[0]+r[2]-1)^r[0])&~127)==0 && (((x+r[2]-1)^x)&~127)==0);
        for(b=0;b<r[2]*2;b+=(int)chunk) {
            uint8_t temp[4]; unsigned i; chunk=fast && r[2]*2-b>=4?4:1;
            for(i=0;i<chunk;++i) {uint32_t s=address(r[1]>=512,r[0]*2+b+i,r[1]+row);if(s>=VD_VRAM_BYTES)fail("move source");temp[i]=covered[s];}
            for(i=0;i<chunk;++i) {uint32_t d=address(r[1]>=512,x*2+b+i,y+row);if(d>=VD_VRAM_BYTES)fail("move destination");covered[d]=temp[i];writer[d]=id;}
        }
    }
    fprintf(events,"{\"event\":\"move\",\"id\":%u,\"engine\":%u,\"tick\":%u,\"slot\":131,\"rect\":[%d,%d,%d,%d],\"destination\":[%d,%d]}\n",id,engine,tick,r[0],r[1],r[2],r[3],x,y);
}
/* A positive certificate covers a SUPERSET of native reads. For the direct
 * D420/CAB0 and E680/C8F0 rectangles use the original-backed dispatch predicate;
 * all other polygons retain exact read faults (including packed UV feedback).
 * Sprite clipping only removes rows/columns from this un-clipped UV region.
 * Reject vertical-wrap cases because clipping's first row is not wrapped. */
static bool certificate(const RendererDecodedPacket *p,uint32_t offset)
{
    unsigned w=p->width,h=p->height,u=p->u[0],v=p->v[0],r,b;
    if(p->kind==RENDERER_PACKET_FT3)return false;
    if(p->kind==RENDERER_PACKET_FT4 || p->kind==RENDERER_PACKET_GT4) {
        static const unsigned lane[4]={0,1,3,2};renderer_u32 x[4],y[4],tu[4],tv[4];unsigned i;
        if(p->semitransparent && p->color[0][0]!=0x80)return false;
        for(i=0;i<4;++i){unsigned k=lane[i];x[i]=(renderer_i32)p->x[k];y[i]=(renderer_i32)p->y[k];tu[i]=(renderer_u32)p->u[k]<<16;tv[i]=(renderer_u32)p->v[k]<<16;}
        if(!renderer_quad_direct_shape_eligible(4,x,y,tu,tv))return false;
        w=(uint16_t)(x[1]-x[0]);h=(uint16_t)(y[3]-y[0]);
    }
    if(!w || !h || w>320 || h>256 || v+h>256)return false;
    for(r=0;r<h;++r)for(b=0;b<w;++b){uint32_t at=offset+(v+r)*256+u+b;if(at>=VD_VRAM_BYTES || !covered[at])return false;}
    ++certified_primitives;certificate_bytes+=(uint64_t)w*h;return true;
}
void vd_draw_begin(const void *p,uint32_t offset)
{
    if(!running)return;
    packet=*(const RendererDecodedPacket *)p;page_offset=offset;++primitive;drawing=true;
    vd_watch_draw(!certificate(&packet,offset));
}
void vd_draw_end(void) { drawing=false; }
void vd_submit_end(void) { if(running)vd_watch_draw(false); }
void vd_read(uintptr_t p,size_t bytes,uintptr_t pc)
{
    size_t i;
    if(!drawing)return;
    ++reads;
    for(i=0;i<bytes;++i) if(p+i>=(uintptr_t)indexed_vram && p+i-(uintptr_t)indexed_vram<VD_VRAM_BYTES) {
        uint32_t o=(uint32_t)(p+i-(uintptr_t)indexed_vram);
        if(!covered[o]) {
            ++hits;
            if(hits<=1000) fprintf(events,"{\"event\":\"uncovered_read\",\"engine\":%u,\"tick\":%u,\"primitive\":%u,\"command\":%u,\"page\":%u,\"clut\":%u,\"offset\":%u,\"u\":%u,\"v\":%u,\"writer\":%u,\"pc\":%lu}\n",engine,tick,primitive,packet.command,page_offset,packet.clut,o,(o-page_offset)&255,((o-page_offset)>>8)&255,writer[o],(unsigned long)pc);
        }
    }
}
void vd_end_tick(unsigned e,uint32_t t)
{
    uint32_t i,count=0; static uint8_t canonical[VD_VRAM_BYTES]; char raw[65],mask[65],known[65];
    char name[64];
    if(!running || !e || !t)return;
    for(i=0;i<VD_VRAM_BYTES;++i){canonical[i]=covered[i]?indexed_vram[i]:0;count+=covered[i]!=0;}
    hash_bytes(indexed_vram,VD_VRAM_BYTES,raw);hash_bytes(covered,VD_VRAM_BYTES,mask);hash_bytes(canonical,VD_VRAM_BYTES,known);
    fprintf(events,"{\"event\":\"tick\",\"engine\":%u,\"tick\":%u,\"covered\":%u,\"raw_sha256\":\"%s\",\"coverage_sha256\":\"%s\",\"covered_sha256\":\"%s\"}\n",e,t,count,raw,mask,known);
    if(t==1 || t==100 || t==600) {
        snprintf(name,sizeof(name),"tick_%04u.vram",t);write_file(name,indexed_vram,VD_VRAM_BYTES);
        snprintf(name,sizeof(name),"tick_%04u.coverage",t);write_file(name,covered,VD_VRAM_BYTES);
        snprintf(name,sizeof(name),"tick_%04u.writer",t);write_file(name,writer,sizeof(writer));
    }
    fflush(events);
}

/* Preserve the shadow through the allocator's relocations by matching LIVE
 * owner cells before/after the real callback. No physical-address identity is
 * inferred across allocations. Pinned/free flags and eight-byte headers are
 * from host_pool_repaired.c / host_pool_lifecycle_repaired.c. */
typedef struct VdPool {
    uint32_t *starts[4], *ends[4]; void *saved;uint32_t bytes;void *bulk;uint32_t bulk_words;
} VdPool;
typedef struct VdBlock { uintptr_t owner,payload;uint32_t bytes; } VdBlock;
extern VdPool g_host_pool;
extern unsigned long __cdecl compact_pool(unsigned long,unsigned long);
extern unsigned long __cdecl compact_all_wrapper(unsigned long);
extern void __cdecl bulk_free(unsigned long);
extern void *__cdecl shrink_relocate(void *,unsigned long,unsigned long,unsigned long);
static VdBlock before_blocks[32768];static unsigned before_count;
static uint8_t before_covered[VD_ARENA_BYTES];
static uint32_t before_allocations[VD_ARENA_BYTES];
static void pool_before(void)
{
    unsigned j;if(!running)return;before_count=0;
    memcpy(before_covered,arena_covered,sizeof(before_covered));
    memcpy(before_allocations,arena_allocation,sizeof(before_allocations));
    for(j=0;j<4;++j) {
        uint32_t *p=g_host_pool.starts[j],*end=g_host_pool.ends[j];
        while(p && p<end) {
            uint32_t words=p[0]&0x3fffffffU;
            if(!words || p+words>end)fail("invalid pool traversal");
            if(!(p[0]&0x80000000U)) {
                VdBlock *b;if(words<2 || before_count==32768)fail("pool shadow capacity");
                b=&before_blocks[before_count++];b->owner=p[1];b->payload=(uintptr_t)(p+2);b->bytes=(words-2)*4;
            }
            p+=words;
        }
    }
}
static void pool_after(uintptr_t discard_owner)
{
    unsigned j,k;uintptr_t i;if(!running)return;
    for(j=0;j<4;++j) {
        uint32_t *p=g_host_pool.starts[j],*end=g_host_pool.ends[j];
        while(p && p<end) {
            uint32_t words=p[0]&0x3fffffffU;
            if(!words || p+words>end)fail("invalid relocated pool");
            if(!(p[0]&0x80000000U)) for(k=0;k<before_count;++k) if(before_blocks[k].owner==p[1]) {
                uintptr_t d=(uintptr_t)(p+2)-arena_base,s=before_blocks[k].payload-arena_base;
                size_t n=(words-2)*4;
                if(d>VD_ARENA_BYTES || n>VD_ARENA_BYTES-d || n>before_blocks[k].bytes)fail("relocation shadow extent");
                if(p[1]==discard_owner && (uintptr_t)(p+2)!=before_blocks[k].payload)memset(arena_covered+d,0,n);
                else memcpy(arena_covered+d,before_covered+s,n);
                memcpy(arena_allocation+d,before_allocations+s,n*sizeof(uint32_t));break;
            }
            p+=words;
        }
    }
    memset(missing,0,sizeof(missing));
    for(i=0;i<VD_ARENA_BYTES;++i)if(!arena_covered[i])++missing[(arena_base+i-(arena_base&~(uintptr_t)4095))/4096];
    vd_watch_refresh(arena_base,VD_ARENA_BYTES);
    fprintf(events,"{\"event\":\"pool_relocation_boundary\",\"engine\":%u,\"tick\":%u,\"live_before\":%u}\n",engine,tick,before_count);
}
unsigned long __cdecl vd_compact_pool(unsigned long a,unsigned long b)
{ unsigned long result;pool_before();result=compact_pool(a,b);pool_after(0);return result; }
unsigned long __cdecl vd_compact_all(unsigned long a)
{ unsigned long result;pool_before();result=compact_all_wrapper(a);pool_after(0);return result; }
void __cdecl vd_bulk_free(unsigned long a)
{ pool_before();bulk_free(a);pool_after(0); }
void *__cdecl vd_shrink_relocate(void *a,unsigned long b,unsigned long c,unsigned long d)
{
    void *result;uintptr_t owner=a?((uint32_t *)a)[-1]:0;
    pool_before();result=shrink_relocate(a,b,c,d);pool_after(d?owner:0);return result;
}
