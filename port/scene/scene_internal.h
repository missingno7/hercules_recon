#ifndef HERCULES_SCENE_INTERNAL_H
#define HERCULES_SCENE_INTERNAL_H
#include "engine_view.h"
#include "eng1_view.h"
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
    const SceneActor *pre_actors;const uint16_t *pre_links;uint32_t pre_actor_count;
    const SceneBackdropState *backdrop;
    const SceneActorRenderInfo *pre_render_info;
    SceneSpriteProjection sprite_projection;
    uint32_t clear_observed,clear_index;
    const SceneEng1Sprite *eng1_sprites;uint32_t eng1_sprite_count,eng1_notified;
    const SceneEng1SpritePart *eng1_sprite_parts;uint32_t eng1_sprite_part_count;
    const SceneEng1BackdropAnchor *eng1_backdrop_anchors;uint32_t eng1_backdrop_anchor_count;
    const SceneEng1EffectTriangle *eng1_effects;uint32_t eng1_effect_count;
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
void scene_dump(const char *, const SceneAssets *, const SceneSnapshot *, int write_tick,uint32_t label);
int scene_live_view(SceneEngineView *);
int scene_live_eng1(SceneEng1View *);
/* Mapped readability (committed, not NOACCESS/GUARD). Results for module
 * image regions and this thread's committed stack are reused until the next
 * scene_mapped_reset(); capture resets at every dispatch/engine boundary. */
int scene_mapped(const void *,size_t);
void scene_mapped_reset(void);
void scene_notify_attach(void *);
void scene_notify_begin(void);
void scene_notify_reset(void);
int scene_notify_active(void);
void scene_notify_project(const void *);
void scene_notify_depth(const void *); /* slot120 stsz output after a slot114 */
int scene_notify_effect_owns(uintptr_t);
void scene_notify_matrix(uintptr_t);
struct RendererAc60StateView;
void scene_notify_material(uintptr_t,const struct RendererAc60StateView *);
void scene_notify_finish(SceneHostView *);
void scene_notify_submit_begin(void); /* a later frame submit in this dispatch */
void scene_notify_submit_end(void);
void scene_notify_report(const SceneSnapshot *,uint32_t sequence);
int scene_notify_owns(uintptr_t);
int scene_notify_scope_of(uintptr_t,char *,size_t);
struct SceneCoverageSprites;
void scene_notify_coverage(struct SceneCoverageSprites *);
SceneAssets *scene_eng1_assets(const SceneEng1View *,uint32_t,uint32_t);
SceneSnapshot *scene_eng1_tick(const SceneEng1View *,const SceneHostView *,const SceneAssets *,uint32_t);
void scene_eng1_parts(const SceneEng1View *,SceneActor *,uint32_t,SceneSpritePart **,uint32_t *);
void scene_eng1_draw_parts(const SceneEng1View *,SceneActor *,uint32_t,SceneSpritePart **,uint32_t *,int16_t,uint32_t);
void scene_observe_install(void *);
void scene_observe_begin(void);
void scene_observe_engine(void);
int scene_live_engine(void); /* engine id bound at the current dispatch (1, 3 or 0) */
void scene_observe_finish(SceneHostView *);
void scene_observe_finish_eng1(SceneHostView *);
#endif
