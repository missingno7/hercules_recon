/* Behavioral ENG1 simulation helpers.
 * Reconstructs native entries 0x12620 and 0x12790, using the existing strict
 * 0x29260 reset_frame_state provider and measured simulation data.
 */
#include <stddef.h>
#include "../shared/engine_interface.h"
#include "../shared/resource_record.h"
#include "interpreters.h"
#include "simulation_data_owners.h"
#include "incomplete.h"

typedef unsigned char sim_u8;
typedef unsigned short sim_u16;
typedef unsigned long sim_u32;

typedef char simulation_u32_is_four[(sizeof(sim_u32) == 4) ? 1 : -1];

extern void *g_alternate_actor_pool;
extern ActorResource g_actor_resources[];
extern sim_u32 eng1_sim_state_72174;
extern sim_u32 eng1_sim_state_72104;
extern sim_u16 eng1_sim_state_6ef40;

extern void __cdecl resource_reset(int resource_id);
extern void __cdecl resource_cancel(int resource_id);
extern void __cdecl reset_frame_state(Actor *actor);
/* Existing source providers with the measured native physical argument
 * widths: play_sound receives a WORD effect id and actor pointer. */

/* Measured source prefixes, not an inferred native capacity. Reject an
 * unsupported read at its original dependency identity without success. */
static sim_u32 simulation_resource_for_row(sim_u32 index)
{
    sim_u32 resource_id;
    if (index >= 64UL) {
        eng1_incomplete_behavior(0x53800UL,
            "simulation resource view exceeds measured64-DWORD prefix");
        return 0;
    }
    resource_id = eng1_native_data_target_0053800[index];
    if (resource_id >= 81UL) {
        eng1_incomplete_behavior(0x5cee0UL,
            "simulation resource id exceeds the measured81-row owner");
        return 0;
    }
    return resource_id;
}

/* Native 0x12790. The caller supplies an alternate row and an index. The
 * second argument is a DWORD at the physical call boundary; the normal parent
 * passes 0..7. Its return register is ignored by the only reviewed caller. */

/* Native 0x12620. Mode selection is a DWORD unsigned switch; the compiler's
 * generated switch table is ordinary codegen. The native five-entry table
 * starts at 0x1277c after the RET, padding, and hotpatch sequence. */
