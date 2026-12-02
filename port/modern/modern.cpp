/* Optional live SDL3 GPU backend. All game content enters through SceneSnapshot.
 * This file owns GPU/window presentation only, never simulation/asset state. */
#include "modern.h"
#include "scene_mesh.hpp"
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
std::string capture_directory;
SceneAssets *assets=nullptr;SceneSnapshot *current=nullptr,*previous=nullptr;
Uint64 snapshot_time=0;uint64_t received=0,presented=0,scene_presented=0,fallback_presented=0,material_refusals=0;
uint64_t camera_interpolations=0,camera_snaps=0;
std::unique_ptr<modern::Frame> cached_frame;unsigned cached_tick=~0u,cached_epoch=~0u;
SDL_Window *window=nullptr;SDL_GPUDevice *device=nullptr;
SDL_GPUTexture *canvas=nullptr,*destination=nullptr,*depth_texture=nullptr,*rgba=nullptr,*atlas=nullptr,*tables=nullptr,*palette=nullptr;
SDL_GPUBuffer *vertices=nullptr;SDL_GPUTransferBuffer *upload=nullptr,*download=nullptr;
SDL_GPUShader *vs=nullptr,*ps=nullptr,*resolve_vs=nullptr,*resolve_ps=nullptr;
SDL_GPUGraphicsPipeline *pipelines[4]{},*resolve=nullptr,*window_resolve=nullptr;
unsigned target_width=0,target_height=0;constexpr unsigned vertex_capacity=8*1024*1024;
constexpr unsigned atlas_bytes=2048*1024,table_rows=32+256+1024,table_bytes=256*table_rows;
constexpr unsigned atlas_offset=vertex_capacity,table_offset=atlas_offset+atlas_bytes,palette_offset=table_offset+table_bytes;
std::array<unsigned char,320*240> fallback{};std::array<unsigned char,768> fallback_palette{};bool have_fallback=false;
struct Uniform {float camera[4],rotation[4],projection[4],viewport[4];};
const char *hlsl=R"(
cbuffer Camera:register(b0,space1){float4 camera;float4 rotation;float4 projection;float4 viewport;};
struct I{float3 p:TEXCOORD0;float2 uv:TEXCOORD1;float4 mat:TEXCOORD2;float4 color:TEXCOORD3;};
struct O{float4 p:SV_Position;float2 uv:TEXCOORD0;nointerpolation float4 mat:TEXCOORD1;nointerpolation float4 color:TEXCOORD2;};
O VSMain(I v){O o;if(v.mat.z<.5){float3 d=v.p-camera.xyz;
 float3 q=2*float3(rotation.y*d.x-rotation.x*d.z,d.y,rotation.x*d.x+rotation.y*d.z+camera.w);
 float a=rotation.w/(rotation.w-rotation.z);
 o.p=float4(2*projection.z*viewport.y/(240*viewport.x)*q.x+2*(projection.x-160)*viewport.y/(240*viewport.x)*q.z,
 (1-2*projection.y/240)*q.z-2*projection.z/240*q.y,a*q.z-a*rotation.z,q.z);o.p.z-=v.color.z*a*rotation.z/max(q.z,rotation.z);
 }else{float x=v.p.x*viewport.y/240;
 if(v.mat.z>1.5&&v.mat.z<2.5)x=viewport.x-(320-v.p.x)*viewport.y/240;
 if(v.mat.z>2.5)x=viewport.x/2+(v.p.x-160)*viewport.y/240;
 o.p=float4(x*2/viewport.x-1,1-v.p.y/120,0,1);}
 o.uv=v.uv;o.mat=v.mat;o.color=v.color;return o;}
Texture2D<uint> indices:register(t0,space2);Texture2D<uint> lookup:register(t1,space2);Texture2D<uint> dst:register(t2,space2);
uint PSMain(O i,bool front:SV_IsFrontFace):SV_Target0{
 if(i.color.w>.5&&i.color.w<1.5&&!front)discard;
 if(i.color.w>1.5&&front)discard;
 int pg=(int)i.mat.x;int2 uv=(int2)floor(i.uv+.5)&255;
 uint t=indices.Load(int3(int2((pg%8)*256,(pg/8)*256)+uv,0));if(t==0)discard;
 t=lookup.Load(int3(t,(int)i.mat.y,0));
 if((int)i.mat.w!=128)t=lookup.Load(int3(t,32+clamp((int)i.mat.w,0,255),0));
 if(i.color.y>.5){uint d=dst.Load(int3((int2)i.p.xy,0));t=lookup.Load(int3(d,288+(int)i.color.x*256+t,0));}return t;}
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
bool material_ready(const modern::Frame &f,const SceneSnapshot *s){
 unsigned count=0;auto records=section<SceneTextureValidity>(s,SCENE_TEXTURE_VALIDITY,&count);
 bool ready=true;static uint64_t reported=0;static unsigned reports=0;
 auto require=[&](unsigned kind,unsigned id,const SceneMaterial &m){
  const SceneTextureValidity *r=nullptr;for(unsigned i=0;i<count;i++)if(records[i].kind==kind&&records[i].id==id){r=records+i;break;}
  bool span=r&&r->total&&r->total==r->bytes[0]+r->bytes[1]&&
   uint64_t(r->offset[0])+r->bytes[0]<=18*65536&&uint64_t(r->offset[1])+r->bytes[1]<=18*65536;
  if(kind==1)span=span&&r->offset[0]==id*65536&&r->bytes[0]==65536;
  else span=span&&r->total==512;
  if(span&&r->generation==s->epoch&&r->state==SCENE_INITIALISED&&r->covered==r->total&&r->first_unknown==UINT32_MAX)return;
  ready=false;unsigned bit=kind==1?id:18+id;
  if(bit<64&&!(reported&(UINT64_C(1)<<bit))&&reports<8){reported|=UINT64_C(1)<<bit;reports++;
   fprintf(stderr,"modern refused material: tick=%u epoch=%u tpage=%04x clut=%04x kind=%u id=%u state=%u first_unknown=%u; presenting completed classic image\n",s->tick,s->epoch,m.tpage,m.clut,kind,id,r?r->state:SCENE_UNKNOWN,r?r->first_unknown:0);
  }
 };
 for(auto m:f.materials){unsigned pg=(m.tpage&0x180)==0x180?16:(m.tpage&31)>>1;require(1,pg,m);
  int row=(m.clut>>6)-224;if((m.clut&63)==0x30&&row>=0&&row<32)require(2,(unsigned)row,m);
  if(!ready)return false;
 }
 return ready;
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
 for(auto t:{canvas,destination,depth_texture,rgba})if(t)SDL_ReleaseGPUTexture(device,t);
 if(download)SDL_ReleaseGPUTransferBuffer(device,download);
 canvas=texture(SDL_GPU_TEXTUREFORMAT_R8_UINT,w,h,SDL_GPU_TEXTUREUSAGE_COLOR_TARGET|SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);
 destination=texture(SDL_GPU_TEXTUREFORMAT_R8_UINT,w,h,SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);
 depth_texture=texture(SDL_GPU_TEXTUREFORMAT_D32_FLOAT,w,h,SDL_GPU_TEXTUREUSAGE_DEPTH_STENCIL_TARGET);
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
  scene_free(previous);previous=current;current=scene_copy(s);check(assets&&current,"scene copy");snapshot_time=SDL_GetTicksNS();received++;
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
 if(!strcmp(arg,"--modern-input-smoke")){smoke=true;return 1;}return 0;
}
extern "C" bool modern_enabled(void){return enabled;}
extern "C" void modern_engine(unsigned e){engine=e;}
extern "C" void modern_install(void){if(enabled)scene_set_consumer(receive,nullptr);}
extern "C" bool modern_open(SDL_Window *w){try{
 window=w;device=SDL_CreateGPUDevice(SDL_GPU_SHADERFORMAT_DXBC,false,"direct3d12");check(device,"SDL GPU D3D12");
 if(window){if(size_set)check(SDL_SetWindowSize(window,width,height),"initial window size");check(SDL_ClaimWindowForGPUDevice(device,window),"GPU window");check(SDL_SetGPUSwapchainParameters(device,window,SDL_GPU_SWAPCHAINCOMPOSITION_SDR,SDL_GPU_PRESENTMODE_VSYNC),"swapchain");}
 HMODULE compiler=LoadLibraryExW(L"d3dcompiler_47.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);check(compiler,"system HLSL compiler");auto fn=(pD3DCompile)GetProcAddress(compiler,"D3DCompile");check(fn,"D3DCompile");
 try{vs=compile(fn,hlsl,"VSMain","vs_5_1",SDL_GPU_SHADERSTAGE_VERTEX,false);ps=compile(fn,hlsl,"PSMain","ps_5_1",SDL_GPU_SHADERSTAGE_FRAGMENT,false);
 resolve_vs=compile(fn,resolve_hlsl,"VSMain","vs_5_1",SDL_GPU_SHADERSTAGE_VERTEX,true);resolve_ps=compile(fn,resolve_hlsl,"PSMain","ps_5_1",SDL_GPU_SHADERSTAGE_FRAGMENT,true);}catch(...){FreeLibrary(compiler);throw;}FreeLibrary(compiler);
 SDL_GPUVertexBufferDescription bd{0,52,SDL_GPU_VERTEXINPUTRATE_VERTEX,0};SDL_GPUVertexAttribute attrs[]={{0,0,SDL_GPU_VERTEXELEMENTFORMAT_FLOAT3,0},{1,0,SDL_GPU_VERTEXELEMENTFORMAT_FLOAT2,12},{2,0,SDL_GPU_VERTEXELEMENTFORMAT_FLOAT4,20},{3,0,SDL_GPU_VERTEXELEMENTFORMAT_FLOAT4,36}};
 SDL_GPUColorTargetDescription cd{};cd.format=SDL_GPU_TEXTUREFORMAT_R8_UINT;SDL_GPUGraphicsPipelineCreateInfo p{};p.vertex_shader=vs;p.fragment_shader=ps;p.vertex_input_state={&bd,1,attrs,4};p.primitive_type=SDL_GPU_PRIMITIVETYPE_TRIANGLELIST;
 p.rasterizer_state.fill_mode=SDL_GPU_FILLMODE_FILL;p.rasterizer_state.cull_mode=SDL_GPU_CULLMODE_NONE;p.rasterizer_state.front_face=SDL_GPU_FRONTFACE_CLOCKWISE;p.rasterizer_state.enable_depth_clip=true;p.multisample_state.sample_count=SDL_GPU_SAMPLECOUNT_1;
 p.target_info.color_target_descriptions=&cd;p.target_info.num_color_targets=1;p.target_info.has_depth_stencil_target=true;p.target_info.depth_stencil_format=SDL_GPU_TEXTUREFORMAT_D32_FLOAT;p.depth_stencil_state.compare_op=SDL_GPU_COMPAREOP_LESS_OR_EQUAL;
 for(int i=0;i<4;i++){p.depth_stencil_state.enable_depth_test=i==1||i==2;p.depth_stencil_state.enable_depth_write=i==1;pipelines[i]=SDL_CreateGPUGraphicsPipeline(device,&p);check(pipelines[i],"indexed pipeline");}
 resolve=make_resolve(SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM);if(window)window_resolve=make_resolve(SDL_GetGPUSwapchainTextureFormat(device,window));
 atlas=texture(SDL_GPU_TEXTUREFORMAT_R8_UINT,2048,1024,SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);tables=texture(SDL_GPU_TEXTUREFORMAT_R8_UINT,256,table_rows,SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);palette=texture(SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,256,1,SDL_GPU_TEXTUREUSAGE_GRAPHICS_STORAGE_READ);
 SDL_GPUBufferCreateInfo b{SDL_GPU_BUFFERUSAGE_VERTEX,vertex_capacity,0};vertices=SDL_CreateGPUBuffer(device,&b);check(vertices,"vertex buffer");
 SDL_GPUTransferBufferCreateInfo t{SDL_GPU_TRANSFERBUFFERUSAGE_UPLOAD,palette_offset+1024,0};upload=SDL_CreateGPUTransferBuffer(device,&t);check(upload,"upload buffer");resize(width,height);
 fprintf(stderr,"modern: SDL GPU %s, %ux%u, %s; Alt+Enter fullscreen\n",SDL_GetGPUDeviceDriver(device),width,height,wide?"16:9 private widening":"4:3 pillarbox");return true;
 }catch(const std::exception&e){SDL_SetError("modern: %s",e.what());return false;}}
extern "C" bool modern_indexed(const unsigned char *i,const unsigned char *p){memcpy(fallback.data(),i,fallback.size());memcpy(fallback_palette.data(),p,768);have_fallback=true;return true;}
extern "C" bool modern_draw(void){try{
 if(!device)return true;bool have_scene=current&&assets&&engine==3;bool scene=have_scene;
 if(scene&&(!cached_frame||cached_tick!=current->tick||cached_epoch!=current->epoch)){
  cached_frame=std::make_unique<modern::Frame>(modern::compose(assets,current,wide));cached_tick=current->tick;cached_epoch=current->epoch;
 }
 if(scene&&!material_ready(*cached_frame,current)){scene=false;material_refusals++;}
 modern::Frame empty;auto &f=scene?*cached_frame:empty;if(!scene&&!have_fallback)return true;
 SDL_GPUCommandBuffer *cmd=SDL_AcquireGPUCommandBuffer(device);check(cmd,"command buffer");SDL_GPUTexture *swap=nullptr;Uint32 ww=width,wh=height;
 if(window){check(SDL_WaitAndAcquireGPUSwapchainTexture(cmd,window,&swap,&ww,&wh),"swapchain acquire");if(!swap){SDL_SubmitGPUCommandBuffer(cmd);return true;}}
 resize(ww,wh); // Resources are recreated only on actual window size changes.
 unsigned vb=(unsigned)f.vertices.size()*sizeof(modern::Vertex);check(vb<=vertex_capacity,"vertex capacity");
 auto bytes=(unsigned char*)SDL_MapGPUTransferBuffer(device,upload,true);check(bytes,"upload map");if(vb)memcpy(bytes,f.vertices.data(),vb);memset(bytes+atlas_offset,0,atlas_bytes);
 const unsigned char *rgb=fallback_palette.data();
 if(scene){unsigned n;auto vram=section<unsigned char>(current,SCENE_VRAM,&n);check(n>=18*65536,"VRAM snapshot");bool used[18]{};
  for(auto m:f.materials)used[(m.tpage&0x180)==0x180?16:(m.tpage&31)>>1]=true;
  for(int pg=0;pg<18;pg++)if(used[pg])for(int y=0;y<256;y++)memcpy(bytes+atlas_offset+((pg/8)*256+y)*2048+(pg%8)*256,vram+pg*65536+y*256,256);
  auto remap=section<unsigned char>(current,SCENE_CLUT_REMAP,&n);check(n==31*256,"CLUT snapshot");memcpy(bytes+table_offset+256,remap,n);
  auto shade=section<unsigned char>(current,SCENE_SHADE_LUT,&n);check(n==65536,"shade snapshot");memcpy(bytes+table_offset+32*256,shade,n);
  auto blend=section<unsigned char>(current,SCENE_BLEND_LUTS,&n);check(n==4*65536,"blend snapshot");memcpy(bytes+table_offset+288*256,blend,n);
  rgb=section<unsigned char>(current,SCENE_PALETTE_RGB,&n);check(n==768,"palette snapshot");
 }else{for(int y=0;y<240;y++)memcpy(bytes+atlas_offset+y*2048,fallback.data()+y*320,256);}
 for(int i=0;i<256;i++){bytes[table_offset+i]=(unsigned char)i;memcpy(bytes+palette_offset+i*4,rgb+i*3,3);bytes[palette_offset+i*4+3]=255;}
 SDL_UnmapGPUTransferBuffer(device,upload);auto copy=SDL_BeginGPUCopyPass(cmd);
 if(vb){SDL_GPUTransferBufferLocation l{upload,0};SDL_GPUBufferRegion r{vertices,0,vb};SDL_UploadToGPUBuffer(copy,&l,&r,true);}
 SDL_GPUTextureTransferInfo ti{upload,atlas_offset,2048,1024};SDL_GPUTextureRegion tr{atlas,0,0,0,0,0,2048,1024,1};SDL_UploadToGPUTexture(copy,&ti,&tr,true);
 ti={upload,table_offset,256,table_rows};tr={tables,0,0,0,0,0,256,table_rows,1};SDL_UploadToGPUTexture(copy,&ti,&tr,true);ti={upload,palette_offset,256,1};tr={palette,0,0,0,0,0,256,1,1};SDL_UploadToGPUTexture(copy,&ti,&tr,true);SDL_EndGPUCopyPass(copy);
 if(!scene){
  // TITLE/ENG1 coverage fallback is explicitly the completed classic image.
  // It is never overlaid on an ENG3 modern scene and consumes no packets.
  auto p=(unsigned char*)SDL_MapGPUTransferBuffer(device,upload,true);check(p,"fallback map");for(int y=0;y<240;y++)memcpy(p+y*320,fallback.data()+y*320,320);SDL_UnmapGPUTransferBuffer(device,upload);
  // Canvas resolution remains native; use a native-size nearest CPU expansion
  // solely for unsupported engines. ENG3 always executes GPU world projection.
  std::vector<unsigned char> expanded(target_width*target_height);unsigned cw=target_width,ch=target_height;
  cw=std::min(cw,ch*4/3);ch=std::min(ch,cw*3/4);unsigned ox=(target_width-cw)/2,oy=(target_height-ch)/2;
  for(unsigned y=0;y<ch;y++)for(unsigned x=0;x<cw;x++)expanded[(y+oy)*target_width+x+ox]=fallback[(y*240/ch)*320+x*320/cw];
  SDL_GPUTransferBufferCreateInfo fi{SDL_GPU_TRANSFERBUFFERUSAGE_UPLOAD,(Uint32)expanded.size(),0};auto fb=SDL_CreateGPUTransferBuffer(device,&fi);check(fb,"fallback upload");p=(unsigned char*)SDL_MapGPUTransferBuffer(device,fb,false);memcpy(p,expanded.data(),expanded.size());SDL_UnmapGPUTransferBuffer(device,fb);copy=SDL_BeginGPUCopyPass(cmd);ti={fb,0,target_width,target_height};tr={canvas,0,0,0,0,0,target_width,target_height,1};SDL_UploadToGPUTexture(copy,&ti,&tr,true);SDL_EndGPUCopyPass(copy);SDL_ReleaseGPUTransferBuffer(device,fb);
 }else{
  Uniform u{{f.camera.view[0]/4096.f,float(f.camera.view[1]),f.camera.view[2]/4096.f,float(f.camera.height)},
   {float(sin(f.camera.view[4]*6.283185307179586/4096)),float(cos(f.camera.view[4]*6.283185307179586/4096)),4,32768},
   {float(f.camera.center_x),float(f.camera.center_y),float(f.camera.focal),1},{float(target_width),float(target_height),0,0}};
  bool interpolated=false;
  // TEMPORARY conservative camera continuity policy. Epoch observations cover
  // known cuts; bounded deltas additionally reject teleports. This is not a
  // universal cut proof. Sampled actor identities always snap (scene.md).
  if(window&&previous&&previous->epoch==current->epoch&&previous->tick+1==current->tick){
   unsigned n=0;auto continuity=section<SceneEpoch>(current,SCENE_EPOCH,&n);auto old=section<SceneEffectiveCamera>(previous,SCENE_EFFECTIVE_CAMERA);
   if(n&&continuity->continuity&&old&&(old->flags&3)==3&&old->active_layer==f.camera.active_layer&&old->focal==f.camera.focal){
    float da=float((f.camera.view[4]-old->view[4]+2048)&4095)-2048;
    if(std::abs(f.camera.view[0]/4096.f-old->view[0]/4096.f)<128&&std::abs(f.camera.view[2]/4096.f-old->view[2]/4096.f)<128&&std::abs(f.camera.view[1]-old->view[1])<128&&std::abs(da)<256){
     float t=std::clamp(float(SDL_GetTicksNS()-snapshot_time)/33000000.f,0.f,1.f);
     u.camera[0]=(old->view[0]+(double(f.camera.view[0])-old->view[0])*t)/4096.f;u.camera[1]=old->view[1]+(f.camera.view[1]-old->view[1])*t;
     u.camera[2]=(old->view[2]+(double(f.camera.view[2])-old->view[2])*t)/4096.f;u.camera[3]=old->height+(f.camera.height-old->height)*t;
     double yaw=(old->view[4]+da*t)*6.283185307179586/4096;u.rotation[0]=float(sin(yaw));u.rotation[1]=float(cos(yaw));interpolated=true;
    }
   }
  }
  if(interpolated)camera_interpolations++;else camera_snaps++;
  SDL_GPUViewport viewport{0,0,float(target_width),float(target_height),0,1};
  if(!wide){viewport.w=std::min(viewport.w,viewport.h*4/3);viewport.h=std::min(viewport.h,viewport.w*3/4);viewport.x=(target_width-viewport.w)/2;viewport.y=(target_height-viewport.h)/2;}
  u.viewport[0]=viewport.w;u.viewport[1]=viewport.h;
  bool first=true;size_t bi=0;
  do{
   bool blended=bi<f.batches.size()&&f.batches[bi].blended;
   if(blended){copy=SDL_BeginGPUCopyPass(cmd);SDL_GPUTextureLocation a{canvas,0,0,0,0,0},b{destination,0,0,0,0,0};SDL_CopyGPUTextureToTexture(copy,&a,&b,target_width,target_height,1,false);SDL_EndGPUCopyPass(copy);}
   SDL_GPUColorTargetInfo ci{};ci.texture=canvas;ci.load_op=first?SDL_GPU_LOADOP_CLEAR:SDL_GPU_LOADOP_LOAD;ci.store_op=SDL_GPU_STOREOP_STORE;ci.clear_color={0,0,0,0};
   SDL_GPUDepthStencilTargetInfo di{};di.texture=depth_texture;di.clear_depth=1;di.load_op=first?SDL_GPU_LOADOP_CLEAR:SDL_GPU_LOADOP_LOAD;di.store_op=SDL_GPU_STOREOP_STORE;di.stencil_load_op=SDL_GPU_LOADOP_DONT_CARE;di.stencil_store_op=SDL_GPU_STOREOP_DONT_CARE;
   auto pass=SDL_BeginGPURenderPass(cmd,&ci,1,&di);check(pass,"indexed pass");SDL_SetGPUViewport(pass,&viewport);SDL_PushGPUVertexUniformData(cmd,0,&u,sizeof(u));SDL_GPUBufferBinding bind{vertices,0};SDL_BindGPUVertexBuffers(pass,0,&bind,1);SDL_GPUTexture *ts[]={atlas,tables,destination};SDL_BindGPUFragmentStorageTextures(pass,0,ts,3);
   while(bi<f.batches.size()){auto b=f.batches[bi];if(b.blended!=blended)break;
    SDL_Rect clip{0,0,int(target_width),int(target_height)};
    if(b.clip[0]!=0||b.clip[1]!=0||b.clip[2]!=320||b.clip[3]!=240){
     float scale=viewport.h/240.f,xscale=scale,origin=viewport.x+(viewport.w-320*scale)/2;
     int x0=std::clamp(int(origin+b.clip[0]*xscale),0,int(target_width)),y0=std::clamp(int(viewport.y+b.clip[1]*scale),0,int(target_height));
     int x1=std::clamp(int(origin+(b.clip[0]+b.clip[2])*xscale),x0,int(target_width)),y1=std::clamp(int(viewport.y+(b.clip[1]+b.clip[3])*scale),y0,int(target_height));clip={x0,y0,x1-x0,y1-y0};
    }
    SDL_SetGPUScissor(pass,&clip);SDL_BindGPUGraphicsPipeline(pass,pipelines[b.pass]);SDL_DrawGPUPrimitives(pass,b.count,1,b.first,0);bi++;if(blended)break;}
   SDL_EndGPURenderPass(pass);first=false;
  }while(bi<f.batches.size());
 }
 int shade=scene?f.final_shade:128;palette_pass(cmd,rgba,resolve,target_width,target_height,shade,!wide||!scene);if(swap)palette_pass(cmd,swap,window_resolve,ww,wh,shade,!wide||!scene);
 bool capture=have_scene&&!capture_directory.empty()&&(current->tick==100||current->tick==300||current->tick==600);
 if(capture)fprintf(stderr,"modern capture tick=%u vertices=%u batches=%u focal=%d shade=%d\n",current->tick,(unsigned)f.vertices.size(),(unsigned)f.batches.size(),f.camera.focal,shade);
 static unsigned captured_epoch=0,captured_tick=0;if(capture&&captured_epoch==current->epoch&&captured_tick==current->tick)capture=false;
 if(capture){copy=SDL_BeginGPUCopyPass(cmd);tr={rgba,0,0,0,0,0,target_width,target_height,1};ti={download,0,target_width,target_height};SDL_DownloadFromGPUTexture(copy,&tr,&ti);SDL_EndGPUCopyPass(copy);}
 auto fence=SDL_SubmitGPUCommandBufferAndAcquireFence(cmd);check(fence,"GPU submit");
 // Bound resource history and keep completed tick screenshots deterministic.
 check(SDL_WaitForGPUFences(device,true,&fence,1),"GPU fence");SDL_ReleaseGPUFence(device,fence);presented++;if(scene)scene_presented++;else fallback_presented++;
 if(capture){auto p=SDL_MapGPUTransferBuffer(device,download,false);check(p,"capture map");auto surface=SDL_CreateSurfaceFrom(target_width,target_height,SDL_PIXELFORMAT_RGBA32,p,target_width*4);check(surface,"capture surface");char name[96];snprintf(name,sizeof(name),"/%stick%u_%ux%u.png",scene?"":"fallback_",current->tick,target_width,target_height);bool ok=SDL_SavePNG(surface,(capture_directory+name).c_str());SDL_DestroySurface(surface);SDL_UnmapGPUTransferBuffer(device,download);check(ok,"capture PNG");captured_epoch=current->epoch;captured_tick=current->tick;}
 return true;
 }catch(const std::exception&e){SDL_SetError("modern: %s",e.what());return false;}}
extern "C" SDL_Surface *modern_readback(void){if(!device)return nullptr;auto cmd=SDL_AcquireGPUCommandBuffer(device);if(!cmd)return nullptr;auto copy=SDL_BeginGPUCopyPass(cmd);SDL_GPUTextureRegion r{rgba,0,0,0,0,0,target_width,target_height,1};SDL_GPUTextureTransferInfo i{download,0,target_width,target_height};SDL_DownloadFromGPUTexture(copy,&r,&i);SDL_EndGPUCopyPass(copy);auto fence=SDL_SubmitGPUCommandBufferAndAcquireFence(cmd);if(!fence)return nullptr;SDL_WaitForGPUFences(device,true,&fence,1);SDL_ReleaseGPUFence(device,fence);auto p=SDL_MapGPUTransferBuffer(device,download,false);if(!p)return nullptr;auto view=SDL_CreateSurfaceFrom(target_width,target_height,SDL_PIXELFORMAT_RGBA32,p,target_width*4);auto result=SDL_DuplicateSurface(view);SDL_DestroySurface(view);SDL_UnmapGPUTransferBuffer(device,download);return result;}
extern "C" void modern_close(void){
 scene_set_consumer(nullptr,nullptr);scene_free(previous);scene_free(current);scene_free(assets);previous=current=nullptr;assets=nullptr;
 if(!device)return;SDL_WaitForGPUIdle(device);for(auto p:pipelines)if(p)SDL_ReleaseGPUGraphicsPipeline(device,p);if(resolve)SDL_ReleaseGPUGraphicsPipeline(device,resolve);if(window_resolve)SDL_ReleaseGPUGraphicsPipeline(device,window_resolve);
 for(auto s:{vs,ps,resolve_vs,resolve_ps})if(s)SDL_ReleaseGPUShader(device,s);for(auto t:{canvas,destination,depth_texture,rgba,atlas,tables,palette})if(t)SDL_ReleaseGPUTexture(device,t);
 if(vertices)SDL_ReleaseGPUBuffer(device,vertices);if(upload)SDL_ReleaseGPUTransferBuffer(device,upload);if(download)SDL_ReleaseGPUTransferBuffer(device,download);if(window)SDL_ReleaseWindowFromGPUDevice(device,window);SDL_DestroyGPUDevice(device);device=nullptr;
 fprintf(stderr,"modern: completed snapshots=%llu presentations=%llu scene=%llu fallback=%llu refused=%llu camera_interpolations=%llu snaps=%llu\n",(unsigned long long)received,(unsigned long long)presented,(unsigned long long)scene_presented,(unsigned long long)fallback_presented,(unsigned long long)material_refusals,(unsigned long long)camera_interpolations,(unsigned long long)camera_snaps);
}
