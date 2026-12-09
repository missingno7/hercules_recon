/* Typed read-only engine/host state observations. No engine function is called.
 * 2D item fields come from the engine's own HUD/backdrop writer records;
 * the material callback receives host state only, never packet geometry. */
#include "scene_internal.h"
#include "capture.h"
#include "producer.h"
#include "scene_timing.h"
#include "coverage.h"
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
typedef struct ObservedGte {
    short v[3][3];int32_t mac[3][3];short xy[2][3];
    int32_t cx,cy,focal,mac0;short rot[9];int32_t trans[4];
} ObservedGte;
extern ObservedGte g_host_gte;
typedef void (__cdecl *Slot)(void);
static Slot real[250];
enum { CAP=4096 };
static SceneOverlayItem items[CAP];
static uintptr_t item_addresses[CAP],item_frames[CAP];
static uint32_t item_count,sequence;
static SceneSubmission draws[CAP];
static SceneSubmission eng1_draws[CAP];
static uintptr_t eng1_draw_addresses[CAP];
static uint32_t eng1_draw_count;
static uint32_t eng1_path;
static SceneActor draw_owners[CAP];
static SceneActor pre_actors[CAP];
static SceneActorRenderInfo pre_render_info[CAP];
static uint32_t pre_actor_count;
static uint16_t pre_links[CAP]; /* use-table b_02 of each pre-movement (resource, frame) */
static uint32_t draw_count;
static uintptr_t last_draw_primitive;
static const unsigned char *current_actor;
static uint32_t current_pool,current_slot;
static uint32_t current_path;
static uintptr_t pending_hud;
static int pending_eng1;
static const unsigned char *pending_frame;
static int pending_hud_second;
static uintptr_t pending_hud_first;
static uint16_t pending_hud_clut,pending_hud_first_clut;
static SceneEffectiveCamera effective;
static SceneEpoch signals;
static SceneBackdropState backdrop;
static SceneSpriteProjection sprite_projection;
static uintptr_t old_header,old_pools[3],old_focus;
static uintptr_t old_resources[10];
static uint32_t old_layer,old_level,old_tick;
static uint32_t old_x[3][65536];
static uint8_t old_live[3][65536];
static int installed,started;
static uint32_t clear_observed,clear_index;
/* ENG1 frame submits (host slot 0x164, EXE AC60) completed in this dispatch,
 * and the item/submission counts staged when the last one returned. */
static uint32_t submits_done,mark_items,mark_eng1_draws;
typedef struct Eng1BackdropCandidate {
    uintptr_t address,frame;
    int32_t camera_x;
    uint32_t color;
    uint16_t clut;
    int valid;
    SceneEng1BackdropAnchor anchor;
} Eng1BackdropCandidate;
static Eng1BackdropCandidate eng1_backdrop_candidates[2]; /* B80,580 */
static SceneEng1BackdropAnchor eng1_backdrop_anchors[2];
static uint32_t eng1_backdrop_anchor_count;
static uint32_t read32(const void *p){uint32_t x;memcpy(&x,p,4);return x;}
static int16_t read16(const void *p){int16_t x;memcpy(&x,p,2);return x;}
static void overflow(void){fputs("L2 scene: observation capacity exceeded\n",stderr);exit(2);}
static SceneOverlayItem *item(uintptr_t p,const unsigned char *frame,uint32_t kind)
{
    SceneOverlayItem *x;if(item_count==CAP)overflow();
    x=&items[item_count];memset(x,0,sizeof(*x));item_addresses[item_count]=p;item_frames[item_count]=(uintptr_t)frame;
    item_count++;x->kind=kind;x->order=++sequence;x->ot_slot=UINT32_MAX;x->clip[2]=320;x->clip[3]=240;return x;
}
static void sprite_item(uintptr_t address,const unsigned char *frame,uint32_t kind)
{
    const unsigned char *p=(const unsigned char *)address;SceneOverlayItem *x=item(address,frame,kind);
    int w=read16(p+16),h=read16(p+18);uint32_t u=p[12],v=p[13];
    x->xywh[0]=read16(p+8);x->xywh[1]=read16(p+10);x->xywh[2]=w;x->xywh[3]=h;x->color=read32(p+4)&0xffffff;
    x->material.clut=(uint16_t)read16(p+14);x->material.flags=(p[7]&2)?1:0;
    x->material.uv[0]=(uint16_t)(u|(v<<8));x->material.uv[1]=(uint16_t)((uint8_t)(u+w-1)|(v<<8));
    x->material.uv[2]=(uint16_t)(u|((uint8_t)(v+h-1)<<8));x->material.uv[3]=(uint16_t)((uint8_t)(u+w-1)|((uint8_t)(v+h-1)<<8));
    /* Native 250F0 right group: panel (88,0), right icon (18,38),
     * and gauge column C8. The variable-length bar cap stays left-anchored. */
    if(kind==SCENE_UI_HUD)x->anchor=(u==0x88 && v==0 && w==64 && h==31) ||
        (u==0x18 && v==0x38 && w==24 && h==24) || (u==0xc8 && v<0x20 && w==24)?2:1;
}
static int eng1_backdrop_gate(int32_t camera_x,int32_t anchor)
{
    uint32_t delta=((uint32_t)anchor-(uint32_t)camera_x+64u)&4095u;
    return delta>=1024 && delta<=3072;
}
static void eng1_backdrop_project(const SceneEng1View *e,const short *out)
{
    const unsigned char *actor=e->pools[2];Eng1BackdropCandidate *c;
    int32_t x;uint32_t i;
    if(e->backdrop.kind!=6 || !actor)return;
    x=(int32_t)read32(actor);
    if(x!=0x0b800000 && x!=0x05800000)return;
    if(read32(actor+4)!=0x03000000 || read32(actor+8)!=0)return;
    /* 1F04A writes a stack pair, never an owner+0C. A source pose alone is
     * not provenance: the later exact frame70 prefix must confirm this P. */
    for(i=0;i<3;i++)if(e->pools[i]){
        uintptr_t at=(uintptr_t)out,base=(uintptr_t)e->pools[i];
        if(at>=base && at-base<(uint64_t)e->limits[i]*e->strides[i])return;
    }
    if((const unsigned char *)out==actor+12)return; /* reserved alt0 too */
    c=&eng1_backdrop_candidates[x==0x0b800000?0:1];memset(c,0,sizeof(*c));
    c->address=(uintptr_t)e->primitive;c->frame=(uintptr_t)e->frame;
    c->camera_x=e->parallax_x;c->color=e->backdrop.color;c->clut=e->backdrop.clut;
    c->anchor.source_anchor=x>>16;c->anchor.flags=1;
    for(i=0;i<3;i++)c->anchor.camera[i]=g_host_gte.mac[i][0];
    c->anchor.projection[0]=g_host_gte.cx;c->anchor.projection[1]=g_host_gte.cy;c->anchor.projection[2]=g_host_gte.focal;
    c->anchor.actual_xy[0]=out[0];c->anchor.actual_xy[1]=out[1];c->valid=1;
}
static void eng1_backdrop_material(uintptr_t address,const RendererAc60StateView *state)
{
    SceneEng1View e;Eng1BackdropCandidate *matched=NULL;uintptr_t node;
    uint32_t i,j,count=0;uint16_t page;
    if(!scene_live_eng1(&e) || e.backdrop.kind!=6 || !e.frame)return;
    /* 1EFA0's final stores make this particular frame-owned E1 the OT1
     * head. Only its at-most-two-record known writer prefix is inspected. */
    if(read32(e.frame+0x8c)!=(uintptr_t)(e.frame+0x70) || e.frame[0x77]!=0xe1 ||
       (read32(e.frame+0x74)&0x1ff)!=0x9c)return;
    node=read32(e.frame+0x70);
    for(i=0;i<2;i++){
        uint32_t index=1-i;int32_t source=index?0x580:0xb80;
        Eng1BackdropCandidate *c=&eng1_backdrop_candidates[index];const unsigned char *p;
        int32_t delta;uint8_t u;
        if(!eng1_backdrop_gate(e.parallax_x,source))continue;
        if(!c->valid || c->frame!=(uintptr_t)e.frame || c->camera_x!=e.parallax_x ||
           c->anchor.source_anchor!=source || node!=c->address)return;
        p=(const unsigned char *)c->address;
        delta=(int32_t)((uint32_t)c->camera_x-(uint32_t)source);u=(uint8_t)(100-delta/8);
        if(p[7]!=0x64 || read16(p+8)!=(int16_t)(c->anchor.actual_xy[0]-56) || read16(p+10)!=0 ||
           read16(p+16)!=80 || read16(p+18)!=204 || p[12]!=u || p[13]!=0 ||
           (uint16_t)read16(p+14)!=c->clut || (read32(p+4)&0xffffff)!=(c->color&0xffffff))return;
        if(address==c->address)matched=c;
        node=read32(p);count++;
    }
    if(!matched || !count)return;
    page=(uint16_t)(state->page.page_selector|(state->page.page_mode<<5)|(state->page.alternate_bank?0x180:0));
    /* E1 normalizes away unused bit7: source9C becomes selector1C, mode0. */
    if(page!=0x1c)return;
    for(j=0;j<eng1_backdrop_anchor_count;j++)if(item_addresses[eng1_backdrop_anchors[j].overlay]==address)return;
    if(eng1_backdrop_anchor_count==2)overflow();
    j=eng1_backdrop_anchor_count++;
    eng1_backdrop_anchors[j]=matched->anchor;eng1_backdrop_anchors[j].overlay=item_count;eng1_backdrop_anchors[j].flags=7;
    sprite_item(address,e.frame,SCENE_UI_BACKDROP);
    items[item_count-1].ot_slot=1;items[item_count-1].flags|=1;
    /* The common material loop immediately below supplies actual page,
     * clip and dispatch order to this newly identified known2D item. */
}
/* Only 33420's identified HUD writer uses this paired CLUT sequence. Its
 * rectangles are source records, not inferred world/projected FT4s. */
/* 33420 fade passes. A zero-width/height panel item (e.g. an empty bar at
 * x=208, w=0, during the level-start fade) is still the same two packets;
 * the classic rasterizer draws no pixel and modern counts it hud_empty. */
static int hud_fade_quad(const unsigned char *p,uint16_t page,uint16_t clut)
{
    int x0=read16(p+8),y0=read16(p+10),x1=read16(p+16),y1=read16(p+26);
    return p[7]==0x2e && (uint16_t)read16(p+22)==page &&
        (uint16_t)read16(p+14)==clut && x1>=x0 && y1>=y0 &&
        read16(p+24)==x0 && read16(p+32)==x1 &&
        read16(p+18)==y0 && read16(p+34)==y1;
}
static void hud_fade_item(uintptr_t address,const unsigned char *frame)
{
    const unsigned char *p=(const unsigned char *)address;unsigned i;
    SceneOverlayItem *x=item(address,frame,SCENE_UI_HUD);
    x->xywh[0]=read16(p+8);x->xywh[1]=read16(p+10);
    x->xywh[2]=read16(p+16)-x->xywh[0];x->xywh[3]=read16(p+26)-x->xywh[1];
    x->color=read32(p+4)&0xffffff;x->anchor=x->xywh[0]>=160?2:1;
    x->material.clut=(uint16_t)read16(p+14);x->material.tpage=(uint16_t)read16(p+22);x->material.flags=1;
    /* FT4 endpoint UVs are U+width/V+height, unlike SPRT's last texel. */
    for(i=0;i<4;i++)x->material.uv[i]=(uint16_t)read16(p+12+i*8);
}
static int flush_hud(void)
{
    int result=0;
    if(pending_hud){
        const unsigned char *p=(const unsigned char *)pending_hud;
        if(pending_eng1 && pending_hud_second){
            const unsigned char *first=(const unsigned char *)pending_hud_first;unsigned i;
            if(first && hud_fade_quad(first,0x1a0,pending_hud_first_clut) && hud_fade_quad(p,0x1c0,pending_hud_clut)){
                /* Both passes share the exact authored rectangle/UVs. Admit
                 * them together, then require actual OT/material observation. */
                for(i=0;i<4;i++)if(memcmp(first+8+i*8,p+8+i*8,6))break;
                if(i==4){hud_fade_item(pending_hud_first,pending_frame);hud_fade_item(pending_hud,pending_frame);result=2;}
            }
        }else if(!pending_eng1 || (p[7]&0xfd)==0x64){
            sprite_item(pending_hud,pending_frame,SCENE_UI_HUD);
            if(pending_eng1)items[item_count-1].anchor=read16(p+8)>=160?2:1;
        }else if(hud_fade_quad(p,0x1a0,pending_hud_clut)){
            result=1; /* Hold first pass until the next known CLUT boundary. */
        }
        pending_hud=0;pending_eng1=0;
    }
    pending_hud_second=0;pending_hud_first=0;return result;
}
static int locate_actor(const SceneEngineView *v,const unsigned char *p,uint32_t *pool,uint32_t *slot)
{
    uint32_t i;uintptr_t at=(uintptr_t)p;
    for(i=0;i<3;i++){
        uintptr_t base=(uintptr_t)v->pools[i];uint64_t size=(uint64_t)v->limits[i]*v->strides[i];
        if(base && at>=base && at-base<size && (at-base)%v->strides[i]==0){*pool=i;*slot=(uint32_t)((at-base)/v->strides[i]);return 1;}
    }return 0;
}
static void latch_camera(const SceneEngineView *v)
{
    int yaw=v->view->yaw;int32_t c=v->sine[yaw&4095],s=v->sine[(yaw-1024)&4095];
    memset(&effective,0,sizeof(effective));memcpy(effective.view,v->view,36);effective.height=v->height;effective.active_layer=v->layer;
    sprite_projection=v->sprite_projection;
    effective.center_x=g_host_gte.cx;effective.center_y=g_host_gte.cy;effective.focal=g_host_gte.focal;
    effective.flags=1;effective.simulation_tick=read32(v->context+0x38);
    /* Algebraic factoring of the native 20B60/21200/24BB0 camera. The
     * native path uses per-track matrices and rounded translations; this
     * continuous world basis is valid for its observed zero-pitch view. */
    if(v->view->pitch==0){
        effective.flags|=2;effective.rotation_q12[0]=2*c;effective.rotation_q12[2]=-2*s;
        effective.rotation_q12[4]=8192;effective.rotation_q12[6]=2*s;effective.rotation_q12[8]=2*c;
        effective.translation[0]=(float)(-2.0*(c*(v->view->x/4096.0)-s*(v->view->z/4096.0))/4096.0);
        effective.translation[1]=(float)(-2.0*v->view->y);
        effective.translation[2]=(float)(-2.0*(s*(v->view->x/4096.0)+c*(v->view->z/4096.0))/4096.0+2.0*v->height);
    }
}
#define F(n,t) ((t)real[n])
static void __cdecl focal(int32_t value)
{
    SceneEngineView v;F(175,void(__cdecl *)(int32_t))(value);
    if(started && scene_live_view(&v)){latch_camera(&v);scene_identity_poll(&v);signals.lifecycle_samples++;}
    if(started && scene_live_view(&v)){
        uint32_t pool,slot;pre_actor_count=0;
        for(pool=0;pool<3;pool++)if(v.pools[pool])for(slot=0;slot<v.limits[pool];slot++){
            const unsigned char *p=v.pools[pool]+slot*v.strides[pool];
            if(read16(p+0x2e)){
                SceneActorRenderInfo *info;if(pre_actor_count==CAP)overflow();scene_read_actor(p,pool,slot,&pre_actors[pre_actor_count]);
                info=&pre_render_info[pre_actor_count];info->actor=pre_actor_count;info->screen[0]=read16(p+12);info->screen[1]=read16(p+14);info->native_depth=read16(p+16);
                info->simulation_flags=read32(p+0x50);info->status=p[0x1f];info->shade_scale=(uint16_t)read16(p+0x4a);info->shade_weight=p[0x24];
                {const SceneActor *a=&pre_actors[pre_actor_count];pre_links[pre_actor_count]=0xffff;
                 if(a->resource<10 && v.resources && v.resources[a->resource].references && a->frame<=v.resources[a->resource].entry_count)pre_links[pre_actor_count]=(uint16_t)v.resources[a->resource].references[a->frame][1];}
                pre_actor_count++;
            }
        }
    }
}
static int __cdecl clut(int x,int y)
{
    SceneEngineView v;int result,flushed;uintptr_t previous=pending_hud;
    const unsigned char *frame=pending_frame;uint16_t previous_clut=pending_hud_clut;
    flushed=flush_hud();result=F(122,int(__cdecl *)(int,int))(x,y);
    if(started && x==0x160 && y==0x26 && flushed==1){
        SceneEng1View e;if(scene_live_eng1(&e) && (uintptr_t)e.primitive==previous && e.frame==frame){
            /* 335F1 is called after each pass. 73484 stays at the first
             * record until 3360E; the final CLUT26 must not arm a third. */
            pending_hud_first=previous;pending_hud_first_clut=previous_clut;
            pending_hud=previous+0x28;pending_frame=frame;pending_eng1=1;pending_hud_second=1;pending_hud_clut=(uint16_t)result;
        }
        return result;
    }
    if(started && x==0x160 && y>=0x20 && y<=0x24 && scene_live_view(&v)){
        pending_hud=(uintptr_t)v.primitive;pending_frame=v.frame;
    }else if(started && x==0x160 && y>=0x20 && y<=0x25){
        SceneEng1View e;if(scene_live_eng1(&e)){pending_hud=(uintptr_t)e.primitive;pending_frame=e.frame;pending_eng1=1;pending_hud_clut=(uint16_t)result;}
    }return result;
}
static void __cdecl sprite(void *p)
{
    SceneEngineView v;flush_hud();F(188,void(__cdecl *)(void *))(p);
    if(started && scene_live_view(&v) && p==v.primitive){
        sprite_item((uintptr_t)p,v.frame,SCENE_UI_BACKDROP);backdrop.kind=v.backdrop_kind;backdrop.color=v.color;
        backdrop.scroll_x=((v.view->yaw>>1)+(v.follow[2]>>4))&511;
        if(!read16((unsigned char *)p+8))backdrop.scroll_y=read16((unsigned char *)p+10);
    }
}
static void __cdecl draw_mode(void *p,uint32_t a,uint32_t b,uint32_t page,uint32_t extra)
{
    SceneEngineView v;flush_hud();F(171,void(__cdecl *)(void *,uint32_t,uint32_t,uint32_t,uint32_t))(p,a,b,page,extra);
    if(started && scene_live_view(&v)){SceneOverlayItem *x=item((uintptr_t)p,v.frame,SCENE_UI_PAGE);x->material.tpage=(uint16_t)page;}
}
static void __cdecl draw_area(void *p,const int16_t *rect)
{
    SceneEngineView v;flush_hud();F(169,void(__cdecl *)(void *,const int16_t *))(p,rect);
    if(started && scene_live_view(&v)){
        SceneOverlayItem *x=item((uintptr_t)p,v.frame,SCENE_UI_CLIP);uint32_t i;
        for(i=0;i<4;i++)x->clip[i]=rect[i];x->clip[1]&=255;
        if(v.band_active && (rect==v.band_rects[0] || rect==v.band_rects[1])){
            uint32_t band=rect==v.band_rects[1];backdrop.active_band=1;x->flags|=2;
            for(i=0;i<4;i++)backdrop.band[band][i]=rect[i];backdrop.band[band][1]&=255;
        }
    }
}
static int terrain_pending; /* see terrain_xy */
static void screen_observe(short *out);
static void __cdecl screen(short *out)
{uint64_t start;F(114,void(__cdecl *)(short *))(out);start=scene_time_now();screen_observe(out);scene_time_add(SCENE_TIME_NOTIFY,start);}
static void screen_observe(short *out)
{
    terrain_pending=0;
    SceneEngineView v;const unsigned char *actor=(const unsigned char *)out-12;
    scene_notify_project(out);
    if(started && scene_live_view(&v)){
        uint32_t pool,slot;
        if(locate_actor(&v,actor,&pool,&slot)){current_actor=actor;current_pool=pool;current_slot=slot;}
        else if(actor==v.scratch_actor){current_actor=actor;current_pool=3;current_slot=0;}
    }else if(started){
        SceneEng1View e;if(scene_live_eng1(&e)){
            uint32_t pool,slot;
            eng1_backdrop_project(&e,out);
            /* 30A20/30790 ask114 for the fourth corner after117. It is not
             * a new owner projection. Keep only the exact observed FT4 span. */
            if(eng1_draw_count && (uintptr_t)out==eng1_draw_addresses[eng1_draw_count-1]+eng1_draws[eng1_draw_count-1].observed_parts*40-8)return;
            current_actor=NULL;
            if(!e.unsafe_submissions)for(pool=0;pool<3;pool++)if(e.pools[pool])for(slot=0;slot<e.limits[pool];slot++){
                const unsigned char *p=e.pools[pool]+slot*e.strides[pool];
                if(p==actor && !(pool==2&&slot==0) && read16(p+0x2e) && !(read32(p+0x54)&0x60800000u)){
                    current_actor=p;current_pool=pool;current_slot=slot;
                }
            }
        }
    }
}
/* Slot120 (title_0c840, SZ store). Only 02920 reads it right after a
 * slot114 projection into an effect poly; see scene_notify_depth. */
static int __cdecl depth_z(void *z)
{int r=F(120,int(__cdecl *)(void *))(z);if(started)scene_notify_depth(z);return r;}
static void __cdecl rotation(void *matrix)
{
    SceneEngineView v;F(108,void(__cdecl *)(void *))(matrix);terrain_pending=0;
    if(started && scene_live_view(&v))current_path=matrix==v.billboard_matrix?2:1;
    else if(started){SceneEng1View e;if(scene_live_eng1(&e))eng1_path=matrix==e.floor_matrix?2:1;}
}
static uint32_t expected_parts(const SceneEngineView *v,const SceneActor *a)
{
    const ActorResource *r;const unsigned char *base;uint32_t descriptor;
    if(a->resource>=10)return 0;r=v->resources+a->resource;
    if(!r->references || a->frame>r->entry_count)return 0;
    base=(const unsigned char *)r->references+4*(r->entry_count+1)+4;descriptor=read32(base+a->frame*4);
    return descriptor?base[descriptor>>8]:0;
}
/* Coverage only: ENG1 2DF20 loads each face's three screen XY through
 * slot100 (B6B0) before NCLIP; a surviving face then calls slot117 (FT4 XY,
 * title_0c820) or slot119 (GT4 XY, 2c790). Only 2DF20 calls slots 100/119
 * from ENG1, so the next 117/119 after 100 is a terrain packet. */
static void __cdecl terrain_xy(uint32_t a,uint32_t b,uint32_t c)
{F(100,void(__cdecl *)(uint32_t,uint32_t,uint32_t))(a,b,c);terrain_pending=started&&scene_coverage_enabled()&&scene_live_engine()==1;}
static void __cdecl packet_gt4(unsigned char *p)
{F(119,void(__cdecl *)(unsigned char *))(p);if(terrain_pending){terrain_pending=0;scene_coverage_terrain(p);}}
/* Coverage only: in ENG1 only 31540 calls slot118 (title_0c830, three face
 * SXY into its packet). A 31540 face also loads slot100 for its NCLIP, so a
 * pending terrain mark ends here (and at the next slot108 matrix install). */
static int __cdecl packet_xy3(unsigned char *p)
{int r=F(118,int(__cdecl *)(unsigned char *))(p);terrain_pending=0;
 if(started&&scene_coverage_enabled()&&scene_live_engine()==1)scene_coverage_object_face(p);return r;}
static void packet3_observe(unsigned char *p);
static void __cdecl packet3(unsigned char *p)
{uint64_t start;F(117,void(__cdecl *)(unsigned char *))(p);if(terrain_pending){terrain_pending=0;scene_coverage_terrain(p);}
 start=scene_time_now();packet3_observe(p);scene_time_add(SCENE_TIME_NOTIFY,start);}
static void packet3_observe(unsigned char *p)
{
    SceneEngineView v;
    if(started && scene_notify_active()){scene_notify_matrix((uintptr_t)p);return;}
    if(started && current_actor){
        SceneEng1View e;if(scene_live_eng1(&e) && !e.unsafe_submissions && (p[7]&0xfc)==0x2c){
            SceneActor a;uint32_t path=eng1_path,expected=0;const ActorResource *r;SceneSubmission *s;
            scene_read_actor(current_actor,current_pool,current_slot,&a);
            if((a.render_mode!=5 && path!=2)||a.resource>=81)return;
            r=e.resources+a.resource;
            if(r->references && a.frame && a.frame<=r->entry_count){const unsigned char *base=(const unsigned char *)r->references+4*(r->entry_count+1)+4;uint32_t d=read32(base+a.frame*4);if(d)expected=base[d>>8];}
            if(!expected)return;
            if(eng1_draw_count){s=&eng1_draws[eng1_draw_count-1];
                if(eng1_draw_addresses[eng1_draw_count-1]+s->observed_parts*40==(uintptr_t)p && s->state.pool==a.pool && s->state.slot==a.slot && s->state.resource==a.resource && s->state.frame==a.frame && s->state.cache_cell==a.cache_cell && s->draw_path==path && s->color==read32(p+4) && s->observed_parts<expected && !memcmp(s->translation,g_host_gte.trans,12)){
                    uint32_t i;int same=1;for(i=0;i<9;i++)if(s->rotation_q12[i]!=g_host_gte.rot[i])same=0;
                    if(same){s->observed_parts++;return;}
                }
            }
            if(eng1_draw_count==CAP)overflow();s=&eng1_draws[eng1_draw_count];memset(s,0,sizeof(*s));eng1_draw_addresses[eng1_draw_count++]=(uintptr_t)p;
            s->state=a;s->owner_actor=UINT32_MAX;s->order=++sequence;s->flags=1;s->color=read32(p+4);s->draw_path=path;s->observed_parts=1;
            {uint32_t i;for(i=0;i<9;i++)s->rotation_q12[i]=g_host_gte.rot[i];}
            memcpy(s->translation,g_host_gte.trans,12);s->screen[0]=read16(current_actor+12);s->screen[1]=read16(current_actor+14);s->native_depth=read16(current_actor+16);
            s->model_y_offset=read16(current_actor+0x26);s->clip[2]=320;s->clip[3]=240;
            return;
        }
    }
    if(started && current_actor && scene_live_view(&v) && current_actor[0x22] && (p[7]&0xfc)==0x2c){
        SceneSubmission *s;SceneActor a;uint32_t i,path;
        if(draw_count==CAP)overflow();scene_read_actor(current_actor,current_pool,current_slot,&a);
        path=a.render_mode==5 && (read32(p+4)>>24)==0x2c?1:current_path;
        if(draw_count && last_draw_primitive+40==(uintptr_t)p){
            SceneSubmission *last=&draws[draw_count-1];int same=last->state.pool==a.pool && last->state.slot==a.slot &&
                last->state.frame==a.frame && last->state.resource==a.resource && last->state.cache_cell==a.cache_cell && last->color==read32(p+4) &&
                last->draw_path==path && last->observed_parts<expected_parts(&v,&a);
            for(i=0;i<9;i++)if(last->rotation_q12[i]!=g_host_gte.rot[i])same=0;
            if(memcmp(last->translation,g_host_gte.trans,12))same=0;
            if(same){last->observed_parts++;last_draw_primitive=(uintptr_t)p;return;}
        }
        s=&draws[draw_count];memset(s,0,sizeof(*s));s->state=a;s->owner_actor=UINT32_MAX;s->order=++sequence;
        s->color=read32(p+4);s->flags=1;for(i=0;i<9;i++)s->rotation_q12[i]=g_host_gte.rot[i];
        s->draw_path=path;s->observed_parts=1;s->screen[0]=read16(current_actor+12);s->screen[1]=read16(current_actor+14);s->native_depth=read16(current_actor+16);
        s->model_y_offset=read16(current_actor+0x26);
        memcpy(s->translation,g_host_gte.trans,12);s->clip[2]=320;s->clip[3]=240;
        if(v.clip_rects){for(i=0;i<4;i++)s->clip[i]=v.clip_rects[i];s->clip[1]&=255;}
        if(effective.flags&2){
            double r0=effective.rotation_q12[0]/4096.0,r2=effective.rotation_q12[6]/4096.0,norm=r0*r0+r2*r2;
            double x=s->translation[0]-effective.translation[0],z=s->translation[2]-effective.translation[2];
            if(norm){s->world[0]=(float)((r0*x+r2*z)/norm);s->world[1]=(s->translation[1]-effective.translation[1])/2;
                s->world[2]=(float)((-r2*x+r0*z)/norm);s->flags|=2;}
        }
        draw_owners[draw_count]=a;draw_count++;last_draw_primitive=(uintptr_t)p;
    }
}
static int __cdecl allocate(void **owner,uint32_t bytes,uint32_t align)
{
    SceneEngineView v;int result=F(30,int(__cdecl *)(void **,uint32_t,uint32_t))(owner,bytes,align);
    scene_producer_allocate(owner,(void *)(uintptr_t)(uint32_t)result,bytes);
    if(started && scene_live_view(&v)){
        scene_identity_poll(&v);signals.lifecycle_samples++;
        if(owner==v.header_owner)signals.reasons|=SCENE_EPOCH_HEADER;
    }return result;
}
static int __cdecl release(void *p)
{
    SceneEngineView v;
    scene_producer_free(p);
    /* A pool may be released here. Observe before forwarding; its owning
     * pointer cell is cleared by engine code only after this call returns. */
    if(started && scene_live_view(&v)){scene_identity_poll(&v);signals.lifecycle_samples++;}
    return F(16,int(__cdecl *)(void *))(p);
}
static void *__cdecl shrink(void *p,uint32_t a,uint32_t b,uint32_t discard)
{
    scene_producer_shrink(p,discard!=0);
    return F(40,void *(__cdecl *)(void *,uint32_t,uint32_t,uint32_t))(p,a,b,discard);
}
static int __cdecl pool_reset(int address)
{scene_producer_forget();return F(41,int(__cdecl *)(int))(address);}
static int __cdecl upload(const void *r,const void *p)
{scene_producer_upload(r,p);return F(129,int(__cdecl *)(const void *,const void *))(r,p);}
static int __cdecl upload_page(unsigned char *p,int tp,int abr,int x,int y,int w,int h)
{
    int16_t r[4]={(int16_t)x,(int16_t)y,(int16_t)w,(int16_t)h};scene_producer_upload(r,p);
    return F(130,int(__cdecl *)(unsigned char *,int,int,int,int,int,int))(p,tp,abr,x,y,w,h);
}
/* A dispatch can present more than one ENG1 frame (restart 060F9 after the
 * iteration's submit, then 1F320 and a new iteration). Only the last submit
 * remains presented when the snapshot is taken. Before each later submit,
 * drop what was staged before the previous submit returned; those packets
 * were consumed by the earlier frame. See scene_notify_submit_begin. */
static void submit_boundary(void)
{
    uint32_t i,j;
    if(!submits_done)return;
    memmove(items,items+mark_items,(item_count-mark_items)*sizeof(items[0]));
    memmove(item_addresses,item_addresses+mark_items,(item_count-mark_items)*sizeof(item_addresses[0]));
    memmove(item_frames,item_frames+mark_items,(item_count-mark_items)*sizeof(item_frames[0]));item_count-=mark_items;
    for(i=j=0;i<eng1_backdrop_anchor_count;i++)if(eng1_backdrop_anchors[i].overlay>=mark_items){
        eng1_backdrop_anchors[j]=eng1_backdrop_anchors[i];eng1_backdrop_anchors[j++].overlay-=mark_items;}
    eng1_backdrop_anchor_count=j;
    memmove(eng1_draws,eng1_draws+mark_eng1_draws,(eng1_draw_count-mark_eng1_draws)*sizeof(eng1_draws[0]));
    memmove(eng1_draw_addresses,eng1_draw_addresses+mark_eng1_draws,(eng1_draw_count-mark_eng1_draws)*sizeof(eng1_draw_addresses[0]));
    eng1_draw_count-=mark_eng1_draws;mark_items=mark_eng1_draws=0;
    scene_notify_submit_begin();scene_coverage_supersede();
}
static int __cdecl submit(void *table)
{
    int r,eng1=started&&scene_live_engine()==1;
    if(eng1)submit_boundary();
    r=F(89,int(__cdecl *)(void *))(table);
    if(eng1){submits_done++;mark_items=item_count;mark_eng1_draws=eng1_draw_count;scene_notify_submit_end();}
    return r;
}
static int __cdecl reset(int value)
{
    SceneEngineView v;int r=F(59,int(__cdecl *)(int))(value);
    if(started && value==4 && scene_live_view(&v) && read32(v.context+0x38)==0){
        signals.reasons|=SCENE_EPOCH_RESTART;
        item_count=draw_count=pre_actor_count=0;pending_hud=last_draw_primitive=0;current_actor=NULL;memset(&effective,0,sizeof(effective));
        pending_eng1=pending_hud_second=0;pending_hud_first=0;
    }
    return r;
}
void scene_observe_install(void *table)
{
    uintptr_t *slots=table;
    scene_producer_start((void *)slots[2],slots[3]);
#define WRAP(n,f) do{real[n]=(Slot)slots[n];slots[n]=(uintptr_t)(f);}while(0)
    WRAP(122,clut);WRAP(188,sprite);WRAP(171,draw_mode);WRAP(169,draw_area);
    WRAP(175,focal);WRAP(108,rotation);WRAP(114,screen);WRAP(117,packet3);WRAP(30,allocate);WRAP(16,release);WRAP(59,reset);
    WRAP(129,upload);WRAP(130,upload_page);WRAP(89,submit);WRAP(40,shrink);WRAP(41,pool_reset);WRAP(100,terrain_xy);WRAP(119,packet_gt4);WRAP(118,packet_xy3);WRAP(120,depth_z);
#undef WRAP
    installed=1;
}
void scene_observe_begin(void)
{
    scene_notify_begin();scene_coverage_begin();
    clear_observed=0;
    eng1_draw_count=0;eng1_path=0;
    item_count=draw_count=pre_actor_count=sequence=0;pending_hud=last_draw_primitive=0;current_actor=NULL;started=installed;memset(&backdrop,0,sizeof(backdrop));
    pending_eng1=pending_hud_second=0;pending_hud_first=0;
    memset(eng1_backdrop_candidates,0,sizeof(eng1_backdrop_candidates));eng1_backdrop_anchor_count=0;
    signals.reasons=0;signals.lifecycle_samples=0;submits_done=mark_items=mark_eng1_draws=0;
}
void scene_observe_engine(void)
{
    pending_hud=0;pending_eng1=pending_hud_second=0;pending_hud_first=0;
    memset(eng1_backdrop_candidates,0,sizeof(eng1_backdrop_candidates));eng1_backdrop_anchor_count=0;
    memset(&effective,0,sizeof(effective));old_header=old_focus=old_pools[0]=old_pools[1]=old_pools[2]=0;
    memset(old_live,0,sizeof(old_live));
    memset(old_resources,0,sizeof(old_resources));
    old_tick=0;signals.reasons|=SCENE_EPOCH_ENGINE;submits_done=mark_items=mark_eng1_draws=0;
}
static void material_observe(renderer_raw32 address,const RendererAc60StateView *s);
void scene_l2_material_state(renderer_raw32 address,const RendererAc60StateView *s)
{uint64_t start;if(!started)return;start=scene_time_now();material_observe(address,s);scene_time_add(SCENE_TIME_NOTIFY,start);}
static void material_observe(renderer_raw32 address,const RendererAc60StateView *s)
{
    uint32_t i,owner=SCENE_COVERAGE_UNATTRIBUTED;
    scene_notify_material(address,s);
    eng1_backdrop_material(address,s);
    if(scene_coverage_enabled()&&scene_notify_owns(address))owner=SCENE_COVERAGE_SPRITE_NOTICE;
    else if(scene_coverage_enabled()&&scene_notify_effect_owns(address))owner=SCENE_COVERAGE_EFFECT;
    for(i=0;i<item_count;i++)if(item_addresses[i]==address){
        SceneOverlayItem *x=&items[i];x->material.tpage=(uint16_t)(s->page.page_selector|(s->page.page_mode<<5)|(s->page.alternate_bank?0x180:0));
        x->order=s->dispatch_sequence;x->flags|=4;
        x->clip[0]=s->clip_bounds.left;x->clip[1]=s->clip_bounds.top;
        x->clip[2]=s->clip_bounds.right-s->clip_bounds.left;x->clip[3]=s->clip_bounds.bottom-s->clip_bounds.top;
        if(owner==SCENE_COVERAGE_UNATTRIBUTED)owner=x->kind==SCENE_UI_HUD?SCENE_COVERAGE_HUD:x->kind==SCENE_UI_BACKDROP?SCENE_COVERAGE_BACKDROP_ITEM:SCENE_COVERAGE_OVERLAY_OTHER;
    }
    for(i=0;i<eng1_draw_count;i++){
        SceneSubmission *d=&eng1_draws[i];uintptr_t at=address,first=eng1_draw_addresses[i];
        if(at>=first && at-first<d->observed_parts*40 && (at-first)%40==0){
            d->flags|=4;d->clip[0]=s->clip_bounds.left;d->clip[1]=s->clip_bounds.top;
            d->clip[2]=s->clip_bounds.right-s->clip_bounds.left;d->clip[3]=s->clip_bounds.bottom-s->clip_bounds.top;
            if(owner==SCENE_COVERAGE_UNATTRIBUTED)owner=SCENE_COVERAGE_SUBMISSION;
        }
    }
    if(scene_coverage_enabled())scene_coverage_packet(owner,(const void *)(uintptr_t)address);
}
void scene_l2_clear(unsigned int index){if(started){clear_observed=1;clear_index=index;}}
void scene_observe_finish(SceneHostView *host)
{
    SceneEngineView v;uint32_t i,bucket;flush_hud();
    if(!scene_live_view(&v))return;
    for(i=0;i<item_count;i++){
        uintptr_t frame=item_frames[i],target=item_addresses[i];
        for(bucket=0;bucket<2048;bucket++){
            uintptr_t node=read32((void *)(frame+0x88+bucket*4));unsigned guard=0;
            while(node && !(node>=frame+0x88 && node<=frame+0x2088) && ++guard<8192){
                if(node==target){items[i].ot_slot=bucket;items[i].flags|=1;break;}node=read32((void *)node);
            }
            if(items[i].flags&1)break;
        }
    }
    if(old_header && old_header!=(uintptr_t)v.header)signals.reasons|=SCENE_EPOCH_HEADER;
    for(i=0;i<3;i++){if(old_header && old_pools[i]!=(uintptr_t)v.pools[i])signals.reasons|=SCENE_EPOCH_POOL;old_pools[i]=(uintptr_t)v.pools[i];}
    if(old_header && old_focus!=(uintptr_t)v.focus)signals.reasons|=SCENE_EPOCH_FOCUS;
    if(old_header && old_layer!=(uint32_t)v.layer)signals.reasons|=SCENE_EPOCH_LAYER;
    if(old_header && (old_level!=v.context[0] || read32(v.context+0x38)<old_tick))signals.reasons|=SCENE_EPOCH_RESTART;
    if(old_tick==UINT32_MAX && read32(v.context+0x38)==0)signals.reasons|=SCENE_EPOCH_WRAP;
    for(i=0;i<10;i++){
        uintptr_t ref=(uintptr_t)v.resources[i].references;
        if(old_header && old_resources[i]!=ref)signals.reasons|=SCENE_EPOCH_RESOURCE;old_resources[i]=ref;
    }
    for(i=0;i<3;i++)if(v.pools[i]){
        uint32_t slot;for(slot=0;slot<v.limits[i];slot++){
            const unsigned char *p=v.pools[i]+slot*v.strides[i];uint32_t x=read32(p);int live=read16(p+0x2e)!=0;
            if(v.wrap_enabled && live && old_live[i][slot]){
                int64_t delta=(int64_t)(int32_t)x-(int32_t)old_x[i][slot];
                /* 1BD40's modulo span is 0x20000000. A half-span crossing
                 * under that authored wrap gate is a conservative cut. */
                if(delta>0x10000000 || delta< -0x10000000)signals.reasons|=SCENE_EPOCH_WRAP;
            }old_live[i][slot]=(uint8_t)live;old_x[i][slot]=x;
        }
    }
    old_header=(uintptr_t)v.header;old_focus=(uintptr_t)v.focus;old_layer=v.layer;old_level=v.context[0];old_tick=read32(v.context+0x38);
    signals.focus_pool=signals.focus_slot=UINT32_MAX;locate_actor(&v,v.focus,&signals.focus_pool,&signals.focus_slot);
    signals.camera_layer=v.layer;signals.continuity=signals.reasons==0;signals.lifecycle_complete=0;
    scene_identity_poll(&v);signals.lifecycle_samples++;
    host->overlays=items;host->overlay_count=item_count;host->effective=effective.flags?&effective:NULL;
    host->submissions=draws;host->submission_owners=draw_owners;host->submission_count=draw_count;host->epoch=signals;
    host->pre_actors=pre_actors;host->pre_links=pre_links;host->pre_actor_count=pre_actor_count;
    backdrop.clear_observed=clear_observed;backdrop.clear_index=clear_index;host->backdrop=&backdrop;
    host->pre_render_info=pre_render_info;
    host->sprite_projection=effective.flags?sprite_projection:v.sprite_projection;
    started=0;
}
void scene_observe_finish_eng1(SceneHostView *host)
{
    uint32_t i;flush_hud();
    for(i=0;i<item_count;i++){
        uintptr_t frame=item_frames[i],target=item_addresses[i];unsigned guard=0;
        if(items[i].kind==SCENE_UI_BACKDROP)continue; /* known1EFE0 OT1 proven at consumption */
        uintptr_t node=read32((void *)(frame+0x88+0x4bb*4));
        while(node && !(node>=frame+0x88 && node<frame+0x1488) && ++guard<8192){
            if(node==target){items[i].ot_slot=0x4bb;items[i].flags|=1;break;}node=read32((void *)node);
        }
    }
    host->overlays=items;host->overlay_count=item_count;host->clear_observed=clear_observed;host->clear_index=clear_index;started=0;
    host->eng1_backdrop_anchors=eng1_backdrop_anchors;host->eng1_backdrop_anchor_count=eng1_backdrop_anchor_count;
    host->submissions=eng1_draws;host->submission_count=eng1_draw_count;
    scene_notify_finish(host);
}
