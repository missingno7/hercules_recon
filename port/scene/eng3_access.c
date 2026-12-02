/* Additional port-only TU: no game function definitions, calls or constructors.
 * Data names match owners, not original runtime addresses. */
#include "engine_view.h"
#include "../../src/title/title_engine.h"
#include <string.h>
extern Eng3Map g_eng3_map_40650;
extern Eng3View g_eng3_view_405a0;
extern TitleEngineInterface g_engine_interface;
extern ActorResource g_eng3_records_39548[10];
extern void *g_eng3_cells_40540[];
extern void *g_eng3_ranges_4078c;
extern unsigned char *g_eng3_actor_42540, *g_eng3_middle_actor_pool, *g_alternate_actor_pool;
extern unsigned short g_normal_limit_primary, g_eng3_middle_limit_primary, g_alternate_limit_primary;
/* Alias already proved by e3up/267; link directly to the real storage owner. */
extern uint16_t g_actor_link_rows[256][6];
extern signed char g_eng3_cell_order_39ac0[];
extern uint32_t g_eng3_colors_41460[512];
extern HudCells g_eng3_hud_40110;
extern long g_eng3_camera_x_405e0, g_eng3_camera_y_405e4, g_eng3_camera_z_405e8;
extern long g_eng3_colour_40630;
extern short g_eng3_height_40640;
extern signed char g_eng3_layer_40638;
typedef char scene_native_x86[sizeof(void *)==4 && sizeof(long)==4 ? 1 : -1];
typedef char scene_track_size[sizeof(SceneTrackCell)==16 ? 1 : -1];
static int __cdecl read_eng3(SceneEngineView *v)
{
    const Eng3Map *m = &g_eng3_map_40650;
    if (!v || !m->shapes_5c || !m->shape_table_54 || !g_engine_interface.context_004) return 0;
    memset(v,0,sizeof(*v));
    v->map=m; v->view=&g_eng3_view_405a0;
    v->tracks=(const void *const *)g_eng3_cells_40540; v->ranges=g_eng3_ranges_4078c;
    v->resources=g_eng3_records_39548;
    v->pools[0]=g_eng3_actor_42540; v->limits[0]=g_normal_limit_primary; v->strides[0]=0x134;
    v->pools[1]=g_eng3_middle_actor_pool; v->limits[1]=g_eng3_middle_limit_primary; v->strides[1]=0xec;
    v->pools[2]=g_alternate_actor_pool; v->limits[2]=g_alternate_limit_primary; v->strides[2]=0x94;
    /* 1AF10 sets shape_table=p+shapes-1. Do not truncate to shape_count_188
     * (that byte is the different map-object count). */
    v->mesh_count=(uint32_t)(m->shape_table_54-(unsigned long *)m->shapes_5c)+1;
    v->sprite_cells=&g_actor_link_rows[0][0]; v->cell_order=g_eng3_cell_order_39ac0;
    v->colors=g_eng3_colors_41460; v->sine=(const int16_t *)g_engine_interface.data_014;
    v->hud=&g_eng3_hud_40110;
    v->follow[0]=g_eng3_camera_x_405e0; v->follow[1]=g_eng3_camera_y_405e4; v->follow[2]=g_eng3_camera_z_405e8;
    v->height=g_eng3_height_40640; v->layer=g_eng3_layer_40638;
    v->colour=g_eng3_colour_40630; v->hidden=g_engine_interface.context_004->unknown_040;
    return 1;
}
static const SceneEngineAccess access_eng3={SCENE_VERSION,sizeof(SceneEngineAccess),3,read_eng3};
__declspec(dllexport) const SceneEngineAccess *__cdecl hercules_scene_access_v1(void) { return &access_eng3; }
