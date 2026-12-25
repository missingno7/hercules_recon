/* Behavioral reconstruction for ENG1.DLL RVA 0x156a0.
 * The function stays RVA-labelled because its gameplay role and source unit
 * remain unproved. Its two state-update callees have separate identities.
 */
#include "../shared/engine_interface.h"
#include "setup_shared_state.h"
extern long g_hit_result_72008;
#include "actor_control_cells.h"

typedef unsigned char eng1_sim_u8;
typedef unsigned short eng1_sim_u16;
typedef unsigned long eng1_sim_u32;

extern eng1_sim_u32 eng1_sim_state_72110;
extern eng1_sim_u32 eng1_sim_state_72170;
extern eng1_sim_u16 eng1_sim_state_72108;
extern eng1_sim_u16 eng1_sim_state_6feb4;
extern void *g_title_frame_main_pool;

/* Separate unresolved behavioral dependencies; do not replace with no-ops. */
extern void __cdecl eng1_native_code_target_0015780(void); /* RVA 0x15780 */
extern void __cdecl dispatch_local_12620(void); /* RVA 0x12620 */

typedef struct PlayerActor PlayerActor;
typedef struct PlayerCommand { short opcode, operand; } PlayerCommand;
struct PlayerActor {
    long x, y, z;
    unsigned char unknown_0c[0x21-0x0c];
    signed char depth;
    unsigned char category, mode;
    unsigned char unknown_24[0x30-0x24];
    short ticks, phase;
    unsigned short sprite, count, profile, scale;
    unsigned char unknown_3c[0x4a-0x3c];
    unsigned short alpha;
    long parameter;
    unsigned long flags, render_flags;
    long record_offset;
    void *entries;
    PlayerActor *child;
    PlayerCommand *program;
    unsigned char unknown_68[0x94-0x68];
    unsigned char facing, facing_y, facing_z, unknown_97;
    short unknown_98, unknown_9a;
    long prev_x, prev_y, prev_z;
    long motion_x, velocity_x, rate_x, unknown_b4;
    long motion_y, velocity_y, rate_y, unknown_c4;
    unsigned char unknown_c8[0xec-0xc8];
    unsigned char lifetime, lifetime_flag;
};
typedef struct PlayerContext {
    signed char level, sublevel;
    unsigned char unknown_02, action;
    unsigned char unknown_04[8];
    unsigned char control;
    unsigned char unknown_0d[3];
    unsigned char option;
    unsigned char unknown_11[0x24-0x11];
    short energy[6];
    unsigned long flags;
    unsigned char unknown_34[0x5c-0x34];
    unsigned short held, pressed, unknown_60, unknown_62, unknown_64;
    unsigned char unknown_66[6];
    unsigned short key_6c, key_6e, key_70, key_72;
    unsigned char unknown_74[0x1b30-0x74];
    long transition;
} PlayerContext;
typedef struct PlayerInterface { long signature; PlayerContext *context; } PlayerInterface;
void __cdecl dispatch_local_156a0(void)
{
    if ((((PlayerContext *)g_engine_interface.context_004)->unknown_64 & 0x400) &&
        (((PlayerContext *)g_engine_interface.context_004)->flags & 0x4000))
        eng1_sim_state_72110 = 1;
    if ((((PlayerContext *)g_engine_interface.context_004)->unknown_64 & 0x100) &&
        (((PlayerContext *)g_engine_interface.context_004)->flags & 0x4000)) {
        eng1_sim_state_72110 = 1;
        ((PlayerContext *)g_engine_interface.context_004)->control = 1;
        if (!((PlayerContext *)g_engine_interface.context_004)->option)
            ((PlayerContext *)g_engine_interface.context_004)->option = 1;
    }
    if ((((PlayerContext *)g_engine_interface.context_004)->unknown_64 & 0x200) &&
        (((PlayerContext *)g_engine_interface.context_004)->flags & 0x4000)) {
        ((PlayerContext *)g_engine_interface.context_004)->control = 1;
        eng1_sim_state_72110 = 1;
        ((PlayerContext *)g_engine_interface.context_004)->option = 0;
    }
    if ((((PlayerContext *)g_engine_interface.context_004)->unknown_64 & 0x800) &&
        eng1_sim_state_72108 != 0x19 && (((PlayerContext *)g_engine_interface.context_004)->flags & 0x2000))
        eng1_sim_state_72170 = 1;
    eng1_native_code_target_0015780();
    eng1_sim_state_6feb4 = 0;
    if ((((PlayerContext *)g_engine_interface.context_004)->flags & 0x8000) &&
        (((PlayerContext *)g_engine_interface.context_004)->held & 0xa000) == 0xa000)
        ((PlayerActor *)g_title_frame_main_pool)->z = (((PlayerActor *)g_title_frame_main_pool)->z + 0x400000) & 0xff800000;
    dispatch_local_12620();
}

/* Native 0x15780. Reuses the ordinary-C candidate audited in velocity_q/c1;
 * native signed tests remain explicit on shared unsigned storage views. */
extern unsigned short g_native_word_72168;
extern long g_eng1_setup_dword_6ef64, g_eng1_setup_dword_72160;
extern short g_weapon_timers_55320[];
extern unsigned short g_eng1_alpha_552a8[], g_eng1_alpha_552d0[];
extern long g_eng1_sequence_551e8[];
extern void __cdecl dispatch_local_15670(void);
extern void __cdecl eng1_12040(void);
extern short __cdecl eng1_18c50(void);
extern long __cdecl dispatch_local_2a170(long, long, long, int);
extern void __cdecl eng1_2ff50(long);
extern void __cdecl unlink_0e4(PlayerActor *);
extern void __cdecl eng1_native_code_target_001a410(void);

void __cdecl eng1_native_code_target_0015780(void)
{
    unsigned short used, alpha;
    PlayerContext *input;
    if (((PlayerContext *)g_engine_interface.context_004)->level != 9) {
        if (eng1_sim_state_72110 || eng1_sim_state_72170) {
            input = (PlayerContext *)g_engine_interface.context_004;
            input->held &= ~(input->key_72 +
                input->key_70 + input->key_6e +
                input->key_6c + 0x40);
            input = (PlayerContext *)g_engine_interface.context_004;
            input->pressed &= ~(input->key_72 +
                input->key_70 + input->key_6e +
                input->key_6c + 0x40);
        }
        g_eng1_setup_dword_6efa0 = (g_eng1_setup_dword_6efa0 & 7) - 1;
        if ((long)g_eng1_setup_dword_6efa0 < 0) {
            ((PlayerActor *)g_collision_context)->render_flags &= ~0x800000;
            g_eng1_setup_dword_6efa0 = 0;
        }
    }
    if (((PlayerActor *)g_collision_context)->lifetime) --((PlayerActor *)g_collision_context)->lifetime;
    else ((PlayerActor *)g_collision_context)->lifetime_flag = 0;
    eng1_2ff50(dispatch_local_2a170(((PlayerActor *)g_title_frame_main_pool)->x, ((PlayerActor *)g_title_frame_main_pool)->y,
        ((PlayerActor *)g_collision_context)->z, ((PlayerActor *)g_collision_context)->profile));
    if (g_eng1_setup_word_6ef8c) --g_eng1_setup_word_6ef8c;
    if (g_eng1_setup_dword_6ef88) {
        ((PlayerActor *)g_collision_context)->render_flags &= ~0x80000000;
        eng1_sim_state_6feb4 = 0;
    } else ((PlayerActor *)g_collision_context)->render_flags |= 0x80000000;
    ((PlayerActor *)g_collision_context)->depth = ((((PlayerActor *)g_title_frame_main_pool)->z >> 16) + 0x40) >> 7;
    g_eng1_setup_clear_72140[0] = 5;
    if (((PlayerContext *)g_engine_interface.context_004)->flags & 0x20) g_eng1_setup_clear_72140[1] = 5;
    if (((PlayerContext *)g_engine_interface.context_004)->flags & 0x40) g_eng1_setup_clear_72140[2] = 5;
    if (((PlayerContext *)g_engine_interface.context_004)->flags & 0x80) g_eng1_setup_clear_72140[3] = 5;
    if (((PlayerContext *)g_engine_interface.context_004)->flags & 0x100) g_eng1_setup_clear_72140[4] = 5;
    if ((long)--g_eng1_setup_clear_72140[(signed char)g_eng1_setup_byte_6efb4] < 0)
        g_eng1_setup_clear_72140[(signed char)g_eng1_setup_byte_6efb4] = g_weapon_timers_55320[(signed char)g_eng1_setup_byte_6efb4];
#define ENG1_SETUP_HIT_RESULT_ALIAS_ACTIVE
#include "setup_hit_result_alias.h"
#undef ENG1_SETUP_HIT_RESULT_ALIAS_ACTIVE
    g_eng1_setup_dword_72008 = 1;
    if (g_eng1_setup_byte_6efb4 == 4) {
        g_eng1_setup_dword_72008 = 0;
        --g_eng1_setup_dword_6ef64;
        ((PlayerActor *)g_collision_context)->render_flags &= ~3;
        ((PlayerActor *)g_collision_context)->render_flags |= 4;
        ((PlayerActor *)g_collision_context)->alpha = g_eng1_alpha_552a8[g_eng1_setup_dword_6ef64 & 15];
        ((PlayerActor *)g_title_frame_main_pool)->lifetime = 0;
        if (g_eng1_setup_clear_72140[4] == 0) {
            --((PlayerContext *)g_engine_interface.context_004)->energy[4];
            if (((PlayerContext *)g_engine_interface.context_004)->energy[4] <= 0) {
                ((PlayerContext *)g_engine_interface.context_004)->energy[4] = 0;
                g_eng1_setup_byte_6efb4 = 0;
                dispatch_local_15670();
            }
        }
    } else if (((PlayerActor *)g_title_frame_main_pool)->lifetime) {
        g_eng1_setup_dword_72008 = 0;
        --((PlayerActor *)g_title_frame_main_pool)->lifetime;
        ((PlayerActor *)g_collision_context)->render_flags &= ~3;
        ((PlayerActor *)g_collision_context)->render_flags |= 5;
        alpha = ((PlayerActor *)g_collision_context)->alpha = g_eng1_alpha_552d0[(unsigned short)*(unsigned long *)&g_eng1_setup_word_6ef94];
        ++g_eng1_setup_word_6ef94;
        if (!alpha) dispatch_local_15670();
        if (((PlayerActor *)g_collision_context)->alpha == 0xfe) {
            ((PlayerActor *)g_collision_context)->alpha = g_eng1_alpha_552d0[(unsigned short)*(unsigned long *)&g_eng1_setup_word_6ef94];
            ++g_eng1_setup_word_6ef94;
            ((PlayerActor *)g_collision_context)->render_flags &= ~3;
            ((PlayerActor *)g_collision_context)->render_flags |= 4;
        }
    } else dispatch_local_15670();
    eng1_12040();
    if (g_eng1_setup_word_6ef90) {
        ++g_eng1_setup_word_6ef90;
        /* Native 159b6 reads a DWORD, then 159bc discards its upper WORD.
         * The typed scalar supplies exactly the observable low WORD without
         * reading beyond its reconstructed two-byte storage. */
        g_eng1_setup_dword_717b4 = g_eng1_sequence_551e8[g_eng1_setup_word_6ef90];
        if (!g_eng1_setup_dword_717b4) g_eng1_setup_word_6ef90 = 0;
    }
    used = ~g_native_word_72168;
    g_native_word_72168 = 0;
    g_eng1_setup_word_72012 &= used;
    if (g_eng1_setup_dword_7211c &&
        !(((PlayerContext *)g_engine_interface.context_004)->held & ((PlayerContext *)g_engine_interface.context_004)->key_6c))
        g_eng1_setup_dword_7211c = 0;
    if (g_eng1_setup_word_6ef80) {
        if (!(((PlayerContext *)g_engine_interface.context_004)->held & 0x40)) g_eng1_setup_word_6ef80 = 0;
        else --g_eng1_setup_word_6ef80;
    }
    if (g_eng1_setup_dword_7216c && (short)g_eng1_setup_word_72194 <= 0x80)
        g_eng1_setup_dword_7216c = 0;
    if ((signed char)--g_eng1_setup_byte_7215c < 0) g_eng1_setup_byte_7215c = 0;
    if (g_eng1_setup_dword_6efa4) --g_eng1_setup_dword_6efa4;
    if ((((PlayerContext *)g_engine_interface.context_004)->flags & 0x8000) && !g_eng1_setup_dword_7201c &&
        eng1_sim_state_72108 != 0x28 && eng1_sim_state_72108 != 0x1b) {
        if ((short)g_eng1_setup_word_72158 < 0) ++g_eng1_setup_word_72158;
        else if (((PlayerContext *)g_engine_interface.context_004)->held & 0x300) {
            ((PlayerActor *)g_collision_context)->render_flags &= ~0x800000;
            eng1_sim_state_72108 = 0x1b;
            ((PlayerActor *)g_title_frame_main_pool)->sprite = 1;
            ((PlayerActor *)g_title_frame_main_pool)->category = 1;
            g_eng1_setup_dword_7201c = 0;
            g_eng1_setup_word_72158 = 0;
            g_eng1_setup_dword_72160 = (((PlayerContext *)g_engine_interface.context_004)->held & 0x100) ? 0x80000 : 0x200000;
            ((PlayerActor *)g_title_frame_main_pool)->velocity_y = g_eng1_setup_dword_72160;
            ((PlayerActor *)g_title_frame_main_pool)->velocity_x = g_eng1_setup_dword_72160;
            ((PlayerActor *)g_title_frame_main_pool)->motion_y = 0;
            ((PlayerActor *)g_title_frame_main_pool)->motion_x = 0;
            ((PlayerActor *)g_title_frame_main_pool)->rate_y = 0x10000;
            ((PlayerActor *)g_title_frame_main_pool)->rate_x = 0x10000;
            unlink_0e4(((PlayerActor *)g_title_frame_main_pool));
            eng1_native_code_target_001a410();
            return;
        }
    }
    if (!(((PlayerContext *)g_engine_interface.context_004)->flags & 1) && !((PlayerContext *)g_engine_interface.context_004)->energy[0] &&
        !eng1_sim_state_72110) eng1_sim_state_72110 = 1;
    if (g_eng1_setup_dword_72014) {
        eng1_sim_state_72110 = 0;
        if (((PlayerContext *)g_engine_interface.context_004)->energy[0] <= 10) ((PlayerContext *)g_engine_interface.context_004)->energy[0] = 10;
    }
    if (!eng1_sim_state_72110 && !eng1_18c50() && !(((PlayerContext *)g_engine_interface.context_004)->flags & 1))
        eng1_sim_state_72110 = 1;
    ((PlayerActor *)g_title_frame_main_pool)->prev_x = ((PlayerActor *)g_title_frame_main_pool)->x;
    ((PlayerActor *)g_title_frame_main_pool)->prev_y = ((PlayerActor *)g_title_frame_main_pool)->y;
    ((PlayerActor *)g_title_frame_main_pool)->prev_z = ((PlayerActor *)g_title_frame_main_pool)->z;
    g_eng1_setup_dword_72180 = ((PlayerActor *)g_title_frame_main_pool)->velocity_x;
    g_eng1_setup_handlers_72040[eng1_sim_state_72108 & 0x7fff]();
}

