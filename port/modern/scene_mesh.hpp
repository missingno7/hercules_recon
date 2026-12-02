#pragma once
#include "../scene/scene.h"
#include <vector>
#include <cstdint>
namespace modern {
struct Vec {float x,y,z;};
struct Vertex {Vec p;float u,v,page,clut,mode,shade,abr,semi,bias,pad;};
static_assert(sizeof(Vertex)==52,"GPU vertex layout");
struct Batch {uint32_t first,count;int pass;bool blended;float depth;int clip[4]={0,0,320,240};uint32_t material=0;};
struct Frame {std::vector<Vertex> vertices;std::vector<Batch> batches;std::vector<SceneMaterial> materials;SceneCamera camera{};int final_shade=128;bool used_pages[18]{};std::vector<unsigned char> known_bytes;uint32_t accepted_draws=0,refused_draws=0;};
Frame compose(const SceneAssets *,const SceneSnapshot *,bool wide);
}
