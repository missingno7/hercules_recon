/* Behavioral ENG1 startup/frame data reconstruction.
 * Derived from the read-only ENG1.DLL named in the accompanying README.
 * Non-null relocated cells use external target-RVA symbols; no fixed preferred
 * base addresses or fabricated pointee storage are emitted.
 */
#include "configuration_control_cells.h"
#include "data_layouts.h"
/* Frame clear colour, 0x734f0: three bytes stored one by one, red and green
 * loaded as one DWORD at 0x5e00. Declared alike in every unit that uses it. */
typedef struct Eng1FrameColor { unsigned char r, g, b, cd; } Eng1FrameColor;
extern Eng1FrameColor g_frame_global_734f0;

typedef unsigned char eng1_u8;
typedef unsigned short eng1_u16;
typedef unsigned long eng1_u32;
typedef char eng1_requires_32bit_pointer[(sizeof(void *) == 4) ? 1 : -1];
typedef char eng1_requires_32bit_ulong[(sizeof(eng1_u32) == 4) ? 1 : -1];

extern unsigned char eng1_frame_target_002fa0[];
extern unsigned char eng1_frame_target_00e400[];
extern unsigned char eng1_frame_target_01efa0[];
extern unsigned char eng1_frame_target_036c40[];
extern unsigned char eng1_frame_target_03c600[];
extern unsigned char eng1_frame_target_042320[];
extern unsigned char eng1_frame_target_04f220[];
extern unsigned char eng1_frame_target_04f258[];
extern unsigned char eng1_frame_target_04f260[];
extern unsigned char eng1_frame_target_04f350[];
extern unsigned char eng1_frame_target_04f358[];
extern unsigned char eng1_frame_target_04f360[];
extern unsigned char eng1_frame_target_058860[];
extern unsigned char eng1_frame_target_058870[];
extern unsigned char eng1_frame_target_058878[];
extern unsigned char eng1_frame_target_05a018[];
extern unsigned char eng1_frame_target_05a028[];
extern unsigned char eng1_frame_target_05a030[];
extern unsigned char eng1_frame_target_05a7c0[];
extern unsigned char eng1_frame_target_05a7cc[];
extern unsigned char eng1_frame_target_05a7d8[];
extern unsigned char eng1_frame_target_05a7e4[];
extern unsigned char eng1_frame_target_05a7f0[];
extern unsigned char eng1_frame_target_05a7fc[];
extern unsigned char eng1_frame_target_05a808[];
extern unsigned char eng1_frame_target_05a814[];
extern unsigned char eng1_frame_target_05a824[];
extern unsigned char eng1_frame_target_05cdec[];
extern unsigned char eng1_frame_target_05cdf4[];
extern unsigned char eng1_frame_target_05cdf8[];
extern unsigned char eng1_frame_target_05e1e4[];
extern unsigned char eng1_frame_target_05e1ec[];
extern unsigned char eng1_frame_target_05e1f4[];
extern unsigned char eng1_frame_target_05e1fc[];
extern unsigned char eng1_frame_target_05e204[];
extern unsigned char eng1_frame_target_05e20c[];
extern unsigned char eng1_frame_target_05e214[];
extern unsigned char eng1_frame_target_05e21c[];
extern unsigned char eng1_frame_target_05e224[];
extern unsigned char eng1_frame_target_05e22c[];
extern unsigned char eng1_frame_target_061738[];
extern unsigned char eng1_frame_target_061778[];
extern unsigned char eng1_frame_target_061780[];
extern unsigned char eng1_frame_target_0630e4[];
extern unsigned char eng1_frame_target_0630f8[];
extern unsigned char eng1_frame_target_063108[];
extern unsigned char eng1_frame_target_0685d8[];
extern unsigned char eng1_frame_target_0685f8[];
extern unsigned char eng1_frame_target_068600[];
extern unsigned char eng1_frame_target_06b158[];
extern unsigned char eng1_frame_target_06b168[];
extern unsigned char eng1_frame_target_06b178[];

#include "pointee_views.h"
#include "descriptor_pointees.inc"
#include "frame_data_callback_records.inc"
#include "frame_data_asset_flag_tables.inc"

typedef char eng1_descriptor_row_size[(sizeof(Eng1FrameDescriptorRow24) == 24) ? 1 : -1];
Eng1FrameDescriptorRow24 eng1_descriptor_rows_5a690[12] = {
    { &eng1_frame_target_05a824[0], 0x000ea000UL, 0x00000000UL, &eng1_frame_target_05cdf8[0], &eng1_frame_target_05cdec[0], &eng1_frame_target_05cdf4[0] }, /* row 0, RVA 0x05a690 */
    { &eng1_frame_target_05a814[0], 0x00103000UL, 0x00000000UL, &eng1_frame_target_068600[0], &eng1_frame_target_0685d8[0], &eng1_frame_target_0685f8[0] }, /* row 1, RVA 0x05a6a8 */
    { 0, 0x00000000UL, 0x00000000UL, 0, 0, 0 }, /* row 2, RVA 0x05a6c0 */
    { &eng1_frame_target_05a808[0], 0x00106800UL, 0x00000000UL, &eng1_frame_target_04f260[0], &eng1_frame_target_04f220[0], &eng1_frame_target_04f258[0] }, /* row 3, RVA 0x05a6d8 */
    { &eng1_frame_target_05a7fc[0], 0x00131000UL, 0x00000000UL, &eng1_frame_target_04f360[0], &eng1_frame_target_04f350[0], &eng1_frame_target_04f358[0] }, /* row 4, RVA 0x05a6f0 */
    { &eng1_frame_target_05a7f0[0], 0x000fc800UL, 0x00000000UL, &eng1_frame_target_061780[0], &eng1_frame_target_061738[0], &eng1_frame_target_061778[0] }, /* row 5, RVA 0x05a708 */
    { &eng1_frame_target_05a7e4[0], 0x000f0800UL, 0x00000000UL, &eng1_frame_target_058878[0], &eng1_frame_target_058860[0], &eng1_frame_target_058870[0] }, /* row 6, RVA 0x05a720 */
    { &eng1_frame_target_05a7d8[0], 0x000cc000UL, 0x00000000UL, &eng1_frame_target_05a030[0], &eng1_frame_target_05a018[0], &eng1_frame_target_05a028[0] }, /* row 7, RVA 0x05a738 */
    { 0, 0x00000000UL, 0x00000000UL, 0, 0, 0 }, /* row 8, RVA 0x05a750 */
    { &eng1_frame_target_05a7cc[0], 0x000f7000UL, 0x00000000UL, &eng1_frame_target_063108[0], &eng1_frame_target_0630e4[0], &eng1_frame_target_0630f8[0] }, /* row 9, RVA 0x05a768 */
    { 0, 0x00000000UL, 0x00000000UL, 0, 0, 0 }, /* row 10, RVA 0x05a780 */
    { &eng1_frame_target_05a7c0[0], 0x000df800UL, 0x00000000UL, &eng1_frame_target_06b178[0], &eng1_frame_target_06b158[0], &eng1_frame_target_06b168[0] }, /* row 11, RVA 0x05a798 */
};
/* Prefix through observed context/config ID 11; total count remains unproved. */

typedef char eng1_profile_row_size[(sizeof(Eng1ProfileRow28) == 28) ? 1 : -1];
Eng1ProfileRow28 eng1_profile_rows_5df08[12] = {
    { { 0x00U, 0x00U, 0x00U, 0x00U, 0x02U, 0x00U, 0x00U, 0x07U, 0x1eU, 0x05U, 0x00U, 0x00U }, 0, &eng1_frame_target_05e22c[0], 0x00000000UL, 0x00000000UL }, /* row 0 */
    { { 0x00U, 0x00U, 0x00U, 0x00U, 0x02U, 0x00U, 0x00U, 0x08U, 0x1eU, 0x05U, 0x00U, 0x00U }, &eng1_frame_target_042320[0], &eng1_frame_target_05e224[0], 0x00000000UL, 0x00000000UL }, /* row 1 */
    { { 0xffU, 0xffU, 0xffU, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U }, 0, &eng1_frame_target_05e21c[0], 0x00000000UL, 0x00000000UL }, /* row 2 */
    { { 0x00U, 0x40U, 0x80U, 0x00U, 0x02U, 0x00U, 0x00U, 0x07U, 0x1eU, 0x03U, 0x00U, 0x00U }, &eng1_frame_target_00e400[0], &eng1_frame_target_05e214[0], 0x00000000UL, 0x00000000UL }, /* row 3 */
    { { 0xffU, 0xffU, 0xffU, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x1eU, 0x05U, 0x00U, 0x00U }, 0, &eng1_frame_target_05e20c[0], 0x00000000UL, 0x00000000UL }, /* row 4 */
    { { 0x00U, 0x00U, 0x00U, 0x00U, 0x02U, 0x00U, 0x00U, 0x06U, 0x1eU, 0x05U, 0x00U, 0x00U }, &eng1_frame_target_036c40[0], &eng1_frame_target_05e204[0], 0x00000000UL, 0x00000000UL }, /* row 5 */
    { { 0x3fU, 0x53U, 0x6fU, 0x01U, 0x02U, 0x00U, 0x00U, 0x08U, 0x00U, 0x00U, 0x00U, 0x00U }, &eng1_frame_target_01efa0[0], &eng1_frame_target_05e1fc[0], 0x00000000UL, 0x00000000UL }, /* row 6 */
    { { 0x00U, 0x00U, 0x00U, 0x02U, 0x02U, 0x00U, 0x00U, 0x07U, 0x00U, 0x00U, 0x00U, 0x00U }, 0, &eng1_frame_target_05e1f4[0], 0x00000000UL, 0x00000000UL }, /* row 7 */
    { { 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x1eU, 0x05U, 0x00U, 0x00U }, 0, &eng1_frame_target_05e21c[0], 0x00000000UL, 0x00000000UL }, /* row 8 */
    { { 0x00U, 0x00U, 0x00U, 0x00U, 0x02U, 0x00U, 0x00U, 0x08U, 0x1eU, 0x05U, 0x00U, 0x00U }, &eng1_frame_target_03c600[0], &eng1_frame_target_05e1ec[0], 0x00000000UL, 0x00000000UL }, /* row 9 */
    { { 0xffU, 0xffU, 0xffU, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U, 0x00U }, 0, &eng1_frame_target_05e21c[0], 0x00000000UL, 0x00000000UL }, /* row 10 */
    { { 0x00U, 0x20U, 0x00U, 0x00U, 0x02U, 0x00U, 0x00U, 0x07U, 0x1eU, 0x05U, 0x00U, 0x00U }, &eng1_frame_target_002fa0[0], &eng1_frame_target_05e1e4[0], 0x00000000UL, 0x00000000UL }, /* row 11 */
};
/* Twelve initialized rows observed; signed unchecked index does not prove capacity. */

/* Access-width data cells. Zero-initialized declarations represent loader-zero
 * storage only; they do not assert a common original aggregate or source unit.
 */
eng1_u32 g_dispatch_entry_state_6fcec;
eng1_u8 g_dispatch_startup_gate_6fce8;
eng1_u32 g_dispatch_callback_flag_71ec0;
eng1_u8 *g_title_draw_buffer;
eng1_u8 *g_dispatch_frame_base_71ec8;

/* Selected byte 71860 is owned by actor_pipeline_storage_71440. */
eng1_u16 g_object_normal_capacity, g_actor_middle_capacity, g_pool_config_alternate_capacity;
eng1_u16 g_low_normal_start, g_actor_normal_low_cursor;
eng1_u16 g_middle_low_base, g_title_actor_middle_low_cursor;
eng1_u16 g_title_alternate_low_start, g_pool_alternate_low_cursor;
eng1_u16 g_object_normal_split, g_sprite_next_high_normal;
eng1_u16 g_pool_middle_high_base, g_actor_high_middle_cursor;
eng1_u16 g_title_object_alternate_high_start, g_pool_high_alt_cursor;
eng1_u16 g_object_pool_value_14, g_obj_action_group_count;
eng1_u32 g_actor_pool_normal_kinds, g_title_object_normal_callbacks;
eng1_u32 g_actor_pool_middle_types, g_middle_dispatch;
eng1_u32 g_object_alternate_kinds, g_pool_alternate_dispatch;
eng1_u32 g_object_config_value_30, g_config_fn_34;
eng1_u32 g_sprite_pool_value_38, g_actor_spatial_types;
eng1_u32 g_actor_config_44;
eng1_u32 g_context_default_dword_721a8, g_context_default_dword_72190;

/* Frame allocation owner/pointer cells. The actor-pool cells at 0x72860,
 * 0x73494 and 0x734e0 are deliberately omitted and have another owner.
 */
void *g_frame_owner_70c80, *g_frame_owner_7348c;
void *g_frame_owner_72870, *g_frame_owner_734e8;
eng1_u32 g_frame_global_70c54;
eng1_u16 g_frame_word_6ee84;
eng1_u32 g_frame_global_70d24, g_frame_global_70ce8;
eng1_u32 g_frame_global_70cec, g_frame_global_70cf4;
eng1_u32 g_2df40, g_frame_global_734f4;
Eng1FrameColor g_frame_global_734f0;
eng1_u8 g_frame_global_73498;

/* NUL-terminated string portion at 0x58ac8, kept separate from following bytes. */
eng1_u8 g_dispatch_diagnostic_58ac8[45] = {
    0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU,
    0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU,
    0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x2dU, 0x0aU, 0x00U
};
