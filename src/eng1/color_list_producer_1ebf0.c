#include "hydra_effect_data.h"
#include "color_transition_views.h"
#include "actor_pipeline_storage.h"
#include "../shared/engine_interface.h"

extern unsigned int __cdecl random_limit(int limit);
extern void __cdecl play_sound(unsigned short effect, void *actor);

/* ENG1:1ebf0. Services may change the actor, transition state and context.
 * Preserve their order and the late reloads. Native body recovery;
 * historical source spelling and original allocation capacities are unknown. */
void __cdecl eng1_native_code_target_01ebf0(void *object)
{
    short *selection;
    unsigned char *row;
    if (g_eng1_color_transition_state_6f4a8.previous_selection == 0xffffffffUL) {
        if (random_limit((int)g_eng1_color_transition_state_6f4a8.current_value) == 10)
            play_sound(0x19c, 0);
        return;
    }
    selection = (short *)((unsigned char *)object + 0x32);
    if (*selection == -69) {
        *selection = 9;
        switch (random_limit(2)) {
        case 0: play_sound(0x18b, 0); break;
        case 1: play_sound(0x190, 0); break;
        }
    } else {
        if (random_limit((int)g_eng1_color_transition_state_6f4a8.current_value) == 0) {
            *selection = 4;
            switch (random_limit(2)) {
            case 0: play_sound(0x18b, 0); break;
            case 1: play_sound(0x190, 0); break;
            }
        }
        if (random_limit((int)(g_eng1_color_transition_state_6f4a8.current_value * 2UL)) == 10)
            play_sound(0x19c, 0);
    }
    if (*selection < 0) return;
    /* Native indexing has no prefix guards. Data allocation capacities
     * remain a separate owner obligation; preserve the late state reloads. */
    row = g_eng1_hydra_static_data_588a8.fields.color_rows[*selection];
    ++g_actor_pipeline_storage_71440.dword_cells[0x6a0 / 4];
    g_actor_pipeline_storage_71440.dword_cells[0x6a0 / 4 +
        g_actor_pipeline_storage_71440.dword_cells[0x6a0 / 4]] =
        (unsigned long)row;
    if (g_engine_interface.context_004->tick_038 & 1) --*selection;
}
