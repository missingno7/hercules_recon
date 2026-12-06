/* Source-backed parameter decoder for ENG1 RVA 3C600/3C980.
 * Reads only copied completed-state scalar owners. It never calls an engine
 * routine, traverses an ordering table, projects geometry or samples pixels.
 *
 * Preconditions: live 70D24 equals profile row9's +0C callback binding.
 * camera_x = signed DWORD70CA0; color = DWORD73488; clut = WORD73480.
 * Native table5DF08 row9+4 supplies dtd to E1 packets; dtd does not change
 * the authored sprite coordinates/UVs decoded here. E1 pages for OT1..5 are
 * 80,9C,9E,9C,9E. Producer call order is retained in order; each OT is LIFO.
 *
 * This copies the native 320-wide producer, including its cmp u,0xFF edge.
 * It does not extend artwork into widescreen. All three source strips have
 * period512 in their scrolling source coordinate, proven by AND0x1FF.
 */
#ifndef HERCULES_SCENE_ENG1_BACKDROP_H
#define HERCULES_SCENE_ENG1_BACKDROP_H
#include "scene.h"
#include <string.h>

enum { SCENE_ENG1_PARALLAX_CAPACITY=9 };

static void scene_eng1_parallax_item(SceneOverlayItem *o,uint32_t order,
    int x,int y,int w,int h,int u,int v,int layer,uint32_t color,uint16_t clut)
{
    static const uint16_t pages[5]={0x80,0x9c,0x9e,0x9c,0x9e};
    unsigned u0=(uint8_t)u,v0=(uint8_t)v;
    unsigned u1=(uint8_t)(u+w-1),v1=(uint8_t)(v+h-1);
    memset(o,0,sizeof(*o));o->kind=SCENE_UI_BACKDROP;o->order=order;
    o->ot_slot=(uint32_t)layer+1;o->flags=1; /* authored linked output */
    o->xywh[0]=x;o->xywh[1]=y;o->xywh[2]=w;o->xywh[3]=h;
    o->material.tpage=pages[layer];o->material.clut=clut;
    o->material.uv[0]=(uint16_t)(u0|(v0<<8));
    o->material.uv[1]=(uint16_t)(u1|(v0<<8));
    o->material.uv[2]=(uint16_t)(u0|(v1<<8));
    o->material.uv[3]=(uint16_t)(u1|(v1<<8));
    o->color=color&0xffffffu;o->clip[2]=320;o->clip[3]=240;
}

/* Caller provides capacity9. Return is always6..9. flags bit2 is deliberately
 * absent: the decoder has no observation of host-effective clip/material.
 * A consumer can render this separate authored-source section directly. */
static uint32_t scene_eng1_parallax_items(int32_t camera_x,uint32_t color,
    uint16_t clut,SceneOverlayItem out[SCENE_ENG1_PARALLAX_CAPACITY])
{
    uint32_t n=0;int band;
    for(band=0;band<3;band++){
        int divisor=band==0?3:band==1?6:12;
        int y=band==0?0x98:band==1?0x70:0;
        int h=band==0?0x58:band==1?0x50:0x80;
        int layer_base=band==0?3:band==1?1:0;
        int u=(int)((uint32_t)(camera_x/divisor)&0x1ffu);
        int page=u<0xff?0:1;
        int w=(page?0x200:0x100)-u,rest=0x40-w;
        int layer=band==2?0:layer_base+page;
        int v=band==0?0x80:band==1?0:page<<7;
        scene_eng1_parallax_item(&out[n],n,0,y,w,h,u,v,layer,color,clut);n++;
        if(rest>0){
            scene_eng1_parallax_item(&out[n],n,w+0x100,y,rest,h,0,v,layer,color,clut);n++;
        }
        layer=band==2?0:layer_base+!page;
        v=band==2?(!page)<<7:v;
        scene_eng1_parallax_item(&out[n],n,w,y,0x100,h,0,v,layer,color,clut);n++;
    }
    return n;
}
#endif
