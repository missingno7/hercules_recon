/* Behavioral reconstruction of ENG1 RVA 0x12960. */
#include "simulation_data_owners.h"
#include "incomplete.h"

typedef char eng1_call_12960_pointer_is_32[(sizeof(void *) == 4) ? 1 : -1];
typedef char eng1_call_12960_ulong_is_32[(sizeof(unsigned long) == 4) ? 1 : -1];

extern void *g_alternate_actor_pool;
extern void __cdecl initialize_alternate_actor(void *actor);

/* The native routine reads exactly eight DWORDs from this writable prefix.
 * The values are kept separate from the already-owned WORD table at 0x52b70. */
extern unsigned long g_eng1_call_12960_dword_52b50[8];
