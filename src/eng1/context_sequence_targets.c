/* ENG1 context-sequence destination 0x44120. The 0x70xxx/0x71xxx globals are
 * named by observed RVAs where no current owner exists. Calls and state reloads
 * follow the native contribution order. */
#include "../shared/engine_interface.h"
#include "setup_shared_state.h"

typedef struct Actor { long x, y, z; } Actor;
typedef struct Callback8 { void (*initialize)(Actor *); void (*update)(Actor *); } Callback8;
typedef struct Callback12 { void (*initialize)(Actor *); void (*update)(Actor *); void (*draw)(Actor *); } Callback12;
extern Actor *g_title_frame_main_pool;
extern Callback12 *g_title_object_normal_callbacks;
extern Callback8 *g_pool_alternate_dispatch;
extern Actor *spawn_normal(int x, int y, int z, int kind);
extern Actor *spawn_kind(long x, long y, long z, int kind);
extern void LinkedSoundFx_6da0(unsigned short id, void *owner);
extern void title_0c4e0(void);
extern unsigned int __cdecl random_limit(int range);
extern int eng1_2c030(int x, int y);
extern void __cdecl title_0c4d0(unsigned long value);
extern void __cdecl eng1_19240(void);

extern unsigned long g_eng1_native_dword_70190;
extern unsigned long g_eng1_native_dword_70194;
extern void *g_eng1_native_dword_70198;
extern unsigned long g_eng1_native_dword_7019c;
extern void *g_eng1_native_dword_7018c;
extern Actor *g_eng1_native_actor_701a0;
extern int g_eng1_native_state_7023c;
extern int g_eng1_native_state_70240;
extern int g_eng1_native_state_70298;
extern int g_eng1_native_state_7028c;
extern unsigned long g_eng1_native_dword_70288;
extern unsigned char g_eng1_native_program_0069180[];
extern unsigned char g_eng1_native_program_0069220[];
extern unsigned char g_eng1_native_program_00692b8[];

void __cdecl eng1_native_code_target_0044120(void)
{
    Actor *actor;
    int count;
    signed char selector;

    g_title_frame_main_pool->x = 0x01350000;
    g_title_frame_main_pool->y = 0x02200000;
    g_title_frame_main_pool->z = 0x00800000;
    actor = spawn_normal(0, 0, 0, 0x28);
    if (actor != 0)
        g_title_object_normal_callbacks[0x28].initialize(actor);
    g_eng1_native_dword_70194 = 0;
    count = 0x1e;
    g_eng1_native_dword_70288 = g_title_frame_main_pool->x;
    g_eng1_native_dword_7019c = 0;
    for (; count != 0; --count) {
        actor = spawn_kind(0, 0, 0, 0x2b);
        if (actor != 0)
            g_pool_alternate_dispatch[0x2b].initialize(actor);
    }
    LinkedSoundFx_6da0(0x2c0, 0);
    g_eng1_setup_dword_72188 = 5;
    g_eng1_native_state_70240 = 0;
    g_eng1_native_state_70298 = 0;
    g_eng1_native_state_7023c = 0;
    g_eng1_native_dword_70190 = 0;
    selector = (signed char)g_engine_interface.context_004->unknown_000[0x0e];
    switch (selector) {
    case 0:
        g_eng1_native_dword_70198 = g_eng1_native_program_0069180;
        break;
    case 1:
        g_eng1_native_dword_70198 = g_eng1_native_program_0069220;
        break;
    case 2:
        g_eng1_native_dword_70198 = g_eng1_native_program_00692b8;
        break;
    default:
        break;
    }
    g_eng1_native_dword_7018c = g_eng1_native_dword_70198;
}

extern long g_camera_x_70ca0, g_camera_y_70ca4;
extern long __cdecl labs(long value);

/* ENG1 0x44240: context selector 11's per-frame companion to 0x44120.
 * PC instructions establish all four distance calls and the signed WORD clamp.
 * No allocation or complete ownership is inferred for the referenced globals. */
void __cdecl eng1_native_code_target_0044240(void)
{
    long choice, left, top, x, y, edge, distance, next, dx, dy;
    short adjustment;

    if (!g_engine_interface.context_004->prepare_state_1b00) {
        switch (g_eng1_native_state_70240) {
        case 0:
            g_eng1_native_state_70240 = 1;
            break;
        case 1:
            if (eng1_sim_state_72110) {
                title_0c4e0();
                switch (random_limit(2)) {
                case 0: title_0c4d0(0x6f); break;
                case 1: title_0c4d0(0x74); break;
                }
                ++g_eng1_native_state_70240;
            } else if (g_eng1_setup_dword_72014) {
                title_0c4e0();
                switch (random_limit(2)) {
                case 0: title_0c4d0(0x42); break;
                case 1: title_0c4d0(0x6d); break;
                }
                ++g_eng1_native_state_70240;
            } else if (--g_eng1_native_state_70298 <= 0) {
                g_eng1_native_state_70298 = random_limit(240) + 120;
                choice = random_limit(4);
                if (choice == g_eng1_native_state_7023c) {
                    if (--choice < 0)
                        choice = 3;
                }
                g_eng1_native_state_7023c = choice;
                switch (choice) {
                case 0: title_0c4d0(0x41); break;
                case 1: title_0c4d0(0x6c); break;
                case 2: title_0c4d0(0x40); break;
                case 3: title_0c4d0(0x6e); break;
                }
            }
            break;
        }
    }

    left = g_camera_x_70ca0 - 96;
    top = g_camera_y_70ca4 - 60;
    x = g_title_frame_main_pool->x >> 16;
    y = g_title_frame_main_pool->y >> 16;
    edge = x - left;
    if (left - x + 320 < edge)
        edge = left - x + 320;
    if (y - top < edge)
        edge = y - top;
    if (top - y + 240 < edge)
        edge = top - y + 240;

    dy = labs((g_eng1_native_actor_701a0->y >> 16) - y - 80) << 16;
    dx = labs((g_eng1_native_actor_701a0->x >> 16) - x - 22) << 16;
    distance = eng1_2c030(dx, dy) >> 16;
    dy = labs((g_eng1_native_actor_701a0->y >> 16) - y - 80) << 16;
    dx = labs((g_eng1_native_actor_701a0->x >> 16) - x + 22) << 16;
    next = eng1_2c030(dx, dy) >> 16;
    if (next > distance) distance = next;
    dy = labs((g_eng1_native_actor_701a0->y >> 16) - y) << 16;
    dx = labs((g_eng1_native_actor_701a0->x >> 16) - x + 22) << 16;
    next = eng1_2c030(dx, dy) >> 16;
    if (next > distance) distance = next;
    dy = labs((g_eng1_native_actor_701a0->y >> 16) - y) << 16;
    dx = labs((g_eng1_native_actor_701a0->x >> 16) - x - 22) << 16;
    next = eng1_2c030(dx, dy) >> 16;
    if (next > distance) distance = next;

    adjustment = 0;
    g_eng1_setup_word_71848 = adjustment;
    if (distance > edge) {
        adjustment = (short)((edge - distance) * 2);
        g_eng1_setup_word_71848 = adjustment;
    }
    if (adjustment < -256) {
        adjustment = -256;
        g_eng1_setup_word_71848 = adjustment;
    }
    if (left + adjustment < 64) {
        adjustment = (short)(64 - left);
        g_eng1_setup_word_71848 = adjustment;
    }
    if (left - adjustment > 1024)
        g_eng1_setup_word_71848 = (short)(left - 1024);

    --g_eng1_native_state_7028c;
    if (!random_limit(150)) {
        switch (random_limit(4)) {
        case 0: LinkedSoundFx_6da0(0x2cc, 0); break;
        case 1: LinkedSoundFx_6da0(0x2cd, 0); break;
        case 2: LinkedSoundFx_6da0(0x2ce, 0); break;
        case 3: LinkedSoundFx_6da0(0x2cf, 0); break;
        }
    }
    if (g_eng1_setup_dword_72014 && g_eng1_native_state_7028c <= 0)
        eng1_19240();
}
