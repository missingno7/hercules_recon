/* Action groups, motion and the fixed-angle tables: the unit behind actor_unit.c in both engines, in original order
 * (ENG1 0x2af80..0x2c02f, ENG3 0x1f360..0x1f82f). ENG1 compiles it with /DHERCULES_ENGINE1, ENG3 with /DHERCULES_ENGINE3.
 *
 * It is a unit of its own because of eng1_native_code_target_002b130: VC5 compiles that function to the original operand order only
 * with few declarations in front of it, never behind the functions of actor_unit.c. Where the unit starts is not proven: the
 * four functions before 0x2af80 fit either unit.
 */
#include "engine_interface.h"
#include "actor_types.h"

/* An action group: entry 0 counts the actors that follow; -1 is a free group. */
typedef union PendingActionGroup {
    long count;
    NStype *entries[1];
} PendingActionGroup;

extern PendingActionGroup *g_sprite_action_groups[];
extern unsigned short g_obj_action_group_count;
extern unsigned short g_object_pool_value_14;                   /* actors that a group can hold */

/* The callbacks of the actor pools (actor_pools.cpp), by kind. */
extern NASjump *g_title_object_normal_callbacks;
extern SPASjump *g_middle_dispatch;
extern SPASjump *g_pool_alternate_dispatch;

NStype *spawn_normal(long x, long y, long z, unsigned short type);
NStype *spawn_middle(long x, long y, long z, unsigned short type);
NStype *spawn_kind(long x, long y, long z, unsigned short type);
int remove_actor_variant(NStype *p);
int actor_bounds_2a880(NStype *p, CollisionBox *box, unsigned short mode);
int land_on_support(NStype *p);
int land_on_ground(NStype *p);
void *title_0c450(void **slot, unsigned long bytes, unsigned long flags);

extern short g_243e0[1024];                                     /* sine, 1024 steps */
extern long g_tangent_quarter_degrees[360];                    /* tangent, quarter degrees */

void release_pending_action(PendingActionGroup *group);

int initialize_pending_action_groups(void)
{
    int index = 0;

    while (index < g_obj_action_group_count) {
        if (!title_0c450(
                (void **)&g_sprite_action_groups[index],
                (unsigned int)g_object_pool_value_14 << 2,
                0))
            return 0;

        g_sprite_action_groups[index]->count = -1;
        ++index;
    }

    return 1;
}

PendingActionGroup *acquire_pending_action_group(void)
{
    unsigned short index;
    unsigned short count = g_obj_action_group_count;

    for (index = 0; index < count; ++index) {
        if (g_sprite_action_groups[index]->count == -1) {
            g_sprite_action_groups[index]->count = 0;
            return g_sprite_action_groups[index];
        }
    }
    return 0;
}

PendingActionGroup *retire_pending_action_group(PendingActionGroup *group)
{
    unsigned short index;
    PendingActionGroup *entry;
    PendingActionGroup *result = group;

    for (index = 0; index < g_obj_action_group_count; ++index) {
        entry = g_sprite_action_groups[index];
        if (entry == group) {
            entry->count = -1;
            result = 0;
        }
    }
    return result;
}

NStype *append_normal_action(PendingActionGroup *group,
                            long x, long y, long z, int kind)
{
    NStype *actor;

    if (group->count < g_object_pool_value_14) {
        actor = spawn_normal(x, y, z, kind);
        if (actor) {
            g_title_object_normal_callbacks[kind & 0x1ff].init(actor);
            group->entries[group->count = (long)((unsigned long)group->count + 1)] = actor;
            return actor;
        }
    }
    return 0;
}

NStype *append_middle_action(PendingActionGroup *group, long x, long y, long z, int kind, int profile)
{
    NStype *actor;

    if (group->count < g_object_pool_value_14) {
        actor = spawn_middle(x, y, z, kind);
        if (actor) {
            actor->CurMap = profile;
            g_middle_dispatch[kind & 0x1ff].init(actor);
            group->entries[++group->count] = actor;
            return actor;
        }
    }
    return 0;
}

NStype *append_kind_action(PendingActionGroup *group,
                          long x, long y, long z, int kind)
{
    NStype *actor;

    if (group->count < g_object_pool_value_14) {
        actor = spawn_kind(x, y, z, kind);
        if (actor) {
            g_pool_alternate_dispatch[kind & 0x1ff].init(actor);
            group->entries[group->count = (long)((unsigned long)group->count + 1)] = actor;
            return actor;
        }
    }
    return 0;
}

int eng1_native_code_target_002b130(NStype *actor)
{
    unsigned short kind;
    unsigned long record_index;
    SPListTab *records;
    PendingActionGroup *group;
    long z;
    long y;
    long x;
    unsigned short class_bits;
    unsigned short sprite = 0;
    NStype *child;
    records = (SPListTab *)actor->Aux2Ptr;
    if (records != 0) {
        group = acquire_pending_action_group();
        if (group != 0) {
            records = (SPListTab *)actor->Aux2Ptr;
            actor->Aux3Ptr = group;
            for (record_index = 0; (kind = records[record_index].type) != 0; ++record_index) {
                child = 0;
                if (group->count < (long)g_object_pool_value_14) {
                    class_bits = kind & 0x7000;
                    x = actor->Xpos + (records[record_index].x << 16);
                    y = actor->Ypos + (records[record_index].y << 16);
                    z = actor->Zpos + (records[record_index].z << 16);
                    sprite = records[record_index].frame;
                    if (class_bits == 0) {
                        child = spawn_normal(x, y, z, kind);
                        if (child != 0) {
                            records = (SPListTab *)actor->Aux2Ptr;
                            child->NAStatus = records[record_index].val;
                            g_title_object_normal_callbacks[kind & 0x1ff].init(child);
                        }
                    }
                    if (class_bits == 0x4000) {
                        child = spawn_middle(x, y, z, kind);
                        if (child != 0) {
                            records = (SPListTab *)actor->Aux2Ptr;
                            child->NAStatus = records[record_index].val;
                            g_middle_dispatch[kind & 0x1ff].init(child);
                        }
                    }
                    if (class_bits == 0x2000) {
                        child = spawn_kind(x, y, z, kind);
                        if (child != 0) {
                            records = (SPListTab *)actor->Aux2Ptr;
                            child->NAStatus = records[record_index].val;
                            g_pool_alternate_dispatch[kind & 0x1ff].init(child);
                        }
                    }
                }
                if (child == 0) {
                    release_pending_action(group);
                    actor->Aux3Ptr = 0;
                    return 0;
                }

                group->entries[++group->count] = child;
                if (sprite != 0)
                    child->Frame = sprite;
                records = (SPListTab *)actor->Aux2Ptr;
            }
            return 1;
        }
    }
    return 0;
}

void remove_counted_value(long *list, long value)
{
    int count, i;
    if (list) {
        count = list[0];
        for (i = 1; i <= count; ++i) {
            if (list[i] == value) {
                for (; i < count; ++i) list[i] = list[i+1];
                if (count-- < 0) count = 0;
                list[0] = count;
            }
        }
    }
}

void release_pending_action(PendingActionGroup *group)
{
    unsigned short group_index;

    for (group_index = 0; group_index < g_obj_action_group_count; ++group_index) {
        PendingActionGroup **slot = &g_sprite_action_groups[group_index];
        if (*slot == group) {
            long initial_count = group->count;
            if (initial_count != -1) {
                unsigned short item_index = 0;
                if (initial_count > 0) {
                    do {
                        ++item_index;
                        remove_actor_variant(group->entries[item_index]);
                    } while (item_index < group->count);
                }
                (*slot)->count = -1;
            }
        }
    }
}

/* ---- motion ---- */

void advance_planar_motion(NStype *p)
{
    p->XvelActing += p->XaccActing - p->XdecActing;
    if (p->XvelActing < 0) p->XvelActing = 0;
    if (p->XvelActing > p->XmaxActing) p->XvelActing = p->XmaxActing;
    p->YvelActing += p->YaccActing - p->YdecActing;
    if (p->YvelActing < 0) p->YvelActing = 0;
    if (p->YvelActing > p->YmaxActing) p->YvelActing = p->YmaxActing;
    if (p->Xdir) p->Xpos -= p->XvelActing;
    else p->Xpos += p->XvelActing;
    if (p->Ydir) p->Ypos -= p->YvelActing;
    else p->Ypos += p->YvelActing;
}

void advance_vertical_motion(NStype *p)
{
    p->ZvelActing += p->ZaccActing - p->ZdecActing;
    if (p->ZvelActing < 0) p->ZvelActing = 0;
    if (p->ZvelActing > p->ZmaxActing) p->ZvelActing = p->ZmaxActing;
    if (p->Zdir) p->Zpos -= p->ZvelActing;
    else p->Zpos += p->ZvelActing;
}

void advance_object_motion(NStype *p)
{
    p->XvelActing += p->XaccActing - p->XdecActing;
    if (p->XvelActing < 0) p->XvelActing = 0;
    if (p->XvelActing > p->XmaxActing) p->XvelActing = p->XmaxActing;
    p->YvelActing += p->YaccActing - p->YdecActing;
    if (p->YvelActing < 0) p->YvelActing = 0;
    if (p->YvelActing > p->YmaxActing) p->YvelActing = p->YmaxActing;
    p->ZvelActing += p->ZaccActing - p->ZdecActing;
    if (p->ZvelActing < 0) p->ZvelActing = 0;
    if (p->ZvelActing > p->ZmaxActing) p->ZvelActing = p->ZmaxActing;
    if (p->Xdir) p->Xpos -= p->XvelActing;
    else p->Xpos += p->XvelActing;
    if (p->Ydir) p->Ypos -= p->YvelActing;
    else p->Ypos += p->YvelActing;
    if (p->Zdir) p->Zpos -= p->ZvelActing;
    else p->Zpos += p->ZvelActing;
}

unsigned char eng1_native_code_target_002b5e0(NStype *p, NStype *target, unsigned char flags)
{
    unsigned char result = 0;
    CollisionBox bounds;
    long tx,ty,tz;
    if (target == 0) flags &= 0xf8;
    else {
        if (actor_bounds_2a880(target,&bounds,0)) {
            tx=(long)((((unsigned long)((long)bounds.max_x-bounds.min_x)<<15)&0xffff0000UL)+((unsigned long)(long)bounds.min_x<<16));
            ty=(long)((((unsigned long)((long)bounds.max_y-bounds.min_y)<<15)&0xffff0000UL)+((unsigned long)(long)bounds.min_y<<16));
            tz=(long)((((unsigned long)((long)bounds.max_z-bounds.min_z)<<15)&0xffff0000UL)+((unsigned long)(long)bounds.min_z<<16));
        } else {tx=target->Xpos;ty=target->Ypos;tz=target->Zpos;}
        if (flags & 1) {
            if (p->Xdir) {
                if (p->Xpos < tx) {
                    p->XvelActing -= p->XdecActing;
                    result |= 1;
                } else p->XvelActing += p->XaccActing;
            } else {
                if (p->Xpos > tx) {
                    p->XvelActing -= p->XdecActing;
                    result |= 1;
                } else p->XvelActing += p->XaccActing;
            }
            if (p->XvelActing < 0) {
                p->XvelActing = 0;
                p->Xdir = ~p->Xdir;
            }
            if (p->XvelActing > p->XmaxActing) p->XvelActing = p->XmaxActing;
        }
        if (flags & 2) {
            if (p->Ydir) {
                if (p->Ypos < ty) {
                    p->YvelActing -= p->YdecActing;
                    result |= 2;
                } else p->YvelActing += p->YaccActing;
            } else {
                if (p->Ypos > ty) {
                    p->YvelActing -= p->YdecActing;
                    result |= 2;
                } else p->YvelActing += p->YaccActing;
            }
            if (p->YvelActing < 0) {
                p->YvelActing = 0;
                p->Ydir = ~p->Ydir;
            }
            if (p->YvelActing > p->XmaxActing) p->YvelActing = p->YmaxActing;
        }
        if (flags & 4) {
            if (p->Zdir) {
                if (p->Zpos < tz) {
                    p->ZvelActing -= p->ZdecActing;
                    result |= 4;
                } else p->ZvelActing += p->ZaccActing;
            } else {
                if (p->Zpos > tz) {
                    p->ZvelActing -= p->ZdecActing;
                    result |= 4;
                } else p->ZvelActing += p->ZaccActing;
            }
            if (p->ZvelActing < 0) {
                p->ZvelActing = 0;
                p->Zdir = ~p->Zdir;
            }
            if (p->ZvelActing > p->XmaxActing) p->ZvelActing = p->ZmaxActing;
        }
    }
    if (flags & 8) {
        p->XvelActing += p->XaccActing - p->XdecActing;
        if (p->XvelActing < 0) p->XvelActing = 0;
        if (p->XvelActing > p->XmaxActing) p->XvelActing = p->XmaxActing;
    }
    if (flags & 16) {
        p->YvelActing += p->YaccActing - p->YdecActing;
        if (p->YvelActing < 0) p->YvelActing = 0;
        if (p->YvelActing > p->YmaxActing) p->YvelActing = p->YmaxActing;
    }
    if (flags & 32) {
        p->ZvelActing += p->ZaccActing - p->ZdecActing;
        if (p->ZvelActing < 0) p->ZvelActing = 0;
        if (p->ZvelActing > p->ZmaxActing) p->ZvelActing = p->ZmaxActing;
    }
    if (flags & 64) {
        p->XvelActing += p->XaccActing;
        if (p->XvelActing < 0) p->XvelActing = 0;
        if (p->XvelActing > p->XmaxActing) p->XvelActing = p->XmaxActing;
    }
    if (flags & 128) {
        p->YvelActing += p->YaccActing;
        if (p->YvelActing < 0) p->YvelActing = 0;
        if (p->YvelActing > p->YmaxActing) p->YvelActing = p->YmaxActing;
    }
    if (p->Xdir) p->Xpos -= p->XvelActing;
    else p->Xpos += p->XvelActing;
    if (p->Ydir) p->Ypos -= p->YvelActing;
    else p->Ypos += p->YvelActing;
    if (p->Zdir) p->Zpos -= p->ZvelActing;
    else p->Zpos += p->ZvelActing;
    return result;
}

unsigned char advance_target_motion(NStype *p, unsigned char flags)
{
    unsigned char result = 0;
    if (flags & 1) {
        if (p->Xdir) {
            if (p->Xpos < p->Xaim) {
                p->XvelActing -= p->XdecActing;
                result |= 1;
            } else p->XvelActing += p->XaccActing;
        } else {
            if (p->Xpos > p->Xaim) {
                p->XvelActing -= p->XdecActing;
                result |= 1;
            } else p->XvelActing += p->XaccActing;
        }
        if (p->XvelActing < 0) {
            p->XvelActing = 0;
            p->Xdir = ~p->Xdir;
        }
        if (p->XvelActing > p->XmaxActing) p->XvelActing = p->XmaxActing;
    }
    if (flags & 2) {
        if (p->Ydir) {
            if (p->Ypos < p->Yaim) {
                p->YvelActing -= p->YdecActing;
                result |= 2;
            } else p->YvelActing += p->YaccActing;
        } else {
            if (p->Ypos > p->Yaim) {
                p->YvelActing -= p->YdecActing;
                result |= 2;
            } else p->YvelActing += p->YaccActing;
        }
        if (p->YvelActing < 0) {
            p->YvelActing = 0;
            p->Ydir = ~p->Ydir;
        }
        if (p->YvelActing > p->XmaxActing) p->YvelActing = p->YmaxActing;
    }
    if (flags & 4) {
        if (p->Zdir) {
            if (p->Zpos < p->Zaim) {
                p->ZvelActing -= p->ZdecActing;
                result |= 4;
            } else p->ZvelActing += p->ZaccActing;
        } else {
            if (p->Zpos > p->Zaim) {
                p->ZvelActing -= p->ZdecActing;
                result |= 4;
            } else p->ZvelActing += p->ZaccActing;
        }
        if (p->ZvelActing < 0) {
            p->ZvelActing = 0;
            p->Zdir = ~p->Zdir;
        }
        if (p->ZvelActing > p->XmaxActing) p->ZvelActing = p->ZmaxActing;
    }
    if (flags & 8) {
        p->XvelActing += p->XaccActing - p->XdecActing;
        if (p->XvelActing < 0) p->XvelActing = 0;
        if (p->XvelActing > p->XmaxActing) p->XvelActing = p->XmaxActing;
    }
    if (flags & 16) {
        p->YvelActing += p->YaccActing - p->YdecActing;
        if (p->YvelActing < 0) p->YvelActing = 0;
        if (p->YvelActing > p->YmaxActing) p->YvelActing = p->YmaxActing;
    }
    if (flags & 32) {
        p->ZvelActing += p->ZaccActing - p->ZdecActing;
        if (p->ZvelActing < 0) p->ZvelActing = 0;
        if (p->ZvelActing > p->ZmaxActing) p->ZvelActing = p->ZmaxActing;
    }
    if (p->Xdir) p->Xpos -= p->XvelActing;
    else p->Xpos += p->XvelActing;
    if (p->Ydir) p->Ypos -= p->YvelActing;
    else p->Ypos += p->YvelActing;
    if (p->Zdir) p->Zpos -= p->ZvelActing;
    else p->Zpos += p->ZvelActing;
    return result;
}

int damped_contact_motion(NStype *p)
{
    int result=0;
    advance_object_motion(p);
    if (p->YvelActing==0) {
        p->YaccActing=p->YdecActing;
        p->YdecActing=0;
        p->Ydir=0;
        p->XdecActing=p->XaccActing;
        p->XaccActing=0;
    }
    if (!p->Ydir && land_on_support(p)) {
        p->YdecActing=p->YaccActing;
        p->YvelActing>>=1;
        p->XmaxActing>>=1;
        p->YaccActing=0;
        p->Ydir=255;
        p->XaccActing=p->XdecActing;
        p->XdecActing=0;
        result=1;
        p->ZmaxActing>>=1;
        if (!p->YvelActing)result=3;
    }
    return result;
}

int contact_motion(NStype *p)
{
    int result=0;
    p->XvelActing += p->XaccActing - p->XdecActing;
    if (p->XvelActing<0)p->XvelActing=0;
    if (p->XvelActing>p->XmaxActing)p->XvelActing=p->XmaxActing;
    p->YvelActing += p->YaccActing - p->YdecActing;
    if (p->YvelActing<0)p->YvelActing=0;
    if (p->YvelActing>p->YmaxActing)p->YvelActing=p->YmaxActing;
    p->ZvelActing += p->ZaccActing - p->ZdecActing;
    if (p->ZvelActing<0)p->ZvelActing=0;
    if (p->ZvelActing>p->ZmaxActing)p->ZvelActing=p->ZmaxActing;
    if (p->Xdir)p->Xpos -= p->XvelActing;
    else p->Xpos += p->XvelActing;
    if (p->Ydir)p->Ypos -= p->YvelActing;
    else p->Ypos += p->YvelActing;
    if (p->Zdir)p->Zpos -= p->ZvelActing;
    else p->Zpos += p->ZvelActing;
    if (p->YvelActing==0) {
        p->YaccActing=p->YdecActing;
        p->YdecActing=0;
        p->Ydir=0;
        p->XdecActing=p->XaccActing;
        p->XaccActing=0;
    }
    if (!p->Ydir && land_on_ground(p)) {
        p->YvelActing>>=1;
        p->YdecActing=p->YaccActing;
        p->YaccActing=0;
        p->Ydir=255;
        p->XaccActing=p->XdecActing;
        p->XdecActing=0;
        result=1;
        if (!p->YvelActing)result=3;
    }
    return result;
}

/* ---- fixed angles: 0x4000 is a quarter degree ---- */

#ifdef HERCULES_ENGINE1
long rounded_sine_angle(long angle)
{
    return (long)g_243e0[((angle / 45 + 256) >> 9) & 1023] * 2;
}

long cosine_angle(long angle)
{
    return (long)g_243e0[((angle / 45 >> 9) + 256) & 1023] * 2;
}
#endif

long lookup_tangent_angle(unsigned short a, unsigned short b)
{
    long ratio;
    int lo = 0, hi = 359, mid;

    if (!a)
        return 0x5a0000;
    ratio = ((long)b << 16) / a;
    mid = 179;
    while (g_tangent_quarter_degrees[mid] != ratio) {
        if (g_tangent_quarter_degrees[mid] < ratio)
            lo = mid;
        else
            hi = mid;
        if (lo >= hi - 1)
            return lo << 14;
        mid = (hi - lo) / 2 + lo;
    }
    return mid << 14;
}

#ifdef HERCULES_ENGINE1
unsigned short lookup_cosine_phase(int a, int b)
{
    long ratio;
    int lo = 0, hi = 511, mid, value;
    if (!b) return 0;
    if (!a) return 255;
    ratio = (long)((unsigned long)a << 15) / b;
    mid = 255;
    value = g_243e0[mid + 256];
    while (value != ratio) {
        if (value > ratio) lo = mid;
        else hi = mid;
        if (lo >= hi - 1) return (unsigned short)lo;
        mid = (hi - lo) / 2 + lo;
        value = g_243e0[mid + 256];
    }
    return (unsigned short)mid;
}
#endif

 /* extern "C" */
