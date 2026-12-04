#include <windows.h>

/* ENG3.DLL 0x25040..0x26b40: HUD/primitive helpers and actor handlers (lane y3 candidate).
 * Actor offsets are provisional shared names, not recovered original types. */
typedef struct Actor Actor;
struct Actor {
    long x, y, z;
    unsigned char unknown_0c[0x1c - 0x0c];
    unsigned char unknown_1c;
    unsigned char unknown_1d[0x22 - 0x1d];
    unsigned char category;
    unsigned char unknown_23[0x2a - 0x23];
    short state;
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
    short speed;
    short unknown_72;
    short unknown_74;
    unsigned char unknown_76[0x88 - 0x76];
    unsigned char unknown_88[0x94 - 0x88];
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
    struct ActorGroup *unknown_120;
    unsigned char unknown_124[0x126 - 0x124];
    short unknown_126;
};

typedef struct ActorGroup ActorGroup;
struct ActorGroup {
    long count;
    Actor *actors[1];
};

typedef struct Eng3Game Eng3Game;
struct Eng3Game {
    unsigned char unknown_000[0x1f8];
    void (*method_1f8)(Actor *);
    unsigned char unknown_1fc[0x204 - 0x1fc];
    void (*method_204)(Actor *);
    unsigned char unknown_208[0x2c4 - 0x208];
    void (*method_2c4)(Actor *);
    unsigned char unknown_2c8[0x2f4 - 0x2c8];
    void (*method_2f4)(Actor *);
    unsigned char unknown_2f8[0x324 - 0x2f8];
    void (*method_324)(Actor *);
};

typedef struct Eng3Host Eng3Host;
struct Eng3Host {
    unsigned char unknown_00[0xb0];
    void (*method_b0)(Actor *);
};

typedef struct Eng3Middle Eng3Middle;
struct Eng3Middle {
    unsigned char unknown_00[0x10];
    void (*method_10)(Actor *);
};

/* Interface context (g_engine_interface.context_004). */
typedef struct LevelContext {
    signed char level;
    signed char sublevel;
    unsigned char unknown_02;
    unsigned char next_state;
    unsigned char state;
    unsigned char paused;
    unsigned char mode;
    unsigned char unknown_07[0x1e - 0x07];
    short bar_length_target;
    short bar_length;
    short bar_value;
    short bar_value_target;
} LevelContext;

typedef struct EngineInterfaceHead {
    unsigned long signature;
    LevelContext *context;
    unsigned long unknown_08[3];
    short *sine;
} EngineInterfaceHead;

typedef struct Rect16 {
    short x, y, w, h;
} Rect16;

/* PSX-style sprite primitive and frame list. */
typedef struct Sprite {
    void *tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    unsigned char u0, v0;
    unsigned short clut;
    short w, h;
} Sprite;

typedef struct PrimTag {
    void *next;
} PrimTag;

typedef struct FrameBuffer {
    unsigned char unknown_0000[0x2070];
    void *list;
} FrameBuffer;

extern EngineInterfaceHead g_engine_interface;
extern Actor *g_focus;
extern Eng3Game *g_eng3_game_40b8c;
extern Eng3Middle *g_eng3_middle_actions_40b98;
extern Eng3Host *g_eng3_host_40bb4;
extern short g_eng3_mode_41cb4;
extern FrameBuffer *g_eng3_frame_41448;
extern unsigned char *g_eng3_prim_43164;
extern unsigned long g_eng3_color_43168;
extern long g_eng3_timer_3faa8;
typedef struct HudCells {
    unsigned short cell[2];
    unsigned short cached[2];
    unsigned short gauge;
} HudCells;

extern HudCells g_eng3_hud_40110;
extern unsigned char g_eng3_hud_cells_396e8[][2];
extern Rect16 g_eng3_rect_39868;
extern char *g_eng3_panel_file_3529c;

extern int eng3_24280(int, int, int);
extern void dispatch_local_1f40(void);
extern void dispatch_local_2c60(Rect16 *rect, int x, int y);
extern unsigned int eng3_01010(unsigned int);
extern unsigned int random_limit(int);
extern void vec_diff_fixed_1420(const int *, const int *, short *);
extern int eng3_01600(Actor *);
extern void play_sound(unsigned short, Actor *);
extern Actor *attach_actor(Actor *, int);
extern Actor *title_08a50(long, long, long, int);
extern Actor *create_eng3_middle_actor(long, long, long, int);
extern Actor *create_eng3_kind_actor(long, long, long, int);
extern void select_frame(Actor *, int);
extern void remove_actor(Actor *);
extern void eng3_1eeb0(Actor *);
extern int eng3_1dbc0(Actor *);
extern int eng3_1b920(Actor *, int);
extern int eng3_1ec20(Actor *);
extern int dispatch_local_2a170(long, long, long, int);
extern int eng1_2a660(Actor *, Actor *);
extern void eng3_19200(void);
extern ActorGroup *acquire_pending_action_group(void);
extern Actor *eng3_1f410(ActorGroup *, long, long, long, int, int);
extern void title_0c330(void *value);
extern unsigned long title_0c3f0(const char *a, const char *b, void *c, unsigned long d);
extern void *title_0c450(void **a, unsigned long b, unsigned long c);
extern void title_0c6d0(unsigned long value);
extern unsigned short dispatch_engine_2c7c0(int x, int y);
extern void title_0c890(Rect16 *rect, void *pixels);
extern void dispatch_engine_2c980(void *p, unsigned long a, unsigned long b, unsigned long c, unsigned long d);

void eng3_25620(int x, int y, int u, int v, int w, int h, int mode);

int eng3_25040(int a, int b, int c);

void eng3_25060(void);

void eng3_250f0(void);

void eng3_25620(int x, int y, int u, int v, int w, int h, int mode);

void eng3_25700(Actor *o);

void eng3_25770(Actor *o);

void eng3_25960(Actor *o);

void eng3_259e0(Actor *o)
{
    Actor *child;

    if (o->state & 8)
        o->state = 2;
    if (o->state & 2) {
        o->y = o->unknown_dc - (((g_engine_interface.sine[(o->unknown_11e - 0x400) & 0xfff] * 64) >> 12) << 16);
        o->unknown_11e += 0x60;
        if (o->unknown_11e >= 0x7d0)
            o->state = 4;
    }
    if (o->state & 4) {
        o->y += o->unknown_b8;
        o->unknown_116 = eng3_1ec20(o);
        if (o->unknown_116) {
            o->unknown_c8 = 0;
            child = title_08a50(o->x, o->y, o->z, 0x2b);
            if (child)
                g_eng3_game_40b8c->method_204(child);
            play_sound(0xe285, o);
            remove_actor(o);
            return;
        }
    }
    if (o->state & 6) {
        if (o->unknown_98)
            o->z += o->unknown_c8;
        else
            o->z -= o->unknown_c8;
    }
    eng3_1dbc0(o);
}

void eng3_25b00(Actor *o);

void eng3_25b60(Actor *o);

void eng3_25cb0(Actor *o);

void eng3_25d20(Actor *o);

void eng3_25d80(Actor *o);

void eng3_25e30(Actor *o);

void eng3_25e90(Actor *o);

void eng3_25ec0(Actor *o);

void eng3_26340(Actor *o);

void eng3_26550(Actor *o);

void eng3_26600(Actor *o);

void eng3_266a0(Actor *o);

void eng3_26770(Actor *o);

void eng3_26af0(Actor *o);
