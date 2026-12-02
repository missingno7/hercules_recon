#ifndef HERCULES_SCENE_INTERNAL_H
#define HERCULES_SCENE_INTERNAL_H
#include "engine_view.h"
typedef struct SceneHostView {
    const void *vram, *palette, *remap, *shade, *blends;
    uint32_t vram_bytes;
    int32_t center_x, center_y, focal, shade_level;
    int shade_known;
    const SceneOverlayItem *overlays;uint32_t overlay_count;
    const SceneEffectiveCamera *effective;
    const SceneSubmission *submissions;const SceneActor *submission_owners;uint32_t submission_count;
    SceneEpoch epoch;
    uint32_t scene_epoch;
    const SceneActor *pre_actors;uint32_t pre_actor_count;
    const SceneBackdropState *backdrop;
    const SceneActorRenderInfo *pre_render_info;
    SceneSpriteProjection sprite_projection;
} SceneHostView;
SceneAssets *scene_extract_assets(const SceneEngineView *, uint32_t level, uint32_t epoch);
SceneSnapshot *scene_extract_tick(const SceneEngineView *, const SceneHostView *,
                                 const SceneAssets *, uint32_t tick);
void scene_identity_reset(void);
void scene_identity_poll(const SceneEngineView *);
void scene_read_actor(const unsigned char *,uint32_t,uint32_t,SceneActor *);
void scene_world_pose(const SceneEngineView *,const SceneActor *,SceneActorPose *);
void scene_publish(const SceneAssets *, const SceneSnapshot *);
int scene_has_consumer(void);
void scene_dump(const char *, const SceneAssets *, const SceneSnapshot *, int write_tick);
int scene_live_view(SceneEngineView *);
void scene_observe_install(void *);
void scene_observe_begin(void);
void scene_observe_engine(void);
void scene_observe_finish(SceneHostView *);
#endif
