/* Native ENG1 player command interpreter, 0x15d00..0x16790.
 * Reuses velocity_q/q11's complete typed 52-opcode recovery.
 * Unresolved programs and services remain ordinary external dependencies. */
#include "../shared/engine_interface.h"
#include "setup_shared_state.h"
#include "simulation_data_owners.h"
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

extern void *g_title_frame_main_pool;
extern PlayerCommand g_eng1_image_53930[79], g_eng1_program_pair_53c40[32];
extern PlayerCommand g_eng1_image_53f20[], g_eng1_image_54018[], g_eng1_image_54078[];
extern PlayerCommand g_eng1_image_541b0[], g_eng1_image_541d8[], g_eng1_image_54470[];
extern PlayerCommand g_eng1_image_547e8[10], g_eng1_image_54850[], g_eng1_image_54890[];
extern unsigned char g_dispatch_key_7286c;
extern unsigned short g_dispatch_setting_4d858, g_dispatch_word_6ee80;
extern void __cdecl dispatch_local_16790(void);
unsigned long __cdecl dispatch_local_15d00(void);
extern void __cdecl eng1_native_code_target_001a220(void), eng1_native_code_target_001a280(void), eng1_native_code_target_001a3e0(void), eng1_native_code_target_001a410(void);
extern unsigned long __cdecl dispatch_local_30010(long, long, long, unsigned short);
extern void *__cdecl spawn_at_group_300c0(long, long, long, unsigned short, long);
extern void __cdecl spawn_actor_with_owner(PlayerActor *, long, long, long, unsigned short);
extern unsigned int __cdecl random_limit(int);
extern void __cdecl title_0c4f0(unsigned long);
extern void __cdecl play_sound(unsigned short, void *);
extern void __cdecl RemoveFxIdLinks_7f8e(unsigned short, void *);

unsigned long __cdecl dispatch_local_15d00(void)
{
    short command, selector;
    PlayerActor *actor, *child;
    PlayerCommand *program;
    long index;
    --((PlayerActor *)g_title_frame_main_pool)->ticks;
    if (((PlayerActor *)g_title_frame_main_pool)->ticks >= 0) return 0;
    do {
        ++((PlayerActor *)g_title_frame_main_pool)->phase;
        actor = ((PlayerActor *)g_title_frame_main_pool);
        index = actor->phase;
        program = actor->program;
        command = program[index].opcode;
        if (command < 0) switch (command) {
        case -5:
            if (!(((PlayerContext *)g_engine_interface.context_004)->held & 0x40)) {
                actor->program = program + index + 1;
            }
            ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            break;
        case -12:
            if (!(((PlayerContext *)g_engine_interface.context_004)->held & 0x10)) {
                actor->program = program + index + 1;
            }
            ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            break;
        case -2:
            actor->program = program + index + 1;
        case -1:
            ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            break;
        case -27:
            /* Native15d9a..15dbe /161f3: a held key only restarts phase.
             * It must not also reset the tick counter here. */
            if (!(((PlayerContext *)g_engine_interface.context_004)->held & ((PlayerContext *)g_engine_interface.context_004)->key_6c))
                actor->program = program + index + 1;
            ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            break;
        case -39:
            if (!(((PlayerContext *)g_engine_interface.context_004)->held & ((PlayerContext *)g_engine_interface.context_004)->key_6c) ||
                g_eng1_setup_byte_6efb4 != 2) {
                eng1_sim_state_72108 = 0x2e;
                actor->program = g_eng1_image_541d8;
                ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
                ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
                dispatch_local_15d00();
            }
            break;
        case -4:
            actor->facing = ~actor->facing;
            ((PlayerActor *)g_collision_context)->render_flags = (((PlayerActor *)g_collision_context)->render_flags & ~0x10) |
                (((PlayerActor *)g_collision_context)->facing & 0x10);
            child = ((PlayerActor *)g_collision_context)->child;
            if (child) child->render_flags = (child->render_flags & ~0x10) |
                (((PlayerActor *)g_collision_context)->facing & 0x10);
            break;
        case -6: actor->render_flags ^= 0x10; break;
        case -7:
            if (!g_eng1_setup_dword_7201c) {
                selector = 0;
                if (actor->parameter) { --actor->parameter; selector = 10; }
                else {
                    if (dispatch_local_30010(actor->x + (actor->facing ? -0x380000 : 0x380000),
                        actor->y - 0x10000, ((PlayerActor *)g_collision_context)->z, 1)) selector = 2;
                    selector += random_limit(20);
                }
                switch (selector) {
                case 0: ((PlayerActor *)g_title_frame_main_pool)->program = ((PlayerCommand *)((unsigned char *)&g_eng1_simulation_lookup_owner_537e0 + 0xf0)); break;
                case 1: ((PlayerActor *)g_title_frame_main_pool)->program = g_eng1_image_53930; break;
                case 2: ((PlayerActor *)g_title_frame_main_pool)->program = ((PlayerCommand *)((unsigned char *)&g_eng1_simulation_lookup_owner_537e0 + 0x98)); break;
                default: ((PlayerActor *)g_title_frame_main_pool)->program = ((PlayerCommand *)((unsigned char *)&g_eng1_simulation_lookup_owner_537e0 + 0x50)); break;
                }
            } else actor->program = (g_eng1_image_53930 + 56);
            ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
            break;
        case -8:
            if (program != ((PlayerCommand *)((unsigned char *)&g_eng1_simulation_lookup_owner_537e0 + 0x50))) actor->parameter = 2;
            ((PlayerActor *)g_title_frame_main_pool)->program = ((PlayerCommand *)((unsigned char *)&g_eng1_simulation_lookup_owner_537e0 + 0x40));
            ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
            break;
        case -10:
            g_dispatch_key_7286c = 0xf8;
            g_dispatch_setting_4d858 = 0x80;
            g_dispatch_word_6ee80 = 0;
            title_0c4f0(1);
            ((PlayerContext *)g_engine_interface.context_004)->transition = 4;
            break;
        case -13: ((PlayerActor *)g_collision_context)->category = (unsigned char)program[index].operand; break;
        case -14: ((PlayerActor *)g_collision_context)->flags |= program[index].operand; break;
        case -15: ((PlayerActor *)g_collision_context)->flags &= ~program[index].operand; break;
        case -16: g_eng1_setup_word_7183c = program[index].operand; break;
        case -18: spawn_actor_with_owner(((PlayerActor *)g_collision_context), actor->x, actor->y, actor->z, program[index].operand); break;
        case -17: spawn_at_group_300c0(actor->x, actor->y, actor->z, program[index].operand, 0); break;
        case -19:
            ((PlayerActor *)g_collision_context)->render_flags |= ((PlayerActor *)g_collision_context)->program[((PlayerActor *)g_collision_context)->phase].operand;
            break;
        case -20:
            ((PlayerActor *)g_collision_context)->render_flags |= (unsigned long)(long)((PlayerActor *)g_collision_context)->program[((PlayerActor *)g_collision_context)->phase].operand << 16;
            break;
        case -21:
            ((PlayerActor *)g_collision_context)->render_flags &= ~((PlayerActor *)g_collision_context)->program[((PlayerActor *)g_collision_context)->phase].operand;
            break;
        case -22:
            ((PlayerActor *)g_collision_context)->render_flags &= ~((unsigned long)(long)((PlayerActor *)g_collision_context)->program[((PlayerActor *)g_collision_context)->phase].operand << 16);
            break;
        case -23:
            {
            PlayerActor *parent = (PlayerActor *)g_collision_context;
            PlayerActor *normal = (PlayerActor *)g_title_frame_main_pool;
            unsigned long child_flags;
            unsigned short child_sprite;
            unsigned char child_facing;
            child = parent->child;
            if (child) {
                g_eng1_setup_dword_6efa0 = 2;
                parent->render_flags |= 0x800000;
                child_flags = child->render_flags & ~4UL;
                child_sprite = *(unsigned short *)(void *)((unsigned char *)(void *)normal->program +
                    (long)normal->phase * 4 + 2);
                child->render_flags = child_flags;
                child->sprite = child_sprite;
                child_facing = parent->facing;
                child->category = 1;
                child->render_flags = (child_flags & ~0x10UL) | (child_facing & 0x10);
            }
            }
            break;
        case -24: ((PlayerActor *)g_collision_context)->x += actor->facing ? 0x100000 : -0x100000; break;
        case -25: eng1_native_code_target_001a3e0(); break;
        case -26: eng1_native_code_target_001a410(); break;
        case -40: eng1_native_code_target_001a220(); break;
        case -41: eng1_native_code_target_001a280(); break;
        case -28: command = g_eng1_setup_word_7216a; break;
        case -44: g_eng1_setup_word_6ef84 = 0; break;
        case -36: g_eng1_setup_word_6ef7c = 1; break;
        case -37: g_eng1_setup_word_6ef7c = 0; break;
        case -42: g_eng1_setup_word_72012 |= program[index].operand; break;
        case -43: g_eng1_setup_word_72012 &= ~program[index].operand; break;
        case -47:
            if ((!eng1_sim_state_72110 && (((PlayerContext *)g_engine_interface.context_004)->held & 0x80) && !actor->facing) ||
                ((((PlayerContext *)g_engine_interface.context_004)->held & 0x20) && actor->facing)) {
                actor->program = g_eng1_image_54890;
                ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
                ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            }
            break;
        case -48:
            if (!eng1_sim_state_72110 && !((((PlayerContext *)g_engine_interface.context_004)->held & 0x80) && actor->facing) &&
                !((((PlayerContext *)g_engine_interface.context_004)->held & 0x20) && !actor->facing)) {
                actor->program = g_eng1_image_54850;
                ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
                ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            }
            break;
        case -30:
            if ((((PlayerContext *)g_engine_interface.context_004)->held & ((PlayerContext *)g_engine_interface.context_004)->key_72) && !eng1_sim_state_72110) {
                g_eng1_setup_word_72194 += 0x10;
                if ((short)g_eng1_setup_word_72194 > 0xff) {
                    if (!g_eng1_setup_dword_7216c) {
                        g_eng1_setup_dword_7216c = 1;
                        play_sound(0x4029, ((PlayerActor *)g_collision_context));
                    }
                    g_eng1_setup_word_72194 = 0xff;
                }
            } else {
                actor->program = g_eng1_image_54018;
                ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
                ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
                RemoveFxIdLinks_7f8e(0x15, ((PlayerActor *)g_collision_context));
            }
            break;
        case -31:
            if (!(((PlayerContext *)g_engine_interface.context_004)->held & ((PlayerContext *)g_engine_interface.context_004)->key_6c)) {
                ((PlayerActor *)g_collision_context)->render_flags &= ~0x800000;
                g_eng1_setup_word_6ef7c = 0;
                eng1_sim_state_72108 = 0x2e;
                ((PlayerActor *)g_title_frame_main_pool)->program = g_eng1_image_541b0;
                ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
                ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            }
            break;
        case -32:
            if (!(((PlayerContext *)g_engine_interface.context_004)->held & ((PlayerContext *)g_engine_interface.context_004)->key_6c)) {
                eng1_sim_state_72108 = 0x2e;
                actor->program = g_eng1_image_54470;
                ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
                ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            }
            break;
        case -33:
            if (((PlayerContext *)g_engine_interface.context_004)->held & ((PlayerContext *)g_engine_interface.context_004)->key_70) {
                eng1_sim_state_72108 = 0xe;
                ((PlayerActor *)g_title_frame_main_pool)->program = g_eng1_image_54078;
                ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
                ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            } else {
                if (!(((PlayerContext *)g_engine_interface.context_004)->held & 0x40))
                    ((PlayerActor *)g_title_frame_main_pool)->program = program + index + 1;
                ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
            }
            break;
        case -34:
            if (((PlayerContext *)g_engine_interface.context_004)->held & 0x40) {
                eng1_sim_state_72108 = 0xb;
                actor->program = g_eng1_image_547e8;
                ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
                ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
                dispatch_local_15d00();
            } else dispatch_local_16790();
            break;
        case -35:
            if (!(((PlayerContext *)g_engine_interface.context_004)->held & ((PlayerContext *)g_engine_interface.context_004)->key_70)) {
                if (!(((PlayerContext *)g_engine_interface.context_004)->held & 0xa0)) {
                    eng1_sim_state_72108 = 0x29;
                    actor->program = g_eng1_image_53f20;
                    ((PlayerActor *)g_title_frame_main_pool)->ticks = -1;
                    ((PlayerActor *)g_title_frame_main_pool)->phase = -1;
                    dispatch_local_15d00();
                } else dispatch_local_16790();
            }
            break;
        case -29:
            if (!g_eng1_setup_dword_6ef88) play_sound(program[index].operand, ((PlayerActor *)g_collision_context));
            break;
        case -52:
            if (((PlayerContext *)g_engine_interface.context_004)->level == 3 || ((PlayerContext *)g_engine_interface.context_004)->level == 1) {
                if (g_eng1_setup_word_718e0 && (short)(actor->y >> 16) > g_eng1_setup_word_718e0) {
                    play_sound(program[index].operand, ((PlayerActor *)g_collision_context));
                    g_eng1_setup_dword_6efa8 = 3;
                } else if (g_eng1_setup_dword_6efa8 == 3) {
                    play_sound(0x401e, ((PlayerActor *)g_collision_context));
                    g_eng1_setup_dword_6efa8 = 2;
                } else if (g_eng1_setup_dword_6efa8 == 2) {
                    play_sound(0x401f, ((PlayerActor *)g_collision_context));
                    g_eng1_setup_dword_6efa8 = 1;
                } else if (g_eng1_setup_dword_6efa8 == 1) {
                    play_sound(0x4020, ((PlayerActor *)g_collision_context));
                    g_eng1_setup_dword_6efa8 = 0;
                }
            }
            break;
        case -45:
            child = ((PlayerActor *)g_collision_context)->child;
            if (child) {
                unsigned char facing;
                child->sprite = program[index].operand;
                g_eng1_setup_dword_6efa0 = 5;
                ((PlayerActor *)g_collision_context)->render_flags |= 0x800000;
                child->render_flags = 0x4000605;
                facing = ((PlayerActor *)g_collision_context)->facing;
                child->category = 1;
                child->render_flags |= facing & 0x10;
                if ((child->sprite == 0x1df || child->sprite == 0x1e0) &&
                    (((PlayerContext *)g_engine_interface.context_004)->level == 3 || ((PlayerContext *)g_engine_interface.context_004)->level == 1) &&
                    g_eng1_setup_word_718e0 &&
                    (short)(((PlayerActor *)g_title_frame_main_pool)->y >> 16) > g_eng1_setup_word_718e0 - 8)
                    ((PlayerActor *)g_collision_context)->render_flags &= ~0x800000;
            }
            break;
        case -46:
            if (((PlayerActor *)g_collision_context)->child) ((PlayerActor *)g_collision_context)->render_flags &= ~0x800000;
            break;
        case -49: g_eng1_setup_word_6ef98 = program[index].operand; break;
        case -50:
            g_eng1_setup_word_6ef9c =
                (g_eng1_setup_dword_6ef9c + (program == g_eng1_program_pair_53c40 ? 0x10 : -0x10)) & 0x3ff;
            break;
        case -38: g_eng1_setup_word_6ef90 = 1; break;
        case -11: ((PlayerContext *)g_engine_interface.context_004)->action = ((PlayerContext *)g_engine_interface.context_004)->control == 0 ? 0x22 : 0x21; break;
        case -9: ((PlayerContext *)g_engine_interface.context_004)->action = 0x31; break;
        case -51: ((PlayerContext *)g_engine_interface.context_004)->action = 2; break;
        case -3: return 1;
        }
    } while (command < 0);
    ((PlayerActor *)g_title_frame_main_pool)->sprite = command;
    ((PlayerActor *)g_title_frame_main_pool)->ticks = ((PlayerActor *)g_title_frame_main_pool)->program[((PlayerActor *)g_title_frame_main_pool)->phase].operand;
    return 0;
}

