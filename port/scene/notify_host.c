/* Typed source notices -> owning tick staging. Only private source addresses
 * correlate observations; no pointer is published. No packet XY/UV is read. */
#include "scene_internal.h"
#include "capture.h"
#include "scene_timing.h"
#include "coverage.h"
#include "../../src/shared/scene_notify.h"
#include <windows.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
typedef struct NoticeGte {short v[3][3];int32_t mac[3][3];short xy[2][3];int32_t cx,cy,focal,mac0;short rot[9];int32_t trans[4];} NoticeGte;
extern NoticeGte g_host_gte;
enum { ND=4096,NP=32768,NS=16 };
typedef struct Point {int valid;float xyz[3];} Point;
typedef struct Scope {
    SceneEng1Sprite d;SceneSpritePart *model;uint32_t count;
    uintptr_t begin,addresses[256];uint32_t packets,event_index,range;int valid,matrix;
} Scope;
/* Coverage only: every sprite scope's primitive-pool span, admitted or not. */
typedef struct ScopeRange {uintptr_t begin,end;uint32_t flags;uint16_t kind;uint8_t mode,path,group,valid;const char *reason;} ScopeRange;
#define SCOPE_DROP(why) do{if(q->range!=UINT32_MAX)ranges[q->range].reason=(why);return;}while(0)
static ScopeRange ranges[ND];static uint32_t range_count;
typedef struct Group {const void *parent,*base;uint32_t key,child;float camera[3];int valid;int32_t local[3],rotation[9],translation[3],accumulation;uint32_t flags;} Group;
static Scope stack[NS];static uint32_t depth,sequence,draw_count,part_count;
static Group groups[NS];static uint32_t group_depth;
static SceneEng1Sprite draws[ND];static SceneEng1SpritePart parts[NP];
static uint32_t draw_events[ND];
static uintptr_t addresses[NP];static unsigned char seen[NP];
static Point points[3][4096];static HMODULE bound;static int attached,running;
typedef struct CensusEvent {
    SceneActor actor;uint32_t path,parent,child,parts;int32_t gate;uint32_t emitted;
    uint32_t staged_draws,order_first,order_last,published_draws,published_parts;
} CensusEvent;
static CensusEvent events[ND];static uint32_t event_count,mode_begins[256],scope_begins,scope_drops,group_begins,group_children;
static uint32_t mode_staged[256]; /* coverage: scopes with at least one staged draw */
/* 027A0 effect list: 02920 projects each drawn vertex into &p->x0 through
 * slot114, then reads its SZ through slot120. Such a poly is captured only
 * when it lies in a listed 0x800 owner's two-buffer POLY_FT3 array (+0x58,
 * 2*prims*32 bytes) and is published only after the host consumed it. */
enum { NE=1024 };
static SceneEng1EffectTriangle effects[NE];static uintptr_t effect_polys[NE];static unsigned char effect_seen[NE];
static uint32_t effect_count,effect_pending=UINT32_MAX;
static const char *census_path;
static uint16_t word(const void *p){uint16_t v;memcpy(&v,p,2);return v;}
static uint32_t dword(const void *p){uint32_t v;memcpy(&v,p,4);return v;}
static void fail(void){fputs("ENG1 scene: notification capacity or scope violation\n",stderr);exit(2);}
static int locate(const SceneEng1View *v,const void *p,uint32_t *pool,uint32_t *slot)
{
    uint32_t i;uintptr_t at=(uintptr_t)p;
    /* Pool2 includes the 0x8000-kind partner region: 05370 draws such a
     * slot only as an owner's +60 partner; publication still needs that link. */
    for(i=0;i<3;i++){uintptr_t b=(uintptr_t)v->pools[i];uint32_t limit=i==2&&v->partner_limit<=4096?v->partner_limit:v->limits[i];
        if(b&&at>=b&&at-b<(uint64_t)limit*v->strides[i]&&(at-b)%v->strides[i]==0){*pool=i;*slot=(uint32_t)((at-b)/v->strides[i]);return 1;}}
    return 0;
}
static void camera(float xyz[3]){uint32_t i;for(i=0;i<3;i++)xyz[i]=(float)g_host_gte.mac[i][0];}
static void group_body(const HercSceneGroupNotice *n);
static void __cdecl group_notice(const HercSceneGroupNotice *n)
{uint64_t start=scene_time_now();group_body(n);scene_time_add(SCENE_TIME_NOTIFY,start);}
static void group_body(const HercSceneGroupNotice *n)
{
    Group *g;SceneEng1View e;if(!running||!scene_live_eng1(&e))return;
    if(n->phase==1){uint32_t p,s;group_begins++;if(group_depth==NS)fail();g=&groups[group_depth++];memset(g,0,sizeof(*g));g->parent=n->parent;g->base=n->span;
        if(locate(&e,n->parent,&p,&s)){g->key=(p<<16)|s;g->valid=1;}}
    else if(n->phase==2){group_children++;if(!group_depth)fail();g=&groups[group_depth-1];if(g->parent!=n->parent)fail();
        g->child=(uint32_t)(((uintptr_t)n->span-(uintptr_t)g->base)/16-1);camera(g->camera);
        memcpy(g->local,n->span,12);{uint32_t i;for(i=0;i<9;i++)g->rotation[i]=g_host_gte.rot[i];}
        memcpy(g->translation,g_host_gte.trans,12);g->accumulation=n->accumulation;g->flags=n->flags;}
    else {if(!group_depth||groups[group_depth-1].parent!=n->parent)fail();group_depth--;}
}
static void sprite_body(const HercSceneSpriteNotice *n);
static void __cdecl sprite_notice(const HercSceneSpriteNotice *n)
{uint64_t start=scene_time_now();sprite_body(n);scene_time_add(SCENE_TIME_NOTIFY,start);}
static void sprite_body(const HercSceneSpriteNotice *n)
{
    SceneEng1View e;Scope *q;uint32_t p,s,i,pass,total;
    if(!running||!scene_live_eng1(&e))return;
    if(n->entering){SceneActor model;
        scope_begins++;
        if(depth==NS)fail();q=&stack[depth++];memset(q,0,sizeof(*q));q->event_index=UINT32_MAX;q->d.group_parent=UINT32_MAX;q->d.group_child=UINT32_MAX;
        q->d.draw.owner_actor=UINT32_MAX;q->d.draw.order=++sequence;q->begin=(uintptr_t)e.primitive;q->range=UINT32_MAX;
        if(range_count<ND&&scene_mapped(n->actor,0x58)){ScopeRange *r=&ranges[q->range=range_count++];const unsigned char *a=(const unsigned char *)n->actor;
            memset(r,0,sizeof(*r));r->begin=q->begin;r->kind=word(a+0x2e);r->mode=a[0x23];r->flags=dword(a+0x54);r->path=(uint8_t)n->path;r->group=group_depth!=0;}
        /* 304F0 owns the reserved scratch slot even when the alternate active
         * prefix is empty. Its parent/ordinal supplies identity, not that count. */
        if(group_depth&&n->actor==e.pools[2]){p=2;s=0;}
        else if(!locate(&e,n->actor,&p,&s))SCOPE_DROP("locate");
        scene_read_actor(n->actor,p,s,&q->d.draw.state);q->d.draw.flags=1;
        mode_begins[q->d.draw.state.render_mode]++;
        if(p==2&&s==0){Group *g;if(!group_depth)SCOPE_DROP("group");g=&groups[group_depth-1];if(!g->valid)SCOPE_DROP("group_parent");
            q->d.draw.state.pool=3;q->d.draw.state.slot=g->child;q->d.group_parent=g->key;q->d.group_child=g->child;memcpy(q->d.camera,g->camera,12);
            memcpy(q->d.group_local,g->local,12);memcpy(q->d.group_rotation_q12,g->rotation,36);memcpy(q->d.group_translation,g->translation,12);
            q->d.group_accumulation=g->accumulation;q->d.group_flags=g->flags;
        }else if(points[p][s].valid)memcpy(q->d.camera,points[p][s].xyz,12);
        else if(!(q->d.draw.state.render_flags&0x40000000u)&&n->path!=2&&q->d.draw.state.render_mode!=5)SCOPE_DROP("camera");
        if(census_path&&*census_path&&((q->d.draw.state.render_flags&0x8000000u)||q->d.group_parent!=UINT32_MAX)){
            CensusEvent *ev;if(event_count==ND)fail();q->event_index=event_count++;ev=&events[q->event_index];memset(ev,0,sizeof(*ev));
            ev->actor=q->d.draw.state;ev->path=n->path;ev->parent=q->d.group_parent;ev->child=q->d.group_child;ev->parts=n->count;ev->gate=e.paired_gate;
        }
        q->d.family=n->path==2?3:q->d.draw.state.render_mode==5?2:1;q->d.draw.draw_path=n->path;
        if(q->d.family==1 && q->d.draw.state.render_mode!=0 && q->d.draw.state.render_mode!=1 && q->d.draw.state.render_mode!=6 && q->d.draw.state.render_mode!=8)SCOPE_DROP("mode");
        q->d.origin[0]=(int8_t)n->stream[0];if(q->d.draw.state.render_flags&16)q->d.origin[0]=-q->d.origin[0];q->d.origin[1]=(int8_t)n->stream[1];
        q->d.draw.screen[0]=(int16_t)word((const unsigned char *)n->actor+12);q->d.draw.screen[1]=(int16_t)word((const unsigned char *)n->actor+14);
        q->d.draw.native_depth=(int16_t)word((const unsigned char *)n->actor+16);
        q->d.draw.model_y_offset=(int16_t)word((const unsigned char *)n->actor+0x26);
        model=q->d.draw.state;model.first_part=model.part_count=0;
        if(q->d.family==1){model.render_mode=0;scene_eng1_parts(&e,&model,0,&q->model,&q->count);}
        else scene_eng1_draw_parts(&e,&model,0,&q->model,&q->count,(int16_t)q->d.draw.model_y_offset,n->path);
        if(!q->count||q->count!=n->count){free(q->model);q->model=NULL;SCOPE_DROP("parts");}
        q->d.scale_q8[0]=q->d.scale_q8[1]=256;
        if(q->d.family==1){SceneActor *a=&q->d.draw.state;int sx=256,sy=256;
            if(a->render_mode==6){sx=a->scale[0];sy=(a->render_flags&128)?a->scale[1]:sx;}
            else if(a->render_mode!=1){int z=q->d.draw.native_depth;if(z<=0){free(q->model);q->model=NULL;SCOPE_DROP("depth");}sx=(int32_t)((uint32_t)a->scale[0]*(uint32_t)(e.state.focal>>1))/z;sy=(a->render_flags&128)?(int32_t)((uint32_t)a->scale[1]*(uint32_t)(e.state.focal>>1))/z:sx;}
            if((sx|sy)==256)sx=sy=256;q->d.scale_q8[0]=sx;q->d.scale_q8[1]=sy;
            q->d.rotation_q15[0]=2*e.sprite_trig[a->rotation[2]&1023];q->d.rotation_q15[1]=2*e.sprite_trig[(a->rotation[2]+256)&1023];
            /* 04010's unit, unrotated sampling endpoints differ from the
             * scaled/rotated emitters. Derive them from retained model UVs,
             * never from packet UVs (original04117..042B2). */
            if((a->render_mode==1||!a->rotation[2])&&sx==256&&sy==256)for(i=0;i<q->count;i++){
                SceneSpritePart *part=&q->model[i];int u=part->material.uv[0]&255,v=part->material.uv[0]>>8;
                int w=abs(part->right-part->left),h=part->bottom-part->top,u0,u1,v1;
                if(a->render_flags&16){if(u==0){u=1;w--;}if(v+h==256)h--;u0=u-1;u1=u+w-1;}
                else {if(u+w==256)w--;if(v+h==256)h--;u0=u;u1=u+w;}
                v1=v+h;part->material.uv[0]=(uint8_t)u0|((uint16_t)(uint8_t)v<<8);
                part->material.uv[1]=(uint8_t)u1|((uint16_t)(uint8_t)v<<8);
                part->material.uv[2]=(uint8_t)u0|((uint16_t)(uint8_t)v1<<8);
                part->material.uv[3]=(uint8_t)u1|((uint16_t)(uint8_t)v1<<8);
            }
        }
        q->valid=1;return;
    }
    if(!depth)fail();q=&stack[--depth];
    if(q->range!=UINT32_MAX){ranges[q->range].end=(uintptr_t)e.primitive;ranges[q->range].valid=(uint8_t)q->valid;}
    if(!q->valid){scope_drops++;free(q->model);return;}
    if(q->d.family==1){uintptr_t end=(uintptr_t)e.primitive;if(end<q->begin||(end-q->begin)%40){free(q->model);SCOPE_DROP("stride");}
        total=(uint32_t)((end-q->begin)/40);if(total>256||!total||total%q->count){free(q->model);SCOPE_DROP("total");}
        for(i=0;i<total;i++)q->addresses[i]=q->begin+i*40;
    }else {total=q->packets;if(total!=q->count||!q->matrix){free(q->model);SCOPE_DROP("matrix");}}
    q->d.draw.native_depth=(int16_t)word((const unsigned char *)n->actor+16);
    if(total/q->count)mode_staged[q->d.draw.state.render_mode&255]++;
    for(pass=0;pass<total/q->count;pass++){
        SceneEng1Sprite d=q->d;if(draw_count==ND||part_count+q->count>NP)fail();
        d.draw.order=++sequence;d.draw.first_part=part_count;d.draw.part_count=q->count;d.draw.observed_parts=q->count;
        for(i=0;i<q->count;i++){
            const unsigned char *raw=(const unsigned char *)q->addresses[pass*q->count+i];SceneEng1SpritePart part;
            if((raw[7]&0xfc)!=0x2c)break;
            part.part=q->model[i];part.part.material.clut=word(raw+14);part.part.material.tpage=word(raw+22);part.part.material.flags=(raw[7]&2)?1:0;part.color=dword(raw+4);
            parts[part_count+i]=part;addresses[part_count+i]=(uintptr_t)raw;seen[part_count+i]=0;
        }
        if(i==q->count){d.draw.color=parts[part_count].color;draws[draw_count]=d;draw_events[draw_count++]=q->event_index;part_count+=q->count;
            if(q->event_index!=UINT32_MAX){CensusEvent *ev=&events[q->event_index];ev->emitted+=q->count;
                if(!ev->staged_draws)ev->order_first=d.draw.order;ev->order_last=d.draw.order;ev->staged_draws++;}}
    }
    free(q->model);
}
void scene_notify_attach(void *module)
{
    typedef unsigned int (__cdecl *Bind)(unsigned int,unsigned int,HercSceneSpriteSink,HercSceneGroupSink);Bind bind;
    if(bound==(HMODULE)module)return;bound=module;attached=0;
    bind=(Bind)GetProcAddress(bound,"hercules_scene_notify_bind_v1");
    if(bind)attached=bind(sizeof(HercSceneSpriteNotice),sizeof(HercSceneGroupNotice),sprite_notice,group_notice)!=0;
}
int scene_notify_active(void){return attached&&running;}
/* A dispatch can present more than one frame: an ENG1 restart (060F9) runs
 * after the iteration's slot-0x164 submit, then 1F320 and a new iteration
 * build and submit the next frame (two submits, one dispatch). Only the last
 * submitted frame remains presented at the snapshot. At each later submit,
 * drop everything staged before the previous submit returned: its packets
 * were consumed by that earlier frame. Counts staged since are kept. */
static uint32_t mark_draws,mark_parts,mark_effects,mark_ranges,mark_begins,mark_drops,mark_mode_begins[256],mark_mode_staged[256];static int marked;
void scene_notify_submit_end(void)
{
    if(!running)return;marked=1;mark_draws=draw_count;mark_parts=part_count;mark_effects=effect_count;mark_ranges=range_count;
    mark_begins=scope_begins;mark_drops=scope_drops;memcpy(mark_mode_begins,mode_begins,sizeof(mode_begins));memcpy(mark_mode_staged,mode_staged,sizeof(mode_staged));
}
void scene_notify_submit_begin(void)
{
    uint32_t i;if(!running||!marked)return;marked=0;
    if(depth||group_depth)fail(); /* no submit inside a sprite or group scope */
    memmove(draws,draws+mark_draws,(draw_count-mark_draws)*sizeof(draws[0]));memmove(draw_events,draw_events+mark_draws,(draw_count-mark_draws)*sizeof(draw_events[0]));
    draw_count-=mark_draws;for(i=0;i<draw_count;i++)draws[i].draw.first_part-=mark_parts;
    memmove(parts,parts+mark_parts,(part_count-mark_parts)*sizeof(parts[0]));memmove(addresses,addresses+mark_parts,(part_count-mark_parts)*sizeof(addresses[0]));
    memmove(seen,seen+mark_parts,(part_count-mark_parts)*sizeof(seen[0]));part_count-=mark_parts;
    memmove(effects,effects+mark_effects,(effect_count-mark_effects)*sizeof(effects[0]));memmove(effect_polys,effect_polys+mark_effects,(effect_count-mark_effects)*sizeof(effect_polys[0]));
    memmove(effect_seen,effect_seen+mark_effects,(effect_count-mark_effects)*sizeof(effect_seen[0]));effect_count-=mark_effects;
    effect_pending=effect_pending!=UINT32_MAX&&effect_pending>=mark_effects?effect_pending-mark_effects:UINT32_MAX;
    memmove(ranges,ranges+mark_ranges,(range_count-mark_ranges)*sizeof(ranges[0]));range_count-=mark_ranges;
    scope_begins-=mark_begins;scope_drops-=mark_drops;for(i=0;i<256;i++){mode_begins[i]-=mark_mode_begins[i];mode_staged[i]-=mark_mode_staged[i];}
}
void scene_notify_reset(void){bound=NULL;attached=running=marked=0;}
void scene_notify_begin(void){uint32_t i;for(i=0;i<depth;i++)free(stack[i].model);depth=group_depth=sequence=draw_count=part_count=0;memset(points,0,sizeof(points));event_count=scope_begins=scope_drops=group_begins=group_children=range_count=0;memset(mode_begins,0,sizeof(mode_begins));memset(mode_staged,0,sizeof(mode_staged));census_path=getenv("HERCULES_SCENE_CENSUS");effect_count=0;effect_pending=UINT32_MAX;running=1;marked=0;}
static void effect_project(const SceneEng1View *e,const void *out)
{
    uintptr_t node=e->effect_head,at=(uintptr_t)out-8;uint32_t guard=0;
    while(node && node!=0xffffffffu && ++guard<=4096){
        const unsigned char *a=(const unsigned char *)node;uintptr_t polys;uint32_t prims,p,s;
        if(!scene_mapped(a,0x6c))return;
        polys=dword(a+0x58);prims=word(a+0x44);
        if((dword(a+0x54)&0x800u) && polys && at>=polys && at-polys<(uint64_t)prims*64 && (at-polys)%32==0){
            SceneEng1EffectTriangle *t;
            if(!locate(e,a,&p,&s))return;
            if(effect_count==NE)fail();t=&effects[effect_count];memset(t,0,sizeof(*t));
            camera(t->camera);memcpy(t->screen,out,4);t->order=++sequence;t->index=(uint32_t)((at-polys)/32);t->actor=(p<<16)|s;
            t->clip[2]=320;t->clip[3]=240;effect_polys[effect_count]=at;effect_seen[effect_count]=0;effect_pending=effect_count++;return;
        }
        node=dword(a+0x68);
    }
}
void scene_notify_depth(const void *z)
{
    /* 02920 stores this SZ (title_0c840) right after projecting the poly. */
    if(running && effect_pending!=UINT32_MAX && scene_mapped(z,4)){int32_t v;memcpy(&v,z,4);effects[effect_pending].sz=(int16_t)v;effects[effect_pending].bucket=1;}
    effect_pending=UINT32_MAX;
}
int scene_notify_effect_owns(uintptr_t address)
{uint32_t i;if(!running)return 0;for(i=0;i<effect_count;i++)if(effect_polys[i]==address)return 1;return 0;}
void scene_notify_project(const void *out)
{
    SceneEng1View e;uint32_t p,s;effect_pending=UINT32_MAX;if(!running||!scene_live_eng1(&e))return;
    effect_project(&e,out);if(!attached)return;
    if(locate(&e,(const unsigned char *)out-12,&p,&s)){points[p][s].valid=1;camera(points[p][s].xyz);}
}
void scene_notify_matrix(uintptr_t address)
{
    Scope *q;uint32_t i;if(!scene_notify_active()||!depth)return;q=&stack[depth-1];if(!q->valid||q->d.family==1)return;
    if(q->packets==256)fail();q->addresses[q->packets++]=address;
    if(!q->matrix){for(i=0;i<9;i++)q->d.draw.rotation_q12[i]=g_host_gte.rot[i];memcpy(q->d.draw.translation,g_host_gte.trans,12);q->matrix=1;}
    else {for(i=0;i<9;i++)if(q->d.draw.rotation_q12[i]!=g_host_gte.rot[i])q->valid=0;if(memcmp(q->d.draw.translation,g_host_gte.trans,12))q->valid=0;}
}
void scene_notify_material(uintptr_t address,const RendererAc60StateView *s)
{
    uint32_t i;
    if(running)for(i=0;i<effect_count;i++)if(effect_polys[i]==address){int32_t *c=effects[i].clip;effect_seen[i]=1;
        c[0]=s->clip_bounds.left;c[1]=s->clip_bounds.top;c[2]=s->clip_bounds.right-s->clip_bounds.left;c[3]=s->clip_bounds.bottom-s->clip_bounds.top;}
    if(!scene_notify_active())return;
    for(i=0;i<part_count;i++)if(addresses[i]==address){uint32_t j;seen[i]=1;for(j=0;j<draw_count;j++){
        SceneSubmission *d=&draws[j].draw;if(i>=d->first_part&&i-d->first_part<d->part_count){int clip[4]={s->clip_bounds.left,s->clip_bounds.top,s->clip_bounds.right-s->clip_bounds.left,s->clip_bounds.bottom-s->clip_bounds.top};
            if((d->flags&4)&&memcmp(d->clip,clip,16))d->flags|=8;memcpy(d->clip,clip,16);d->flags|=4;break;}
    }}
}
void scene_notify_finish(SceneHostView *host)
{
    uint32_t i,j;if(depth||group_depth)fail();
    for(i=0;i<draw_count;i++){SceneSubmission *d=&draws[i].draw;for(j=0;j<d->part_count;j++)if(!seen[d->first_part+j])d->flags&=~4u;if(d->flags&8)d->flags&=~4u;}
    {uint32_t n=0;for(i=0;i<effect_count;i++){
        /* The effect's own retained packet after consumption: 02500 UV/CLUT/
         * tpage, 02A10 RGB, 02920 x1/x2/y1, 02A80 or zero y2. x1 and y1 must
         * equal 02920's equations on the observed SXY/SZ. */
        const unsigned char *raw=(const unsigned char *)effect_polys[i];SceneEng1EffectTriangle t=effects[i];int16_t x0,y0,x1,y1,x2,d;
        if(!effect_seen[i]||!t.bucket||!scene_mapped(raw,32)||(raw[7]&0xfc)!=0x24)continue;
        memcpy(&x0,raw+8,2);memcpy(&y0,raw+10,2);memcpy(&x1,raw+16,2);memcpy(&y1,raw+18,2);memcpy(&x2,raw+24,2);memcpy(&t.y2,raw+26,2);
        if(x0!=t.screen[0]||y0!=t.screen[1]||y1!=y0||x1!=(int16_t)(x0-t.sz/0x800+2))continue;
        t.dx1=(int16_t)(x1-x0);t.dx2=(int16_t)(x2-x0);d=(int16_t)(t.sz&~3);if(d<0)d=0;else if(d>0x12f8)d=0x12f8;t.bucket=0x4bf-d/4;
        t.color=dword(raw+4);t.material.uv[0]=word(raw+12);t.material.clut=word(raw+14);t.material.uv[1]=word(raw+20);t.material.tpage=word(raw+22);
        t.material.uv[2]=word(raw+28);t.material.flags=(raw[7]&2)?1:0;effects[n++]=t;}
     host->eng1_effects=effects;host->eng1_effect_count=n;effect_count=n;}
    host->eng1_notified=attached;host->eng1_sprites=draws;host->eng1_sprite_count=draw_count;host->eng1_sprite_parts=parts;host->eng1_sprite_part_count=part_count;running=0;
}
int scene_notify_scope_of(uintptr_t address,char *key,size_t bytes)
{
    uint32_t i,best=UINT32_MAX;if(!scene_notify_active())return 0;
    for(i=0;i<range_count;i++)if(address>=ranges[i].begin&&address<ranges[i].end&&(best==UINT32_MAX||ranges[i].begin>=ranges[best].begin))best=i;
    if(best==UINT32_MAX)return 0;
    snprintf(key,bytes,"mode%u/path%u/kind%04x/flags%08x%s/%s",ranges[best].mode,ranges[best].path,ranges[best].kind,(unsigned)ranges[best].flags,
        ranges[best].group?"/group":"",ranges[best].reason?ranges[best].reason:ranges[best].valid?"staged":"dropped");
    return 1;
}
int scene_notify_owns(uintptr_t address)
{uint32_t i;if(!scene_notify_active())return 0;for(i=0;i<part_count;i++)if(addresses[i]==address)return 1;return 0;}
void scene_notify_coverage(SceneCoverageSprites *c)
{
    uint32_t i;memset(c,0,sizeof(*c));c->begins=scope_begins;c->staged_draws=draw_count;c->staged_parts=part_count;
    for(i=0;i<part_count;i++)c->consumed_parts+=seen[i]!=0;
    for(i=0;i<256;i++){c->mode_begins[i]=mode_begins[i];c->mode_drops[i]=mode_begins[i]>mode_staged[i]?mode_begins[i]-mode_staged[i]:0;c->dropped+=c->mode_drops[i];}
}
static int census_draw_matches(const SceneEng1Sprite *staged,const SceneEng1Sprite *published)
{
    const SceneSubmission *a=&staged->draw,*b=&published->draw;
    /* Publication changes generation/owner and maps group_parent to ACTORS.
     * The unique native staging order joins that exact draw without guessing
     * the encoded-parent -> final-index mapping. Other state stays copied. */
    return a->order==b->order&&a->state.pool==b->state.pool&&a->state.slot==b->state.slot&&
        a->state.kind==b->state.kind&&a->state.resource==b->state.resource&&a->state.frame==b->state.frame&&
        a->state.next_frame==b->state.next_frame&&a->draw_path==b->draw_path&&a->part_count==b->part_count&&
        (staged->group_parent==UINT32_MAX)==(published->group_parent==UINT32_MAX)&&staged->group_child==published->group_child;
}
void scene_notify_report(const SceneSnapshot *s,uint32_t sequence)
{
    FILE *f;uint32_t i,j=0,n=0,paired=0,grouped=0,admitted=0,join_misses=0;const SceneEng1Sprite *published=scene_section(s,SCENE_ENG1_SPRITES,sizeof(*published),&n);
    if(!census_path||!*census_path)return;f=fopen(census_path,"a");if(!f)fail();
    for(i=0;i<event_count;i++)events[i].published_draws=events[i].published_parts=0;
    /* Both staging and final section62 preserve increasing draw.order. This
     * also distinguishes repeated frames, mode8 passes and group children. */
    for(i=0;i<n;i++){uint32_t event;admitted++;if(published[i].group_parent!=UINT32_MAX)grouped++;
        while(j<draw_count&&draws[j].draw.order<published[i].draw.order)j++;
        if(j==draw_count||!census_draw_matches(&draws[j],&published[i])){join_misses++;continue;}
        event=draw_events[j];if(event!=UINT32_MAX){events[event].published_draws++;events[event].published_parts+=published[i].draw.part_count;}}
    for(i=0;i<event_count;i++)if(events[i].gate==0&&events[i].actor.next_frame&&(events[i].actor.render_flags&0x8000000u)&&events[i].path==1&&events[i].emitted)paired++;
    fprintf(f,"{\"tick\":%u,\"sequence\":%u,\"epoch\":%u,\"level\":%u,\"begins\":%u,\"dropped_scopes\":%u,\"group_begins\":%u,\"group_children\":%u,\"published\":%u,\"paired_later_calls\":%u,\"group_draws\":%u,\"publication_join_misses\":%u,\"modes\":{",s->tick,sequence,s->epoch,s->level,scope_begins,scope_drops,group_begins,group_children,admitted,paired,grouped,join_misses);
    {int comma=0;for(i=0;i<256;i++)if(mode_begins[i]){fprintf(f,"%s\"%u\":%u",comma?",":"",i,mode_begins[i]);comma=1;}}
    fputs("},\"events\":[",f);for(i=0;i<event_count;i++){CensusEvent *e=&events[i];SceneActor *a=&e->actor;
        fprintf(f,"%s{\"pool\":%u,\"slot\":%u,\"resource\":%u,\"frame\":%u,\"next\":%u,\"flags\":%u,\"mode\":%u,\"path\":%u,\"parent\":%u,\"child\":%u,\"gate\":%d,\"parts\":%u,\"emitted\":%u,\"staged_draws\":%u,\"order_first\":%u,\"order_last\":%u,\"published_draws\":%u,\"published_parts\":%u}",i?",":"",a->pool,a->slot,a->resource,a->frame,a->next_frame,a->render_flags,a->render_mode,e->path,e->parent,e->child,e->gate,e->parts,e->emitted,e->staged_draws,e->order_first,e->order_last,e->published_draws,e->published_parts);}
    fputs("]}\n",f);fclose(f);
}
