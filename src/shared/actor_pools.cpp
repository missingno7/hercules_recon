/* Actor pools: allocation, initialization and removal of the three actor kinds, the command records of ENG1 and the
 * animation interpreters.
 *
 * One unit of all three modules, in original order (TITLE 0x8900..0x97af, ENG1 0x26f70..0x2915f, ENG3 0x1c8a0..0x1e27f);
 * each module's link keeps the functions that module calls. ENG1 compiles it with /DHERCULES_ENGINE1, ENG3 with
 * /DHERCULES_ENGINE3, TITLE with neither.
 *
 * Pool NAS holds normal actors (NStype), SPAS special ones (SPtype, Type bit 0x4000), TAS temporary ones (TStype, Type bit
 * 0x2000); the function names say normal, middle and alternate. Type bit 0x8000 selects the high part of a pool. Slots are
 * free while Type is 0. The scans write the pool tables out at each use, as the original reads them again each time.
 *
 * C++: the operand order of the type table reads (TITLE 0x8a50, 0x8ed0) and of the last statement of command -47 (ENG1 0x283e0,
 * ENG3 0x1dbc0) comes out right only with the C++ compiler; the functions from the path steps on are C (actor_unit.c). The unit
 * boundary lies between 0x283e0 and the first function that needs C (ENG3 0x1e6d0); the interpreters are kept together. */

#include <stdlib.h>

extern "C" {
#include "engine_interface.h"
#include "actor_types.h"

#if defined(HERCULES_ENGINE1) || defined(HERCULES_ENGINE3)
#define ENGINE_MODULE
#endif

/* ---- pool storage, sizes and type tables: set by configure_actor_pools ---- */

extern NStype *g_title_frame_main_pool;
extern SPtype *g_2df4c;
extern TStype *g_2dfa0;

extern unsigned short g_object_normal_capacity;
extern unsigned short g_low_normal_start;
extern unsigned short g_object_normal_split;
extern unsigned short g_actor_normal_low_cursor;
extern unsigned short g_sprite_next_high_normal;

extern unsigned short g_actor_middle_capacity;
extern unsigned short g_middle_low_base;
extern unsigned short g_pool_middle_high_base;
extern unsigned short g_title_actor_middle_low_cursor;
extern unsigned short g_actor_high_middle_cursor;

extern unsigned short g_pool_config_alternate_capacity;
extern unsigned short g_title_alternate_low_start;
extern unsigned short g_title_object_alternate_high_start;
extern unsigned short g_pool_alternate_low_cursor;
extern unsigned short g_pool_high_alt_cursor;

extern TypeFill *g_actor_pool_normal_kinds;
extern NASjump *g_title_object_normal_callbacks;
extern TypeSFill *g_actor_pool_middle_types;
extern SPASjump *g_middle_dispatch;
extern TypeSFill *g_object_alternate_kinds;
extern SPASjump *g_pool_alternate_dispatch;

extern NasMetrics g_26980[];
#ifdef HERCULES_ENGINE1
#include "../eng1/actor_pipeline_storage.h"
/* ENG1 0x71860: our ENG1 source still keeps this buffer inside one pipeline storage object. */
#define OBJECT_BUFFER (&g_actor_pipeline_storage_71440.byte_cells[0x420])
#else
extern unsigned char g_obj_buffer_2c000[0x80];
#define OBJECT_BUFFER g_obj_buffer_2c000
#endif
extern unsigned short g_object_pool_value_14;
extern unsigned short g_obj_action_group_count;
extern long *g_sprite_action_groups[];
extern NASspec *g_object_config_value_30;
extern NASfink *g_config_fn_34;
extern SPECjump *g_sprite_pool_value_38;
extern LUPtrig *g_actor_spatial_types;
extern unsigned short *g_actor_config_44;

/* ---- placement records ---- */

/* Trigger lists of the loaded maps, by NStype.CurMap. Twenty rows: the next cells of ENG1 (6fee8..6ff88) and ENG3
   (3fbd0..3fc70) bound the same 0xa0 bytes. */
#if defined(HERCULES_ENGINE1) || defined(HERCULES_ENGINE3)
/* The accepted engine rows still take this cell from resource_data.c and kind_info_storage.c. */
extern TriggerWorld g_kind_info[20];
#else
/* Unreferenced in TITLE; the engines keep two cells of the actor unit here (ENG1 6fed8, 6fedc). */
static unsigned char g_unused_2a090[0x10] = {0};
TriggerWorld g_kind_info[20] = {0};
#endif

/* The map that is drawn as one special frame: a cell of its own in the engines, a member of TITLE's sprite view. */
#ifdef ENGINE_MODULE
extern signed char g_special_frame_index_value;
#define SPECIAL_FRAME_MAP g_special_frame_index_value
#else
#include "../title/title_sprite_view.h"
#define SPECIAL_FRAME_MAP g_sprite_view.layer_23
#endif

/* ---- other units ---- */

void clear_actor(NStype *actor);
void hide_and_unlink(NStype *actor);
void detach_attachment(NStype *actor);
void detach_child(NStype *actor);
void detach_buffer(NStype *actor);
void unlink_12c(NStype *actor);
void unlink_0e4(NStype *actor);
#if defined(HERCULES_ENGINE1) || defined(HERCULES_ENGINE3)
void release_pending_action(void *group);
#else
void title_01dd0(...);
#endif
void advance_frame(NStype *actor);
void select_frame(NStype *actor, int index);
void spawn_actor_with_owner(NStype *actor, long x, long y, long z, short type);
void title_17ad0(long x, long y, long z, short type, int map);
void LinkedSoundFx_6da0(short sound, NStype *actor);
void RemoveFxLinks_7ef6(NStype *actor);
int wrapped_ratio(int from, int to, int steps);
int random_limit(int limit);
void *title_0c450(void **slot, unsigned long bytes, unsigned long flags);
extern unsigned short *g_command_slot_storage_71320[20];

/* ---- this unit ---- */

NStype *allocate_normal_actor(unsigned short type);
void initialize_normal_actor(NStype *actor);
int remove_actor(NStype *actor);
SPtype *allocate_middle_actor(unsigned short type);
void initialize_middle_actor(SPtype *actor);
int remove_actor_variant(NStype *actor);
TStype *allocate_alternate_actor(unsigned short type);
void initialize_alternate_actor(TStype *actor);
int release_actor(NStype *actor);
void clear_command_high_bit(NStype *actor);

/* ---- normal actors ---- */

NStype *allocate_normal_actor(unsigned short type)
{
    int i;

    if (type & 0x8000) {
        for (i = g_sprite_next_high_normal; i < g_object_normal_capacity; i++) {
            if (g_title_frame_main_pool[i].Type == 0)
                break;
        }
        if (i < g_object_normal_capacity) {
            g_sprite_next_high_normal = i;
            return &g_title_frame_main_pool[i];
        }
        for (i = g_object_normal_split; i < g_sprite_next_high_normal; i++) {
            if (g_title_frame_main_pool[i].Type == 0)
                break;
        }
        if (i < g_sprite_next_high_normal) {
            g_sprite_next_high_normal = i;
            return &g_title_frame_main_pool[i];
        }
        return 0;
    }
    for (i = g_actor_normal_low_cursor; i < g_object_normal_split; i++) {
        if (g_title_frame_main_pool[i].Type == 0)
            break;
    }
    if (i < g_object_normal_split) {
        g_actor_normal_low_cursor = i;
        return &g_title_frame_main_pool[i];
    }
    for (i = g_low_normal_start; i < g_actor_normal_low_cursor; i++) {
        if (g_title_frame_main_pool[i].Type == 0)
            break;
    }
    if (i < g_actor_normal_low_cursor) {
        g_actor_normal_low_cursor = i;
        return &g_title_frame_main_pool[i];
    }
    return 0;
}

/* The actor of a placement record of map `map`. */
NStype *place_normal_actor(NAStrig *trigger, int map)
{
    unsigned short type;
    unsigned long triggers;
    NStype *actor;

    type = trigger->Type;
    actor = allocate_normal_actor(type);
    if (actor != 0) {
        initialize_normal_actor(actor);
        trigger->status |= 0x8000;
        actor->Type = type;
        actor->Old_Xpos = actor->Xpos = trigger->Xpos;
        actor->Old_Ypos = actor->Ypos = trigger->Ypos;
        actor->Old_Zpos = actor->Zpos = trigger->Zpos;
        actor->NAStatus = trigger->special;

        actor->Xdir = (unsigned char)-((trigger->status >> 12) & 1);
        actor->pCtrl |= (actor->Ydir & 0x20) | (actor->Xdir & 0x10);

        actor->Dbase = (unsigned char)g_actor_pool_normal_kinds[trigger->Type].Dbase;
        actor->Atable = g_actor_pool_normal_kinds[trigger->Type].Atable;
        actor->Aux1Ptr = g_actor_pool_normal_kinds[trigger->Type].Aux1Ptr;
        actor->Aux2Ptr = g_actor_pool_normal_kinds[trigger->Type].Aux2Ptr;
        triggers = (unsigned long)g_kind_info[map].triggers;
        actor->CurMap = (unsigned short)map;
        actor->Trigger = (void *)((unsigned long)trigger - triggers);
        g_title_object_normal_callbacks[type].init(actor);
    }
    return actor;
}

NStype *spawn_normal(long x, long y, long z, unsigned short type)
{
    NStype *actor;

    actor = allocate_normal_actor(type);
    if (actor != 0) {
        initialize_normal_actor(actor);
        actor->Type = type;
        actor->Xpos = x;
        actor->Old_Xpos = x;
        actor->Ypos = y;
        actor->Old_Ypos = y;
        actor->Zpos = z;
        actor->Old_Zpos = z;
        actor->Dbase = (unsigned char)g_actor_pool_normal_kinds[type].Dbase;
        actor->Atable = g_actor_pool_normal_kinds[type].Atable;
        actor->Aux1Ptr = g_actor_pool_normal_kinds[type].Aux1Ptr;
        actor->Aux2Ptr = g_actor_pool_normal_kinds[type].Aux2Ptr;
    }
    return actor;
}

/* Takes an actor of any kind out of the game: 1 when its slot is free, 0 when its placement record keeps it. */
int remove_actor(NStype *actor)
{
    char *trigger;
    unsigned short map;
    unsigned short status;

    if (actor->Type & 0x6000)
        return remove_actor_variant(actor);
    if (actor->Type == 0)
        return 1;
    if (actor->pCtrl & 0x800) {
        hide_and_unlink(actor);
        return 0;
    }
    if (actor->Class & 0x10000000) {
        unlink_12c(actor);
        actor->Type = 0;
        clear_actor(actor);
        return 1;
    }
    if (actor->Aux3Ptr)
#if defined(HERCULES_ENGINE1) || defined(HERCULES_ENGINE3)
        release_pending_action(actor->Aux3Ptr);
#else
        title_01dd0(actor->Aux3Ptr);    /* TITLE has no action groups: its empty handler */
#endif
    trigger = (char *)actor->Trigger;
    if (actor->Trigger == 0) {
        clear_command_high_bit(actor);
        detach_attachment(actor);
        detach_child(actor);
        detach_buffer(actor);
        unlink_12c(actor);
        unlink_0e4(actor);
        /* The original stores the low word of the (null) trigger. */
        actor->Type = (unsigned short)(unsigned long)trigger;
        clear_actor(actor);
        return 1;
    }
    map = actor->CurMap;
    status = ((NAStrig *)(trigger + (long)g_kind_info[map].triggers))->status;
    trigger += (long)g_kind_info[map].triggers;
    if (status & 0x2000)
        return 0;
    if (status & 0x100) {
        if (actor->Palette != 0xff)
            actor->NAStatus |= (unsigned short)(actor->Palette << 8);
        if ((short)map == (short)SPECIAL_FRAME_MAP) {
            ((NAStrig *)trigger)->special = actor->NAStatus;
            ((NAStrig *)trigger)->Xpos = actor->Xpos;
            ((NAStrig *)trigger)->Ypos = actor->Ypos;
            ((NAStrig *)trigger)->Zpos = actor->Zpos;
        }
    }
    if (*(unsigned char *)&((NAStrig *)trigger)->status & 0x80) {
        if (actor->Palette != 0xff)
            actor->NAStatus |= (unsigned short)(actor->Palette << 8);
        if ((short)actor->CurMap == (short)SPECIAL_FRAME_MAP)
            ((NAStrig *)trigger)->special = actor->NAStatus;
    }
    clear_command_high_bit(actor);
    detach_child(actor);
    detach_buffer(actor);
    detach_attachment(actor);
    unlink_12c(actor);
    unlink_0e4(actor);
    actor->Type = 0;
    ((NAStrig *)trigger)->status &= 0x7fff;
    clear_actor(actor);
    return 1;
}

int remove_actor_preserving_resource(NStype *actor)
{
    NAStrig *trigger;

    if (actor->Type != 0 && actor->Trigger != 0) {
        trigger = (NAStrig *)((char *)actor->Trigger + (unsigned long)g_kind_info[actor->CurMap].triggers);
        trigger->status &= 0xdfff;
        trigger->status |= 0x4000;
    }
    return remove_actor(actor);
}

void mark_actor_resource_for_release(NStype *actor)
{
    NAStrig *trigger;

    if (actor->Type != 0 && actor->Trigger != 0) {
        trigger = (NAStrig *)((char *)actor->Trigger + (unsigned long)g_kind_info[actor->CurMap].triggers);
        trigger->status &= 0xdfff;
        trigger->status |= 0x4000;
    }
}

void reset_normal_actor_pool(void)
{
    int i;

    for (i = 0; i < g_object_normal_capacity; ++i) {
        NStype *actor = &g_title_frame_main_pool[i];
        if (remove_actor(actor) == 0)
            clear_actor(actor);
        else
            initialize_normal_actor(actor);
    }
}

void initialize_normal_actor_pool(void)
{
    int i;

    for (i = 0; i < g_object_normal_capacity; i++)
        initialize_normal_actor(&g_title_frame_main_pool[i]);
}

void initialize_normal_actor(NStype *actor)
{
    unsigned long z;
    long m;

    initialize_middle_actor((SPtype *)actor);
    z = 0;
    m = -1;
    actor->WeaponLog = (unsigned char)z;
    actor->Immunity = (unsigned char)z;
    actor->Strength = 1;
    actor->Pspeed = z;
    actor->Pindex = z;
    actor->Ptable = z;
    actor->YaccReacting = z;
    actor->YmaxReacting = z;
    actor->YvelReacting = z;
    actor->Special2 = z;
    actor->Special1 = z;
    actor->Aux1Ptr = (void *)z;
    actor->Aux1Index = (short)m;
    actor->Aux1Count = (short)z;
    actor->Aux2Ptr = (void *)z;
    actor->Aux2Index = (short)m;
    actor->Aux2Count = (short)z;
    actor->Aux3Ptr = (void *)z;
    actor->Aux3Index = (short)z;
    actor->Aux3Count = (short)z;
    actor->Child = (NStype *)z;
    actor->Parent = (NStype *)z;
    actor->Extension = (void *)z;
}

/* ---- middle actors ---- */

SPtype *allocate_middle_actor(unsigned short type)
{
    int i;

    if (type & 0x8000) {
        for (i = g_actor_high_middle_cursor; i < g_actor_middle_capacity; i++) {
            if (g_2df4c[i].Type == 0)
                break;
        }
        if (i < g_actor_middle_capacity) {
            g_actor_high_middle_cursor = i;
            return &g_2df4c[i];
        }
        for (i = g_pool_middle_high_base; i < g_actor_high_middle_cursor; i++) {
            if (g_2df4c[i].Type == 0)
                break;
        }
        if (i < g_actor_high_middle_cursor) {
            g_actor_high_middle_cursor = i;
            return &g_2df4c[i];
        }
        return 0;
    }
    for (i = g_title_actor_middle_low_cursor; i < g_pool_middle_high_base; i++) {
        if (g_2df4c[i].Type == 0)
            break;
    }
    if (i < g_pool_middle_high_base) {
        g_title_actor_middle_low_cursor = i;
        return &g_2df4c[i];
    }
    for (i = g_middle_low_base; i < g_title_actor_middle_low_cursor; i++) {
        if (g_2df4c[i].Type == 0)
            break;
    }
    if (i < g_title_actor_middle_low_cursor) {
        g_title_actor_middle_low_cursor = i;
        return &g_2df4c[i];
    }
    return 0;
}

SPtype *place_middle_actor(NAStrig *trigger, int map)
{
    unsigned short type;
    unsigned long triggers;
    SPtype *actor;

    type = trigger->Type;
    actor = allocate_middle_actor(type);
    if (actor != 0) {
        initialize_middle_actor(actor);
        trigger->status |= 0x8000;
        actor->Type = type;
        actor->Old_Xpos = actor->Xpos = trigger->Xpos;
        actor->Old_Ypos = actor->Ypos = trigger->Ypos;
        actor->Old_Zpos = actor->Zpos = trigger->Zpos;
        actor->Xdir = (unsigned char)-((trigger->status >> 12) & 1);
        actor->pCtrl |= (actor->Ydir & 0x20) | (actor->Xdir & 0x10);

        triggers = (unsigned long)g_kind_info[map].triggers;
        actor->CurMap = (unsigned short)map;
        actor->Trigger = (void *)((unsigned long)trigger - triggers);
        actor->Dbase = (unsigned char)g_actor_pool_middle_types[type & 0xfff].Dbase;
        actor->Atable = g_actor_pool_middle_types[type & 0xfff].Atable;
        g_middle_dispatch[type & 0xfff].init(actor);
    }
    return actor;
}

SPtype *spawn_middle(long x, long y, long z, unsigned short type)
{
    SPtype *actor = allocate_middle_actor(type);
    if (actor != 0) {
        initialize_middle_actor(actor);
        actor->Type = (unsigned short)(type | 0x4000);
        actor->Xpos = x;
        actor->Old_Xpos = x;
        actor->Ypos = y;
        actor->Old_Ypos = y;
        actor->Zpos = z;
        actor->Old_Zpos = z;
        actor->Dbase = (unsigned char)g_actor_pool_middle_types[type & 0xfff].Dbase;
        actor->Atable = g_actor_pool_middle_types[type & 0xfff].Atable;
    }
    return actor;
}

int remove_actor_variant(NStype *actor)
{
    char *trigger;
    unsigned short map;
    unsigned short status;

    if (actor->Type == 0)
        return 1;
    if (actor->Type & 0x4000) {
        if (actor->Class & 0x10000000) {
            actor->Type = 0;
            clear_actor(actor);
            return 1;
        }
        trigger = (char *)actor->Trigger;
        if (actor->Trigger == 0) {
            detach_child(actor);
            detach_attachment(actor);
            detach_buffer(actor);
            unlink_0e4(actor);
            actor->Type = (unsigned short)(unsigned long)trigger;
            clear_actor(actor);
            return 1;
        }
        map = actor->CurMap;
        status = ((NAStrig *)(trigger + (long)g_kind_info[map].triggers))->status;
        trigger += (long)g_kind_info[map].triggers;
        if (status & 0x2000)
            return 0;
        if (status & 0x100) {
            if ((short)map == (short)SPECIAL_FRAME_MAP) {
                ((NAStrig *)trigger)->Xpos = actor->Xpos;
                ((NAStrig *)trigger)->Ypos = actor->Ypos;
                ((NAStrig *)trigger)->Zpos = actor->Zpos;
                ((NAStrig *)trigger)->special = actor->NAStatus;
            }
        }
        if (*(unsigned char *)&status & 0x80) {
            if ((short)actor->CurMap == (short)SPECIAL_FRAME_MAP) {
                status = actor->NAStatus;
                ((NAStrig *)trigger)->special = status;
            }
        }
        detach_child(actor);
        detach_attachment(actor);
        detach_buffer(actor);
        unlink_0e4(actor);
        actor->Type = 0;
        ((NAStrig *)trigger)->status &= 0x7fff;
        clear_actor(actor);
        return 1;
    }
    return release_actor(actor);
}

void reset_middle_actor_pool(void)
{
    int i;

    for (i = 0; i < g_actor_middle_capacity; ++i) {
        SPtype *actor = &g_2df4c[i];
        if (remove_actor_variant((NStype *)actor) == 0)
            clear_actor((NStype *)actor);
        else
            initialize_middle_actor(actor);
    }
}

void initialize_middle_actor_pool(void)
{
    int i;

    for (i = 0; i < g_actor_middle_capacity; i++)
        initialize_middle_actor(&g_2df4c[i]);
    for (i = 0; i < g_obj_action_group_count; i++)
        *g_sprite_action_groups[i] = -1;
}

void initialize_middle_actor(SPtype *actor)
{
    unsigned long z;

    initialize_alternate_actor((TStype *)actor);
    z = 0;
    actor->Xdir = (unsigned char)z;
    actor->Zdir = (unsigned char)z;
    actor->Ydir = (unsigned char)z;
    actor->Boomshanka = (unsigned char)z;
    actor->Bumblesprout = (short)z;
    actor->Zmove = (short)z;
    actor->Old_Zpos = z;
    actor->Old_Ypos = z;
    actor->Old_Xpos = z;
    actor->XdecActing = z;
    actor->XaccActing = z;
    actor->XmaxActing = z;
    actor->XvelActing = z;
    actor->YdecActing = z;
    actor->YaccActing = z;
    actor->YmaxActing = z;
    actor->YvelActing = z;
    actor->ZdecActing = z;
    actor->ZaccActing = z;
    actor->ZmaxActing = z;
    actor->ZvelActing = z;
    actor->Zaim = z;
    actor->Yaim = z;
    actor->Xaim = z;
    actor->PlChild = (NStype *)z;
    actor->PlParent = (NStype *)z;
}

/* ---- alternate actors ---- */

TStype *allocate_alternate_actor(unsigned short type)
{
    int i;

    if (type & 0x8000) {
        for (i = g_pool_high_alt_cursor; i < g_pool_config_alternate_capacity; i++) {
            if (g_2dfa0[i].Type == 0)
                break;
        }
        if (i < g_pool_config_alternate_capacity) {
            g_pool_high_alt_cursor = i;
            return &g_2dfa0[i];
        }
        for (i = g_title_object_alternate_high_start; i < g_pool_high_alt_cursor; i++) {
            if (g_2dfa0[i].Type == 0)
                break;
        }
        if (i < g_pool_high_alt_cursor) {
            g_pool_high_alt_cursor = i;
            return &g_2dfa0[i];
        }
        return 0;
    }
    for (i = g_pool_alternate_low_cursor; i < g_title_object_alternate_high_start; i++) {
        if (g_2dfa0[i].Type == 0)
            break;
    }
    if (i < g_title_object_alternate_high_start) {
        g_pool_alternate_low_cursor = i;
        return &g_2dfa0[i];
    }
    for (i = g_title_alternate_low_start; i < g_pool_alternate_low_cursor; i++) {
        if (g_2dfa0[i].Type == 0)
            break;
    }
    if (i < g_pool_alternate_low_cursor) {
        g_pool_alternate_low_cursor = i;
        return &g_2dfa0[i];
    }
    return 0;
}

TStype *place_alternate_actor(NAStrig *trigger, int map)
{
    unsigned short type;
    unsigned long triggers;
    TStype *actor;

    type = trigger->Type;
    actor = allocate_alternate_actor(type);
    if (actor != 0) {
        initialize_alternate_actor(actor);
        trigger->status |= 0x8000;
        actor->Type = type;
        actor->Xpos = trigger->Xpos;
        actor->Ypos = trigger->Ypos;
        actor->Zpos = trigger->Zpos;
        triggers = (unsigned long)g_kind_info[map].triggers;
        actor->CurMap = (unsigned short)map;
        actor->Trigger = (void *)((unsigned long)trigger - triggers);

        actor->Dbase = (unsigned char)g_object_alternate_kinds[type & 0xfff].Dbase;
        actor->Atable = g_object_alternate_kinds[type & 0xfff].Atable;
        g_pool_alternate_dispatch[type & 0xfff].init(actor);
    }
    return actor;
}

TStype *spawn_kind(long x, long y, long z, unsigned short type);

TStype *attach_actor(NStype *actor, int type)
{
    TStype *attached;

    if (actor->Class & 0x20000)
        return 0;
    if (actor->Shadow)
        detach_attachment(actor);
    attached = spawn_kind(actor->Xpos, actor->Ypos, actor->Zpos, type);
    if (attached) {
        actor->Shadow = attached;
        attached->Shadow = actor;
        attached->CurMap = actor->CurMap;
        attached->Class = 0x10000;
        g_pool_alternate_dispatch[type & 0xfff].init(attached);
    }
    return attached;
}

/* Creates and links an actor as the parent's child (ENG1 only). */
TStype *action_spawn_27d40(NStype *actor, unsigned long type)
{
    TStype *child;
    unsigned long control;

    if (actor->Class & 0x40000000)
        return 0;
    if (actor->Extra)
        detach_child(actor);
    child = spawn_kind(actor->Xpos, actor->Ypos, actor->Zpos, type);
    if (child) {
        child->Class = 0x10000000;
        control = actor->pCtrl;
        control |= 0x800000;
        actor->Extra = child;
        actor->pCtrl = control;
        child->CurMap = actor->CurMap;
        child->Dbase = actor->Dbase;
    }
    return child;
}

TStype *spawn_kind(long x, long y, long z, unsigned short type)
{
    TStype *actor = allocate_alternate_actor(type);
    if (actor != 0) {
        initialize_alternate_actor(actor);
        actor->Type = (unsigned short)(type | 0x2000);
        actor->Xpos = x;
        actor->Ypos = y;
        actor->Zpos = z;
        actor->Dbase = (unsigned char)g_object_alternate_kinds[type & 0xfff].Dbase;
        actor->Atable = g_object_alternate_kinds[type & 0xfff].Atable;
    }
    return actor;
}

int release_actor(NStype *actor)
{
    char *trigger;
    unsigned short map;
    unsigned short status;

#if !defined(HERCULES_ENGINE1) && !defined(HERCULES_ENGINE3)
    if (actor == 0)
        return 1;
#endif
    if (actor->Type == 0)
        return 1;
    if (actor->Type & 0x2000) {
        if (actor->Class & 0x10000000) {
            actor->Type = 0;
            clear_actor(actor);
            return 1;
        }
        trigger = (char *)actor->Trigger;
        if (actor->Trigger == 0) {
            detach_child(actor);
            detach_buffer(actor);
            detach_attachment(actor);
            actor->Type = (unsigned short)(unsigned long)trigger;
            clear_actor(actor);
            return 1;
        }
        map = actor->CurMap;
        status = ((NAStrig *)(trigger + (long)g_kind_info[map].triggers))->status;
        trigger += (long)g_kind_info[map].triggers;
        if (status & 0x2000)
            return 0;
        if (status & 0x100) {
            if ((short)map == (short)SPECIAL_FRAME_MAP) {
                ((NAStrig *)trigger)->Xpos = actor->Xpos;
                ((NAStrig *)trigger)->Ypos = actor->Ypos;
                ((NAStrig *)trigger)->Zpos = actor->Zpos;
                ((NAStrig *)trigger)->special = actor->NAStatus;
            }
        }
        if (*(unsigned char *)&status & 0x80) {
            if ((short)actor->CurMap == (short)SPECIAL_FRAME_MAP) {
                status = actor->NAStatus;
                ((NAStrig *)trigger)->special = status;
            }
        }
        detach_child(actor);
        detach_buffer(actor);
        detach_attachment(actor);
        actor->Type = 0;
        ((NAStrig *)trigger)->status &= 0x7fff;
        clear_actor(actor);
        return 1;
    }
    return remove_actor(actor);
}

void reset_alternate_actor_pool(void)
{
    int i;

    for (i = 0; i < g_pool_config_alternate_capacity; ++i) {
        TStype *actor = &g_2dfa0[i];
        if (release_actor((NStype *)actor) == 0)
            clear_actor((NStype *)actor);
        else
            initialize_alternate_actor(actor);
    }
}

void initialize_alternate_actor_pool(void)
{
    int i;

    for (i = 0; i < g_pool_config_alternate_capacity; i++)
        initialize_alternate_actor(&g_2dfa0[i]);
}

void initialize_alternate_actor(TStype *actor)
{
#if !defined(HERCULES_ENGINE1) && !defined(HERCULES_ENGINE3)
    if (actor != 0)
#endif
    {
        actor->SysPal = 0xff;
        actor->PALIndex = 0xff;
        actor->Palette = 0xff;
        actor->pCtrl = 0x80000000;
        actor->pFlag = 0;
        actor->Dbase = 1;
        actor->Type = actor->Aspeed = 0;
        actor->Class = 2;
        actor->Aindex = -1;
        actor->Frame = actor->SubFrame = actor->CurMap = 0;
        actor->Vec.vx = actor->Vec.vy = actor->Vec.vz = actor->Vec.pad = 0;
        actor->AngleX = actor->AngleY = actor->AngleZ = actor->AnglePad = 0;
        actor->DefCol.min_x = actor->DefCol.min_y = actor->DefCol.min_z = 0;
        actor->DefCol.max_x = actor->DefCol.max_y = actor->DefCol.max_z = 0;
        actor->Scale = actor->ScaleY = actor->ScaleZ = 0x100;
        actor->VRAMindexSub = 0xffff;
        actor->LastSubFrame = 0xffff;
        actor->VRAMindex = 0xffff;
        actor->LastDbase = 0xffff;
        actor->LastFrame = 0xffff;
        actor->Container = 0xff;
        actor->SpecialFX = 0;
        actor->NAStatus = 0;
        actor->Atable = actor->Tag = actor->SFX = 0;
        actor->Trigger = 0;
        actor->Shadow = 0;
        actor->Extra = 0;
        actor->Xpos = actor->Ypos = actor->Zpos = 0;
        actor->FadeLevel = 0x80;
        actor->Ambience = 0x80;
        actor->Light = 0;
        actor->ClipOffset = 0;
        actor->StepRate2 = 0;
        actor->StepRate = 0;
        actor->Failure = 0;
        actor->XYZOffset.vx = actor->XYZOffset.vy = actor->XYZOffset.vz = 0;
        actor->ShadowYoffs = 0;
    }
}

/* ---- configuration ---- */

/* Selects the row of the current level (999 ends the table) and publishes it. ENG1 has five spare slots in the middle
   and alternate pools. */
void configure_actor_pools(void)
{
    int k;

    OBJECT_BUFFER[0] = 0;
    for (k = 0; g_26980[k].LEVEL != 999; k++) {
        if (g_26980[k].LEVEL == (unsigned short)*(signed char *)g_engine_interface.context_004)
            break;
    }
    g_low_normal_start = g_26980[k].FNas;
    g_object_normal_split = g_26980[k].LNas;
    g_object_normal_capacity = g_26980[k].TNas;
    g_middle_low_base = g_26980[k].FSpas;
    g_pool_middle_high_base = g_26980[k].LSpas;
    g_actor_middle_capacity = g_26980[k].TSpas;
#ifdef HERCULES_ENGINE1
    g_actor_middle_capacity += 5;
#endif
    g_title_alternate_low_start = g_26980[k].FTas;
    g_title_object_alternate_high_start = g_26980[k].LTas;
    g_pool_config_alternate_capacity = g_26980[k].TTas;
#ifdef HERCULES_ENGINE1
    g_pool_config_alternate_capacity += 5;
#endif
    g_object_pool_value_14 = g_26980[k].SpLMax;
    g_obj_action_group_count = g_26980[k].SpLNum;
    g_actor_normal_low_cursor = g_low_normal_start;
    g_sprite_next_high_normal = g_object_normal_split;
    g_title_actor_middle_low_cursor = g_middle_low_base;
    g_actor_high_middle_cursor = g_pool_middle_high_base;
    g_pool_alternate_low_cursor = g_title_alternate_low_start;
    g_pool_high_alt_cursor = g_title_object_alternate_high_start;
    g_actor_pool_normal_kinds = g_26980[k].NFill;
    g_title_object_normal_callbacks = g_26980[k].NProc;
    g_actor_pool_middle_types = g_26980[k].SFill;
    g_middle_dispatch = g_26980[k].SProc;
    g_object_alternate_kinds = g_26980[k].TFill;
    g_pool_alternate_dispatch = g_26980[k].TProc;
    g_object_config_value_30 = g_26980[k].NSpec;
    g_config_fn_34 = g_26980[k].NFink;
    g_sprite_pool_value_38 = g_26980[k].SPJump;
    g_actor_spatial_types = g_26980[k].LUPTab;
    g_actor_config_44 = g_26980[k].SpecBits;
}

/* ---- resource actions ---- */

#ifdef HERCULES_ENGINE1
void eng1_resource_cancel_mask_12910(unsigned long action);
void eng1_resource_reset_mask_128a0(unsigned long action);
#endif
void title_04ea0(int resource);
void title_04b50(int resource);

/* Starts or (0x800) cancels the resource in the low byte; in ENG1 0x400 makes that byte a mask of eight. */
void dispatch_resource_action(unsigned int action)
{
#ifdef HERCULES_ENGINE1
    if (action & 0x400) {
        if (action & 0x800)
            eng1_resource_cancel_mask_12910(action);
        else
            eng1_resource_reset_mask_128a0(action);
        return;
    }
#endif
    if (action & 0x800)
        title_04ea0(action & 0xff);
    else
        title_04b50(action & 0xff);
}

/* ---- command records (ENG1) ---- */

#ifdef HERCULES_ENGINE1
void reset_command_table(void)
{
    unsigned long index;
    for (index = 0; index < 20; ++index)
        g_command_slot_storage_71320[index] = 0;
}

int initialize_command_table(unsigned long bytes,
                                     unsigned int opcode,
                                     unsigned long count)
{
    int index;
    unsigned short *command;

    do {
        for (index = 0; index < 20; ++index) {
            if (!g_command_slot_storage_71320[index]) {
                command = (unsigned short *)title_0c450(
                    (void **)&g_command_slot_storage_71320[index], bytes, 0);
                if (!command)
                    return 0;
                *command = (unsigned short)opcode;
                break;
            }
        }
        if (index == 20)
            return 0;
    } while (--count);
    return 1;
}

unsigned short **allocate_command(unsigned int opcode)
{
    int index;

    for (index = 0; index < 20; ++index) {
        if (g_command_slot_storage_71320[index] &&
            (unsigned int)g_command_slot_storage_71320[index][0] == opcode)
            return &g_command_slot_storage_71320[index];
    }
    return 0;
}
#endif

void clear_command_high_bit(NStype *p)
{
    if (!(p->Class & 0x10000000)) {
        if (p->Extension) {
            unsigned short *command = *(unsigned short **)p->Extension;
            unsigned short code = *command;
            if ((code & ~0x7f) == 0xb780)
                *command = code & 0x7fff;
        }
    }
}

/* ---- animation interpreters: a negative entry is an instruction ---- */

#define PAIR(p) (((AnimT2 *)(p)->Atable)[(p)->Aindex])
#define WORD(p) (((short *)(p)->Atable)[(p)->Aindex])
#define TRIPLE(p) (((Anim3D *)(p)->Atable)[(p)->Aindex])
#define FRAMES(p) ((void **)(p)->Aux1Ptr)

#ifdef ENGINE_MODULE
int interpret_signed_pairs(NStype *p)
{
    AnimT2 *rec;
    NStype *child;
    long *position;
    short op;
    int result = 0;

    if (--p->Aspeed < 0) {
        do {
            ++p->Aindex;
            rec = &PAIR(p);
            op = rec->frame;
            if (op < 0)
            switch (op) {
            case -2:
                p->Xdir = ~p->Xdir;
                break;
            case -3:
                p->pCtrl ^= 0x10;
                break;
            case -5:
                spawn_actor_with_owner(p, p->Xpos, p->Ypos, p->Zpos, rec->delay);
                break;
            case -31:
                title_17ad0(p->Xpos, p->Ypos, p->Zpos, rec->delay, p->CurMap);
                break;
            case -6:
                remove_actor(p);
                op = 0;
                break;
            case -7:
                remove_actor_preserving_resource(p);
                op = 0;
                break;
            case -8:
                mark_actor_resource_for_release(p);
                break;
            case -4:
                advance_frame(p);
            case -1:
                p->Aindex = -1;
                result = 1;
                break;
            case -10:
                g_config_fn_34[p->Aux3Index].fink(p);
                break;
            case -11:
                g_config_fn_34[rec->delay].fink(p);
                break;
            case -12:
                select_frame(p, rec->delay);
                result = 1;
                break;
            case -13:
                if (p->Aux2Count > 0)
                    p->Aux2Count = ~p->Aux2Count + 1;
                p->Pspeed = 0;
                break;
            case -14:
                if (p->Aux2Count < 0)
                    p->Aux2Count = ~p->Aux2Count + 1;
                p->Pspeed = 0;
                break;
            case -15:
                p->Aux2Count = ~p->Aux2Count + 1;
                p->Pspeed = 0;
                break;
            case -16:
                p->Pindex = rec->delay;
                break;
            case -17:
                p->Zmove = (unsigned char)rec->delay;
                break;
            case -18:
                p->Dbase = (unsigned char)rec->delay;
                break;
            case -20:
                p->pCtrl |= rec->delay;
                break;
            case -21:
                p->pCtrl |= rec->delay << 16;
                break;
            case -22:
                p->pCtrl &= ~rec->delay;
                break;
            case -23:
                p->pCtrl &= ~(rec->delay << 16);
                break;
            case -24:
                p->SubFrame = rec->delay;
                break;
            case -26:
                if (p->Xdir)
                    p->Xpos -= rec->delay << 16;
                else
                    p->Xpos += rec->delay << 16;
                break;
            case -27:
                p->Ypos += rec->delay << 16;
                break;
            case -28:
                p->Zpos += rec->delay << 16;
                break;
            case -29:
                p->Class |= rec->delay;
                break;
            case -30:
                p->Class &= ~rec->delay;
                break;
            case -32:
                p->StepRate = rec->delay;
                break;
            case -39:
                LinkedSoundFx_6da0(rec->delay, 0);
                break;
            case -40:
                LinkedSoundFx_6da0(rec->delay, p);
                break;
            case -46:
                RemoveFxLinks_7ef6(p);
                break;
            case -41:
                p->NAStatus = rec->delay;
                break;
            case -43:
                p->XvelActing = rec->delay << 8;
                break;
            case -44:
                p->YvelActing = rec->delay << 8;
                break;
            case -45:
                p->ZvelActing = rec->delay << 8;
                break;
            case -25:
                position = (long *)p->Trigger;
                if (position) {
                    position = (long *)((char *)position + (long)g_kind_info[p->CurMap].triggers);
                    p->Xpos = position[0];
                    p->Ypos = position[1];
                    p->Zpos = position[2];
                }
                break;
            case -47:
                child = (NStype *)p->Extra;
                if (child) {
                    p->pCtrl |= 0x800000;
                    child->Frame = rec->delay;
                    child->pCtrl = p->Xdir & 0x10 | child->pCtrl & ~0x10;
                }
                break;
            case -48:
                p->pCtrl &= ~0x800000;
                break;
            }
        } while (op < 0);
        p->Frame = op;
        p->Aspeed = PAIR(p).delay;
    }
    return result;
}

int interpret_word_stream(NStype *p)
{
    short op;
    int result = 0;

    if (--p->Aspeed < 0) {
        do {
            ++p->Aindex;
            op = WORD(p);
            if (op < 0)
            switch (op) {
            case -2:
                p->Xdir = ~p->Xdir;
                break;
            case -3:
                p->pCtrl ^= 0x10;
                break;
            case -31:
                ++p->Aindex;
                title_17ad0(p->Xpos, p->Ypos, p->Zpos, WORD(p), p->CurMap);
                break;
            case -6:
                remove_actor(p);
                op = 0;
                break;
            case -7:
                remove_actor_preserving_resource(p);
                op = 0;
                break;
            case -8:
                mark_actor_resource_for_release(p);
                break;
            case -1:
                p->Aindex = 0;
                result = 1;
                break;
            case -9:
                ++p->Aindex;
                p->Aspeed = WORD(p);
                break;
            case -10:
                g_config_fn_34[p->Aux3Index].fink(p);
                break;
            case -13:
                if (p->Aux2Count > 0)
                    p->Aux2Count = ~p->Aux2Count + 1;
                p->Pspeed = 0;
                break;
            case -14:
                if (p->Aux2Count < 0)
                    p->Aux2Count = ~p->Aux2Count + 1;
                p->Pspeed = 0;
                break;
            case -15:
                p->Aux2Count = ~p->Aux2Count + 1;
                p->Pspeed = 0;
                break;
            case -16:
                ++p->Aindex;
                p->Pindex = WORD(p);
                break;
            case -17:
                ++p->Aindex;
                p->Zmove = (unsigned char)WORD(p);
                break;
            case -39:
                ++p->Aindex;
                LinkedSoundFx_6da0(WORD(p), 0);
                break;
            case -40:
                ++p->Aindex;
                LinkedSoundFx_6da0(WORD(p), p);
                break;
            case -46:
                RemoveFxLinks_7ef6(p);
                break;
            case -41:
                ++p->Aindex;
                p->NAStatus = (unsigned char)WORD(p);
                break;
            case -18:
                ++p->Aindex;
                p->Dbase = (unsigned char)WORD(p);
                break;
            }
        } while (op < 0);
        p->Frame = op;
        if (p->Aspeed < 0)
            p->Aspeed = *(short *)p->Atable;
    }
    return result;
}
#endif

#ifdef HERCULES_ENGINE1
int interpret_animation_triples(NStype *p)
{
    ExtAnim3D *c;
    long *position;
    short op;
    short ticks;
    short target;
    short dest;
    int result = 0;

    if (!p->Extension)
        return 0;
    c = *(ExtAnim3D **)p->Extension;
    if (--p->Aspeed < 0) {
        do {
            ++p->Aindex;
            op = TRIPLE(p).frame;
            if (op < 0)
            switch (op) {
            case -2:
                p->Xdir = ~p->Xdir;
                break;
            case -3:
                p->pCtrl ^= 0x10;
                break;
            case -5:
                spawn_actor_with_owner(p, p->Xpos, p->Ypos, p->Zpos, PAIR(p).delay);
                break;
            case -6:
                remove_actor(p);
                op = 0;
                break;
            case -7:
                remove_actor_preserving_resource(p);
                op = 0;
                break;
            case -8:
                mark_actor_resource_for_release(p);
                break;
            case -4:
                advance_frame(p);
                p->Aindex = -1;
                result = 1;
                break;
            case -10:
                g_config_fn_34[p->Aux3Index].fink(p);
                break;
            case -11:
                g_config_fn_34[TRIPLE(p).delay].fink(p);
                break;
            case -12:
                select_frame(p, TRIPLE(p).delay);
                result = 1;
                break;
            case -13:
                if (p->Aux2Count > 0)
                    p->Aux2Count = ~p->Aux2Count + 1;
                p->Pspeed = 0;
                break;
            case -14:
                if (p->Aux2Count < 0)
                    p->Aux2Count = ~p->Aux2Count + 1;
                p->Pspeed = 0;
                break;
            case -15:
                p->Aux2Count = ~p->Aux2Count + 1;
                p->Pspeed = 0;
                break;
            case -16:
                p->Pindex = TRIPLE(p).delay;
                break;
            case -20:
                p->pCtrl |= TRIPLE(p).delay;
                break;
            case -21:
                p->pCtrl |= TRIPLE(p).delay << 16;
                break;
            case -22:
                p->pCtrl &= ~TRIPLE(p).delay;
                break;
            case -23:
                p->pCtrl &= ~(TRIPLE(p).delay << 16);
                break;
            case -24:
                p->SubFrame = TRIPLE(p).delay;
                c->mend = TRIPLE(p).mval;
                break;
            case -26:
                if (p->Xdir)
                    p->Xpos -= TRIPLE(p).delay << 16;
                else
                    p->Xpos += TRIPLE(p).delay << 16;
                break;
            case -27:
                p->Ypos += TRIPLE(p).delay << 16;
                break;
            case -28:
                p->Zpos += TRIPLE(p).delay << 16;
                break;
            case -29:
                p->Class |= TRIPLE(p).delay;
                break;
            case -30:
                p->Class &= ~TRIPLE(p).delay;
                break;
            case -32:
                p->StepRate = TRIPLE(p).delay;
                break;
            case -33:
                c->Ax = TRIPLE(p).mval;
                c->dAx = wrapped_ratio(p->AngleX, c->Ax, TRIPLE(p).delay);
                break;
            case -34:
                c->Ay = TRIPLE(p).mval;
                c->dAy = wrapped_ratio(p->AngleY, c->Ay, TRIPLE(p).delay);
                break;
            case -35:
                c->Az = TRIPLE(p).mval;
                c->dAz = wrapped_ratio(p->AngleZ, c->Az, TRIPLE(p).delay);
                break;
            case -36:
                c->Ax = (TRIPLE(p).mval + c->Ax) & 0x3ff;
                c->dAx = wrapped_ratio(p->AngleX, c->Ax, TRIPLE(p).delay);
                break;
            case -37:
                c->Ay = (TRIPLE(p).mval + c->Ay) & 0x3ff;
                c->dAy = wrapped_ratio(p->AngleY, c->Ay, TRIPLE(p).delay);
                break;
            case -38:
                c->Az = (TRIPLE(p).mval + c->Az) & 0x3ff;
                c->dAz = wrapped_ratio(p->AngleZ, c->Az, TRIPLE(p).delay);
                break;
            case -39:
                LinkedSoundFx_6da0(TRIPLE(p).delay, 0);
                break;
            case -40:
                LinkedSoundFx_6da0(TRIPLE(p).delay, p);
                break;
            case -46:
                RemoveFxLinks_7ef6(p);
                break;
            case -41:
                p->NAStatus = TRIPLE(p).delay;
                break;
            case -43:
                p->XvelActing = TRIPLE(p).delay << 8;
                break;
            case -44:
                p->YvelActing = TRIPLE(p).delay << 8;
                break;
            case -45:
                p->ZvelActing = TRIPLE(p).delay << 8;
                break;
            case -25:
                position = (long *)p->Trigger;
                if (position) {
                    position = (long *)((char *)position + (long)g_kind_info[p->CurMap].triggers);
                    p->Xpos = position[0];
                    p->Ypos = position[1];
                    p->Zpos = position[2];
                }
                break;
            case -42:
                p->Atable = FRAMES(p)[TRIPLE(p).mval];
            case -1:
                p->Aindex = -1;
                result = 1;
                break;
            }
        } while (op < 0);
        p->Frame = op;
        ticks = TRIPLE(p).delay;
        if (ticks & 0x4000)
            ticks = (ticks & 0x3fff) + random_limit(6);
        p->Aspeed = ticks;
        dest = c->mend;
        target = TRIPLE(p).mval;
        if (target < 0) {
            c->mst = target;
            dest = -target;
        } else {
            if (ticks < 1)
                ticks = 1;
            dest = (dest - target) / ticks;
            p->StepRate = target;
            c->mst = target;
        }
        c->dm = dest;
    } else if (p->Aspeed) {
        p->StepRate += c->dm;
    } else if (c->mst >= 0) {
        p->StepRate = c->mend;
    }
    if (c->dAx) {
        if (abs(c->Ax - p->AngleX) < abs(c->dAx)) {
            p->AngleX = c->Ax;
            c->dAx = 0;
        } else {
            p->AngleX -= c->dAx;
        }
        p->AngleX &= 0x3ff;
    }
    if (c->dAy) {
        if (abs(c->Ay - p->AngleY) < abs(c->dAy)) {
            p->AngleY = c->Ay;
            c->dAy = 0;
        } else {
            p->AngleY += c->dAy;
        }
        p->AngleY &= 0x3ff;
    }
    if (c->dAz) {
        if (abs(c->Az - p->AngleZ) < abs(c->dAz)) {
            p->AngleZ = c->Az;
            c->dAz = 0;
        } else {
            p->AngleZ += c->dAz;
        }
        p->AngleZ &= 0x3ff;
    }
    return result;
}
#endif

} /* extern "C" */
