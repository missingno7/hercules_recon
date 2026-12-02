/* Measured ENG1 cluster and actor-handler loader-zero cells.
 * Native anchors establish storage identity; declarations claim only the
 * observed pointer/scalar widths and the six-WORD bounds output. */
#include "actor_region.h"
#include "cluster_view.h"

ClusterActor *g_cluster_actor_6fe3c;
ClusterActor *g_cluster_origin_6fe24;
long g_cluster_tick_6fe30;
long g_cluster_bosses_6fde8;
long g_cluster_count_6fe20;
long g_cluster_hit_6fe10;
long g_cluster_effect_6fde0;
Actor *g_eng1_native_actor_701a0;
long g_eng1_native_vector_701a8[3];

/* ENG1 0x6fe4c: One directly addressed DWORD cleared at cluster initialization. It is not ownership of the adjacent three DWORDs or a guessed array.
 * Exact 4-byte loader-zero cell; no adjacent capacity claimed. */
long g_cluster_unknown_6fe4c;
