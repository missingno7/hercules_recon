/* solZ2: canonical owner names replace loader-zero aliases; storage unchanged. */
/* ENG3.DLL 0x20010..0x22e40 (lane y6m merge of lane y6 and its sub-lanes, 2026-10-20).
 * Contents in address order: the tail of the engine-interface wrapper run 0x20010..0x20190 (its head,
 * 0x1f830.., is recorded in calibration/eng3/interface_wrappers.c, actor_services_1e000.c and the TITLE
 * u0c1f0 twin), the track renderer/camera code 0x20190..0x22b30, and the tile/spawn services
 * 0x22b30..0x22e40 (ENG1 0x30010.. / TITLE r17ad0.c family).  One C++ unit (VC5 /TP base/index order),
 * functions in extern "C".  No system or count-only headers (owner ruling 2026-10-20).
 * Record layouts are measured caller/callee views; field names are provisional. */

extern "C" {

typedef struct Actor Actor;
struct Actor {
    long x, y, z;
    unsigned char unknown_0c[0x1f - 0x0c];
    unsigned char unknown_1f;
    unsigned char unknown_20[0x38 - 0x20];
    unsigned short profile;
    unsigned char unknown_3a[0x94 - 0x3a];
    unsigned char unknown_94, unknown_95, unknown_96, unknown_97;
    unsigned char unknown_98[0x9c - 0x98];
    long origin_x;
    unsigned char unknown_a0[0x120 - 0xa0];
    long *unknown_120;                      /* count-prefixed list of linked actors */
};

/* 16-byte track cell: g_eng3_cells_40540[layer][row] and the rebuilt g_eng3_track_40794. */
typedef struct Eng3Cell {
    long x;
    long z;
    short angle_08;
    short angle_0a;
    unsigned short unknown_0c;
    unsigned char curve;
    unsigned char pivot;
} Eng3Cell;

/* 16-byte layer header (g_eng3_layers_40674); the three shorts are self-relative offsets. */
typedef struct Eng3Layer {
    unsigned char link;
    unsigned char width;
    unsigned char extent;
    unsigned char depth;
    unsigned short rotation;
    short entries;
    short neighbours;
    short shape;
    unsigned char unknown_0c[4];
} Eng3Layer;

/* 12-byte per-layer visible range (g_eng3_ranges_4078c). */
typedef struct Eng3Range {
    long tick;
    long first;
    long end;
} Eng3Range;

typedef struct Eng3Matrix {
    short m[3][3];
    long t[3];
} Eng3Matrix;

/* 9-long camera transform at 0x405a0, copied into every visit. */
typedef struct Eng3View {
    long x, y, z;
    long pitch, yaw;
    long unknown_14;
    long unknown_18;
    long unknown_1c;
    long column;
} Eng3View;

typedef struct Eng3Visit {
    unsigned char unknown_00[8];
    Eng3Cell *cell;
    unsigned char unknown_0c[4];
    short depth;
    short unknown_12;
    long column;
    long lateral;
    long row;
    unsigned long packed;
    unsigned char winding;
    unsigned char curve;
    unsigned char shift;
    unsigned char limit;
    unsigned char mode;
    unsigned char layer;
    unsigned char lane;
    unsigned char side;
    unsigned char unknown_2c;
    unsigned char stop;
    short start;
    unsigned short flags;
    unsigned char unknown_32[6];
    long tick;
    unsigned char unknown_3c[8];
    long angle;
    long pivot;
    Eng3View view;
} Eng3Visit;

typedef struct Eng3LevelInfo {
    unsigned char unknown_00[3];
    unsigned char mode;
    unsigned char unknown_04[8];
    unsigned char limit;
    unsigned char shift;
    unsigned char unknown_0e[0x20 - 0x0e];
} Eng3LevelInfo;

typedef struct Eng3Context {
    signed char level;
    unsigned char unknown_01[3];
    unsigned char state;
    unsigned char unknown_05[0x38 - 0x05];
    long tick;
    unsigned char unknown_3c[4];
    long hidden;
} Eng3Context;

typedef struct Eng3Interface {
    unsigned long signature;
    Eng3Context *context;
    unsigned long unknown_08[2];
    unsigned char *scratch;
    short *sine;
    unsigned long unknown_018[(0x2bc - 0x018) / 4];
    void (*slot_2bc)(unsigned long);
    unsigned long unknown_2c0[3];
    void (*slot_2cc)(void *);
    unsigned long unknown_2d0[7];
    void (*slot_2ec)(void *);
    void (*slot_2f0)(void *);
    unsigned long unknown_2f4[3];
    void (*slot_300)(void *);
    unsigned long unknown_304[3];
    void (*slot_310)(void *, void *);
    unsigned long unknown_314[4];
    void (*slot_324)(void);
    unsigned long unknown_328[2];
    void (*slot_330)(void);
    unsigned long unknown_334[10];
    void (*slot_35c)(void *, void *);
    unsigned long unknown_360[2];
    void (*slot_368)(void *);
    void (*slot_36c)(void);
    void (*slot_370)(void);
    void (*slot_374)(void *, void *, void *);
    unsigned long unknown_378[3];
    void (*slot_384)(void *);
    int (*slot_388)(int, int, int, int, int, int, int);
    unsigned long unknown_38c;
    void (*slot_390)(void *, void *, void *);
    unsigned long unknown_394[19];
    void (*slot_3e0)(unsigned long);
    void (*slot_3e4)(void *);
} Eng3Interface;

typedef struct Eng3Frame {
    unsigned char unknown_00[0x88];
    unsigned long ot[1];
} Eng3Frame;

typedef struct Eng3Vertex {
    long xy;
    unsigned long rgb;
} Eng3Vertex;

typedef union Eng3Color {
    unsigned long rgb;
    struct {
        unsigned char r, g, b, code;
    } c;
} Eng3Color;

typedef struct Eng3PolyFT4 {
    unsigned long tag;
    unsigned long color;
    long xy0;
    unsigned long uv0;
    long xy1;
    unsigned long uv1;
    long xy2;
    unsigned short uv2, pad2;
    long xy3;
    unsigned short uv3, pad3;
} Eng3PolyFT4;

typedef struct Eng3PolyGT4 {
    unsigned long tag;
    Eng3Color c0;
    long xy0;
    unsigned long uv0;
    unsigned long rgb1;
    long xy1;
    unsigned long uv1;
    unsigned long rgb2;
    long xy2;
    unsigned short uv2, pad2;
    unsigned long rgb3;
    long xy3;
    unsigned short uv3, pad3;
} Eng3PolyGT4;

typedef struct Eng3UV {
    unsigned long uv0;
    unsigned long uv1;
    unsigned long uv23;
} Eng3UV;

typedef struct ActionRecord8 {
    void (*fn)(Actor *);
    unsigned long unknown;
} ActionRecord8;

typedef struct ActionRecord12 {
    void (*fn)(Actor *);
    unsigned long unknown[2];
} ActionRecord12;

extern Eng3Interface g_engine_interface;
extern Eng3Matrix g_eng3_identity_39490;
extern long g_eng3_scale_39518[];
extern Eng3LevelInfo g_eng3_levels_39870[];
extern long g_eng3_unknown_3fb88;
extern long g_eng3_unknown_3fb8c;
extern long g_eng3_unknown_38520;
extern Eng3Cell *g_eng3_cells_40540[];
extern Eng3View g_eng3_view_405a0;
extern long g_eng3_camera_x_405e0;
extern long g_eng3_view_column_405ec;
extern long g_eng3_view_angle_40614;
extern signed char g_eng3_layer_40638;
extern signed char g_eng3_spread_4063b;
extern signed char g_eng3_spread_4063c;
extern short g_eng3_height_40640;
extern void (*g_eng3_after_draw_4064c)(void);
extern unsigned char *g_eng3_uvs_40658;
extern short *g_eng3_shapes_4065c;
extern Eng3Layer *g_eng3_layers_40674;
extern unsigned short *g_eng3_cell_flags_4067c;
extern long *g_eng3_lanes_40684[];
extern short g_eng3_lane_rows_40704[];
extern short g_eng3_lane_columns_40744[];
extern Eng3Range *g_eng3_ranges_4078c;
extern Eng3Cell *g_eng3_track_40794;
extern ActionRecord12 *g_eng3_game_40b8c;
extern ActionRecord8 *g_eng3_middle_actions_40b98;
extern ActionRecord8 *g_eng3_host_40bb4;
extern void (**g_eng3_tile_actions_40bd4)(int);
extern unsigned short *g_eng3_tiles_40c38;
extern Eng3Frame *g_eng3_frame_41448;
extern unsigned long g_eng3_colors_41460[];
extern unsigned char *g_eng3_prim_43164;
extern Actor *g_eng3_actor_431d4;

extern void title_0c740(long a, long b, long c);
extern void title_0c7a0(void);
extern void eng3_slot_1b0(void *matrix);
extern void eng3_slot_1b4(void *matrix);
extern void title_0c800(long *out);
extern void title_0c820(void *prim);
extern void dispatch_engine_2c790(void *prim);
extern void eng3_slot_290(short *angles, void *matrix);
extern void eng3_slot_294(void *matrix, long *scale);
extern int dispatch_local_2a170(long x, long y, long z, int mode);
extern Actor *title_08a50(long x, long y, long z, int kind);
extern Actor *create_eng3_middle_actor(long x, long y, long z, int kind);
extern Actor *create_eng3_kind_actor(long x, long y, long z, int kind);
extern void append_chain(Actor *owner, Actor *child);

int eng3_20b60(Eng3Visit *visit);
int eng3_21200(Eng3Visit *visit);
int eng3_206f0(Eng3Visit *visit, int lane);
int eng3_20c50(long *stream, Eng3Visit *visit, int count);
int eng3_20ed0(long *stream, Eng3Visit *visit, int count);
int eng3_21390(long *stream, Eng3Visit *visit, int count);
int eng3_21a10(long *stream, Eng3Visit *visit, int count);
void eng3_204c0(Eng3Visit *visit, unsigned char *entries, int layer, int start, int count, int force);

/* GTE-style vertex/depth wrappers and the debug hook (projectors 0x20c50..0x21a10). */
extern void title_0c760(short *vec);
extern void eng3_slot_1a4(void);
extern void title_0c7b0(void);
extern void eng3_slot_1c4(short *vec);
extern void title_0c810(void *out);
extern void title_0c850(short *out);
extern void eng3_empty_2390(const char *);

/* 0x40678: per-cell corner shade bytes (one byte per quad corner), indexed by visit->flags >> 4
 * (project name from calibration/eng3/render_unit_22f00.cpp). */
extern unsigned long *g_eng3_shades_40678;

/* camera state (0x22070 view setup, 0x222c0 follow) */
extern unsigned short g_eng3_damp_x_399f0[];
extern unsigned short g_eng3_damp_y_39a18[];
extern unsigned short g_eng3_damp_z_39a40[];
extern long g_eng3_angle_3fc78;
extern long g_eng3_unknown_40580;
extern long g_eng3_camera_y_405e4;
extern long g_eng3_camera_z_405e8;
extern long g_eng3_view_row_405f0;
extern long g_eng3_view_depth_405f4;
extern long g_eng3_offset_x_405f8;
extern long g_eng3_offset_y_405fc;
extern long g_eng3_offset_z_40600;
extern long g_eng3_prior_x_40604;
extern long g_eng3_prior_y_40608;
extern long g_eng3_center_x_4061c;
extern long g_eng3_center_y_40620;
extern long g_eng3_focal_40624;
extern signed char g_eng3_iterations_x_40635;
extern signed char g_eng3_iterations_y_40636;
extern signed char g_eng3_iterations_z_40637;
extern signed char g_eng3_bounds_id_40639;
extern unsigned char g_eng3_camera_flags_4063a;
extern short g_eng3_adjust_y_40642;
extern short g_eng3_adjust_z_40644;

extern void eng3_slot_2b8(long a, long b);
extern long eng3_1b2e0(long x, long y, short z, int layer);
extern int eng3_1b650(short *bounds, int id, int mode, long x);

/* track rebuild: layer count byte, allocator wrappers */
extern signed char g_eng3_layer_count_40786;
extern void title_0c330(void *block);
extern void *title_0c450(void **block, unsigned long size, unsigned long flags);

/* 0x22de0 (TITLE 0x17b90 / ENG1 0x303d0 twin) callees, by their recorded symbols */
extern void title_02dc0(Actor *actor);
extern void title_04410(Actor *actor);
extern int eng3_24a80(Actor *actor);



int eng3_21a10(long *stream, Eng3Visit *visit, int count)
{
    short sv[2][4];
    short *v;
    unsigned long *colors;
    unsigned long corner;
    long w;
    long ybase;
    long pivot;

    corner = g_eng3_shades_40678[visit->flags >> 4];
    colors = &g_eng3_colors_41460[(visit->flags & 7) << 6];
    sv[0][0] = corner & 0xff;
    sv[0][1] = (corner >> 8) & 0xff;
    sv[0][2] = (corner >> 16) & 0xff;
    sv[0][3] = (corner >> 24) & 0xff;
    v = (short *)(g_engine_interface.scratch + 0x40);
    w = *stream++;
    ybase = visit->lateral - (((signed char)(visit->packed >> 24) >> 1) << 2) - g_eng3_view_405a0.y;
    pivot = visit->pivot;
    if (visit->curve == 1) {
        long r, a;
        short x, t, ang, rad;
        long lo, b0, d0, b1, d1;

        r = 0x7d8 - visit->column * 128;
        a = ((visit->row - pivot + 0x10) << 6) + visit->angle;
        sv[1][0] = -(g_engine_interface.sine[(a - 0x400) & 0xfff] * r) >> 12;
        sv[1][2] = -(g_engine_interface.sine[a & 0xfff] * r) >> 12;
        if (visit->winding) {
            b0 = sv[0][1];
            d0 = sv[0][0] - sv[0][1];
            b1 = sv[0][3];
            d1 = sv[0][2] - sv[0][3];
            do {
                x = (signed char)w * 2;
                t = w >> 24;
                ang = a + t;
                rad = x - r;
                v[0] = g_engine_interface.sine[(ang - 0x400) & 0xfff] * rad >> 12;
                v[2] = g_engine_interface.sine[ang & 0xfff] * rad >> 12;
                v[1] = ((w >> 8) << 1) + ybase;
                title_0c760(v);
                title_0c7b0();
                x += 0x40;
                lo = x * d0 / 128 + b0;
                *(unsigned long *)(v + 2) = colors[((d1 * x / 128 - lo + b1) * t / 64 + lo) >> 2];
                title_0c810(v);
                w = *stream++;
                v += 4;
            } while (--count);
        } else {
            b0 = sv[0][0];
            d0 = sv[0][1] - sv[0][0];
            b1 = sv[0][2];
            d1 = sv[0][3] - sv[0][2];
            do {
                x = (signed char)w * 2;
                t = w >> 24;
                ang = a + t;
                rad = -(r + x);
                v[0] = g_engine_interface.sine[(ang - 0x400) & 0xfff] * rad >> 12;
                v[2] = g_engine_interface.sine[ang & 0xfff] * rad >> 12;
                v[1] = ((w >> 8) << 1) + ybase;
                title_0c760(v);
                title_0c7b0();
                x += 0x40;
                lo = x * d0 / 128 + b0;
                *(unsigned long *)(v + 2) = colors[((d1 * x / 128 - lo + b1) * t / 64 + lo) >> 2];
                title_0c810(v);
                w = *stream++;
                v += 4;
            } while (--count);
        }
    } else {
        long r, a;
        short x, t, ang, rad;
        long lo, b0, d0, b1, d1;

        r = -0x258 - visit->column * 128;
        a = ((pivot - visit->row - 0x10) << 6) + visit->angle;
        sv[1][0] = g_engine_interface.sine[(a - 0x400) & 0xfff] * r >> 12;
        sv[1][2] = g_engine_interface.sine[a & 0xfff] * r >> 12;
        if (visit->winding) {
            b0 = sv[0][1];
            d0 = sv[0][0] - sv[0][1];
            b1 = sv[0][3];
            d1 = sv[0][2] - sv[0][3];
            do {
                x = (signed char)w * 2;
                t = w >> 24;
                ang = a - t;
                rad = r - x;
                v[0] = g_engine_interface.sine[(ang - 0x400) & 0xfff] * rad >> 12;
                v[2] = g_engine_interface.sine[ang & 0xfff] * rad >> 12;
                v[1] = ((w >> 8) << 1) + ybase;
                title_0c760(v);
                title_0c7b0();
                x += 0x40;
                lo = x * d0 / 128 + b0;
                *(unsigned long *)(v + 2) = colors[((d1 * x / 128 - lo + b1) * t / 64 + lo) >> 2];
                title_0c810(v);
                w = *stream++;
                v += 4;
            } while (--count);
        } else {
            b0 = sv[0][0];
            d0 = sv[0][1] - sv[0][0];
            b1 = sv[0][2];
            d1 = sv[0][3] - sv[0][2];
            do {
                x = (signed char)w * 2;
                t = w >> 24;
                ang = a - t;
                rad = r + x;
                v[0] = g_engine_interface.sine[(ang - 0x400) & 0xfff] * rad >> 12;
                v[2] = g_engine_interface.sine[ang & 0xfff] * rad >> 12;
                v[1] = ((w >> 8) << 1) + ybase;
                title_0c760(v);
                title_0c7b0();
                x += 0x40;
                lo = x * d0 / 128 + b0;
                *(unsigned long *)(v + 2) = colors[((d1 * x / 128 - lo + b1) * t / 64 + lo) >> 2];
                title_0c810(v);
                w = *stream++;
                v += 4;
            } while (--count);
        }
    }
    title_0c760(sv[1]);
    eng3_slot_1a4();
    eng3_slot_1c4(sv[1]);
    if (sv[1][2] < 0x20)
        return -1;
    visit->depth = sv[1][2] >> 2;
    return 0;
}

}
