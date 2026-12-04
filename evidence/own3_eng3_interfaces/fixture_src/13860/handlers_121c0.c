#include "../shared/vc5_compat.h"

/* ENG3.DLL 0x12190..0x14190: actor handler family (lane y10 candidate), plain C.
 * Actor offsets are provisional shared names, not recovered original types (view follows
 * handlers_10370.c: Actor.state unsigned short).
 * +0x118/+0x120 hold attached actors in most handlers here; +0x120 is a pending-action
 * group in 0x12500/0x12820 (the same field handlers_10370.c types as PendingActionGroup *).
 * 0x12190, 0x121b0, 0x121f0 and 0x13840 are already matched in src/eng3/actor_handlers.c and
 * are repeated here only as unit context.
 * 0x12820 (frame slot order) and 0x130e0 (commutative add destination) differ standalone and
 * become equal when this text follows handlers_10370.c in one C unit; no count-only context
 * is included (owner ruling 2026-10-20). */
typedef struct Actor Actor;
typedef union PendingActionGroup PendingActionGroup;

union PendingActionGroup {
    long count;
    Actor *entries[1];
};

typedef struct Bounds3D {
    short min_x, min_y, min_z;
    short max_x, max_y, max_z;
} Bounds3D;

struct Actor {
    long x, y, z;
    unsigned char unknown_0c[0x1c - 0x0c];
    unsigned char unknown_1c;
    unsigned char unknown_1d[0x22 - 0x1d];
    unsigned char category;
    unsigned char unknown_23[0x2a - 0x23];
    unsigned short state;
    unsigned char unknown_2c[0x30 - 0x2c];
    short ticks, phase;
    unsigned short sprite;
    unsigned char unknown_36[0x38 - 0x36];
    unsigned short profile;
    unsigned short scale;
    unsigned char unknown_3c[0x4a - 0x3c];
    unsigned short unknown_4a;
    long parameter;
    unsigned long flags, render_flags;
    unsigned char *owner_context;
    unsigned char unknown_5c[0x64 - 0x5c];
    unsigned char *script;
    unsigned char unknown_68[0x70 - 0x68];
    short speed, step;
    short unknown_74;
    unsigned char unknown_76[0x94 - 0x76];
    unsigned char unknown_94, unknown_95, unknown_96, unknown_97;
    short unknown_98, unknown_9a;
    unsigned char unknown_9c[0xa8 - 0x9c];
    long unknown_a8, unknown_ac, unknown_b0, unknown_b4;
    long unknown_b8, unknown_bc, unknown_c0, unknown_c4;
    long unknown_c8, unknown_cc, unknown_d0, unknown_d4;
    long unknown_d8, unknown_dc, unknown_e0;
    unsigned char unknown_e4[0x110 - 0xe4];
    Actor *unknown_110;
    unsigned char unknown_114[0x116 - 0x114];
    short unknown_116;
    Actor *unknown_118;
    unsigned char unknown_11c[0x11e - 0x11c];
    short unknown_11e;
    Actor *unknown_120;
    unsigned char unknown_124[0x126 - 0x124];
    short unknown_126;
};

typedef struct KindInfo KindInfo;
struct KindInfo {
    unsigned long sidecar_offset;
    unsigned long unknown;
};

typedef struct KindAction KindAction;
struct KindAction {
    void (*init)(Actor *);
    unsigned long unknown;
};

typedef struct Eng3Game Eng3Game;
struct Eng3Game {
    unsigned char unknown_000[0x2a0];
    void (*method_2a0)(Actor *);
    unsigned char unknown_2a4[0x30c - 0x2a4];
    void (*method_30c)(Actor *);
    unsigned char unknown_310[0x33c - 0x310];
    void (*method_33c)(Actor *);
    unsigned char unknown_340[0x378 - 0x340];
    void (*method_378)(Actor *);
};

typedef struct Eng3Host Eng3Host;
struct Eng3Host {
    unsigned char unknown_00[0xb0];
    void (*method_b0)(Actor *);
};

extern KindInfo g_kind_info[];
extern KindAction *g_eng3_middle_actions_40b98;
extern Actor *g_focus;
extern Eng3Game *g_eng3_game_40b8c;
extern Eng3Host *g_eng3_host_40bb4;
extern unsigned char g_engine_interface[];
#define g_eng3_table_407b4 (*(short **)((char *)&g_engine_interface + 0x14))
extern short g_eng3_mode_41cb4;
extern unsigned char g_eng3_script_355b0[];
extern unsigned char g_eng3_script_355d0[];
extern unsigned int eng3_01010(unsigned int);
extern void vec_diff_fixed_1420(const int *, const int *, short *);
extern void eng3_08120(int, int, int);
extern void play_sound(unsigned short, Actor *);
extern void eng3_15340(Actor *);
extern void eng3_16550(Actor *);
extern void eng3_19200(void);
extern int eng3_1b920(Actor *, int);
extern Actor *title_08a50(long, long, long, int);
extern void remove_actor(Actor *);
extern Actor *create_eng3_middle_actor(long, long, long, unsigned long);
extern Actor *attach_actor(Actor *, int);
extern Actor *create_eng3_kind_actor(long, long, long, int);
extern int eng3_1dbc0(Actor *);
extern void select_frame(Actor *, int);
extern void eng3_1eeb0(Actor *);
extern int eng3_1f1a0(Actor *, Bounds3D *, unsigned short);
extern PendingActionGroup *acquire_pending_action_group(void);
extern Actor *eng3_1f410(PendingActionGroup *, long, long, long, int, int);
extern void release_pending_action(PendingActionGroup *);
extern unsigned int random_limit(int);
extern int eng3_24870(Actor *, Bounds3D *, int);
int abs(int);

void init_flags_12190(Actor *o);

void set_field34_121b0(Actor *o);

void eng3_121c0(Actor *o);

void set_field34_121f0(Actor *o);

void eng3_12200(Actor *o);

void eng3_12250(Actor *o);

void eng3_12500(Actor *o);

int eng3_12aa0(Actor *o, Actor *c);

void eng3_12820(Actor *o);

int eng3_12aa0(Actor *o, Actor *c);

void eng3_12be0(Actor *o);

void eng3_12c40(Actor *o);

void eng3_12e40(Actor *o);

void eng3_12e80(Actor *o);

void eng3_13010(Actor *o);

void eng3_130e0(Actor *o);

void eng3_13330(Actor *o);

void eng3_133b0(Actor *o);

void init_defaults_13840(Actor *o);

void eng3_13860(Actor *o)
{
    Actor *c;

    eng3_08120(1, 0, 1);
    if (o->state & 8) {
        c = title_08a50(o->x, o->y, o->z, 0x45);
        if (c) {
            g_eng3_game_40b8c->method_33c(c);
            c->unknown_118 = o;
            c->script = g_eng3_script_355d0;
            c->phase = 0;
        }
        c = title_08a50(o->x, o->y, o->z, 0x45);
        if (c) {
            g_eng3_game_40b8c->method_33c(c);
            c->unknown_118 = o;
            c->z -= 0x800000;
            c->y -= 0x400000;
        }
        c = title_08a50(o->x, o->y, o->z, 0x45);
        if (c) {
            g_eng3_game_40b8c->method_33c(c);
            c->unknown_118 = o;
            c->z -= 0x1000000;
            c->y -= 0x800000;
        }
        c = title_08a50(o->x, o->y, o->z, 0x45);
        if (c) {
            g_eng3_game_40b8c->method_33c(c);
            c->unknown_118 = o;
            c->z -= 0x1800000;
            c->y -= 0xc40000;
        }
        c = title_08a50(o->x, o->y, o->z, 0x45);
        if (c) {
            g_eng3_game_40b8c->method_33c(c);
            c->unknown_118 = o;
            c->z -= 0x2000000;
            c->y -= 0x1000000;
        }
        o->state = 2;
    }
    if (o->state & 4) {
        c = title_08a50(o->x, o->y, o->z, 0x45);
        if (c) {
            g_eng3_game_40b8c->method_33c(c);
            c->unknown_118 = o;
        }
        o->state = 2;
    }
    if (eng3_1b920(o, 0x100))
        remove_actor(o);
}

void eng3_13a40(Actor *o);

void eng3_13a90(Actor *o);

void eng3_13b30(Actor *o);

void eng3_13c10(Actor *o);

void eng3_13cb0(Actor *o);

void eng3_13d00(Actor *o);

void eng3_13d30(Actor *o);

void eng3_13d70(Actor *o);

void eng3_13e00(Actor *o);

void eng3_13e30(Actor *o);

void eng3_13ea0(Actor *o);
