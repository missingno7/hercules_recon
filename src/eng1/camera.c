/* PC-derived ENG1 camera / host transform-setup bodies, private behavioral
 * hypothesis. No preferred addresses, storage definitions or binary dispatch. */
#include "../shared/engine_dispatch_externs.h"

extern u32 g_frame_global_734f4;
extern u32 g_frame_global_70ce8, g_frame_global_70cec;
extern u8 g_mode_table_value_70d00;
extern short g_element_width_70d14;
extern u8 g_group_count_70ece;
extern u8 *g_header_pointer_70d54, *g_header_pointer_70d58;
extern u8 *g_rebuilt_row_pointers_70dcc[];
extern u16 g_rebuilt_row_offsets_70e0c[];

/* All below are distinct observed cells or prefixes, with no storage here. */
extern long g_render_transform_70c60[8];
extern long g_camera_x_70ca0, g_camera_y_70ca4, g_camera_z_70ca8;
extern long g_camera_grid_x_70cac, g_camera_grid_y_70cb0;
extern long g_camera_grid_z_70cb4;
extern long g_camera_offset_x_70cb8, g_camera_offset_y_70cbc;
extern long g_camera_offset_z_70cc0;
extern long g_camera_prior_x_70cc4, g_camera_prior_y_70cc8;
extern long g_camera_angle_x_70cd0, g_camera_angle_y_70cd4;
extern long g_camera_center_x_70cdc, g_camera_center_y_70ce0;
extern long g_camera_focal_70ce4;
extern u8 g_camera_iterations_70cfd, g_camera_bounds_id_70cff;
extern short g_camera_adjust_x_70d02, g_camera_adjust_y_70d04;
extern short g_camera_adjust_z_70d06;
extern short g_camera_depth_low_70d0c, g_camera_depth_high_70d0e;
/* Only low16 flag bits participate; +12 is the independent selected-width
 * WORD. A native wide read does not justify overlapping DWORD storage. */
extern u16 g_camera_flags_70d10;
extern long g_camera_z_offset_70d18, g_camera_z_base_70d1c;
extern u16 g_camera_threshold_x_5e058[];
extern u16 g_camera_threshold_y_5e080[];
extern u16 g_camera_threshold_z_5e0a8[];

/* Physical caller ABI; source bounds helper uses the shared resource provider. */
extern int __cdecl dispatch_local_20ea0(void *, int, int, long);
extern void __cdecl dispatch_engine_2c9d0(u32, u32);
extern void __cdecl dispatch_engine_2c9f0(u32);

/* Ordinary unsigned intermediates specify the x86 low32 arithmetic. */
static long add32(long a, long b) { return (long)((u32)a + (u32)b); }
static long sub32(long a, long b) { return (long)((u32)a - (u32)b); }
static long mul32(long a, long b) { return (long)((u32)a * (u32)b); }
static long shift32(long a, int n) { return (long)((u32)a << n); }
static long neg32(long a) { return (long)(0UL - (u32)a); }
static long actor_long(const u8 *p, int off) { return *(const long *)(p + off); }
static long actor_coord(const u8 *p, int off)
{ return (long)(short)(actor_long(p, off) >> 16); }

static int camera_step(const u16 *table, long distance)
{
    u16 magnitude;
    int index;
    if (distance < 0) distance = neg32(distance);
    magnitude = (u16)distance;
    index = 1;
    if (table[0] < magnitude)
        /* Native pointer advances after every read, including the last one. */
        while (table[index++] < magnitude) {}
    return index - 1;
}
