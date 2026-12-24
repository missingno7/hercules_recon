/* ENG3 0xdc20..0xe018: instruction-backed pending-group handler.
 * Actor/group views match neighbouring handlers; no dynamic extent is imposed.
 * 0xe2f0 is a mirrored neighbour, not an equivalence oracle: 0xdc20 assigns
 * the sine angle before the sound gates and adds the WORD fall increment. */
#include "../shared/engine_interface.h"
#include "../shared/vc5_compat.h"
typedef struct Actor Actor;
typedef union PendingActionGroup PendingActionGroup;

union PendingActionGroup {
    long count;
    /* Count prefix only; the native pointer tail has no proved capacity. */
};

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
    PendingActionGroup *unknown_120;
    unsigned char unknown_124[0x126 - 0x124];
    short unknown_126;
};

typedef struct Eng3Host Eng3Host;
struct Eng3Host {
    unsigned char unknown_00[0xa8];
    void (*method_a8)(Actor *);
    unsigned char unknown_ac[0xb0 - 0xac];
    void (*method_b0)(Actor *);
};


typedef struct KindAction {
    void (*init)(Actor *);
    unsigned long unknown;
} KindAction;
extern Actor *g_focus;
extern KindAction *g_eng3_middle_actions_40b98;
extern Eng3Host *g_eng3_host_40bb4;
extern short g_eng3_mode_41cb4;
#define g_eng3_table_407b4 (*(short **)((char *)&g_engine_interface + 0x14))
extern void vec_diff_fixed_1420(const int *, const int *, short *);
extern void play_sound(unsigned short, Actor *);
extern int eng3_0dae0(Actor *, Actor *);
extern int eng3_01600(Actor *);
extern void eng3_19200(void);
extern Actor *create_eng3_kind_actor(long, long, long, int);
extern Actor *create_eng3_middle_actor(long, long, long, unsigned long);
extern unsigned int random_limit(int);
extern int eng3_1b920(Actor *, int);
extern void release_pending_action(PendingActionGroup *);
extern void remove_actor(Actor *);

void eng3_dc20(Actor *o)
{
    PendingActionGroup *group;
    Actor *c, *created;
    short d[6];
    int i, j;
    int landed;

    group = o->unknown_120;
    if (group) {
        for (i = 0; i < group->count;) {
            c = *(Actor **)((unsigned char *)group + (unsigned long)(++i) * 4);
            if (o->state != 0x20 && o->state != 8) {
                vec_diff_fixed_1420((const int *)c, (const int *)g_focus, d);
                if (d[0] < 0x280) {
                    o->state = 4;
                } else {
                    o->unknown_116 = ((g_eng3_table_407b4[(o->unknown_126 - 0x400) & 0xfff] * 0x30) >> 12) + 0x800;
                    if (i == 4) {
                        if ((o->unknown_116 & 0xfff) > 0x800 && o->unknown_cc) {
                            o->unknown_cc = 0;
                            play_sound(0x6096, c);
                        }
                        if ((o->unknown_116 & 0xfff) < 0x800 && !o->unknown_cc) {
                            o->unknown_cc = 1;
                            play_sound(0x6097, c);
                        }
                    }
                    eng3_0dae0(o, c);
                    o->unknown_126 += 0x20;
                }
                if (o->state & 4) {
                    if (i == 4 && o->unknown_ac) {
                        play_sound(0x6098, c);
                        o->unknown_ac = 0;
                    }
                    o->unknown_116 += (short)(o->unknown_dc >> 16);
                    if (o->unknown_dc < 0x140000)
                        o->unknown_dc += 0x4000;
                    if (eng3_0dae0(o, c))
                        o->state = 0x20;
                }
            } else if (o->state & 0x20) {
                landed = eng3_01600(c);
                if (i == 4 && landed && o->unknown_bc) {
                    play_sound(0x6099, c);
                    o->unknown_bc = 0;
                }
                vec_diff_fixed_1420((const int *)c, (const int *)g_focus, d);
                if (o->profile == g_focus->profile && d[2] > -0x24 && d[2] < 0x24 && d[0] > 0 && d[0] < 0x20
                    && d[1] > -0x20 && d[1] < 0x18) {
                    g_focus->unknown_116 = 2;
                    g_focus->unknown_110 = o;
                    if (g_eng3_mode_41cb4 != 5)
                        eng3_19200();
                }
                if (c->unknown_9a && !landed) {
                    if (c->sprite != 6)
                        c->sprite = 6;
                    c->step += 0x10;
                    if (c->unknown_e0 != 1) {
                        created = create_eng3_kind_actor((long)((unsigned long)c->x - 0x800000), c->y, c->z, 0x2016);
                        if (created)
                            g_eng3_host_40bb4->method_b0(created);
                        for (j = 0; j < 8; j++) {
                            /* 0xdede..0xdf02: Z RNG, live Z read, Y RNG,
                             * live Y and X reads, then the creation call
                             * (arguments are evaluated right to left). */
#if HERC_VC5
                            /* ENG3+dede..df02: Z draw, then Y draw. */
                            created = create_eng3_middle_actor(c->x,
                                c->y + random_limit(0x200000),
                                c->z + random_limit(0x200000), 0x4002);
#else
                            {
                                unsigned long burst_y, burst_z;

                                burst_z = random_limit(0x200000);
                                burst_z += c->z;
                                burst_y = random_limit(0x200000);
                                burst_y += c->y;
                                created = create_eng3_middle_actor(c->x, (long)burst_y,
                                    (long)burst_z, 0x4002);
                            }
#endif
                            if (created) {
                                g_eng3_middle_actions_40b98[2].init(created);
                                created->unknown_ac = created->unknown_bc = random_limit(0x200000) + 0x300000;
                                created->unknown_cc = created->unknown_ac >> 1;
                                if (j == 0 || j == 4) {
                                    created->unknown_94 = 0xff;
                                    created->unknown_96 = 0;
                                }
                                if (j == 1 || j == 5) {
                                    created->unknown_94 = 0;
                                    created->unknown_96 = 0;
                                }
                                if (j == 2 || j == 6) {
                                    created->unknown_94 = 0xff;
                                    created->unknown_96 = 0xff;
                                }
                                if (j == 3 || j == 7) {
                                    created->unknown_94 = 0;
                                    created->unknown_96 = 0xff;
                                }
                            }
                        }
                        c->unknown_e0 = 1;
                    }
                }
                if (c->x < (long)((unsigned long)g_focus->x - 0xc00000) && o->unknown_11e == 3)
                    o->state = 8;
            }
        }
    }
    if (eng3_1b920(o, 0x100)) {
        release_pending_action(group);
        remove_actor(o);
    }
}
