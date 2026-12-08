/* Private live view. Only valid while the completed engine tick is quiescent.
 * Existing source owners supply Eng3Map, Eng3View and ActorResource. */
#ifndef HERCULES_SCENE_ENGINE_VIEW_H
#define HERCULES_SCENE_ENGINE_VIEW_H
#include "scene.h"
#include "../../src/eng3/map_hud_storage.h"
#include "../../src/eng3/view_state_405a0.h"
#include "../../src/shared/resource_record.h"
enum { SCENE_ENGINE_ACCESS_VERSION=2 };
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
    const unsigned char *context, *header, *frame, *frame_base, *primitive;
    const unsigned char *focus, *scratch_actor;
    const void *header_owner;
    uint32_t color, wrap_enabled;
    const int16_t *clip_rects;
    const void *billboard_matrix;
    const int16_t *band_rects[2];uint32_t backdrop_kind;
    int32_t band_active;
    ScenePaletteCache palette_cache;
    SceneSpriteProjection sprite_projection;
    uint32_t effect_flags;
    /* g_eng3_levels_39870[level] bytes 12/13: 206F0 fog row clamp/shift. */
    uint32_t fog_limit, fog_shift;
} SceneEngineView;
typedef struct SceneEngineAccess {
    uint32_t version, size, engine;
    int (__cdecl *read)(SceneEngineView *);
    uint32_t view_size;
} SceneEngineAccess;
typedef const SceneEngineAccess *(__cdecl *SceneGetAccess)(void);
#endif
