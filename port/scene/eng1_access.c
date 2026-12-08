/* Additional probe-only TU. Reuses named owners; never calls engine code. */
#include "eng1_view.h"
#include "producer_engine.h"
#include "../../src/eng1/resource_runtime_data.h"
#include "../../src/eng1/data_layouts.h"
#include "../../src/shared/engine_interface.h"
#include <string.h>
extern long g_render_transform_70c60[8];
extern long g_camera_z_70ca8, g_camera_z_base_70d1c;
extern long g_camera_center_x_70cdc,g_camera_center_y_70ce0,g_camera_focal_70ce4;
extern unsigned char *g_normal_actor_pool,*g_middle_actor_pool,*g_alternate_actor_pool;
extern unsigned short g_configuration_word_713b4,g_configuration_word_71432,g_configuration_word_713ba;
extern unsigned short g_configuration_word_713a8,g_configuration_word_713a0,g_configuration_word_713b6;
extern ActorResource g_actor_resources[81];
extern uint16_t g_actor_link_rows[256][6];
extern uint32_t g_eng1_grid_query_coefficient_prefix_5e0d0[26];
extern uint16_t g_actor_token_references[32][2];
extern unsigned char *g_frame_owner_7348c,*g_frame_owner_72870;
extern uint16_t g_frame_seed_words_4d818[32];
extern uint32_t g_frame_global_70d24,g_frame_global_70cf8,g_frame_global_73484;
extern uint32_t g_frame_global_73488;
extern uint32_t g_frame_global_70cf4;
extern unsigned char g_frame_global_70cfc;
extern uint32_t g_frame_owner_list_73490;
extern unsigned long g_frame_actor_list_734f8;
extern unsigned char *g_dispatch_frame_current_71ec4;
extern long g_camera_x_70ca0,g_camera_y_70ca4;
extern uint16_t g_tile_texture_word_73480;
extern int32_t g_5ce50[8];
extern unsigned char *g_header_pointer_70d50;
extern uint32_t g_mesh_colors_6f4e8[512];
extern int g_frame_setup_gate_72868;
extern int g_6ffbc;
/* 04CA0's window list/pending owners (same cells as TITLE 2DF60/29D94). */
extern unsigned short g_frame_upload_coordinates_734a0[32];
extern unsigned long g_frame_upload_pending_6ee7c;
typedef char eng1_scene_x86[sizeof(void *)==4 && sizeof(long)==4?1:-1];
__declspec(dllexport) int __cdecl hercules_scene_eng1_v1(uint32_t bytes,SceneEng1View *v)
{
    unsigned i;const unsigned char *context=(const unsigned char *)g_engine_interface.context_004;
    const unsigned char *profiles=(const unsigned char *)eng1_profile_rows_5df08;
    if(bytes!=sizeof(*v)||!v||!context||!g_resource_root||!g_header_pointer_70d34)return 0;
    memset(v,0,sizeof(*v));v->version=SCENE_ENG1_ACCESS_VERSION;v->size=sizeof(*v);
    v->root=g_resource_root;v->meshes=g_header_pointer_70d34;v->uvs=g_header_pointer_70d30;
    v->object_topology=g_header_pointer_70d28;v->object_shapes=g_header_pointer_70d2c;v->object_uvs=g_header_pointer_70d30;
    v->object_head=(const unsigned char *)(uintptr_t)g_frame_owner_list_73490;
    v->effect_head=(uintptr_t)g_frame_actor_list_734f8;
    /* 20670 truncates the decoded root WORD+0E to this owned count byte. */
    v->object_count=(unsigned char)g_header_byte_70ecd;
    v->object_colour=g_frame_global_70cf4;v->object_ambient=g_frame_global_70cfc;
    /* Set by the Hydra regrowth handler 1D780, cleared by 1ABF0 (as g_scene_cell_6ffbc). */
    v->face_gate=g_6ffbc;
    v->cell_info=g_header_pointer_70d54;v->sections=g_header_pointer_70d58;
    /* 20670 publishes this directory count from the retained decoded root. */
    memcpy(&v->mesh_count,v->root+12,2);
    memcpy(v->state.transform,g_render_transform_70c60,32);
    v->camera_x=g_camera_x_70ca0;v->state.camera_z=g_camera_z_70ca8;v->state.camera_z_base=g_camera_z_base_70d1c;
    v->state.center_x=g_camera_center_x_70cdc;v->state.center_y=g_camera_center_y_70ce0;v->state.focal=g_camera_focal_70ce4;
    v->state.mode=g_mode_table_value_70d00;v->state.width=g_element_width_70d14;v->state.group_count=g_group_count_70ece;
    memcpy(&v->state.hidden,context+0x40,4);
    v->state.fog_limit=profiles[context[0]*28+8];v->state.fog_shift=profiles[context[0]*28+9];
    for(i=0;i<16;i++){
        v->rows[i]=(const uint32_t *)g_rebuilt_row_pointers_70dcc[i];v->row_counts[i]=(int16_t)g_rebuilt_row_offsets_70e0c[i];
        v->row_starts[i]=(int16_t)g_rebuilt_row_offsets_70e0c[i+16];v->heights[i]=g_group_cumulative_70e4c[i];
        memcpy(v->bounds[i],g_render_visible_bounds_70e6c[i],6);
    }
    v->trig=(const int16_t *)g_engine_interface.opaque_010[1];
    /* 03A50 visits active prefixes; allocation capacities alone would expose
     * stale render status in dormant slots. Never silently clamp the view. */
    if(g_configuration_word_713a8>g_configuration_word_713b4 || g_configuration_word_713a0>g_configuration_word_71432 || g_configuration_word_713b6>g_configuration_word_713ba)return 0;
    v->pools[0]=g_normal_actor_pool;v->limits[0]=g_configuration_word_713a8;v->strides[0]=0x134;
    v->pools[1]=g_middle_actor_pool;v->limits[1]=g_configuration_word_713a0;v->strides[1]=0xec;
    v->pools[2]=g_alternate_actor_pool;v->limits[2]=g_configuration_word_713b6;v->strides[2]=0x94;v->partner_limit=g_configuration_word_713ba;
    v->resources=g_actor_resources;v->sprite_cells=&g_actor_link_rows[0][0];
    v->cell_order=(const signed char *)&g_eng1_grid_query_coefficient_prefix_5e0d0[22];
    for(i=0;i<32;i++){uint16_t key=g_actor_token_references[i][1];v->palette_cache.keys[i]=key;if(key!=65535)v->palette_cache.assigned_mask|=1u<<i;}
    v->frame=g_dispatch_frame_current_71ec4;v->primitive=(const unsigned char *)(uintptr_t)g_frame_global_73484;
    v->floor_matrix=g_5ce50;
    v->corners=g_header_pointer_70d50;v->mesh_colors=g_mesh_colors_6f4e8;v->paired_gate=g_frame_setup_gate_72868;
    {extern short g_actor_stage_table_5a848[];v->sprite_trig=g_actor_stage_table_5a848;}
    /* Screen-projected FT4/floor paths have no slot114 owner notification.
     * Fail closed for all observed submissions while such a live path exists. */
    for(i=0;i<3;i++)if(v->pools[i]){unsigned j;for(j=0;j<v->limits[i];j++){
        const unsigned char *p=v->pools[i]+j*v->strides[i];uint32_t flags;uint16_t kind;
        memcpy(&flags,p+0x54,4);memcpy(&kind,p+0x2e,2);
        if(kind&&(flags&0x60000000u)&&(p[0x23]==5||(flags&8)))v->unsafe_submissions=1;
    }}
    v->tilemap=g_header_pointer_70d44;v->backdrop.color=g_frame_global_70cf8;v->backdrop.clut=g_tile_texture_word_73480;
    /* Compare the actual copied callback binding, including the verified
     * data bridge's source dispatch entry. Row1 binds42320, row11 binds2FA0;
     * this is callback identity, not a current-level-number assumption. */
    if(g_frame_global_70d24 && g_frame_global_70d24==(uintptr_t)eng1_profile_rows_5df08[1].pointer_00c){
        v->backdrop.kind=1;v->backdrop.scroll_x=g_camera_x_70ca0>>2;
        v->backdrop.scroll_y=(int32_t)((uint32_t)g_camera_y_70ca4-0x250u)/3;
    }else if(g_frame_global_70d24 && g_frame_global_70d24==(uintptr_t)eng1_profile_rows_5df08[11].pointer_00c){
        v->backdrop.kind=2;v->backdrop.scroll_x=g_camera_x_70ca0/8;v->backdrop.scroll_y=g_camera_y_70ca4/4-(context[0]==11?64:0);
    }else if(g_frame_global_70d24 && g_frame_global_70d24==(uintptr_t)eng1_profile_rows_5df08[3].pointer_00c){
        /* E400: signed truncating division, not arithmetic shift. */
        v->backdrop.kind=3;v->backdrop.scroll_x=g_camera_x_70ca0/4;v->backdrop.scroll_y=g_camera_y_70ca4/4-0x30;
    }else if(g_frame_global_70d24 && g_frame_global_70d24==(uintptr_t)eng1_profile_rows_5df08[5].pointer_00c){
        /* 36C40: SAR2 X; low-DWORD wrap before signed /5 Y. */
        v->backdrop.kind=4;v->backdrop.scroll_x=g_camera_x_70ca0>>2;v->backdrop.scroll_y=(int32_t)((uint32_t)g_camera_y_70ca4-0x250u)/5;
    }else if(g_frame_global_70d24 && g_frame_global_70d24==(uintptr_t)eng1_profile_rows_5df08[9].pointer_00c){
        v->backdrop.kind=5;v->parallax_x=g_camera_x_70ca0;v->parallax_color=g_frame_global_73488;
    }else if(g_frame_global_70d24 && g_frame_global_70d24==(uintptr_t)eng1_profile_rows_5df08[6].pointer_00c){
        /* 1EFA0 owns two gated 1EFE0 screen sprites, not a2FF0 tile grid. */
        v->backdrop.kind=6;v->parallax_x=g_camera_x_70ca0;v->backdrop.color=g_frame_global_70cf4;
    }
    return 1;
}
__declspec(dllexport) int __cdecl hercules_scene_producers_v1(uint32_t bytes,SceneProducerView *v)
{
    unsigned i;if(bytes!=sizeof(*v)||!v)return 0;memset(v,0,sizeof(*v));v->version=3;v->size=sizeof(*v);
    v->cells=&g_actor_link_rows[0][0];v->cell_order=(const signed char *)&g_eng1_grid_query_coefficient_prefix_5e0d0[22];
    v->window_cells=g_frame_upload_coordinates_734a0;v->window_pending=(const uint32_t *)&g_frame_upload_pending_6ee7c;
    v->palette=g_frame_owner_7348c;v->staging=g_frame_owner_72870;v->palette_owner=&g_frame_owner_7348c;v->staging_owner=&g_frame_owner_72870;
    v->resources=g_actor_resources;v->resource_count=81;
    for(i=0;i<32;i++)v->keys[i]=g_actor_token_references[i][1];
    v->effect_head=(const uint32_t *)&g_frame_actor_list_734f8;v->seed=g_frame_seed_words_4d818;v->seed_count=32;v->seed_key=0x7641;return 1;
}
