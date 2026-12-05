#ifndef HERCULES_SCENE_CAPTURE_L2_H
#define HERCULES_SCENE_CAPTURE_L2_H
void scene_l2_install(void *);
void scene_l2_begin(unsigned long,unsigned long,unsigned long,unsigned long);
void scene_l2_engine(unsigned long,unsigned long);
void scene_l2_end(unsigned long);
#include "hercules_staging.h"
void scene_l2_material_state(renderer_raw32,const RendererAc60StateView *);
void scene_l2_clear(unsigned int);
#endif
