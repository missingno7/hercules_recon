/* Private live view. Only valid while the completed engine tick is quiescent.
 * Existing source owners supply Eng3Map, Eng3View and ActorResource. */
#ifndef HERCULES_SCENE_ENGINE_VIEW_H
#define HERCULES_SCENE_ENGINE_VIEW_H
#include "scene.h"
#include "../../src/eng3/map_hud_storage.h"
#include "../../src/eng3/view_state_405a0.h"
#include "../../src/shared/resource_record.h"
typedef struct SceneEngineView {
    const Eng3Map *map;
    const Eng3View *view;
    const void *const *tracks;
    const void *ranges;
    const ActorResource *resources;
    const unsigned char *pools[3];
    uint32_t limits[3], strides[3], mesh_count;
    const uint16_t *sprite_cells;
    const signed char *cell_order;
    const uint32_t *colors;
    const int16_t *sine;
    const void *hud;
    int32_t follow[3], height, layer, colour, hidden;
} SceneEngineView;
typedef struct SceneEngineAccess {
    uint32_t version, size, engine;
    int (__cdecl *read)(SceneEngineView *);
} SceneEngineAccess;
typedef const SceneEngineAccess *(__cdecl *SceneGetAccess)(void);
#endif
