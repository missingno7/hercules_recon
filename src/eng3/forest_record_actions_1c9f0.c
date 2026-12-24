#include <stddef.h>
#include <stdlib.h> /* TU context, as in the matched actor_kind_create.c: VC5 orders the
                        * table/index operands by symbol identity, which needs the CRT
                        * declarations ahead of the table pointers. */

/* ENG3 forest record dispatch, called by 0x1c290 and 0x1c430.
 *
 * The native entries are 0x1c9f0, 0x1d050, 0x1d570 and 0x1db50. Their
 * neighboring selected owners are u06bb0.cpp (0x1c8a0/0x1cb00), the actor
 * middle create/reset units (0x1d110/0x1d380), actor kind creation (0x1d670),
 * and object_commands.c (0x1db80). This source groups only the four missing
 * record handlers; it does not claim an original compiler-unit boundary.
 *
 * Table pointer cells are owned by the selected src/title/title_common.c unit;
 * their runtime contents are loaded by the existing configuration path. This
 * file does not fabricate table values or the unresolved 0x40bc6/0x40c40 data. */

typedef struct ForestRecord ForestRecord;
struct ForestRecord {
    long x;
    long y;
    long z;
    unsigned short flags;
    unsigned short state;
    unsigned short kind;
    unsigned short unused;
};

typedef struct Eng3Actor Eng3Actor;
struct Eng3Actor {
    long x;
    long y;
    long z;
    unsigned char unknown_00c[0x22 - 0x0c];
    unsigned char kind_category_022;
    unsigned char unknown_023[0x2a - 0x23];
    unsigned short state_02a;
    unsigned char unknown_02c[0x2e - 0x2c];
    unsigned short kind_02e;
    unsigned char unknown_030[0x38 - 0x30];
    unsigned short group_038;
    unsigned char unknown_03a[0x54 - 0x3a];
    unsigned long flags_054;
    unsigned long record_offset_058;
    unsigned char unknown_05c[0x64 - 0x5c];
    unsigned long table_value_064;
    unsigned char unknown_068[0x94 - 0x68];
    unsigned char flag_094;
    unsigned char flag_095;
    unsigned char unknown_096[0x9c - 0x96];
    long copy_x_09c;
    long copy_y_0a0;
    long copy_z_0a4;
    unsigned char unknown_0a8[0x110 - 0x0a8];
    unsigned long table_value_110;
    unsigned char unknown_114[0x118 - 0x114];
    unsigned long table_value_118;
};

typedef struct KindInfo KindInfo;
struct KindInfo {
    unsigned char *owner;
    long count;
};

typedef struct Eng3NormalKind Eng3NormalKind;
struct Eng3NormalKind {
    unsigned long value_00;
    unsigned long value_04;
    unsigned long value_08;
    unsigned char category_0c;
    unsigned char unknown_0d[3];
};

typedef struct Eng3ShortKind Eng3ShortKind;
struct Eng3ShortKind {
    unsigned long value_00;
    unsigned short unknown_04;
    unsigned char category_06;
    unsigned char unknown_07;
};

typedef void (__cdecl *Eng3ActorAction)(Eng3Actor *);

typedef struct Eng3GameHooks Eng3GameHooks;
struct Eng3GameHooks {
    Eng3ActorAction create;
    Eng3ActorAction update;
    Eng3ActorAction draw;
};

typedef struct Eng3Hooks8 Eng3Hooks8;
struct Eng3Hooks8 {
    Eng3ActorAction create;
    Eng3ActorAction update;
};

typedef char forest_record_size[(sizeof(ForestRecord) == 20) ? 1 : -1];
typedef char actor_kind_offset[(offsetof(Eng3Actor, kind_02e) == 0x2e) ? 1 : -1];
typedef char actor_group_offset[(offsetof(Eng3Actor, group_038) == 0x38) ? 1 : -1];
typedef char actor_flags_offset[(offsetof(Eng3Actor, flags_054) == 0x54) ? 1 : -1];
typedef char actor_copy_offset[(offsetof(Eng3Actor, copy_x_09c) == 0x9c) ? 1 : -1];
typedef char actor_tail_offset[(offsetof(Eng3Actor, table_value_118) == 0x118) ? 1 : -1];
typedef char normal_kind_size[(sizeof(Eng3NormalKind) == 16) ? 1 : -1];
typedef char short_kind_size[(sizeof(Eng3ShortKind) == 8) ? 1 : -1];
typedef char game_hooks_size[(sizeof(Eng3GameHooks) == 12) ? 1 : -1];
typedef char hooks8_size[(sizeof(Eng3Hooks8) == 8) ? 1 : -1];

extern KindInfo g_kind_info[];
extern Eng3NormalKind *g_actor_pool_normal_kinds;
extern Eng3ShortKind *g_actor_pool_middle_types;
extern Eng3ShortKind *g_object_alternate_kinds;
extern Eng3GameHooks *g_eng3_game_40b8c;
extern Eng3Hooks8 *g_eng3_middle_actions_40b98;
extern Eng3Hooks8 *g_eng3_host_40bb4;

extern void *title_08900(unsigned short kind);
extern void title_08cd0(void *actor);
extern void *title_08d80(unsigned short kind);
extern void reset_eng3_middle_actor(void *actor);
extern void *title_091a0(unsigned short kind);
extern void initialize_alternate_actor(void *actor);
extern void title_04b50(int kind);
extern void title_04ea0(int kind);

Eng3Actor *eng3_1c9f0(ForestRecord *record, int group)
{
    unsigned short kind;
    unsigned long owner;
    Eng3Actor *actor;

    kind = record->kind;
    actor = (Eng3Actor *)title_08900(kind);
    if (actor != 0) {
        title_08cd0(actor);
        record->flags |= 0x8000;
        actor->kind_02e = kind;
        actor->copy_x_09c = actor->x = record->x;
        actor->copy_y_0a0 = actor->y = record->y;
        actor->copy_z_0a4 = actor->z = record->z;
        actor->state_02a = record->state;

        actor->flag_094 = (unsigned char)-((record->flags >> 12) & 1);
        actor->flags_054 |= (actor->flag_095 & 0x20) | (actor->flag_094 & 0x10);

        actor->kind_category_022 = g_actor_pool_normal_kinds[record->kind].category_0c;
        actor->table_value_064 = g_actor_pool_normal_kinds[record->kind].value_00;
        actor->table_value_110 = g_actor_pool_normal_kinds[record->kind].value_04;
        actor->table_value_118 = g_actor_pool_normal_kinds[record->kind].value_08;
        owner = (unsigned long)g_kind_info[group].owner;
        actor->group_038 = (unsigned short)group;
        actor->record_offset_058 = (unsigned long)record - owner;
        g_eng3_game_40b8c[kind].create(actor);
    }
    return actor;
}

Eng3Actor *eng3_1d050(ForestRecord *record, int group)
{
    unsigned short kind;
    unsigned long owner;
    Eng3Actor *actor;

    kind = record->kind;
    actor = (Eng3Actor *)title_08d80(kind);
    if (actor != 0) {
        reset_eng3_middle_actor(actor);
        record->flags |= 0x8000;
        actor->kind_02e = kind;
        actor->copy_x_09c = actor->x = record->x;
        actor->copy_y_0a0 = actor->y = record->y;
        actor->copy_z_0a4 = actor->z = record->z;
        actor->flag_094 = (unsigned char)-((record->flags >> 12) & 1);
        actor->flags_054 |= (actor->flag_095 & 0x20) | (actor->flag_094 & 0x10);

        owner = (unsigned long)g_kind_info[group].owner;
        actor->group_038 = (unsigned short)group;
        actor->record_offset_058 = (unsigned long)record - owner;
        actor->kind_category_022 = g_actor_pool_middle_types[kind & 0x0fff].category_06;
        actor->table_value_064 = g_actor_pool_middle_types[kind & 0x0fff].value_00;
        g_eng3_middle_actions_40b98[kind & 0x0fff].create(actor);
    }
    return actor;
}

Eng3Actor *eng3_1d570(ForestRecord *record, int group)
{
    unsigned short kind;
    unsigned long owner;
    Eng3Actor *actor;

    kind = record->kind;
    actor = (Eng3Actor *)title_091a0(kind);
    if (actor != 0) {
        initialize_alternate_actor(actor);
        record->flags |= 0x8000;
        actor->kind_02e = kind;
        actor->x = record->x;
        actor->y = record->y;
        actor->z = record->z;
        owner = (unsigned long)g_kind_info[group].owner;
        actor->group_038 = (unsigned short)group;
        actor->record_offset_058 = (unsigned long)record - owner;

        actor->kind_category_022 = g_object_alternate_kinds[kind & 0x0fff].category_06;
        actor->table_value_064 = g_object_alternate_kinds[kind & 0x0fff].value_00;
        g_eng3_host_40bb4[kind & 0x0fff].create(actor);
    }
    return actor;
}

void eng3_1db50(unsigned int kind)
{
    if (kind & 0x0800)
        title_04ea0(kind & 0xff);
    else
        title_04b50(kind & 0xff);
}
