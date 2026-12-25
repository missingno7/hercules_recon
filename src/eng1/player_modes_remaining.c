#include "actor_pipeline_storage.h"

/* ENG1 player-mode entries 18a10..19c20, recovered from the original PC code.
 * The setup dispatcher calls these with no physical arguments. Data and helper
 * names are provisional; opaque image arrays are external dependencies, not
 * fabricated payloads. Live pointer reads preserve the original reloads. */
#include <stddef.h>
#include "../shared/engine_interface.h"
#include "setup_shared_state.h"

typedef unsigned char ModeByte;
typedef unsigned short ModeWord;
typedef unsigned long ModeDword;
typedef struct ModeActor ModeActor;
struct ModeActor {
    ModeDword x, y, z;
    ModeByte pad_00c[0x30 - 0x0c];
    short ticks, phase;
    ModeWord sprite;
    ModeByte pad_036[2];
    ModeWord profile;
    ModeByte pad_03a[0x4c - 0x3a];
    ModeDword parameter, flags, render_flags;
    ModeByte pad_058[0x64 - 0x58];
    void *image;
    ModeByte pad_068[0x94 - 0x68];
    ModeByte direction_x, direction_y, direction_z, kind_097;
    ModeByte pad_098[0xa8 - 0x98];
    ModeDword velocity_x, target_x, rate_x, limit_x;
    ModeDword velocity_y, target_y, rate_y, limit_y;
    ModeByte pad_0c8[0xe4 - 0xc8];
    ModeActor *next;
    ModeByte pad_0e8[0x108 - 0xe8];
    ModeDword saved_velocity;
};
typedef struct ModeContext {
    ModeByte pad_000[0x5c];
    /* Native BYTE tests at 5d/5f select the high halves of these WORDs.
     * Matches the original-backed neighboring player-mode context view. */
    volatile ModeWord held;
    ModeWord pressed;
} ModeContext;
typedef char mode_pointer32[(sizeof(void *) == 4) ? 1 : -1];
typedef char mode_actor_image64[(offsetof(ModeActor, image) == 0x64) ? 1 : -1];
typedef char mode_actor_direction94[(offsetof(ModeActor, direction_x) == 0x94) ? 1 : -1];
typedef char mode_actor_next_e4[(offsetof(ModeActor, next) == 0xe4) ? 1 : -1];
typedef char mode_actor_saved108[(offsetof(ModeActor, saved_velocity) == 0x108) ? 1 : -1];
typedef char mode_context_held5c[(offsetof(ModeContext, held) == 0x5c) ? 1 : -1];
typedef char mode_context_pressed5e[(offsetof(ModeContext, pressed) == 0x5e) ? 1 : -1];

extern void *g_title_frame_main_pool;
extern unsigned short g_eng1_6ef70;
#include "../shared/resource_record.h"
extern ActorResource g_actor_resources[];
typedef struct Eng1CommandPair { short opcode; short operand; } Eng1CommandPair;
/* Native signed command pairs through first return/restart; no allocation upper bound. */
extern unsigned char g_eng1_image_546b0[]; /* Original declaration context; actual use is an owner view. */
extern unsigned char g_eng1_setup_program_54558[];
/* Native signed command pairs through first return/restart; no allocation upper bound. */
Eng1CommandPair g_eng1_image_54b50[55] = {
    { -13, 1 },
    { 1, 2 },
    { -13, 5 },
    { 1, 2 },
    { -51, 0 },
    { -29, 16444 },
    { 2, 2 },
    { 3, 2 },
    { 4, 2 },
    { 5, 2 },
    { 6, 2 },
    { 7, 2 },
    { 8, 2 },
    { 9, 2 },
    { 10, 2 },
    { 11, 2 },
    { 12, 2 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 21, 2 },
    { 19, 2 },
    { 20, 2 },
    { 21, 2 },
    { 19, 2 },
    { 20, 2 },
    { 21, 2 },
    { 19, 2 },
    { 20, 2 },
    { 21, 2 },
    { 19, 2 },
    { 20, 2 },
    { 21, 2 },
    { 22, 2 },
    { 23, 2 },
    { 24, 2 },
    { 25, 2 },
    { 26, 2 },
    { 27, 2 },
    { 28, 2 },
    { 29, 2 },
    { 30, 2 },
    { 31, 2 },
    { 32, 2 },
    { -10, 0 },
    { 1, 25 },
    { -9, 0 },
    { -2, 0 },
    { 1, 2 },
    { -1, 0 }
};
/* Native signed command pairs through first return/restart; no allocation upper bound. */
Eng1CommandPair g_eng1_image_54c30[17] = {
    { -13, 4 },
    { 1, 6 },
    { 2, 3 },
    { 3, 3 },
    { 4, 3 },
    { 5, 3 },
    { 6, 3 },
    { 7, 3 },
    { 8, 14 },
    { 7, 3 },
    { 6, 3 },
    { 5, 3 },
    { 4, 3 },
    { 3, 3 },
    { 2, 3 },
    { 1, 6 },
    { -1, 0 }
};
extern unsigned char g_eng1_image_53e80[];
extern unsigned char g_eng1_image_53e58[];
extern unsigned long __cdecl dispatch_local_15d00(void);
extern void __cdecl dispatch_local_16790(void);
extern void __cdecl unlink_0e4(void *);
extern int __cdecl settle_on_support(void *);
extern int __cdecl land_on_support(void *);
extern void __cdecl title_04ea0(int);
extern void __cdecl eng1_17340(void);
extern void __cdecl eng1_176e0(void);
extern int __cdecl eng1_17ff0(void);
extern int __cdecl eng1_17ba0(void);
extern int __cdecl eng1_16fa0(void);
extern int __cdecl eng1_16990(void);
extern int __cdecl eng1_17d00(void);
extern int __cdecl eng1_17a20(void);
extern int __cdecl eng1_16e30(void);
extern void __cdecl eng1_19d70(void);
extern void __cdecl eng1_19aa0(void);
extern void __cdecl eng1_19a10(void);
extern ModeDword __cdecl dispatch_local_30010(long, long, long, unsigned short);
extern ModeDword __cdecl grid_scan_20b50(long, long, long, int);

#define MODE_ACTOR() ((ModeActor *)g_title_frame_main_pool)
#define MODE_COLLISION() ((ModeActor *)g_collision_context)
#define MODE_CONTEXT() ((ModeContext *)g_engine_interface.context_004)
#define MODE_SOURCE() ((ModeActor *)g_eng1_setup_dword_72118)

extern ModeDword g_eng1_setup_dword_7211c;

void __cdecl eng1_18900(void)
{
    ModeActor *actor = (ModeActor *)g_title_frame_main_pool;
    if (actor->direction_x) {
        actor->x &= 0xffc00000UL;
        ((ModeActor *)g_title_frame_main_pool)->x |= 0x100000UL;
        ((ModeActor *)g_title_frame_main_pool)->x += 0x80000UL;
    } else {
        actor->x &= 0xffc00000UL;
        ((ModeActor *)g_title_frame_main_pool)->x |= 0x200000UL;
        ((ModeActor *)g_title_frame_main_pool)->x += 0x80000UL;
    }
    actor = (ModeActor *)g_title_frame_main_pool;
    actor->y = ((actor->y - 0x80000UL) & 0x0fc00000UL) + 0x180000UL;
    ((ModeActor *)g_collision_context)->render_flags &= 0xff7fffffUL;
    ((ModeActor *)g_title_frame_main_pool)->limit_y = 0;
    ((ModeActor *)g_title_frame_main_pool)->rate_y = 0;
    ((ModeActor *)g_title_frame_main_pool)->target_y = 0;
    ((ModeActor *)g_title_frame_main_pool)->velocity_y = 0;
    ((ModeActor *)g_title_frame_main_pool)->target_x = 0;
    ((ModeActor *)g_title_frame_main_pool)->velocity_x = 0;
    g_eng1_setup_word_6ef7c = 0;
    g_eng1_setup_dword_7211c = 0;
    eng1_sim_state_72108 = 0x10;
    ((ModeActor *)g_title_frame_main_pool)->image = g_eng1_setup_program_54558 + 0x128;
    ((ModeActor *)g_title_frame_main_pool)->ticks = -1;
    ((ModeActor *)g_title_frame_main_pool)->phase = -1;
    dispatch_local_15d00();
}

void __cdecl eng1_native_code_target_0018a10(void)
{
    if (!dispatch_local_15d00())
        return;
    eng1_sim_state_72108 = 0x13;
    MODE_ACTOR()->image = (g_eng1_setup_program_54558 + 0x158);
    MODE_ACTOR()->ticks = -1;
    MODE_ACTOR()->phase = -1;
    dispatch_local_15d00();
    g_eng1_6ef70 = 0x13;
    MODE_ACTOR()->direction_y = 0xff;
    MODE_ACTOR()->velocity_y = 0xc0000;
    MODE_ACTOR()->rate_y = 0x4000;
    MODE_ACTOR()->limit_y = 0x10000;
    MODE_ACTOR()->target_y = 0xf0000;
    MODE_ACTOR()->target_x = 0x40000;
    MODE_ACTOR()->velocity_x = 0x40000;
    MODE_ACTOR()->saved_velocity = 0x40000;
    MODE_ACTOR()->rate_x = 0x8000;
    g_eng1_setup_dword_7211c = 0;
    unlink_0e4(MODE_ACTOR());
    {
        ModeActor *actor = MODE_ACTOR();
        actor->saved_velocity = actor->velocity_x;
    }
}

void __cdecl eng1_native_code_target_0018ba0(void)
{
    if (dispatch_local_15d00())
        dispatch_local_16790();
}

void __cdecl eng1_native_code_target_0018c30(void)
{
    if (dispatch_local_15d00()) {
        g_eng1_setup_dword_7201c = 0;
        dispatch_local_16790();
    }
}

void __cdecl eng1_native_code_target_0018ed0(void)
{
    MODE_ACTOR()->parameter = 3;
    if (!settle_on_support(MODE_ACTOR())) {
        eng1_17340();
        return;
    }
    if (g_eng1_setup_word_6ef84 == 0) {
        if (eng1_17ff0() || eng1_17ba0() || eng1_16fa0() || eng1_16990() ||
            eng1_17d00() || eng1_17a20() || eng1_16e30())
            return;
    }
    if (dispatch_local_15d00()) {
        eng1_sim_state_6feb4 = 0;
        dispatch_local_16790();
    }
}

void __cdecl eng1_native_code_target_0019140(void)
{
    ModeActor *actor = MODE_ACTOR();
    eng1_sim_state_6feb4 = 0;
    settle_on_support(actor);
    dispatch_local_15d00();
}

void __cdecl eng1_native_code_target_00191e0(void)
{
    ModeActor *actor = MODE_ACTOR();
    if (actor->image == ((unsigned char *)&g_eng1_image_54c30[0])) {
        if (actor->phase > 8) {
            title_04ea0(1);
            actor = MODE_ACTOR();
        }
        if (g_actor_resources[5].residency_state == 3) {
            eng1_sim_state_72108 = 0x19;
            actor->image = ((unsigned char *)&g_eng1_image_54b50[0]);
            MODE_ACTOR()->ticks = -1;
            MODE_ACTOR()->phase = -1;
            dispatch_local_15d00();
            return;
        }
    }
    dispatch_local_15d00();
}

void __cdecl eng1_native_code_target_0019260(void)
{
    ((ModeActor *)g_title_frame_main_pool)->x = ((ModeActor *)g_eng1_setup_dword_72118)->x;
    ((ModeActor *)g_title_frame_main_pool)->y = ((ModeActor *)g_eng1_setup_dword_72118)->y;
    ((ModeActor *)g_title_frame_main_pool)->sprite = 0;
}

void __cdecl eng1_native_code_target_0019290(void)
{
    ModeActor *node;
    ModeDword left, right;
    eng1_19d70();
    if (land_on_support(MODE_COLLISION())) {
        if (eng1_sim_state_72110) {
            eng1_176e0();
            return;
        }
        node = MODE_COLLISION()->next;
        if (node) {
            while (node->next)
                node = node->next;
            if (node->kind_097 == 8) {
                eng1_sim_state_72108 = 0x12;
                MODE_ACTOR()->image = g_eng1_image_53e80;
                goto selected_image;
            }
        }
        eng1_sim_state_72108 = 0x12;
        MODE_ACTOR()->image = g_eng1_image_53e58;
selected_image:
        MODE_ACTOR()->ticks = -1;
        MODE_ACTOR()->phase = -1;
        dispatch_local_15d00();
        g_eng1_6ef70 = 0;
        MODE_ACTOR()->velocity_x = 0;
        MODE_ACTOR()->saved_velocity = 0;
        MODE_ACTOR()->rate_x = 0;
        return;
    }
    dispatch_local_15d00();
    {
        ModeActor *actor = MODE_ACTOR();
        left = dispatch_local_30010((long)(actor->x - 0x1c0000UL),
            (long)(actor->y - 0x10000UL), (long)actor->z, 1);
    }
    {
        ModeActor *actor = MODE_ACTOR();
        right = dispatch_local_30010((long)(actor->x + 0x1c0000UL),
            (long)(actor->y - 0x10000UL), (long)actor->z, 1);
    }
    if (!left || !right) {
        if (left)
            MODE_ACTOR()->x += 0x20000UL;
        if (right)
            MODE_ACTOR()->x -= 0x20000UL;
    }
}

void __cdecl eng1_native_code_target_00193f0(void)
{
    g_eng1_setup_word_6ef80 = 0x32;
    settle_on_support(MODE_ACTOR());
    if (!dispatch_local_15d00())
        return;
    if (((ModeActor *)g_title_frame_main_pool)->image == g_eng1_image_53e80) {
        eng1_17340();
        g_eng1_6ef70 = 0x12;
    } else {
        dispatch_local_16790();
    }
}



void __cdecl eng1_native_code_target_0019c20(void)
{
    MODE_COLLISION()->sprite = 0;
}

/* 0x19d70..0x19f50: vertical braking, stop transition, and floor clamp. */
extern ModeActor *g_native_pointer_7217c;
/* Native pointer cell 0x7217c uses its canonical collision owner below. */
/* Native signed command pairs through first return/restart; no allocation upper bound. */
Eng1CommandPair g_eng1_image_53e28[12] = {
    { -13, 1 },
    { 392, 2 },
    { -29, 16389 },
    { 393, 2 },
    { 394, 2 },
    { 395, 2 },
    { -2, 0 },
    { 396, 2 },
    { 397, 2 },
    { 398, 2 },
    { 399, 2 },
    { -1, 0 }
};
extern int __cdecl settle_on_ground(void *);
extern int __cdecl eng1_19970(int);
extern void __cdecl eng1_170c0(void);
extern void __cdecl eng1_19d30(void);

void __cdecl eng1_19d70(void)
{
    ModeActor *actor;

    actor = MODE_ACTOR();
    if (actor->direction_y != 0) {
        settle_on_ground(((ModeActor *)(void *)g_collision_context));
        actor = MODE_ACTOR();
        actor->velocity_y -= actor->limit_y;
        actor = MODE_ACTOR();
        if ((long)actor->velocity_y < 0) {
            actor->velocity_y = 0;
            MODE_ACTOR()->direction_y = 0;
            MODE_ACTOR()->target_y = 0xd0000;
            MODE_ACTOR()->rate_y = 0x6000;
            if (eng1_sim_state_72108 == 0x16)
                return;
            if (eng1_sim_state_72108 == 4 &&
                (MODE_CONTEXT()->held & 0x40)) {
                actor = MODE_ACTOR();
                eng1_sim_state_72108 = 0x18;
                actor->image = ((unsigned char *)&g_eng1_image_53e28[0]);
                MODE_ACTOR()->ticks = -1;
                MODE_ACTOR()->phase = -1;
                dispatch_local_15d00();
                MODE_ACTOR()->rate_y = 0x10000;
                MODE_ACTOR()->target_y = 0x200000;
                ((ModeActor *)(void *)g_collision_context)->render_flags &= 0xff7fffffUL;
                return;
            }
            eng1_sim_state_72108 = 7;
            return;
        }
        if (eng1_19970(0x10))
            return;
        actor = MODE_ACTOR();
        actor->y -= actor->velocity_y;
        return eng1_19d30();
    }

    actor->velocity_y += actor->rate_y;
    actor = MODE_ACTOR();
    if ((long)actor->velocity_y > (long)actor->target_y) {
        actor->velocity_y = actor->target_y;
        actor = MODE_ACTOR();
    }
    actor->y += actor->velocity_y;

    if ((long)MODE_ACTOR()->y > (long)((unsigned long)*(unsigned short *)
            (g_root_group_rows_70d5c[(int)(signed char)g_special_frame_index_value] + 6) << 22)) {
        if (eng1_sim_state_72108 != 0x16)
            eng1_170c0();
        MODE_ACTOR()->y = (unsigned long)*(unsigned short *)
            (g_root_group_rows_70d5c[(int)(signed char)g_special_frame_index_value] + 6) << 22;
        MODE_ACTOR()->velocity_y = 0x80000;
        return;
    }

    return eng1_19d30();
}

/* Additional native player-mode views and dependencies used only by the
 * recovered entries below. */
typedef struct ModeLinkActor {
    ModeByte pad_000[0x2e];
    ModeWord kind;
    ModeByte pad_030[0x9a - 0x30];
    ModeWord state_09a;
} ModeLinkActor;
typedef struct ModeControlContext {
    ModeByte pad_000[0x5c];
    volatile ModeWord held_05c;
    ModeWord pressed_05e;
    ModeByte pad_060[0x6c - 0x60];
    ModeWord mask_06c;
} ModeControlContext;
typedef char mode_link_kind_2e[(offsetof(ModeLinkActor, kind) == 0x2e) ? 1 : -1];
typedef char mode_link_state_9a[(offsetof(ModeLinkActor, state_09a) == 0x9a) ? 1 : -1];
typedef char mode_control_mask_6c[(offsetof(ModeControlContext, mask_06c) == 0x6c) ? 1 : -1];

extern long g_eng1_7210c;
#define g_pipeline_word_71bc4 \
    (*(short *)((char *)&g_actor_pipeline_storage_71440 + 0x784))
#define g_pipeline_word_71c5c \
    (*(short *)((char *)&g_actor_pipeline_storage_71440 + 0x81c))
extern unsigned long g_frame_global_70c54;
/* Native signed command pairs through first return/restart; no allocation upper bound. */
Eng1CommandPair g_eng1_image_544c0[38] = {
    { -13, 3 },
    { 1, 1 },
    { 2, 1 },
    { 3, 1 },
    { 4, 1 },
    { 5, 1 },
    { 21, 4 },
    { 22, 2 },
    { 23, 2 },
    { -29, 16395 },
    { 24, 2 },
    { -49, 1 },
    { 25, 2 },
    { -49, 2 },
    { 26, 2 },
    { -49, 3 },
    { 27, 2 },
    { -49, 4 },
    { 28, 2 },
    { -49, 5 },
    { 29, 2 },
    { -49, 6 },
    { 30, 2 },
    { -49, 7 },
    { 31, 4 },
    { -49, 8 },
    { 32, 2 },
    { -49, 9 },
    { 33, 2 },
    { -49, 10 },
    { 34, 2 },
    { -49, 11 },
    { 35, 2 },
    { -49, 12 },
    { 36, 2 },
    { -49, 13 },
    { 37, 5 },
    { -3, 0 }
};
/* Native signed command pairs through first return/restart; no allocation upper bound. */
Eng1CommandPair g_eng1_image_549f0[43] = {
    { -13, 4 },
    { 9, 2 },
    { 10, 2 },
    { 11, 2 },
    { 12, 2 },
    { -29, 16426 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 28, 2 },
    { 29, 2 },
    { 30, 2 },
    { -29, 16427 },
    { 31, 2 },
    { 32, 2 },
    { 33, 30 },
    { -10, 0 },
    { 33, 30 },
    { -11, 0 },
    { -2, 0 },
    { 33, 30 },
    { -1, 0 }
};
/* Native signed command pairs through first return/restart; no allocation upper bound. */
Eng1CommandPair g_eng1_image_54aa0[43] = {
    { -13, 4 },
    { 9, 2 },
    { 10, 2 },
    { 11, 2 },
    { 12, 2 },
    { -29, 16426 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 21, 2 },
    { 22, 2 },
    { 23, 2 },
    { 24, 2 },
    { 25, 2 },
    { -29, 16427 },
    { 26, 30 },
    { -10, 0 },
    { 26, 30 },
    { -11, 0 },
    { -2, 0 },
    { 26, 30 },
    { -1, 0 }
};
/* Native signed command pairs through first return/restart; no allocation upper bound. */
Eng1CommandPair g_eng1_image_54930[48] = {
    { -13, 4 },
    { 9, 2 },
    { 10, 2 },
    { 11, 2 },
    { 12, 2 },
    { -29, 16426 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 13, 2 },
    { 14, 2 },
    { 15, 2 },
    { 16, 2 },
    { 17, 2 },
    { 18, 2 },
    { 19, 2 },
    { 20, 2 },
    { 28, 2 },
    { 29, 2 },
    { 30, 2 },
    { -29, 16427 },
    { 31, 2 },
    { 32, 2 },
    { 33, 8 },
    { 34, 4 },
    { 35, 4 },
    { 36, 2 },
    { -29, 16427 },
    { 36, 28 },
    { -10, 0 },
    { 36, 30 },
    { -11, 0 },
    { -2, 0 },
    { 36, 52 },
    { -1, 0 }
};
extern unsigned char g_eng1_setup_program_54558[];
extern void __cdecl resource_reset(int);
extern void __cdecl title_0c4e0(void);
extern unsigned int __cdecl random_limit(int);
extern int __cdecl eng1_2a010(long, long, long, int);

int __cdecl eng1_18b10(void)
{
    int kind;

    if (g_eng1_7210c == 0)
        return 0;
    kind = ((ModeLinkActor *)(void *)g_eng1_7210c)->kind;
    if (kind != 2 && (kind <= 3 || kind > 5))
        return 0;

    ((ModeLinkActor *)(void *)g_eng1_7210c)->state_09a = 1;
    kind = ((ModeLinkActor *)(void *)g_eng1_7210c)->kind;
    g_eng1_setup_word_6ef98 = 0;
    g_eng1_setup_cell_6ef9c.words[0] = 0;
    g_eng1_setup_dword_7201c = kind;
    eng1_sim_state_72108 = 0x14;
    ((ModeActor *)(void *)g_title_frame_main_pool)->image = ((unsigned char *)&g_eng1_image_544c0[0]);
    ((ModeActor *)(void *)g_title_frame_main_pool)->ticks = -1;
    ((ModeActor *)(void *)g_title_frame_main_pool)->phase = -1;
    dispatch_local_15d00();
    return 1;
}

int __cdecl eng1_18bb0(void)
{
    ModeControlContext *context;
    ModeActor *owner;

    context = (ModeControlContext *)(void *)MODE_CONTEXT();
    if (context->held_05c & context->mask_06c) {
        if (context->held_05c & 0x10) {
            if (g_eng1_setup_dword_7201c == 4)
                return 0;
            owner = ((ModeActor *)(void *)g_title_frame_main_pool);
            eng1_sim_state_72108 = 0x2f;
            owner->image = g_eng1_setup_program_54558 + 0x90;
        } else {
            owner = ((ModeActor *)(void *)g_title_frame_main_pool);
            eng1_sim_state_72108 = 0x2f;
            owner->image = g_eng1_setup_program_54558;
        }
        ((ModeActor *)(void *)g_title_frame_main_pool)->ticks = -1;
        ((ModeActor *)(void *)g_title_frame_main_pool)->phase = -1;
        dispatch_local_15d00();
        return 1;
    }
    return 0;
}

void __cdecl eng1_18f60(void)
{
    ModeByte *context;
    ModeByte counter;
    long step;
    int negative;
    int positive;
    unsigned long hit;

    context = (ModeByte *)(void *)MODE_CONTEXT();
    counter = context[0x0d];
    counter++;
    context[0x0d] = counter;
    context = (ModeByte *)(void *)MODE_CONTEXT();
    counter = context[0x0c];
    if (counter != 0) {
        counter--;
        context[0x0c] = counter;
        context = (ModeByte *)(void *)MODE_CONTEXT();
    }
    if (context[0x30] & 8) {
        counter = context[0x0c];
        counter++;
        context[0x0c] = counter;
        context = (ModeByte *)(void *)MODE_CONTEXT();
    }
    counter = context[0x0c];
    if (counter == 0) {
        context[3] = 1;
        context = (ModeByte *)(void *)MODE_CONTEXT();
    }
    g_frame_global_70c54 = 1;
    context[5] = 1;
    context = (ModeByte *)(void *)MODE_CONTEXT();
    context[1] = context[2];
    title_0c4e0();
    settle_on_support(((ModeActor *)(void *)g_title_frame_main_pool));

    positive = 0;
    negative = 0;
    for (step = 0x100000L; step < 0x410000L; step += 0x100000L) {
        if (dispatch_local_30010(((ModeActor *)(void *)g_title_frame_main_pool)->x + step,
                                 ((ModeActor *)(void *)g_title_frame_main_pool)->y - 0x20000UL,
                                 ((ModeActor *)(void *)g_title_frame_main_pool)->z, 1))
            positive++;
        hit = (unsigned short)eng1_2a010(((ModeActor *)(void *)g_title_frame_main_pool)->x + step,
                                         ((ModeActor *)(void *)g_title_frame_main_pool)->y,
                                         ((ModeActor *)(void *)g_title_frame_main_pool)->z, 0);
        if (hit != 0)
            positive++;
        if (dispatch_local_30010(((ModeActor *)(void *)g_title_frame_main_pool)->x - step,
                                 ((ModeActor *)(void *)g_title_frame_main_pool)->y - 0x20000UL,
                                 ((ModeActor *)(void *)g_title_frame_main_pool)->z, 1))
            negative++;
        hit = (unsigned short)eng1_2a010(((ModeActor *)(void *)g_title_frame_main_pool)->x - step,
                                         ((ModeActor *)(void *)g_title_frame_main_pool)->y,
                                         ((ModeActor *)(void *)g_title_frame_main_pool)->z, 0);
        if (hit != 0)
            negative++;
    }

    eng1_sim_state_72108 = 0x16;
    ((ModeActor *)(void *)g_title_frame_main_pool)->ticks = -1;
    ((ModeActor *)(void *)g_title_frame_main_pool)->phase = -1;
    if (negative != 0 && positive != 0) {
        ((ModeActor *)(void *)g_title_frame_main_pool)->image = ((unsigned char *)&g_eng1_image_549f0[0]);
        dispatch_local_15d00();
        return;
    }
    positive += negative;
    if (positive == 0 && random_limit(100) < 0x32)
        negative = 1;

    if (negative != 0) {
        if (((ModeActor *)(void *)g_title_frame_main_pool)->direction_x != 0) {
            ((ModeActor *)(void *)g_title_frame_main_pool)->image = ((unsigned char *)&g_eng1_image_54930[0]);
            dispatch_local_15d00();
            return;
        }
        ((ModeActor *)(void *)g_title_frame_main_pool)->image = ((unsigned char *)&g_eng1_image_54aa0[0]);
        dispatch_local_15d00();
        return;
    }
    if (((ModeActor *)(void *)g_title_frame_main_pool)->direction_x != 0) {
        ((ModeActor *)(void *)g_title_frame_main_pool)->image = ((unsigned char *)&g_eng1_image_54aa0[0]);
        dispatch_local_15d00();
        return;
    }
    ((ModeActor *)(void *)g_title_frame_main_pool)->image = ((unsigned char *)&g_eng1_image_54930[0]);
    dispatch_local_15d00();
}

void __cdecl eng1_19160(void)
{
    ModeByte *context;

    if (g_actor_resources[5].residency_state != 3) {
        resource_reset(5);
        {
            ModeActor *owner;
            owner = ((ModeActor *)(void *)g_title_frame_main_pool);
            eng1_sim_state_72108 = 0x19;
            owner->image = ((unsigned char *)&g_eng1_image_54c30[0]);
        }
    } else {
        {
            ModeActor *owner;
            owner = ((ModeActor *)(void *)g_title_frame_main_pool);
            eng1_sim_state_72108 = 0x19;
            owner->image = ((unsigned char *)&g_eng1_image_54b50[0]);
        }
    }
    ((ModeActor *)(void *)g_title_frame_main_pool)->ticks = -1;
    ((ModeActor *)(void *)g_title_frame_main_pool)->phase = -1;
    dispatch_local_15d00();
    context = (ModeByte *)(void *)MODE_CONTEXT();
    g_frame_global_70c54 = 1;
    context[1] = context[2];
}

void __cdecl eng1_19240(void)
{
    if (eng1_sim_state_72170 == 0)
        eng1_sim_state_72170 = 1;
}

int __cdecl eng1_19cf0(void)
{
    ModeActor *actor;

    actor = ((ModeActor *)(void *)g_title_frame_main_pool);
    if ((long)actor->z >> 16 < g_pipeline_word_71c5c) {
        actor->z = (unsigned long)((long)g_pipeline_word_71c5c << 16);
        return 1;
    }
    if ((long)actor->z >> 16 > g_pipeline_word_71bc4) {
        actor->z = (unsigned long)((long)g_pipeline_word_71bc4 << 16);
        return 1;
    }
    return 0;
}

/* Native ENG1 0x19650 probes three positions on the selected horizontal side.
 * The direction offset is captured once; actor coordinates are reread from
 * the live normal-actor pointer between the spatial queries. */
int __cdecl eng1_19650(void)
{
    ModeActor *actor;
    long horizontal_offset;

    actor = MODE_ACTOR();
    horizontal_offset = actor->direction_x
        ? -0x1c0000L : 0x1c0000L;
    if (dispatch_local_30010(
            (long)(actor->x + horizontal_offset),
            (long)(actor->y - 0x200000UL), (long)actor->z, 1))
        return 0;

    actor = MODE_ACTOR();
    if (dispatch_local_30010(
            (long)(actor->x + horizontal_offset),
            (long)(actor->y - 0x100000UL), (long)actor->z, 1))
        return 0;

    actor = MODE_ACTOR();
    return dispatch_local_30010((long)(actor->x + horizontal_offset),
                                (long)actor->y, (long)actor->z, 1) == 0;
}

extern int __cdecl eng1_2a010(long, long, long, int);

int __cdecl eng1_196f0(void)
{
    ModeActor *actor;
    long offset;

    actor = MODE_ACTOR();
    offset = actor->direction_x ? 0x1c0000L : -0x1c0000L;
    if (dispatch_local_30010((long)(actor->x + offset),
            (long)(actor->y - 0x200000UL), (long)actor->z, 1))
        return 0;

    actor = MODE_ACTOR();
    if (dispatch_local_30010((long)(actor->x + offset),
            (long)(actor->y - 0x100000UL), (long)actor->z, 1))
        return 0;

    actor = MODE_ACTOR();
    if (dispatch_local_30010((long)(actor->x + offset),
            (long)actor->y, (long)actor->z, 1))
        return 0;

    actor = MODE_ACTOR();
    return eng1_2a010((long)(actor->x + offset),
        (long)actor->y, (long)actor->z, 0) == 0;
}

extern volatile unsigned long g_eng1_spatial_match_actor_6fedc;
extern long g_eng1_7210c;

int __cdecl eng1_197b0(void)
{
    if (dispatch_local_30010(
            (long)(((ModeActor *)g_title_frame_main_pool)->x -
                (g_eng1_setup_dword_7201c
                    ? 0x380000L : 0x1c0000L)),
            (long)(((ModeActor *)g_title_frame_main_pool)->y - 0x10000UL),
            (long)((ModeActor *)(void *)g_collision_context)->z, 1)) {
        if (g_eng1_setup_dword_7201c == 0) {
            ModeDword match = g_eng1_spatial_match_actor_6fedc;
            if (match != 0)
                g_eng1_7210c = (long)match;
        }
        return 0;
    }
    return 1;
}

int __cdecl eng1_19820(void)
{
    if (dispatch_local_30010(
            (long)(((ModeActor *)g_title_frame_main_pool)->x -
                (g_eng1_setup_dword_7201c
                    ? 0x400000L : 0x240000L)),
            (long)(((ModeActor *)g_title_frame_main_pool)->y - 0x10000UL),
            (long)((ModeActor *)(void *)g_collision_context)->z, 1)) {
        if (g_eng1_setup_dword_7201c == 0) {
            ModeDword match = g_eng1_spatial_match_actor_6fedc;
            if (match != 0)
                g_eng1_7210c = (long)match;
        }
        return 0;
    }
    return 1;
}

int __cdecl eng1_19890(void)
{
    long horizontal_offset;

    horizontal_offset = g_eng1_setup_dword_7201c
        ? 0x380000L : 0x1c0000L;
    horizontal_offset += ((ModeActor *)g_title_frame_main_pool)->x;
    if (dispatch_local_30010(
            horizontal_offset,
            (long)(((ModeActor *)g_title_frame_main_pool)->y - 0x80000UL),
            (long)((ModeActor *)(void *)g_collision_context)->z, 1)) {
        if (g_eng1_setup_dword_7201c == 0) {
            ModeDword match = g_eng1_spatial_match_actor_6fedc;
            if (match != 0)
                g_eng1_7210c = (long)match;
        }
        return 0;
    }
    return 1;
}

int __cdecl eng1_19900(void)
{
    long horizontal_offset;

    horizontal_offset = g_eng1_setup_dword_7201c
        ? 0x400000L : 0x240000L;
    horizontal_offset += ((ModeActor *)g_title_frame_main_pool)->x;
    if (dispatch_local_30010(
            horizontal_offset,
            (long)(((ModeActor *)g_title_frame_main_pool)->y - 0x80000UL),
            (long)((ModeActor *)(void *)g_collision_context)->z, 1)) {
        if (g_eng1_setup_dword_7201c == 0) {
            ModeDword match = g_eng1_spatial_match_actor_6fedc;
            if (match != 0)
                g_eng1_7210c = (long)match;
        }
        return 0;
    }
    return 1;
}

typedef struct PlayerModeBounds {
    short min_x, min_y, min_z;
    short max_x, max_y, max_z;
} PlayerModeBounds;

extern int __cdecl actor_bounds_2a880(
    void *, PlayerModeBounds *, unsigned long);
extern int __cdecl point_in_box_2a810(
    long, long, long, PlayerModeBounds *);

int __cdecl eng1_19970(int vertical_offset)
{
    PlayerModeBounds bounds;
    ModeActor *actor;
    long index;
    ModeByte level;

    level = ((ModeByte *)(void *)MODE_CONTEXT())[0];
    if (level != 1 && level != 5 && level != 3)
        return 0;
    if (!actor_bounds_2a880(((ModeActor *)(void *)g_collision_context), &bounds, 1UL))
        return 0;
    index = 0;
    if (((long *)(void *)&g_actor_pipeline_storage_71440.dword_cells[0x5e0 / 4])[0] <= 0)
        return 0;

    while (index < ((long *)(void *)&g_actor_pipeline_storage_71440.dword_cells[0x5e0 / 4])[0]) {
        actor = (ModeActor *)(unsigned long)
            ((long *)(void *)&g_actor_pipeline_storage_71440.dword_cells[0x5e0 / 4])[index + 1];
        if (point_in_box_2a810((long)actor->x,
                (long)(actor->y +
                    ((ModeDword)(unsigned long)vertical_offset << 16)),
                (long)actor->z, &bounds))
            return index + 1;
        ++index;
    }
    return 0;
}


/* Missing player family, native 18900/18c50/196f0. Ordinary field views;
 * no new storage owner or actor/table capacity is asserted here. */
extern unsigned short g_hit_direction_6feb8;
extern short g_hit_value_6febc;
extern long g_damage_table_55348[][8];
extern int __cdecl eng1_2a010(long, long, long, int);

unsigned short __cdecl eng1_18c50(void)
{
    /* Native18d54/18d6b/18d7d/18db5: roots outside the95-pair54558 owner. */
    extern unsigned char g_player_hit_program_54718[], g_player_hit_program_546d8[];
    extern unsigned char g_player_hit_program_54750[], g_player_hit_program_54798[];
    int suppress_motion = eng1_sim_state_6feb4 & 0x10;
    int test_clearance = eng1_sim_state_6feb4 & 0x20;
    ModeActor *actor;
    unsigned char *context;
    unsigned int direction;

    switch ((unsigned short)g_hit_value_6febc) {
    case 0x66: case 0x67:
        test_clearance = 0x20;
        break;
    }
    eng1_sim_state_6feb4 &= 0xffef;
    if (eng1_sim_state_6feb4 < 2)
        ++suppress_motion;
    if (eng1_sim_state_6feb4 &&
            ((unsigned char *)(actor = (ModeActor *)g_title_frame_main_pool))[0xec] == 0 &&
            g_eng1_setup_byte_6efb4 != 4) {
        /* Cases are decoded from the bounded 43-byte selector map at 18ea0,
         * followed through its sixteen native local-label targets at 18e60. */
        switch (eng1_sim_state_72108) {
        case 0x11: case 0x16: case 0x19: case 0x1b:
            return *(unsigned short *)((unsigned char *)g_engine_interface.context_004 + 0x24);
        case 0: case 1: case 3: case 6: case 8: case 0xb:
        case 0xc: case 0xe: case 0x29: case 0x2a:
            if (!suppress_motion && !g_eng1_setup_dword_7201c) {
                context = (unsigned char *)g_engine_interface.context_004;
                if (!(context[0x30] & 2)) {
                    g_eng1_setup_word_6ef84 = 1;
                    direction = (unsigned char)g_hit_direction_6feb8 & 7;
                    if (actor->direction_x & 0x10)
                        direction ^= 2;
                    if (!(direction & 2)) {
                        if (test_clearance && eng1_196f0() == 1) {
                            eng1_sim_state_72108 = 0x11;
                            ((ModeActor *)g_title_frame_main_pool)->image = g_player_hit_program_54718;
                        } else {
                            eng1_sim_state_72108 = 0x11;
                            ((ModeActor *)g_title_frame_main_pool)->image = g_player_hit_program_546d8;
                        }
                    } else {
                        eng1_sim_state_72108 = 0x11;
                        actor->image = g_player_hit_program_54750;
                    }
                    ((ModeActor *)g_title_frame_main_pool)->ticks = -1;
                    ((ModeActor *)g_title_frame_main_pool)->phase = -1;
                    dispatch_local_15d00();
                    g_eng1_setup_word_72194 = 0;
                    ((ModeActor *)g_collision_context)->render_flags &= 0xff7fffffUL;
                }
            }
            break;
        case 2: case 4: case 5: case 7: case 0x13:
            context = (unsigned char *)g_engine_interface.context_004;
            if (!(context[0x30] & 2)) {
                actor->image = g_player_hit_program_54798;
                ((ModeActor *)g_title_frame_main_pool)->phase = -1;
                ((ModeActor *)g_title_frame_main_pool)->ticks = -1;
                g_eng1_setup_word_6ef7c = 0;
                ((ModeActor *)g_collision_context)->render_flags &= 0xff7fffffUL;
            }
            break;
        }
        context = (unsigned char *)g_engine_interface.context_004;
        if (!(context[0x30] & 6)) {
            long damage = g_damage_table_55348[context[0x0e] & 3][(eng1_sim_state_6feb4 - 1) & 7];
            *(unsigned short *)(context + 0x24) -= damage;
            context = (unsigned char *)g_engine_interface.context_004;
            if (*(short *)(context + 0x24) <= 0)
                *(unsigned short *)(context + 0x24) = 0;
        }
        eng1_sim_state_6feb4 = 0;
        g_eng1_setup_word_6ef94 = 0;
        ((unsigned char *)g_title_frame_main_pool)[0xec] = 0x3c;
        if (suppress_motion)
            ((ModeActor *)g_title_frame_main_pool)->velocity_x = 0;
    }
    return *(unsigned short *)((unsigned char *)g_engine_interface.context_004 + 0x24);
}

/* Measured VC5 declaration context: this unchanged implementation follows the
 * player query/hit family so both facing masks keep native operand order. */
void __cdecl eng1_native_code_target_0019480(void)
{
    ModeContext *context = MODE_CONTEXT();
    ModeActor *actor;
    if ((short)g_eng1_setup_word_72158 < 0) {
        if (context->pressed & 0x300) {
            eng1_17340();
            return;
        }
    } else if ((short)g_eng1_setup_word_72158 > 5) {
        if (!(context->held & 0x300)) {
            actor = MODE_COLLISION();
            if (grid_scan_20b50((long)actor->x >> 16, (long)actor->y >> 16,
                    (long)actor->z >> 16, actor->profile) & 0xffffUL)
                eng1_17340();
            else
                dispatch_local_16790();
            return;
        }
    } else {
        if ((short)g_eng1_setup_word_72158++ < 6) {
            if (!(context->held & 0x300))
                g_eng1_setup_word_72158 = 0xfff8;
        } else {
            g_eng1_setup_word_72158 = 6;
        }
    }
    if (context->held & 0x10) {
        actor = MODE_ACTOR();
        if (actor->direction_y == 0)
            actor->velocity_y = 0;
        eng1_19aa0();
        MODE_ACTOR()->direction_y = 1;
    } else if (context->held & 0x40) {
        actor = MODE_ACTOR();
        if (actor->direction_y != 0)
            actor->velocity_y = 0;
        eng1_19aa0();
        MODE_ACTOR()->direction_y = 0;
    } else {
        MODE_ACTOR()->velocity_y = 0;
    }
    context = MODE_CONTEXT();
    if (context->held & 0x80) {
        actor = MODE_ACTOR();
        if (actor->direction_x == 0)
            actor->velocity_x = 0;
        eng1_19a10();
        MODE_ACTOR()->direction_x = 0xff;
        actor = MODE_COLLISION();
        actor->render_flags = (actor->render_flags & ~0x10UL) | (actor->direction_x & 0x10UL);
    } else if (context->held & 0x20) {
        actor = MODE_ACTOR();
        if ((actor->direction_x & 0x10) == 0x10)
            actor->velocity_x = 0;
        eng1_19a10();
        MODE_ACTOR()->direction_x = 0;
        actor = MODE_COLLISION();
        actor->render_flags = (actor->render_flags & ~0x10UL) | (actor->direction_x & 0x10UL);
    } else {
        MODE_ACTOR()->velocity_x = 0;
    }
    if (MODE_CONTEXT()->held & 0x1000)
        MODE_COLLISION()->z += 0x40000UL;
    if (MODE_CONTEXT()->held & 0x4000)
        MODE_COLLISION()->z -= 0x40000UL;
}
