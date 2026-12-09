#pragma once
#include "../scene/scene.h"
#include <vector>
#include <cstdint>
namespace modern {
struct Vec {float x,y,z;};
// sample_u/v: pad 5 native sample set per axis, lo + 256*hi + 65536*descending.
// uv_rect: inclusive texel rectangle (u0|u1<<8|v0<<16|v1<<24) of a mode-0.25
// draw (ENG1 terrain/object face, native floor raster convention; scene_mesh.cpp).
struct Vertex {Vec p;float u,v,page,clut,mode,shade,abr,semi,bias,pad,sample_u=0,sample_v=0;uint32_t uv_rect=0;};
static_assert(sizeof(Vertex)==64,"GPU vertex layout");
struct Batch {uint32_t first,count;int pass;bool blended;float depth;int clip[4]={0,0,320,240};uint32_t material=0;int native_bucket=-1;uint64_t native_sequence=0;uint8_t family=0;};
// Diagnostic coverage families (probe-only accounting, never a draw decision).
enum Family : uint8_t {FAMILY_OTHER=0,FAMILY_TERRAIN,FAMILY_OBJECT,FAMILY_SPRITE_NOTICE,FAMILY_SUBMISSION,FAMILY_ACTOR_SPRITE,
    FAMILY_HUD,FAMILY_BACKDROP_GRID,FAMILY_BACKDROP_STRIP,FAMILY_BACKDROP_ITEM,FAMILY_EFFECT,FAMILY_COUNT};
static const char *const family_names[FAMILY_COUNT]={"other","terrain","object","sprite_notice","submission","actor_sprite","hud","backdrop_grid","backdrop_strip","backdrop_item","effect"};
// Probe-only per-face ENG1 terrain record (port/scene/coverage.py): projected
// screen corners, native NCLIP sidedness and in-view state. Never a draw input.
enum : uint8_t {TERRAIN_SEMI=1,TERRAIN_FRONT=2,TERRAIN_IN_VIEW=4,TERRAIN_NEAR=8,TERRAIN_REJECTED=16,TERRAIN_CURVED=32,TERRAIN_NATIVE=64};
// nx/ny: native integer SXY (2DF20 cache); continuous_front: det sidedness of the GPU geometry; bucket: native OT index.
struct TerrainFace {float x[4],y[4];uint32_t first;int32_t row,column;uint8_t layer,face,flags,continuous_front;int16_t nx[4],ny[4];int32_t bucket;};
struct Frame {std::vector<Vertex> vertices;std::vector<Batch> batches;std::vector<SceneMaterial> materials;SceneCamera camera{};int final_shade=128;bool camera_space=false,native_composition=false,clear_canvas=true;uint32_t clear_index=0;bool used_pages[18]{};std::vector<unsigned char> known_bytes;uint32_t accepted_draws=0,refused_draws=0;uint32_t family_accepted[FAMILY_COUNT]{},family_refused[FAMILY_COUNT]{},family_blended[FAMILY_COUNT]{};uint32_t object_unknown_faces=0,object_unknown_owners=0,object_cache_resyncs=0,object_gated_faces=0,hud_empty=0,hud_empty_blended=0;std::vector<TerrainFace> terrain_faces;uint32_t terrain_native_culled=0,host_oversize=0,near_rejected_cells=0,object_nclip=0,object_clamped=0,terrain_nclip=0,terrain_clamped=0,object_radius_culled=0,object_depth_culled=0,object_continuous=0;std::vector<uint32_t> refused_first;};
Frame compose(const SceneAssets *,const SceneSnapshot *,bool wide);
Vec native_screen(const Frame &,Vec); // diagnostic projection
}
