/* PC ENG1:2da90 traversal only. The actual2df20 mesh emitter remains external.
 * This record is an observed caller/callee view, not an original struct name. */
#include <string.h>
#include "mesh_visit.h"

extern long g_render_transform_70c60[8];
extern long g_camera_x_70ca0, g_camera_z_70ca8, g_camera_z_base_70d1c;
extern short g_element_width_70d14;
extern u8 g_group_count_70ece, g_mode_table_value_70d00;
extern u8 *g_header_pointer_70d54, *g_header_pointer_70d58;
extern u8 *g_rebuilt_row_pointers_70dcc[];
extern u16 g_rebuilt_row_offsets_70e0c[], g_group_cumulative_70e4c[];
extern u32 g_frame_global_70d24;
extern u8 g_frame_config_5df08[];
extern long g_render_identity_5ce28[8];
extern short g_render_visible_bounds_70e6c[][3];
extern int __cdecl dispatch_local_2df20(Eng1MeshVisit *, int);

static long mesh_add(long a,long b) {return (long)((u32)a+(u32)b);}
static long mesh_sub(long a,long b) {return (long)((u32)a-(u32)b);}
static long mesh_mul(long a,long b) {return (long)((u32)a*(u32)b);}
static long mesh_shift(long a,int n) {return (long)((u32)a<<n);}
/* The original CDQ + AND-bias + SAR implements signed division toward0. */
static long mesh_div_pow2(long a,int n)
{return mesh_add(a,a<0 ? (1L<<n)-1 : 0) >> n;}

#include "data_views.h"
