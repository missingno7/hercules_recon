/* ENG3.DLL 0x1aac0..0x1c00f, the object behind handlers_16240.cpp: focus changes, the main loop 0x1abb0, the map header, grid
 * height and surface queries, range tests and the update and draw passes of a frame. Its variables 0x381d8..0x384df stand
 * behind the text of 0x1a930 and in front of its own texts (0x384e0, 0x38510, 0x38518). */
/* Measured VC5 compiler steering: these three headers are the smallest set found that keeps the operand order of all
 * eighteen functions (0x1b100, 0x1b2e0, 0x1b4a0 and 0x1b650 depend on the number of declarations in front). The original
 * include list is unknown. */
#include <stdio.h>
#include <stdlib.h>
#include <malloc.h>
extern "C" {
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
    unsigned short held_5c;
    unsigned short pressed_5e;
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

/* 12-byte per-layer visible range (g_level_game_ranges_word_now, track_unit_20010.cpp). */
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

extern EngineInterfaceView g_engine_interface;
extern Actor *g_focus;
extern Actor *g_title_frame_main_pool;
extern Actor *g_eng3_actor_431d4;
extern Eng3Game *g_title_object_normal_callbacks;
extern Eng3Range *g_level_game_ranges_word_now;
extern Eng3Buffer *g_title_draw_buffer;
extern Eng3Buffer *g_dispatch_frame_base_71ec8;
extern short g_engine_eng3_var;
extern long g_eng3_unknown_3fb88;
extern long g_eng3_unknown_3fb8c;
extern long g_eng3_unknown_38520;
extern long g_2df4c;
extern long grid_scan_20b50(unsigned short, short, unsigned short, int);
extern int eng3_1b650(short *, int, int, long);
extern int eng3_1b920(Actor *, int);
extern void release_actor(Actor *);
extern void (**g_config_fn_34)(Actor *);
extern unsigned char g_level_eng3_data;
extern short g_dispatch_setting_4d858;
extern short g_eng3_3fa40;
extern void snap_to_ground(Actor *);
extern int title_0c4f0(int);

static __inline long range_first(int layer)
{
    long v;

    if (g_level_game_ranges_word_now[layer].tick != g_engine_interface.context_004->tick)
        return -1;
    v = g_level_game_ranges_word_now[layer].first;
    if (v < 0)
        v = 0;
    return v << 7;
}

static __inline long range_end(int layer)
{
    long v;

    if (g_level_game_ranges_word_now[layer].tick != g_engine_interface.context_004->tick)
        return -1;
    v = g_level_game_ranges_word_now[layer].end;
    if (v < 0)
        v = 0;
    return v << 7;
}
void eng3_17130(void);
void eng3_174e0(void);

/* The words 0x40650..0x4078b are one map header object (Eng3Map): 0x1af10 reads lanes[i] again after the column and row
 * stores, as it must when they are fields of one object. */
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

/* 16-byte layer header (g_eng3_layers_40674); the signed shorts are self-relative offsets. */
typedef struct Eng3Layer {
    unsigned char MapLink;
    unsigned char XposLink;  /* 2285f..22892: cell index within the linked layer. */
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
extern Eng3LevelFile eng1_descriptor_rows_5a690[];
extern Eng3GridScale g_eng3_grid_39a68[];
extern short g_eng3_sine_38688[];
extern unsigned char g_eng3_script_381d8[];
extern unsigned char g_eng3_script_38210[];
extern unsigned long g_eng3_version_38510;
extern unsigned long g_eng3_version_38518;
extern int g_game_vsync_gate_word;
extern Eng3Hooks8 *g_pool_alternate_dispatch;
extern Eng3Hooks8 *g_middle_dispatch;
extern Eng3Host *g_2dfa0;
extern unsigned char *g_map_cur;
extern unsigned short g_low_normal_start, g_title_alternate_low_start, g_middle_low_base;
extern unsigned short g_object_normal_capacity, g_pool_config_alternate_capacity, g_actor_middle_capacity;
extern unsigned short g_engine_engine_eng3_word;
extern int g_engine_level_eng3_state_cur;
extern int g_cur_eng3_now_0;
extern unsigned char g_eng3_3fb80;
extern int g_eng3_3fb84;
extern unsigned long g_eng3_3fc70;
extern short g_eng3_3fba4, g_eng3_3fba8;
extern long g_eng3_3fb94, g_eng3_3fb98;
extern long g_camera_x_70ca0;
extern short g_eng3_4063e;
extern unsigned char g_engine_eng3;
extern unsigned char g_engine_eng3_value;
extern unsigned char g_cur_eng3_now;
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
    unsigned short (*cell_flags_7c)[2];  /* OV10 MAPindex: special, light (1b564, 20761). */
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
extern short g_engine_eng3_cur, g_eng3_var;
extern short g_eng3_value;
extern long g_eng3_word_40dc4;
extern long g_level_cur_eng3_value;
extern short g_eng3_word[];
extern short g_eng3_table_40f00[];
extern short g_eng3_40f20[];
extern long g_engine_engine_eng3_value_now[];
extern long g_actor_worklist_714c0[];
extern long g_eng3_word_40de0[];
extern long g_game_actor_vector_secondary_word[];
extern long g_engine_game_eng3_value_value[];
extern long g_actor_vector_primary_now_now[];
extern long g_eng3_global_41100[];
extern long g_eng3_cells_411c0[];
extern long g_actor_worklist_71b20[];
extern long g_level_eng3_var[];
extern Actor *g_pipeline_actor_7200c;

extern void dbg_printf(const char *);
extern void eng3_01870(void);
extern void eng3_01880(void);
extern void eng3_01890(Actor *);
extern void eng1_call_01e50(void);
extern void dispatch_local_02180(void);
extern void eng3_08050(void);
extern void eng3_08540(void);
extern void eng3_085a0(void);
extern void eng3_08b20(void);
extern void title_041d0(void);
extern void eng3_0a700(void);
extern void title_04870(void);
extern void eng1_color_fade_step_5d50(void);
extern void demo_load_5ea0(void);
extern void demo_step_6005(void);
extern int game_state_60f9(void);
extern void fx_update_666b(void);
extern void fx_mode_827f(int);
extern void fx_init_82b7(int);
extern void fx_nop_83d3(void);
extern void eng3_17130(void);
extern void eng3_174e0(void);
extern void eng3_1c010(void);
extern void eng3_1c430(void);
extern void eng3_1c5c0(void);
extern void reset_normal_actor_pool(void);
extern void initialize_normal_actor_pool(void);
extern void reset_middle_actor_pool(void);
extern void initialize_middle_actor_pool(void);
extern void reset_alternate_actor_pool(void);
extern void initialize_alternate_actor_pool(void);
extern void actor_bounds_2a880(Actor *, Bounds3D *, int);
extern void initialize_pending_action_groups(void);
extern void title_0c2f0(void);
extern void title_0c3b0(void);
extern void title_0c3c0(void);
extern void dispatch_engine_2c3b0(unsigned long);
extern void title_0c470(void);
extern void title_0c490(void);
extern int title_0c540(int);
extern int title_0c560(int, int);
extern int title_0c5b0(Eng3Buffer *);
extern int title_0c5d0(int);
extern void title_0c6b0(unsigned long *);
extern void title_0c6d0(unsigned long);
extern int title_0c990(int, int);
extern int title_0c9c0(int, int);
extern long dispatch_engine_2ca40(unsigned long);
extern long dispatch_engine_2cc30(unsigned long);
extern void dispatch_engine_2cc40(void (*)(void));
extern void eng3_20190(void);
extern void eng3_22070(void);
extern void eng3_222c0(void);
extern int title_195f0(Actor *);
extern void eng3_25060(void);
extern void eng3_250f0(void);
void eng3_1af10(void);
void eng3_1b8f0(void);
void eng3_1b9c0(void);
void eng3_1b9f0(void);
void eng3_1bd40(void);
void eng3_1a320(void);
void eng3_1a330(void);
void eng3_1a560(void);
int eng3_1a930(void);

void eng3_1aac0(Actor *o)
{
    o->sprite = 0;
    o->render_flags = 0;
    o->flags = 2;
    o->attachment = g_focus;
    o->unknown_f0 = (long)g_eng3_script_381d8;
    g_eng3_actor_431d4 = o;
}

void eng3_1aaf0(Actor *o)
{
    o->sprite = 0;
    o->render_flags = 0;
    o->flags = 2;
    o->attachment = g_focus;
    o->unknown_f0 = (long)g_eng3_script_38210;
    g_eng3_actor_431d4 = o;
}

void eng3_1ab20(Actor *o)
{
    eng3_01890(o);
    g_eng3_word[++g_eng3_word[0]] = o->shape.max_x;
    g_eng3_table_40f00[++g_eng3_table_40f00[0]] = o->shape.max_z;
    g_eng3_40f20[++g_eng3_40f20[0]] = o->shape.max_y;
    if (g_eng3_actor_431d4 == o->attachment)
        g_engine_level_eng3_state_cur = 1;
}

void title_05fb0(void)
{
    switch (g_eng3_3fb84) {
    case 0:
        title_0c9c0(8, 8);
        g_engine_interface.context_004->sublevel = 0;
        g_engine_interface.context_004->unknown_02 = 0;
        g_engine_interface.context_004->unknown_0a = 3;
        g_engine_interface.context_004->unknown_8c = g_eng3_version_38518;
        g_engine_interface.context_004->unknown_94 = g_eng3_version_38510;
        g_engine_interface.context_004->unknown_48 = 0x13546547;
        g_engine_interface.context_004->unknown_4c = 0xecab9ab8;
        title_0c3b0();
        fx_nop_83d3();
        fx_init_82b7(0);
        dispatch_engine_2c3b0(eng1_descriptor_rows_5a690[g_engine_interface.context_004->level].arg_14);
        dispatch_engine_2cc30(1);
        fx_mode_827f(1);
        g_eng3_3fb80 = 0;
        eng3_1a330();
        eng3_1a930();
        eng3_25060();
        eng3_1b8f0();
        demo_load_5ea0();
        title_0c990(g_engine_interface.context_004->level, 0);
    restart:
        eng3_1a560();
        title_0c5d0(4);
        title_0c3c0();
        if (!g_eng3_3fb80)
            title_0c560(0, 0);
        g_eng3_3fb80 = 1;
        g_game_vsync_gate_word = 0;
        dispatch_engine_2cc40(eng3_1a320);
        g_level_eng3_data = 8;
        g_dispatch_setting_4d858 = 0x80;
        g_eng3_3fa40 = 0;
        title_0c4f0(0);
        g_engine_interface.context_004->unknown_1b30 = 0x100;
        title_0c540(1);
        g_engine_interface.context_004->unknown_3c = g_eng3_3fc70;
        g_engine_interface.context_004->unknown_40 = 0;
        g_engine_interface.context_004->unknown_04 = 0;
        g_engine_interface.context_004->unknown_05 = 1;
        g_engine_interface.context_004->unknown_03 = 5;
        g_engine_interface.context_004->unknown_54 = dispatch_engine_2cc30(1);
        dbg_printf("-------------------------------------------\n");
        g_eng3_3fb84 = 1;
        break;
    case 1:
        break;
    default:
        return;
    }
    g_engine_interface.context_004->unknown_34 = dispatch_engine_2ca40(g_engine_interface.unknown_010 + 0x400);
    title_0c470();
    demo_step_6005();
    dispatch_local_02180();
    title_0c2f0();
    title_0c490();
    dispatch_engine_2cc40(eng3_1a320);
    eng1_color_fade_step_5d50();
    eng3_0a700();
    eng3_08540();
    if (!g_engine_interface.context_004->unknown_04) {
        eng3_222c0();
        eng3_22070();
        eng3_20190();
        eng3_08b20();
        eng3_1b9f0();
        eng3_085a0();
        eng3_174e0();
        eng3_01880();
        eng3_1bd40();
    } else {
        eng3_20190();
        eng3_08b20();
        eng3_085a0();
    }
    eng3_250f0();
    title_0c6d0(0);
    if (g_eng3_3fc70 < g_engine_interface.context_004->unknown_3c + 1)
        dispatch_engine_2cc30(0);
    g_game_vsync_gate_word = 0;
    dispatch_engine_2cc30(0);
    g_game_vsync_gate_word = 1;
    g_engine_interface.context_004->unknown_3c = g_eng3_3fc70;
    g_engine_interface.context_004->unknown_54 = dispatch_engine_2cc30(1);
    title_0c5b0(g_title_draw_buffer);
    if (!g_engine_interface.context_004->unknown_04)
        eng3_08050();
    title_041d0();
    title_04870();
    title_0c6b0(g_title_draw_buffer->ot);
    fx_update_666b();
    dispatch_engine_2ca40(g_engine_interface.context_004->unknown_34);
    g_title_draw_buffer = g_title_draw_buffer == g_dispatch_frame_base_71ec8 ? &g_dispatch_frame_base_71ec8[1] : g_dispatch_frame_base_71ec8;
    g_engine_interface.context_004->tick++;
    if (game_state_60f9())
        goto restart;
}

void eng3_1af10(void)
{
    unsigned short *h;
    unsigned long *p;
    long colour;
    int shapes, lanes, layers, shades, cells, entries, groups;
    int i;

    h = (unsigned short *)(g_map_cur + 8);
    shapes = *h++;
    lanes = *h++;
    layers = *h++;
    shades = *h++;
    cells = *h++;
    entries = *h++;
    groups = *h++;
    h++;
    g_eng3_map_40650.layer_count_186 = layers;
    g_eng3_map_40650.count_189 = cells;
    g_eng3_map_40650.count_18a = entries;
    g_eng3_map_40650.lane_count_187 = lanes;
    g_eng3_map_40650.shape_count_188 = shades;
    g_eng3_map_40650.groups_185 = groups;
    g_eng3_map_40650.lane_limit_184 = lanes > 6 ? 6 : lanes;
    p = (unsigned long *)h + 4;
    g_eng3_map_40650.table_50 = p + (*p >> 2);
    p++;
    g_eng3_map_40650.uvs_58 = (unsigned char *)(p + (*p >> 2));
    p++;
    g_eng3_map_40650.layers_74 = (Eng3Layer *)(p + (*p >> 2));
    p++;
    colour = *p++;
    g_engine_eng3 = colour;
    g_engine_eng3_value = colour >> 8;
    g_cur_eng3_now = colour >> 16;
    for (i = 0; i < lanes; i++, p++) {
        g_eng3_map_40650.lanes_84[i] = (unsigned long *)((unsigned short *)p + (*p >> 1));
        g_eng3_map_40650.lane_columns_144[i] = ((short *)g_eng3_map_40650.lanes_84[i])[0];
        g_eng3_map_40650.lane_rows_104[i] = ((short *)g_eng3_map_40650.lanes_84[i])[1];
        g_eng3_map_40650.lanes_84[i]++;
    }
    g_eng3_map_40650.table_80 = p + (*p >> 2);
    p++;
    g_eng3_map_40650.cell_flags_7c = (unsigned short (*)[2])(p + (*p >> 2));
    p++;
    g_eng3_map_40650.shades_78 = p + (*p >> 2);
    p++;
    g_eng3_map_40650.table_6c = p + (*p >> 2);
    p++;
    g_eng3_map_40650.shapes_5c = (short *)p;
    g_eng3_map_40650.shape_table_54 = p + shapes - 1;
    g_eng3_map_40650.table_60 = p + (shades + shapes);
    g_eng3_map_40650.table_64 = p + (cells + shades + shapes);
    g_eng3_map_40650.table_70 = p + (entries + cells + shades + shapes);
    g_eng3_map_40650.table_68 = p + (groups + entries + cells + shades + shapes);
}

short eng3_1b100(long fx, long fz, signed char *p)
{
    int type, xi, zi;
    unsigned short h0, h1, h2, h3;
    long a, b, m, scale, stride;

    type = *p++;
    if (type == 0) {
        h0 = *p++ << 1;
        if (h0 & 0x100)
            return -1;
        if (h0 & 0x80)
            return h0 & 0x7f;
        h1 = (signed char)(*p & 0x3f) << 1;
        return ((h1 - h0) * (fx & g_eng3_grid_39a68[0].mask) * g_eng3_grid_39a68[0].scale >> 8) + h0;
    }
    if (!(type & ~0xf)) {
        xi = type & 0xf;
        p += g_eng3_grid_39a68[xi].step * fx >> 8;
        h0 = *p++ << 1;
        if (h0 & 0x100)
            return -1;
        if (h0 & 0x80)
            return h0 & 0x7f;
        h1 = (signed char)(*p & 0x3f) << 1;
        return ((g_eng3_grid_39a68[xi].mask & fx) * g_eng3_grid_39a68[xi].scale * (h1 - h0) >> 8) + h0;
    }
    zi = (type >> 4) - 1;
    type &= 0xf;
    p += g_eng3_grid_39a68[type].step * fx >> 8;
    stride = g_eng3_grid_39a68[type].stride;
    h0 = p[(g_eng3_grid_39a68[zi].step * fz >> 8) * (stride + 1)] << 1;
    p += (g_eng3_grid_39a68[zi].step * fz >> 8) * (stride + 1);
    p++;
    if (h0 & 0x100)
        return -1;
    if (h0 & 0x80)
        return h0 & 0x7f;
    m = g_eng3_grid_39a68[type].mask & fx;
    scale = g_eng3_grid_39a68[type].scale;
    h1 = (signed char)(*p & 0x3f) << 1;
    p += stride;
    a = ((h1 - h0) * scale * m >> 8) + h0;
    h2 = *p++ << 1;
    if (h2 & 0x100)
        return -1;
    h3 = (signed char)(*p & 0x3f) << 1;
    b = ((h3 - h2) * scale * m >> 8) + h2;
    m = g_eng3_grid_39a68[zi].mask & fz;
    return (m * g_eng3_grid_39a68[zi].scale * (b - a) >> 8) + a;
}

long grid_scan_20b50(unsigned short x, short y, unsigned short z, int layer)
{
    unsigned char *entry;
    short *ep;
    unsigned long *cell;
    short *shape;
    long height, dy;
    signed char *p;
    long value, flip, above, below;
    long cx, cz, off;
    int fx, fz, count, lane;
    long r;

    z += 0x300;
    below = above = 0x7fff;
    if (x >= 0x8000)
        x = 0x80;
    cx = x >> 7;
    cz = z >> 7;
    fx = (x >> 1) & 0x3f;
    fz = (z >> 1) & 0x3f;
    ep = &g_eng3_map_40650.layers_74[layer].entries;
    entry = (unsigned char *)ep + *ep;
    count = *entry++;
    while (count--) {
        lane = *entry++;
        height = (signed char)*entry++ << 5;
        if ((unsigned short)cz >= (unsigned short)g_eng3_map_40650.lane_columns_144[lane])
            continue;
        if ((unsigned short)cx >= (unsigned short)g_eng3_map_40650.lane_rows_104[lane])
            continue;
        cell = &g_eng3_map_40650.lanes_84[lane][cx * g_eng3_map_40650.lane_columns_144[lane] + cz];
        value = *cell;
        if (value & 1)
            continue;
        flip = value & 0x1000000;
        shape = g_eng3_map_40650.shapes_5c + ((value >> 1) & 0x3ff) * 2 - 1;
        off = *shape;
        if (!off)
            continue;
        p = off + (signed char *)shape;
        r = eng3_1b100(!flip ? fz : 0x3f - fz, fx, p);
        if (r == -1)
            continue;
        dy = height - (r << 1) - (((signed char)(*cell >> 24) & ~1) << 1) - y + 0x40;
        if (dy >= 0) {
            if (dy < above)
                above = dy;
        } else if (dy < below) {
            below = -dy;
        }
    }
    if (above == 0x7fff && g_eng3_4063e != 0x7fff) {
        above = g_eng3_4063e - (unsigned short)y;
        if (above < 0)
            above = 0;
    }
    return (below << 16) + above;
}

unsigned short grid_query_20d30(unsigned short x, short y, unsigned short z, int layer)
{
    unsigned char *entry;
    short *ep;
    unsigned long *cell;
    unsigned char *shape;
    long cx, cz, height, dy;
    int flag, info;
    int count, lane, zs, xs, ys;

    x -= 0x40;
    z += 0x300;
    cz = z >> 7;
    cx = x >> 7;
    ep = &g_eng3_map_40650.layers_74[layer].entries;
    entry = (unsigned char *)ep + *ep;
    count = *entry++;
    while (count--) {
        lane = *entry++;
        height = (signed char)*entry++ << 5;
        if ((unsigned short)cz >= (unsigned short)g_eng3_map_40650.lane_columns_144[lane])
            continue;
        if ((unsigned short)cx >= (unsigned short)g_eng3_map_40650.lane_rows_104[lane])
            continue;
        cell = &g_eng3_map_40650.lanes_84[lane][cx * g_eng3_map_40650.lane_columns_144[lane] + cz];
        dy = height - (((signed char)(*cell >> 24) & ~1) << 1) - y + 0x40;
        flag = g_eng3_map_40650.cell_flags_7c[(*cell >> 11) & 0x1fff][0];
        if (!flag)
            continue;
        shape = (unsigned char *)&g_eng3_map_40650.table_68[flag - 1];
        shape += *(unsigned long *)shape;
        info = *(unsigned short *)shape;
        shape += 2;
        if (!info)
            return *(signed char *)shape;
        xs = (unsigned char)info >> 4;
        ys = info >> 8;
        zs = info & 0xf;
        if (xs)
            shape += ((0x7f - (x & 0x7f)) >> 1) * g_eng3_grid_39a68[xs].step >> 8;
        if (ys)
            shape += (g_eng3_grid_39a68[ys].step * (dy >> 1) >> 8) * g_eng3_grid_39a68[xs].stride;
        if (zs)
            shape += (g_eng3_grid_39a68[zs].step * ((z >> 1) & 0x3f) >> 8) * g_eng3_grid_39a68[ys].stride
                     * g_eng3_grid_39a68[xs].stride;
        return *(signed char *)shape;
    }
    return 0;
}

int eng3_1b650(short *out, int id, int mode, long pos)
{
    unsigned short *left, *right;
    unsigned long *p;
    long frac;
    long next;
    long l1, l3, r1, r3;
    int count, i;

    if (id >= g_eng3_map_40650.groups_185)
        return 0;
    if (pos < 0)
        pos = 0;
    p = &g_eng3_map_40650.table_70[id];
    p += *p >> 2;
    count = *(unsigned short *)p;
    right = (unsigned short *)(p + 1);
    left = right;
    next = 0;
    for (i = 1; i < count; i++) {
        right += 8;
        next = right[0];
        if (next > pos)
            break;
        left = right;
    }
    frac = next - left[0];
    if (frac)
        frac = ((pos - left[0]) << 16) / frac;
    if (mode) {
        r1 = right[1];
        l3 = left[3];
        l1 = left[1];
        r3 = right[3];
        out[0] = (((l3 + r1 - l1 - r3) * frac) >> 16) + l1 - l3 - 0x300;
        out[2] = (((r3 + r1 - l1 - l3) * frac) >> 16) + l3 + l1 - 0x300;
    }
    if (mode) {
        r1 = right[2];
        r3 = right[4];
        l1 = left[2];
        l3 = left[4];
        out[3] = out[1] = l1 + ((((r1 + r3 - l1 - l3) * frac) >> 16) + l3);
    }
    if (mode)
        out[4] = ((((signed char *)right)[0xa] - ((signed char *)left)[0xa]) * frac >> 16)
                 + (short)((signed char *)left)[0xa];
    if (mode)
        out[5] = ((((signed char *)right)[0xc] - ((signed char *)left)[0xc]) * frac >> 16)
                 + (short)((signed char *)left)[0xc];
    if (mode)
        out[6] = ((((signed char *)right)[0xc] - ((signed char *)left)[0xc]) * frac >> 16)
                 + (short)((signed char *)left)[0xc];
    return 1;
}

int eng3_1b7f0(Actor *o)
{
    long x;

    x = o->x >> 16;
    snap_to_ground(o);
    if (x < range_first(o->profile)) {
        release_actor(o);
        return 0;
    }
    if (x > range_end(o->profile))
        return 0;
    return title_195f0(o) != -1;
}

void eng3_1b890(Actor *o)
{
    if (eng3_1b7f0(o)) {
        if (g_eng3_unknown_3fb88 < o->unknown_0e)
            g_eng3_unknown_3fb88 = o->unknown_0e;
        g_eng3_unknown_3fb8c = 1;
    }
}

void eng3_1b8c0(Actor *o)
{
    if (eng3_1b7f0(o)) {
        if (g_eng3_unknown_38520 > o->unknown_0e)
            g_eng3_unknown_38520 = o->unknown_0e;
        g_eng3_unknown_3fb8c = 1;
    }
}

void eng3_1b8f0(void)
{
    g_engine_level_eng3_state_cur = 0;
    g_engine_engine_eng3_word = 0;
    initialize_pending_action_groups();
    initialize_normal_actor_pool();
    initialize_middle_actor_pool();
    initialize_alternate_actor_pool();
}

int eng3_1b920(Actor *o, int margin)
{
    long lo, hi;

    lo = range_first(o->profile);
    if (lo == -1)
        return 1;
    hi = range_end(o->profile);
    if (hi == -1)
        return 1;
    if ((short)(o->x >> 16) < lo - (unsigned short)margin
        || (short)(o->x >> 16) > hi + (unsigned short)margin + 0x100)
        return 1;
    return 0;
}

void eng3_1b9c0(void)
{
    eng1_call_01e50();
    eng3_17130();
    eng3_1c010();
    eng3_01870();
    g_engine_eng3_var = 3;
}

void engine_shutdown(void)
{
    reset_normal_actor_pool();
    reset_middle_actor_pool();
    reset_alternate_actor_pool();
}

void eng3_1b9f0(void)
{
    int i;
    Eng3Host *h;
    Eng3Middle *m;
    Actor *a;
    unsigned long flags;
    unsigned short kind;

    g_cur_eng3_now_0 = 0;
    g_engine_eng3_cur = g_title_frame_main_pool->z >> 16;
    g_eng3_var = g_title_frame_main_pool->z >> 16;
    g_eng3_word_40dc4 = g_eng3_sine_38688[(g_engine_interface.context_004->tick & 0x7f) << 3] * 64 >> 16;
    g_level_cur_eng3_value = g_eng3_sine_38688[((g_engine_interface.context_004->tick + 0x10) << 4) & 0x3ff] * 80 >> 16;
    g_eng3_word[0] = 0;
    g_eng3_40f20[0] = 0;
    g_eng3_table_40f00[0] = 0;
    g_eng3_value = 0;
    eng3_1c430();
    g_eng3_3fb98 = g_eng3_3fb94;
    g_eng3_3fb94 = g_camera_x_70ca0;
    g_actor_worklist_714c0[0] = 0;
    g_actor_vector_primary_now_now[0] = 0;
    g_engine_game_eng3_value_value[0] = 0;
    g_eng3_word_40de0[0] = 0;
    g_eng3_cells_411c0[0] = 0;
    g_actor_worklist_71b20[0] = 0;
    g_game_actor_vector_secondary_word[0] = 0;
    for (i = g_title_alternate_low_start; i < g_pool_config_alternate_capacity; i++) {
        h = &g_2dfa0[i];
        kind = h->kind;
        if (kind) {
            if (h->flags & 0x40)
                g_eng3_cells_411c0[++g_eng3_cells_411c0[0]] = (long)h;
            if (h->flags & 1)
                g_pool_alternate_dispatch[kind & 0xfff].update(h);
        }
    }
    for (i = g_middle_low_base; i < g_actor_middle_capacity; i++) {
        m = &((Eng3Middle *)g_2df4c)[i];
        kind = m->kind;
        if (kind) {
            flags = m->flags;
            if (!(flags & 0x800)) {
                m->prev_x = m->x;
                m->prev_y = m->y;
            }
            if (flags & 0x40000)
                g_actor_worklist_714c0[++g_actor_worklist_714c0[0]] = (long)m;
            if (flags & 0x100000)
                g_actor_worklist_71b20[++g_actor_worklist_71b20[0]] = (long)m;
            if (flags & 1)
                g_middle_dispatch[kind & 0xfff].update(m);
            if (flags & 0x400000)
                g_game_actor_vector_secondary_word[++g_game_actor_vector_secondary_word[0]] = (long)m;
        }
    }
    for (i = g_low_normal_start; i < g_object_normal_capacity; i++) {
        Actor *base = g_title_frame_main_pool;
        a = base + i;
        if (a->kind) {
            flags = a->flags;
            if (!(flags & 0x800)) {
                a->prev_x = a->x;
                a->prev_y = a->y;
                a->prev_z = a->z;
            }
            if (flags & 0x100000)
                g_actor_worklist_71b20[++g_actor_worklist_71b20[0]] = (long)a;
            if (flags & 0x80)
                g_eng3_word_40de0[++g_eng3_word_40de0[0]] = (long)a;
            if (!(flags & 0x10)) {
                if (a->unknown_ec)
                    a->unknown_ec--;
                else
                    a->unknown_ed = 0;
            } else {
                g_engine_game_eng3_value_value[++g_engine_game_eng3_value_value[0]] = (long)a;
            }
            if (flags & 0x240000)
                g_actor_worklist_714c0[++g_actor_worklist_714c0[0]] = (long)a;
            if (flags & 1)
                ((Eng3Hooks12 *)g_title_object_normal_callbacks)[a->kind].update(a);
            if (flags & 0x400000)
                g_actor_vector_primary_now_now[++g_actor_vector_primary_now_now[0]] = (long)a;
        }
    }
}

void eng3_1bd40(void)
{
    int i;
    Eng3Host *h;
    Eng3Middle *m;
    Actor *a;
    unsigned short kind;

    g_engine_engine_eng3_value_now[0] = 0;
    g_eng3_global_41100[0] = 0;
    g_level_eng3_var[0] = 0;
    actor_bounds_2a880(g_focus, &g_focus->shape, 0);
    g_eng3_3fba8 = 0;
    g_eng3_3fba4 = 0;
    if (g_engine_eng3_var)
        g_engine_eng3_var--;
    for (i = g_title_alternate_low_start; i < g_pool_config_alternate_capacity; i++) {
        h = &g_2dfa0[i];
        kind = h->kind;
        if (kind) {
            if (h->flags & 0x10000)
                g_level_eng3_var[++g_level_eng3_var[0]] = (long)h;
            if (h->flags & 2)
                g_pool_alternate_dispatch[kind & 0xfff].update(h);
        }
    }
    for (i = g_middle_low_base; i < g_actor_middle_capacity; i++) {
        m = &((Eng3Middle *)g_2df4c)[i];
        kind = m->kind;
        if (kind && (m->flags & 2))
            g_middle_dispatch[kind & 0xfff].update(m);
    }
    for (i = g_low_normal_start; i < g_object_normal_capacity; i++) {
        a = &g_title_frame_main_pool[i];
        kind = a->kind;
        if (kind && (a->flags & 2))
            ((Eng3Hooks12 *)g_title_object_normal_callbacks)[kind].draw(a);
    }
    for (i = 0; i < g_level_eng3_var[0];) {
        h = (Eng3Host *)g_level_eng3_var[++i];
        g_pool_alternate_dispatch[h->kind & 0xfff].update(h);
    }
    a = g_pipeline_actor_7200c;
    kind = a->kind;
    if (kind)
        ((Eng3Hooks12 *)g_title_object_normal_callbacks)[kind].draw(a);
    eng3_1c5c0();
    if (g_eng3_levels_39870[g_engine_interface.context_004->level].unknown_03) {
        a = g_title_frame_main_pool;
        for (i = 0; i < g_object_normal_capacity; i++, a++)
            a->x = ((a->x - 0x800000) & 0x1fffffff) + 0x800000;
        m = ((Eng3Middle *)g_2df4c);
        for (i = 0; i < g_actor_middle_capacity; i++, m++)
            m->x = ((m->x - 0x800000) & 0x1fffffff) + 0x800000;
        h = g_2dfa0;
        for (i = 0; i < g_pool_config_alternate_capacity; i++, h++)
            h->x = ((h->x - 0x800000) & 0x1fffffff) + 0x800000;
    }
}
void eng3_1c430(void);
void eng3_1c5c0(void);
}
