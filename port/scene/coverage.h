/* Probe-only coverage accounting; see coverage.c and port/scene/coverage.py. */
#ifndef HERCULES_SCENE_COVERAGE_H
#define HERCULES_SCENE_COVERAGE_H
#include "scene.h"
enum {
    SCENE_COVERAGE_SPRITE_NOTICE, SCENE_COVERAGE_SUBMISSION, SCENE_COVERAGE_HUD,
    SCENE_COVERAGE_BACKDROP_ITEM, SCENE_COVERAGE_OVERLAY_OTHER, SCENE_COVERAGE_UNATTRIBUTED,
    SCENE_COVERAGE_TERRAIN, SCENE_COVERAGE_EFFECT, SCENE_COVERAGE_OBJECT, SCENE_COVERAGE_OWNERS
};
typedef struct SceneCoverageSprites {
    uint32_t begins,dropped,staged_draws,staged_parts,consumed_parts;
    uint32_t mode_begins[256],mode_drops[256];
} SceneCoverageSprites;
int scene_coverage_enabled(void);
void scene_coverage_begin(void);
void scene_coverage_packet(uint32_t owner,const void *packet);
/* ENG1 2DF20 terrain face packet (observed host slot 117/119 after slot 100). */
void scene_coverage_terrain(const void *packet);
void scene_coverage_object(const char *key,int classic,int admitted);
/* ENG1 31540 object face packet whose XY host slot118 (title_0c830) wrote. */
void scene_coverage_object_face(const void *packet);
/* An earlier frame submit of this dispatch was replaced by a later one. */
void scene_coverage_supersede(void);
void scene_coverage_report(const SceneSnapshot *,const SceneCoverageSprites *);
#endif
