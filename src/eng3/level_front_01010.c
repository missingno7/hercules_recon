/* ENG3.DLL 0x1010..0x19af, the first object of the level code: random numbers, distance and angle helpers, the counted
 * dispatch lists and the motion transitions. No other module has this range. Its variables at 0x33070 are the first data
 * of the module, and the table of 0x13a0 follows them. */
#include "../shared/engine_interface.h"

/* 0x1010: wrapping 32-bit random state and a bounded result. The two words at 0x33070 and 0x33074 start at 123 and 456;
 * only this function refers to them. See evidence/eng3_rng_provider_2026_10_25.json. */
static unsigned int eng3_rng_state_33070 = 0x7bU;
static unsigned int eng3_rng_state_33074 = 0x1c8U;

unsigned int __cdecl eng3_01010(unsigned int limit)
{
    unsigned int previous = eng3_rng_state_33074;

    eng3_rng_state_33074 += eng3_rng_state_33070;
    eng3_rng_state_33070 += eng3_rng_state_33074;
    if (((unsigned short)previous ^ eng3_rng_state_33074) & 0x80000000U)
        eng3_rng_state_33070++;

    /* Native DIV has no zero guard. Callers require a nonzero limit. */
    return eng3_rng_state_33070 % limit;
}
/* Actor offsets are provisional shared names, not recovered original types. */
typedef struct Actor Actor;
struct Actor {
    long x, y, z;
    unsigned char unknown_0c[0x22 - 0x0c];
    unsigned char category;
    unsigned char mode;
    unsigned char unknown_24[0x2a - 0x24];
    short state;
    unsigned char unknown_2c[0x30 - 0x2c];
    short ticks, phase;
    unsigned short sprite;
    unsigned char unknown_36[0x3a - 0x36];
    short scale;
    unsigned char unknown_3c[0x4a - 0x3c];
    unsigned short unknown_4a;
    long parameter;
    unsigned long flags, render_flags;
    unsigned char unknown_58[0x5c - 0x58];
    Actor *attachment;
    unsigned char unknown_60[0x70 - 0x60];
    short speed, step;
    unsigned char unknown_74[0x96 - 0x74];
    unsigned char direction_z;
    unsigned char unknown_97;
    short unknown_98;
    unsigned char unknown_9a[0xcc - 0x9a];
    long z_max_acting, z_acc_acting;
    unsigned char unknown_d4[4];
    long unknown_d8, unknown_dc, unknown_e0;
    unsigned char unknown_e4[0x116 - 0xe4];
    short unknown_116;
    unsigned char unknown_118[0x11e - 0x118];
    short unknown_11e;
    unsigned char unknown_120[0x126 - 0x120];
    short unknown_126;
    unsigned char unknown_128[0x12c - 0x128];
    const long *unknown_12c;
};

extern long lookup_tangent_angle(unsigned short, unsigned short);

long eng3_01050(long x1, long unused_y1, long z1, long x2, long unused_y2, long z2)
{
    long dx, dz, angle;
    int quadrant;

    quadrant = 0;
    if (z1 > z2) {
        dx = (z1 - z2) >> 16;
        quadrant = 1;
    } else {
        dx = (z2 - z1) >> 16;
    }
    if (x1 > x2) {
        dz = (x1 - x2) >> 16;
    } else {
        dz = (x2 - x1) >> 16;
        quadrant += 2;
    }
    angle = lookup_tangent_angle((unsigned short)dx, (unsigned short)dz);
    switch (quadrant) {
    case 0:
        return 0xff - (angle / 90 >> 8);
    case 1:
        return 0x300 + (angle / 90 >> 8);
    case 2:
        return 0x100 + (angle / 90 >> 8);
    case 3:
        return 0x2ff - (angle / 90 >> 8);
    }
    return angle;
}

int within_radius_1140(const int *a, const int *b, int r)
{
    int dx = (b[0] - a[0]) >> 16;
    int dy = (b[1] - a[1]) >> 16;
    int dz = (b[2] - a[2]) >> 16;
    return (unsigned)(dx * dx + dy * dy + dz * dz) < (unsigned)(r * r);
}

extern void eng3_03290(void);

typedef union PendingActionGroupView PendingActionGroupView;
union PendingActionGroupView {
    long count;
    Actor *entries[1];
};

extern void vec_diff_fixed_1420(const int *a, const int *b, short *out);

int eng3_01190(int start, PendingActionGroupView *group, int end, int radius)
{
    int i;

    for (i = 0; i < end - start; ++i) {
        short difference[6];
        Actor *a = group->entries[start];
        Actor *b = group->entries[start + 1 + i];
        int state;

        vec_diff_fixed_1420((const int *)a, (const int *)b, difference);
        a->unknown_e0 = 0;
        if (difference[2] > -radius && difference[2] < radius &&
            difference[0] > -radius && difference[0] < radius) {
            a->unknown_e0 = 0x18;
            state = *((unsigned char *)a + 0x96);
            if (state == -1) {
                *((unsigned char *)b + 0x96) = 0xff;
                *((unsigned char *)a + 0x96) = 0;
            }
            if (state == 0) {
                *((unsigned char *)b + 0x96) = state;
                *((unsigned char *)a + 0x96) = 0xff;
            }
        }
    }

    return 0;
}

typedef struct AnimationRecord AnimationRecord;
struct AnimationRecord {
    short x, y, z;
    short rotation_y, rotation_z, rotation_x;
    short duration;
};

typedef struct AnimationActorView AnimationActorView;
struct AnimationActorView {
    long x, y, z;
    unsigned char unknown_0c[0x2e - 0x0c];
    short animation_command_2e;
    unsigned char unknown_30[0x5c - 0x30];
    Actor *attachment_5c;
    unsigned char unknown_60[0x8e - 0x60];
    short rotation_x_8e, rotation_y_90, rotation_z_92;
    unsigned char unknown_94[0xf0 - 0x94];
    const AnimationRecord *animation_frames_f0;
    long animation_index_f4;
    long animation_remaining_f8;
};

/* Seven-word transform records are advanced only after the current duration
 * expires. Sentinel X values carry the two actor commands seen in the stream. */
extern Actor *g_eng3_actor_431d4;

extern void eng3_03610(void);

/* The original uses signed WORD differences and the other actor's signed Z. */
void eng3_01260(Actor *actor, Actor *other)
{
    short delta[6];
    vec_diff_fixed_1420((const int *)actor, (const int *)other, delta);
    if (delta[2] > -128 && delta[2] < 128 &&
        delta[0] > -128 && delta[0] < 850) {
        if (other->z <= 0) {
            actor->state = 2;
            actor->z_acc_acting = 0x8000;
            actor->z_max_acting = 0x70000;
            if (delta[0] > 0)
                actor->direction_z = 0;
        } else {
            actor->state = 4;
            actor->z_acc_acting = 0x8000;
            actor->z_max_acting = 0x70000;
            if (delta[0] > 0)
                actor->direction_z = 0xff;
        }
    }
}

void eng3_01300(Actor *actor, Actor *other)
{
    short delta[6];
    vec_diff_fixed_1420((const int *)actor, (const int *)other, delta);
    if (delta[2] > -74 && delta[2] < 74 &&
        delta[0] > -128 && delta[0] < 550) {
        if (other->z <= 0) {
            actor->state = 2;
            actor->z_acc_acting = 0x7000;
            actor->z_max_acting = 0x60000;
            if (delta[0] > 0)
                actor->direction_z = 0;
        } else {
            actor->state = 4;
            actor->z_acc_acting = 0x7000;
            actor->z_max_acting = 0x60000;
            if (delta[0] > 0)
                actor->direction_z = 0xff;
        }
    }
}
/* PC-derived count-prefixed dispatch lists. No storage capacity or owner inferred. */
typedef struct DispatchActor {
    unsigned char prefix_000[0x97];
    unsigned char callback_index_097;
} DispatchActor;

typedef void (*ActorCallback)(DispatchActor *context, DispatchActor *actor);

/* Slot zero is the signed count; later 32-bit words hold actor pointers.
   The producer at ENG3 RVA 0x1b9f0 increments the count before storing a slot. */
extern long g_actor_vector_primary_now_now[];
extern long g_game_actor_vector_secondary_word[];
extern ActorCallback g_actor_callbacks[];

#define DEFINE_DISPATCH(function_name, vector_name)                         \
    void function_name(DispatchActor *context)                             \
    {                                                                     \
        long index = 0;                                                   \
        DispatchActor *actor;                                             \
        long *cursor;                                                     \
                                                                          \
        if ((vector_name)[0] > 0) {                                       \
            cursor = (vector_name);                                       \
            do {                                                          \
                actor = (DispatchActor *)*++cursor;                        \
                ++index;                                                  \
                g_actor_callbacks[actor->callback_index_097](context, actor); \
            } while (index < (vector_name)[0]);                            \
        }                                                                 \
    }

DEFINE_DISPATCH(dispatch_primary, g_actor_vector_primary_now_now)
DEFINE_DISPATCH(dispatch_secondary, g_game_actor_vector_secondary_word)

void vec_diff_fixed_1420(const int *a, const int *b, short *out)
{
    out[0] = (short)((a[0] - b[0]) >> 16);
    out[1] = (short)((a[1] - b[1]) >> 16);
    out[2] = (short)((a[2] - b[2]) >> 16);
}

/* 0x1460 and 0x1600 advance an actor's motion, then change its motion state under the conditions of three levels.
 * They read the actor through a view of their own; its field offsets are measured, its names are provisional. */
typedef struct TransitionActor TransitionActor;
struct TransitionActor {
    long x, y, z;
    unsigned char unknown_00c[0x2a - 0x0c];
    short state;
    unsigned char unknown_02c[0x30 - 0x2c];
    short ticks, phase;
    unsigned short sprite;
    unsigned char unknown_036[0x38 - 0x36];
    unsigned short profile;
    short scale;
    unsigned char unknown_03c[0x4a - 0x3c];
    unsigned short unknown_4a;
    long parameter;
    unsigned long flags, render_flags;
    unsigned char *owner_context;
    unsigned char unknown_05c[0x74 - 0x5c];
    short unknown_74;
    unsigned char unknown_076[0x88 - 0x76];
    unsigned char unknown_88[0x94 - 0x88];
    unsigned char unknown_94, unknown_95;
    unsigned char unknown_96[0x98 - 0x96];
    short unknown_98, unknown_9a;
    unsigned char unknown_09c[0xa8 - 0x9c];
    long unknown_a8, unknown_ac, unknown_b0, unknown_b4;
    long unknown_b8, unknown_bc, unknown_c0, unknown_c4;
    long unknown_c8, unknown_cc, unknown_d0, unknown_d4;
};

typedef struct AxisMotion {
    long speed, limit, acceleration, deceleration;
} AxisMotion;
typedef struct MovingObject {
    long x, y, z;
    unsigned char unknown_00c[0x94 - 0x0c];
    unsigned char negative_x, negative_y, negative_z;
    unsigned char unknown_097[0xa8 - 0x97];
    AxisMotion axis[3];
    long target_x, target_y, target_z;
} MovingObject;

typedef char actor_view_layout_verified[
    (sizeof(long) == 4 && sizeof(TransitionActor) == 0xd8 &&
     offsetof(TransitionActor, x) == 0x00 && offsetof(TransitionActor, profile) == 0x38 &&
     offsetof(TransitionActor, unknown_95) == 0x95 &&
     offsetof(TransitionActor, unknown_9a) == 0x9a &&
     offsetof(TransitionActor, unknown_ac) == 0xac &&
     offsetof(TransitionActor, unknown_b0) == 0xb0 &&
     offsetof(TransitionActor, unknown_b4) == 0xb4 &&
     offsetof(TransitionActor, unknown_b8) == 0xb8 &&
     offsetof(TransitionActor, unknown_c0) == 0xc0 &&
     offsetof(TransitionActor, unknown_c4) == 0xc4 &&
     offsetof(TransitionActor, unknown_cc) == 0xcc) ? 1 : -1];
typedef char moving_object_view_layout_verified[
    (sizeof(AxisMotion) == 0x10 && sizeof(MovingObject) == 0xe4 &&
     offsetof(MovingObject, negative_x) == 0x94 &&
     offsetof(MovingObject, axis) == 0xa8 &&
     offsetof(MovingObject, target_x) == 0xd8) ? 1 : -1];

extern TransitionActor *g_focus;
extern void advance_object_motion(MovingObject *);
extern int land_on_support(TransitionActor *);

int eng3_01460(TransitionActor *p)
{
    long threshold = 0;

    if (*(signed char *)g_engine_interface.context_004 == 8) {
        threshold = 0x1c00000;
        if (g_focus->profile == 0) {
            long x_sector = (long)((unsigned long)p->x & 0xff800000UL);
            if (x_sector > 0x37000000 && x_sector < 0x41000000)
                threshold = 0x1400000;
        }
    }

    advance_object_motion((MovingObject *)p);
    p->unknown_9a = 0;
    if (p->unknown_b8 == 0) {
        p->unknown_c0 = p->unknown_c4;
        p->unknown_c4 = 0;
        p->unknown_95 = 0;
        p->unknown_b4 = p->unknown_b0;
        p->unknown_b0 = 0;
    }
    if (p->unknown_95 != 0)
        return 0;

    if (*(signed char *)g_engine_interface.context_004 == 8 && p->y >= threshold) {
        p->unknown_b8 >>= 1;
        p->unknown_c4 = p->unknown_c0;
        p->unknown_b0 = p->unknown_b4;
        p->unknown_c0 = 0;
        p->unknown_95 = 0xff;
        p->unknown_ac >>= 1;
        p->unknown_b4 = 0;
        p->unknown_9a = 1;
        p->unknown_cc >>= 1;
        if (p->unknown_b8 == 0)
            return 1;
    }

    if ((*(signed char *)g_engine_interface.context_004 == 10 ||
         *(signed char *)g_engine_interface.context_004 == 2) && land_on_support(p)) {
        p->unknown_b8 >>= 1;
        p->unknown_c4 = p->unknown_c0;
        p->unknown_b0 = p->unknown_b4;
        p->unknown_c0 = 0;
        p->unknown_95 = 0xff;
        p->unknown_ac >>= 1;
        p->unknown_b4 = 0;
        p->unknown_9a = 1;
        p->unknown_cc >>= 1;
        if (p->unknown_b8 == 0)
            return 1;
    }
    return 0;
}

extern void profile_extent_31ec0(TransitionActor *, short *, int);

int eng3_01600(TransitionActor *p)
{
    long threshold = 0;
    short delta[6];

    if (*(signed char *)g_engine_interface.context_004 == 2)
        threshold = 0x1c00000;
    if (*(signed char *)g_engine_interface.context_004 == 8) {
        threshold = 0x1c00000;
        if (g_focus->profile == 0) {
            long x_sector = (long)((unsigned long)p->x & 0xff800000UL);
            if (x_sector > 0x37000000 && x_sector < 0x41000000)
                threshold = 0x1400000;
        }
    }
    if (*(signed char *)g_engine_interface.context_004 == 10)
        threshold = 0x400000;
    advance_object_motion((MovingObject *)p);
    p->unknown_9a = 0;
    if (p->unknown_b8 == 0) {
        p->unknown_c0 = p->unknown_c4;
        p->unknown_c4 = 0;
        p->unknown_95 = 0;
        p->unknown_b4 = p->unknown_b0;
        p->unknown_b0 = 0;
    }
    if (p->unknown_95 != 0)
        return 0;
    if ((p->render_flags & 0x10000000) && p->sprite != 0) {
        profile_extent_31ec0(p, delta, 1);
        p->y += (long)delta[3] << 15;
    }
    if (*(signed char *)g_engine_interface.context_004 == 2 && p->y >= threshold) {
        p->unknown_b8 >>= 1;
        p->unknown_c4 = p->unknown_c0;
        p->unknown_c0 = 0;
        p->unknown_ac >>= 1;
        p->unknown_95 = 0xff;
        p->unknown_b0 = p->unknown_b4;
        p->unknown_b4 = 0;
        p->unknown_9a = 1;
        p->unknown_cc >>= 1;
        if (p->unknown_b8 == 0) {
            if (p->render_flags & 0x10000000)
                p->y -= (long)delta[3] << 15;
            return 1;
        }
    }
    if ((*(signed char *)g_engine_interface.context_004 == 10 ||
         *(signed char *)g_engine_interface.context_004 == 8) && land_on_support(p)) {
        p->unknown_b8 >>= 1;
        p->unknown_c4 = p->unknown_c0;
        p->unknown_b0 = p->unknown_b4;
        p->unknown_c0 = 0;
        p->unknown_95 = 0xff;
        p->unknown_ac >>= 1;
        p->unknown_b4 = 0;
        p->unknown_9a = 1;
        p->unknown_cc >>= 1;
        if (p->unknown_b8 == 0) {
            if (p->render_flags & 0x10000000)
                p->y -= (long)delta[3] << 15;
            return 1;
        }
    }
    if ((p->render_flags & 0x10000000) && p->sprite != 0) {
        profile_extent_31ec0(p, delta, 1);
        p->y -= (long)delta[3] << 15;
    }
    return 0;
}

void eng3_01870(void)
{
    if (*(unsigned char *)g_engine_interface.context_004 == 8)
        eng3_03290();
}
void eng3_01880(void)
{
    if (*(unsigned char *)g_engine_interface.context_004 == 8)
        eng3_03610();
}

void eng3_01890(AnimationActorView *actor)
{
    const AnimationRecord *frame;
    short delta_x, delta_y, delta_z;

    --actor->animation_remaining_f8;
    if (actor->animation_remaining_f8 < 0) {
        do {
            ++actor->animation_index_f4;
            frame = actor->animation_frames_f0 + actor->animation_index_f4;
            delta_x = frame->x;
            delta_y = frame->y;
            delta_z = frame->z;
            if (delta_x == 0x7fff) {
                int command = delta_y;
                if (command != -25) {
                    if (command == -6)
                        actor->animation_command_2e = 0;
                } else {
                    g_eng3_actor_431d4 = actor->attachment_5c;
                }
            }
        } while (delta_x == 0x7fff);
        actor->animation_remaining_f8 =
            actor->animation_frames_f0[actor->animation_index_f4].duration;
        frame = actor->animation_frames_f0 + actor->animation_index_f4;
    } else {
        frame = actor->animation_frames_f0 + actor->animation_index_f4;
        delta_x = frame->x;
        delta_y = frame->y;
        delta_z = frame->z;
    }

    actor->x += (long)delta_x << 16;
    actor->y += (long)delta_y << 16;
    actor->z += (long)delta_z << 16;
    actor->rotation_x_8e += frame->rotation_x;
    actor->rotation_y_90 += frame->rotation_y;
    actor->rotation_z_92 += frame->rotation_z;
    actor->rotation_y_90 &= 0x0fff;
    actor->rotation_z_92 &= 0x0fff;
}
