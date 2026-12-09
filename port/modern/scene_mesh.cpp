/* Private modern geometry, consuming only pointer-free SceneSnapshot data.
 * Equations: ENG3 20C50/20ED0/21390/21A10, 24A80/24B00, BB00.
 * Canonical range/status/camera state is never modified. */
#include "scene_mesh.hpp"
#include "eng1_terrain.hpp"
#include "eng3_shade.hpp"
#include "../../renderer_contract/hercules_quad_dispatch.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <stdexcept>
#include <unordered_map>
#include <unordered_set>
#include <tuple>
namespace modern {
constexpr double tau=6.2831853071795864769;
template<class T> struct Span {const T *p;uint32_t n;const T& operator[](size_t i)const{if(i>=n)throw std::runtime_error("modern scene index");return p[i];}};
template<class T> Span<T> section(const SceneSnapshot *s,int k){uint32_t n=0;auto p=(const T*)scene_section(s,k,sizeof(T),&n);return{p,n};}
static float s8(uint32_t x){return (int8_t)x;}static float s16(uint32_t x){return (int16_t)x;}
static Vec add(Vec a,Vec b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static Vec sub(Vec a,Vec b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static Vec mul(Vec a,float t){return{a.x*t,a.y*t,a.z*t};}
static float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static Vec cross(Vec a,Vec b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static int page(uint16_t t){return (t&0x180)==0x180?16:(t&31)>>1;}
static int clut(uint16_t t){int r=(t>>6)-480;return r>=0&&r<=30?r:0;}
static float depth(const SceneCamera &c,Vec p){double a=c.view[4]*tau/4096;return float(2*(sin(a)*(p.x-c.view[0]/4096.f)+cos(a)*(p.z-c.view[2]/4096.f)+c.height));}
static void quad(Frame &f,const Vec p[4],const SceneMaterial &m,int row,int mode,int shade,int pass,float bias=0){
    f.materials.push_back(m);
    Batch b{(uint32_t)f.vertices.size(),6,pass,(m.flags&1)!=0,0};
    b.material=(uint32_t)f.materials.size()-1;
    for(auto &v:{p[0],p[1],p[2],p[3]})b.depth+=depth(f.camera,v)*.25f;
    for(int k:{0,1,2,2,1,3}){uint16_t uv=m.uv[k];f.vertices.push_back({p[k],float(uv&255),float(uv>>8),(m.flags&2)?-1.f:float(page(m.tpage)),float(row),float(mode),float(shade),float((m.tpage>>5)&3),float(b.blended),bias,0});}
    f.batches.push_back(b);
}
// ENG1 terrain/object faces: native raster convention (lane e1res). The
// cached SXY are floor((h*MAC>>16)+offset) (host B920), and the host
// rasterizer (0C2E0/0D420) fills rows [y0,y1) and spans [xl>>16,xr>>16)
// from those integers. Relative to the continuous projection c that covers
// pixel i iff c<i+1 on the leading edge: the GPU samples at i+.5, so the
// face is drawn 0.5-1/64 px up-left (1/64 keeps exact integers, e.g. the
// MAC0 centre line/horizon, on their own pixel). The texture keeps its
// unshifted phase, clamped to the face's texel rectangle (modern.cpp).
static void eng1_native_raster(Frame &f){
    const auto &m=f.materials.back();int u0=255,u1=0,v0=255,v1=0;
    for(int k=0;k<4;k++){int u=m.uv[k]&255,v=m.uv[k]>>8;u0=std::min(u0,u);u1=std::max(u1,u);v0=std::min(v0,v);v1=std::max(v1,v);}
    const uint32_t rect=uint32_t(u0)|uint32_t(u1)<<8|uint32_t(v0)<<16|uint32_t(v1)<<24;
    for(size_t j=f.vertices.size()-6;j<f.vertices.size();j++){f.vertices[j].mode=.25f;f.vertices[j].uv_rect=rect;}
}
// One POLY_FT3 (ENG1 027A0 effect list): pass 2, ordered by its own OT bucket.
static void tri(Frame &f,const Vec p[3],const SceneMaterial &m,int row,int shade,int bucket,uint64_t sequence,const int32_t clip[4]){
    f.materials.push_back(m);
    Batch b{(uint32_t)f.vertices.size(),3,2,(m.flags&1)!=0,0};
    b.material=(uint32_t)f.materials.size()-1;b.native_bucket=bucket;b.native_sequence=sequence;std::copy(clip,clip+4,b.clip);
    for(int k=0;k<3;k++){uint16_t uv=m.uv[k];b.depth+=depth(f.camera,p[k])/3;
        f.vertices.push_back({p[k],float(uv&255),float(uv>>8),float(page(m.tpage)),float(row),0.f,float(shade),float((m.tpage>>5)&3),float(b.blended),float(bucket),0});}
    f.batches.push_back(b);
}
// Generic sprite quads (D420/CC50/E680 general route) read the texel at each
// covered pixel's top-left corner: renderer_contract/quad_interpolation.md
// (UV 0..4 over a 4x4 span reads 0..3). The far UV edge of a screen-increasing
// axis is never read; a screen-decreasing axis reads its maximum but not its
// minimum (unit X-flip: Umax..Umin+1). Pad 5 stores that per-axis texel set
// (lo + 256*hi + 65536*descending); the shader floors toward the read side and
// clamps into it, and material certification checks exactly that set.
static void native_sample_set(Vertex *v,const Vec q[4],const uint16_t uv[4],float cx,float cy,float focal){
    float sx[4],sy[4];
    for(int k=0;k<4;k++){if(!(q[k].z>0))return;sx[k]=cx+focal*q[k].x/q[k].z;sy[k]=cy+focal*q[k].y/q[k].z;}
    float dx1=sx[1]-sx[0],dy1=sy[1]-sy[0],dx2=sx[2]-sx[0],dy2=sy[2]-sy[0],det=dx1*dy2-dx2*dy1;
    float packed[2];
    for(int axis=0;axis<2;axis++){
        int t[4],lo=256,hi=-1;for(int k=0;k<4;k++){t[k]=axis?uv[k]>>8:uv[k]&255;lo=std::min(lo,t[k]);hi=std::max(hi,t[k]);}
        bool descending=false;
        if(std::fabs(det)>1e-6f){
            float a=(float(t[1]-t[0])*dy2-float(t[2]-t[0])*dy1)/det,b=(float(t[2]-t[0])*dx1-float(t[1]-t[0])*dx2)/det;
            descending=(std::fabs(a)>=std::fabs(b)?a:b)<0;
        }
        if(lo<hi){if(descending)lo++;else hi--;}
        packed[axis]=float(lo+256*hi+(descending?65536:0));
    }
    for(int i=0;i<6;i++){v[i].sample_u=packed[0];v[i].sample_v=packed[1];v[i].pad=5;}
}
// Native code64 sprites (3C980 strips, 1EFA0 items) rasterize in HERCULES.EXE
// 0CAB0: each row copies width bytes linearly from page+((V<<8)&0xFFFF)+U
// (0CBB3..0CBF4; row step 0CC13..0CC1D), skipping texel 0. U+width past 255
// therefore continues in the next texture row (from row 255 the next page);
// it neither wraps within the row nor interpolates opposite-corner UV bytes.
// Pad 6 keeps half-open unwrapped U/V from the rectangle origin; the shader
// and material certification apply exactly that linear address.
static void native_linear_rows(Frame &f,float x,float y,const SceneMaterial &m){
    float u=m.uv[0]&255,v=m.uv[0]>>8;
    for(size_t vi=f.vertices.size()-6;vi<f.vertices.size();vi++){auto &vertex=f.vertices[vi];vertex.u=u+vertex.p.x-x;vertex.v=v+vertex.p.y-y;vertex.pad=6;}
}
// 2D overlay rectangles copy one texel per native pixel. A SPRT item
// (port/scene/observe.c sprite_item: uv[1]/uv[2] hold the LAST texel, U+w-1
// and V+h-1) is rasterized by HERCULES.EXE CAB0 or C8F0, whose loops read
// page+(V<<8)+U+column (renderer_contract/sprite_geometry.md), i.e. the
// native_linear_rows address. An FT4 fade item (observe.c hud_fade_item:
// endpoint UVs U+w, V+h) is a unit axis-aligned quad, sampled [u0,u1) x
// [v0,v1) like the rect sprite route (pad 3). Interpolating the inclusive
// last texel across w pixels with nearest rounding (pad 0) is exact only at
// 1x: at 3x it moves texel edges by up to 2/3 pixel and narrows each item's
// first/last texel, which shows as a seam where items abut (lane seam1).
// Other spans keep the caller's path (returns false).
static bool unit_overlay_texels(Frame &f,const SceneOverlayItem &o){
    const auto &m=o.material;int w=o.xywh[2],h=o.xywh[3],u=m.uv[0]&255,v=m.uv[0]>>8;
    auto at=[&](int du,int dv){return uint16_t(((u+du)&255)|(((v+dv)&255)<<8));};
    if(m.uv[1]==at(w-1,0)&&m.uv[2]==at(0,h-1)&&m.uv[3]==at(w-1,h-1)){native_linear_rows(f,float(o.xywh[0]),float(o.xywh[1]),m);return true;}
    if(m.uv[1]==at(w,0)&&m.uv[2]==at(0,h)&&m.uv[3]==at(w,h)){
        for(size_t vi=f.vertices.size()-6;vi<f.vertices.size();vi++){auto &x=f.vertices[vi];x.u=u+x.p.x-o.xywh[0];x.v=v+x.p.y-o.xywh[1];x.pad=3;}
        return true;}
    return false;
}
struct Matrix {float a[3][3];Vec operator()(Vec v)const{return{a[0][0]*v.x+a[0][1]*v.y+a[0][2]*v.z,a[1][0]*v.x+a[1][1]*v.y+a[1][2]*v.z,a[2][0]*v.x+a[2][1]*v.y+a[2][2]*v.z};}};
static Matrix rotation(double x,double y,double z){
    double s0=cos(x),c0=sin(x),s1=cos(y),c1=sin(y),s2=cos(z),c2=sin(z),t1=c1*c0,t2=c0*s1;
    return{{{float(c2*t1+s2*s1),float(s2*t1-c2*s1),float(c1*s0)},
        {float(c2*s0),float(s2*s0),float(-c0)},
        {float(c2*t2-c1*s2),float(s2*t2+c2*c1),float(s1*s0)}}};
}
// Original 2E3B0 cell-origin scalar, distinct from continuous GPU surface Z.
// BB00 cosine coefficients, scale8192, low32 arithmetic, WORD MAC (B740 clamps
// it to >=1; B810 stores it as visit+10). Callers quarter it (2E55D/2E5D6).
static int eng1_cell_z(const SceneEng1State &s,const SceneEng1Cell &c,Span<int16_t> trig){
    auto add32=[](int a,int b){return int32_t(uint32_t(a)+uint32_t(b));};
    auto mul32=[](int a,int b){return int32_t(uint32_t(a)*uint32_t(b));};
    auto C=[&](int a){return int(trig[a&4095]);};auto S=[&](int a){return C(a-1024);};
    int theta=s.transform[4],turn=-int((c.angles&4095)+theta),yaw=turn-((turn|s.transform[3])?1:0);
    int dx=int32_t(uint32_t(c.section_x)-uint32_t(s.transform[0]))>>6,dz=int32_t(uint32_t(c.section_z)-uint32_t(s.transform[2]))>>6;
    int tz=2*(s.camera_z_base-s.camera_z+(add32(mul32(dz,C(theta)),mul32(dx,S(theta)))>>18));
    int r20=int16_t(-2*S(yaw)),r21=int16_t(2*int16_t(S(s.transform[3])*C(yaw)>>12)),r22=int16_t(2*int16_t(C(yaw)*C(s.transform[3])>>12));
    int row=int16_t(64*(c.row-int(c.row_variant&16383))+((turn|s.transform[3])?32:0));
    int column=int16_t(64*c.column-s.transform[1]),height=int16_t(c.height-s.camera_z_base);
    int z=int16_t((add32(add32(mul32(r20,row),mul32(r21,column)),mul32(r22,height))>>12)+tz);
    return std::max(1,z);
}
static int eng1_cell_depth(const SceneEng1State &s,const SceneEng1Cell &c,Span<int16_t> trig){return eng1_cell_z(s,c,trig)>>2;}
// Probe-only: record one terrain face (continuous corners, near flag for
// z<4, in-view from the native corners) and the native 2DF20 NCLIP rule over v0,v1,v2.
// sign(B4B0 screen area) == sign(det[p0;p1;p2]) for points in front of the eye.
// side: native 2DF20 decision (1 drawn, -1 skipped, 0 continuous fallback);
// a skipped face emitted no vertices (first=UINT32_MAX).
static void eng1_terrain_record(Frame &f,const SceneEng1State &s,const SceneEng1Cell &c,const Vec q[4],bool winding,
                                uint32_t face,uint8_t flags,int side,const int16_t nx[4],const int16_t ny[4],int bucket){
    TerrainFace t{};t.first=side<0?UINT32_MAX:uint32_t(f.vertices.size()-6);t.row=c.row;t.column=c.column;t.layer=uint8_t(c.layer);t.face=uint8_t(face);
    const Vec &a=q[0],&b=q[1],&d=q[2];
    double det=a.x*(double(b.y)*d.z-double(b.z)*d.y)-a.y*(double(b.x)*d.z-double(b.z)*d.x)+a.z*(double(b.x)*d.y-double(b.y)*d.x);
    const bool continuous_front=winding?det<=0:det>=0;t.continuous_front=continuous_front;
    if(side?side>0:continuous_front)flags|=TERRAIN_FRONT;
    if(side)flags|=TERRAIN_NATIVE;
    for(int i=0;i<4;i++){t.nx[i]=nx[i];t.ny[i]=ny[i];}t.bucket=bucket;
    for(int i=0;i<4;i++)if(!(q[i].z>=4))flags|=TERRAIN_NEAR;
    // In view = the native integer corners meet 320x240, the classic packet
    // test (coverage.c). Continuous corners differ by the B920 floor: e.g. a
    // continuous 320.0 edge has native SX 319 and classic draws column 319.
    int x0=32767,x1=-32768,y0=32767,y1=-32768;
    for(int i=0;i<4;i++){x0=std::min<int>(x0,nx[i]);x1=std::max<int>(x1,nx[i]);y0=std::min<int>(y0,ny[i]);y1=std::max<int>(y1,ny[i]);}
    if(x1>=0&&x0<320&&y1>=0&&y0<240)flags|=TERRAIN_IN_VIEW;
    for(int i=0;i<4;i++){float z=std::max(q[i].z,1e-3f);t.x[i]=s.center_x+s.focal*q[i].x/z;t.y[i]=s.center_y+s.focal*q[i].y/z;}
    t.flags=flags;f.terrain_faces.push_back(t);
}
struct Eng1ObjectTransform {int16_t r[9];int32_t t[3];};
// 32810 -> host BB00 (or B9E0 for owner flag 0x4000)/BC30, then 31D30's
// unrotated packed-origin translation. 32810's angle words are
// ((rx<<2)+70CD0, rot.pad/2+(ry<<2), rz<<2), narrowed to WORDs; 70CD0 is the
// draw-time pitch that 2E3B0 also installs as transform[3].
// Keep installed coefficient narrowing for native order; GPU positions retain
// continuous subpixel results from those same immutable coefficients.
static Eng1ObjectTransform eng1_object_transform(const SceneActor &a,const SceneEng1ObjectPose &pose,uint32_t origin,int32_t pitch,Span<int16_t> trig){
    using namespace eng1_terrain;
    auto C=[&](int angle){return int32_t(trig[angle&4095]);};
    int16_t ax=int16_t(add32(int32_t(a.rotation[0])*4,pitch)),ay=int16_t(int32_t(a.rotation[3])/2+int32_t(a.rotation[1])*4),az=int16_t(int32_t(a.rotation[2])*4);
    int32_t s0=C(ax),c0=C(ax-1024),s1=C(ay),c1=C(ay-1024),s2=C(az),c2=C(az-1024);
    Eng1ObjectTransform m;m.t[0]=pose.camera[0];m.t[1]=pose.camera[1];m.t[2]=pose.camera[2];
    if(a.render_flags&0x4000){
        // Host B9E0 (slot 28C), selected by 32810 for owner flag 0x4000.
        int32_t t1=int16_t(mul32(c1,c0)>>12),t2=int16_t(-mul32(c1,s0)>>12);
        int16_t r[9]={int16_t(mul32(s2,s1)>>12),int16_t(-mul32(c2,s1)>>12),int16_t(c1),
            int16_t(add32(mul32(s2,t1),mul32(c2,s0))>>12),int16_t(sub32(mul32(s2,s0),mul32(c2,t1))>>12),int16_t(-mul32(c0,s1)>>12),
            int16_t(add32(mul32(s2,t2),mul32(c2,c0))>>12),int16_t(sub32(mul32(c0,s2),mul32(c2,t2))>>12),int16_t(mul32(s1,s0)>>12)};
        std::copy(r,r+9,m.r);
    }else{
        int32_t t1=int16_t(mul32(c1,c0)>>12),t2=int16_t(mul32(c0,s1)>>12);
        int16_t r[9]={int16_t(add32(mul32(c2,t1),mul32(s2,s1))>>12),int16_t(sub32(mul32(s2,t1),mul32(c2,s1))>>12),int16_t(mul32(c1,s0)>>12),
            int16_t(mul32(c2,s0)>>12),int16_t(mul32(s2,s0)>>12),int16_t(-c0),
            int16_t(sub32(mul32(c2,t2),mul32(c1,s2))>>12),int16_t(add32(mul32(s2,t2),mul32(c2,c1))>>12),int16_t(mul32(s1,s0)>>12)};
        std::copy(r,r+9,m.r);
    }
    int32_t scale[3]={a.scale[0],(a.render_flags&128)?a.scale[1]:a.scale[0],(a.render_flags&128)?a.scale[2]:a.scale[0]};
    for(int i=0;i<9;i++)m.r[i]=int16_t(mul32(m.r[i],scale[i%3]<<5)>>12);
    int32_t offset[3]={int8_t(origin),int16_t(origin>>8),int8_t(origin>>24)};
    for(int i=0;i<3;i++)m.t[i]=add32(m.t[i],mul32(offset[i],scale[i])>>7);
    return m;
}
static Frame compose_eng1(const SceneAssets *assets,const SceneSnapshot *tick,bool wide){
    Frame f;f.camera_space=true;f.native_composition=true;
    size_t family_mark=0;auto tag=[&](uint8_t family){for(size_t i=family_mark;i<f.batches.size();i++)f.batches[i].family=family;family_mark=f.batches.size();};
    auto clear=section<std::array<uint32_t,2>>(tick,SCENE_ENG1_CLEAR);if(clear.n){f.clear_canvas=clear[0][0]!=0;f.clear_index=clear[0][1];}
    auto states=section<SceneEng1State>(tick,SCENE_ENG1_STATE);if(states.n!=1)throw std::runtime_error("ENG1 scene state missing");auto s=states[0];
    f.camera.center_x=s.center_x;f.camera.center_y=s.center_y;f.camera.focal=s.focal;
    auto fx=section<SceneEffects>(tick,SCENE_EFFECTS);if(fx.n&&(fx[0].flags&1))f.final_shade=fx[0].shade_level;
    if(s.hidden)return f;
    auto backdrop=section<SceneEng1Backdrop>(tick,SCENE_ENG1_BACKDROP);auto grid=section<uint16_t>(tick,SCENE_ENG1_TILE_WORDS);
    if(backdrop.n){
        auto b=backdrop[0];if(b.width<=0||b.height<=0||uint64_t(b.width)*b.height!=grid.n)throw std::runtime_error("ENG1 backdrop grid");
        int xt=b.scroll_x>>4,yt=b.scroll_y>>4,xf=b.scroll_x&15,yf=b.scroll_y&15;
        auto word=[&](int row,int column){int x=(xt+column)%b.width;if(x<0)x+=b.width;return grid[row*b.width+x];};
        std::vector<std::pair<int,int>> spans{{0,21}};if(wide){spans.insert(spans.begin(),{-4,0});spans.push_back({21,25});}
        uint32_t seq=0;std::vector<std::pair<SceneOverlayItem,int>> tiles;
        for(int y=0;y<17;y++){int row=yt+y;if(row<0||row>=b.height)continue;
            for(auto span:spans)for(int col=span.first;col<span.second;){
                uint16_t w=word(row,col);int start=col,run=16;col++;
                while(col<span.second&&int16_t(int16_t(w)+run)==int16_t(word(row,col))){run+=16;col++;}
                int kind=w&3,layer=(w>>8)&1,u=w&248,v=(w>>8)&248;
                SceneOverlayItem item{};item.kind=SCENE_UI_BACKDROP;item.order=seq++;item.ot_slot=layer;item.flags=5;
                item.xywh[0]=start*16-xf;item.xywh[1]=y*16-yf;item.xywh[2]=run;item.xywh[3]=16;item.color=b.color;
                item.material.tpage=uint16_t(layer?0x9e:0x9c);item.material.clut=b.clut;
                int u1=u+(run>>(kind&1))-1,v1=v-((kind&2)?8:0)+15;
                if(kind==0){u1=u+run-1;v1=v+15;}
                item.material.uv[0]=uint8_t(u)|(uint16_t(uint8_t(v))<<8);item.material.uv[1]=uint8_t(u1)|(uint16_t(uint8_t(v))<<8);
                item.material.uv[2]=uint8_t(u)|(uint16_t(uint8_t(v1))<<8);item.material.uv[3]=uint8_t(u1)|(uint16_t(uint8_t(v1))<<8);
                tiles.push_back({item,layer});
            }
        }
        std::stable_sort(tiles.begin(),tiles.end(),[](auto&a,auto&b){if(a.second!=b.second)return a.second<b.second;return a.first.order>b.first.order;});
        for(auto pair:tiles){auto o=pair.first;float x=float(o.xywh[0]),y=float(o.xywh[1]),w=float(o.xywh[2]);Vec q[]={{x,y,0},{x+w,y,0},{x,y+16,0},{x+w,y+16,0}};quad(f,q,o.material,clut(o.material.clut),3,o.color&255,0);
            // Kind0 runs are SPRT copies (unit, 0CAB0 rows). Halved kinds are
            // generic FT4s whose endpoint UVs are the last texel; D420 reads
            // the top-left texel set (never that endpoint), as for generic
            // sprite parts. Screen-space corners, unit depth.
            if(!unit_overlay_texels(f,o)){Vec s2[4];for(int k=0;k<4;k++)s2[k]={q[k].x,q[k].y,1};native_sample_set(&f.vertices[f.vertices.size()-6],s2,o.material.uv,0,0,1);}}
        tag(FAMILY_BACKDROP_GRID);
    }
    auto strips=section<SceneOverlayItem>(tick,SCENE_ENG1_PARALLAX_ITEMS);
    std::vector<SceneOverlayItem> strip_order;
    for(unsigned i=0;i<strips.n;i++)strip_order.push_back(strips[i]);
    std::stable_sort(strip_order.begin(),strip_order.end(),[](auto&a,auto&b){if(a.ot_slot!=b.ot_slot)return a.ot_slot<b.ot_slot;return a.order>b.order;});
    for(auto o:strip_order){float x=float(o.xywh[0]),y=float(o.xywh[1]),w=float(o.xywh[2]),h=float(o.xywh[3]);if(w<=0||h<=0)continue;Vec q[]={{x,y,0},{x+w,y,0},{x,y+h,0},{x+w,y+h,0}};quad(f,q,o.material,clut(o.material.clut),3,o.color&255,0);native_linear_rows(f,x,y,o.material);}
    tag(FAMILY_BACKDROP_STRIP);
    // Identified ENG1 1EFA0/1EFE0 2D backdrop writers. Their immutable
    // upstream anchors are retained separately; rectangles/material/clip
    // carry the actual authored constant-pixel sprite semantics.
    auto backdrop_items=section<SceneOverlayItem>(tick,SCENE_OVERLAY_ITEMS);
    std::vector<SceneOverlayItem> backdrop_order;
    for(unsigned i=0;i<backdrop_items.n;i++)if(backdrop_items[i].kind==SCENE_UI_BACKDROP&&(backdrop_items[i].flags&5)==5)backdrop_order.push_back(backdrop_items[i]);
    std::stable_sort(backdrop_order.begin(),backdrop_order.end(),[](auto&a,auto&b){return a.order<b.order;});
    for(auto o:backdrop_order){float x=float(o.xywh[0]),y=float(o.xywh[1]),w=float(o.xywh[2]),h=float(o.xywh[3]);if(w<=0||h<=0)continue;Vec q[]={{x,y,0},{x+w,y,0},{x,y+h,0},{x+w,y+h,0}};quad(f,q,o.material,clut(o.material.clut),3,o.color&255,0);std::copy(o.clip,o.clip+4,f.batches.back().clip);
        // Native code64 copies one texel per logical pixel (0CAB0).
        native_linear_rows(f,x,y,o.material);
    }
    tag(FAMILY_BACKDROP_ITEM);
    auto meshes=section<SceneMesh>(assets,SCENE_MESHES);auto points=section<uint32_t>(assets,SCENE_PACKED_POINTS);
    auto faces=section<SceneMeshFace>(assets,SCENE_FACES);auto mats=section<SceneMaterial>(assets,SCENE_MATERIALS);
    auto cells=section<SceneEng1Cell>(tick,SCENE_ENG1_CELLS);auto trig=section<int16_t>(assets,SCENE_SINE);
    auto selectors=section<int16_t>(assets,SCENE_ENG1_MESH_SELECTORS);
    auto bases=section<SceneEng1CellBasis>(tick,SCENE_ENG1_CELL_BASIS);
    auto colors=section<uint32_t>(tick,SCENE_ENG1_COLORS);
    auto key=[](int row,int column,int layer){return(uint64_t(uint16_t(layer))<<32)|(uint64_t(uint16_t(row))<<16)|uint16_t(column);};
    std::unordered_map<uint64_t,const SceneEng1CellBasis*> cell_basis;
    for(unsigned i=0;i<bases.n;i++)cell_basis.emplace(key(bases[i].row,bases[i].column,bases[i].layer),&bases[i]);
    // Original visit cache is reset per layer. Prove a unique authored basis
    // for every retained cylinder key; sentinel and straight-key collisions
    // lack producer-time provenance and are omitted, never guessed.
    auto resident_cells=section<SceneEng1Cell>(tick,SCENE_ENG1_RESIDENT_CELLS);
    std::unordered_map<uint64_t,std::tuple<int,int,uint32_t>> orbit_bases;
    std::unordered_set<uint64_t> unsafe_orbits,straight_keys,normal_orbits;
    auto orbit_key=[&](const SceneEng1Cell &c){int32_t k=(int32_t((c.angles>>12)&4095)+s.transform[4])|0x4000;return(uint64_t(uint32_t(c.layer))<<32)|uint32_t(k);};
    for(unsigned i=0;i<resident_cells.n;i++){auto c=resident_cells[i];if(c.row_variant>>14)continue;int32_t k=-int32_t((c.angles&4095)+s.transform[4]);straight_keys.insert((uint64_t(uint32_t(c.layer))<<32)|uint32_t(k));}
    for(unsigned i=0;i<resident_cells.n;i++){auto c=resident_cells[i];if(!(c.row_variant>>14))continue;auto k=orbit_key(c);auto it=cell_basis.find(key(c.row,c.column,c.layer));
        unsigned id=(c.packed>>1)&1023;
        if(id&&id<=meshes.n&&id<=selectors.n&&meshes[id-1].point_count&&selectors[id-1]!=1)normal_orbits.insert(k);
        if(it==cell_basis.end()||uint32_t(k)==UINT32_MAX||straight_keys.count(k)){unsafe_orbits.insert(k);continue;}
        auto b=std::make_tuple(it->second->reference_x,it->second->reference_z,c.row_variant);auto old=orbit_bases.emplace(k,b);if(!old.second&&old.first->second!=b)unsafe_orbits.insert(k);
    }
    if(wide){auto resident=section<SceneEng1Cell>(tick,SCENE_ENG1_RESIDENT_CELLS);if(resident.n)cells=resident;}
    if(trig.n!=4096)throw std::runtime_error("ENG1 camera trig missing");
    auto C=[&](int angle){return trig[angle&4095]/4096.f;};auto S=[&](int angle){return C(angle-1024);};
    // BB00, with roll zero and the engine's cosine lookup. Native prep0
    // stores a transformed cell origin as translation; prep1 adds it before
    // transform. Their continuous 3D factoring adds that origin exactly once.
    auto matrix=[&](int pitch,int yaw){float sp=C(pitch),cp=S(pitch),sy=C(yaw),cy=S(yaw);
        return Matrix{{{sy,cy*cp,cy*sp},{0,sp,-cp},{-cy,cp*sy,sy*sp}}};};
    struct CellVisit {SceneEng1Cell cell;const SceneEng1CellBasis *basis;uint64_t rank;bool ordered;};
    std::vector<CellVisit> cell_visits;
    auto wrapped=section<SceneEng1CellVisit>(tick,SCENE_ENG1_CELL_VISITS);
    if(s.mode==1||s.mode==2){
        for(unsigned i=0;i<wrapped.n;i++){
            auto visit=wrapped[i];if(visit.resident_cell>=resident_cells.n)throw std::runtime_error("ENG1 visit owner");
            auto c=resident_cells[visit.resident_cell];auto it=cell_basis.find(key(c.row,c.column,c.layer));
            c.row=visit.geometry_row;c.column=visit.geometry_column;
            cell_visits.push_back({c,it==cell_basis.end()?nullptr:it->second,visit.rank,true});
        }
    }else for(unsigned i=0;i<cells.n;i++){
        auto c=cells[i];auto it=cell_basis.find(key(c.row,c.column,c.layer));uint64_t rank=0;
        bool ordered=eng1_terrain::native_visit_rank(s,c,rank);
        cell_visits.push_back({c,it==cell_basis.end()?nullptr:it->second,rank,ordered});
    }
    for(auto visit:cell_visits){
        auto c=visit.cell;unsigned id=(c.packed>>1)&1023;if(!id||id>meshes.n)continue;
        bool curved=(c.row_variant>>14)!=0;const SceneEng1CellBasis *basis=nullptr;
        basis=visit.basis;bool selector1=curved&&selectors.n==meshes.n&&selectors[id-1]==1;
        if(curved&&(!basis||selectors.n!=meshes.n||unsafe_orbits.count(orbit_key(c))))continue;
        // At zero pitch, a selector1-only orbit cancels its cached column
        // translation. A nonempty normal-cylinder hit can alter that cached Y
        // without updating the column owner; refuse that case, never infer it.
        if(selector1&&((s.transform[3]&4095)||(c.row_variant>>14)!=1||normal_orbits.count(orbit_key(c))))continue;
        auto m=meshes[id-1];int theta=s.transform[4],turn=-int((c.angles&4095)+theta);
        auto r=matrix(s.transform[3],turn-((turn|s.transform[3])?1:0));
        float dx=(c.section_x-double(s.transform[0]))/4096.f,dz=(c.section_z-double(s.transform[2]))/4096.f;
        Vec t{2*(dx*C(theta)-dz*S(theta)),0,2*(s.camera_z_base-s.camera_z+dz*C(theta)+dx*S(theta))};
        Vec origin{float(64*(c.row-int(c.row_variant&16383))),float(64*c.column-s.transform[1]),float(c.height-s.camera_z_base)};
        std::vector<Vec> p;bool winding=(c.packed&1)!=0;
        for(uint32_t i=0;i<m.point_count;i++){
            auto w=points[m.first_point+i];Vec v{winding?s8(w):64-s8(w),s16(w>>8),s8(w>>24)};
            p.push_back(selector1?eng1_terrain::selector1_point(s,c,basis->reference_x,basis->reference_z,w,trig.p):curved?eng1_terrain::cylinder_point(s,c,basis->reference_x,basis->reference_z,w,trig.p):add(mul(r(add(v,origin)),2),t));
        }
        if(wide){
            // Private homogeneous frustum test, only over retained points.
            // No canonical row/column stops, activation or resources are changed.
            bool left=true,right=true,top=true,bottom=true,near=true;
            for(auto q:p){left&=s.focal*q.x+(s.center_x+54.f)*q.z<0;right&=s.focal*q.x+(s.center_x-374.f)*q.z>0;
                top&=s.focal*q.y+s.center_y*q.z<0;bottom&=s.focal*q.y+(s.center_y-240.f)*q.z>0;near&=q.z<4;}
            if(left||right||top||bottom||near)continue;
        }
        int native_depth=selector1?eng1_terrain::selector1_depth(s,c,basis->reference_x,basis->reference_z,trig.p):curved?eng1_terrain::cylinder_depth(s,c,basis->reference_x,basis->reference_z,trig.p):eng1_cell_depth(s,c,trig);
        // Native per-cell near rejection (not a screen bound). 2E3B0 returns -1
        // when the WORD MAC Z at visit+10 is below 0xC0 (2E54C, untilted) or
        // 0x100 (2E5C5, turned/pitched); 2E7A0 when B870's quarter Z is below
        // 0x40 (2EA2E). 2DF20 then emits no face (2E003). Selector1 2EF60 has no
        // rejection. This applies in 16:9 too. The column/row projection stops
        // set before these tests are screen bounds and are not replayed here.
        if(selector1?false:curved?native_depth<0x40:
            eng1_cell_z(s,c,trig)<(((turn|s.transform[3])!=0)?0x100:0xC0)){f.terrain_native_culled+=m.face_count;continue;}
        // Native integer SXY of this cell's points (eng1_terrain.hpp,
        // 2E600..2F340 through host B920). Inside the original 320x240 view
        // 2DF20's NCLIP on v0..v2 selects the face and the GPU then draws
        // both triangles; outside it continuous sidedness stays (README).
        int16_t nsx[256],nsy[256];if(m.point_count>256)throw std::runtime_error("ENG1 terrain point count");
        if(uint64_t(m.first_point)+m.point_count>points.n)throw std::runtime_error("ENG1 terrain point extent");
        eng1_terrain::native_points(s,c,curved,selector1,basis?basis->reference_x:0,basis?basis->reference_z:0,points.p+m.first_point,m.point_count,trig.p,nsx,nsy);
        static const bool record=[]{const char *p=getenv("HERCULES_SCENE_COVERAGE");return p&&*p;}();
        for(uint32_t i=0;i<m.face_count;i++){
            auto face=faces[m.first_face+i];Vec q[4];float z=0;for(int k=0;k<4;k++){q[k]=p.at(face.vertex[k]);z+=q[k].z*.25f;}
            auto mat=mats[face.material];
            uint8_t red=128;uint64_t visit_rank=visit.rank;
            if(mat.flags&1){
                if(!basis||(!selector1&&!(c.flags&8)&&!(basis->flags&1))||!colors.n||!visit.ordered||
                    !eng1_terrain::face_red(c,points[m.first_point+face.vertex[0]],basis->corners,colors.p,colors.n,selector1||(c.flags&8)!=0,red))continue;
            }
            int16_t fx[4],fy[4];int x0=32767,x1=-32768,y0=32767,y1=-32768;
            for(int k=0;k<4;k++){fx[k]=nsx[face.vertex[k]];fy[k]=nsy[face.vertex[k]];x0=std::min<int>(x0,fx[k]);x1=std::max<int>(x1,fx[k]);y0=std::min<int>(y0,fy[k]);y1=std::max<int>(y1,fy[k]);}
            int side=0;
            if(x1>=0&&x0<320&&y1>=0&&y0<240){int32_t mac0=eng1_terrain::native_nclip(fx,fy);side=(winding?mac0>0:mac0<0)?-1:1;}
            const uint8_t record_flags=uint8_t(((mat.flags&1)?TERRAIN_SEMI:0)|(curved?TERRAIN_CURVED:0));
            int bucket=0x4ff-native_depth-int(face.material_word>>24);
            if(side<0){if(record)eng1_terrain_record(f,s,c,q,winding,i,record_flags,side,fx,fy,bucket);continue;}
            int fog=std::clamp((native_depth-64)>>std::min(s.fog_shift,30),0,s.fog_limit);
            int row=clut(uint16_t(mat.clut|uint16_t(0x7830+(fog<<6))));
            quad(f,q,mat,row,0,red,(mat.flags&1)?2:1);f.batches.back().depth=z;eng1_native_raster(f);
            if(mat.flags&1)f.batches.back().native_sequence=(UINT64_C(1)<<63)|(visit_rank<<8)|i;
            f.batches.back().native_bucket=bucket;
            for(size_t j=f.vertices.size()-6;j<f.vertices.size();j++){f.vertices[j].pad=side>0?0.f:winding?2.f:1.f;f.vertices[j].bias=float(bucket);}
            if(record)eng1_terrain_record(f,s,c,q,winding,i,record_flags,side,fx,fy,bucket);
        }
    }
    tag(FAMILY_TERRAIN);
    auto object_poses=section<SceneEng1ObjectPose>(tick,SCENE_ENG1_OBJECT_POSES);
    auto object_streams=section<uint8_t>(tick,SCENE_ENG1_OBJECT_STREAMS);
    auto object_actors=section<SceneActor>(tick,SCENE_ENG1_OBJECT_ACTORS);
    if(object_actors.n!=object_poses.n)throw std::runtime_error("ENG1 object owner copies");
    auto object_shapes=section<SceneObjectShape>(assets,SCENE_OBJECT_SHAPES);
    auto object_blocks=section<SceneObjectBlock>(assets,SCENE_OBJECT_BLOCKS);
    auto object_faces=section<SceneObjectFace>(assets,SCENE_OBJECT_FACES);
    auto object_points=section<uint32_t>(assets,SCENE_OBJECT_POINTS);
    auto object_cache=section<uint8_t>(assets,SCENE_OBJECT_CACHE);
    // Replay of 31330/31470/31540 over retained data, in native processing
    // order: the 64-slot vertex scratch (data_010+18, persistent between
    // handler calls) and the frame export cache 70840 (reset by 31330).
    // Handlers: 18F80 mode0/1, 31990 mode2 (transform listed slot, move its
    // previous value), 31A70 mode3 (morph w_034->w_036 by +4C, 18F80 if 0),
    // 32A30 mode4, 31A20 mode5 (cache copies), 31BC0 mode6 (morph+cache),
    // 32AA0 mode7. A slot is either computed from retained inputs or unknown;
    // faces that read an unknown slot are refused, never guessed.
    // pin: 32A30 (mode4) writes the ordering Z 0xC00 for every point instead
    // of its MAC Z (32AA0, mode7, differs only there). Modern keeps the shape
    // and depth-tests it as if its origin were at Z 0xC00 (scale 0xC00/originZ).
    struct Slot {Vec p{};int z=0;bool known=false;float pin=0;};
    std::array<Slot,256> scratch{};std::vector<Slot> exports;bool exports_lost=false,morph_pointer_zero=false; // 31330: g_70C40=g_70840
    using eng1_terrain::add32;using eng1_terrain::mul32;
    auto sub32=[](int32_t a,int32_t b){return int32_t(uint32_t(a)-uint32_t(b));};
    auto poison=[&]{for(auto &x:scratch)x.known=false;};
    auto blocks_of=[&](uint32_t shape){std::vector<uint32_t> r;for(uint32_t bi=0;bi<object_blocks.n;bi++)if(object_blocks[bi].shape==shape)r.push_back(bi);return r;};
    auto resolved=[&](uint32_t frame){return frame&&frame<=object_shapes.n&&object_shapes[frame-1].id==frame&&object_shapes[frame-1].point_count;}; // catalog slot i-1 is directory entry i
    auto xform=[&](const Eng1ObjectTransform &m,const int32_t in[3],bool fixed_z){
        Slot o;int32_t sum[3]{};float out[3];
        for(int row=0;row<3;row++){for(int k=0;k<3;k++)sum[row]=add32(sum[row],mul32(m.r[row*3+k],in[k]));out[row]=m.t[row]+sum[row]/4096.f;}
        o.p={out[0],out[1],out[2]};o.z=fixed_z?0xc00:std::max(1,int(int16_t(add32(sum[2]>>12,m.t[2]))));o.known=true;
        if(fixed_z&&m.t[2]>=64)o.pin=3072.f/float(m.t[2]);return o;};
    auto plain=[](uint32_t w,int32_t in[3]){in[0]=int16_t(w>>8);in[1]=int8_t(w>>24);in[2]=int8_t(w);}; // 18F80: v>>8, (s8)v
    auto doubled=[](uint32_t w,int32_t in[3]){uint32_t pair=uint32_t(int32_t(w)>>8)<<1;in[0]=int16_t(pair);in[1]=int16_t(pair>>16);in[2]=int16_t(int8_t(w)*2);};
    // 31A70/31BC0 integer morph; pair[0]=mid+(hi<<16) keeps the native borrow.
    auto morph=[&](uint32_t ua,uint32_t ub,int32_t t,int32_t in[3]){
        int32_t a=int32_t(ua),b=int32_t(ub),ah=a>>24,bh=b>>24,am=int32_t(ua<<8)>>16,bm=int32_t(ub<<8)>>16;
        int32_t hi=add32(mul32(sub32(bh,ah),t)>>8,ah);
        int32_t pair0=add32(add32(mul32(sub32(bm,am),t)>>8,am),int32_t(uint32_t(hi)<<16));
        int32_t pair1=add32(mul32(sub32(int8_t(b),int8_t(a)),t)>>8,int8_t(a));
        in[0]=int16_t(pair0);in[1]=int16_t(uint32_t(pair0)>>16);in[2]=int16_t(pair1);};
    auto cached=[&](uint32_t c){return !exports_lost&&c<exports.size()?exports[c]:Slot{};};
    struct Target {std::vector<std::pair<bool,uint32_t>> seq;size_t src=0;bool zero=true;};
    auto target_of=[&](uint32_t frame){Target r;if(!resolved(frame))return r;
        for(auto bi:blocks_of(frame)){auto b=object_blocks[bi];for(uint32_t i=0;i<b.point_count;i++)r.seq.push_back({true,object_points[b.first_point+i]});r.seq.push_back({false,0});}
        return r;};
    auto target_read=[&](Target &tg){auto at=tg.src++;return at<tg.seq.size()?tg.seq[at]:std::pair<bool,uint32_t>{false,0};};
    auto stream_byte=[&](const SceneEng1ObjectPose &pose,uint32_t at,int &out){
        if(at>=pose.stream_bytes||uint64_t(pose.first_stream)+at>=object_streams.n)return false;out=object_streams[pose.first_stream+at];return true;};
    // One handler call for one vertex block. Returns false when its writes
    // cannot be reproduced; the caller then poisons the scratch.
    auto handler=[&](const SceneActor &a,const SceneEng1ObjectPose &pose,const Eng1ObjectTransform &m,const SceneObjectBlock &block,Target &tg)->bool{
        uint32_t count=block.point_count,mode=a.render_mode;int32_t in[3];int32_t t=int32_t(a.animation_fraction);
        auto val=[&](uint32_t i){return object_points[block.first_point+i];};
        if(mode==1&&(a.render_flags&0x2000000))return false; // 32920 radial
        if(mode==0||mode==1||(mode==3&&!t)){for(uint32_t i=0;i<count;i++){plain(val(i),in);scratch[i]=xform(m,in,false);}return true;}
        if(mode==4||mode==7){for(uint32_t i=0;i<count;i++){doubled(val(i),in);scratch[i]=xform(m,in,mode==4);}return true;}
        if(mode==3){for(uint32_t i=0;i<count;i++){auto b=target_read(tg);if(b.first){morph(val(i),b.second,t,in);scratch[i]=xform(m,in,false);}else scratch[i]=Slot{};}
            tg.src++;tg.zero=false;return true;}
        if(mode==2||mode==5){int n;if(!stream_byte(pose,0,n)||!n)return false;
            for(int k=0;k<n;k++){int p0,p1;if(!stream_byte(pose,1+2*k,p0)||!stream_byte(pose,2+2*k,p1))return false;
                if(mode==5){scratch[p0]=cached(uint32_t(p1));continue;}
                Slot fresh{};if(uint32_t(p0)<count){plain(val(p0),in);fresh=xform(m,in,false);}
                scratch[p1]=scratch[p0];scratch[p0]=fresh;}
            return true;}
        if(mode==6){uint32_t s=1;int n;bool lost=!stream_byte(pose,s,n);
            for(uint32_t i=0;i<count;i++){
                if(lost){scratch[i]=Slot{};tg.src++;continue;}
                if(int(i)==n){int c;if(!stream_byte(pose,s+1,c)){lost=true;scratch[i]=Slot{};tg.src++;continue;}
                    s+=2;scratch[i]=cached(uint32_t(c));if(!stream_byte(pose,s,n))lost=true;tg.src++;}
                else{auto b=target_read(tg);if(b.first){morph(val(i),b.second,t,in);scratch[i]=xform(m,in,false);}else scratch[i]=Slot{};}
            }
            tg.src++;tg.zero=false;return true;}
        return false;
    };
    // 31540's w&8, w&4 faces follow g_6ffbc (SceneEffects bit1, known bit2);
    // an unknown gate keeps them hidden, never widened.
    auto object_fx=section<SceneEffects>(tick,SCENE_EFFECTS);
    bool face_gate=object_fx.n&&(object_fx[0].flags&4)&&(object_fx[0].flags&2);
    for(unsigned oi=0;oi<object_poses.n;oi++){
        auto pose=object_poses[oi];
        if(pose.flags&SCENE_POSE_CACHE_BASE){
            // 31330 byte_020: native export count before this owner.
            if(exports_lost||(exports.size()&255)!=pose.cache_base){exports.assign(pose.cache_base,Slot{});poison();f.object_cache_resyncs++;}
            exports_lost=false;
        }
        bool known=!(pose.flags&SCENE_POSE_UNKNOWN);
        if(pose.flags&SCENE_POSE_PARENT){
            // 31470: 32810 + translation only (no 31D30), first block, and
            // g_70C44 left from the previous 31540 call (only zero is replayed).
            if(!known){poison();exports_lost=true;continue;}
            auto a=object_actors[oi];if(!a.frame)continue;
            if(!resolved(a.frame)){poison();continue;}
            auto blocks=blocks_of(a.frame);auto m=eng1_object_transform(a,pose,0,s.transform[3],trig);
            Target tg=morph_pointer_zero?target_of(a.next_frame):Target{}; // nonzero: unknown target
            if(blocks.empty()||!handler(a,pose,m,object_blocks[blocks[0]],tg))poison();
            if(a.render_mode==6||(a.render_mode==3&&a.animation_fraction))morph_pointer_zero=false;
            continue;
        }
        if(!known||!resolved(object_actors[oi].frame)){poison();exports_lost=true;morph_pointer_zero=false;f.object_unknown_owners++;continue;}
        auto a=object_actors[oi];
        auto transform=eng1_object_transform(a,pose,object_shapes[a.frame-1].origin_packed,s.transform[3],trig);
        Target tg=target_of(a.next_frame); // 31540 resets g_70C44
        bool draw=(pose.flags&SCENE_POSE_DRAW)!=0;
        for(auto bi:blocks_of(a.frame)){
            auto block=object_blocks[bi];
            if(!handler(a,pose,transform,block,tg))poison();
            for(unsigned fi=0;fi<block.face_count&&draw;fi++){
                auto face=object_faces[block.first_face+fi];Vec q[4];bool valid=true;
                for(int k=0;k<4;k++){unsigned index=face.vertex[k];if(index>=64||!scratch[index].known){valid=false;break;}q[k]=scratch[index].p;}
                if(!valid){f.object_unknown_faces++;continue;}unsigned flags=face.topology>>24;
                if((flags&8)&&!(flags&1)&&(flags&4)&&!face_gate){f.object_gated_faces++;continue;} // 31540: w&8, w&4 skipped while g_6ffbc==0
                int z=scratch[face.vertex[0]].z+scratch[face.vertex[2]].z;
                float pin=scratch[face.vertex[0]].pin;if(!(scratch[face.vertex[2]].pin>0))pin=0;
                if(a.render_flags&64){z=(z+scratch[face.vertex[1]].z+scratch[face.vertex[3]].z)>>4;if(!(scratch[face.vertex[1]].pin>0&&scratch[face.vertex[3]].pin>0))pin=0;}else z>>=3;
                z=std::min(z,0x4bf);int bucket=0x4bf-z;
                auto mat=face.material;mat.flags=(mat.flags&~1u)|((pose.color>>25)&1);
                int fog=std::clamp(pose.native_depth>>5,1,29);
                quad(f,q,mat,clut(uint16_t(mat.clut|uint16_t(0x7830+(fog<<6)))),0,pose.color&255,(mat.flags&1)?2:1);eng1_native_raster(f);
                auto &batch=f.batches.back();batch.native_bucket=bucket;batch.native_sequence=(UINT64_C(1)<<62)|(uint64_t(pose.order)<<24)|(uint64_t(bi)<<12)|fi;
                // 31540 retains nonnegative screen area. Camera-space Y maps
                // to the same downward screen Y; CLOCKWISE is GPU front here.
                for(size_t vi=f.vertices.size()-6;vi<f.vertices.size();vi++){f.vertices[vi].bias=float(bucket);f.vertices[vi].pad=(flags&8)&&(flags&1)?0.f:1.f;f.vertices[vi].sample_u=pin;}
            }
            // 31540 exports after the block's faces (cache bytes & 3F).
            for(uint32_t ci=0;ci<block.cache_count;ci++)exports.push_back(scratch[object_cache[block.first_cache+ci]&63]);
        }
        morph_pointer_zero=!(a.render_mode==6||(a.render_mode==3&&a.animation_fraction));
    }
    // An empty producer section is authoritative too: it means no admitted
    // draws this tick, not permission to rebuild endpoint actors.
    tag(FAMILY_OBJECT);
    auto sprites=section<SceneEng1Sprite>(tick,SCENE_ENG1_SPRITES);
    auto sprite_parts=section<SceneEng1SpritePart>(tick,SCENE_ENG1_SPRITE_PARTS);
    if(sprites.p){
        auto add32=[](int32_t a,int32_t b){return int32_t(uint32_t(a)+uint32_t(b));};
        auto sub32=[](int32_t a,int32_t b){return int32_t(uint32_t(a)-uint32_t(b));};
        auto mul32=[](int32_t a,int32_t b){return int32_t(uint32_t(a)*uint32_t(b));};
        for(uint32_t si=0;si<sprites.n;si++){
            const auto &notice=sprites[si];const auto &d=notice.draw;const auto &a=d.state;
            // 03CD0 rejects unknown_010<=0 BEFORE dispatch; 30A20 (family 2)
            // then reloads +0x10 from +0x3E when flag 0x2000 is set and indexes
            // ot[0x4BF-depth] with no further gate. The notice samples +0x10
            // after the draw, so a family-2 notice may carry depth<=0 for a
            // packet the original did submit (native 03CD0 depth gate, 30A20).
            if((d.flags&5)!=5||(notice.family!=2&&d.native_depth<=0)||!d.part_count||notice.family<1||notice.family>3)continue;
            if(uint64_t(d.first_part)+d.part_count>sprite_parts.n)throw std::runtime_error("ENG1 sprite part extent");
            bool screen=(a.render_flags&0x40000000u)!=0;
            bool rotated=a.render_mode!=1&&a.rotation[2]!=0;
            int32_t sx=notice.scale_q8[0],sy=notice.scale_q8[1];
            // 04650/048B0 negate the facing origin AFTER its SAR8. Local
            // corners were already mirrored before their independent scale.
            int32_t ox=notice.origin[0],oy=notice.origin[1];
            bool flip=(a.render_flags&16)!=0;
            int32_t raw_ox=flip?-ox:ox;
            int32_t pivot_x=mul32(raw_ox,sx)>>8,pivot_y=mul32(oy,sy)>>8;
            if(flip)pivot_x=-pivot_x;
            float z=screen?d.native_depth*4.f:notice.camera[2];
            if(notice.family==1&&(!(z>0)||!std::isfinite(z)||s.focal<=0))continue;
            for(uint32_t pi=0;pi<d.part_count;pi++){
                const auto &entry=sprite_parts[d.first_part+pi];const auto &p=entry.part;Vec q[4];
                uint32_t nx[4]{},ny[4]{},nu[4]{},nv[4]{};
                for(int k=0;k<4;k++){
                    if(notice.family==1){
                        int32_t x=mul32(sub32(k&1?p.right:p.left,ox),sx)>>8;
                        int32_t y=mul32(sub32(k&2?p.bottom:p.top,oy),sy)>>8;
                        int32_t dx=x,dy=y;
                        if(rotated){
                            int32_t sn=notice.rotation_q15[0],cs=notice.rotation_q15[1];
                            dx=sub32(mul32(cs,x),mul32(sn,y))>>16;
                            dy=add32(mul32(sn,x),mul32(cs,y))>>16;
                        }
                        dx=add32(pivot_x,dx);dy=add32(pivot_y,dy);
                        // Native stores WORD coordinates. Retain their wrapping
                        // while lifting model offsets about the observed camera
                        // point, rather than consuming packet screen geometry.
                        int32_t px=int16_t(add32(d.screen[0],dx)),py=int16_t(add32(d.screen[1],dy));
                        int lane=k==2?3:k==3?2:k;nx[lane]=uint32_t(px);ny[lane]=uint32_t(py);
                        nu[lane]=uint32_t(p.material.uv[k]&255)<<16;nv[lane]=uint32_t(p.material.uv[k]>>8)<<16;
                        if(screen)q[k]={(px-s.center_x)*z/s.focal,(py-s.center_y)*z/s.focal,z};
                        else q[k]={notice.camera[0]+(px-d.screen[0])*z/s.focal,
                            notice.camera[1]+(py-d.screen[1])*z/s.focal,z};
                    }else{
                        // 30A20/30790's installed GTE transform already carries
                        // their scale, rotation and draw-local floor translation.
                        float x=float(k&1?p.right:p.left),y=float(k&2?p.bottom:p.top);
                        q[k]={d.translation[0]+(d.rotation_q12[0]*x+d.rotation_q12[1]*y)/4096.f,
                            d.translation[1]+(d.rotation_q12[3]*x+d.rotation_q12[4]*y)/4096.f,
                            d.translation[2]+(d.rotation_q12[6]*x+d.rotation_q12[7]*y)/4096.f};
                    }
                }
                quad(f,q,p.material,clut(p.material.clut),0,entry.color&255,2);
                // D549->CAB0 / E7BB->C8F0 sample [u0,u1) x [v0,v1).
                // Preserve native UV fields in the snapshot; choose this
                // sampler only through the original exact shape predicate.
                bool rect=notice.family==1&&renderer_quad_direct_shape_eligible(4,nx,ny,nu,nv)&&
                    (!(p.material.flags&1)||(entry.color&255)==128);
                // Generic D420's exact unit X-flip fetches Umax..Umin+1,
                // Vmin..Vmax-1 before increments (DC3E..DC9A). Negating X
                // reuses the contract's axis/unit equations without treating
                // this as CAB0. Other generic slopes keep their current path.
                uint32_t reversed_x[4];for(int k=0;k<4;k++)reversed_x[k]=0u-nx[k];
                bool flip_rect=notice.family==1&&!(p.material.flags&1)&&nx[0]!=nx[1]&&
                    renderer_i32_bits_le(nx[1],nx[0])&&renderer_quad_direct_shape_eligible(4,reversed_x,ny,nu,nv);
                auto &batch=f.batches.back();batch.native_bucket=0x4bf-d.native_depth;
                batch.native_sequence=(uint64_t(d.order)<<16)|pi;
                std::copy(d.clip,d.clip+4,batch.clip);
                for(size_t j=f.vertices.size()-6;j<f.vertices.size();j++){f.vertices[j].bias=float(batch.native_bucket);if(rect)f.vertices[j].pad=3;else if(flip_rect)f.vertices[j].pad=4;}
                if(!rect&&!flip_rect)native_sample_set(&f.vertices[f.vertices.size()-6],q,p.material.uv,float(s.center_x),float(s.center_y),float(s.focal));
            }
        }
    tag(FAMILY_SPRITE_NOTICE);
    }else{
    auto actors=section<SceneActor>(tick,SCENE_ACTORS);auto parts=section<SceneSpritePart>(tick,SCENE_SPRITE_PARTS);
    auto info=section<SceneActorRenderInfo>(tick,SCENE_ACTOR_RENDER_INFO);
    for(uint32_t i=0;i<actors.n&&i<info.n;i++){
        auto a=actors[i];auto ri=info[i];if(a.render_mode!=0||!(ri.status&2)||ri.native_depth<=0||(a.render_flags&0x40000000u))continue;
        // 03F60 is a depth-scaled screen-facing assembly. These are retained
        // completed-draw anchors, lifted to camera XYZ; no packet XY is read.
        float z=ri.native_depth*4.f,cx=(ri.screen[0]-s.center_x)*z/s.focal,cy=(ri.screen[1]-s.center_y)*z/s.focal;
        float sx=(a.scale[0]*(s.focal>>1)/ri.native_depth)/256.f;
        float sy=((a.render_flags&128?a.scale[1]:a.scale[0])*(s.focal>>1)/ri.native_depth)/256.f;
        // Rotated/paired/group submissions are not reconstructible from this
        // endpoint assembly alone. Keep them out of the ordinary route.
        if(a.rotation[2]||(a.render_flags&0x26800000u)||((a.render_flags&0x8000000u)&&a.next_frame))continue;
        for(uint32_t pi=0;pi<a.part_count;pi++){
            auto p=parts[a.first_part+pi];if(p.material.flags&1)continue; // 311A0 effective colour not yet in ENG1 snapshots.
            float x[2]={float(p.left),float(p.right)},y[2]={float(p.top),float(p.bottom)};Vec q[4];
            for(int k=0;k<4;k++)q[k]={cx+x[k&1]*sx*z/s.focal,cy+y[k>>1]*sy*z/s.focal,z};
            quad(f,q,p.material,clut(p.material.clut),0,ri.shade_scale,2);f.batches.back().depth=z;
            auto &b=f.batches.back();b.native_bucket=0x4bf-ri.native_depth;b.native_sequence=(uint64_t(i)<<32)|pi;
            for(size_t j=f.vertices.size()-6;j<f.vertices.size();j++)f.vertices[j].bias=float(b.native_bucket);
        }
    }
    tag(FAMILY_ACTOR_SPRITE);
    auto submissions=section<SceneSubmission>(tick,SCENE_SUBMISSIONS);auto submitted_parts=section<SceneSpritePart>(tick,SCENE_SUBMISSION_PARTS);
    for(uint32_t si=0;si<submissions.n;si++){
        auto d=submissions[si];if((d.flags&5)!=5||d.owner_actor>=actors.n||d.native_depth<=0)continue;
        for(uint32_t pi=0;pi<d.part_count;pi++){
            auto p=submitted_parts[d.first_part+pi];Vec q[4];
            for(int k=0;k<4;k++){
                float x=float(k&1?p.right:p.left),y=float(k&2?p.bottom:p.top);
                q[k]={d.translation[0]+(d.rotation_q12[0]*x+d.rotation_q12[1]*y)/4096.f,
                    d.translation[1]+(d.rotation_q12[3]*x+d.rotation_q12[4]*y)/4096.f,
                    d.translation[2]+(d.rotation_q12[6]*x+d.rotation_q12[7]*y)/4096.f};
            }
            quad(f,q,p.material,clut(p.material.clut),0,d.color&255,2);
            auto &b=f.batches.back();b.native_bucket=0x4bf-d.native_depth;
            b.native_sequence=(uint64_t(d.owner_actor)<<32)|(uint64_t(d.order)<<8)|pi;
            std::copy(d.clip,d.clip+4,b.clip);
            for(size_t j=f.vertices.size()-6;j<f.vertices.size();j++)f.vertices[j].bias=float(b.native_bucket);
        }
    }
    }
    tag(FAMILY_SUBMISSION);
    // 027A0/02920 effect triangles: the first vertex is the GTE-projected
    // effect vertex (camera MAC); x1=x0+dx1, x2=x0+dx2 and the absolute apex
    // y2 are native screen values, lifted about that camera point like the
    // sprite offsets above. Colour red is the E680 blended shade row.
    auto effects=section<SceneEng1EffectTriangle>(tick,SCENE_ENG1_EFFECT_TRIANGLES);
    for(uint32_t i=0;i<effects.n;i++){
        const auto &t=effects[i];float z=t.camera[2];
        if(!(z>0)||!std::isfinite(z)||s.focal<=0)continue;
        float k=z/float(s.focal);
        Vec q[3]={{t.camera[0],t.camera[1],z},{t.camera[0]+t.dx1*k,t.camera[1],z},{t.camera[0]+t.dx2*k,t.camera[1]+float(t.y2-t.screen[1])*k,z}};
        tri(f,q,t.material,clut(t.material.clut),t.color&255,t.bucket,(uint64_t(t.order)<<16)|t.index,t.clip);
    }
    tag(FAMILY_EFFECT);
    auto overlays=section<SceneOverlayItem>(tick,SCENE_OVERLAY_ITEMS);std::vector<SceneOverlayItem> hud;
    for(unsigned i=0;i<overlays.n;i++)if(overlays[i].kind==SCENE_UI_HUD&&(overlays[i].flags&5)==5)hud.push_back(overlays[i]);
    std::stable_sort(hud.begin(),hud.end(),[](auto&a,auto&b){return a.order<b.order;});
    // A nonpositive extent is RENDERER_SPRITE_NO_DRAW in the classic host too
    // (renderer_contract/hercules_sprite_geometry.c); counted, not drawn.
    for(auto o:hud){float x=float(o.xywh[0]),y=float(o.xywh[1]),w=float(o.xywh[2]),h=float(o.xywh[3]);if(w<=0||h<=0){f.hud_empty++;f.hud_empty_blended+=(o.material.flags&1)!=0;continue;}Vec q[]={{x,y,0},{x+w,y,0},{x,y+h,0},{x+w,y+h,0}};
        quad(f,q,o.material,clut(o.material.clut),o.anchor==2?2:1,o.color&255,3);unit_overlay_texels(f,o);std::copy(o.clip,o.clip+4,f.batches.back().clip);}
    tag(FAMILY_HUD);
    std::stable_sort(f.batches.begin(),f.batches.end(),[](const Batch&a,const Batch&b){if(a.pass!=b.pass)return a.pass<b.pass;if(a.pass==2){if(a.native_bucket!=b.native_bucket)return a.native_bucket<b.native_bucket;return a.native_sequence>b.native_sequence;}return false;});
    return f;
}
// ENG3 camera space of the GPU vertex shader (zero pitch): x right, y down, z forward.
static Vec eng3_camera(const SceneCamera &c,Vec p){double a=c.view[4]*tau/4096,sn=sin(a),cs=cos(a);double dx=p.x-c.view[0]/4096.,dz=p.z-c.view[2]/4096.;
    return{float(2*(cs*dx-sn*dz)),float(2*(p.y-c.view[1])),float(2*(sn*dx+cs*dz+c.height))};}
// Host polygon admission (HERCULES.EXE AC60 -> D420/E680, src/pc/host_raster_0c2e0.c):
// a polygon whose screen bounding box spans >= 0x800 in X or Y is not drawn.
// Its corners come from host 0B920: MAC Z below 1 is clamped to 1, so a corner
// at or behind the eye projects to |SX| ~ H*MACx (WORD-wrapped), i.e. outside
// any 0x800 span except in degenerate cases. Modern applies the same rule to
// native-space corners (zero-pitch factoring, centre/focal of the latched GTE):
// a face with a corner at camera Z < 1, or a projected span >= 0x800, is
// omitted exactly as the host omits it. Faces the host draws from wrapped
// garbage corners are not reproduced (lane e3geo; see port/modern/README.md).
static bool eng3_host_oversize(const SceneCamera &c,const Vec w[4]){
    double x0=1e300,x1=-1e300,y0=1e300,y1=-1e300;
    for(int i=0;i<4;i++){Vec q=eng3_camera(c,w[i]);if(!(q.z>=1))return true;
        double x=c.center_x+double(c.focal)*q.x/q.z,y=c.center_y+double(c.focal)*q.y/q.z;
        x0=std::min(x0,x);x1=std::max(x1,x);y0=std::min(y0,y);y1=std::max(y1,y);}
    return x1-x0>=0x800||y1-y0>=0x800;
}
// Diagnostic only: native-space screen XY and camera Z of a frame vertex.
Vec native_screen(const Frame &f,Vec p){Vec q=f.camera_space?p:eng3_camera(f.camera,p);float z=std::max(q.z,1e-3f);
    return{float(f.camera.center_x+f.camera.focal*q.x/z),float(f.camera.center_y+f.camera.focal*q.y/z),q.z};}
// Probe-only ENG3 terrain record (coverage diagnostics): projected corners.
static void eng3_terrain_record(Frame &f,const Vec w[4],int row,int column,int layer,uint32_t face,uint8_t flags){
    TerrainFace t{};t.first=uint32_t(f.vertices.size()-6);t.row=row;t.column=column;t.layer=uint8_t(layer);t.face=uint8_t(face);
    for(int i=0;i<4;i++){Vec q=eng3_camera(f.camera,w[i]);if(q.z<4)flags|=TERRAIN_NEAR;float z=std::max(q.z,1e-3f);
        t.x[i]=float(f.camera.center_x+f.camera.focal*q.x/z);t.y[i]=float(f.camera.center_y+f.camera.focal*q.y/z);}
    t.flags=flags;f.terrain_faces.push_back(t);
}
static Vec anchor(const SceneActor &a,Span<SceneLayer> layers,Span<SceneTrackCell> tracks,double &angle){
    auto l=layers[a.layer];float x=a.position[0]/65536.f,y=a.position[1]/65536.f,z=a.position[2]/65536.f;
    int row=std::clamp(int(floor(x/128)),0,int(l.track_count)-1);auto c=tracks[l.first_track+row];angle=-c.angle08*tau/4096;
    if(!c.curve){float off=x-c.pivot*128;return{float(c.x/4096.f+cos(angle)*z+sin(angle)*off),y,float(c.z/4096.f-sin(angle)*z+cos(angle)*off)};}
    auto pc=tracks[l.first_track+c.pivot];double aa=-c.angle0a*tau/4096;
    if(c.curve==1){double rad=1304-z,ang=aa+(x-c.pivot*128)*tau/8192-tau/4;return{float(pc.x/4096.f+cos(aa)*1304+sin(ang)*rad),y,float(pc.z/4096.f-sin(aa)*1304+cos(ang)*rad)};}
    double rad=1304+z,ang=aa-(x-c.pivot*128)*tau/8192+tau/4;
    return{float(pc.x/4096.f-cos(aa)*1304+sin(ang)*rad),y,float(pc.z/4096.f+sin(aa)*1304+cos(ang)*rad)};
}
/* ENG3 24BB0 actor anchor with the original integer arithmetic (lane e3geo):
 * BB00 matrix from (pitch,r,0) on the sine table data_014 (SCENE_SINE), BC30
 * x2, translation floored to even camera units ((..>>18)<<1, (x>>12)<<1),
 * position words narrowed by >>16, the curve angle advanced by the integer
 * (dist/2) step and radius via (T*k)>>12, then B740 (WORD MAC, Z>=1). The
 * native camera-space point is mapped back through eng3_camera's inverse, so
 * the GPU reproduces the drawn anchor (24A80 -> w_0c/w_0e) instead of a
 * continuous pose that differs by up to ~11 px at near depth. */
static int32_t nmul(int32_t a,int32_t b){return int32_t(uint32_t(a)*uint32_t(b));}
// Host BB00 (RotMatrix variant) on the data_014 sine table, angles narrowed to WORDs.
static void native_bb00(Span<int16_t> T,const int16_t r[3],int16_t m[3][3]){
    int32_t s0=T[r[0]&0xfff],c0=T[(r[0]-0x400)&0xfff],s1=T[r[1]&0xfff],c1=T[(r[1]-0x400)&0xfff],s2=T[r[2]&0xfff],c2=T[(r[2]-0x400)&0xfff];
    m[0][2]=int16_t(nmul(c1,s0)>>12);m[1][2]=int16_t(-c0);m[2][2]=int16_t(nmul(s1,s0)>>12);int16_t t1=int16_t(nmul(c1,c0)>>12);
    m[0][0]=int16_t((nmul(c2,t1)+nmul(s2,s1))>>12);m[0][1]=int16_t((nmul(s2,t1)-nmul(c2,s1))>>12);m[1][0]=int16_t(nmul(c2,s0)>>12);m[1][1]=int16_t(nmul(s2,s0)>>12);
    int16_t t2=int16_t(nmul(c0,s1)>>12);m[2][0]=int16_t((nmul(c2,t2)-nmul(c1,s2))>>12);m[2][1]=int16_t((nmul(s2,t2)+nmul(c2,c1))>>12);
}
// Host BC30: column j scaled by v[j] (Q12), narrowed to WORDs.
static void native_bc30(int16_t m[3][3],const int32_t v[3]){for(int i=0;i<3;i++)for(int j=0;j<3;j++)m[i][j]=int16_t(nmul(m[i][j],v[j])>>12);}
static bool native_anchor(const SceneActor &a,Span<SceneLayer> layers,Span<SceneTrackCell> tracks,Span<int16_t> T,const SceneCamera &cam,int32_t mac[3],int32_t *r_out=nullptr,int lift=0){
    if(T.n!=4096||a.layer>=layers.n)return false;
    auto l=layers[a.layer];int col=int(int16_t(uint32_t(a.position[0])>>16))>>7;if(col<0)col=0;if(col>=int(l.track_count))return false;
    auto c=tracks[l.first_track+col];const int32_t *v=cam.view;int yaw=v[4];
    int32_t s=T[yaw&0xfff],cc=T[(yaw-0x400)&0xfff],t[3],ang[3]={v[3],0,0};int16_t p[3];
    int16_t px=int16_t(uint32_t(a.position[0])>>16),pz=int16_t(uint32_t(a.position[2])>>16);
    if(!c.curve){
        int32_t dx=(c.x-v[0])>>6,dz=(c.z-v[2])>>6;
        t[0]=(int32_t(uint32_t(nmul(dx,s))-uint32_t(nmul(dz,cc)))>>18)<<1;t[1]=0;
        t[2]=((int32_t(uint32_t(nmul(dz,s))+uint32_t(nmul(dx,cc)))>>18)+cam.height)*2;
        ang[1]=-(c.angle08+yaw);p[0]=pz;p[2]=int16_t(px-(c.pivot<<7));
    }else{
        if(c.pivot>=l.track_count)return false;
        auto pc=tracks[l.first_track+c.pivot];int32_t an=-(c.angle0a+yaw),k;
        int32_t dz=(pc.z-v[2])>>6,dx=(pc.x-v[0])>>6;
        int32_t x=int32_t(uint32_t(nmul(dx,s))-uint32_t(nmul(dz,cc)))>>6,y=int32_t(uint32_t(nmul(dz,s))+uint32_t(nmul(dx,cc)))>>6;
        if(c.curve==1){x+=T[an&0xfff]*0x518;k=an+0x400;}else{x+=T[(an-0x800)&0xfff]*0x518;k=an-0x400;}
        t[0]=(x>>12)<<1;t[1]=0;y+=T[k&0xfff]*0x518;t[2]=((y>>12)+cam.height)<<1;
        if(c.curve==1){k=0x518-pz;an+=(px-(c.pivot<<7))/2-0x400;}else{k=pz+0x518;an-=(px-(c.pivot<<7))/2-0x400;}
        p[0]=int16_t((T[(an-0x400)&0xfff]*k)>>12);p[2]=int16_t((T[an&0xfff]*k)>>12);
    }
    p[1]=int16_t(int16_t(uint32_t(a.position[1])>>16)-lift-v[1]); // 058E0: lift = +0x26
    if(r_out)*r_out=-(c.angle08+yaw); // 24BB0 returns 2r; 24B00 keeps it in rot_070.pad (both cell kinds)
    int32_t s0=T[ang[0]&0xfff],c0=T[(ang[0]-0x400)&0xfff],s1=T[ang[1]&0xfff],c1=T[(ang[1]-0x400)&0xfff],s2=T[0],c2=T[0xc00];
    int16_t m[3][3];m[0][2]=int16_t((c1*s0)>>12);m[1][2]=int16_t(-c0);m[2][2]=int16_t((s1*s0)>>12);int16_t t1=int16_t((c1*c0)>>12);
    m[0][0]=int16_t((c2*t1+s2*s1)>>12);m[0][1]=int16_t((s2*t1-c2*s1)>>12);m[1][0]=int16_t((c2*s0)>>12);m[1][1]=int16_t((s2*s0)>>12);
    int16_t t2=int16_t((c0*s1)>>12);m[2][0]=int16_t((c2*t2-c1*s2)>>12);m[2][1]=int16_t((s2*t2+c2*c1)>>12);
    for(auto &row:m)for(auto &e:row)e=int16_t((int32_t(e)*0x2000)>>12);
    for(int i=0;i<3;i++)mac[i]=int16_t(((int32_t(m[i][0])*p[0]+int32_t(m[i][1])*p[1]+int32_t(m[i][2])*p[2])>>12)+t[i]);
    if(mac[2]<1)mac[2]=1;
    return true;
}
/* O01/O02 sprite order key (lane e3own). 23440/08CA0 prepend a sprite to
 * ot[0x7fe-(w_10&~3)] (w_10 = anchor MAC Z>>2, or +0x3e with 0x2000); a
 * semitransparent cell face sits in ot[clamp(0x7ff-visit.depth)-(uv>>24)].
 * The key 4*(0x7ff-slot) places both on the pass-2 depth scale (MAC Z units).
 * Faces use key-2, so on a shared slot the actor (inserted later by 08B20,
 * consumed first) is drawn under the face. Inside one slot the continuous
 * anchor depth (as before) orders actors, bodies and their 231A0 shadows. */
static float sprite_order(int32_t w,float continuous){float base=float(4*(w&~3));return base+4.f+std::clamp((continuous-base)/16.f,0.f,.999f);}
/* O15 clip band (058E0/059F0, lane e3own). An actor with flags_054&0x10000
 * is drawn between two F3 drawing-area packets in its own OT bucket: 058E0
 * re-projects the 24BB0 anchor vertex with Y lifted by +0x26 (still on the
 * cell matrix, RTPS) and clamps the waterline SY to 0..0xEF. With 0x20000 only
 * rows above it are drawn (h = SY; with 0x40000 the band ends at the old w_0e
 * and w_0e moves down by w_0e-SY); otherwise rows from SY down. Everything the
 * actor emits inside 08CA0/23440 (parts, 231A0 ground pass) shares the band.
 * L2 wading Hercules: flags 0x30000, band rows 0..166 at tick 2072. The band is
 * screen space in the 320x240 canvas, full width (16:9 included). */
static bool clip_band(const SceneActor &a,Span<SceneLayer> layers,Span<SceneTrackCell> tracks,Span<int16_t> T,const SceneCamera &cam,int band[4],int *shift=nullptr){
    if(!(a.render_flags&0x10000)||(a.render_flags&0x40000000))return false;
    int32_t m[3],n[3];if(!native_anchor(a,layers,tracks,T,cam,m,nullptr,a.y_offset)||!native_anchor(a,layers,tracks,T,cam,n))return false;
    auto sy=[&](const int32_t *q){int32_t h=int32_t(uint32_t(cam.focal)<<16)/q[2];return int(int16_t((nmul(h,q[1])>>16)+cam.center_y));};
    int y=sy(m),y0=sy(n);
    if(shift)*shift=0;
    if(a.render_flags&0x20000){if(a.render_flags&0x40000){if(shift)*shift=y0-y;y=y0;}}
    y=std::clamp(y,0,0xef);
    band[0]=-1024;band[2]=2368;
    if(a.render_flags&0x20000){band[1]=0;band[3]=y;}else{band[1]=y;band[3]=240-y;}
    return true;
}
// Inverse of eng3_camera for a native camera-space (MAC) point.
static Vec eng3_world(const SceneCamera &c,const int32_t mac[3]){
    double a=c.view[4]*tau/4096,sn=sin(a),cs=cos(a),X=mac[0]/2.,Z=mac[2]/2.-c.height;
    return{float(c.view[0]/4096.+cs*X+sn*Z),float(c.view[1]+mac[1]/2.),float(c.view[2]/4096.-sn*X+cs*Z)};
}
/* ENG3 object vertices exactly as 23D90 -> 23EF0 produce them (lane e3obj).
 * 24F50: matrix = host BB00((rx<<2, (ry<<2)+pad/2, rz<<2)) with pad = WORD(2r),
 * r = 24BB0's -(cell angle08 + yaw); then BC30 by (w_03a<<5) on every axis, or
 * per axis (w_03a,w_03c,w_03e)<<5 when flags_054&0x80. Native quirks kept: the
 * 0x80 branch skips BC30 entirely when (x|y|z)==0x100 (unit, not x2), and an
 * unscaled actor uses the 0x2000 table 39518. Translation is trans_078 (the
 * 24B00 anchor MAC, native_anchor) plus, when the shape origin word is nonzero,
 * 193E0's UNROTATED camera-space offset (o*w)>>7. Each vertex then goes through
 * handler 24280/24420 -> host B6F0/B920: MAC = WORD((M*V>>12)+T), MAC Z<1 -> 1,
 * SXY = WORD(((H<<16)/Z * MAC >> 16) + OF) in 32-bit wrapping arithmetic. */
struct NativeObject {int16_t m[3][3];int32_t t[3];int16_t sx,sy,w10;};
static bool native_object(const SceneActor &a,const SceneObjectShape &shape,Span<SceneLayer> layers,Span<SceneTrackCell> tracks,Span<int16_t> T,const SceneCamera &cam,NativeObject &o){
    int32_t trans[3],r=0;if(!native_anchor(a,layers,tracks,T,cam,trans,&r))return false;
    const int16_t pad=int16_t(r*2);
    const int16_t src[3]={int16_t(a.rotation[0]<<2),int16_t((a.rotation[1]<<2)+pad/2),int16_t(a.rotation[2]<<2)};
    native_bb00(T,src,o.m);
    const uint32_t x=a.scale[0],y=a.scale[1],z=a.scale[2];
    if(a.render_flags&0x80){if(uint16_t(x|y|z)!=0x100){int32_t v[3]={int32_t(x<<5),int32_t(y<<5),int32_t(z<<5)};native_bc30(o.m,v);}}
    else{int32_t s=x!=0x100?int32_t(x<<5):0x2000,v[3]={s,s,s};native_bc30(o.m,v);}
    const int32_t k=int32_t(shape.origin_packed);
    for(int i=0;i<3;i++)o.t[i]=trans[i];
    // 24B00: w_0c/w_0e = the anchor's B920 SXY, w_10 = MAC Z/4 (24B00 range gates are the caller's).
    {const int32_t h=int32_t(uint32_t(cam.focal)<<16)/trans[2];o.sx=int16_t((nmul(h,trans[0])>>16)+cam.center_x);o.sy=int16_t((nmul(h,trans[1])>>16)+cam.center_y);o.w10=int16_t(trans[2]/4);}
    if(k){
        const int32_t ox=int8_t(k),oy=int16_t(k>>8),oz=k>>24;
        o.t[0]+=(ox*int32_t(x))>>7;
        if(a.render_flags&0x80){o.t[1]+=(int32_t(y)*oy)>>7;o.t[2]+=(int32_t(z)*oz)>>7;}
        else{o.t[1]+=(oy*int32_t(x))>>7;o.t[2]+=(oz*int32_t(x))>>7;}
    }
    return true;
}
/* TITLE 19570 (ENG3 twin 24A00), matched source src/title/u17cb0.cpp: screen
 * radius m = (scale*(focal>>1)/w_10 * k)>>8 with k the shape's cull byte; the
 * object is culled when its anchor SXY +- m misses 0..0x140 x 0..0xF0
 * (unsigned compares). x0/width select that X interval (original 0, 0x140). */
static bool object_radius_cull(const SceneActor &a,const SceneObjectShape &shape,const SceneCamera &cam,const NativeObject &o,int32_t x0,int32_t width){
    if(!o.w10)return true;
    const int32_t h=cam.focal>>1,k=int32_t(shape.cull_radius&255);
    const int32_t q1=int32_t(uint16_t(a.scale[0]))*h/o.w10,q=(a.render_flags&0x80)?int32_t(uint16_t(a.scale[1]))*h/o.w10:q1;
    const int32_t m1=(q1*k)>>8,m=(q*k)>>8;
    if(uint32_t(o.sx-x0+m1)>uint32_t(m1*2+width))return true;
    return uint32_t(m*2+0xf0)<uint32_t(o.sy+m);
}
struct NativeVertex {int32_t mac[3];int16_t sx,sy;bool clamped;};
static NativeVertex native_vertex(const NativeObject &o,const SceneCamera &cam,int16_t vx,int16_t vy,int16_t vz){
    NativeVertex r{};
    for(int i=0;i<3;i++){int32_t sum=int32_t(uint32_t(nmul(o.m[i][0],vx))+uint32_t(nmul(o.m[i][1],vy))+uint32_t(nmul(o.m[i][2],vz)));r.mac[i]=int16_t((sum>>12)+o.t[i]);}
    r.clamped=r.mac[2]<1;if(r.clamped)r.mac[2]=1;
    const int32_t h=int32_t(uint32_t(cam.focal)<<16)/r.mac[2];
    r.sx=int16_t((nmul(h,r.mac[0])>>16)+cam.center_x);r.sy=int16_t((nmul(h,r.mac[1])>>16)+cam.center_y);
    return r;
}
// Host B4B0 NCLIP on WORD SXY (32-bit wrapping sum); 23EF0 rejects MAC0 > 0.
static int32_t native_nclip(const NativeVertex &a,const NativeVertex &b,const NativeVertex &c){
    return int32_t(uint32_t(nmul(a.sx,b.sy))+uint32_t(nmul(b.sx,c.sy))+uint32_t(nmul(c.sx,a.sy))-uint32_t(nmul(a.sx,c.sy))-uint32_t(nmul(b.sx,a.sy))-uint32_t(nmul(c.sx,b.sy)));
}
/* ENG3 terrain vertices exactly as 204C0 -> 206F0 produce them (lane e3near;
 * src/eng3/track_unit_20010.cpp). Per row, 20B60 (straight) or 21200 (curved)
 * load the cell matrix: host BB00 of (pitch, -(angle08+yaw), 0) resp.
 * (pitch, 0, 0), BC30 by table 39518 (0x2000, x2), translation
 * (tx&~1, 0, tz*2) from the cell origin >>12, resp. from the pivot cell >>6
 * plus the 1304-unit curve radius, >>11 &~1. Each packed stream point then
 * goes through host B920 (native_vertex): straight 20C50/20ED0 add
 * ((col<<7)-0x2C0 +-2*s8, (w>>7)&~1 + y, (w>>23)&~1 + ((row-pivot)<<7));
 * curved 21390/21A10 rotate 2*s8 about the pivot by the WORD angle
 * base +- (w>>24) with base ((row-pivot+16)<<6)+angle (curve 1) or
 * ((pivot-row-16)<<6)+angle (curve 2). y = lateral<<5 - (s8(packed>>24)&~1)*2
 * - view.y in every projector. */
static void native_cell(Span<int16_t> T,const SceneCamera &cam,const SceneTrackCell &c,const SceneTrackCell &pc,NativeObject &o,int32_t &angle){
    const int32_t *v=cam.view;const int32_t yaw=v[4];const int32_t cc=T[(yaw-0x400)&0xfff],s=T[yaw&0xfff];int16_t r[3]={int16_t(v[3]),0,0};
    if(!c.curve){
        int32_t x=(c.x-v[0])>>12,z=(c.z-v[2])>>12;
        int32_t tz=(int32_t(uint32_t(nmul(x,cc))+uint32_t(nmul(z,s)))>>12)+cam.height;
        int32_t tx=int32_t(uint32_t(nmul(x,s))-uint32_t(nmul(z,cc)))>>11;
        o.t[0]=tx&~1;o.t[1]=0;o.t[2]=tz*2;angle=-(c.angle08+yaw);r[1]=int16_t(angle);
    }else{
        int32_t a=-(c.angle0a+yaw),b;
        int32_t x=(pc.x-v[0])>>6,z=(pc.z-v[2])>>6;
        int32_t tz=int32_t(uint32_t(nmul(x,cc))+uint32_t(nmul(z,s)))>>6;
        int32_t tx=int32_t(uint32_t(nmul(x,s))-uint32_t(nmul(z,cc)))>>6;
        if(c.curve==1){tx+=T[a&0xfff]*1304;b=a+0x400;}else{tx+=T[(a-0x800)&0xfff]*1304;b=a-0x400;}
        o.t[2]=(int32_t(uint32_t(T[b&0xfff]*1304)+uint32_t(tz)+(uint32_t(cam.height)<<12))>>11)&~1;
        o.t[0]=(tx>>11)&~1;o.t[1]=0;angle=a&0xfff;
    }
    native_bb00(T,r,o.m);const int32_t sc[3]={0x2000,0x2000,0x2000};native_bc30(o.m,sc);
}
static void native_terrain_point(Span<int16_t> T,const SceneTrackCell &c,int32_t angle,int col,int row,int32_t lateral,uint32_t packed,int32_t view_y,uint32_t value,bool winding,int16_t p[3]){
    const int32_t y=lateral*32-((int8_t(packed>>24))&~1)*2-view_y,w=int32_t(value),s=int8_t(value)*2;
    p[1]=int16_t(((w>>7)&~1)+y);
    if(!c.curve){p[0]=int16_t((col<<7)-0x2c0+(winding?s:-s));p[2]=int16_t(((w>>23)&~1)+((row-c.pivot)<<7));return;}
    int16_t a,rr;const int16_t t=int16_t(w>>24);
    if(c.curve==1){const int32_t radius=0x7d8-col*128,base=((row-c.pivot+16)<<6)+angle;a=int16_t(base+t);rr=int16_t(winding?s-radius:-radius-s);}
    else{const int32_t radius=-600-col*128,base=((c.pivot-row-16)<<6)+angle;a=int16_t(base-t);rr=int16_t(winding?radius-s:radius+s);}
    p[0]=int16_t((T[(a-0x400)&0xfff]*rr)>>12);p[2]=int16_t((T[a&0xfff]*rr)>>12);
}
/* 204C0 column walk for one (row, stream) entry: side 0 visits view.column+j
 * (j<8), side 1 view.column-j (1<=j<9); a forward empty run skips (w>>1)&31
 * resp. (w>>6)&31 columns. A straight cell whose reference point
 * ((col<<7)-0x2C0, y, (row-pivot)<<7) projects outside SX -0x20..0x140 (side 0)
 * or 0..0x160 (side 1) is still drawn but ends that side (20C50/20ED0
 * visit.stop). Curved projectors never stop. Marks visited columns. */
static void native_walk(Span<int16_t> T,const SceneCamera &cam,const SceneTrackCell &c,const NativeObject &o,int row,int32_t lateral,
                        const uint32_t *words,uint32_t columns,Span<SceneMesh> meshes,std::vector<uint8_t> &visited){
    visited.assign(columns,0);const int32_t vc=cam.view[8];
    for(int side=0;side<2;side++){
        int limit=side?9:8;bool stop=false;
        for(int j=side;j<limit;j++){
            uint32_t col=uint32_t(side?vc-j:vc+j);if(col>=columns)break;
            uint32_t value=words[col];
            if(value&1){j+=side?(value>>6)&31:(value>>1)&31;continue;}
            visited[col]=1;
            // 206F0 returns before the projector for an empty shape.
            const uint32_t id=(value>>1)&1023;if(!id||id>meshes.n||!meshes[id-1].point_count)continue;
            if(!c.curve&&!stop){
                const int16_t ref[3]={int16_t((int32_t(col)<<7)-0x2c0),int16_t(lateral*32-((int8_t(value>>24))&~1)*2-cam.view[1]),int16_t((row-c.pivot)<<7)};
                int16_t sx=native_vertex(o,cam,ref[0],ref[1],ref[2]).sx;
                if(side?(sx<0||sx>0x160):(sx>0x140||sx<-0x20))stop=true;
            }
            if(stop)limit=j+1;
        }
    }
}
struct Receiver {Vec p,e0,e1;};
static Vec receiver_point(Vec p,const SceneCamera &camera,const std::vector<Receiver>&ground){
    // O16 presentation policy: camera-project the authored planar silhouette
    // onto a nearby static ground receiver. Keep its source screen coverage,
    // depth-read/write-off and bias; never draw unconditionally over walls.
    // World Y grows down. Camera height is a forward offset in this factoring.
    double yaw=camera.view[4]*tau/4096;
    Vec eye{float(camera.view[0]/4096.f-sin(yaw)*camera.height),float(camera.view[1]),float(camera.view[2]/4096.f-cos(yaw)*camera.height)};
    Vec d=sub(p,eye);float length=std::sqrt(dot(d,d));if(length<1)return p;
    float best=1e30f,tbest=1;
    for(auto g:ground){
        auto h=cross(d,g.e1);float det=dot(g.e0,h);if(std::abs(det)<.001f)continue;
        auto delta=sub(eye,g.p);float u=dot(delta,h)/det;if(u<-.0001f||u>1.0001f)continue;
        auto q=cross(delta,g.e0);float v=dot(d,q)/det;if(v<-.0001f||u+v>1.0001f)continue;
        float t=dot(g.e1,q)/det,dist=std::abs(t-1)*length;
        if(t>0&&dist<=64&&dist<best){best=dist;tbest=t;}
    }
    return add(eye,mul(d,tbest));
}
// ENG3 render mode 6 (g_220D0[6] = title_03D10, ENG3 0x9D10): a screen-placed
// sprite. 03D10 copies +3E over +10 (the OT depth) and emits at the actor's
// own screen XY (+0C/+0E) with the raw +3A/+3C scale (unit when (+3A|+3C)==
// 0x100), never dividing by depth: 90E0 unit, 9420 unit rotated, 9740 scaled,
// 99B0 scaled rotated (rotated when +74 != 0). Each part goes to
// OT bucket 0x7FE-(+10&~3) (90E0/9420/9740/99B0: frame+(0x820-(+10&~3))*4).
// World actors reach +0C/+0E through 24A80's projection; 02B70 sets them from
// position>>16 for flag 0x40000000. The render info read after the frame
// holds both that screen XY and the +10 these emitters used.
// Placement in modern: a bucket below 0x80 precedes every terrain bucket
// (20010 clamps terrain to >=0x80) and every 24A80-visible sprite (+10 in
// 0x20..0x640, bucket >=0x3BE), so it joins the depth-off backdrop pass in
// bucket order with the after_draw strips (FarSprite). Any other bucket is
// drawn in the ordered screen pass (O04), centred like the backdrop.
struct FarSprite {int slot;Vec q[4];SceneMaterial material;int shade;};
static void mode6_sprite(Frame &f,const SceneActor &a,const SceneActorRenderInfo &ri,Span<SceneSpritePart> parts,Span<SceneSpriteOrigin> origins,
                         bool premove,uint32_t ai,const SceneActorRenderInfo *lighting,Span<SceneEffects> fx,std::vector<FarSprite> &far){
    if(!(ri.status&2))return; // 02DC0 sets +1F bit1 only when it emitted.
    const int raw_x=a.scale[0],raw_y=(a.render_flags&0x80)?a.scale[1]:a.scale[0];
    const bool unit=(raw_x|raw_y)==0x100,rotated=a.rotation[2]!=0;
    const float sx=unit?1.f:raw_x/256.f,sy=unit?1.f:raw_y/256.f;
    const int slot=0x7fe-(ri.native_depth&~3);
    const float x0=float(ri.screen[0]),y0=float(ri.screen[1]);
    float ox=0,oy=0;for(uint32_t oi=0;oi<origins.n;oi++){auto o=origins[oi];if(o.owner_kind==(premove?1u:0u)&&o.owner==ai){ox=(a.render_flags&16)?-float(o.origin[0]):float(o.origin[0]);oy=float(o.origin[1]);break;}}
    int shade=fx.n?fx[0].engine_colour&255:128;if(lighting)shade=std::clamp(int(shade*lighting->shade_scale/128),0,255);
    for(int pi=int(a.part_count)-1;pi>=0;pi--){ // bucket prepend: last part drawn first
        auto p=parts[a.first_part+pi];if(!(p.draw_paths&1))continue;
        SceneMaterial m=p.material;Vec q[4];
        for(int k=0;k<4;k++){
            float x=(k&1?p.right:p.left)*sx,y=(k&2?p.bottom:p.top)*sy;
            if(rotated){double z=a.rotation[2]*tau/1024;float dx=x-ox*sx,dy=y-oy*sy;x=float(cos(z)*dx-sin(z)*dy)+ox*sx;y=float(sin(z)*dx+cos(z)*dy)+oy*sy;}
            q[k]={x0+x,y0+y,0};
        }
        if(unit&&!rotated){
            // 90E0's half-open FT4 endpoints (the scaled/rotated emitters keep
            // the inclusive last texel already held by the part material).
            int u=m.uv[0]&255,v=m.uv[0]>>8,w=int(std::fabs(float(p.right-p.left))),h=p.bottom-p.top,u0,u1;
            if(a.render_flags&16){if(u==0){u=1;w--;}u0=u-1;u1=u+w-1;}else{if(u+w==256)w--;u0=u;u1=u+w;}
            if(v+h==256)h--;
            m.uv[0]=uint16_t((u0&255)|(v<<8));m.uv[1]=uint16_t((u1&255)|(v<<8));
            m.uv[2]=uint16_t((u0&255)|(((v+h)&255)<<8));m.uv[3]=uint16_t((u1&255)|(((v+h)&255)<<8));
        }
        if(slot<0x80){FarSprite s{slot,{q[0],q[1],q[2],q[3]},m,shade};far.push_back(s);continue;}
        quad(f,q,m,clut(m.clut),3,shade,3);
        Vec s2[4];for(int k=0;k<4;k++)s2[k]={q[k].x,q[k].y,1};native_sample_set(&f.vertices[f.vertices.size()-6],s2,m.uv,0,0,1);
    }
}
static void far_sprite(Frame &f,const FarSprite &s){
    quad(f,s.q,s.material,clut(s.material.clut),3,s.shade,0);
    Vec s2[4];for(int k=0;k<4;k++)s2[k]={s.q[k].x,s.q[k].y,1};native_sample_set(&f.vertices[f.vertices.size()-6],s2,s.material.uv,0,0,1);
}
Frame compose(const SceneAssets *assets,const SceneSnapshot *tick,bool wide){
    if(tick->engine==1)return compose_eng1(assets,tick,wide);
    Frame f;auto cameras=section<SceneCamera>(tick,SCENE_CAMERA);if(!cameras.n)return f;f.camera=cameras[0];
    auto effective=section<SceneEffectiveCamera>(tick,SCENE_EFFECTIVE_CAMERA);
    if(effective.n&&(effective[0].flags&3)==3){auto e=effective[0];std::copy(e.view,e.view+9,f.camera.view);f.camera.height=e.height;f.camera.active_layer=e.active_layer;f.camera.center_x=e.center_x;f.camera.center_y=e.center_y;f.camera.focal=e.focal;}
    auto fx=section<SceneEffects>(tick,SCENE_EFFECTS);if(fx.n&&(fx[0].flags&1))f.final_shade=fx[0].shade_level;
    // Diagnostic coverage families only (never a draw decision).
    size_t family_mark=0;auto tag=[&](uint8_t family){for(size_t i=family_mark;i<f.batches.size();i++)f.batches[i].family=family;family_mark=f.batches.size();};
    auto meshes=section<SceneMesh>(assets,SCENE_MESHES);auto points=section<uint32_t>(assets,SCENE_PACKED_POINTS);
    auto faces=section<SceneMeshFace>(assets,SCENE_FACES);auto mats=section<SceneMaterial>(assets,SCENE_MATERIALS);
    auto layers=section<SceneLayer>(assets,SCENE_LAYERS);auto tracks=section<SceneTrackCell>(assets,SCENE_TRACK_CELLS);
    auto streams=section<SceneLayerStream>(assets,SCENE_LAYER_STREAMS);auto lanes=section<SceneLane>(assets,SCENE_LANES);
    auto words=section<uint32_t>(assets,SCENE_LANE_WORDS);auto ranges=section<SceneRange>(tick,SCENE_RANGES);
    // Native terrain colour inputs (eng3_shade.hpp): level fog row, sine, cell attributes/shades, colours.
    auto fogs=section<SceneEng3Fog>(assets,SCENE_ENG3_FOG);auto trig=section<int16_t>(assets,SCENE_SINE);
    auto attributes=section<uint32_t>(assets,SCENE_CELL_ATTRIBUTES);auto corner_shades=section<uint32_t>(assets,SCENE_CELL_SHADES);
    auto colours=section<uint32_t>(tick,SCENE_COLORS);const bool native_fog=fogs.n&&trig.n==4096;
    /* Modern widening visits more columns on the SAME engine-eligible layers
     * and rows. No writes to 4078C, no disconnected layer admission. */
    std::vector<uint8_t> visited;
    for(uint32_t li=0;li<layers.n&&li<ranges.n;li++){
        auto l=layers[li];auto r=ranges[li];if(r.tick!=int(tick->tick)-1)continue;
        for(uint32_t si=0;si<l.stream_count;si++){
            auto stream=streams[l.first_stream+si];auto lane=lanes[stream.lane];
            for(int row=std::max(0,r.first);row<std::min(int(lane.rows),r.end)&&row<int(l.track_count);row++){
                auto c=tracks[l.first_track+row];double angle=-c.angle08*tau/4096;
                // Native 20B60/21200 cell matrix and 204C0 column walk (native_cell, native_walk).
                NativeObject ncell{};int32_t nangle=0;const bool tnat=trig.n==4096&&(!c.curve||c.pivot<l.track_count);
                if(tnat){native_cell(trig,f.camera,c,c.curve?tracks[l.first_track+c.pivot]:c,ncell,nangle);
                    native_walk(trig,f.camera,c,ncell,row,stream.lateral,words.p+lane.first_word+row*lane.columns,lane.columns,meshes,visited);}
                for(uint32_t col=0;col<lane.columns;col++){
                    uint32_t packed=words[lane.first_word+row*lane.columns+col],id=(packed>>1)&1023;
                    if(packed&1){col+=(packed>>1)&31;continue;} // Authored forward empty run, 204C0.
                    if(!id||id>meshes.n)continue;auto mesh=meshes[id-1];if(!mesh.point_count)continue;
                    bool mirror=(packed>>24)&1;float ybase=stream.lateral*32-(((int8_t)(packed>>24))&~1)*2;std::vector<Vec> p;
                    for(uint32_t pi=0;pi<mesh.point_count;pi++){
                        // Byte3 is SIGNED in every native projector: 20C50/20ED0
                        // `sar 0x17` (straight distance), 21390/21A10 `sar 0x18`
                        // (curve angular increment). Unsigned reads moved
                        // byte3>=0x80 points 512 units / 1/8 turn away (lane e3geo).
                        uint32_t value=points[mesh.first_point+pi];float sx=s8(value)*2,sy=s16(value>>8)*2,sz=s8(value>>24)*2;Vec v{};
                        if(!c.curve){double x=col*128.f-704+(mirror?sx:-sx),z=(row-c.pivot)*128+sz;
                            v={float(c.x/4096.f+cos(angle)*x+sin(angle)*z),ybase+sy,float(c.z/4096.f-sin(angle)*x+cos(angle)*z)};
                        }else{
                            auto pc=tracks[l.first_track+c.pivot];double a=-c.angle0a*tau/4096;
                            double base=(c.curve==1?row-c.pivot+16:c.pivot-row-16)*64+a*4096/tau;
                            double ang=(base+(c.curve==1?int(int8_t(value>>24)):-int(int8_t(value>>24))))*tau/4096;
                            double rad=c.curve==1?(mirror?sx:-sx)-(2008-col*128.f):(-600-col*128.f)+(mirror?-sx:sx);
                            double sign=c.curve==1?1:-1;
                            v={float(pc.x/4096.f+sign*cos(a)*1304+sin(ang)*rad),ybase+sy,float(pc.z/4096.f-sign*sin(a)*1304+cos(ang)*rad)};
                        }p.push_back(v);
                    }
                    int fog;uint16_t cell_flags=0;int16_t native=0;
                    if(native_fog){
                        // 206F0 row from the native per-cell reference depth (eng3_shade.hpp).
                        uint32_t attr=(packed>>11)&0x1fff;cell_flags=attr<attributes.n?uint16_t(attributes[attr]>>16):0;
                        int16_t y=int16_t(stream.lateral*32-((int8_t(packed>>24))&~1)*2-f.camera.view[1]);bool exact=true;
                        auto pivot=c.curve?tracks[l.first_track+c.pivot]:c;
                        // 21A10 (curved GT4) returns -1 when its reference corner has
                        // MAC Z < 0x20: 206F0 then emits no packet for the cell (lane e3geo).
                        if(!eng3_shade::cell_depth(trig.p,f.camera,c,pivot,int(col),row,y,(cell_flags&8)!=0,native,exact)){f.near_rejected_cells++;continue;}
                        fog=eng3_shade::fog_row(native,fogs[0]);
                    }else{
                        Vec centre{};for(auto v:p)centre=add(centre,{v.x/mesh.point_count,v.y/mesh.point_count,v.z/mesh.point_count});
                        fog=std::clamp((int(depth(f.camera,centre)/4)-64)>>5,1,29);
                    }
                    NativeVertex nv[64];
                    if(tnat)for(uint32_t pi=0;pi<mesh.point_count&&pi<64;pi++){int16_t ip[3];
                        native_terrain_point(trig,c,nangle,int(col),row,stream.lateral,packed,f.camera.view[1],points[mesh.first_point+pi],mirror,ip);
                        nv[pi]=native_vertex(ncell,f.camera,ip[0],ip[1],ip[2]);}
                    for(uint32_t fi=0;fi<mesh.face_count;fi++){
                        auto face=faces[mesh.first_face+fi];Vec q[4];for(int k=0;k<4;k++)q[k]=p.at(face.vertex[k]);
                        int reject=0;
                        if(tnat){
                            // 206F0: NCLIP(v0,v1,v2) on WORD SXY, MAC0<0 rejects (winding 0), MAC0>0 (winding 1);
                            // then host AC60 -> D420/E680 refuses a WORD-SXY span >= 0x800.
                            const NativeVertex *n[4];for(int k=0;k<4;k++)n[k]=&nv[face.vertex[k]];
                            const int32_t mac0=native_nclip(*n[0],*n[1],*n[2]);
                            int x0=n[0]->sx,x1=x0,y0=n[0]->sy,y1=y0;for(int k=1;k<4;k++){x0=std::min<int>(x0,n[k]->sx);x1=std::max<int>(x1,n[k]->sx);y0=std::min<int>(y0,n[k]->sy);y1=std::max<int>(y1,n[k]->sy);}
                            if(mirror?mac0>0:mac0<0)reject=1;
                            else if(x1-x0>=0x800||y1-y0>=0x800)reject=2;
                            else if(n[0]->clamped||n[1]->clamped||n[2]->clamped||n[3]->clamped)reject=3;
                            else if(!visited[col])reject=4;
                            // The 204C0 walk stop (reject 4) is a screen bound and is not replayed: the
                            // face is still drawn (diagnostic category only, port/modern/README.md).
                            static const bool rejects=getenv("HERCULES_E3OBJ_REJECTS")!=nullptr;
                            if(reject&&reject!=4){(reject==1?f.terrain_nclip:reject==2?f.host_oversize:reject==3?f.terrain_clamped:f.host_oversize)++;
                                if(rejects){TerrainFace t{};t.first=UINT32_MAX;t.row=row;t.column=int(col);t.layer=uint8_t(li);t.face=uint8_t(fi);t.flags=TERRAIN_NATIVE|TERRAIN_REJECTED;t.continuous_front=uint8_t(reject);
                                    for(int k=0;k<4;k++){t.nx[k]=n[k]->sx;t.ny[k]=n[k]->sy;}f.terrain_faces.push_back(t);}
                                continue;}
                        }else if(eng3_host_oversize(f.camera,q)){f.host_oversize++;continue;}
                        auto mat=mats[face.material];int shade=128;
                        if(native_fog&&(mat.flags&1)&&colours.n){
                            // E680 semitransparency: red of colour lane 0 selects the shade row.
                            uint32_t colour;
                            if(cell_flags&8){uint32_t at=((cell_flags>>6)&255u)+(cell_flags&7u)*64;colour=at<colours.n?colours[at]:0x80u;}
                            else colour=eng3_shade::vertex_colour(colours.p,colours.n,cell_flags,(cell_flags>>4)<corner_shades.n?corner_shades[cell_flags>>4]:0x80808080u,mirror,points[mesh.first_point+face.vertex[0]]);
                            shade=int(colour&255);
                        }
                        quad(f,q,mat,fog,0,shade,(mat.flags&1)?2:1);
                        eng3_terrain_record(f,q,row,int(col),int(li),fi,(mat.flags&1)?TERRAIN_SEMI:0);
                        if(tnat){auto &t=f.terrain_faces.back();for(int k=0;k<4;k++){t.nx[k]=nv[face.vertex[k]].sx;t.ny[k]=nv[face.vertex[k]].sy;}t.flags|=TERRAIN_NATIVE;t.continuous_front=uint8_t(reject);}
                        // Native faces were already side-tested by 206F0's NCLIP: no GPU culling.
                        for(size_t vi=f.vertices.size()-6;vi<f.vertices.size();vi++)f.vertices[vi].pad=tnat?0.f:mirror?2.f:1.f;
                        if(mat.flags&1){
                            // O01/O03 (lane e3own): a semitransparent cell face keeps its native
                            // OT slot clamp(0x7ff-visit.depth,0x80,0x7fe)-(uv>>24), visit.depth
                            // being the cell's one reference corner (206F0), not the face centre.
                            // Sprites use 0x7fe-(w_10&~3); 20190 inserts before 08B20, so on a
                            // shared slot the newer actor is consumed first and the cell covers
                            // it (the L10 mist floor over Hercules' legs). Keys are MAC-Z units.
                            if(native_fog){int slot=std::clamp(0x7ff-int(native),0x80,0x7fe)-int(face.material_word>>24);
                                f.batches.back().depth=float(4*(0x7ff-slot))-2.f;}
                            else f.batches.back().depth+=float(face.material_word>>24)*4;
                        }
                    }
                }
            }
        }
    }
    tag(FAMILY_TERRAIN);
    // Receivers are static opaque terrain, never actor meshes or wall sides.
    std::vector<Receiver> ground;
    for(auto b:f.batches)if(b.pass==1)for(uint32_t i=0;i<b.count;i+=3){
        auto p=f.vertices[b.first+i].p,e0=sub(f.vertices[b.first+i+1].p,p),e1=sub(f.vertices[b.first+i+2].p,p),n=cross(e0,e1);
        if(n.y*n.y>.64f*dot(n,n))ground.push_back({p,e0,e1});
    }
    auto actors=section<SceneActor>(tick,SCENE_ACTORS);auto parts=section<SceneSpritePart>(tick,SCENE_SPRITE_PARTS);
    auto premove=section<SceneActor>(tick,SCENE_PREMOVE_ACTORS);auto preparts=section<SceneSpritePart>(tick,SCENE_PREMOVE_PARTS);
    auto preposes=section<SceneActorPose>(tick,SCENE_PREMOVE_POSES);auto origins=section<SceneSpriteOrigin>(tick,SCENE_SPRITE_ORIGINS);
    auto preinfo=section<SceneActorRenderInfo>(tick,SCENE_PREMOVE_RENDER_INFO);auto sprite_projection=section<SceneSpriteProjection>(tick,SCENE_SPRITE_PROJECTION);
    auto poses=section<SceneActorPose>(tick,SCENE_ACTOR_POSES);
    auto info=section<SceneActorRenderInfo>(tick,SCENE_ACTOR_RENDER_INFO);
    auto instances=section<SceneObjectInstance>(tick,SCENE_OBJECT_INSTANCES);auto morph=section<SceneMorphPoint>(tick,SCENE_MORPH_POINTS);
    auto blocks=section<SceneObjectBlock>(assets,SCENE_OBJECT_BLOCKS);auto object_faces=section<SceneObjectFace>(assets,SCENE_OBJECT_FACES);
    auto object_points=section<uint32_t>(assets,SCENE_OBJECT_POINTS);auto shapes=section<SceneObjectShape>(assets,SCENE_OBJECT_SHAPES);
    bool pre_objects=false;for(uint32_t ii=0;ii<instances.n;ii++)if(instances[ii].flags&8)pre_objects=true;
    auto object_actors=pre_objects?premove:actors;auto object_poses=pre_objects?preposes:poses;
    for(uint32_t ai=0;ai<object_actors.n;ai++){
        auto a=object_actors[ai];if(!a.resource&&!a.shape_id&&a.frame<=shapes.n)a.shape_id=a.frame;
        if(a.resource||!a.shape_id||a.shape_id>shapes.n||a.layer>=layers.n||!layers[a.layer].track_count)continue;
        if(!(a.render_flags&0x80000000u))continue;
        const SceneActorRenderInfo *ri=nullptr;for(uint32_t fi=0;fi<actors.n;fi++)if(actors[fi].pool==a.pool&&actors[fi].slot==a.slot&&actors[fi].kind==a.kind){if(fi<info.n)ri=&info[fi];break;}
        if(ri&&(!(ri->status&2)||ri->native_depth<=0))continue;
        if(a.render_mode!=0&&a.render_mode!=3)continue;
        double trackangle;Vec pos=anchor(a,layers,tracks,trackangle);if(ai<object_poses.n&&(object_poses[ai].flags&1))pos={object_poses[ai].world[0],object_poses[ai].world[1],object_poses[ai].world[2]};
        // 24B00 -> 24BB0: the object origin is the native integer anchor (native_anchor).
        {int32_t nm[3];if(native_anchor(a,layers,tracks,section<int16_t>(assets,SCENE_SINE),f.camera,nm))pos=eng3_world(f.camera,nm);}
        float sx=a.scale[0]/256.f,sy=(a.render_flags&0x80?a.scale[1]:a.scale[0])/256.f,sz=(a.render_flags&0x80?a.scale[2]:a.scale[0])/256.f;
        auto rot=rotation(a.rotation[0]*tau/1024,a.rotation[1]*tau/1024+trackangle,a.rotation[2]*tau/1024);
        auto shape=shapes[a.shape_id-1];uint32_t origin=shape.origin_packed;
        const SceneObjectInstance *instance=nullptr;for(uint32_t ii=0;ii<instances.n;ii++)if(instances[ii].actor==ai&&((instances[ii].flags&8)!=0)==pre_objects&&(instances[ii].flags&1)){instance=&instances[ii];break;}
        // 23EF0 per-vertex native projection (native_object): vertex positions,
        // NCLIP side and host admission follow the original integers.
        NativeObject nob;const bool nat=native_object(a,shape,layers,tracks,trig,f.camera,nob);bool gated=false;
        if(nat){
            // 23D90 object gates (ENG3.DLL 23D96..23DE8, static read): (w_10-1) > 0x67F
            // (unsigned) draws nothing; an unsigned WORD w_0c > 0x140 or w_0e > 0xF0 calls
            // 24A00 (= TITLE 19570, matched) and a nonzero result draws nothing.
            bool cull=uint32_t(int32_t(nob.w10)-1)>0x67fu,radius=false;
            // 24B00 (before 24BB0): the layer's engine row range [first,end) from this
            // frame's 204C0; X>>7 >= end, or (X - w_03a*32/256 - 0x30)>>7 < first, sets w_10 = 0.
            if(a.layer<ranges.n){const auto rg=ranges[a.layer];const int32_t x=int16_t(uint32_t(a.position[0])>>16);
                if((x>>7)>=rg.end||((x-((int32_t(uint16_t(a.scale[0]))<<5)>>8)-0x30)>>7)<rg.first)cull=true;}
            // 19570 is a screen bound: 16:9 widens its X interval to the modern view (-54..374).
            const int32_t vx0=wide?-54:0,vw=wide?428:0x140;
            if(!cull&&(uint16_t(nob.sx-vx0)>vw||uint16_t(nob.sy)>0xf0))radius=cull=object_radius_cull(a,shape,f.camera,nob,vx0,vw);
            if(cull){(radius?f.object_radius_culled:f.object_depth_culled)++;
                // Diagnostic (HERCULES_E3OBJ_REJECTS): keep visiting to record every face as gated (code 4).
                static const bool record_gated=getenv("HERCULES_E3OBJ_REJECTS")!=nullptr;if(!record_gated)continue;gated=true;}
        }
        if(!nat){pos=add(pos,rot({s8(origin)*sx,s16(origin>>8)*sy,s8(origin>>24)*sz}));f.object_continuous++;}
        Vec cache[64]{};bool known[64]{};NativeVertex ncache[64]{};
        for(uint32_t bi=0;bi<blocks.n;bi++){
            auto b=blocks[bi];if(b.shape!=a.shape_id)continue;
            const SceneObjectBlock *next=nullptr;
            if(a.render_mode==3&&a.next_frame)for(uint32_t ni=0;ni<blocks.n;ni++)if(blocks[ni].shape==a.next_frame&&blocks[ni].index==b.index){next=&blocks[ni];break;}
            for(uint32_t pi=0;pi<b.point_count&&pi<64;pi++){
                uint32_t v=object_points[b.first_point+pi];int16_t ip[3]={int16_t(v>>8),int16_t(int8_t(v>>24)),int16_t(int8_t(v))};
                if(instance){for(uint32_t mi=0;mi<instance->point_count;mi++){auto mp=morph[instance->first_point+mi];if(mp.block==b.index&&mp.index==pi){for(int k=0;k<3;k++)ip[k]=int16_t(mp.xyz[k]);break;}}}
                else if(next&&next->point_count==b.point_count&&a.animation_fraction){
                    // 24420 integer interpolation (as extraction's SCENE_MORPH_POINTS).
                    uint32_t nv=object_points[next->first_point+pi],t=a.animation_fraction;
                    auto lerp=[t](int32_t x0,int32_t x1){return int32_t(uint32_t(x0)+uint32_t(int32_t(uint32_t(x1-x0)*t)>>8));};
                    int32_t x=lerp(int16_t(v>>8),int16_t(nv>>8)),y=lerp(int8_t(v>>24),int8_t(nv>>24)),z=lerp(int8_t(v),int8_t(nv));
                    int32_t packed=int32_t(uint32_t(x)+(uint32_t(y)<<16));ip[0]=int16_t(packed);ip[1]=int16_t(packed>>16);ip[2]=int16_t(z);
                }
                if(nat){ncache[pi]=native_vertex(nob,f.camera,ip[0],ip[1],ip[2]);cache[pi]=eng3_world(f.camera,ncache[pi].mac);}
                else cache[pi]=add(pos,rot({ip[0]*sx,ip[1]*sy,ip[2]*sz}));
                known[pi]=true;
            }
            for(uint32_t fi=0;fi<b.face_count;fi++){
                auto face=object_faces[b.first_face+fi];Vec q[4];bool valid=true;for(int k=0;k<4;k++){unsigned idx=face.vertex[k];if(idx>=64||!known[idx]){valid=false;break;}q[k]=cache[idx];}if(!valid)continue;
                uint32_t flags=face.topology>>24;
                if((flags&8)&&!(flags&1)&&(flags&4)){
                    // O13: unknown script-owned hiding is never widened.
                    if(!fx.n||!(fx[0].flags&4)||!(fx[0].flags&2))continue;
                }
                if(nat){
                    // 23EF0: w&8&&w&1 bypasses NCLIP; otherwise MAC0(v0,v1,v3)>0 rejects
                    // unless w&0x40 and MAC0(v1,v2,v3)<=0, which emits the whole quad.
                    // q[] holds the packet strip v0,v1,v3,v2.
                    const NativeVertex *n[4];for(int k=0;k<4;k++)n[k]=&ncache[face.vertex[k]];
                    int reject=0;
                    if(!((flags&8)&&(flags&1))&&native_nclip(*n[0],*n[1],*n[2])>0&&(!(flags&0x40)||native_nclip(*n[1],*n[3],*n[2])>0))reject=1;
                    // Host AC60 -> D420/E680 admission on the packet's WORD SXY.
                    int x0=n[0]->sx,x1=x0,y0=n[0]->sy,y1=y0;for(int k=1;k<4;k++){x0=std::min<int>(x0,n[k]->sx);x1=std::max<int>(x1,n[k]->sx);y0=std::min<int>(y0,n[k]->sy);y1=std::max<int>(y1,n[k]->sy);}
                    if(!reject&&(x1-x0>=0x800||y1-y0>=0x800))reject=2;
                    // A corner at or behind the eye (MAC Z clamped to 1) has WORD-wrapped
                    // SXY; the host can still draw such a face from garbage corners.
                    // Its GPU geometry would cross the eye plane, so it is not reproduced.
                    if(!reject&&(n[0]->clamped||n[1]->clamped||n[2]->clamped||n[3]->clamped))reject=3;
                    if(gated)reject=4;
                    if(reject){if(reject<4)(reject==1?f.object_nclip:reject==2?f.host_oversize:f.object_clamped)++;
                        // Diagnostic (coverage) record of a rejected native face: TERRAIN_REJECTED, code in continuous_front.
                        static const bool rejects=getenv("HERCULES_E3OBJ_REJECTS")!=nullptr;
                        if(rejects){TerrainFace t{};t.first=UINT32_MAX;t.row=-1;t.column=int(ai);t.layer=uint8_t(b.index);t.face=uint8_t(fi);t.flags=TERRAIN_NATIVE|TERRAIN_REJECTED;t.continuous_front=uint8_t(reject);
                            for(int k=0;k<4;k++){t.nx[k]=n[k]->sx;t.ny[k]=n[k]->sy;}f.terrain_faces.push_back(t);}
                        continue;}
                }else if(eng3_host_oversize(f.camera,q)){f.host_oversize++;continue;}
                // 23EF0: CLUT row clamp(w_10>>5,1,29) from the actor's native depth
                // (+0x10, SceneActorRenderInfo), and one per-object packet word c
                // from 23B00 (code 0x2E when flags_054&4). See eng3_shade.hpp.
                int fog=ri&&ri->native_depth>0?std::clamp(ri->native_depth>>5,1,29):std::clamp(int(depth(f.camera,pos)/128),1,29);
                auto mat=face.material;int shade=128;
                if(a.render_flags&4){mat.flags|=1;shade=eng3_shade::object_red(a,ri,fx.n?&fx[0]:nullptr);}else mat.flags&=~1u;
                quad(f,q,mat,fog,0,shade,(mat.flags&1)?2:1);
                eng3_terrain_record(f,q,-1,int(ai),int(b.index),fi,(mat.flags&1)?TERRAIN_SEMI:0);
                if(nat){auto &t=f.terrain_faces.back();for(int k=0;k<4;k++){t.nx[k]=ncache[face.vertex[k]].sx;t.ny[k]=ncache[face.vertex[k]].sy;}t.flags|=TERRAIN_NATIVE;}
                // Native faces were already side-tested by the original's NCLIP: no GPU culling.
                float sidedness=nat||((flags&8)&&(flags&1))?0.f:2.f;
                for(size_t vi=f.vertices.size()-6;vi<f.vertices.size();vi++)f.vertices[vi].pad=sidedness;
            }
        }
    }
    tag(FAMILY_OBJECT);
    double yaw=f.camera.view[4]*tau/4096;
    auto submissions=section<SceneSubmission>(tick,SCENE_SUBMISSIONS);auto submitted_parts=section<SceneSpritePart>(tick,SCENE_SUBMISSION_PARTS);
    auto sine_table=section<int16_t>(assets,SCENE_SINE);
    for(int si=int(submissions.n)-1;si>=0;--si){
        auto s=submissions[si];auto a=s.state;if(!s.part_count||!a.resource)continue;
        if(a.render_mode!=5&&s.draw_path!=2)continue;
        // The boundary coalesces one native draw. Preserve repeated draws:
        // identical geometry can deliberately blend more than once (O17).
        bool screen=(a.render_flags&0x40000000)!=0;Vec pos{s.world[0],s.world[1],s.world[2]};
        int band[4];bool banded=clip_band(a,layers,tracks,sine_table,f.camera,band);
        float sx=a.scale[0]/256.f,sy=(a.render_flags&0x80?a.scale[1]:a.scale[0])/256.f;
        for(int pi=int(s.part_count)-1;pi>=0;--pi){
            auto p=submitted_parts[s.first_part+pi];auto mat=s.draw_path==2?p.secondary_material:p.material;bool shadow=s.draw_path==2||((s.color&0xffffff)==0&&((s.color>>24)&2));
            if((s.color>>24)&2)mat.flags|=1;else mat.flags&=~1u;
            Vec q[4];
            for(int k=0;k<4;k++){
                float x=float(k&1?p.right:p.left),y=float(k&2?p.bottom:p.top);
                if(a.render_mode==5||shadow){
                    float in[3]={x,y,0},camera[3];
                    for(int j=0;j<3;j++){camera[j]=float(s.translation[j]);for(int n=0;n<3;n++)camera[j]+=s.rotation_q12[j*3+n]*in[n]/4096.f;}
                    // Convert the immutable submitted basis into continuous
                    // world coordinates. GPU still performs view/projection.
                    float z=camera[2]/2-f.camera.height;
                    q[k]={float(f.camera.view[0]/4096.f+cos(yaw)*camera[0]/2+sin(yaw)*z),f.camera.view[1]+camera[1]/2,float(f.camera.view[2]/4096.f-sin(yaw)*camera[0]/2+cos(yaw)*z)};
                }else if(screen)q[k]={a.position[0]/65536.f+x*sx,a.position[1]/65536.f+y*sy,0};
                else q[k]=add(pos,{float(cos(yaw)*x*sx),y*sy,float(-sin(yaw)*x*sx)});
            }
            if(shadow&&!screen)for(auto &p:q)p=receiver_point(p,f.camera,ground);
            quad(f,q,mat,clut(mat.clut),screen?(pos.x>=160?2:1):0,s.color&255,screen?3:2,shadow?2.f:0);
            f.batches.back().depth=screen?((a.render_flags&0x2000)?float(s.native_depth*4):depth(f.camera,pos)):sprite_order(s.native_depth,depth(f.camera,pos));
            std::copy(s.clip,s.clip+4,f.batches.back().clip);
            if(banded)std::copy(band,band+4,f.batches.back().clip);
        }
    }
    tag(FAMILY_SUBMISSION);
    auto sprite_actors=premove.n?premove:actors;auto sprite_parts=premove.n?preparts:parts;
    std::vector<FarSprite> far_sprites;
    for(uint32_t ai=0;ai<sprite_actors.n;ai++){
        auto a=sprite_actors[ai];
        if(!a.part_count||!a.resource||a.layer>=layers.n||!layers[a.layer].track_count)continue;
        if(!(a.render_flags&0x80000000u))continue;
        const SceneActorRenderInfo *render_info=nullptr;
        for(uint32_t fi=0;fi<actors.n;fi++)if(actors[fi].pool==a.pool&&actors[fi].slot==a.slot&&actors[fi].kind==a.kind){if(fi<info.n)render_info=&info[fi];break;}
        // TEMPORARY SNAPSHOT GAP: retired pre-movement owners have no final
        // shade/status record. Rendering them neutral invents bright effects.
        // Suppress until the boundary supplies their effective render inputs.
        if(premove.n&&!render_info&&ai>=preinfo.n)continue;
        if(render_info&&(!(render_info->status&2)||render_info->native_depth<=0))continue;
        const SceneActorRenderInfo *lighting=premove.n&&ai<preinfo.n?&preinfo[ai]:render_info;
        if(a.render_mode==5&&submissions.n)continue; // Actual submitted matrices own this route.
        if(a.render_mode==6){if(render_info)mode6_sprite(f,a,*render_info,sprite_parts,origins,premove.n!=0,ai,lighting,fx,far_sprites);continue;}
        if(a.render_mode!=0&&a.render_mode!=1&&a.render_mode!=5)continue;
        /* Pre-movement state/parts are the display pose for 08B20. The final
         * actor section remains simulation state, never an animation driver. */
        double trackangle;Vec pos=anchor(a,layers,tracks,trackangle);float sx=a.scale[0]/256.f,sy=(a.render_flags&0x80?a.scale[1]:a.scale[0])/256.f;
        if(premove.n&&ai<preposes.n&&(preposes[ai].flags&1))pos={preposes[ai].world[0],preposes[ai].world[1],preposes[ai].world[2]};
        // 24A80/24BB0 drawn anchor (native_anchor): reproduces w_0c/w_0e/w_10.
        bool screen_flag=(a.render_flags&0x40000000)!=0;int32_t nm[3]={0,0,1};
        bool nat=!screen_flag&&native_anchor(a,layers,tracks,sine_table,f.camera,nm)&&(nm[2]>>2)>0;
        if(nat)pos=eng3_world(f.camera,nm);
        int band[4],band_shift=0;bool banded=nat&&clip_band(a,layers,tracks,sine_table,f.camera,band,&band_shift);
        // 058E0 with 0x20000|0x40000 moves w_0e down by the band lift (mode 0 draws at w_0e).
        if(banded&&band_shift&&a.render_mode==0)pos.y+=float(a.y_offset);
        Matrix rot=rotation(a.render_mode==5?a.rotation[0]*tau/1024:0,yaw+(a.render_mode==5?a.rotation[1]*tau/1024:0),a.render_mode==5?a.rotation[2]*tau/1024:0);
        bool screen=(a.render_flags&0x40000000)!=0;
        float ox=0,oy=0;for(uint32_t oi=0;oi<origins.n;oi++){auto o=origins[oi];if(o.owner_kind==(premove.n?1u:0u)&&o.owner==ai){ox=(a.render_flags&16)?-float(o.origin[0]):float(o.origin[0]);oy=float(o.origin[1]);break;}}
        int shade=eng3_shade::object_red(a,lighting,fx.n?&fx[0]:nullptr); // 23B00 (0x600 floor route: see eng3_shade.hpp)
        // TEMPORARY SNAPSHOT GAP: 1C720 initializes shared g_2CBE0[2]=320.
        // Router 9030 uses that distinct sprite focal value, not GTE H.
        // Replace this bridge when rX exposes the live sprite projection cell.
        const float sprite_focal=sprite_projection.n?float(sprite_projection[0].focal):320.f;
        if(screen&&render_info){pos={float(render_info->screen[0]),float(render_info->screen[1]),0};float scale=(sprite_focal/2)/render_info->native_depth;sx*=scale;sy*=scale;}
        else if(a.render_mode==0&&nat){
            // 03050: v = scale*(g_2CBE8/2)/w_10 (integer), w_10 = MAC Z>>2.
            // World size chosen so the GPU at camera Z = MAC Z draws v/256 px/texel.
            long half=long(sprite_focal)/2,d=nm[2]>>2,v1=long(a.scale[0])*half/d,v2=(a.render_flags&0x80)?long(a.scale[1])*half/d:v1;
            sx=float(v1/256.*nm[2]/(2.*f.camera.focal));sy=float(v2/256.*nm[2]/(2.*f.camera.focal));
        }
        else if(a.render_mode==0){sx*=sprite_focal/f.camera.focal;sy*=sprite_focal/f.camera.focal;}
        for(int secondary=1;secondary>=0;--secondary){
            if(secondary&&submissions.n)continue;
            for(int pi=int(a.part_count)-1;pi>=0;pi--){
                auto p=sprite_parts[a.first_part+pi];if(!(p.draw_paths&(secondary?2:1)))continue;
                SceneMaterial mat=secondary?p.secondary_material:p.material;Vec q[4];
                for(int k=0;k<4;k++){
                    float x=(k&1?p.right:p.left)*sx,y=(k&2?p.bottom:p.top)*sy;
                    if(a.render_mode==0&&a.rotation[2]){double z=a.rotation[2]*tau/1024;float dx=x-ox*sx,dy=y-oy*sy;x=float(cos(z)*dx-sin(z)*dy)+ox*sx;y=float(sin(z)*dx+cos(z)*dy)+oy*sy;}
                    if(secondary){
                        // 231A0 / 394B8: X -> X, sprite Y -> -Z. +28
                        // translation is not yet exposed; preserve the mask.
                        q[k]=add(pos,{float(cos(yaw)*x+sin(yaw)*y),-1.f,float(-sin(yaw)*x+cos(yaw)*y)});
                    }else q[k]=screen?add(pos,{x,y,0}):add(pos,rot({x,y,0}));
                }
                quad(f,q,mat,clut(mat.clut),screen?(pos.x>=160?2:1):0,secondary?0:shade,screen?3:2,secondary?2.f:0);
                f.batches.back().depth=nat&&!screen?sprite_order(nm[2]>>2,depth(f.camera,pos)):depth(f.camera,pos);
                if(banded)std::copy(band,band+4,f.batches.back().clip);
            }
        }
    }
    tag(FAMILY_ACTOR_SPRITE);
    auto overlays=section<SceneOverlayItem>(tick,SCENE_OVERLAY_ITEMS);
    std::vector<SceneOverlayItem> overlay_order;
    for(uint32_t i=0;i<overlays.n;i++)if((overlays[i].flags&5)==5&&(overlays[i].kind==SCENE_UI_BACKDROP||overlays[i].kind==SCENE_UI_HUD))overlay_order.push_back(overlays[i]);
    std::stable_sort(overlay_order.begin(),overlay_order.end(),[](const auto&a,const auto&b){if(a.ot_slot!=b.ot_slot)return a.ot_slot<b.ot_slot;return (a.flags&4)&&(b.flags&4)?a.order<b.order:a.order>b.order;});
    auto backdrop=section<SceneBackdropState>(tick,SCENE_BACKDROP_STATE);bool expanded_sky=false;
    // The observed host clear is the bottom layer. Level 2's row (39870:
    // 66,123,121) shows wherever neither the 16C40 strip (256 rows from its
    // camera-relative Y) nor the world covers, e.g. under the strip's lower
    // edge at the horizon. Unobserved keeps the index-0 default.
    if(backdrop.n&&backdrop[0].clear_observed)f.clear_index=backdrop[0].clear_index;
    // Mode-6 far sprites by bucket. Equal buckets: the actor list (08B20) is
    // prepended after 20190's after_draw strips (handlers_16240 frame step),
    // so its sprites come first in that bucket.
    std::stable_sort(far_sprites.begin(),far_sprites.end(),[](const FarSprite&a,const FarSprite&b){return a.slot<b.slot;});
    size_t next_far=0;
    for(auto o:overlay_order){
        while(next_far<far_sprites.size()&&far_sprites[next_far].slot<=int(o.ot_slot))far_sprite(f,far_sprites[next_far++]);
        float x=float(o.xywh[0]),y=float(o.xywh[1]),w=float(o.xywh[2]),h=float(o.xywh[3]);if(w<=0||h<=0)continue;
        int mode=o.kind==SCENE_UI_HUD?(o.anchor==2?2:1):3,pass=o.kind==SCENE_UI_HUD?3:0;
        Vec q[]={{x,y,0},{x+w,y,0},{x,y+h,0},{x+w,y+h,0}};
        if(wide&&backdrop.n&&(backdrop[0].kind==1||backdrop[0].kind==2)&&!backdrop[0].active_band&&o.kind==SCENE_UI_BACKDROP&&page(o.material.tpage)==14&&!(o.flags&2)){
            if(expanded_sky)continue;expanded_sky=true;
            // 16C40 (Gauntlet) and 071A0 (Cyclops) explicitly repeat their
            // source strip: piece one starts at U=scroll and runs to U=255,
            // pieces two and three restart at U=0 on the same page (072A0).
            // Extend only this evidenced periodic artwork, never other levels.
            float left=-160,right=480;int u=(o.material.uv[0]&255)-int(x);
            q[0].x=q[2].x=left;q[1].x=q[3].x=right;
            // Vertex UV floats retain wrap over multiple 256-byte pages.
            quad(f,q,o.material,clut(o.material.clut),mode,o.color&255,pass);
            // Unit half-open U (pad 3), as unit_overlay_texels; the periodic
            // strip wraps U within its row.
            for(size_t vi=f.vertices.size()-6;vi<f.vertices.size();vi++){auto &v=f.vertices[vi];v.u=u+v.p.x;v.pad=3;}
        }else{quad(f,q,o.material,clut(o.material.clut),mode,o.color&255,pass);unit_overlay_texels(f,o);}
        std::copy(o.clip,o.clip+4,f.batches.back().clip);
        tag(o.kind==SCENE_UI_HUD?FAMILY_HUD:FAMILY_BACKDROP_ITEM);
    }
    while(next_far<far_sprites.size())far_sprite(f,far_sprites[next_far++]);
    // Opaque Z replaces painter buckets. Ordered content keeps stable ties.
    std::stable_sort(f.batches.begin(),f.batches.end(),[](const Batch&a,const Batch&b){if(a.pass!=b.pass)return a.pass<b.pass;if(a.pass==2)return a.depth>b.depth;return false;});
    // Keep material ownership through validity filtering. The GPU consumer
    // merges adjacent accepted opaque batches afterwards, never across holes.
    return f;
}
}
