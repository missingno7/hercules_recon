/* ENG1 Hydra scene-startup reset cells, initialized by1ac10.
 * Each independent DWORD has native whole-cell stores/loads; some consumers
 * inspect its low byte. Existing effect_storage.c owns the neighbouring
 * effect records and other reset cells; none is repeated here.
 * Loader-zero cells, with no claimed gaps, aggregate capacity or original
 * translation-unit identity. See evidence/F1_round10_05_hydra_scene_reset.json. */
long g_scene_countdown_6f45c;
long g_scene_wait_6f458;
long g_scene_cell_6f450;
long g_scene_cell_6f3d0;
long g_scene_cell_6f3d4;
long g_scene_state_6f3e0;
long g_scene_cell_6ffbc;
