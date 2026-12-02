/* ENG1 Vortex sequence state, initialized by44120 and consumed by44240.
 * Three independently addressed signed DWORDs: phase, previous choice and
 * countdown. The132-byte cursor701b8 ends exactly at7023c. Independent
 * actor-path70244, palette70248 and high-handler7028c owners are retained.
 * Loader-zero cells, with no claimed gaps, aggregate capacity or original
 * translation-unit identity. See evidence/F1_round10_06_vortex_states.json. */
int g_eng1_native_state_70240;
int g_eng1_native_state_7023c;
int g_eng1_native_state_70298;
