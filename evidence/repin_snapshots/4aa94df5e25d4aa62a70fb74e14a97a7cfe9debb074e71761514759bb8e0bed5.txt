/* Private behavioral reconstruction of ENG1's 0x283e0, 0x28820, and 0x28aa0
 * actor-program interpreters.  Command data types are shared with the adopted
 * frame-program provider.  Shared frame helpers are external dependencies. */
#include "read_guard.h"

static short eng1_inc_word(short value)
{
    return (short)((unsigned short)value + 1);
}

static short eng1_neg_word(short value)
{
    return (short)(0U - (unsigned short)value);
}

static short eng1_guard_read_word(const short *program, short index,
                                  const char *site)
{
    eng1_guard_program_read((const void *)program, (long)index, 2U, 2U, site);
    return program[index];
}

static long eng1_fixed16(short value)
{
    return (long)((unsigned long)(long)value << 16);
}

static long eng1_fixed8(short value)
{
    return (long)((unsigned long)(long)value << 8);
}

static void eng1_add_fixed(long *value, short amount, int subtract)
{
    unsigned long left = (unsigned long)*value;
    unsigned long right = (unsigned long)eng1_fixed16(amount);
    *value = (long)(subtract ? left - right : left + right);
}

static void eng1_run_action_callback(Actor *actor, short index)
{
    Eng1ActorCallback *callbacks;

    callbacks = (Eng1ActorCallback *)(unsigned long)g_configuration_dword_71384;
    callbacks[index](actor);
}

static void eng1_update_angle(short *current, short *delta,
                              short target, int direction)
{
    int distance = (int)target - (int)*current;
    int step = (int)*delta;
    int magnitude;
    int step_magnitude;
    int next;

    if (*delta == 0) return;

    magnitude = (distance < 0) ? -distance : distance;
    step_magnitude = (step < 0) ? -step : step;
    if (magnitude < step_magnitude) {
        *current = target;
        *delta = 0;
        *current = (short)((unsigned short)*current & 0x03ff);
        return;
    }

    next = (int)*current + direction * step;
    *current = (short)((unsigned short)next & 0x03ff);
}

static void eng1_update_triple_angles(Actor *actor,
                                     Eng1AnimationControl *control)
{
    eng1_update_angle(&actor->angle_yaw, &control->yaw_step,
                      control->yaw_target, -1);
    eng1_update_angle(&actor->angle_pitch, &control->pitch_step,
                      control->pitch_target, 1);
    eng1_update_angle(&actor->angle_roll, &control->roll_step,
                      control->roll_target, 1);
}

static void eng1_copy_kind_position(Actor *actor)
{
    unsigned char *position;
    unsigned long address;

    if (actor->unknown_058 == 0) return;
    address = (unsigned long)actor->unknown_058 +
              (unsigned long)g_kind_info[(unsigned short)actor->frame_group].owner;
    position = (unsigned char *)address;
    actor->x = *(long *)(position + 0);
    actor->y = *(long *)(position + 4);
    actor->z = *(long *)(position + 8);
}

static void eng1_pair_flags(Actor *actor, short opcode, short operand)
{
    unsigned long mask;

    mask = (unsigned long)(long)operand;
    switch (opcode) {
    case -20:
        actor->render_flags |= mask;
        break;
    case -21:
        actor->render_flags |= ((unsigned long)(unsigned short)operand << 16);
        break;
    case -22:
        actor->render_flags &= ~mask;
        break;
    case -23:
        actor->render_flags &= ~((unsigned long)(unsigned short)operand << 16);
        break;
    case -29:
        actor->flags |= mask;
        break;
    case -30:
        actor->flags &= ~mask;
        break;
    }
}



static void eng1_store_angle(Actor *actor, Eng1AnimationControl *control,
                             short opcode, short target, short divisor)
{
    if (opcode == -33 || opcode == -36) {
        control->yaw_target = target;
        control->yaw_step = (short)wrapped_ratio((int)actor->angle_yaw,
                                                (int)target, (int)divisor);
    } else if (opcode == -34 || opcode == -37) {
        control->pitch_target = target;
        control->pitch_step = (short)wrapped_ratio((int)actor->angle_pitch,
                                                  (int)target, (int)divisor);
    } else {
        control->roll_target = target;
        control->roll_step = (short)wrapped_ratio((int)actor->angle_roll,
                                                 (int)target, (int)divisor);
    }
}
