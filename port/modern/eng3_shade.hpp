#pragma once
/* ENG3 terrain colour inputs, recomputed from SceneSnapshot data with the
 * original integer arithmetic (lane e3shade).
 *
 * CLUT/fog row: ENG3 206F0 writes CLUT 0x7830+(row<<6) (host remap row
 * 480+row) with row = clamp((visit.depth-0x40)>>level.shift, 1, level.limit).
 * visit.depth is HERCULES B870 (MAC Z>>2) of one reference point per cell:
 *   straight cells: 20B60 matrix (BB00 (pitch,-(angle08+yaw),0), BC30 x2,
 *     translation from the cell origin), point (col*128-0x2C0, y, (row-pivot)*128)
 *     projected by 20C50/20ED0 through B740 (WORD MAC, Z clamped to >=1);
 *   curved cells: 21200 matrix (BB00 (pitch,0,0), BC30 x2, translation from the
 *     pivot cell), point = the cell's curve corner (21390 c[] / 21A10 sv[1]).
 *     21A10 rejects the cell when MAC Z < 0x20.
 * Per-vertex colour: 20ED0/21A10 interpolate the four corner shades of
 * g_eng3_shades_40678[flags>>4] into g_eng3_colors_41460[(flags&7)*64+i>>2];
 * 20C50 (flags&8) cells use one colour colors[(u8)(flags>>6)+(flags&7)*64].
 * The PC GT4/FT4 routes read only colour lane 0 (vertex v0). Opaque D420
 * ignores it; E680 (semitransparent, code bit 1) uses its red byte as the
 * shade row unless it is 0x80 (renderer_contract/shaded_edges.md). */
#include "../scene/scene.h"
#include <algorithm>
#include <cstdint>
namespace modern::eng3_shade {
inline int32_t mul(int32_t a,int32_t b){return int32_t(uint32_t(a)*uint32_t(b));}
inline int16_t w16(int32_t x){return int16_t(uint16_t(uint32_t(x)));}
struct Native {int16_t row2[3];int32_t tz;};
// HERCULES BB00 row 2 for angles (r0,r1,r2), then BC30 by g_eng3_scale_39518 (0x2000).
inline void bb00_row2(const int16_t *T,int r0,int r1,int r2,int16_t out[3]){
    int32_t s0=T[r0&0xfff],c0=T[(r0-0x400)&0xfff],s1=T[r1&0xfff],c1=T[(r1-0x400)&0xfff],s2=T[r2&0xfff],c2=T[(r2-0x400)&0xfff];
    int16_t t2=w16((c0*s1)>>12);
    int16_t m[3]={w16((c2*t2-c1*s2)>>12),w16((s2*t2+c2*c1)>>12),w16((s1*s0)>>12)};
    for(int k=0;k<3;k++)out[k]=w16((int32_t(m[k])*0x2000)>>12);
}
// B740 Z lane: WORD result, clamped to >=1.
inline int16_t mac_z(const int16_t row2[3],int32_t tz,int16_t x,int16_t y,int16_t z){
    int16_t r=w16(((int32_t(row2[0])*x+int32_t(row2[1])*y+int32_t(row2[2])*z)>>12)+tz);
    return r<1?int16_t(1):r;
}
/* Returns false when the original rejects the cell (21A10 Z<0x20). y is the
 * reference Y (20C50/20ED0/21390); 21A10 leaves sv[1][1] unwritten, so Y is
 * only used when the matrix Z row ignores it (pitch row2[1]==0). */
inline bool cell_depth(const int16_t *T,const SceneCamera &cam,const SceneTrackCell &c,const SceneTrackCell &pivot_cell,
                       int col,int row,int16_t y,bool flat,int16_t &depth,bool &exact){
    const int32_t yaw=cam.view[4],pitch=cam.view[3];
    int16_t row2[3];exact=true; // false only for the 21A10 residue case below
    if(!c.curve){
        int32_t x=(c.x-cam.view[0])>>12,z=(c.z-cam.view[2])>>12;
        int32_t cc=T[(yaw-0x400)&0xfff],ss=T[yaw&0xfff];
        int32_t tz=(int32_t(mul(x,cc)+uint32_t(mul(z,ss)))>>12)+cam.height;
        bb00_row2(T,pitch,-(c.angle08+yaw),0,row2);
        int16_t mz=mac_z(row2,w16(tz*2),w16((col<<7)-0x2c0),y,w16((row-c.pivot)<<7));
        depth=int16_t(mz>>2);return true;
    }
    int32_t a=-(c.angle0a+yaw);
    int32_t x=(pivot_cell.x-cam.view[0])>>6,z=(pivot_cell.z-cam.view[2])>>6;
    int32_t cc=T[(yaw-0x400)&0xfff],ss=T[yaw&0xfff];
    int32_t tz=int32_t(uint32_t(mul(x,cc))+uint32_t(mul(z,ss)))>>6;
    int32_t b=c.curve==1?a+0x400:a-0x400;
    int32_t t2=(int32_t(uint32_t(mul(T[b&0xfff],1304))+uint32_t(tz)+uint32_t(cam.height<<12))>>11)&~1;
    bb00_row2(T,pitch,0,0,row2);
    int32_t angle=a&0xfff,v0,v2;
    if(c.curve==1){int32_t r=0x7d8-col*128,base=((row-c.pivot+16)<<6)+angle;v0=(-mul(T[(base-0x400)&0xfff],r))>>12;v2=(-mul(T[base&0xfff],r))>>12;}
    else{int32_t r=-600-col*128,base=((c.pivot-row-16)<<6)+angle;v0=mul(T[(base-0x400)&0xfff],r)>>12;v2=mul(T[base&0xfff],r)>>12;}
    // 21A10 never writes sv[1][1] (stack residue). It is unread while the
    // pitch-only matrix has row2[1]==0; otherwise the caller is told and the
    // 21390 reference Y is used as a documented stand-in.
    if(!flat&&row2[1]!=0)exact=false;
    int16_t mz=mac_z(row2,w16(t2),w16(v0),flat||row2[1]?y:int16_t(0),w16(v2));
    if(!flat&&mz<0x20)return false;
    depth=int16_t(mz>>2);return true;
}
/* 23B00 red byte for an ENG3 object/actor, flags_054&0x600 clear: the engine
 * colour 40630, scaled by w_04a when it is not 0x80 (byte-wrapped product).
 * The 0x600 floor-lit route also needs ambient 40634, which remains an
 * unowned diagnostic cell; it keeps the engine colour (documented gap). */
inline int object_red(const SceneActor &a,const SceneActorRenderInfo *ri,const SceneEffects *fx){
    uint32_t c=fx?uint32_t(fx->engine_colour)&255u:128u,n=ri?ri->shade_scale:0x80u;
    (void)a;
    if(n!=0x80)c=uint8_t((c*n)>>7);
    return int(c);
}
inline int fog_row(int16_t depth,const SceneEng3Fog &fog){
    int r=(int(depth)-0x40)>>std::clamp(fog.shift,0,30);
    return std::clamp(r,1,std::max(1,fog.limit));
}
/* Colour lane 0 (vertex v0) for one face, from the packed stream word of v0. */
inline uint32_t vertex_colour(const uint32_t *colors,uint32_t ncolors,uint16_t flags,uint32_t corners,bool winding,uint32_t value){
    int32_t c0=corners&255,c1=(corners>>8)&255,c2=(corners>>16)&255,c3=(corners>>24)&255;
    int16_t s=int16_t(int8_t(value)*2),w=int16_t((int32_t(value)>>23)&~1);
    s=int16_t(s+0x40);int32_t left,i;
    if(winding){left=c1+(c0-c1)*s/128;i=(left+(c3+(c2-c3)*s/128-left)*w/128)>>2;}
    else{left=c0+(c1-c0)*s/128;i=(left+(c2+(c3-c2)*s/128-left)*w/128)>>2;}
    uint32_t at=uint32_t((flags&7)*64)+uint32_t(i);
    return at<ncolors?colors[at]:0x80u;
}
}
