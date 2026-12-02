#ifndef HERCULES_SCENE_PRODUCER_ENGINE_H
#define HERCULES_SCENE_PRODUCER_ENGINE_H
#include "../../src/shared/resource_record.h"
#include <stdint.h>
typedef struct SceneProducerView {
    uint32_t version,size;
    const unsigned char *palette,*staging;
    const void *palette_owner,*staging_owner;
    const ActorResource *resources;uint32_t resource_count;
    uint16_t keys[32];
    const uint16_t *seed;uint32_t seed_count,seed_key;
} SceneProducerView;
typedef int (__cdecl *SceneGetProducerView)(uint32_t,SceneProducerView *);
#endif
