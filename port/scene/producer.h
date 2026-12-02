#ifndef HERCULES_SCENE_PRODUCER_H
#define HERCULES_SCENE_PRODUCER_H
#include "scene.h"
#include <stddef.h>
#include <stdint.h>
/* Platform producer certificates, not store/taint observation. */
void scene_producer_start(void *arena,size_t bytes);
void scene_producer_tick(unsigned engine,uint32_t tick);
void scene_producer_read(void *destination,size_t transferred);
void scene_producer_allocate(void *owner,void *payload,size_t bytes);
void scene_producer_free(void *payload);
void scene_producer_forget(void); /* unknown/reinitialised pool boundary */
void scene_producer_shrink(void *payload,int discard);
void scene_producer_upload(const void *rect,const void *source);
void scene_producer_move(const void *rect,int x,int y);
const SceneTextureValidity *scene_producer_regions(uint32_t epoch,uint32_t *count);
const unsigned char *scene_producer_mask(void); /* read-only diagnostic cross-check */
#endif
