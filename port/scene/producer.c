/* Release-safe, read-only producer certificates. No instruction observer,
 * page protection, guessed heap contents, file parser or gameplay call. */
#include "producer.h"
#include "producer_engine.h"
#include "scene_timing.h"
#include "../../src/pc/host_setup_storage.h"
#include "hercules_textures.h"
#include <windows.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
enum { VRAM=18*65536, LIVES=4096, RANGES=16384, ARCHIVE=1, CLUT=2, RLE=4, MOVE=8, CLEAR=16 };
typedef struct Life {uintptr_t owner,base;uint32_t bytes,id,seen,observed;} Life;
typedef struct Range {uint32_t life,offset,bytes;} Range;
static Life lives[LIVES];static Range ranges[RANGES];static uint32_t nr,next_life,scan,read_serial;
static unsigned char known[VRAM],input[VRAM],writer_engine[VRAM];
static uint32_t writer[VRAM],writer_tick[VRAM];
static uint32_t ne,engine,tick;static uintptr_t arena;static size_t arena_bytes;
static SceneTextureValidity *regions;static uint32_t capacity;
/* Per-page validity records are recomputed only after an upload, move or
 * assignment boundary changed that page; the emitted partition is unchanged. */
static unsigned char page_dirty[18]={1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1};
static SceneTextureValidity page_summary[18],clut_rows[32],*page_runs[18];
static uint32_t page_run_count[18],page_run_capacity[18];
static uint32_t row_life[32];static uint16_t row_key[32];static uint8_t row_proof[32];
static int enabled;
extern FILE *g_archive_stream;
size_t __cdecl scene_archive_fread(void *destination,size_t size,size_t count,FILE *stream)
{
    size_t read=fread(destination,size,count,stream);
    /* A sync service can return its requested size after a short member.
     * Only the actual CRT count is an input certificate. */
    if(stream==g_archive_stream && read && size && read<=((size_t)-1)/size)scene_producer_read(destination,read*size);
    return read;
}
static void fail(const char *s){fprintf(stderr,"Scene producer: %s\n",s);exit(2);}
static uint32_t life_id(void){if(next_life==UINT32_MAX)fail("source lifetime version exhausted");return ++next_life;}
static uint16_t u16(const void *p){uint16_t v;memcpy(&v,p,2);return v;}
static uint32_t u32(const void *p){uint32_t v;memcpy(&v,p,4);return v;}
/* Bound per engine binding; scene_producer_tick(engine,0) at every resolver
 * load clears it, so no lookup outlives its module. */
static SceneGetProducerView bound_view;static unsigned bound_engine;
static int view(SceneProducerView *v)
{
    HMODULE m;SceneGetProducerView get;if(engine!=3 && engine!=1)return 0;
    if(!bound_view || bound_engine!=engine){
        m=GetModuleHandleA(engine==1?"hercules_eng1_diagnostic.dll":"hercules_eng3_diagnostic.dll");
        if(!m)m=GetModuleHandleA(engine==1?"eng1.dll":"eng3.dll"); /* verified source-module smoke loader */
        if(!m)return 0;
        bound_view=(SceneGetProducerView)GetProcAddress(m,"hercules_scene_producers_v1");bound_engine=engine;
    }
    get=bound_view;
    return get && get(sizeof(*v),v) && v->version==1 && v->size==sizeof(*v);
}
static int within(uintptr_t p,size_t n){return p>=arena && p-arena<=arena_bytes && n<=arena_bytes-(p-arena);}
static Life *by_owner(uintptr_t owner)
{uint32_t i;for(i=0;i<LIVES;i++)if(lives[i].id && lives[i].owner==owner)return &lives[i];return NULL;}
static void refresh(void)
{
    unsigned j;uint32_t i;if(!enabled)return;++scan;
    for(j=0;j<4;j++){
        PoolWord *p=g_host_pool.starts[j],*end=g_host_pool.ends[j];
        if(!p)continue;
        if(!within((uintptr_t)p,0) || !within((uintptr_t)end,0))fail("pool owner outside arena");
        while(p<end){
            uint32_t words=p[0].descriptor&0x3fffffffu;Life *l;uintptr_t owner;
            if(!words || words>(uint32_t)(end-p))fail("pool descriptor extent");
            if(!(p[0].descriptor&0x80000000u)){
                if(words<2)fail("live pool header extent");owner=(uintptr_t)p[1].owner_slot;l=by_owner(owner);
                if(!l){for(i=0;i<LIVES;i++)if(!lives[i].id){l=&lives[i];break;}if(!l)fail("allocation certificate capacity");
                    memset(l,0,sizeof(*l));l->owner=owner;l->id=life_id();}
                l->base=(uintptr_t)(p+2);l->bytes=(words-2)*4;l->seen=scan;
            }p+=words;
        }
    }
    for(i=0;i<LIVES;i++)if(lives[i].id && lives[i].seen!=scan)lives[i].id=0;
    /* Drop certificates from ended lifetimes; IDs are never recycled. */
    for(i=0;i<nr;){uint32_t j;for(j=0;j<LIVES;j++)if(lives[j].id==ranges[i].life)break;
        if(j==LIVES)ranges[i]=ranges[--nr];else ++i;}
}
static Life *span(const void *p,size_t bytes)
{
    uintptr_t at=(uintptr_t)p;uint32_t i;if(!within(at,bytes))return NULL;
    for(i=0;i<LIVES;i++){Life *l=&lives[i];if(l->id && at>=l->base && at-l->base<=l->bytes && bytes<=l->bytes-(at-l->base))return l;}
    return NULL;
}
static int produced(const void *p,size_t bytes)
{
    Life *l=span(p,bytes);uint32_t at,end,i;if(!l || !l->observed)return 0;
    at=(uint32_t)((uintptr_t)p-l->base);end=at+(uint32_t)bytes;
    while(at<end){uint32_t next=at;for(i=0;i<nr;i++)if(ranges[i].life==l->id && ranges[i].offset<=at && ranges[i].offset+ranges[i].bytes>next)next=ranges[i].offset+ranges[i].bytes;
        if(next==at)return 0;at=next;}
    return 1;
}
void scene_producer_start(void *base,size_t bytes)
{arena=(uintptr_t)base;arena_bytes=bytes;enabled=1;}
void scene_producer_tick(unsigned e,uint32_t t){if(e!=engine||!t)bound_view=NULL;engine=e;tick=t;}
void scene_producer_forget(void)
{memset(lives,0,sizeof(lives));nr=0;}
void scene_producer_allocate(void *owner,void *payload,size_t bytes)
{
    Life *l;uint64_t start;if(!enabled)return;start=scene_time_now();refresh();l=by_owner((uintptr_t)owner);
    if(l && l->base==(uintptr_t)payload && bytes<=l->bytes){l->id=life_id();l->observed=1;}
    scene_time_add(SCENE_TIME_PRODUCER,start);
}
void scene_producer_free(void *p)
{Life *l;uint64_t start;if(!enabled)return;start=scene_time_now();refresh();l=span(p,1);if(l && l->base==(uintptr_t)p)l->id=0;scene_time_add(SCENE_TIME_PRODUCER,start);}
void scene_producer_shrink(void *p,int discard)
{if(discard)scene_producer_free(p);}
static FILE *diagnostic_log(void)
{static FILE *log;static int opened;if(!opened){const char *p=getenv("HERCULES_PRODUCER_LOG");opened=1;if(p&&*p)log=fopen(p,"wb");}return log;}
void scene_producer_read(void *p,size_t bytes)
{
    Life *l;Range *r;if(!enabled || !bytes)return;refresh();l=span(p,bytes);
    if(diagnostic_log())fprintf(diagnostic_log(),"{\"read\":%u,\"tick\":%u,\"engine\":%u,\"arena\":%d,\"life\":%u,\"observed\":%d,\"offset\":%u,\"life_bytes\":%u}\n",
        (unsigned)bytes,tick,engine,within((uintptr_t)p,bytes),l?l->id:0,l?l->observed:0,l?(uint32_t)((uintptr_t)p-l->base):0,l?l->bytes:0);
    if(!l || !l->observed)return;
    if(nr==RANGES)fail("archive certificate capacity");r=&ranges[nr++];r->life=l->id;
    r->offset=(uint32_t)((uintptr_t)p-l->base);r->bytes=(uint32_t)bytes;
    ++read_serial;
}
/* A bounded input certificate for the existing RLE producer, not a decoder:
 * no output is generated, no cache/animation/placement interpretation is run.
 * 03DA0/04CA0 write w*4 bytes on each of rows rows from a 0x400-byte scratch.
 * Require its token stream to produce at least that much from fully read input. */
static int resource_why; /* probe diagnostic */
static int resource_rle(const ActorResource *r)
{
    const unsigned char *file,*base,*end;uint32_t f;
    if(!r->references)return 1;
    file=(const unsigned char *)r->references+4*(r->entry_count+1);base=file+4;end=file+r->file_length;
    if(!r->file_length || !produced(file,r->file_length) || r->file_length<4*(uint32_t)(r->entry_count+2)){resource_why=1;return 0;}
    for(f=1;f<=r->entry_count;f++){
        uint32_t d=u32(base+f*4),n,k;const unsigned char *s,*q;
        if(!d)continue;if((d>>8)>r->file_length-4){resource_why=2;return 0;}s=base+(d>>8);if(s+2>end){resource_why=3;return 0;}
        n=*s++;if(!n)continue;if((int8_t)*s<0){resource_why=4;return 0;}s+=1+*s*6;
        if(s+6>end){resource_why=5;return 0;}q=s+6;if(q+n*4>end){resource_why=6;return 0;}s=q+n*4;
        for(k=0;k<n;k++,q+=4)if(!(q[0]&128)){
            uint32_t output=0,need=((q[0]&3)*2+2)*4*((q[0]&12)*2+8);
            for(;;){int8_t c;if(s>=end){resource_why=7;return 0;}c=(int8_t)*s++;if(c==2)break;
                if(c<=0)output++;else {if(s>=end){resource_why=8;return 0;}s++;output+=(uint8_t)c;}
                if(output>1024){resource_why=9;return 0;}
            }if(output<need){resource_why=10;return 0;}
        }
    }return 1;
}
static int staging_why,staging_why_resource; /* probe diagnostic: last refusal reason */
static int staging_ready(const SceneProducerView *v)
{
    typedef struct Cached {const void *p;uint32_t life,bytes,reads;int good,why;} Cached;
    static Cached cache[81];uint32_t i;Life *l=span(v->staging,32768);
    staging_why=0;staging_why_resource=-1;
    if(!l || !l->observed || l->owner!=(uintptr_t)v->staging_owner){staging_why=1;return 0;}
    /* ENG3 1A330 / ENG1 1F0F0 clear this whole owner after allocation,
     * before its upload consumers. Later writes use the checked RLE stream. */
    if(v->resource_count>(engine==1?81u:10u)){staging_why=2;return 0;}
    for(i=0;i<v->resource_count;i++){
        const ActorResource *r=&v->resources[i];Life *resource;Cached *c=&cache[i];
        if(!r->references)continue;resource=span(r->references,1);if(!resource){staging_why=3;staging_why_resource=(int)i;return 0;}
        if(c->p!=r->references || c->life!=resource->id || c->bytes!=r->file_length || c->reads!=read_serial || !c->good){
            c->p=r->references;c->life=resource->id;c->bytes=r->file_length;c->reads=read_serial;c->good=resource_rle(r);c->why=4+resource_why;
        }
        if(!c->good){staging_why=c->why;staging_why_resource=(int)i;
            if(diagnostic_log()){const unsigned char *file=(const unsigned char *)r->references+4*(r->entry_count+1);
                fprintf(diagnostic_log(),"{\"resource\":%u,\"tick\":%u,\"residency\":%u,\"entries\":%u,\"file_length\":%u,\"life\":%u,\"life_bytes\":%u,\"file_offset\":%u,\"produced\":%d}\n",
                    i,tick,r->residency_state,r->entry_count,(unsigned)r->file_length,resource->id,resource->bytes,(uint32_t)((uintptr_t)file-resource->base),produced(file,r->file_length));}
            return 0;}
    }
    return 1;
}
static unsigned palette_proof(const SceneProducerView *v,unsigned row,uint32_t life)
{
    uint16_t key=v->keys[row];const ActorResource *r;const unsigned char *file,*base,*end,*pals,*q;uint32_t count,index=key>>8;
    if(key==65535){row_proof[row]=0;return 0;}
    if(row_life[row]==life && row_key[row]==key && row_proof[row])return row_proof[row];
    row_proof[row]=0;
    if(key==v->seed_key && v->seed && v->seed_count==32)goto good;
    if(index>=v->resource_count)return 0;r=&v->resources[index];if(!r->references)return 0;
    file=(const unsigned char *)r->references+4*(r->entry_count+1);base=file+4;end=file+r->file_length;
    if(r->file_length<8 || !produced(file,r->file_length))return 0;
    pals=base+4+u16(base)*4+8;if(pals<file || pals+2*(key&255)+2>end)return 0;
    q=base+u16(pals+2*(key&255));if(q<file || q+4>end)return 0;count=u16(q);
    if(!count || count>256 || q+4+2*count>end)return 0;
good:
    row_life[row]=life;row_key[row]=key;row_proof[row]=CLUT;return CLUT;
}
static uint32_t event(void)
{
    if(ne==UINT32_MAX)fail("upload version exhausted");return ++ne;
}
static uint32_t address(HERC_TEX_ROW_MAPPING mapping,int xb,int y)
{
    uint32_t a;if(!herc_tex_row_byte_address(mapping,xb>>1,y,xb&1,&a) || a<HERC_TEX_MAP_BASE || a-HERC_TEX_MAP_BASE>=VRAM)fail("VRAM address extent");
    return a-HERC_TEX_MAP_BASE;
}
static void upload_certificates(const void *rectangle,const void *source);
void scene_producer_upload(const void *rectangle,const void *source)
{uint64_t start=scene_time_now();upload_certificates(rectangle,source);scene_time_add(SCENE_TIME_PRODUCER,start);}
static void upload_certificates(const void *rectangle,const void *source)
{
    const int16_t *r=rectangle;SceneProducerView v;uint32_t n,i,id;int row,b;
    HERC_TEX_ROW_MAPPING mapping;if(!enabled)return;if(r[2]<=0 || r[3]<=0)return;
    n=(uint32_t)r[2]*r[3]*2;if(n>VRAM)fail("upload source extent");refresh();memset(input,0,n);
    /* 1FC90 uploads a fixed128KiB even when the archive member/owner ends
     * earlier (FOREST/VORTEX). Preserve only the proven owned/read prefix;
     * rejecting the whole span loses valid artwork, certifying its tail
     * would invent bytes. Other producer classes retain their full bounds. */
    {Life *l=span(source,1);if(l && l->observed){uint32_t start=(uint32_t)((uintptr_t)source-l->base),limit=l->bytes-start;
        if(limit>n)limit=n;
        for(i=0;i<nr;i++)if(ranges[i].life==l->id){uint32_t a=ranges[i].offset,z=a+ranges[i].bytes;
            if(a<start)a=start;if(z>start+limit)z=start+limit;if(z>a)memset(input+a-start,ARCHIVE,z-a);}
    }}
    if(view(&v)){
        uintptr_t s=(uintptr_t)source;
        if(v.staging && s>=(uintptr_t)v.staging && s-(uintptr_t)v.staging<32768 && n<=32768-(s-(uintptr_t)v.staging) && staging_ready(&v))memset(input,RLE|CLEAR,n);
        if(v.palette && s>=(uintptr_t)v.palette && s-(uintptr_t)v.palette<32*512 && n<=32*512-(s-(uintptr_t)v.palette)){
            Life *l=span(v.palette,32*512);if(l && l->observed && l->owner==(uintptr_t)v.palette_owner){
                uint32_t first=(uint32_t)(s-(uintptr_t)v.palette);
                for(i=0;i<32;i++){uint32_t a=i*512,z=a+512;if(a<first)a=first;if(z>first+n)z=first+n;
                    if(z>a)memset(input+a-first,palette_proof(&v,i,l->id),z-a);}
            }
        }
    }
    id=event();mapping=herc_tex_row_mapping_for_entry_y(r[1]);
    {   /* Probe diagnostic only: which producer class proved this upload. */
        FILE *log=diagnostic_log();
        if(log){uint32_t proven=0,k;Life *l=span(source,1);uintptr_t s=(uintptr_t)source;int in_staging=0,in_palette=0,ready=-1;SceneProducerView w;
            for(k=0;k<n;k++)proven+=input[k]!=0;
            if(view(&w)){in_staging=w.staging&&s>=(uintptr_t)w.staging&&s-(uintptr_t)w.staging<32768;in_palette=w.palette&&s>=(uintptr_t)w.palette&&s-(uintptr_t)w.palette<32*512;if(in_staging)ready=staging_ready(&w);}
            fprintf(log,"{\"event\":%u,\"tick\":%u,\"engine\":%u,\"rect\":[%d,%d,%d,%d],\"bytes\":%u,\"proven\":%u,\"arena\":%d,\"life\":%u,\"observed\":%d,\"life_offset\":%u,\"staging\":%d,\"staging_ready\":%d,\"why\":%d,\"why_resource\":%d,\"palette\":%d}\n",
                id,tick,engine,r[0],r[1],r[2],r[3],n,proven,within(s,1),l?l->id:0,l?l->observed:0,l?(uint32_t)(s-l->base):0,in_staging,ready,staging_why,staging_why_resource,in_palette);}
    }
    n=0;
    for(row=0;row<r[3];row++)for(b=0;b<r[2]*2;b++,n++){
        uint32_t at=address(mapping,r[0]*2+b,r[1]+row);known[at]=input[n];page_dirty[at>>16]=1;writer[at]=id;writer_tick[at]=tick;writer_engine[at]=(unsigned char)engine;
    }
}
static void move_certificates(const void *rectangle,int x,int y);
void scene_producer_move(const void *rectangle,int x,int y)
{uint64_t start=scene_time_now();move_certificates(rectangle,x,y);scene_time_add(SCENE_TIME_PRODUCER,start);}
static void move_certificates(const void *rectangle,int x,int y)
{
    const int16_t *r=rectangle;int row,b;uint32_t id;HERC_TEX_ROW_MAPPING mapping;
    if(!enabled || r[3]<=0)return;id=event();mapping=herc_tex_row_mapping_for_entry_y(r[1]);
    for(row=0;row<r[3];row++){
        int fast=((((r[0]+r[2]-1)^r[0])&~127)==0 && (((x+r[2]-1)^x)&~127)==0);
        for(b=0;b<r[2]*2;){unsigned char temp[4];int k,n=fast && r[2]*2-b>=4?4:1;
            for(k=0;k<n;k++)temp[k]=known[address(mapping,r[0]*2+b+k,r[1]+row)];
            for(k=0;k<n;k++){uint32_t at=address(mapping,x*2+b+k,y+row);known[at]=temp[k]?(temp[k]|MOVE):0;page_dirty[at>>16]=1;writer[at]=id;writer_tick[at]=tick;writer_engine[at]=(unsigned char)engine;}
            b+=n;
        }
    }
}
const unsigned char *scene_producer_mask(void){return known;}
static void fill(SceneTextureValidity *r,uint32_t epoch,uint32_t kind,uint32_t id,uint32_t a,uint32_t n,uint32_t b,uint32_t m)
{
    uint32_t i,j=0,last=0,flags=0,last_tick=UINT32_MAX,last_engine=0;
    memset(r,0,sizeof(*r));r->kind=kind;r->id=id;r->generation=epoch;r->offset[0]=a;r->offset[1]=b;r->bytes[0]=n;r->bytes[1]=m;r->total=n+m;r->flags=1;r->first_unknown=UINT32_MAX;
    for(i=0;i<n+m;i++){uint32_t at=i<n?a+i:b+i-n;if(known[at]){j++;flags|=known[at];}else if(r->first_unknown==UINT32_MAX)r->first_unknown=i;
        if(writer[at]>last){last=writer[at];last_tick=writer_tick[at];last_engine=writer_engine[at];}}
    r->covered=j;r->state=j==n+m?SCENE_INITIALISED:SCENE_UNKNOWN;r->flags|=flags<<8;
    r->upload_event=last;r->upload_tick=last_tick;r->flags|=last_engine<<16;
}
static SceneTextureValidity *emit(uint32_t *count,const SceneTextureValidity *cached,uint32_t epoch)
{
    SceneTextureValidity *r;
    if(*count==capacity){capacity=capacity?capacity*2:1024;regions=realloc(regions,capacity*sizeof(*regions));if(!regions)fail("region allocation");}
    r=&regions[(*count)++];*r=*cached;r->generation=epoch;return r;
}
static void page_records(uint32_t page)
{
    uint32_t at=page*65536,limit=at+65536;
    fill(&page_summary[page],0,1,page,at,65536,0,0);page_run_count[page]=0;
    while(at<limit){uint32_t end=at+1;
        while(end<limit && known[end]==known[at] && writer[end]==writer[at])end++;
        if(page_run_count[page]==page_run_capacity[page]){page_run_capacity[page]=page_run_capacity[page]?page_run_capacity[page]*2:64;
            page_runs[page]=realloc(page_runs[page],page_run_capacity[page]*sizeof(SceneTextureValidity));if(!page_runs[page])fail("region allocation");}
        fill(&page_runs[page][page_run_count[page]++],0,3,page,at,end-at,0,0);at=end;
    }
}
static const SceneTextureValidity *partition(uint32_t epoch,uint32_t *count);
const SceneTextureValidity *scene_producer_regions(uint32_t epoch,uint32_t *count)
{uint64_t start=scene_time_now();const SceneTextureValidity *r=partition(epoch,count);scene_time_add(SCENE_TIME_REGIONS,start);return r;}
static const SceneTextureValidity *partition(uint32_t epoch,uint32_t *count)
{
    uint32_t i,k;SceneProducerView v;int have=view(&v);*count=0;
    /* Assignment is a logical lifetime boundary even when old raw bytes are
     * still in VRAM. Never permit unassigned rows from a replacement cache. */
    if(have)for(i=0;i<32;i++)if(v.keys[i]==65535){unsigned char *a=known+0x60000+(224+i)*256,*b=known+0x70000+(224+i)*256;
        for(k=0;k<256;k++)if(a[k]||b[k])break;
        if(k<256){memset(a,0,256);memset(b,0,256);page_dirty[6]=page_dirty[7]=1;}}
    if(page_dirty[6]||page_dirty[7])for(i=0;i<32;i++)fill(&clut_rows[i],0,2,i,0x60000+(224+i)*256,256,0x70000+(224+i)*256,256);
    for(i=0;i<18;i++)if(page_dirty[i]){page_records(i);page_dirty[i]=0;}
    for(i=0;i<18;i++)emit(count,&page_summary[i],epoch);
    for(i=0;i<32;i++){SceneTextureValidity *r=emit(count,&clut_rows[i],epoch);if(have && v.keys[i]!=65535)r->flags|=2;}
    for(i=0;i<18;i++)for(k=0;k<page_run_count[i];k++)emit(count,&page_runs[i][k],epoch);
    return regions;
}
