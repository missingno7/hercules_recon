/* Additional port-only TU: no game function definitions, calls or constructors.
 * Data names match owners, not original runtime addresses. */
#include "engine_view.h"
#include "producer_engine.h"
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
extern uint16_t g_eng3_sprite_cells_42560[256][6];
extern signed char g_eng3_cell_order_39ac0[];
/* 9DA0's window list/pending owners (TITLE 2DF60/29D94 names in ENG3). */
extern unsigned short g_cell_uploads[0x20];
extern int g_29d94;
extern uint32_t g_eng3_colors_41460[512];
extern HudCells g_eng3_hud_40110;
extern long g_eng3_camera_x_405e0, g_eng3_camera_y_405e4, g_eng3_camera_z_405e8;
extern long g_eng3_colour_40630;
extern short g_eng3_height_40640;
extern signed char g_eng3_layer_40638;
extern unsigned char *g_eng3_map_40790, *g_eng3_frame_41448, *g_eng3_frame_4144c, *g_eng3_prim_43164;
extern unsigned char *g_focus, *g_2dfa0;
extern uint32_t g_eng3_color_43168;
extern unsigned char g_eng3_levels_39870[12][32];
extern int16_t g_4d800[2][4];
extern int32_t g_eng3_matrix_394b8[8];
extern void (*g_eng3_after_draw_4064c)(void);
extern void eng3_16c40(void),eng3_071a0(void);
extern int32_t g_eng3_unknown_3fb8c;
extern uint16_t g_sprite_clut_cache[32][2];
extern int32_t g_eng3_center_x_4061c,g_eng3_center_y_40620,g_eng3_focal_40624;
extern unsigned char *g_2df44,*g_eng3_42550;
extern uint16_t g_22108[32];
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
    v->sprite_cells=&g_eng3_sprite_cells_42560[0][0]; v->cell_order=g_eng3_cell_order_39ac0;
    v->colors=g_eng3_colors_41460; v->sine=(const int16_t *)g_engine_interface.data_014;
    v->hud=&g_eng3_hud_40110;
    v->follow[0]=g_eng3_camera_x_405e0; v->follow[1]=g_eng3_camera_y_405e4; v->follow[2]=g_eng3_camera_z_405e8;
    v->height=g_eng3_height_40640; v->layer=g_eng3_layer_40638;
    v->colour=g_eng3_colour_40630; v->hidden=g_engine_interface.context_004->unknown_040;
    v->context=(const unsigned char *)g_engine_interface.context_004;
    v->header=g_eng3_map_40790;v->header_owner=&g_eng3_map_40790;
    v->frame=g_eng3_frame_41448;v->frame_base=g_eng3_frame_4144c;v->primitive=g_eng3_prim_43164;
    v->focus=g_focus;v->scratch_actor=g_2dfa0;v->color=g_eng3_color_43168;
    v->wrap_enabled=g_eng3_levels_39870[v->context[0]][3];
    v->fog_limit=g_eng3_levels_39870[v->context[0]][12];v->fog_shift=g_eng3_levels_39870[v->context[0]][13];v->clip_rects=&g_4d800[0][0];
    v->billboard_matrix=g_eng3_matrix_394b8;
    v->band_rects[0]=g_4d800[0];v->band_rects[1]=g_4d800[1];v->band_active=g_eng3_unknown_3fb8c;
    v->backdrop_kind=g_eng3_after_draw_4064c==eng3_16c40?1:g_eng3_after_draw_4064c==eng3_071a0?2:0;
    {unsigned i;for(i=0;i<32;i++){
        uint16_t key=g_sprite_clut_cache[i][1];v->palette_cache.keys[i]=key;
        if(key!=65535)v->palette_cache.assigned_mask|=1u<<i;
    }}
    v->sprite_projection.center_x=g_eng3_center_x_4061c;
    v->sprite_projection.center_y=g_eng3_center_y_40620;
    v->sprite_projection.focal=g_eng3_focal_40624;
    /* 3FC7C/40634 remain unowned guarded diagnostic data in the selected
     * ENG3 projection. Do not touch those cells or invent their values. */
    v->effect_flags=0;
    return 1;
}
static const SceneEngineAccess access_eng3={SCENE_ENGINE_ACCESS_VERSION,sizeof(SceneEngineAccess),3,read_eng3,sizeof(SceneEngineView)};
__declspec(dllexport) const SceneEngineAccess *__cdecl hercules_scene_access_v1(void) { return &access_eng3; }
/* Independent from map readiness: uploads happen during setup, before L2's
 * completed-tick view is available. These are existing real data owners. */
__declspec(dllexport) int __cdecl hercules_scene_producers_v1(uint32_t bytes,SceneProducerView *v)
{
    unsigned i;if(bytes!=sizeof(*v) || !v)return 0;memset(v,0,sizeof(*v));
    v->version=3;v->size=sizeof(*v);v->palette=g_2df44;
    v->cells=&g_eng3_sprite_cells_42560[0][0];v->cell_order=g_eng3_cell_order_39ac0;
    v->window_cells=g_cell_uploads;v->window_pending=(const uint32_t *)&g_29d94;v->staging=g_eng3_42550;
    v->palette_owner=&g_2df44;v->staging_owner=&g_eng3_42550;
    v->resources=g_eng3_records_39548;v->resource_count=10;
    for(i=0;i<32;i++)v->keys[i]=g_sprite_clut_cache[i][1];
    v->seed=g_22108;v->seed_count=32;v->seed_key=0x7641; /* 04760's permanent seed */
    return 1;
}
