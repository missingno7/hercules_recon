/* Object-pool communals. In TITLE their native addresses fall between
   the interface and memory-card groups, so this C data unit links after
   the card code and before the interface. Exact source owner unknown. */
typedef struct TitleDisp8 {
    void (*fn_00)(void *p), (*fn_04)(void *p);
} TitleDisp8;
typedef struct TitleDisp12 {
    void (*fn_00)(void *p), (*fn_04)(void *p), (*fn_08)(void *p);
} TitleDisp12;
typedef struct Rec8 { unsigned long d0; unsigned char b4,b5,b6,b7; } Rec8;
typedef struct TitleCfg { int a_00,b_04,c_08; unsigned char d_0c; } TitleCfg;

/* Layout-chosen names for the pool group at 2bf28..2c143. The fields
   follow the assignments at 0x95d0 and the three allocator walks. VC5
   emits the tentatives by identifier hash. Config suffixes are row offsets. */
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

/* Fresh historical compiler must agree with the native record strides. */
typedef char cfg_size[(sizeof(TitleCfg)==16)?1:-1];
typedef char disp8_size[(sizeof(TitleDisp8)==8)?1:-1];
typedef char disp12_size[(sizeof(TitleDisp12)==12)?1:-1];
