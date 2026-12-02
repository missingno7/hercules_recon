/* Probe only. Observes the copied host ABI; never calls engine code or mutates
 * GTE state. Reprojection uses the GPU-independent renderer_contract reference. */
#include "scene_capture.h"
#include "scene_frame.h"
#include "hercules_projection.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef struct GteVector { long xyz[4]; } GteVector;
typedef struct GteMatrix { short r[9]; long t[3]; } GteMatrix;
typedef struct GteState {
    short v[3][3]; long mac[3][3]; short xy[2][3];
    long cx, cy, focal, mac0; short rot[9]; GteVector trans;
} GteState;
extern GteState g_host_gte;
typedef char gte_observer_size[sizeof(GteState)==120?1:-1];
typedef void (__cdecl *Slot)(void);
static Slot real[250];
enum { MAX_CONFIGS=8192, MAX_VERTICES=32768, MAX_FACES=16384, MAX_CALLS=16384, MAX_WRITES=65536 };
static SceneHeader h;
static SceneTransform transforms[MAX_CONFIGS];
static SceneVertex vertices[MAX_VERTICES];
static SceneFace faces[MAX_FACES];
static SceneCall calls[MAX_CALLS];
typedef struct Write { uintptr_t address; uint32_t vertex; } Write;
static Write writes[MAX_WRITES];
static unsigned nwrites, sequence;
static uint32_t source[3], lane[3];
static renderer_raw32 ot_base;
static renderer_u32 ot_slots, ot_cursor;
static int enabled, started;
static const char *directory;

static void failure(const char *why) { fprintf(stderr,"SceneFrame: %s\n",why); exit(2); }
static uint32_t token(const void *p) { return (uint32_t)(uintptr_t)p; }
static SceneTransform config(void)
{
    SceneTransform t;
    memset(&t,0,sizeof(t));
    memcpy(t.rotation,g_host_gte.rot,18);
    memcpy(t.translation,g_host_gte.trans.xyz,12);
    t.center[0]=g_host_gte.cx;t.center[1]=g_host_gte.cy;t.focal=g_host_gte.focal;
    return t;
}
static uint32_t transform_id(const SceneTransform *t)
{
    unsigned i;
    for(i=0;i<h.configs;++i) if(!memcmp(t,&transforms[i],sizeof(*t))) return i;
    if(h.configs==MAX_CONFIGS) {h.overflow|=1;return UINT32_MAX;}
    transforms[h.configs]=*t;return h.configs++;
}
static void record_call(unsigned slot, const void *a, const void *b, uint32_t c,
                        const void *before, size_t nb, const void *after, size_t na)
{
    SceneCall *r;
    if(!enabled || !started)return;
    ++sequence;
    if(h.calls==MAX_CALLS){h.overflow|=8;return;}
    r=&calls[h.calls++];memset(r,0,sizeof(*r));
    r->sequence=sequence;r->slot=slot;r->args[0]=token(a);r->args[1]=token(b);r->args[2]=c;
    if(nb>32)nb=32;if(na>32)na=32;
    if(nb)memcpy(r->before,before,nb);if(na)memcpy(r->after,after,na);
}
static void put_write(uintptr_t address,uint32_t vertex)
{
    if(!enabled || !started)return;
    if(nwrites==MAX_WRITES){h.overflow|=16;return;}
    writes[nwrites].address=address;writes[nwrites++].vertex=vertex;
}
static uint32_t get_write(uintptr_t address)
{
    unsigned i=nwrites;
    while(i--)if(writes[i].address==address)return writes[i].vertex;
    return 0;
}
static void projected(unsigned slot, const SceneTransform *t, const short input[3][3], unsigned n)
{
    struct hercules_projection_config_view cfg;
    struct hercules_projection_point_view p[3];
    struct hercules_projection_result_view one;
    struct hercules_projection_batch_result_view batch;
    uint32_t tid;unsigned i,j;int valid=1;
    if(!enabled || !started)return;
    ++sequence;
    memcpy(&cfg,t,sizeof(cfg));tid=transform_id(t);
    for(i=0;i<n;++i)for(j=0;j<3;++j)p[i].xyz[j]=input[j][i];
    if(n==3) valid=hercules_projection_batch_eval(&cfg,p,&batch,NULL,NULL)==HERCULES_PROJECTION_BATCH_OK;
    else hercules_projection_eval(&cfg,p,&one);
    for(i=0;i<n;++i) {
        SceneVertex *v;int same=valid;
        if(h.vertices==MAX_VERTICES){h.overflow|=2;lane[i]=0;continue;}
        v=&vertices[h.vertices++];memset(v,0,sizeof(*v));
        v->sequence=sequence;v->source_token=source[i];v->transform=tid;v->projection_slot=slot;
        memcpy(v->model,p[i].xyz,6);
        v->screen[0]=g_host_gte.xy[0][i];v->screen[1]=g_host_gte.xy[1][i];
        for(j=0;j<3;++j) {
            v->camera[j]=g_host_gte.mac[j][i];
            if(v->camera[j]!=(n==3?(int32_t)batch.camera_xyz_bits[i*3+j]:
                 j==0?one.camera_x:j==1?one.camera_y:one.camera_z))same=0;
        }
        if((uint16_t)v->screen[0]!=(n==3?batch.projected_xy[i*2]:one.projected_x) ||
           (uint16_t)v->screen[1]!=(n==3?batch.projected_xy[i*2+1]:one.projected_y))same=0;
        ++h.checked_vertices;if(!same)++h.projection_mismatches;
        v->valid=(uint16_t)(same && tid!=UINT32_MAX);
        lane[i]=h.vertices;
    }
}
#define F(slot,type) ((type)real[slot])
static void __cdecl input1(short *p)
{F(101,void(__cdecl *)(short *))(p);source[0]=token(p);record_call(101,p,NULL,0,p,6,NULL,0);}
static void __cdecl input3(short *a,short *b,short *c)
{short xyz[9];memcpy(xyz,a,6);memcpy(xyz+3,b,6);memcpy(xyz+6,c,6);
 F(102,void(__cdecl *)(short *,short *,short *))(a,b,c);source[0]=token(a);source[1]=token(b);source[2]=token(c);
 record_call(102,a,b,token(c),xyz,18,NULL,0);}
static void __cdecl project1(void)
{SceneTransform t=config();short input[3][3];memcpy(input,g_host_gte.v,sizeof(input));
 F(106,void(__cdecl *)(void))();projected(106,&t,input,1);}
static void __cdecl project3(void)
{SceneTransform t=config();short input[3][3];memcpy(input,g_host_gte.v,sizeof(input));
 F(107,void(__cdecl *)(void))();projected(107,&t,input,3);}
static void __cdecl screen(short *out)
{F(114,void(__cdecl *)(short *))(out);put_write((uintptr_t)out,lane[0]);
 record_call(114,out,NULL,0,NULL,0,out,4);}
static void output_packet(unsigned slot,unsigned char *p,unsigned stride)
{unsigned i;F(slot,void(__cdecl *)(unsigned char *))(p);
 for(i=0;i<3;++i)put_write((uintptr_t)p+8+i*stride,lane[i]);}
static void __cdecl packet117(unsigned char *p){output_packet(117,p,8);}
static void __cdecl packet118(unsigned char *p){output_packet(118,p,8);}
static void __cdecl packet119(unsigned char *p){output_packet(119,p,12);}
static void __cdecl packed_xy(long a,long b,long c)
{F(100,void(__cdecl *)(long,long,long))(a,b,c);lane[0]=lane[1]=lane[2]=0;
 record_call(100,(void *)(uintptr_t)a,(void *)(uintptr_t)b,(uint32_t)c,NULL,0,NULL,0);}

/* Typed forwarding retains every setter's operands. The matrix calculators
 * also retain their input and output buffers, including reused stack buffers. */
static void set_pointer(unsigned slot,void *p,size_t bytes)
{unsigned char before[32];memcpy(before,p,bytes);
 F(slot,void(__cdecl *)(void *))(p);record_call(slot,p,NULL,0,before,bytes,p,bytes);}
static void __cdecl rotation(void *p){set_pointer(108,p,18);}
static void __cdecl matrix_translation(void *p){set_pointer(109,p,32);}
static void __cdecl translation(void *p){set_pointer(110,p,16);}
static void __cdecl camera(void *p){set_pointer(111,p,12);}
static void __cdecl area(void *p){set_pointer(112,p,4);}
static void __cdecl camera_short(void *p){set_pointer(113,p,6);}
static void __cdecl depth(void *p){set_pointer(120,p,4);}
static void __cdecl depth_short(void *p){set_pointer(121,p,2);}
static void noarg(unsigned slot)
{SceneTransform before=config();F(slot,void(__cdecl *)(void))();
 record_call(slot,NULL,NULL,0,&before,32,&g_host_gte.trans,16);}
static void __cdecl camera_to_translation(void){noarg(103);}
static void __cdecl area_eval(void){noarg(104);}
static void __cdecl center(long x,long y)
{F(174,void(__cdecl *)(long,long))(x,y);record_call(174,(void *)(uintptr_t)x,(void *)(uintptr_t)y,0,NULL,0,&g_host_gte.cx,8);}
static void __cdecl focal(long x)
{F(175,void(__cdecl *)(long))(x);record_call(175,(void *)(uintptr_t)x,NULL,0,NULL,0,&g_host_gte.focal,4);}
static GteMatrix *calc(unsigned slot,void *a,GteMatrix *m)
{short input[3];GteMatrix *r;memcpy(input,a,6);r=F(slot,GteMatrix *(__cdecl *)(void *,GteMatrix *))(a,m);
 record_call(slot,a,m,token(r),input,6,m,32);return r;}
static GteMatrix *__cdecl matrix163(void *a,GteMatrix *m){return calc(163,a,m);}
static GteMatrix *__cdecl matrix164(void *a,GteMatrix *m){return calc(164,a,m);}
static GteMatrix *__cdecl matrix165(GteMatrix *m,GteVector *v)
{GteMatrix before=*m;GteMatrix *r=F(165,GteMatrix *(__cdecl *)(GteMatrix *,GteVector *))(m,v);
 record_call(165,m,v,token(r),&before,32,m,32);
 record_call(165,v,NULL,0,v,12,NULL,0);return r;}

void scene_capture_install(void *table)
{
    unsigned long *words=table;Slot wrapper;
    directory=getenv("HERCULES_SCENE_DUMP");enabled=directory && *directory;
    if(!enabled)return;
#define WRAP(n,f) do {memcpy(&real[n],&words[n],4);wrapper=(Slot)(f);memcpy(&words[n],&wrapper,4);}while(0)
    WRAP(100,packed_xy);WRAP(101,input1);WRAP(102,input3);WRAP(103,camera_to_translation);
    WRAP(104,area_eval);WRAP(106,project1);WRAP(107,project3);WRAP(108,rotation);
    WRAP(109,matrix_translation);WRAP(110,translation);WRAP(111,camera);WRAP(112,area);
    WRAP(113,camera_short);WRAP(114,screen);WRAP(117,packet117);WRAP(118,packet118);
    WRAP(119,packet119);WRAP(120,depth);WRAP(121,depth_short);WRAP(163,matrix163);
    WRAP(164,matrix164);WRAP(165,matrix165);WRAP(174,center);WRAP(175,focal);
#undef WRAP
}
void scene_capture_begin(unsigned long dispatch,unsigned long engine,unsigned long level,unsigned long tick)
{
    if(!enabled)return;
    memset(&h,0,sizeof(h));memcpy(h.magic,"SCN1",4);h.version=1;
    h.dispatch=dispatch;h.engine=engine;h.level=level;h.tick_pre_tail=tick;
    sequence=nwrites=0;memset(lane,0,sizeof(lane));memset(source,0,sizeof(source));
    ot_base=ot_slots=ot_cursor=0;started=1;
}
void scene_capture_engine(unsigned long engine,unsigned long level)
{if(enabled && started){h.engine=engine;h.level=level;h.flags|=2;}}
void scene_capture_submit(renderer_raw32 table,renderer_u32 slots,int suppress)
{if(!enabled || !started)return;ot_base=table;ot_slots=slots;ot_cursor=UINT32_MAX;++h.submissions;if(suppress)h.flags|=1;}
void scene_capture_resolved(renderer_raw32 address,renderer_u32 bytes)
{if(enabled && started && bytes==4 && address>=ot_base && address-ot_base<ot_slots*4)
     ot_cursor=(address-ot_base)/4;}
void scene_capture_packet(renderer_raw32 address,const renderer_u8 *wire,renderer_u16 length,
                          const RendererDecodedPacket *p,const RendererAc60StateView *s)
{
    SceneFace *f;unsigned i,n=p->vertex_count,stride=p->kind==RENDERER_PACKET_GT4?12:8;
    int drawable=p->kind>=RENDERER_PACKET_FT3 && p->kind<=RENDERER_PACKET_SPRITE_16;
    if(!enabled || !started)return;
    if(h.faces==MAX_FACES){h.overflow|=4;return;}
    f=&faces[h.faces++];memset(f,0,sizeof(*f));f->packet_token=address;f->ot_slot=ot_cursor;f->order=h.faces-1;
    f->page_selector=s->page.page_selector;f->blend_mode=s->page.page_mode;
    f->effective_clut=s->workspace.clut_word;f->effective_red=s->workspace.color0_red;
    f->wire_bytes=length>52?52:length;memcpy(f->wire,wire,f->wire_bytes);
    f->corners=(uint8_t)n;f->full=(uint8_t)(n>=3 && n<=4);
    for(i=0;i<n && i<4;++i) {
        uint32_t id=get_write((uintptr_t)address+8+i*stride);f->vertex[i]=id;
        if(!id){f->full=0;continue;}
        if(!vertices[id-1].valid)f->full=0;
        if(vertices[id-1].screen[0]!=p->x[i] || vertices[id-1].screen[1]!=p->y[i]){
            ++h.packet_mismatches;f->vertex[i]=0;f->full=0;
        }
    }
    if(drawable || p->kind==RENDERER_PACKET_OBSERVED_UNDRAWN){++h.emitted;if(f->full)++h.full;}
}
void scene_capture_end(unsigned long completed_tick)
{
    char tmp[1024],path[1024];FILE *f;
    if(!enabled || !started)return;
    started=0;
    h.tick_completed=completed_tick;
    fprintf(stderr,"scene_frame dispatch=%lu engine=%lu level=%lu tick=%lu vertices=%lu emitted=%lu full=%lu projection_mismatches=%lu packet_mismatches=%lu overflow=%lu\n",
      (unsigned long)h.dispatch,(unsigned long)h.engine,(unsigned long)h.level,(unsigned long)h.tick_completed,
      (unsigned long)h.vertices,(unsigned long)h.emitted,(unsigned long)h.full,
      (unsigned long)h.projection_mismatches,(unsigned long)h.packet_mismatches,(unsigned long)h.overflow);
    /* Keep all Gauntlet ticks; keep every tenth ENG1 tick plus setup/first.
     * TITLE is retained too so lost cross-dispatch provenance is visible. */
    if(h.engine==1 && h.tick_completed%10!=0 && h.tick_completed!=1)return;
    h.bytes=sizeof(h)+h.configs*sizeof(*transforms)+h.vertices*sizeof(*vertices)+h.faces*sizeof(*faces)+h.calls*sizeof(*calls);
    if(snprintf(path,sizeof(path),"%s/%08lu.scn",directory,(unsigned long)h.dispatch)>=sizeof(path)-5)failure("dump path too long");
    snprintf(tmp,sizeof(tmp),"%s.tmp",path);f=fopen(tmp,"wb");if(!f)failure("cannot open dump");
#define PUT(p,size,count) do {if(fwrite(p,size,count,f)!=(count))failure("dump write failed");}while(0)
    PUT(&h,sizeof(h),1);PUT(transforms,sizeof(*transforms),h.configs);PUT(vertices,sizeof(*vertices),h.vertices);
    PUT(faces,sizeof(*faces),h.faces);PUT(calls,sizeof(*calls),h.calls);
#undef PUT
    if(fclose(f) || rename(tmp,path))failure("dump close/rename failed");
}
