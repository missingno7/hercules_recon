/* Private const views of existing ENG1 owners. No engine callbacks in a view. */
#ifndef HERCULES_SCENE_ENG1_VIEW_H
#define HERCULES_SCENE_ENG1_VIEW_H
#include "scene.h"
#include "../../src/shared/resource_record.h"
enum { SCENE_ENG1_ACCESS_VERSION=9 };
typedef struct SceneEng1View {
    uint32_t version, size;
    const unsigned char *root, *meshes, *uvs, *cell_info, *sections;
    uint32_t mesh_count;
    const uint32_t *rows[16];
    int16_t row_counts[16], row_starts[16], heights[16], bounds[16][3];
    SceneEng1State state;
    const int16_t *trig;
    const unsigned char *pools[3];
    uint32_t limits[3], strides[3];
    const ActorResource *resources;
    const uint16_t *sprite_cells;
    const signed char *cell_order;
    ScenePaletteCache palette_cache;
    const unsigned char *tilemap,*frame,*primitive;
    SceneEng1Backdrop backdrop;
    const void *floor_matrix;
    uint32_t unsafe_submissions;
    const int16_t *sprite_trig;
    const unsigned char *corners;
    const uint32_t *mesh_colors;
    int32_t paired_gate;
    int32_t parallax_x; /* source camera X for callbacks3C600 and1EFA0 */
    uint32_t parallax_color;
    const unsigned char *object_topology,*object_shapes,*object_uvs,*object_head;
    uint32_t object_count,object_colour,object_ambient;
    int32_t face_gate; /* g_6ffbc: 31540 draws w&8, w&4 (not w&1) faces only while nonzero */
    /* Alternate capacity 713BA. Kinds with bit 0x8000 (allocator 27B00) live in
     * [limits[2],partner_limit); 05370 never scans them, but links one as the
     * +60 partner of an active-prefix owner with render flag 0x800000. */
    uint32_t partner_limit;
    /* g_camera_x_70ca0. 2DA90 publishes row bounds as camera_x/64 +- n, while
     * it visits rows transform[6]+-n with transform[6]=(camera_x-0x20)>>6. */
    int32_t camera_x;
    /* g_frame_actor_list_734f8: 05370's +0x54 bit 0x800 list (links +0x68,
     * end 0xFFFFFFFF) that 03A50 hands to 027A0. Version 9. */
    uintptr_t effect_head;
} SceneEng1View;
typedef int (__cdecl *SceneGetEng1View)(uint32_t, SceneEng1View *);
typedef char scene_eng1_record_layout[sizeof(SceneEng1State)==76 && sizeof(SceneEng1Cell)==48?1:-1];
#endif
