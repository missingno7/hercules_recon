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
    /* Version2: the staging window owners 03DA0/04CA0 and its flush read:
     * 256x6-WORD cell table (mask, tpage, four next links), link bits->slot
     * table, the window's cell list and its pending count. */
    const uint16_t *cells;const signed char *cell_order;
    const uint16_t *window_cells;const uint32_t *window_pending;
    /* Version3: ENG1 g_frame_actor_list_734f8 (027A0 effect owners, links
     * +0x68, end 0xFFFFFFFF); NULL for ENG3. */
    const uint32_t *effect_head;
} SceneProducerView;
typedef int (__cdecl *SceneGetProducerView)(uint32_t,SceneProducerView *);
#endif
