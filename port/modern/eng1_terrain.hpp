/* Private continuous ENG1 terrain factoring. Sources are immutable scene data.
 * Original PC ENG1 2E7A0/2EA50/2F340, HERC BB00/BC30/B740/B870.
 * See work/sc1/d/terrain/findings.md for static-oracle scope and cache caveats. */
#ifndef HERCULES_MODERN_ENG1_TERRAIN_HPP
#define HERCULES_MODERN_ENG1_TERRAIN_HPP
#include "scene_mesh.hpp"
#include <algorithm>
#include <cstdint>
#include <stdexcept>

namespace modern { namespace eng1_terrain {
inline int32_t add32(int32_t a,int32_t b){return int32_t(uint32_t(a)+uint32_t(b));}
inline int32_t sub32(int32_t a,int32_t b){return int32_t(uint32_t(a)-uint32_t(b));}
inline int32_t mul32(int32_t a,int32_t b){return int32_t(uint32_t(a)*uint32_t(b));}

/* reference_x/z are the authored referenced section, not this child's X/Z.
 * The ordinary 2E7A0 route refreshes column translation on each visit. An
 * optional anchor_override allows a separately evidenced cached anchor.
 * Selector 1 has a different point stream and must not call this helper. */
inline Vec cylinder_point(const SceneEng1State &s,const SceneEng1Cell &c,
                          int32_t reference_x,int32_t reference_z,
                          uint32_t packed,const int16_t *trig,
                          int32_t anchor_override=-1){
    auto C=[&](int a){return trig[uint32_t(a)&4095]/4096.0;};
    auto S=[&](int a){return C(a-1024);};
    const unsigned variant=c.row_variant>>14;
    if(!variant)throw std::runtime_error("ENG1 cylinder helper on straight cell");
    const bool first=variant==1,winding=(c.packed&1)!=0;
    const int theta=s.transform[4],pitch=s.transform[3];
    const int orbit=int((c.angles>>12)&4095)+theta;
    const int anchor=anchor_override>=0?anchor_override:int(c.row_variant&16383);
    const double x=int8_t(packed),y=int16_t(packed>>8),z=int8_t(packed>>24);
    /* Original alternate-variant winding is reversed (2EB D5..2EC94).
     * The old primitive_emitters_a candidate's alternate branch differs. */
    const double u=(first?winding:!winding)?x:64-x;
    const int row_angle=first?64*(c.row-anchor+16):64*(anchor-c.row-17);
    const double angle=orbit+row_angle+u;
    const double radius=first?z+c.height-s.camera_z_base-652:
                                  -652-c.height+s.camera_z_base-z;
    /* Point angles are integral authored samples. No projected XY, host WORD
     * narrowing, screen/depth stop, or host Z clamp enters GPU geometry. */
    const double vx=C(int(angle))*radius,vz=S(int(angle))*radius;
    const double dx=(double(reference_x)-s.transform[0])/4096;
    const double dz=(double(reference_z)-s.transform[2])/4096;
    const double sign=first?1:-1;
    const double tx=2*(dx*C(theta)-dz*S(theta))-sign*1304*S(orbit);
    const double tz=2*(s.camera_z_base-s.camera_z+dx*S(theta)+dz*C(theta))+
                    sign*1304*C(orbit);
    return {float(2*vx+tx),float(2*(C(pitch)*y-S(pitch)*vz)+
                                       2*(64*c.column-s.transform[1])),
            float(2*(S(pitch)*y+C(pitch)*vz)+tz)};
}

/* Exact native ordering scalar for non-selector cylinders. It deliberately
 * retains staged low32 arithmetic, packed scratch lanes and WORD wrapping,
 * independently of continuous surface Z. It assumes the supplied reference
 * is the one installed by the current orbit cache (2E7DD/2E951).
 * 2E9DC writes a DWORD X and 2E9ED writes DWORD Z; B6F0 reads SVECTOR lanes,
 * so input Y is signed high-WORD(X), not an invented zero. */
inline int cylinder_depth(const SceneEng1State &s,const SceneEng1Cell &c,
                          int32_t reference_x,int32_t reference_z,
                          const int16_t *trig){
    auto C=[&](int a){return int32_t(trig[uint32_t(a)&4095]);};
    auto S=[&](int a){return C(a-1024);};
    const bool first=(c.row_variant>>14)==1;
    const int32_t theta=s.transform[4],orbit=add32(int((c.angles>>12)&4095),theta);
    const int32_t dx=sub32(reference_x,s.transform[0])>>6;
    const int32_t dz=sub32(reference_z,s.transform[2])>>6;
    int32_t tz=add32(mul32(dx,S(theta)),mul32(dz,C(theta)))>>6;
    tz=add32(tz,mul32(C(first?orbit:sub32(orbit,2048)),652));
    tz=mul32(add32(sub32(s.camera_z_base,s.camera_z),tz>>12),2);
    const int32_t anchor=c.row_variant&16383;
    const int32_t row=first?add32(sub32(c.row,anchor),16):
                                    sub32(sub32(anchor,c.row),17);
    const int32_t angle=add32(add32(mul32(row,64),orbit),64);
    const int32_t height=sub32(c.height,s.camera_z_base);
    const int32_t radius=first?sub32(height,652):sub32(-652,height);
    const int32_t scratch_x=mul32(C(angle),radius)>>12;
    const int32_t scratch_z=mul32(S(angle),radius)>>12;
    const int32_t vy=int16_t(uint32_t(scratch_x)>>16),vz=int16_t(scratch_z);
    const int32_t r21=int16_t(2*S(s.transform[3])),r22=int16_t(2*C(s.transform[3]));
    const int z=int16_t(add32(add32(mul32(r21,vy),mul32(r22,vz))>>12,tz));
    return std::max(1,z)>>2;
}

/* Original 2EF60/2F120, bounded to the proved variant1/pitch0 route.
 * Caller must prove unique orbit basis, no sentinel/straight collision, and
 * no nonselector point-producing cell at that key. Empty meshes return before
 * prep. Under those conditions matrixY=2*(64*cachedColumn-transform1), so
 * 2*(2*(packedY+32*(column-cachedColumn))+32)+matrixY cancels cachedColumn.
 * 2F120 always uses64-X and doubles it; winding still owns FACE culling.
 * Native mode0 forces flat colour even when cell.flags&8 is clear. */
inline Vec selector1_point(const SceneEng1State &s,const SceneEng1Cell &c,
                                 int32_t reference_x,int32_t reference_z,
                                 uint32_t packed,const int16_t *trig){
    if((s.transform[3]&4095)!=0 || (c.row_variant>>14)!=1)
        throw std::runtime_error("ENG1 selector1 needs proved variant1 pitch0 basis");
    auto C=[&](int a){return trig[uint32_t(a)&4095]/4096.0;};
    auto S=[&](int a){return C(a-1024);};
    const int theta=s.transform[4],orbit=int((c.angles>>12)&4095)+theta;
    const int angle=orbit+64*(c.row-int(c.row_variant&16383)+16)+2*(64-int8_t(packed));
    const double radius=int8_t(packed>>24)+c.height-s.camera_z_base-652;
    const double dx=(double(reference_x)-s.transform[0])/4096;
    const double dz=(double(reference_z)-s.transform[2])/4096;
    return {float(2*C(angle)*radius+2*(dx*C(theta)-dz*S(theta))-1304*S(orbit)),
            float(4.0*int16_t(packed>>8)+128.0*c.column+64-2.0*s.transform[1]),
            float(2*S(angle)*radius+2*(s.camera_z_base-s.camera_z+dx*S(theta)+dz*C(theta))+1304*C(orbit))};
}

/* Exact terminal depth from2F2C6..2F330, not a vertex average or the last
 * projected point. Native terminal angle is64-a0, localZ=-C(angle-1024)*r0
 * with low32 negate BEFORE SAR12, then WORD input/output, clamp1, quarterZ.
 * At pitch0 terminalY (32*(column-cachedColumn)+32) has zero Z coefficient.
 * Same caller key/basis restrictions as selector1_point apply. */
inline int selector1_depth(const SceneEng1State &s,const SceneEng1Cell &c,
                                 int32_t reference_x,int32_t reference_z,
                                 const int16_t *trig){
    if((s.transform[3]&4095)!=0 || (c.row_variant>>14)!=1)
        throw std::runtime_error("ENG1 selector1 needs proved variant1 pitch0 basis");
    auto C=[&](int a){return int32_t(trig[uint32_t(a)&4095]);};
    auto S=[&](int a){return C(a-1024);};
    const int32_t theta=s.transform[4],orbit=add32(int((c.angles>>12)&4095),theta);
    const int32_t dx=sub32(reference_x,s.transform[0])>>6,dz=sub32(reference_z,s.transform[2])>>6;
    int32_t tz=add32(mul32(dx,S(theta)),mul32(dz,C(theta)))>>6;
    tz=add32(tz,mul32(C(orbit),652));
    tz=mul32(add32(sub32(s.camera_z_base,s.camera_z),tz>>12),2);
    const int32_t a0=sub32(mul32(sub32(sub32(c.row_variant&16383,c.row),16),64),orbit);
    const int32_t r0=sub32(652,sub32(c.height,s.camera_z_base));
    const int32_t angle=sub32(64,a0);
    const int32_t local_z=int16_t(sub32(0,mul32(S(angle),r0))>>12);
    const int z=int16_t(add32(mul32(8192,local_z)>>12,tz));
    return std::max(1,z)>>2;
}

/* AC60's GT4 path uses only first-vertex red (renderer_contract/closure.md).
 * Supply that face's first PACKED point and live colour owner, not a neutral
 * shade or an interpolation of the later ignored GT4 colour fields.
 * corners is g_header_pointer_70d50[c.flags>>4]. Selector1 forces flat=true.
 * False means the authored/native index leaves the copied owner; omit draw.
 * Straight 2ED10 nonwinding first products divide toward zero, while cylinder
 * 2F340 uses SAR and bank zero (native loads 2F4AB/2F5BC/2F6F1/2F802). */
inline bool face_red(const SceneEng1Cell &c,uint32_t packed,uint32_t corners,
                     const uint32_t *colors,uint32_t color_count,
                     bool flat,uint8_t &red){
    int32_t index;
    if(flat)index=((c.flags>>6)&255)+((c.flags&7)<<6);
    else {
        const int32_t x=int8_t(packed),y=int16_t(packed>>8);
        const int32_t c0=corners&255,c1=(corners>>8)&255,
                      c2=(corners>>16)&255,c3=corners>>24;
        const bool winding=(c.packed&1)!=0,straight=(c.row_variant>>14)==0;
        auto first_product=[&](int32_t a,int32_t b){
            int32_t p=mul32(a,b);
            if(straight&&!winding&&p<0)p=add32(p,63);
            return p>>6;
        };
        const int32_t top=winding?add32(c1,first_product(x,sub32(c0,c1))):
                                     add32(c0,first_product(x,sub32(c1,c0)));
        const int32_t bottom=winding?add32(c3,first_product(x,sub32(c2,c3))):
                                        add32(c2,first_product(x,sub32(c3,c2)));
        index=add32(top,mul32(sub32(bottom,top),sub32(32,y))>>6)>>2;
        if(straight)index=add32(index,(c.flags&7)<<6);
    }
    if(index<0||uint32_t(index)>=color_count)return false;
    red=uint8_t(colors[index]);return true;
}

/* Relative EMISSION order of canonical mode0 terrain survivors (2DA90).
 * Prepend consumption uses DESCENDING rank, including face ordinal after it.
 * This establishes ordering, never that a retained/widened cell was actually
 * visited. For widened cells applying this same relation is a private extension
 * policy. Modes1/2 wrap rows and can submit the same cell twice; a single rank
 * cannot express them, so they are explicitly rejected here. */
inline bool native_visit_rank(const SceneEng1State &s,const SceneEng1Cell &c,
                              uint64_t &rank){
    if(s.mode!=0||c.layer<0||c.layer>=16)return false;
    const int64_t rd=int64_t(c.row)-s.transform[6];
    const int64_t cd=int64_t(c.column)-s.transform[7];
    const uint64_t rn=uint64_t(rd<0?-rd:rd),cn=uint64_t(cd<0?-cd:cd);
    if(rn>=(uint64_t(1)<<24)||cn>=4096)return false;
    /* Descending layers; positive rows then negative rows; for each row,
     * center/left columns decreasing then right columns increasing. */
    rank=(uint64_t(15-c.layer)<<38)|(uint64_t(rd<0)<<37)|(rn<<13)|
         (uint64_t(cd>0)<<12)|cn;
    return true;
}
} }
#endif
