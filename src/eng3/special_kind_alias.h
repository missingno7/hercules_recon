/* Proof-only caller rename for the shared actor-transition sources
 * (src/shared/remove_actor.c, src/shared/release_actor_repaired.c).
 * No storage is defined here; the owner is src/eng3/loader_zero_cells_5.c.
 * compile-renaming-byte-v1 checks the complete object before this alias binds. */
#define g_special_kind g_special_frame_index_value
extern signed char g_special_frame_index_value;
