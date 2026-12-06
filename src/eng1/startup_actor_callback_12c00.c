/* Ordinary-C behavioral reconstruction of the bounded ENG1 0x12c00 body and
 * its complete local helper at 0x12d10. It deliberately stops at measured
 * owners and uses explicit fail-fast dependencies outside those limits. */
#include <stddef.h>
#include "interpreters.h"
#include "resource_runtime_data.h"
#include "simulation_data_owners.h"
#include "action_spawn_27d40.h"
#include "../shared/engine_interface.h"
#include "incomplete.h"

extern void __cdecl reset_frame_state(Actor *actor);
extern Actor *__cdecl action_spawn_27d40(Actor *actor, unsigned long action);
extern int __cdecl release_actor(Actor *actor);
extern void __cdecl eng1_native_code_target_002a290(Actor *actor);
/* Native 0x12d10 pushes the actor pointer to this unresolved callee. */
extern void __cdecl eng1_native_code_target_000ef10(Actor *actor);
extern unsigned short g_eng1_config_word_pool_533c8[282];


static void __cdecl eng1_candidate_unsupported_prefix(const char *reason)
{
    eng1_incomplete_behavior(0x12c00UL, reason);
}
