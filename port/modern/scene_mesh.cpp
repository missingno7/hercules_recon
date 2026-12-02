/* Private modern geometry, consuming only pointer-free SceneSnapshot data.
 * Equations: ENG3 20C50/20ED0/21390/21A10, 24A80/24B00, BB00.
 * Canonical range/status/camera state is never modified. */
#include "scene_mesh.hpp"
#include <algorithm>
#include <cmath>
#include <stdexcept>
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
struct Matrix {float a[3][3];Vec operator()(Vec v)const{return{a[0][0]*v.x+a[0][1]*v.y+a[0][2]*v.z,a[1][0]*v.x+a[1][1]*v.y+a[1][2]*v.z,a[2][0]*v.x+a[2][1]*v.y+a[2][2]*v.z};}};
static Matrix rotation(double x,double y,double z){
    double s0=cos(x),c0=sin(x),s1=cos(y),c1=sin(y),s2=cos(z),c2=sin(z),t1=c1*c0,t2=c0*s1;
    return{{{float(c2*t1+s2*s1),float(s2*t1-c2*s1),float(c1*s0)},
        {float(c2*s0),float(s2*s0),float(-c0)},
        {float(c2*t2-c1*s2),float(s2*t2+c2*c1),float(s1*s0)}}};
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
Frame compose(const SceneAssets *assets,const SceneSnapshot *tick,bool wide){
    Frame f;auto cameras=section<SceneCamera>(tick,SCENE_CAMERA);if(!cameras.n)return f;f.camera=cameras[0];
    auto effective=section<SceneEffectiveCamera>(tick,SCENE_EFFECTIVE_CAMERA);
    if(effective.n&&(effective[0].flags&3)==3){auto e=effective[0];std::copy(e.view,e.view+9,f.camera.view);f.camera.height=e.height;f.camera.active_layer=e.active_layer;f.camera.center_x=e.center_x;f.camera.center_y=e.center_y;f.camera.focal=e.focal;}
    auto fx=section<SceneEffects>(tick,SCENE_EFFECTS);if(fx.n&&(fx[0].flags&1))f.final_shade=fx[0].shade_level;
    auto meshes=section<SceneMesh>(assets,SCENE_MESHES);auto points=section<uint32_t>(assets,SCENE_PACKED_POINTS);
    auto faces=section<SceneMeshFace>(assets,SCENE_FACES);auto mats=section<SceneMaterial>(assets,SCENE_MATERIALS);
    auto layers=section<SceneLayer>(assets,SCENE_LAYERS);auto tracks=section<SceneTrackCell>(assets,SCENE_TRACK_CELLS);
    auto streams=section<SceneLayerStream>(assets,SCENE_LAYER_STREAMS);auto lanes=section<SceneLane>(assets,SCENE_LANES);
    auto words=section<uint32_t>(assets,SCENE_LANE_WORDS);auto ranges=section<SceneRange>(tick,SCENE_RANGES);
    /* Modern widening visits more columns on the SAME engine-eligible layers
     * and rows. No writes to 4078C, no disconnected layer admission. */
    for(uint32_t li=0;li<layers.n&&li<ranges.n;li++){
        auto l=layers[li];auto r=ranges[li];if(r.tick!=int(tick->tick)-1)continue;
        for(uint32_t si=0;si<l.stream_count;si++){
            auto stream=streams[l.first_stream+si];auto lane=lanes[stream.lane];
            for(int row=std::max(0,r.first);row<std::min(int(lane.rows),r.end)&&row<int(l.track_count);row++){
                auto c=tracks[l.first_track+row];double angle=-c.angle08*tau/4096;
                for(uint32_t col=0;col<lane.columns;col++){
                    uint32_t packed=words[lane.first_word+row*lane.columns+col],id=(packed>>1)&1023;
                    if(packed&1){col+=(packed>>1)&31;continue;} // Authored forward empty run, 204C0.
                    if(!id||id>meshes.n)continue;auto mesh=meshes[id-1];if(!mesh.point_count)continue;
                    bool mirror=(packed>>24)&1;float ybase=stream.lateral*32-(((int8_t)(packed>>24))&~1)*2;std::vector<Vec> p;
                    for(uint32_t pi=0;pi<mesh.point_count;pi++){
                        uint32_t value=points[mesh.first_point+pi];float sx=s8(value)*2,sy=s16(value>>8)*2,sz=(value>>24)*2;Vec v{};
                        if(!c.curve){double x=col*128.f-704+(mirror?sx:-sx),z=(row-c.pivot)*128+sz;
                            v={float(c.x/4096.f+cos(angle)*x+sin(angle)*z),ybase+sy,float(c.z/4096.f-sin(angle)*x+cos(angle)*z)};
                        }else{
                            auto pc=tracks[l.first_track+c.pivot];double a=-c.angle0a*tau/4096;
                            double base=(c.curve==1?row-c.pivot+16:c.pivot-row-16)*64+a*4096/tau;
                            double ang=(base+(c.curve==1?int(value>>24):-int(value>>24)))*tau/4096;
                            double rad=c.curve==1?(mirror?sx:-sx)-(2008-col*128.f):(-600-col*128.f)+(mirror?-sx:sx);
                            double sign=c.curve==1?1:-1;
                            v={float(pc.x/4096.f+sign*cos(a)*1304+sin(ang)*rad),ybase+sy,float(pc.z/4096.f-sign*sin(a)*1304+cos(ang)*rad)};
                        }p.push_back(v);
                    }
                    Vec centre{};for(auto v:p)centre=add(centre,{v.x/mesh.point_count,v.y/mesh.point_count,v.z/mesh.point_count});
                    int fog=std::clamp((int(depth(f.camera,centre)/4)-64)>>5,1,29);
                    for(uint32_t fi=0;fi<mesh.face_count;fi++){
                        auto face=faces[mesh.first_face+fi];Vec q[4];for(int k=0;k<4;k++)q[k]=p.at(face.vertex[k]);
                        auto mat=mats[face.material];quad(f,q,mat,fog,0,128,(mat.flags&1)?2:1);
                        for(size_t vi=f.vertices.size()-6;vi<f.vertices.size();vi++)f.vertices[vi].pad=mirror?2.f:1.f;
                        if(mat.flags&1)f.batches.back().depth+=float(face.material_word>>24)*4;
                    }
                }
            }
        }
    }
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
        float sx=a.scale[0]/256.f,sy=(a.render_flags&0x80?a.scale[1]:a.scale[0])/256.f,sz=(a.render_flags&0x80?a.scale[2]:a.scale[0])/256.f;
        auto rot=rotation(a.rotation[0]*tau/1024,a.rotation[1]*tau/1024+trackangle,a.rotation[2]*tau/1024);
        auto shape=shapes[a.shape_id-1];uint32_t origin=shape.origin_packed;
        const SceneObjectInstance *instance=nullptr;for(uint32_t ii=0;ii<instances.n;ii++)if(instances[ii].actor==ai&&((instances[ii].flags&8)!=0)==pre_objects&&(instances[ii].flags&1)){instance=&instances[ii];break;}
        pos=add(pos,rot({s8(origin)*sx,s16(origin>>8)*sy,s8(origin>>24)*sz}));Vec cache[64]{};bool known[64]{};
        for(uint32_t bi=0;bi<blocks.n;bi++){
            auto b=blocks[bi];if(b.shape!=a.shape_id)continue;
            const SceneObjectBlock *next=nullptr;
            if(a.render_mode==3&&a.next_frame)for(uint32_t ni=0;ni<blocks.n;ni++)if(blocks[ni].shape==a.next_frame&&blocks[ni].index==b.index){next=&blocks[ni];break;}
            for(uint32_t pi=0;pi<b.point_count&&pi<64;pi++){
                uint32_t v=object_points[b.first_point+pi];Vec p{s16(v>>8),s8(v>>24),s8(v)};
                if(instance){for(uint32_t mi=0;mi<instance->point_count;mi++){auto mp=morph[instance->first_point+mi];if(mp.block==b.index&&mp.index==pi){p={float(mp.xyz[0]),float(mp.xyz[1]),float(mp.xyz[2])};break;}}}
                else if(next&&next->point_count==b.point_count){uint32_t nv=object_points[next->first_point+pi];float t=std::min(a.animation_fraction,256u)/256.f;
                    p={p.x+(s16(nv>>8)-p.x)*t,p.y+(s8(nv>>24)-p.y)*t,p.z+(s8(nv)-p.z)*t};}
                cache[pi]=add(pos,rot({p.x*sx,p.y*sy,p.z*sz}));known[pi]=true;
            }
            for(uint32_t fi=0;fi<b.face_count;fi++){
                auto face=object_faces[b.first_face+fi];Vec q[4];bool valid=true;for(int k=0;k<4;k++){unsigned idx=face.vertex[k];if(idx>=64||!known[idx]){valid=false;break;}q[k]=cache[idx];}if(!valid)continue;
                uint32_t flags=face.topology>>24;
                if((flags&8)&&!(flags&1)&&(flags&4)){
                    // O13: unknown script-owned hiding is never widened.
                    if(!fx.n||!(fx[0].flags&4)||!(fx[0].flags&2))continue;
                }
                int fog=std::clamp(int(depth(f.camera,pos)/128),1,29);quad(f,q,face.material,fog,0,128,(face.material.flags&1)?2:1);
                float sidedness=(flags&8)&&(flags&1)?0.f:2.f;
                for(size_t vi=f.vertices.size()-6;vi<f.vertices.size();vi++)f.vertices[vi].pad=sidedness;
            }
        }
    }
    double yaw=f.camera.view[4]*tau/4096;
    auto submissions=section<SceneSubmission>(tick,SCENE_SUBMISSIONS);auto submitted_parts=section<SceneSpritePart>(tick,SCENE_SUBMISSION_PARTS);
    for(int si=int(submissions.n)-1;si>=0;--si){
        auto s=submissions[si];auto a=s.state;if(!s.part_count||!a.resource)continue;
        if(a.render_mode!=5&&s.draw_path!=2)continue;
        // The boundary coalesces one native draw. Preserve repeated draws:
        // identical geometry can deliberately blend more than once (O17).
        bool screen=(a.render_flags&0x40000000)!=0;Vec pos{s.world[0],s.world[1],s.world[2]};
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
            f.batches.back().depth=(a.render_flags&0x2000)?float(s.native_depth*4):depth(f.camera,pos);
            std::copy(s.clip,s.clip+4,f.batches.back().clip);
        }
    }
    auto sprite_actors=premove.n?premove:actors;auto sprite_parts=premove.n?preparts:parts;
    for(uint32_t ai=0;ai<sprite_actors.n;ai++){
        auto a=sprite_actors[ai];if(!a.part_count||!a.resource||a.layer>=layers.n||!layers[a.layer].track_count)continue;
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
        if(a.render_mode!=0&&a.render_mode!=1&&a.render_mode!=5)continue;
        /* Pre-movement state/parts are the display pose for 08B20. The final
         * actor section remains simulation state, never an animation driver. */
        double trackangle;Vec pos=anchor(a,layers,tracks,trackangle);float sx=a.scale[0]/256.f,sy=(a.render_flags&0x80?a.scale[1]:a.scale[0])/256.f;
        if(premove.n&&ai<preposes.n&&(preposes[ai].flags&1))pos={preposes[ai].world[0],preposes[ai].world[1],preposes[ai].world[2]};
        Matrix rot=rotation(a.render_mode==5?a.rotation[0]*tau/1024:0,yaw+(a.render_mode==5?a.rotation[1]*tau/1024:0),a.render_mode==5?a.rotation[2]*tau/1024:0);
        bool screen=(a.render_flags&0x40000000)!=0;
        float ox=0,oy=0;for(uint32_t oi=0;oi<origins.n;oi++){auto o=origins[oi];if(o.owner_kind==(premove.n?1u:0u)&&o.owner==ai){ox=(a.render_flags&16)?-float(o.origin[0]):float(o.origin[0]);oy=float(o.origin[1]);break;}}
        int shade=fx.n?fx[0].engine_colour&255:128;if(lighting)shade=std::clamp(int(shade*lighting->shade_scale/128),0,255);
        // TEMPORARY SNAPSHOT GAP: 1C720 initializes shared g_2CBE0[2]=320.
        // Router 9030 uses that distinct sprite focal value, not GTE H.
        // Replace this bridge when rX exposes the live sprite projection cell.
        const float sprite_focal=sprite_projection.n?float(sprite_projection[0].focal):320.f;
        if(screen&&render_info){pos={float(render_info->screen[0]),float(render_info->screen[1]),0};float scale=(sprite_focal/2)/render_info->native_depth;sx*=scale;sy*=scale;}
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
                f.batches.back().depth=depth(f.camera,pos);
            }
        }
    }
    auto overlays=section<SceneOverlayItem>(tick,SCENE_OVERLAY_ITEMS);
    std::vector<SceneOverlayItem> overlay_order;
    for(uint32_t i=0;i<overlays.n;i++)if((overlays[i].flags&5)==5&&(overlays[i].kind==SCENE_UI_BACKDROP||overlays[i].kind==SCENE_UI_HUD))overlay_order.push_back(overlays[i]);
    std::stable_sort(overlay_order.begin(),overlay_order.end(),[](const auto&a,const auto&b){if(a.ot_slot!=b.ot_slot)return a.ot_slot<b.ot_slot;return (a.flags&4)&&(b.flags&4)?a.order<b.order:a.order>b.order;});
    auto backdrop=section<SceneBackdropState>(tick,SCENE_BACKDROP_STATE);bool expanded_sky=false;
    for(auto o:overlay_order){
        float x=float(o.xywh[0]),y=float(o.xywh[1]),w=float(o.xywh[2]),h=float(o.xywh[3]);if(w<=0||h<=0)continue;
        int mode=o.kind==SCENE_UI_HUD?(o.anchor==2?2:1):3,pass=o.kind==SCENE_UI_HUD?3:0;
        Vec q[]={{x,y,0},{x+w,y,0},{x,y+h,0},{x+w,y+h,0}};
        if(wide&&backdrop.n&&backdrop[0].kind==1&&!backdrop[0].active_band&&o.kind==SCENE_UI_BACKDROP&&page(o.material.tpage)==14&&!(o.flags&2)){
            if(expanded_sky)continue;expanded_sky=true;
            // 16C40/072A0 explicitly repeat the Gauntlet source strip.
            // Extend only this evidenced periodic artwork, never other levels.
            float left=-160,right=480;int u=(o.material.uv[0]&255)-int(x);
            q[0].x=q[2].x=left;q[1].x=q[3].x=right;
            // Vertex UV floats retain wrap over multiple 256-byte pages.
            quad(f,q,o.material,clut(o.material.clut),mode,o.color&255,pass);
            for(size_t vi=f.vertices.size()-6;vi<f.vertices.size();vi++){auto &v=f.vertices[vi];v.u=u+v.p.x;}
        }else quad(f,q,o.material,clut(o.material.clut),mode,o.color&255,pass);
        std::copy(o.clip,o.clip+4,f.batches.back().clip);
    }
    // Opaque Z replaces painter buckets. Ordered content keeps stable ties.
    std::stable_sort(f.batches.begin(),f.batches.end(),[](const Batch&a,const Batch&b){if(a.pass!=b.pass)return a.pass<b.pass;if(a.pass==2)return a.depth>b.depth;return false;});
    // Keep material ownership through validity filtering. The GPU consumer
    // merges adjacent accepted opaque batches afterwards, never across holes.
    return f;
}
}
