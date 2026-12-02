/* ENG1 Hydra actor references, written by1bc20/1c220/1dbc0.
 * Each native DWORD receives a real NStype actor pointer; the complete
 * HIGHLOW census has no readers. These are three independent pointer
 * cells, not a pointer array or a claim about actor allocation capacity.
 * Loader-zero. Evidence: F1_round10_07_hydra_actor_refs.json. */
typedef struct NStype NStype;
NStype *g_6f474;
NStype *g_6f478;
NStype *g_6f47c;
