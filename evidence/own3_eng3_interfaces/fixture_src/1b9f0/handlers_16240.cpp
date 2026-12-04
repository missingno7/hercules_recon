#include <string.h>
extern "C" {
/* ENG3.DLL 0x16240..0x180e0: level-object handlers, HUD/backdrop helpers and the level driver
 * (lane y11 candidate; follows calibration/eng3/handlers_14190.cpp at 0x14190..0x16240).
 * One C++ unit (functions in extern "C"): C++ is 17/20 masked equal, C 14/20 (0x16f30, 0x17090,
 * 0x17130 base/index order only in C++; 0x16c40's /2 vs /10 evaluation order only in C).
 * <string.h> is a genuine use (memset in 0x171a0).
 * Type views follow handlers_14190.cpp, widened at unchanged offsets: Actor +0x21, +0x3e, +0x11e,
 * +0x126 and size 0x134 (array stride of g_eng3_actor_42540); LevelContext +0x03..+0x05, +0x0d,
 * +0x10, +0x26..+0x2c, +0x30, +0x38 (tick), +0x65.  Offsets are provisional shared names.
 * Open residues: 0x16c40 commutative operand order (two sites), 0x171a0 one store scheduled
 * across the memset expansion, 0x174e0 one memory-operand test loaded into al. */
typedef struct Actor Actor;

typedef struct Bounds3D {
    short min_x, min_y, min_z;
    short max_x, max_y, max_z;
} Bounds3D;

struct Actor {
    long x, y, z;
    unsigned char unknown_0c[2];
    short unknown_0e;
    unsigned char unknown_10[0x1c - 0x10];
    unsigned char unknown_1c;
    unsigned char unknown_1d[0x21 - 0x1d];
    unsigned char unknown_21;
    unsigned char category;
    unsigned char mode;
    unsigned char unknown_24;
    unsigned char unknown_25;
    short unknown_26;
    unsigned short unknown_28;
    short state;
    unsigned char unknown_2c[0x2e - 0x2c];
    unsigned short kind;
    short ticks, phase;
    unsigned short sprite;
    short unknown_36;
    unsigned short profile;
    unsigned short scale;
    short unknown_3c;
    short unknown_3e;
    unsigned char unknown_40[0x4a - 0x40];
    unsigned short unknown_4a;
    long parameter;
    unsigned long flags, render_flags;
    unsigned char *owner_context;
    Actor *attachment;
    unsigned char unknown_60[0x64 - 0x60];
    void *image;
    unsigned char unknown_68[0x70 - 0x68];
    short speed, step;
    short unknown_74;
    unsigned char unknown_76[0x88 - 0x76];
    Bounds3D shape;
    unsigned char unknown_94, unknown_95;
    unsigned char unknown_96, unknown_97;
    short unknown_98, unknown_9a;
    long prev_x, prev_y, prev_z;
    long unknown_a8, unknown_ac, unknown_b0, unknown_b4;
    long unknown_b8, unknown_bc, unknown_c0, unknown_c4;
    long unknown_c8, unknown_cc, unknown_d0, unknown_d4;
    long unknown_d8, unknown_dc, unknown_e0;
    unsigned char unknown_e4[0xec - 0xe4];
    unsigned char unknown_ec;
    unsigned char unknown_ed;
    short unknown_ee;
    long unknown_f0, unknown_f4;
    unsigned char unknown_f8[0xfc - 0xf8];
    long unknown_fc, unknown_100;
    unsigned char unknown_104[0x110 - 0x104];
    Actor *unknown_110;
    unsigned char unknown_114[0x116 - 0x114];
    short unknown_116;
    unsigned char unknown_118[0x11e - 0x118];
    short unknown_11e;
    unsigned char unknown_120[0x126 - 0x120];
    short unknown_126;
    unsigned char unknown_128[0x12c - 0x128];
    const long *unknown_12c;
    unsigned char unknown_130[0x134 - 0x130];
};

/* Interface context (g_engine_interface.context_004). */
/* Interface context (g_engine_interface.context_004). */
typedef struct LevelContext {
    signed char level;
    signed char sublevel;
    unsigned char unknown_02;
    unsigned char unknown_03;
    unsigned char unknown_04;
    unsigned char unknown_05;
    unsigned char unknown_06[0x0a - 0x06];
    unsigned char unknown_0a;
    unsigned char unknown_0b;
    signed char unknown_0c;
    unsigned char unknown_0d;
    unsigned char difficulty;
    unsigned char unknown_0f;
    unsigned char unknown_10;
    unsigned char flags_11;
    unsigned char unknown_12[0x14 - 0x12];
    short unknown_14;
    short unknown_16;
    short unknown_18;
    short unknown_1a;
    unsigned short unknown_1c;
    short bar_length_target;
    short bar_length;
    short bar_value;
    short bar_value_target;
    short unknown_26, unknown_28, unknown_2a, unknown_2c;
    unsigned char unknown_2e[0x30 - 0x2e];
    unsigned long buttons_30;
    long unknown_34;
    long tick;
    unsigned long unknown_3c;
    long unknown_40;
    unsigned char unknown_44[0x48 - 0x44];
    unsigned long unknown_48, unknown_4c;
    unsigned char unknown_50[0x54 - 0x50];
    long unknown_54;
    unsigned char unknown_58[0x5c - 0x58];
    volatile unsigned short held_5c;
    volatile unsigned short pressed_5e;
    unsigned short unknown_60, unknown_62, unknown_64, unknown_66;
    unsigned char unknown_68[0x6c - 0x68];
    unsigned short unknown_6c;
    unsigned short enabled_6e;
    unsigned long unknown_70[3];
    unsigned long saved_7c[4];
    unsigned long unknown_8c;
    unsigned long unknown_90;
    unsigned long unknown_94;
    unsigned char unknown_98[0x9c - 0x98];
    unsigned short unknown_9c;
    unsigned char unknown_9e[0xb4 - 0x9e];
    void (*unknown_b4)(int);
    unsigned char unknown_b8[0x128 - 0xb8];
    unsigned char unknown_128;
    unsigned char unknown_129[0x1b30 - 0x129];
    unsigned long unknown_1b30;
} LevelContext;

typedef struct EngineInterfaceView {
    unsigned long signature_000;
    LevelContext *context_004;
    unsigned long unknown_008, unknown_00c;
    unsigned long unknown_010;
} EngineInterfaceView;



typedef struct KindInfo {
    unsigned char *owner;
    long unknown;
} KindInfo;

/* Per-object record in the owner context, located through g_kind_info[profile]. */
typedef struct Sidecar {
    unsigned char unknown_00[4];
    long y;
    unsigned char unknown_08[4];
    unsigned char kind;
} Sidecar;

/* 12-byte per-layer visible range (g_eng3_ranges_4078c, track_unit_20010.cpp). */
typedef struct Eng3Range {
    long tick;
    long first;
    long end;
} Eng3Range;

typedef struct Eng3Game {
    unsigned char unknown_000[0x54];
    void (*method_54)(Actor *);
    unsigned char unknown_058[0x2d0 - 0x58];
    void (*method_2d0)(Actor *);
    unsigned char unknown_2d4[0x30c - 0x2d4];
    void (*method_30c)(Actor *);
} Eng3Game;

/* Frame buffer view: two 12-byte primitives ahead of the ordering table. */
/* Double-buffered frame (0x2088 bytes): draw environment, display environment, two mode
 * primitives and the 0x800-entry ordering table (PSX DB layout). */
typedef struct Eng3Buffer {
    unsigned char unknown_00[0x16];
    unsigned char dtd, dfe, isbg;
    unsigned char unknown_19[0x5c - 0x19];
    unsigned char disp_5c[0x70 - 0x5c];
    unsigned long prim_70[3];
    unsigned long prim_7c[3];
    unsigned long ot[0x800];
} Eng3Buffer;

typedef struct Rect16 {
    short x, y, w, h;
} Rect16;

typedef struct FramePos {
    short x, y;
} FramePos;

extern EngineInterfaceView g_engine_interface;
extern KindInfo g_kind_info[];
extern Actor *g_focus;
extern Actor *g_eng3_actor_42540;
extern Actor *g_eng3_actor_431d4;
extern Actor *g_eng3_actor_3fb0c;
extern Actor *g_eng3_actor_3fb50;
extern Actor *g_eng3_actor_3fb54;
extern Eng3Game *g_eng3_game_40b8c;
extern Eng3Range *g_eng3_ranges_4078c;
extern Eng3Buffer *g_eng3_frame_41448;
extern Eng3Buffer *g_eng3_frame_4144c;
extern unsigned char *g_eng3_prim_43164;
extern unsigned char g_eng3_image_37ba8[];
extern unsigned char g_eng3_image_37c00[];
extern unsigned char g_eng3_image_37c30[];
extern unsigned char g_eng3_image_37c38[];
extern unsigned char g_eng3_image_37ca0[];
extern unsigned char g_eng3_image_37cd8[];
extern void *g_eng3_images_38080[];
extern long g_eng3_x_38100[];
extern long g_eng3_sprites_38120[];
extern short g_eng3_targets_38068[];
extern void (*g_eng3_mode_handlers_41c80[])(void);
extern unsigned short g_eng3_water_level_410e0;
extern short g_eng3_mode_41cb4;
extern short g_eng3_40b92;
extern short g_eng3_height_40640;
extern signed char g_eng3_layer_40638;
extern signed char g_eng3_bounds_id_40639;
extern long g_eng3_unknown_40580;
extern long g_eng3_405b0;
extern long g_camera_y_70ca4;
extern long g_eng3_camera_z_405e8;
extern long g_eng3_center_y_40620;
extern long g_eng3_unknown_3fb88;
extern long g_eng3_unknown_3fb8c;
extern long g_eng3_unknown_38520;
extern Rect16 g_eng3_rect_35110;
extern Rect16 g_eng3_rect_35118;
extern long g_eng3_3803c;
extern long g_eng3_38040;
/* Six adjacent native DWORD one-shot flags at 37b8c..37ba3.
 * Same-unit storage: native 16320 reads and clears each signed DWORD.
 * The complete six-object initialized section is one unique native payload. */
int g_eng3_37b8c = 1;
int g_eng3_37b90 = 1;
int g_eng3_37b94 = 1;
int g_eng3_37b98 = 1;
int g_eng3_37b9c = 1;
int g_eng3_37ba0 = 1;
extern int g_eng3_38140;
extern int g_eng3_3fae4;
extern int g_eng3_3fae8;
extern int g_eng3_3faf0;
extern int g_eng3_3faf4;
extern int g_eng3_3faf8;
extern short g_eng3_3fafc;
extern short g_eng3_3fb00;
extern int g_eng3_3fb04;
extern int g_eng3_3fb08;
extern int g_eng3_3fb20;
extern int g_eng3_3fb2c;
extern int g_eng3_3fb34;
extern int g_eng3_3fb40;
extern int g_eng3_3fb44;
extern int g_eng3_3fb9c;
/* HUD cell state at 0x40110 (view from calibration/eng3/handlers_25040.c, extended). */
typedef struct HudCells {
    unsigned short cell[2];
    unsigned short cached[2];
    unsigned short gauge;
    unsigned short unknown_0a;
} HudCells;

extern HudCells g_eng3_hud_40110;
extern int g_eng3_41c64;
extern int g_eng3_41c68;
extern short g_eng3_41c6c;
extern short g_eng3_41c6e;
extern short g_eng3_41c70;
extern short g_eng3_41c72;
extern long g_eng3_41c74;
extern int g_eng3_41cb0;
extern int g_eng3_41cbc;
extern int g_eng3_41cc0[];
extern short g_eng3_41cfc;
extern short g_eng3_41cfe;
extern short g_eng3_41d00;
extern long g_eng3_41d20[];
extern short g_eng3_41d48;
extern int g_eng3_41d50;
extern long g_eng3_middle_actor_pool;

extern void vec_diff_fixed_1420(const int *, const int *, short *);
extern void eng3_072a0(int, int, int, int, int, int, int);
extern void play_sound(unsigned short, Actor *);
extern void eng3_15340(Actor *);
extern int eng3_18370(void);
extern void eng3_180e0(void);
extern void eng3_18600(void);
extern void eng3_18880(void);
extern void eng3_18950(void);
extern void eng3_18c90(void);
extern void eng3_18eb0(void);
extern void eng3_19030(void);
extern void eng3_19130(void);
extern void eng3_195d0(void);
extern void eng3_19b70(void);
extern void eng3_19cd0(void);
extern void eng3_19d40(void);
extern void eng3_empty_2390(void);
extern void eng3_19200(void);
extern void eng3_19a30(void);
extern void eng3_19c20(void);
extern long eng3_1b2e0(unsigned short, short, unsigned short, int);
extern int eng3_1b650(short *, int, int, long);
extern int eng3_1b920(Actor *, int);
extern Actor *title_08a50(long, long, long, int);
extern void title_08cd0(void *);
extern Actor *attach_actor(Actor *, int);
extern void release_actor(Actor *);
extern int eng3_1dbc0(Actor *);
extern int eng3_1e000(Actor *);
extern void reset_frame_state(Actor *);
extern void select_frame(Actor *, int);
extern int dispatch_local_2a170(long, long, long, int);
extern void advance_planar_motion(Actor *);
extern unsigned int random_limit(int);
extern void title_0c650(unsigned long, unsigned char *);
extern void dispatch_engine_2c960(unsigned char *, Rect16 *);
extern void eng3_22b30(int, Actor *);
extern Actor *title_17ad0(long, long, long, int, int);
extern int title_18600(Actor *, FramePos *);
extern void eng3_284f0(Actor *);

/* Signed-pair animation script step (op < 0: command, else sprite with duration arg). */
typedef struct ScriptStep {
    short op;
    short arg;
} ScriptStep;
/* Per-difficulty damage row at 0x380a0 (32 bytes). */
typedef struct DamageRow {
    long hit_a0, hit_a4, hit_a8, hit_ac, hit_b0;
    long unknown_14[3];
} DamageRow;
/* Profile offset pair at 0x40c40. */
typedef struct ProfileOffset {
    long dx, dy;
} ProfileOffset;
extern Actor *g_eng3_actor_3fb48;
extern void (**g_eng3_callbacks_40ba0)(Actor *);
extern DamageRow g_eng3_damage_380a0[];
extern ProfileOffset g_eng3_offsets_40c40[];
extern long g_eng3_fade_38148[];
extern unsigned char g_eng3_image_37df0[];
extern unsigned char g_eng3_image_37e08[];
extern unsigned char g_eng3_image_37e48[];
extern unsigned char g_eng3_image_37e58[];
extern unsigned char g_eng3_image_37e98[];
extern unsigned char g_eng3_image_37ea0[];
extern unsigned char g_eng3_image_37f50[];
extern unsigned char g_eng3_image_37f88[];
extern unsigned char g_eng3_image_37fb8[];
extern unsigned char g_eng3_image_37fe8[];
extern signed char g_eng3_4063a;
extern signed char g_eng3_iterations_x_40635;
extern long g_eng3_view_angle_40614;
extern long g_eng3_38038;
extern unsigned char g_eng3_4254c;
extern short g_eng3_35168;
extern short g_eng3_3fa40;
extern int g_eng3_3fb24;
extern int g_eng3_3fb28;
extern int g_eng3_3fb68;
extern int g_eng3_3fb6c;
extern int g_eng3_3fb70;
extern int g_eng3_3fb74;
extern int g_eng3_3fb78;
extern int g_eng3_3fb7c;
extern short g_eng3_3fba0;
extern int g_eng3_41cb8;
extern long g_eng3_41d4c;
extern void RemoveFxIdLinks_7f8e(unsigned short, Actor *);
extern void eng3_17ae0(int);
extern int eng3_1a070(void);
extern void eng3_1a110(void);
extern void eng3_1a180(void);
extern void eng3_1a290(void);
extern void unlink_0e4(Actor *);
extern int eng1_29c20(Actor *);
extern int eng3_1ea60(Actor *);
extern int eng3_1eaf0(Actor *);
extern void eng3_1eeb0(Actor *);
extern void title_0c4e0(void);
extern int title_0c4f0(int);

/* Functions in address order. */
void eng3_16240(Actor *o);

void eng3_16320(Actor *o);

static __inline long range_first(int layer)
{
    long v;

    if (g_eng3_ranges_4078c[layer].tick != g_engine_interface.context_004->tick)
        return -1;
    v = g_eng3_ranges_4078c[layer].first;
    if (v < 0)
        v = 0;
    return v << 7;
}

static __inline long range_end(int layer)
{
    long v;

    if (g_eng3_ranges_4078c[layer].tick != g_engine_interface.context_004->tick)
        return -1;
    v = g_eng3_ranges_4078c[layer].end;
    if (v < 0)
        v = 0;
    return v << 7;
}

int eng3_16550(Actor *o);

void eng3_165f0(Actor *o);

void eng3_16670(Actor *o);

void eng3_168b0(Actor *o);

void eng3_168f0(Actor *o);

void eng3_169c0(Actor *o);

void eng3_16af0(Actor *o);

void eng3_16c00(Actor *o);

void eng3_16c40(void);

void eng3_16ea0(void);

void eng3_17090(Actor *a, int i);

void eng3_16f30(void);

void eng3_17090(Actor *a, int i);

void eng3_17130(void);

void eng3_171a0(void);

void eng3_17210(void);

void eng3_174e0(void);

void eng3_178a0(void);

void eng3_17ae0(int code);
int eng3_18630(void);
void eng3_18690(void);
void eng3_18790(void);
void eng3_18bc0(void);
void eng3_18d00(void);
int eng3_18dc0(void);
void eng3_18de0(void);
void eng3_18f70(void);
void eng3_19100(void);
void eng3_19410(short kind);
void eng3_19a30(void);
void eng3_19f30(void);
void eng3_19fd0(void);
void eng3_185c0(void);
void eng3_18350(int tile, short *bounds);


void eng3_180e0(void);

void eng3_18350(int tile, short *bounds);

/* Signed-pair script runner for the player actor (ops -1..-40); returns 1 on op -3. */
int eng3_18370(void);

void eng3_185c0(void);

void eng3_18600(void);

int eng3_18630(void);

void eng3_18690(void);

void eng3_18790(void);

void eng3_18880(void);

void eng3_18950(void);

void eng3_18bc0(void);

void eng3_18c90(void);

void eng3_18d00(void);

int eng3_18dc0(void);

void eng3_18de0(void);

void eng3_18eb0(void);

void eng3_18f70(void);

void eng3_19030(void);

void eng3_19100(void);

void eng3_19130(void);

void eng3_19200(void);

/* Damage by tile kind; every case is a separate body (the compiler merges identical bodies;
 * grouped labels change the switch lowering). */
void eng3_19410(short kind);

/* Mode 5 (hit/push) handler.  Separate case bodies; the 0x21..0x36 cases are listed in descending
 * order (ascending gives 1168 bytes, descending the original 1120); identical bodies still merge into
 * a different register partition than the original (open residue). */
void eng3_195d0(void);

void eng3_19a30(void);

void eng3_19b70(void);

void eng3_19c20(void);

void eng3_19cd0(void);

void eng3_19d40(void);

void eng3_19f30(void);

void eng3_19fd0(void);

/* ---- lane y13 (0x1a070..0x1c010) declarations ----
 * ENG3.DLL 0x1a070..0x1c010 (29 functions; follows the level mode handlers): player axis/limit
 * helpers, level setup/teardown (allocation, frame DB, MAP_PSX.BIN load and header decode), the
 * engine main loop 0x1abb0, grid height/surface queries (0x1b100 decode, 0x1b2e0 height, 0x1b4a0
 * surface code, 0x1b650 track bounds), actor range tests and the per-frame update/draw passes.
 * Delivered as C++ (extern "C"), appended after calibration/eng3/handlers_16240.cpp; the widened
 * Actor / LevelContext / EngineInterfaceView / Eng3Buffer views keep their existing offsets.
 * Context +0x64 is a 16-bit word (0x1a560 clears it with a word store; with that view the
 * canonical 0x174e0 tests unknown_64 & 0x400.. become masked equal).  0x40650..0x4078b is one
 * map-header object (Eng3Map): 0x1af10 reloads lanes[i] after the column/row stores only when
 * they are fields of one object.  Open residues: 0x1a290 (pad word +0x5e loads, equal only with
 * that field volatile), 0x1abb0 (0x3fc70 load order, equal only with it volatile), 0x1b9f0
 * (one base/index order), 0x1b100/0x1b2e0/0x1b4a0/0x1b650 (register allocation/reassociation). */
/* 32-byte per-level row at 0x39870 (Eng3LevelInfo in track_unit_20010.cpp, widened view). */
typedef struct Eng3LevelRow {
    unsigned char unknown_00, unknown_01, unknown_02, unknown_03;
    unsigned char flags_04;
    unsigned char unknown_05[3];
    unsigned long prim_count_08;
    unsigned char unknown_0c[4];
    void (*after_draw_10)(void);
    unsigned char unknown_14[0x20 - 0x14];
} Eng3LevelRow;

/* 24-byte per-sublevel and per-level file rows at 0x38528. */
typedef struct Eng3SubFile {
    unsigned char unknown_00[8];
    unsigned long arg_08;
    unsigned char unknown_0c[0x18 - 0x0c];
} Eng3SubFile;

typedef struct Eng3LevelFile {
    const char *map_00;
    unsigned char unknown_04[8];
    Eng3SubFile *subs_0c;
    unsigned long arg_10;
    unsigned long arg_14;
} Eng3LevelFile;

/* 16-byte grid subdivision row at 0x39a68 (step, fraction mask, scale, row stride - 1). */
typedef struct Eng3GridScale {
    long step;
    long mask;
    long scale;
    long stride;
} Eng3GridScale;

/* 16-byte layer header (g_eng3_layers_40674); the shorts are self-relative offsets. */
typedef struct Eng3Layer {
    unsigned char link;
    unsigned char width;
    unsigned char extent;
    unsigned char depth;
    unsigned short rotation;
    short entries;
    short neighbours;
    short shape;
    unsigned short placement_count;
    short placements;
} Eng3Layer;

/* Per-kind hook records: host 0x40bb4 / middle 0x40b98 (8 bytes), game 0x40b8c (12 bytes). */
typedef struct Eng3Hooks8 {
    void (*create)(void *);
    void (*update)(void *);
} Eng3Hooks8;

typedef struct Eng3Hooks12 {
    void (*create)(Actor *);
    void (*update)(Actor *);
    void (*draw)(Actor *);
} Eng3Hooks12;

/* 0x94-byte host object (0x431c0) and 0xec-byte middle object (0x43174) views. */
typedef struct Eng3Host {
    long x, y, z;
    unsigned char unknown_0c[0x2e - 0x0c];
    unsigned short kind;
    unsigned char unknown_30[0x50 - 0x30];
    unsigned long flags;
    unsigned char unknown_54[0x94 - 0x54];
} Eng3Host;

typedef struct Eng3Middle {
    long x, y, z;
    unsigned char unknown_0c[0x2e - 0x0c];
    unsigned short kind;
    unsigned char unknown_30[0x50 - 0x30];
    unsigned long flags;
    unsigned char unknown_54[0x9c - 0x54];
    long prev_x, prev_y;
    unsigned char unknown_a4[0xec - 0xa4];
} Eng3Middle;

extern Eng3LevelRow g_eng3_levels_39870[];
extern Eng3LevelFile g_eng3_files_38528[];
extern Eng3GridScale g_eng3_grid_39a68[];
extern short g_eng3_sine_38688[];
extern Rect16 g_eng3_clear_rect_381c0;
extern unsigned char g_eng3_script_381d8[];
extern unsigned char g_eng3_script_38210[];
extern unsigned long g_eng3_version_38510;
extern unsigned long g_eng3_version_38518;
extern unsigned short g_eng3_prev_key_3805c;
extern unsigned short g_eng3_next_key_38060;
extern signed char g_eng3_selection_431e4;
extern int g_eng3_vsync_gate_41444;
extern Eng3Hooks8 *g_eng3_host_40bb4;
extern Eng3Hooks8 *g_eng3_middle_actions_40b98;
extern Eng3Host *g_alternate_actor_pool;
extern unsigned char *g_eng3_prims_405c4;
extern unsigned char *g_2df44;
extern long *g_eng3_42550;
extern long *g_eng3_431c8;
extern unsigned char *g_eng3_map_40790;
extern unsigned short g_2bf32, g_2bf44, g_2bf62;
extern unsigned short g_normal_limit_primary, g_alternate_limit_primary, g_eng3_middle_limit_primary;
extern unsigned short g_eng3_40bc6;
extern int g_eng3_41048;
extern int g_eng3_41044;
extern unsigned char g_eng3_3fb80;
extern int g_eng3_3fb84;
extern unsigned long g_eng3_3fc70;
extern short g_eng3_3fa44;
extern short g_eng3_3fba4, g_eng3_3fba8;
extern long g_eng3_3fb94, g_eng3_3fb98;
extern long g_eng3_camera_x_405e0;
extern unsigned long g_eng3_431d0;
extern unsigned char g_2df50;
extern long g_eng3_colour_40630;
extern signed char g_eng3_spread_4063b;
extern signed char g_eng3_spread_4063c;
extern short g_eng3_4063e;
extern void (*g_eng3_after_draw_4064c)(void);
extern unsigned long g_eng3_40628;
/* Map header globals 0x40650..0x4078b (one object: stores to its arrays reload its pointers). */
typedef struct Eng3Map {
    unsigned long *table_50;
    unsigned long *shape_table_54;
    unsigned char *uvs_58;
    short *shapes_5c;
    unsigned long *table_60;
    unsigned long *table_64;
    unsigned long *table_68;
    unsigned long *table_6c;
    unsigned long *table_70;
    Eng3Layer *layers_74;
    unsigned long *shades_78;
    unsigned short *cell_flags_7c;
    unsigned long *table_80;
    unsigned long *lanes_84[32];
    short lane_rows_104[32];
    short lane_columns_144[32];
    signed char lane_limit_184;
    signed char groups_185;
    signed char layer_count_186;
    signed char lane_count_187;
    signed char shape_count_188;
    signed char count_189;
    signed char count_18a;
} Eng3Map;

extern Eng3Map g_eng3_map_40650;
extern short g_eng3_412a4, g_eng3_412a6;
extern short g_eng3_412c0;
extern long g_eng3_40dc4;
extern long g_eng3_40ee4;
extern short g_eng3_41380[];
extern short g_eng3_40f00[];
extern short g_eng3_40f20[];
extern long g_eng3_40cc0[];
extern long g_eng3_40d20[];
extern long g_eng3_40de0[];
extern long g_eng3_40e40[];
extern long g_eng3_40f40[];
extern long g_eng3_40fa0[];
extern long g_eng3_41100[];
extern long g_eng3_411c0[];
extern long g_eng3_41200[];
extern long g_eng3_413a0[];
extern Actor *g_pipeline_actor_7200c;

extern void dbg_printf(const char *);
extern void eng3_01870(void);
extern void eng3_01880(void);
extern void eng3_01890(Actor *);
extern void eng1_call_01e50(void);
extern void dispatch_local_02180(void);
extern void eng3_08050(void);
extern void eng3_082d0(void);
extern void eng3_08340(unsigned long, unsigned long);
extern void eng3_08540(void);
extern void eng3_085a0(void);
extern void eng3_08b20(void);
extern void title_041d0(void);
extern void eng3_0a700(void);
extern void title_04760(void);
extern void title_04870(void);
extern void eng3_0aaa0(int, int, int, int, int, int);
extern void eng1_color_fade_step_5d50(void);
extern void demo_load_5ea0(void);
extern void demo_step_6005(void);
extern int game_state_60f9(void);
extern void fx_update_666b(void);
extern void fx_mode_827f(int);
extern void fx_init_82b7(int);
extern void fx_nop_83d3(void);
extern void eng3_16ea0(void);
extern void eng3_17130(void);
extern void eng3_174e0(void);
extern void eng3_178a0(void);
extern void eng3_1c010(void);
extern void eng3_1c290(void);
extern void eng3_1c430(void);
extern void eng3_1c5c0(void);
extern void eng3_1c720(void);
extern void reset_normal_actor_pool(void);
extern void title_08c90(void);
extern void eng3_process_middle_actor_pool(void);
extern void title_09090(void);
extern void reset_alternate_actor_pool(void);
extern void title_09480(void);
extern void title_095d0(void);
extern void eng3_1f1a0(Actor *, Bounds3D *, int);
extern void initialize_pending_action_groups(void);
extern void title_0c2d0(void);
extern void title_0c2f0(void);
extern void title_0c300(void);
extern int title_0c310(int);
extern void title_0c330(void *);
extern void title_0c340(unsigned long);
extern unsigned long title_0c350(const char *, const char *);
extern void title_0c3b0(void);
extern void title_0c3c0(void);
extern unsigned long title_0c3f0(const char *, const char *, void *, unsigned long);
extern void dispatch_engine_2c3b0(unsigned long);
extern void *title_0c450(void **, unsigned long, unsigned long);
extern void title_0c470(void);
extern void title_0c490(void);
extern int eng1_target_02c4a0(unsigned char *, long, int, int);
extern int title_0c520(Eng3Buffer *, Eng3Buffer *);
extern int title_0c540(int);
extern int title_0c560(int, int);
extern int title_0c5b0(Eng3Buffer *);
extern int title_0c5d0(int);
extern void title_0c670(Rect16 *, int, int, int);
extern void title_0c690(unsigned long *, unsigned long);
extern void title_0c6b0(unsigned long *);
extern void title_0c6d0(unsigned long);
extern void title_0c6e0(unsigned long);
extern void title_0c6f0(void);
extern void title_0c700(void);
extern unsigned short title_0c860(int, int, int, int);
extern void title_0c880(void);
extern int title_0c890(Rect16 *, unsigned long *);
extern int title_0c990(int, int);
extern int title_0c9c0(int, int);
extern int title_0ca10(unsigned char *);
extern int title_0ca20(Eng3Buffer *);
extern void dispatch_engine_2c980(unsigned long *, int, int, int, int);
extern long dispatch_engine_2ca40(unsigned long);
extern void dispatch_engine_2caa0(void);
extern long dispatch_engine_2cc30(unsigned long);
extern void dispatch_engine_2cc40(void (*)(void));
extern void eng3_20190(void);
extern void eng3_22070(void);
extern void eng3_222c0(void);
extern void eng3_22790(void);
extern void eng3_22b90(long, long, long, int);
extern int eng3_24a80(Actor *);
extern void eng3_25060(void);
extern void eng3_250f0(void);

long eng3_1aa30(unsigned long);
void eng3_1af10(void);
void eng3_1b8f0(void);
void eng3_1b9c0(void);
void eng3_1b9f0(void);
void eng3_1bd40(void);

int eng3_1a070(void);

void eng3_1a110(void);

void eng3_1a180(void);

void eng3_1a290(void);

void eng3_1a320(void);

void eng3_1a330(void);

void eng3_1a460(void);

void eng3_1a560(void);

void eng3_1a8f0(int wait);

int eng3_1a930(void);

long eng3_1aa30(unsigned long size);

void eng3_1aac0(Actor *o);

void eng3_1aaf0(Actor *o);

void eng3_1ab20(Actor *o);

void eng3_1abb0(void);

void eng3_1af10(void);

short eng3_1b100(long fx, long fz, signed char *p);

long eng3_1b2e0(unsigned short x, short y, unsigned short z, int layer);

unsigned short eng3_1b4a0(unsigned short x, short y, unsigned short z, int layer);

int eng3_1b650(short *out, int id, int mode, long pos);

int eng3_1b7f0(Actor *o);

void eng3_1b890(Actor *o);

void eng3_1b8c0(Actor *o);

void eng3_1b8f0(void);

int eng3_1b920(Actor *o, int margin);

void eng3_1b9c0(void);

void engine_shutdown(void);

void eng3_1b9f0(void)
{
    int i;
    Eng3Host *h;
    Eng3Middle *m;
    Actor *a;
    unsigned long flags;
    unsigned short kind;

    g_eng3_41044 = 0;
    g_eng3_412a4 = g_eng3_actor_42540->z >> 16;
    g_eng3_412a6 = g_eng3_actor_42540->z >> 16;
    g_eng3_40dc4 = g_eng3_sine_38688[(g_engine_interface.context_004->tick & 0x7f) << 3] * 64 >> 16;
    g_eng3_40ee4 = g_eng3_sine_38688[((g_engine_interface.context_004->tick + 0x10) << 4) & 0x3ff] * 80 >> 16;
    g_eng3_41380[0] = 0;
    g_eng3_40f20[0] = 0;
    g_eng3_40f00[0] = 0;
    g_eng3_412c0 = 0;
    eng3_1c430();
    g_eng3_3fb98 = g_eng3_3fb94;
    g_eng3_3fb94 = g_eng3_camera_x_405e0;
    g_eng3_40d20[0] = 0;
    g_eng3_40fa0[0] = 0;
    g_eng3_40f40[0] = 0;
    g_eng3_40de0[0] = 0;
    g_eng3_411c0[0] = 0;
    g_eng3_41200[0] = 0;
    g_eng3_40e40[0] = 0;
    for (i = g_2bf44; i < g_alternate_limit_primary; i++) {
        h = &g_alternate_actor_pool[i];
        kind = h->kind;
        if (kind) {
            if (h->flags & 0x40)
                g_eng3_411c0[++g_eng3_411c0[0]] = (long)h;
            if (h->flags & 1)
                g_eng3_host_40bb4[kind & 0xfff].update(h);
        }
    }
    for (i = g_2bf62; i < g_eng3_middle_limit_primary; i++) {
        m = &((Eng3Middle *)g_eng3_middle_actor_pool)[i];
        kind = m->kind;
        if (kind) {
            flags = m->flags;
            if (!(flags & 0x800)) {
                m->prev_x = m->x;
                m->prev_y = m->y;
            }
            if (flags & 0x40000)
                g_eng3_40d20[++g_eng3_40d20[0]] = (long)m;
            if (flags & 0x100000)
                g_eng3_41200[++g_eng3_41200[0]] = (long)m;
            if (flags & 1)
                g_eng3_middle_actions_40b98[kind & 0xfff].update(m);
            if (flags & 0x400000)
                g_eng3_40e40[++g_eng3_40e40[0]] = (long)m;
        }
    }
    for (i = g_2bf32; i < g_normal_limit_primary; i++) {
        Actor *base = g_eng3_actor_42540;
        a = base + i;
        if (a->kind) {
            flags = a->flags;
            if (!(flags & 0x800)) {
                a->prev_x = a->x;
                a->prev_y = a->y;
                a->prev_z = a->z;
            }
            if (flags & 0x100000)
                g_eng3_41200[++g_eng3_41200[0]] = (long)a;
            if (flags & 0x80)
                g_eng3_40de0[++g_eng3_40de0[0]] = (long)a;
            if (!(flags & 0x10)) {
                if (a->unknown_ec)
                    a->unknown_ec--;
                else
                    a->unknown_ed = 0;
            } else {
                g_eng3_40f40[++g_eng3_40f40[0]] = (long)a;
            }
            if (flags & 0x240000)
                g_eng3_40d20[++g_eng3_40d20[0]] = (long)a;
            if (flags & 1)
                ((Eng3Hooks12 *)g_eng3_game_40b8c)[a->kind].update(a);
            if (flags & 0x400000)
                g_eng3_40fa0[++g_eng3_40fa0[0]] = (long)a;
        }
    }
}

void eng3_1bd40(void);

/* Continuation 0x1c010..0x1c8a0, bracketed by 1bd40 and the shared pool helpers.
 * Placement expansion reuses ENG1 actor_pipeline_255f0.cpp:eng1_call_26040,
 * with ENG3 layer-relative records and per-layer counters. */
typedef struct SpatialType {
    short x, y, z;
    unsigned short flags, kind;
} SpatialType;
typedef struct ForestPlacement {
    unsigned short x, y, z, type;
} ForestPlacement;
typedef struct ForestRecord {
    long x, y, z;
    unsigned short flags, state, kind, unused;
} ForestRecord;
extern SpatialType *g_2bf50;
extern long g_eng3_40610;
extern long g_eng3_40648;
extern int g_2cbe0[3];
extern unsigned char g_eng3_iterations_y_40636;
extern unsigned char g_eng3_iterations_z_40637;
extern short g_eng3_adjust_y_40642;
extern long g_eng3_step_tolerance_431e0;
typedef struct StartPosition {
    unsigned short x, y;
    unsigned char z, layer;
    unsigned char unknown_06[18];
} StartPosition;
/* The pointer at 38534 is +12 in the existing Eng3LevelFile array. */
extern void eng3_1c9f0(ForestRecord *, int);
extern void eng3_1d050(ForestRecord *, int);
extern void eng3_1d570(ForestRecord *, int);
extern void eng3_1db50(unsigned int);

void eng3_1c010(void);

void eng3_1c290(void);

void eng3_1c430(void);

void eng3_1c5c0(void);

void eng3_1c720(void);
}
