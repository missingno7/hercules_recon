#ifndef HERCULES_SCENE_INTERNAL_H
#define HERCULES_SCENE_INTERNAL_H
#include "engine_view.h"
typedef struct SceneHostView {
    const void *vram, *palette, *remap, *shade, *blends;
    uint32_t vram_bytes;
    int32_t center_x, center_y, focal, shade_level;
    int shade_known;
} SceneHostView;
SceneAssets *scene_extract_assets(const SceneEngineView *, uint32_t level, uint32_t epoch);
SceneSnapshot *scene_extract_tick(const SceneEngineView *, const SceneHostView *,
                                 const SceneAssets *, uint32_t tick);
void scene_identity_reset(void);
void scene_publish(const SceneAssets *, const SceneSnapshot *);
int scene_has_consumer(void);
void scene_dump(const char *, const SceneAssets *, const SceneSnapshot *, int write_tick);
#endif
