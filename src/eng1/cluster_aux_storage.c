/* Loader-zero cluster cells independently addressed by original instructions.
 * Eight group records are the observed initialization loop, not a capacity proof. */
#include "cluster_view.h"
ClusterGroup g_cluster_groups_6fd00[8];
ClusterState g_cluster_left_6fdf0,g_cluster_right_6fdfc;
long g_cluster_camera_shake_6fe1c,g_cluster_unknown_6fe28,g_cluster_once_6fe14;
long *g_cluster_script_start_6fe0c,*g_cluster_script_cursor_6fcf0;

/* Native2114e initializes DWORD6fde4 to500;21210/21218 decrement it.
 * Independent DWORD owners6fde0 and6fde8 bound this loader-zero timer. */
long g_cluster_spawn_timer_6fde4;
