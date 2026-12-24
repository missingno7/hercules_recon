/* Behavioral TITLE data provider. This is provisional source, not
 * recovery acceptance. Native storage starts loader-zero; ordinary typed C
 * definitions supply only observed cells/prefixes. Extent uncertainty is in
 * evidence/title_behavioral_data.json; no native placement is requested. */
#include "../title_screen.h"

typedef struct TitlePair8 { unsigned int a_00, b_04; } TitlePair8;
typedef struct TitleTabEntry { unsigned short a_00, b_02; } TitleTabEntry;
typedef struct TitleCell {
    unsigned short mask_00, w_02;
    unsigned short next_04[4];
} TitleCell;
typedef struct TitleRec64 {
    unsigned long unknown_00, unknown_04;
    short id_08, unknown_0a, word_0c, unknown_0e;
    long unknown_10, unknown_14, unknown_18, unknown_1c;
    long unknown_20, unknown_24;
    unsigned char unknown_28[8];
    TitleObject *owner_30;
    unsigned long flags_34;
    long unknown_38;
    unsigned long active_3c;
} TitleRec64;
typedef struct TitleDisp8 {
    void (*fn_00)(void *p), (*fn_04)(void *p);
} TitleDisp8;
typedef struct TitleDisp12 {
    void (*fn_00)(void *p), (*fn_04)(void *p), (*fn_08)(void *p);
} TitleDisp12;
typedef struct Rec8 { unsigned long d0; unsigned char b4,b5,b6,b7; } Rec8;
typedef struct TitleCfg { int a_00,b_04,c_08; unsigned char d_0c; } TitleCfg;

/* Native tally 1ca55 writes one and 1d0fb reads a full DWORD. No current
 * private array covers this distinct minimum cell at the end of its region. */
int g_2b36c;
/* Pair prefix to the next independently used pointer at 0x2bb20.
 * 128 is provisional capacity; the native writer itself has no bounds check. */
TitlePair8 g_2b720[128];
TitlePair8 *g_render_pair_cursor;
char *g_2bb24;
int *g_2bb28;
/* Password actor e8cd stores a full DWORD at 2bb38; input boot166e6 reads
 * its low byte. Keep four-byte storage despite the narrower consumer. */
#include "../title_menu_result.h"
TitleMenuResult g_menu_result;

unsigned short g_sprite_next_high_normal;
unsigned short g_pool_high_alt_cursor;
unsigned short g_low_normal_start;
unsigned short g_obj_action_group_count;
unsigned short g_title_alternate_low_start;
unsigned short g_object_pool_value_14;
unsigned short g_pool_middle_high_base;
unsigned short g_object_normal_split;
unsigned short g_middle_low_base;
unsigned short g_actor_high_middle_cursor;
unsigned short g_object_normal_capacity;
unsigned short g_title_object_alternate_high_start;
unsigned short g_title_actor_middle_low_cursor;
unsigned short g_pool_config_alternate_capacity;
unsigned short g_actor_normal_low_cursor;
unsigned short g_pool_alternate_low_cursor, g_actor_middle_capacity;
TitleDisp12 *g_title_object_normal_callbacks;
TitleDisp8 *g_middle_dispatch, *g_pool_alternate_dispatch;
TitleCfg *g_actor_pool_normal_kinds;
Rec8 *g_actor_pool_middle_types, *g_object_alternate_kinds;
/* Only table+0x34 has a supported function-pointer view; the other writes
 * copy opaque DWORDs from the recovered configuration row. */
unsigned long g_object_config_value_30;
unsigned long g_sprite_pool_value_38;
unsigned long g_actor_spatial_types;
unsigned long g_actor_config_44;
void (**g_config_fn_34)(void *p);
int g_sprite_state_2bf7c, g_state_2bff4, g_title_unknown_2bff8, g_state_2bffc;
/* Neighbor-bounded prefix, count is supplied by 0x95d0's configuration row. */
long *g_sprite_action_groups[20];
/* 0x95d0 clears the first byte. The next communal starts 0x80 bytes
   later in TITLE and in ENG3 (41060..410e0). Capacity inferred. */
unsigned char g_obj_buffer_2c000[0x80];
unsigned char g_actor_slot_states[18];
/* Count + replay pointers. Native next independent object is at 0x2c144;
 * 41 dwords is a provisional maximum prefix, not established full capacity. */
long g_obj_deferred_updates[41];

/* One three-int view; consumer scalar names must be rebound to [1]/[2]. */
int g_2cbe0[3];
/* These each have a separate four-byte load in 18bf0 and begin outside
 * both the center prefix and the existing g_sprite_sequences pointer. */
unsigned int *g_2cbec;
char *g_sprite_sequences;
unsigned char *g_sprite_uv_coords;
signed char g_sprite_frame_limit, g_special_frame_index;
int g_previous_callback, g_2cc60, g_2cc64, g_2cc68;
int g_fx_pan_delta, g_fx_left_gain, g_sound_pan_right, g_pan_depth, g_fx_depth_gain, g_effect_scaled_left, g_fx_right_level_squared;
/* 0x5080 visits 24 records; 0x4fe0 initializes 256 twelve-byte cells. */
TitleRec64 g_2cca0[24];
TitleTabEntry g_sprite_clut_cache[32];
TitleObject *g_title_frame_main_pool;
void *g_title_frame_loading_slot;
int g_display_draw_flag;
void *g_sprite_upload_staging;
TitleCell g_render_cells[256];
void *g_2df40, *g_2df44;
TitleObject *g_sprite_projection_list;
void *g_2df4c;
unsigned char g_title_palette_dirty;
unsigned short g_cell_uploads[32];
void *g_2dfa0;
TitleObject *g_2dfa4;
void *g_sprite_buffer_2dfa8;
unsigned char g_default_palette;
char *g_normal_pool_start;
TitleObject *g_objects_800;

/* Fresh historical compiler must agree with the native record strides. */
typedef char pair_size[(sizeof(TitlePair8)==8)?1:-1];
typedef char cell_size[(sizeof(TitleCell)==12)?1:-1];
typedef char rec_size[(sizeof(TitleRec64)==64)?1:-1];
typedef char cfg_size[(sizeof(TitleCfg)==16)?1:-1];
typedef char disp8_size[(sizeof(TitleDisp8)==8)?1:-1];
typedef char disp12_size[(sizeof(TitleDisp12)==12)?1:-1];
