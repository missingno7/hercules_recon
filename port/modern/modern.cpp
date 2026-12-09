/* Optional live SDL3 GPU backend. All game content enters through SceneSnapshot.
 * This file owns GPU/window presentation only, never simulation/asset state. */
#include "modern.h"
#include "scene_mesh.hpp"
#include "../scene/scene_timing.h"
#include <SDL3/SDL_gpu.h>
#define WIN32_LEAN_AND_MEAN
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <d3dcompiler.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
namespace {
bool enabled=false,wide=false,smoke=false,size_set=false;unsigned width=1920,height=1080,engine=0;
bool capture_sequence=false;
std::string capture_directory,motion_directory;
std::vector<unsigned> capture_ticks{100,300,600};
uint64_t motion_start=0,motion_next=0;unsigned motion_frames=0;float display_alpha=1;std::array<float,4> display_camera{};std::array<float,2> display_yaw{};
SceneAssets *assets=nullptr;SceneSnapshot *current=nullptr,*previous=nullptr;
Uint64 snapshot_time=0;uint64_t received=0,presented=0,scene_presented=0,fallback_presented=0,material_refusals=0;
uint64_t camera_interpolations=0,camera_snaps=0,fallback_title=0,fallback_scene_engine=0;
std::unique_ptr<modern::Frame> cached_frame;unsigned cached_tick=~0u,cached_epoch=~0u;
SDL_Window *window=nullptr;SDL_GPUDevice *device=nullptr;
SDL_GPUTexture *canvas=nullptr,*destination=nullptr,*depth_texture=nullptr,*order_depth=nullptr,*rgba=nullptr,*atlas=nullptr,*tables=nullptr,*palette=nullptr;
SDL_GPUBuffer *vertices=nullptr;SDL_GPUTransferBuffer *upload=nullptr,*download=nullptr;
SDL_GPUShader *vs=nullptr,*ps=nullptr,*resolve_vs=nullptr,*resolve_ps=nullptr;
SDL_GPUGraphicsPipeline *pipelines[4]{},*resolve=nullptr,*window_resolve=nullptr;
SDL_GPUGraphicsPipeline *order_mask_pipeline=nullptr,*order_actor_pipeline=nullptr;
unsigned target_width=0,target_height=0;constexpr unsigned vertex_capacity=9*1024*1024;
constexpr unsigned atlas_bytes=2048*1024,table_rows=32+256+1024,table_bytes=256*table_rows;
constexpr unsigned atlas_offset=vertex_capacity,table_offset=atlas_offset+atlas_bytes,palette_offset=table_offset+table_bytes;
std::array<unsigned char,320*240> fallback{};std::array<unsigned char,768> fallback_palette{};bool have_fallback=false;
struct Uniform {float camera[4],rotation[4],projection[4],viewport[4];};
const char *hlsl=R"(
cbuffer Camera:register(b0,space1){float4 camera;float4 rotation;float4 projection;float4 viewport;};
struct I{float3 p:TEXCOORD0;float2 uv:TEXCOORD1;float4 mat:TEXCOORD2;float4 color:TEXCOORD3;float2 samples:TEXCOORD4;uint rect:TEXCOORD5;};
struct O{float4 p:SV_Position;float2 uv:TEXCOORD0;nointerpolation float4 mat:TEXCOORD1;nointerpolation float4 color:TEXCOORD2;nointerpolation float2 samples:TEXCOORD3;nointerpolation float2 raster:TEXCOORD4;nointerpolation uint rect:TEXCOORD5;};
O VSMain(I v){O o;o.raster=0;o.rect=v.rect;if(v.mat.z<.5){float3 d=v.p-camera.xyz;
 float3 q=projection.w>1.5?v.p:2*float3(rotation.y*d.x-rotation.x*d.z,d.y,rotation.x*d.x+rotation.y*d.z+camera.w);
 float a=rotation.w/(rotation.w-rotation.z);
 o.p=float4(2*projection.z*viewport.y/(240*viewport.x)*q.x+2*(projection.x-160)*viewport.y/(240*viewport.x)*q.z,
 (1-2*projection.y/240)*q.z-2*projection.z/240*q.y,a*q.z-a*rotation.z,q.z);
 // Camera-space pads 0..2 may carry a depth scale in samples.x (ENG1 mode4
 // fixed ordering Z, scene_mesh.cpp): depth as at view Z*scale, same XY.
 if(projection.w>1.5){if(viewport.z>.5)o.p.z=(2048-v.color.z)*q.z/2048;else if(v.color.w<2.5&&v.samples.x>0)o.p.z=a*q.z-a*rotation.z/v.samples.x;}
 else o.p.z-=v.color.z*a*rotation.z/max(q.z,rotation.z);
 // Mode .25: ENG1 face under the native floor raster convention (scene_mesh.cpp
 // eng1_native_raster): draw 0.5-1/64 classic px up-left; PS keeps texture phase.
 if(v.mat.z>.125){float d=-(.5-1.0/64);o.p.x+=2*d*viewport.y/(240*viewport.x)*q.z;o.p.y-=2*d/240*q.z;o.raster=d*viewport.y/240;}
 }else{float x=v.p.x*viewport.y/240;
 if(v.mat.z>1.5&&v.mat.z<2.5)x=viewport.x-(320-v.p.x)*viewport.y/240;
 if(v.mat.z>2.5)x=viewport.x/2+(v.p.x-160)*viewport.y/240;
 o.p=float4(x*2/viewport.x-1,1-v.p.y/120,0,1);}
 o.uv=v.uv;o.mat=v.mat;o.color=v.color;o.samples=v.samples;return o;}
Texture2D<uint> indices:register(t0,space2);Texture2D<uint> lookup:register(t1,space2);Texture2D<uint> dst:register(t2,space2);
uint PSMain(O i,bool front:SV_IsFrontFace):SV_Target0{
 float2 gx=ddx(i.uv),gy=ddy(i.uv);
 if(i.color.w>.5&&i.color.w<1.5&&!front)discard;
 if(i.color.w>1.5&&i.color.w<2.5&&front)discard;
 int pg=(int)i.mat.x;int2 uv;
 if(i.color.w>5.5){
  // Pad 6: native code64 rows (HERCULES.EXE 0CAB0) read page+(V&255)*256+U
  // linearly; U past 255 continues in the next row and from row 255 in the
  // next page. Unwrapped half-open U/V; certification checks the same bytes.
  int2 q=(int2)floor(i.uv);int row=(q.y&255)+(q.x>>8);if(pg>=0)pg+=row>>8;uv=int2(q.x&255,row&255);}
 else if(i.color.w>4.5){
  // Pad 5: generic sprite route's native texel set per axis (scene_mesh.cpp
  // native_sample_set): floor toward the read side, clamp into the set.
  float2 code=i.samples,lo=fmod(code,256),hi=fmod(floor(code/256),256),down=floor(code/65536);
  uv=(int2)clamp(floor(i.uv+down*(1-1.0/1024)),lo,hi);}
 else if(i.color.w>3.5)uv=int2(ceil(i.uv.x),floor(i.uv.y));
 else{float2 fu=i.uv;
  // Native raster faces sample at their unshifted position, inside their own texel rectangle.
  if(i.raster.x!=0)fu=clamp(fu+i.raster.x*gx+i.raster.y*gy,float2(i.rect&255,(i.rect>>16)&255),float2((i.rect>>8)&255,i.rect>>24));
  uv=(int2)floor(fu+(i.color.w>2.5?0:.5));}uv&=255;
 uint t=pg<0?(uint)uv.x:indices.Load(int3(int2((pg%8)*256,(pg/8)*256)+uv,0));if(t==0)discard;
 // D420/CC50 opaque: CLUT only, no colour-row shading. E680/DD70
 // blended: raw source (no CLUT), optional shade then indexed blend.
 // renderer_contract/pixels.md and shaded_edges.md; source zero gates both.
 if(i.color.y>.5){if((int)i.mat.w!=128)t=lookup.Load(int3(t,32+clamp((int)i.mat.w,0,255),0));
 uint d=dst.Load(int3((int2)i.p.xy,0));t=lookup.Load(int3(d,288+(int)i.color.x*256+t,0));}
 else t=lookup.Load(int3(t,(int)i.mat.y,0));return t;}
)";
const char *resolve_hlsl=R"(
cbuffer Output:register(b0,space3){float4 bounds;float4 size;};
struct O{float4 p:SV_Position;};
O VSMain(uint id:SV_VertexID){O o;o.p=float4(id==2?3:-1,id==1?3:-1,0,1);return o;}
Texture2D<uint> pixels:register(t0,space2);Texture2D<uint> lookup:register(t1,space2);Texture2D<float4> palette:register(t2,space2);
float4 PSMain(O i):SV_Target0{float2 p=i.p.xy-bounds.xy;
 if(any(p<0)||any(p>=bounds.zw))return float4(0,0,0,1);
 int2 q=(int2)i.p.xy;uint t=pixels.Load(int3(q,0));
 if(size.z!=128)t=lookup.Load(int3(t,32+(int)size.z,0));return palette.Load(int3(t,0,0));}
)";
void check(bool v,const char *s){if(!v)throw std::runtime_error(std::string(s)+": "+SDL_GetError());}
template<class T>const T *section(const SceneSnapshot *s,int kind,unsigned *count=nullptr){uint32_t n=0;auto p=(const T*)scene_section(s,kind,sizeof(T),&n);if(count)*count=n;return p;}
void filter_materials(modern::Frame &f,const SceneSnapshot *s){
 unsigned count=0;auto records=section<SceneTextureValidity>(s,SCENE_TEXTURE_VALIDITY,&count);
 static unsigned reports=0;static uint64_t reported=0;
 f.known_bytes.assign(18*65536,0);
 // Exact kind3 records are an ordered exhaustive partition; summaries and
 // assignment never grant permission. UNKNOWN spans remain untouched.
 uint32_t end=0;bool partition=true,exact=false;
 for(unsigned i=0;i<count;i++){auto r=records[i];if(r.kind!=3)continue;exact=true;
  if(r.offset[0]!=end||!r.bytes[0]||r.bytes[1]||r.total!=r.bytes[0]||r.bytes[0]>18*65536-end){partition=false;break;}
  if(r.generation==s->epoch&&r.state==SCENE_INITIALISED&&r.covered==r.total&&r.first_unknown==UINT32_MAX)
   std::fill(f.known_bytes.begin()+end,f.known_bytes.begin()+end+r.bytes[0],1);
  end+=r.bytes[0];
 }
 if(!exact||!partition||end!=18*65536)std::fill(f.known_bytes.begin(),f.known_bytes.end(),0);
#ifdef HERCULES_MODERN_PREVALIDITY_FIXTURE
 // Only the lane's offline archived-snapshot target defines this macro.
 // It is absent from canonical CMake and all live probes/release targets.
 static bool once=false;if(!once){fprintf(stderr,"PRE-VALIDITY OFFLINE DIAGNOSTIC: raw archived materials, not live validity acceptance\n");once=true;}
 std::fill(f.known_bytes.begin(),f.known_bytes.end(),1);
#endif
 std::vector<modern::Batch> accepted;
 for(auto b:f.batches){auto m=f.materials.at(b.material);unsigned pg=(m.tpage&0x180)==0x180?16:(m.tpage&31)>>1;
  float u0=1e9f,u1=-1e9f,v0=u0,v1=u1;
  for(uint32_t i=0;i<b.count;i++){auto v=f.vertices.at(b.first+i);u0=std::min(u0,v.u);u1=std::max(u1,v.u);v0=std::min(v0,v.v);v1=std::max(v1,v.v);}
  int x0=int(std::floor(u0+.5f)),x1=int(std::floor(u1+.5f)),y0=int(std::floor(v0+.5f)),y1=int(std::floor(v1+.5f));
  const float pad=f.vertices.at(b.first).pad;const bool linear=pad>5.5f;unsigned last_page=pg;
  if(pad>2.5f){x0=int(std::floor(u0));y0=int(std::floor(v0));x1=int(std::ceil(u1))-1;y1=int(std::ceil(v1))-1;}
  if(pad>3.5f&&!linear){x0=int(std::floor(u0))+1;x1=int(std::ceil(u1));}
  if(pad>4.5f&&!linear){auto v=f.vertices.at(b.first);unsigned su=unsigned(v.sample_u),sv=unsigned(v.sample_v);
   x0=su&255;x1=(su>>8)&255;y0=sv&255;y1=(sv>>8)&255;} // exactly the clamped set the shader can read
  bool ready=true;unsigned bad=0;
  if(linear){
   // Pad 6 (native 0CAB0 rows): each row reads U..U+w-1 linearly from
   // page+(row&255)*256, so U past 255 is the next row/page, never a wrap.
   y1=std::min(y1,y0+255);
   for(int y=y0;y<=y1&&ready&&!(m.flags&2);y++)for(int x=x0;x<=x1;x++){
    int64_t at=int64_t(pg)*65536+(y&255)*256+x;
    if(at<0||at>=18*65536||!f.known_bytes[size_t(at)]){ready=false;bad=unsigned(std::min<int64_t>(std::max<int64_t>(at,0),18*65536));break;}
    last_page=std::max(last_page,unsigned(at/65536));
   }
  }else{
   x1=std::min(x1,x0+255);y1=std::min(y1,y0+255);
   for(int y=y0;y<=y1&&ready&&!(m.flags&2);y++)for(int x=x0;x<=x1;x++){
    unsigned at=pg*65536+(y&255)*256+(x&255);if(!f.known_bytes[at]){ready=false;bad=at;break;}
   }
  }
  // PC D420 normalizes engine rows224..255 to raw row zero; neither it
  // nor E680 samples the PSX palette cache. Do not invent that dependency.
  // Actual host remap rows480..510 are the separate initialized LUT section.
  if(!ready){material_refusals++;f.refused_draws++;f.refused_first.push_back(b.first);if(b.family<modern::FAMILY_COUNT)f.family_refused[b.family]++;unsigned bit=bad/65536;
   // Probe diagnostic: one JSON line per refused draw, joined with the exact
   // section54 kind3 span that withheld permission (no permission is granted).
   static FILE *refusal_log=nullptr;static bool refusal_open=false;
   if(!refusal_open){refusal_open=true;const char *path=getenv("HERCULES_MODERN_REFUSALS");if(path&&*path)refusal_log=fopen(path,"wb");}
   if(refusal_log){const SceneTextureValidity *span=nullptr;
    for(unsigned i=0;i<count;i++)if(records[i].kind==3&&records[i].offset[0]<=bad&&bad-records[i].offset[0]<records[i].bytes[0]){span=&records[i];break;}
    float sx0=1e9f,sx1=-1e9f,sy0=1e9f,sy1=-1e9f;
    for(uint32_t i=0;i<b.count;i++){auto v=f.vertices.at(b.first+i);if(v.p.z<=0)continue;float x=f.camera.center_x+f.camera.focal*v.p.x/v.p.z,y=f.camera.center_y+f.camera.focal*v.p.y/v.p.z;sx0=std::min(sx0,x);sx1=std::max(sx1,x);sy0=std::min(sy0,y);sy1=std::max(sy1,y);}
    fprintf(refusal_log,"{\"screen\":[%.0f,%.0f,%.0f,%.0f],\"tick\":%u,\"epoch\":%u,\"pass\":%d,",sx0,sy0,sx1,sy1,s->tick,s->epoch,b.pass);
    fprintf(refusal_log,"\"_\":%d,\"blended\":%d,\"tpage\":%u,\"clut\":%u,\"page\":%u,\"u\":[%d,%d],\"v\":[%d,%d],\"bad\":%u,\"span\":[%u,%u],\"state\":%u,\"covered\":%u,\"event\":%u,\"event_tick\":%u,\"flags\":%u}\n",
     0,b.blended?1:0,m.tpage,m.clut,pg,x0,x1,y0,y1,bad,span?span->offset[0]:0,span?span->bytes[0]:0,span?span->state:0,span?span->covered:0,span?span->upload_event:0,span?span->upload_tick:0,span?span->flags:0);}
   if(!(reported&(UINT64_C(1)<<bit))&&reports<8){reported|=UINT64_C(1)<<bit;reports++;
    fprintf(stderr,"modern refused material: tick=%u epoch=%u tpage=%04x clut=%04x first_unknown=%u; omitting dependent batch only\n",s->tick,s->epoch,m.tpage,m.clut,bad);
   }continue;
  }
  f.accepted_draws++;if(b.family<modern::FAMILY_COUNT){f.family_accepted[b.family]++;if(b.blended)f.family_blended[b.family]++;}if(!(m.flags&2))for(unsigned p=pg;p<=last_page;p++)f.used_pages[p]=true;
  if(!b.blended&&!accepted.empty()){auto &p=accepted.back();if(!p.blended&&p.pass==b.pass&&p.first+p.count==b.first&&std::equal(p.clip,p.clip+4,b.clip)){p.count+=b.count;continue;}}
  accepted.push_back(b);
 }
 f.batches=std::move(accepted);
}
SDL_GPUTexture *texture(SDL_GPUTextureFormat format,unsigned w,unsigned h,SDL_GPUTextureUsageFlags usage){
 SDL_GPUTextureCreateInfo i{};i.type=SDL_GPU_TEXTURETYPE_2D;i.format=format;i.width=w;i.height=h;i.layer_count_or_depth=1;i.num_levels=1;i.sample_count=SDL_GPU_SAMPLECOUNT_1;i.usage=usage;
 auto p=SDL_CreateGPUTexture(device,&i);check(p,"GPU texture");return p;
}
SDL_GPUShader *compile(pD3DCompile fn,const char *source,const char *entry,const char *target,SDL_GPUShaderStage stage,bool final){
 ID3DBlob *code=nullptr,*err=nullptr;HRESULT h=fn(source,strlen(source),"modern.hlsl",nullptr,nullptr,entry,target,D3DCOMPILE_ENABLE_STRICTNESS,0,&code,&err);
 std::string message=err?std::string((char*)err->GetBufferPointer(),err->GetBufferSize()):"";if(err)err->Release();if(FAILED(h))throw std::runtime_error(message);
 SDL_GPUShaderCreateInfo i{};i.code_size=code->GetBufferSize();i.code=(Uint8*)code->GetBufferPointer();i.entrypoint=entry;i.format=SDL_GPU_SHADERFORMAT_DXBC;i.stage=stage;
 if(stage==SDL_GPU_SHADERSTAGE_VERTEX)i.num_uniform_buffers=final?0:1;else{i.num_storage_textures=3;i.num_uniform_buffers=final?1:0;}
 auto p=SDL_CreateGPUShader(device,&i);code->Release();check(p,"GPU shader");return p;
}
SDL_GPUGraphicsPipeline *make_resolve(SDL_GPUTextureFormat format){
 SDL_GPUGraphicsPipelineCreateInfo i{};SDL_GPUColorTargetDescription c{};c.format=format;
 i.vertex_shader=resolve_vs;i.fragment_shader=resolve_ps;i.primitive_type=SDL_GPU_PRIMITIVETYPE_TRIANGLELIST;
 i.rasterizer_state.fill_mode=SDL_GPU_FILLMODE_FILL;i.multisample_state.sample_count=SDL_GPU_SAMPLECOUNT_1;
 i.target_info.color_target_descriptions=&c;i.target_info.num_color_targets=1;
 auto p=SDL_CreateGPUGraphicsPipeline(device,&i);check(p,"palette pipeline");return p;
}
void resize(unsigned w,unsigned h){
 if(w==target_width&&h==target_height)return;check(w&&h&&w<=8192&&h<=8192,"target extent");SDL_WaitForGPUIdle(device);
 for(auto t:{canvas,destination,depth_texture,order_depth,rgba})if(t)SDL_ReleaseGPUTexture(device,t);
 if(download)SDL_ReleaseGPUTransferBuffer(device,download);
 canvas=texture(SDL_GPU_TEXTUREFORMAT_R8_UINT,w,h,SDL_GPU_TEXTUREUSAGE_COLOR_TARGET|SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);
 destination=texture(SDL_GPU_TEXTUREFORMAT_R8_UINT,w,h,SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);
 depth_texture=texture(SDL_GPU_TEXTUREFORMAT_D32_FLOAT,w,h,SDL_GPU_TEXTUREUSAGE_DEPTH_STENCIL_TARGET);
 order_depth=texture(SDL_GPU_TEXTUREFORMAT_D32_FLOAT,w,h,SDL_GPU_TEXTUREUSAGE_DEPTH_STENCIL_TARGET);
 rgba=texture(SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,w,h,SDL_GPU_TEXTUREUSAGE_COLOR_TARGET);
 SDL_GPUTransferBufferCreateInfo t{SDL_GPU_TRANSFERBUFFERUSAGE_DOWNLOAD,w*h*4,0};download=SDL_CreateGPUTransferBuffer(device,&t);check(download,"GPU readback");
 target_width=w;target_height=h;
}
void palette_pass(SDL_GPUCommandBuffer *cmd,SDL_GPUTexture *target,SDL_GPUGraphicsPipeline *pipeline,unsigned w,unsigned h,int shade,bool pillarbox){
 SDL_GPUColorTargetInfo ci{};ci.texture=target;ci.load_op=SDL_GPU_LOADOP_CLEAR;ci.store_op=SDL_GPU_STOREOP_STORE;ci.clear_color={0,0,0,1};
 auto pass=SDL_BeginGPURenderPass(cmd,&ci,1,nullptr);check(pass,"palette pass");SDL_BindGPUGraphicsPipeline(pass,pipeline);
 float out[8]={0,0,float(w),float(h),float(target_width),float(target_height),float(shade),0};
 if(pillarbox){float rw=std::min(float(w),h*4.f/3),rh=std::min(float(h),w*3.f/4);out[0]=(w-rw)/2;out[1]=(h-rh)/2;out[2]=rw;out[3]=rh;}
 SDL_PushGPUFragmentUniformData(cmd,0,out,sizeof(out));SDL_GPUTexture *ts[]={canvas,tables,palette};SDL_BindGPUFragmentStorageTextures(pass,0,ts,3);SDL_DrawGPUPrimitives(pass,3,1,0,0);SDL_EndGPURenderPass(pass);
}
void receive(const SceneAssets *a,const SceneSnapshot *s,void *){
 try{
  if(!enabled)return;engine=s->engine;
  if(!assets||assets->assets_id_lo!=a->assets_id_lo||assets->assets_id_hi!=a->assets_id_hi){scene_free(assets);assets=scene_copy(a);scene_free(previous);previous=nullptr;scene_free(current);current=nullptr;}
  {uint64_t copy_start=scene_time_now();scene_free(previous);previous=current;current=scene_copy(s);scene_time_add(SCENE_TIME_RECEIVE,copy_start);}check(assets&&current,"scene copy");snapshot_time=SDL_GetTicksNS();received++;
  if(received==1)fprintf(stderr,"modern: snapshot coverage=0x%x; sampled identities snap; unresolved composition is recorded in rX/requests.md\n",s->coverage);
  if(smoke&&(s->tick==120||s->tick==180)){SDL_Event e{};e.type=s->tick==120?SDL_EVENT_KEY_DOWN:SDL_EVENT_KEY_UP;e.key.scancode=SDL_SCANCODE_RIGHT;e.key.key=SDLK_RIGHT;e.key.down=s->tick==120;check(SDL_PushEvent(&e),"smoke key");fprintf(stderr,"modern input smoke: RIGHT %s at tick %u\n",s->tick==120?"down":"up",s->tick);}
  if(smoke&&window&&(s->tick==200||s->tick==240||s->tick==280)){
   if(s->tick==200)check(SDL_SetWindowSize(window,1280,720),"smoke resize");
   if(s->tick==240)check(SDL_SetWindowFullscreen(window,true),"smoke fullscreen");
   if(s->tick==280){check(SDL_SetWindowFullscreen(window,false),"smoke windowed");check(SDL_SetWindowSize(window,960,720),"smoke restore size");}
   fprintf(stderr,"modern window smoke: tick=%u fullscreen=%d\n",s->tick,(SDL_GetWindowFlags(window)&SDL_WINDOW_FULLSCREEN)!=0);
  }
  if(!window)check(modern_draw(),"offscreen modern draw");
 }catch(const std::exception &e){fprintf(stderr,"modern scene failure: %s\n",e.what());std::exit(2);}
}
}
extern "C" int modern_option(int argc,char **argv,int *index){
 const char *arg=argv[*index];
 if(!strcmp(arg,"--renderer")&&*index+1<argc){const char *name=argv[++*index];if(!strcmp(name,"modern"))enabled=true;else if(!strcmp(name,"classic"))enabled=false;else return -1;return 1;}
 if(!strcmp(arg,"--modern-aspect")&&*index+1<argc){const char *name=argv[++*index];if(!strcmp(name,"16:9"))wide=true;else if(!strcmp(name,"4:3"))wide=false;else return -1;return 1;}
 if(!strcmp(arg,"--modern-size")&&*index+1<argc){char rest;size_set=true;return sscanf(argv[++*index],"%ux%u%c",&width,&height,&rest)==2&&width>=320&&height>=240&&width<=8192&&height<=8192?1:-1;}
 if(!strcmp(arg,"--modern-capture")&&*index+1<argc){capture_directory=argv[++*index];return 1;}
 if(!strcmp(arg,"--modern-capture-sequence")){capture_sequence=true;return 1;}
 if(!strcmp(arg,"--modern-capture-ticks")&&*index+1<argc){
  std::vector<unsigned> ticks;const char *p=argv[++*index];
  while(*p){if(*p<'0'||*p>'9')return -1;char *end=nullptr;unsigned long long n=strtoull(p,&end,10);if(end==p||n>0xffffffffull||(*end&&*end!=','))return -1;ticks.push_back(unsigned(n));if(!*end)break;p=end+1;if(!*p)return -1;}
  if(ticks.empty())return -1;capture_ticks=std::move(ticks);return 1;
 }
 if(!strcmp(arg,"--modern-motion")&&*index+1<argc){motion_directory=argv[++*index];return 1;}
 if(!strcmp(arg,"--modern-input-smoke")){smoke=true;return 1;}return 0;
}
extern "C" bool modern_enabled(void){return enabled;}
extern "C" bool modern_motion_capture(void){return enabled&&!motion_directory.empty();}
extern "C" void modern_engine(unsigned e){engine=e;}
extern "C" void modern_install(void){if(enabled)scene_set_consumer(receive,nullptr);}
extern "C" bool modern_open(SDL_Window *w){try{
 window=w;device=SDL_CreateGPUDevice(SDL_GPU_SHADERFORMAT_DXBC,false,"direct3d12");check(device,"SDL GPU D3D12");
 if(window){if(size_set)check(SDL_SetWindowSize(window,width,height),"initial window size");check(SDL_ClaimWindowForGPUDevice(device,window),"GPU window");check(SDL_SetGPUSwapchainParameters(device,window,SDL_GPU_SWAPCHAINCOMPOSITION_SDR,SDL_GPU_PRESENTMODE_VSYNC),"swapchain");}
 HMODULE compiler=LoadLibraryExW(L"d3dcompiler_47.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);check(compiler,"system HLSL compiler");auto fn=(pD3DCompile)GetProcAddress(compiler,"D3DCompile");check(fn,"D3DCompile");
 try{vs=compile(fn,hlsl,"VSMain","vs_5_1",SDL_GPU_SHADERSTAGE_VERTEX,false);ps=compile(fn,hlsl,"PSMain","ps_5_1",SDL_GPU_SHADERSTAGE_FRAGMENT,false);
 resolve_vs=compile(fn,resolve_hlsl,"VSMain","vs_5_1",SDL_GPU_SHADERSTAGE_VERTEX,true);resolve_ps=compile(fn,resolve_hlsl,"PSMain","ps_5_1",SDL_GPU_SHADERSTAGE_FRAGMENT,true);}catch(...){FreeLibrary(compiler);throw;}FreeLibrary(compiler);
 SDL_GPUVertexBufferDescription bd{0,sizeof(modern::Vertex),SDL_GPU_VERTEXINPUTRATE_VERTEX,0};SDL_GPUVertexAttribute attrs[]={{0,0,SDL_GPU_VERTEXELEMENTFORMAT_FLOAT3,0},{1,0,SDL_GPU_VERTEXELEMENTFORMAT_FLOAT2,12},{2,0,SDL_GPU_VERTEXELEMENTFORMAT_FLOAT4,20},{3,0,SDL_GPU_VERTEXELEMENTFORMAT_FLOAT4,36},{4,0,SDL_GPU_VERTEXELEMENTFORMAT_FLOAT2,52},{5,0,SDL_GPU_VERTEXELEMENTFORMAT_UINT,60}};
 SDL_GPUColorTargetDescription cd{};cd.format=SDL_GPU_TEXTUREFORMAT_R8_UINT;SDL_GPUGraphicsPipelineCreateInfo p{};p.vertex_shader=vs;p.fragment_shader=ps;p.vertex_input_state={&bd,1,attrs,6};p.primitive_type=SDL_GPU_PRIMITIVETYPE_TRIANGLELIST;
 p.rasterizer_state.fill_mode=SDL_GPU_FILLMODE_FILL;p.rasterizer_state.cull_mode=SDL_GPU_CULLMODE_NONE;p.rasterizer_state.front_face=SDL_GPU_FRONTFACE_CLOCKWISE;p.rasterizer_state.enable_depth_clip=true;p.multisample_state.sample_count=SDL_GPU_SAMPLECOUNT_1;
 p.target_info.color_target_descriptions=&cd;p.target_info.num_color_targets=1;p.target_info.has_depth_stencil_target=true;p.target_info.depth_stencil_format=SDL_GPU_TEXTUREFORMAT_D32_FLOAT;p.depth_stencil_state.compare_op=SDL_GPU_COMPAREOP_LESS_OR_EQUAL;
 for(int i=0;i<4;i++){p.depth_stencil_state.enable_depth_test=i==1||i==2;p.depth_stencil_state.enable_depth_write=i==1;pipelines[i]=SDL_CreateGPUGraphicsPipeline(device,&p);check(pipelines[i],"indexed pipeline");}
 p.depth_stencil_state.enable_depth_test=true;p.depth_stencil_state.enable_depth_write=false;
 order_actor_pipeline=SDL_CreateGPUGraphicsPipeline(device,&p);check(order_actor_pipeline,"native actor composition");
 p.depth_stencil_state.enable_depth_write=true;cd.blend_state.color_write_mask=0;cd.blend_state.enable_color_write_mask=true;
 order_mask_pipeline=SDL_CreateGPUGraphicsPipeline(device,&p);check(order_mask_pipeline,"native terrain composition mask");
 resolve=make_resolve(SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM);if(window)window_resolve=make_resolve(SDL_GetGPUSwapchainTextureFormat(device,window));
 atlas=texture(SDL_GPU_TEXTUREFORMAT_R8_UINT,2048,1024,SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);tables=texture(SDL_GPU_TEXTUREFORMAT_R8_UINT,256,table_rows,SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);palette=texture(SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,256,1,SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);
 SDL_GPUBufferCreateInfo b{SDL_GPU_BUFFERUSAGE_VERTEX,vertex_capacity,0};vertices=SDL_CreateGPUBuffer(device,&b);check(vertices,"vertex buffer");
 SDL_GPUTransferBufferCreateInfo t{SDL_GPU_TRANSFERBUFFERUSAGE_UPLOAD,palette_offset+1024,0};upload=SDL_CreateGPUTransferBuffer(device,&t);check(upload,"upload buffer");resize(width,height);
 const SDL_DisplayMode *display=window?SDL_GetCurrentDisplayMode(SDL_GetDisplayForWindow(window)):nullptr;
 fprintf(stderr,"modern: device=%s display_hz=%.3f vsync=1\n",SDL_GetStringProperty(SDL_GetGPUDeviceProperties(device),SDL_PROP_GPU_DEVICE_NAME_STRING,"unknown"),display?display->refresh_rate:0.f);
 fprintf(stderr,"modern: SDL GPU %s, %ux%u, %s; Alt+Enter fullscreen\n",SDL_GetGPUDeviceDriver(device),width,height,wide?"16:9 private widening":"4:3 pillarbox");return true;
 }catch(const std::exception&e){SDL_SetError("modern: %s",e.what());return false;}}
extern "C" bool modern_indexed(const unsigned char *i,const unsigned char *p){memcpy(fallback.data(),i,fallback.size());memcpy(fallback_palette.data(),p,768);have_fallback=true;return true;}
extern "C" bool modern_draw(void){try{
 Uint64 profile_start=SDL_GetTicksNS(),profile_composed=0,profile_acquired=0,profile_uploaded=0;
 if(!device)return true;bool have_scene=current&&assets&&current->engine==engine&&(engine==3||engine==1);bool scene=have_scene;
 if(scene&&(!cached_frame||cached_tick!=current->tick||cached_epoch!=current->epoch)){
  uint64_t compose_start=scene_time_now();
  cached_frame=std::make_unique<modern::Frame>(modern::compose(assets,current,wide));cached_tick=current->tick;cached_epoch=current->epoch;
  filter_materials(*cached_frame,current);scene_time_add(SCENE_TIME_COMPOSE,compose_start);
  // Probe coverage accounting: one line per composed snapshot with per-family
  // accepted/refused quads, read by port/scene/coverage.py. No draw decision.
  {static const char *coverage=getenv("HERCULES_SCENE_COVERAGE");if(coverage&&*coverage){FILE *out=fopen(coverage,"a");if(out){
   fprintf(out,"{\"source\":\"modern\",\"tick\":%u,\"epoch\":%u,\"engine\":%u,\"families\":{",current->tick,current->epoch,current->engine);
   for(unsigned i=0;i<modern::FAMILY_COUNT;i++)fprintf(out,"%s\"%s\":[%u,%u]",i?",":"",modern::family_names[i],cached_frame->family_accepted[i],cached_frame->family_refused[i]);
   fputs("},\"blended\":{",out);
   for(unsigned i=0;i<modern::FAMILY_COUNT;i++)fprintf(out,"%s\"%s\":%u",i?",":"",modern::family_names[i],cached_frame->family_blended[i]);
   // ENG1 terrain faces: native NCLIP side, in/out of the 320x240 view,
   // material refusal; "cull" counts faces of natively near-rejected cells.
   {const auto &tf=cached_frame->terrain_faces;std::vector<uint32_t> refused=cached_frame->refused_first;std::sort(refused.begin(),refused.end());
    uint32_t n[9]{};static const char *const names[9]={"emitted","back","out","in","in_semi","refused_in","refused_in_semi","near_in","cull"};n[8]=cached_frame->terrain_native_culled;
    for(auto &t:tf){bool ref=std::binary_search(refused.begin(),refused.end(),t.first),semi=t.flags&modern::TERRAIN_SEMI;n[0]++;
     if(!(t.flags&modern::TERRAIN_FRONT)){n[1]++;continue;}if(!(t.flags&modern::TERRAIN_IN_VIEW)){n[2]++;continue;}
     if(ref){n[5]++;n[6]+=semi;continue;}
     n[3]++;n[4]+=semi;n[7]+=(t.flags&modern::TERRAIN_NEAR)!=0;}
    fputs("},\"terrain\":{",out);for(int i=0;i<9;i++)fprintf(out,"%s\"%s\":%u",i?",":"",names[i],n[i]);
    static const char *faces=getenv("HERCULES_SCENE_TERRAIN_FACES");
    if(faces&&*faces){fputs(",\"faces\":[",out);int k=0;
     for(auto &t:tf){
      fprintf(out,"%s[%d,%d,%u,%u,%u,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%d,%d,%d,%d,%d,%d,%d]",k++?",":"",t.row,t.column,t.layer,t.face,
       t.flags|(std::binary_search(refused.begin(),refused.end(),t.first)?128:0),t.continuous_front,t.x[0],t.y[0],t.x[1],t.y[1],t.x[2],t.y[2],t.x[3],t.y[3],
       t.nx[0],t.ny[0],t.nx[1],t.ny[1],t.nx[2],t.ny[2],t.nx[3],t.ny[3],t.bucket);}
     fputs("]",out);}}
   // HERCULES_SCENE_PACKET_DUMP=T1,T2 (or all): accepted 2D/sprite batches
   // as 320x240-space vertices plus UV, pad and native sample set (seam1).
   {static const char *dump=getenv("HERCULES_SCENE_PACKET_DUMP");bool on=dump&&*dump&&!strcmp(dump,"all");
    for(const char *p=dump;p&&*p&&!on;){char *end=nullptr;unsigned long t=strtoul(p,&end,10);if(end==p)break;on=t==current->tick;if(*end!=',')break;p=end+1;}
    if(on){fputs(",\"batch_dump\":[",out);int k=0;auto &fr=*cached_frame;
     for(auto &b:fr.batches){if(b.family<modern::FAMILY_SPRITE_NOTICE)continue;
      for(uint32_t q=0;q+6<=b.count;q+=6){auto &v0=fr.vertices[b.first+q];
       fprintf(out,"%s[%u,%.0f,%.0f,%.0f,%.0f,%.0f,%d,%d,%d,%d,%.0f",k++?",":"",b.family,v0.pad,v0.page,v0.sample_u,v0.sample_v,v0.semi,b.clip[0],b.clip[1],b.clip[2],b.clip[3],v0.mode);fprintf(out,",%llu",(unsigned long long)b.native_sequence);
       for(int i=0;i<6;i++){auto &v=fr.vertices[b.first+q+i];float x=v.p.x,y=v.p.y;
        float z=v.p.z;if(v.mode<.5f){auto n=modern::native_screen(fr,v.p);if(n.z>0){x=n.x;y=n.y;}z=n.z;}
        fprintf(out,",%.5f,%.5f,%.5f,%.5f,%.5f",x,y,v.u,v.v,z);}
       fputs("]",out);}}
     fputs("]",out);}}
   fprintf(out,"},\"object_unknown_faces\":%u,\"object_unknown_owners\":%u,\"object_cache_resyncs\":%u,\"object_gated_faces\":%u,\"hud_empty\":%u,\"hud_empty_blended\":%u,\"host_oversize\":%u,\"near_rejected_cells\":%u,\"object_nclip\":%u,\"object_clamped\":%u,\"object_continuous\":%u,\"terrain_nclip\":%u,\"terrain_clamped\":%u,\"object_radius_culled\":%u,\"object_depth_culled\":%u}\n",cached_frame->object_unknown_faces,cached_frame->object_unknown_owners,cached_frame->object_cache_resyncs,cached_frame->object_gated_faces,cached_frame->hud_empty,cached_frame->hud_empty_blended,cached_frame->host_oversize,cached_frame->near_rejected_cells,cached_frame->object_nclip,cached_frame->object_clamped,cached_frame->object_continuous,cached_frame->terrain_nclip,cached_frame->terrain_clamped,cached_frame->object_radius_culled,cached_frame->object_depth_culled);fclose(out);}}}
 }
 modern::Frame empty;auto &f=scene?*cached_frame:empty;if(!scene&&!have_fallback)return true;
 profile_composed=SDL_GetTicksNS();uint64_t frame_start=scene_time_now(),stage_start=frame_start;
 SDL_GPUCommandBuffer *cmd=SDL_AcquireGPUCommandBuffer(device);check(cmd,"command buffer");SDL_GPUTexture *swap=nullptr;Uint32 ww=width,wh=height;
 if(window){check(SDL_WaitAndAcquireGPUSwapchainTexture(cmd,window,&swap,&ww,&wh),"swapchain acquire");if(!swap){SDL_SubmitGPUCommandBuffer(cmd);return true;}}
 profile_acquired=SDL_GetTicksNS();scene_time_add(SCENE_TIME_ACQUIRE,stage_start);stage_start=scene_time_now();
 resize(ww,wh); // Resources are recreated only on actual window size changes.
 unsigned vb=(unsigned)f.vertices.size()*sizeof(modern::Vertex);check(vb<=vertex_capacity,"vertex capacity");
 SDL_GPUCopyPass *copy=nullptr;SDL_GPUTextureTransferInfo ti{};SDL_GPUTextureRegion tr{};
 // GPU vertices/atlas/tables already hold this completed snapshot's frame:
 // display frames between ticks re-render them without re-staging.
 static uint64_t staged_snapshot=0;
 if(!scene||staged_snapshot!=received){staged_snapshot=scene?received:0;
 auto bytes=(unsigned char*)SDL_MapGPUTransferBuffer(device,upload,true);check(bytes,"upload map");if(vb)memcpy(bytes,f.vertices.data(),vb);memset(bytes+atlas_offset,0,atlas_bytes);
 const unsigned char *rgb=fallback_palette.data();
 if(scene){unsigned n;auto vram=section<unsigned char>(current,SCENE_VRAM,&n);check(n>=18*65536,"VRAM snapshot");
  for(int pg=0;pg<18;pg++)if(f.used_pages[pg])for(int y=0;y<256;y++)for(int x=0;x<256;x++){unsigned at=pg*65536+y*256+x;if(f.known_bytes[at])bytes[atlas_offset+((pg/8)*256+y)*2048+(pg%8)*256+x]=vram[at];}
  auto remap=section<unsigned char>(current,SCENE_CLUT_REMAP,&n);check(n==31*256,"CLUT snapshot");memcpy(bytes+table_offset+256,remap,n);
  auto shade=section<unsigned char>(current,SCENE_SHADE_LUT,&n);check(n==65536,"shade snapshot");memcpy(bytes+table_offset+32*256,shade,n);
  auto blend=section<unsigned char>(current,SCENE_BLEND_LUTS,&n);check(n==4*65536,"blend snapshot");memcpy(bytes+table_offset+288*256,blend,n);
  rgb=section<unsigned char>(current,SCENE_PALETTE_RGB,&n);check(n==768,"palette snapshot");
 }else{for(int y=0;y<240;y++)memcpy(bytes+atlas_offset+y*2048,fallback.data()+y*320,256);}
 for(int i=0;i<256;i++){bytes[table_offset+i]=(unsigned char)i;memcpy(bytes+palette_offset+i*4,rgb+i*3,3);bytes[palette_offset+i*4+3]=255;}
 SDL_UnmapGPUTransferBuffer(device,upload);copy=SDL_BeginGPUCopyPass(cmd);
 if(vb){SDL_GPUTransferBufferLocation l{upload,0};SDL_GPUBufferRegion r{vertices,0,vb};SDL_UploadToGPUBuffer(copy,&l,&r,true);}
 ti={upload,atlas_offset,2048,1024};tr={atlas,0,0,0,0,0,2048,1024,1};SDL_UploadToGPUTexture(copy,&ti,&tr,true);
 ti={upload,table_offset,256,table_rows};tr={tables,0,0,0,0,0,256,table_rows,1};SDL_UploadToGPUTexture(copy,&ti,&tr,true);ti={upload,palette_offset,256,1};tr={palette,0,0,0,0,0,256,1,1};SDL_UploadToGPUTexture(copy,&ti,&tr,true);SDL_EndGPUCopyPass(copy);
 }
 profile_uploaded=SDL_GetTicksNS();scene_time_add(SCENE_TIME_PREPARE,stage_start);stage_start=scene_time_now();
 if(!scene){
  // Unsupported-engine fallback is the completed classic image. It is never
  // overlaid on a modern scene and consumes no packets.
  auto p=(unsigned char*)SDL_MapGPUTransferBuffer(device,upload,true);check(p,"fallback map");for(int y=0;y<240;y++)memcpy(p+y*320,fallback.data()+y*320,320);SDL_UnmapGPUTransferBuffer(device,upload);
  // Canvas resolution remains native; use a native-size nearest CPU expansion
  // solely for unsupported engines. Supported scenes execute GPU projection.
  std::vector<unsigned char> expanded(target_width*target_height);unsigned cw=target_width,ch=target_height;
  cw=std::min(cw,ch*4/3);ch=std::min(ch,cw*3/4);unsigned ox=(target_width-cw)/2,oy=(target_height-ch)/2;
  for(unsigned y=0;y<ch;y++)for(unsigned x=0;x<cw;x++)expanded[(y+oy)*target_width+x+ox]=fallback[(y*240/ch)*320+x*320/cw];
  SDL_GPUTransferBufferCreateInfo fi{SDL_GPU_TRANSFERBUFFERUSAGE_UPLOAD,(Uint32)expanded.size(),0};auto fb=SDL_CreateGPUTransferBuffer(device,&fi);check(fb,"fallback upload");p=(unsigned char*)SDL_MapGPUTransferBuffer(device,fb,false);memcpy(p,expanded.data(),expanded.size());SDL_UnmapGPUTransferBuffer(device,fb);copy=SDL_BeginGPUCopyPass(cmd);ti={fb,0,target_width,target_height};tr={canvas,0,0,0,0,0,target_width,target_height,1};SDL_UploadToGPUTexture(copy,&ti,&tr,true);SDL_EndGPUCopyPass(copy);SDL_ReleaseGPUTransferBuffer(device,fb);
 }else{
  Uniform u{{f.camera.view[0]/4096.f,float(f.camera.view[1]),f.camera.view[2]/4096.f,float(f.camera.height)},
   {float(sin(f.camera.view[4]*6.283185307179586/4096)),float(cos(f.camera.view[4]*6.283185307179586/4096)),4,32768},
   {float(f.camera.center_x),float(f.camera.center_y),float(f.camera.focal),f.camera_space?2.f:1.f},{float(target_width),float(target_height),0,0}};
  bool interpolated=false;display_alpha=1;
  // TEMPORARY conservative camera continuity policy. Epoch observations cover
  // known cuts; bounded deltas additionally reject teleports. This is not a
  // universal cut proof. Sampled actor identities always snap (scene.md).
  if(!f.camera_space&&window&&previous&&previous->epoch==current->epoch&&previous->tick+1==current->tick){
   unsigned n=0;auto continuity=section<SceneEpoch>(current,SCENE_EPOCH,&n);auto old=section<SceneEffectiveCamera>(previous,SCENE_EFFECTIVE_CAMERA);
   if(n&&continuity->continuity&&old&&(old->flags&3)==3&&old->active_layer==f.camera.active_layer&&old->focal==f.camera.focal&&old->center_x==f.camera.center_x&&old->center_y==f.camera.center_y){
    float da=float((f.camera.view[4]-old->view[4]+2048)&4095)-2048;
    if(std::abs(f.camera.view[0]/4096.f-old->view[0]/4096.f)<128&&std::abs(f.camera.view[2]/4096.f-old->view[2]/4096.f)<128&&std::abs(f.camera.view[1]-old->view[1])<128&&std::abs(da)<256){
     float t=std::clamp(float(SDL_GetTicksNS()-snapshot_time)/33000000.f,0.f,1.f);display_alpha=t;
     u.camera[0]=(old->view[0]+(double(f.camera.view[0])-old->view[0])*t)/4096.f;u.camera[1]=old->view[1]+(f.camera.view[1]-old->view[1])*t;
     u.camera[2]=(old->view[2]+(double(f.camera.view[2])-old->view[2])*t)/4096.f;u.camera[3]=old->height+(f.camera.height-old->height)*t;
     double yaw=(old->view[4]+da*t)*6.283185307179586/4096;u.rotation[0]=float(sin(yaw));u.rotation[1]=float(cos(yaw));interpolated=true;
    }
   }
  }
  if(interpolated)camera_interpolations++;else camera_snaps++;
  std::copy(u.camera,u.camera+4,display_camera.begin());std::copy(u.rotation,u.rotation+2,display_yaw.begin());
  SDL_GPUViewport viewport{0,0,float(target_width),float(target_height),0,1};
  if(!wide){viewport.w=std::min(viewport.w,viewport.h*4/3);viewport.h=std::min(viewport.h,viewport.w*3/4);viewport.x=(target_width-viewport.w)/2;viewport.y=(target_height-viewport.h)/2;}
  u.viewport[0]=viewport.w;u.viewport[1]=viewport.h;
  bool first=true,order_ready=false;size_t bi=0;
  do{
   int family=bi<f.batches.size()?f.batches[bi].pass:1;
   if(f.native_composition&&family==2&&!order_ready){
    // Keep geometric terrain Z untouched. A separate alpha-tested mask joins
    // 2DF20's authored OT displacement to 03F60/03BD0's scalar actor order.
    // Equal buckets admit actors: terrain was prepended after actor emission.
    SDL_GPUColorTargetInfo ci{};ci.texture=canvas;ci.load_op=SDL_GPU_LOADOP_LOAD;ci.store_op=SDL_GPU_STOREOP_STORE;
    SDL_GPUDepthStencilTargetInfo di{};di.texture=order_depth;di.clear_depth=1;di.load_op=SDL_GPU_LOADOP_CLEAR;di.store_op=SDL_GPU_STOREOP_STORE;di.stencil_load_op=SDL_GPU_LOADOP_DONT_CARE;di.stencil_store_op=SDL_GPU_STOREOP_DONT_CARE;
    auto pass=SDL_BeginGPURenderPass(cmd,&ci,1,&di);check(pass,"native composition mask");SDL_SetGPUViewport(pass,&viewport);
    u.viewport[2]=1;SDL_PushGPUVertexUniformData(cmd,0,&u,sizeof(u));SDL_GPUBufferBinding bind{vertices,0};SDL_BindGPUVertexBuffers(pass,0,&bind,1);
    SDL_GPUTexture *ts[]={atlas,tables,destination};SDL_BindGPUFragmentStorageTextures(pass,0,ts,3);SDL_BindGPUGraphicsPipeline(pass,order_mask_pipeline);
    for(auto b:f.batches)if(b.pass==1)SDL_DrawGPUPrimitives(pass,b.count,1,b.first,0);
    SDL_EndGPURenderPass(pass);order_ready=true;
   }
   u.viewport[2]=f.native_composition&&family==2?1.f:0.f;
   bool blended=bi<f.batches.size()&&f.batches[bi].blended;
   if(blended){copy=SDL_BeginGPUCopyPass(cmd);SDL_GPUTextureLocation a{canvas,0,0,0,0,0},b{destination,0,0,0,0,0};SDL_CopyGPUTextureToTexture(copy,&a,&b,target_width,target_height,1,false);SDL_EndGPUCopyPass(copy);}
   SDL_GPUColorTargetInfo ci{};ci.texture=canvas;ci.load_op=first&&f.clear_canvas?SDL_GPU_LOADOP_CLEAR:SDL_GPU_LOADOP_LOAD;ci.store_op=SDL_GPU_STOREOP_STORE;ci.clear_color={float(f.clear_index),0,0,0};
   SDL_GPUDepthStencilTargetInfo di{};di.texture=f.native_composition&&family==2?order_depth:depth_texture;di.clear_depth=1;di.load_op=first?SDL_GPU_LOADOP_CLEAR:SDL_GPU_LOADOP_LOAD;di.store_op=SDL_GPU_STOREOP_STORE;di.stencil_load_op=SDL_GPU_LOADOP_DONT_CARE;di.stencil_store_op=SDL_GPU_STOREOP_DONT_CARE;
   auto pass=SDL_BeginGPURenderPass(cmd,&ci,1,&di);check(pass,"indexed pass");SDL_SetGPUViewport(pass,&viewport);SDL_PushGPUVertexUniformData(cmd,0,&u,sizeof(u));SDL_GPUBufferBinding bind{vertices,0};SDL_BindGPUVertexBuffers(pass,0,&bind,1);SDL_GPUTexture *ts[]={atlas,tables,destination};SDL_BindGPUFragmentStorageTextures(pass,0,ts,3);
   while(bi<f.batches.size()){auto b=f.batches[bi];if(b.blended!=blended||(f.native_composition&&b.pass!=family))break;
    SDL_Rect clip{0,0,int(target_width),int(target_height)};
    if(b.clip[0]!=0||b.clip[1]!=0||b.clip[2]!=320||b.clip[3]!=240){
     float scale=viewport.h/240.f,xscale=scale,origin=viewport.x+(viewport.w-320*scale)/2;
     int x0=std::clamp(int(origin+b.clip[0]*xscale),0,int(target_width)),y0=std::clamp(int(viewport.y+b.clip[1]*scale),0,int(target_height));
     int x1=std::clamp(int(origin+(b.clip[0]+b.clip[2])*xscale),x0,int(target_width)),y1=std::clamp(int(viewport.y+(b.clip[1]+b.clip[3])*scale),y0,int(target_height));clip={x0,y0,x1-x0,y1-y0};
    }
    SDL_SetGPUScissor(pass,&clip);SDL_BindGPUGraphicsPipeline(pass,f.native_composition&&b.pass==2?order_actor_pipeline:pipelines[b.pass]);SDL_DrawGPUPrimitives(pass,b.count,1,b.first,0);bi++;if(blended)break;}
   SDL_EndGPURenderPass(pass);first=false;
  }while(bi<f.batches.size());
 }
 int shade=scene?f.final_shade:128;palette_pass(cmd,rgba,resolve,target_width,target_height,shade,!wide||!scene);if(swap)palette_pass(cmd,swap,window_resolve,ww,wh,shade,!wide||!scene);
 unsigned capture_tick=capture_sequence?unsigned(received):(current?current->tick:0);
 bool capture=have_scene&&!capture_directory.empty()&&std::find(capture_ticks.begin(),capture_ticks.end(),capture_tick)!=capture_ticks.end();
 if(capture)fprintf(stderr,"modern capture tick=%u source_tick=%u epoch=%u vertices=%u batches=%u accepted_draws=%u refused_draws=%u focal=%d shade=%d\n",capture_tick,current->tick,current->epoch,(unsigned)f.vertices.size(),(unsigned)f.batches.size(),f.accepted_draws,f.refused_draws,f.camera.focal,shade);
 static unsigned captured_epoch=0,captured_tick=0;if(capture&&captured_epoch==current->epoch&&captured_tick==capture_tick)capture=false;
 bool motion=scene&&window&&!motion_directory.empty()&&current->tick>=90&&current->tick<180&&motion_frames<90&&SDL_GetTicksNS()>=motion_next;
 if(capture||motion){copy=SDL_BeginGPUCopyPass(cmd);tr={rgba,0,0,0,0,0,target_width,target_height,1};ti={download,0,target_width,target_height};SDL_DownloadFromGPUTexture(copy,&tr,&ti);SDL_EndGPUCopyPass(copy);}
 auto fence=SDL_SubmitGPUCommandBufferAndAcquireFence(cmd);check(fence,"GPU submit");
 // Bound resource history and keep completed tick screenshots deterministic.
 check(SDL_WaitForGPUFences(device,true,&fence,1),"GPU fence");SDL_ReleaseGPUFence(device,fence);presented++;if(scene)scene_presented++;else{fallback_presented++;if(engine==1||engine==3)fallback_scene_engine++;else fallback_title++;}
 scene_time_add(SCENE_TIME_SUBMIT,stage_start);scene_time_add(SCENE_TIME_FRAME,frame_start);
 if(capture){auto p=SDL_MapGPUTransferBuffer(device,download,false);check(p,"capture map");auto surface=SDL_CreateSurfaceFrom(target_width,target_height,SDL_PIXELFORMAT_RGBA32,p,target_width*4);check(surface,"capture surface");char name[96];snprintf(name,sizeof(name),"/%stick%u_%ux%u.png",scene?"":"fallback_",capture_tick,target_width,target_height);bool ok=SDL_SavePNG(surface,(capture_directory+name).c_str());SDL_DestroySurface(surface);SDL_UnmapGPUTransferBuffer(device,download);check(ok,"capture PNG");captured_epoch=current->epoch;captured_tick=capture_tick;}
 if(motion){
  uint64_t now=SDL_GetTicksNS();if(!motion_start)motion_start=now;motion_next=now+40000000;
  auto p=SDL_MapGPUTransferBuffer(device,download,false);check(p,"motion map");
  auto view=SDL_CreateSurfaceFrom(target_width,target_height,SDL_PIXELFORMAT_RGBA32,p,target_width*4);
  auto motion_surface=SDL_CreateSurface(640,360,SDL_PIXELFORMAT_RGBA32);check(view&&motion_surface,"motion surfaces");
  check(SDL_BlitSurfaceScaled(view,nullptr,motion_surface,nullptr,SDL_SCALEMODE_NEAREST),"motion scale");char name[80];snprintf(name,sizeof(name),"/motion%03u.png",motion_frames);
  bool ok=SDL_SavePNG(motion_surface,(motion_directory+name).c_str());SDL_DestroySurface(motion_surface);SDL_DestroySurface(view);SDL_UnmapGPUTransferBuffer(device,download);check(ok,"motion PNG");
  FILE *log=fopen((motion_directory+"/motion.jsonl").c_str(),motion_frames?"ab":"wb");check(log!=nullptr,"motion log");
  float focus_x=0,focus_y=0;unsigned na=0,np=0,ne=0;auto actors=section<SceneActor>(current,SCENE_PREMOVE_ACTORS,&na);auto poses=section<SceneActorPose>(current,SCENE_PREMOVE_POSES,&np);auto epoch=section<SceneEpoch>(current,SCENE_EPOCH,&ne);
  if(ne)for(unsigned i=0;i<na&&i<np;i++)if(actors[i].pool==epoch->focus_pool&&actors[i].slot==epoch->focus_slot&&(poses[i].flags&1)){
   auto p=poses[i].world;float x=p[0]-display_camera[0],z=p[2]-display_camera[2],d=display_yaw[0]*x+display_yaw[1]*z+display_camera[3];
   if(d>0){focus_x=f.camera.center_x+f.camera.focal*(display_yaw[1]*x-display_yaw[0]*z)/d;focus_y=f.camera.center_y+f.camera.focal*(p[1]-display_camera[1])/d;}break;
  }
  fprintf(log,"{\"frame\":%u,\"ns\":%llu,\"tick\":%u,\"epoch\":%u,\"alpha\":%.6f,\"camera\":[%.6f,%.6f,%.6f,%.6f],\"focus_xy\":[%.6f,%.6f],\"work_ms\":[%.3f,%.3f,%.3f,%.3f],\"actors_sampled\":%s}\n",motion_frames,(unsigned long long)(now-motion_start),current->tick,current->epoch,display_alpha,display_camera[0],display_camera[1],display_camera[2],display_camera[3],focus_x,focus_y,(profile_composed-profile_start)/1e6,(profile_acquired-profile_composed)/1e6,(profile_uploaded-profile_acquired)/1e6,(now-profile_uploaded)/1e6,current->coverage&SCENE_IDENTITY_SAMPLED?"true":"false");fclose(log);motion_frames++;
 }
 return true;
 }catch(const std::exception&e){SDL_SetError("modern: %s",e.what());return false;}}
extern "C" SDL_Surface *modern_readback(void){if(!device)return nullptr;auto cmd=SDL_AcquireGPUCommandBuffer(device);if(!cmd)return nullptr;auto copy=SDL_BeginGPUCopyPass(cmd);SDL_GPUTextureRegion r{rgba,0,0,0,0,0,target_width,target_height,1};SDL_GPUTextureTransferInfo i{download,0,target_width,target_height};SDL_DownloadFromGPUTexture(copy,&r,&i);SDL_EndGPUCopyPass(copy);auto fence=SDL_SubmitGPUCommandBufferAndAcquireFence(cmd);if(!fence)return nullptr;SDL_WaitForGPUFences(device,true,&fence,1);SDL_ReleaseGPUFence(device,fence);auto p=SDL_MapGPUTransferBuffer(device,download,false);if(!p)return nullptr;auto view=SDL_CreateSurfaceFrom(target_width,target_height,SDL_PIXELFORMAT_RGBA32,p,target_width*4);auto result=SDL_DuplicateSurface(view);SDL_DestroySurface(view);SDL_UnmapGPUTransferBuffer(device,download);return result;}
extern "C" void modern_close(void){
 scene_set_consumer(nullptr,nullptr);scene_free(previous);scene_free(current);scene_free(assets);previous=current=nullptr;assets=nullptr;
 if(!device)return;SDL_WaitForGPUIdle(device);for(auto p:pipelines)if(p)SDL_ReleaseGPUGraphicsPipeline(device,p);if(resolve)SDL_ReleaseGPUGraphicsPipeline(device,resolve);if(window_resolve)SDL_ReleaseGPUGraphicsPipeline(device,window_resolve);
 for(auto p:{order_mask_pipeline,order_actor_pipeline})if(p)SDL_ReleaseGPUGraphicsPipeline(device,p);
 for(auto s:{vs,ps,resolve_vs,resolve_ps})if(s)SDL_ReleaseGPUShader(device,s);for(auto t:{canvas,destination,depth_texture,order_depth,rgba,atlas,tables,palette})if(t)SDL_ReleaseGPUTexture(device,t);
 if(vertices)SDL_ReleaseGPUBuffer(device,vertices);if(upload)SDL_ReleaseGPUTransferBuffer(device,upload);if(download)SDL_ReleaseGPUTransferBuffer(device,download);if(window)SDL_ReleaseWindowFromGPUDevice(device,window);SDL_DestroyGPUDevice(device);device=nullptr;
 fprintf(stderr,"modern: completed snapshots=%llu presentations=%llu scene=%llu fallback=%llu refused=%llu camera_interpolations=%llu snaps=%llu\n",(unsigned long long)received,(unsigned long long)presented,(unsigned long long)scene_presented,(unsigned long long)fallback_presented,(unsigned long long)material_refusals,(unsigned long long)camera_interpolations,(unsigned long long)camera_snaps);
 /* TITLE has no scene reader: its indexed presenter is the counted fallback. */
 fprintf(stderr,"modern: fallback title=%llu scene_engine=%llu\n",(unsigned long long)fallback_title,(unsigned long long)fallback_scene_engine);
 scene_time_report();
}
