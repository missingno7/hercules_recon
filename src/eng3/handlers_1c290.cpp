/* ENG3.DLL 0x1c290..0x1c89f: the placement scans, the camera step and the start pose of a level. The placement object
 * 0x1c010 (placements_1c010.c) stands between them and handlers_1aac0.cpp, so they are an object of their own. */
/* Measured VC5 compiler steering: 0x1c5c0 keeps the original operand order with this header in front. The original
 * include list is unknown. */
#include <stdlib.h>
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

typedef struct KindInfo {
    unsigned char *owner;
    long unknown;
} KindInfo;

/* 12-byte per-layer visible range (g_level_game_ranges_word_now, track_unit_20010.cpp). */
typedef struct Eng3Range {
    long tick;
    long first;
    long end;
} Eng3Range;

extern EngineInterfaceView g_engine_interface;
extern KindInfo g_kind_info[];
extern Actor *g_focus;
extern Actor *g_title_frame_main_pool;
extern Actor *g_eng3_actor_431d4;
extern Eng3Range *g_level_game_ranges_word_now;
extern unsigned short g_game_water_level;
extern short g_eng3_height_40640;
extern signed char g_special_frame_index_value;
extern signed char g_eng3_bounds_id_40639;
/* Existing scalar view used by 0x16c40: the section-image bridge binds it to
 * g_camera_y_70ca4 (+4), not another allocation. See CAMERA.md. Keeping
 * this used declaration also preserves the two original declaration groups. */
extern long g_camera_y_70ca4;
extern long g_engine_camera_z_0;
extern long g_game_center_y_value;
extern int g_eng3_3fb9c;
extern void (**g_config_fn_34)(Actor *);
extern signed char g_engine_camera_flags_value;
extern signed char iterations_x_state;
extern long g_view_angle_cur;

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
extern Eng3LevelFile eng1_descriptor_rows_5a690[];
extern unsigned short g_engine_engine_eng3_word;
extern long g_camera_x_70ca0;
extern signed char g_spread_now;
extern short g_eng3_word[];
extern short g_eng3_40f20[];
extern Actor *g_pipeline_actor_7200c;
extern void eng3_1c290(void);
extern void eng3_1c430(void);
extern void eng3_1c5c0(void);
extern void eng3_1c720(void);

typedef struct ForestRecord {
    long x, y, z;
    unsigned short flags, state, kind, unused;
} ForestRecord;
extern long g_game_eng3_cur;
extern long g_game_eng3_value;
extern long g_center_x_now;
extern long g_camera_focal_70ce4;
extern unsigned char g_the_iterations_y_cur;
extern unsigned char g_eng3_iterations_z_40637;
extern short g_adjust_y_word;
extern long g_step_tolerance_word;
typedef struct StartPosition {
    unsigned short x, y;
    unsigned char z, layer;
    unsigned char unknown_06[18];
} StartPosition;
/* The pointer at 38534 is +12 in the existing Eng3LevelFile array. */
extern void place_normal_actor(ForestRecord *, int);
extern void place_middle_actor(ForestRecord *, int);
extern void place_alternate_actor(ForestRecord *, int);
extern void dispatch_resource_action(unsigned int);

void eng3_1c290(void)
{
    unsigned short group = g_focus->profile;
    long lo, hi, x;
    ForestRecord *record;
    int i;
    unsigned short flags, type;
    lo = range_first(group);
    if (lo == -1)
        return;
    hi = range_end(group);
    if (hi == -1)
        return;
    lo -= 0x100;
    hi += 0x100;
    record = (ForestRecord *)g_kind_info[group].owner;
    if (!record)
        return;
    record++;
    for (i = 0; i < g_kind_info[group].unknown; i++, record++) {
        if (g_eng3_actor_431d4 == g_pipeline_actor_7200c && (record->flags & 0x400))
            continue;
        flags = record->flags;
        if ((flags & 0xc800) == 0x800) {
            type = record->kind & 0x7000;
            if (type == 0) place_normal_actor(record, group);
            if (type == 0x4000) place_middle_actor(record, group);
            if (type == 0x2000) place_alternate_actor(record, group);
        } else {
            if (flags & 0xc000)
                continue;
            x = record->x >> 16;
            if (x <= lo || x >= hi)
                continue;
            type = record->kind & 0x7000;
            if (type == 0x1000) dispatch_resource_action(record->kind);
            if (type == 0) place_normal_actor(record, group);
            if (type == 0x4000) place_middle_actor(record, group);
            if (type == 0x2000) place_alternate_actor(record, group);
        }
    }
}

void eng3_1c430(void)
{
    unsigned short group;
    long lo, hi, end, x;
    ForestRecord *record;
    int i;
    unsigned short type;
    for (group = 0; group < g_engine_engine_eng3_word; group++) {
        if (g_level_game_ranges_word_now[group].tick != g_engine_interface.context_004->tick)
            continue;
        lo = range_first(group);
        if (lo == -1)
            continue;
        hi = range_end(group);
        if (hi == -1)
            continue;
        record = (ForestRecord *)g_kind_info[group].owner;
        end = hi + 0x100;
        if (!record)
            return;
        record++;
        for (i = 0; i < g_kind_info[group].unknown; i++, record++) {
            if (g_eng3_actor_431d4 == g_pipeline_actor_7200c && (record->flags & 0x400))
                continue;
            if (record->flags & 0xc000)
                continue;
            x = record->x >> 16;
            if (x <= lo || x <= hi || x >= end)
                continue;
            type = record->kind & 0x7000;
            if (type == 0x1000) dispatch_resource_action(record->kind);
            if (type == 0) place_normal_actor(record, group);
            if (type == 0x4000) place_middle_actor(record, group);
            if (type == 0x2000) place_alternate_actor(record, group);
        }
    }
}

void eng3_1c5c0(void)
{
    short total = 0;
    int i, count;
    if (g_eng3_word[0]) {
        for (i = 0; i < g_eng3_word[0];)
            total += g_eng3_word[++i];
        total = total / i;
    }
    short d = g_game_eng3_value - total;
    if (d) {
        if ((d <= 0x10) & (d >= -0x10)) {
            if (d < 0)
                g_game_eng3_value += (d & 1) - (d >> 1);
            else
                g_game_eng3_value -= (d >> 1) + (d & 1);
        } else
            g_game_eng3_value -= d >> 3;
    }
    count = 0;
    total = 0;
    for (i = 0; i < g_eng3_40f20[0];) {
        total += g_eng3_40f20[++i];
        count++;
    }
    if (count)
        total = total / count;
    d = g_game_eng3_cur - total;
    if (d) {
        if (d > 0x7ff)
            d = 0x1000 - d;
        if (d < -0x7ff)
            d += 0x1000;
        if ((d <= 0x10) & (d >= -0x10)) {
            if (d < 0)
                g_game_eng3_cur += (d & 1) - (d >> 1);
            else
                g_game_eng3_cur -= (d >> 1) + (d & 1);
        } else
            g_game_eng3_cur -= d >> 4;
    }
}

void eng3_1c720(void)
{
    StartPosition *pos, *positions;
    Actor *a = g_title_frame_main_pool;
    positions = (StartPosition *)eng1_descriptor_rows_5a690[g_engine_interface.context_004->level].subs_0c;
    pos = &positions[g_engine_interface.context_004->sublevel];
    a->x = pos->x << 16;
    a->y = pos->y << 16;
    a->z = pos->z << 23;
    g_camera_x_70ca0 = pos->x;
    g_camera_y_70ca4 = pos->y;
    g_engine_camera_z_0 = pos->z << 7;
    g_special_frame_index_value = pos->layer;
    g_focus->profile = pos->layer;
    g_eng3_height_40640 = 0x140;
    g_camera_focal_70ce4 = 0x140;
    g_adjust_y_word = -0x40;
    g_center_x_now = 0xa0;
    g_game_center_y_value = -0x100;
    iterations_x_state = 2;
    g_the_iterations_y_cur = 2;
    g_eng3_iterations_z_40637 = 1;
    g_view_angle_cur = 0;
    if (g_engine_interface.context_004->level != 2)
        g_game_center_y_value = 0xe8;
    if (g_engine_interface.context_004->level == 10) {
        g_game_center_y_value = 0xc4;
        g_spread_now = 0xe;
        g_the_iterations_y_cur = 1;
        g_game_water_level = 0x258;
        g_step_tolerance_word = 2;
    }
    if (g_engine_interface.context_004->level == 8) {
        g_spread_now = 0x10;
        g_focus->z = 0x400000;
        g_step_tolerance_word = 0x10;
        g_game_water_level = 0x258;
    }
    if (g_engine_interface.context_004->level == 2) {
        g_spread_now = 0x18;
        g_game_water_level = 0x1e1;
        g_step_tolerance_word = 8;
    }
    g_eng3_bounds_id_40639 = g_eng3_3fb9c;
    g_engine_camera_flags_value = 0x2a;
}
}
