#pragma once
#include "../scene/scene.h"
#include <vector>
#include <cstdint>
namespace modern {
struct Vec {float x,y,z;};
struct Vertex {Vec p;float u,v,page,clut,mode,shade,abr,semi,bias,pad;};
static_assert(sizeof(Vertex)==52,"GPU vertex layout");
struct Batch {uint32_t first,count;int pass;bool blended;float depth;int clip[4]={0,0,320,240};};
struct Frame {std::vector<Vertex> vertices;std::vector<Batch> batches;std::vector<SceneMaterial> materials;SceneCamera camera{};int final_shade=128;};
Frame compose(const SceneAssets *,const SceneSnapshot *,bool wide);
}
