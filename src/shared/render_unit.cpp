/* The render unit: ENG1.DLL 0x30010..0x32aff (after the actor and effect units) and ENG3.DLL 0x22bd0..0x25060, in
 * the original order. It spawns actors, projects and draws objects, sprites and models, and ends with the module's
 * own camera transforms (ENG1 0x31fd0.., ENG3 0x24ac0..). TITLE.DLL has the same functions in u17cb0.cpp and r17ad0.c.
 *
 * Measured compiler steering: the operand order of VC5 depends on the number of names declared before a function.
 * The headers are the smallest measured set with which every function of both modules except ENG3 make_colour is
 * equal: io.h in ENG1, locale.h in ENG3. Three prototypes stand behind title_17cb0 and the shape tables behind
 * title_18b20, where they are first used, for the same reason. The original includes and declarations are not known. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#ifdef HERCULES_ENGINE3
#include <locale.h>
#else
#include <io.h>
#endif
#include "../title/title_engine.h"

/* Constants of the module's display buffer, scratch area and view: ENG3 sorts by depth & ~3 and looks along the other axis. */
#ifdef HERCULES_ENGINE3
#define OT_SIZE 0x800
#define OT_SLOT(depth) (OT_SIZE - 2 - ((depth) & ~3))
#define OT_LAST 0x7fe
#define FAR_DEPTH 0x67f
#define SCRATCH_VERTICES 0x10
#define FACES_AWAY >
#else
#define OT_SIZE 0x500
#define OT_SLOT(depth) (OT_SIZE - 0x41 - (depth))
#define OT_LAST 0x4bf
#define FAR_DEPTH 0x43f
#define SCRATCH_VERTICES 0x18
#define FACES_AWAY <
#endif

extern "C" {

typedef struct TitleObj TitleObj;

typedef struct TitleRect {
    short x, y, w, h;
} TitleRect;
typedef struct TitleDrawEnv {
    TitleRect clip;
    short ofs[2];
    TitleRect tw;
    unsigned short tpage;
    unsigned char dtd;
    unsigned char dfe;
    unsigned char isbg;
    unsigned char r0, g0, b0;
    unsigned long dr_env[16];
} TitleDrawEnv;
typedef struct TitleDispEnv {
    TitleRect disp;
    TitleRect screen;
    unsigned char isinter;
    unsigned char isrgb24;
    unsigned char pad0, pad1;
} TitleDispEnv;
typedef struct FrameBuffer {        /* display buffer */
    TitleDrawEnv draw;                /* 0x0000 */
    TitleDispEnv disp;                /* 0x005c */
    unsigned char unknown_070[0x18];  /* 0x0070 */
    unsigned long ot[OT_SIZE];        /* 0x0088 ordering table */
} FrameBuffer;
#ifdef HERCULES_ENGINE1
typedef struct KindRecord {           /* 8-byte kind record at g_actor_pool_middle_types */
    void *image_00;
    unsigned char unknown_04[2];
    unsigned char group_06;
    unsigned char unknown_07;
} KindRecord;
#endif

extern FrameBuffer *g_dispatch_frame_base_71ec8;
#ifdef HERCULES_ENGINE1
extern KindRecord *g_actor_pool_middle_types;
extern unsigned short *g_actor_config_44;

unsigned long dispatch_local_2a170(long x, long y, long z, int step);
unsigned long grid_scan_20b50(long x, long y, long z, int group);

unsigned int dispatch_local_30010(long x, long y, long z, unsigned short mask)
{
    unsigned short w;

    w = g_actor_config_44[dispatch_local_2a170(x, y, z, 0)];
    if (w & 0x8000) {
        return 0;
    }
    return w & mask;
}

int eng1_30050(long x, long y, long z)
{
    unsigned long g;
    unsigned short w;

    w = g_actor_config_44[dispatch_local_2a170(x, y, z, 0)];
    if (w & 0x100) {
        g = grid_scan_20b50(x >> 16, y >> 16, z >> 16, 0);
        if ((unsigned short)g > 0x100 && (g & 0xffff0000) < 0x1000000) {
            return 1;
        }
    }
    return 0;
}
#endif

typedef struct TitleObject {
    unsigned long unknown_000;
    unsigned long unknown_004;
    unsigned char unknown_008[0x00c - 0x008];
    unsigned char unknown_00c[0x01f - 0x00c];
    unsigned char unknown_01f;
    unsigned char unknown_020[0x022 - 0x020];
    unsigned char unknown_022;
    unsigned char unknown_023;
    unsigned char unknown_024[0x02e - 0x024];
    unsigned short unknown_02e;
    unsigned char unknown_030[0x034 - 0x030];
    unsigned short unknown_034;
    unsigned short unknown_036;
    unsigned short unknown_038;
    unsigned char unknown_03a[0x03e - 0x03a];
    unsigned short unknown_03e;
    unsigned char unknown_040[0x04a - 0x040];
    unsigned short unknown_04a;
    unsigned char unknown_04c[0x054 - 0x04c];
    unsigned long unknown_054;
    unsigned char unknown_058[0x064 - 0x058];
    void *unknown_064;
    unsigned char unknown_068[0x070 - 0x068];
    unsigned short unknown_070;
    unsigned short unknown_072;
    unsigned short unknown_074;
    unsigned char unknown_076[0x094 - 0x076];
    unsigned char unknown_094;
    unsigned char unknown_095;
    unsigned char unknown_096;
    unsigned char unknown_097[0x120 - 0x097];
    int *unknown_120;
} TitleObject;
typedef struct TitleVtable8 {
    void (*fn)(void *obj);
    unsigned long unknown_004;
} TitleVtable8;
typedef struct TitleVtable12 {
    void (*fn)(void *obj);
    unsigned char unknown_004[0x0c - 0x04];
} TitleVtable12;

extern TitleVtable12 *g_title_object_normal_callbacks;
extern TitleVtable8 *g_middle_dispatch;
extern TitleVtable8 *g_pool_alternate_dispatch;

TitleObject *spawn_normal(int a0, int a1, int a2, unsigned short size);
TitleObject *spawn_middle(int a0, int a1, int a2, unsigned short size);
TitleObject *spawn_kind(int a0, int a1, int a2, unsigned short size);
void append_chain(TitleObject *owner, TitleObject *child);
int title_194e0(char *obj, int *vec, int k);

TitleObject *title_17ad0(int a0, int a1, int a2, unsigned short size, int a4)
{
    TitleObject *obj;

    if (size & 0x6000) {
        if (size & 0x4000) {
            obj = spawn_middle(a0, a1, a2, size);
            if (obj != 0) {
#ifdef HERCULES_ENGINE3
                obj->unknown_038 = a4;
#endif
                g_middle_dispatch[size & 0xfff].fn(obj);
            }
        } else {
            obj = spawn_kind(a0, a1, a2, size);
            if (obj != 0) {
#ifdef HERCULES_ENGINE3
                obj->unknown_038 = a4;
#endif
                g_pool_alternate_dispatch[size & 0xfff].fn(obj);
            }
        }
    } else {
        obj = spawn_normal(a0, a1, a2, size);
        if (obj != 0) {
#ifdef HERCULES_ENGINE3
            obj->unknown_038 = a4;
#endif
            g_title_object_normal_callbacks[size & 0xfff].fn(obj);
        }
    }
    return obj;
}

void spawn_actor_with_owner(TitleObject *owner, int a0, int a1, int a2, unsigned short size)
{
    TitleObject *obj;

    if (size & 0x6000) {
        if (size & 0x4000) {
            obj = spawn_middle(a0, a1, a2, size);
            if (obj != 0) {
                obj->unknown_094 = owner->unknown_094;
                obj->unknown_095 = owner->unknown_095;
                obj->unknown_096 = owner->unknown_096;
#ifdef HERCULES_ENGINE3
                obj->unknown_038 = owner->unknown_038;
#endif
                g_middle_dispatch[size & 0xfff].fn(obj);
            }
        } else {
            obj = spawn_kind(a0, a1, a2, size);
            if (obj != 0) {
#ifdef HERCULES_ENGINE3
                obj->unknown_038 = owner->unknown_038;
#endif
                g_pool_alternate_dispatch[size & 0xfff].fn(obj);
            }
        }
    } else {
        obj = spawn_normal(a0, a1, a2, size);
        if (obj != 0) {
            obj->unknown_094 = owner->unknown_094;
            obj->unknown_095 = owner->unknown_095;
            obj->unknown_096 = owner->unknown_096;
#ifdef HERCULES_ENGINE3
            obj->unknown_038 = owner->unknown_038;
#endif
            append_chain(owner, obj);
            g_title_object_normal_callbacks[size & 0xfff].fn(obj);
        }
    }
}

typedef struct TitleFrameBox {
    unsigned short ext_00;
    unsigned short ext_02;
    signed char dx_04;
    signed char dy_05;
} TitleFrameBox;
#ifdef HERCULES_ENGINE1
typedef struct SpawnPoint {           /* 12-byte spawn point at 0x71ee0 */
    short x, y, z;
    unsigned char unknown_06[6];
} SpawnPoint;

extern TitleObject *g_native_pointer_7217c;
extern SpawnPoint g_71ee0[];
extern unsigned short g_51ac0[][4];
#endif

void title_0c7b0(void);
#ifdef HERCULES_ENGINE1
void reset_frame_state(TitleObject *p);
void interpret_word_stream(TitleObject *p);
void remove_actor_variant(TitleObject *p);

void eng1_30290(TitleObject *obj, unsigned short event)
{
    unsigned short kind;
    SpawnPoint *pt;

    if ((unsigned int)obj < 100) {
        if ((unsigned int)obj < 0x80) {
            kind = g_51ac0[1][event];
            if (kind != 0) {
                title_17ad0((g_71ee0[(int)obj].x + 16) << 16, (g_71ee0[(int)obj].y + 16) << 16,
                                     (g_71ee0[(int)obj].z + 16) << 16, kind, g_native_pointer_7217c->unknown_038);
            }
        }
    } else {
        kind = g_51ac0[obj->unknown_02e & 0xf][event];
        if (kind != 0) {
            obj->unknown_022 = g_actor_pool_middle_types[kind & 0xfff].group_06;
            obj->unknown_064 = g_actor_pool_middle_types[kind & 0xfff].image_00;
            obj->unknown_02e = (kind & 0xfff) | 0x4000;
            reset_frame_state(obj);
            interpret_word_stream(obj);
        } else {
            remove_actor_variant(obj);
        }
    }
}

void eng1_30380(TitleObject *obj, int kind)
{
    obj->unknown_022 = g_actor_pool_middle_types[kind & 0xfff].group_06;
    obj->unknown_064 = g_actor_pool_middle_types[kind & 0xfff].image_00;
    obj->unknown_02e = (kind & 0xfff) | 0x4000;
    reset_frame_state(obj);
    interpret_word_stream(obj);
}
#endif

typedef struct TitleMatrix {      /* PSX MATRIX */
    short m[3][3];
    long t[3];
} TitleMatrix;
typedef struct TitleSVec {        /* PSX SVECTOR */
    short vx;
    short vy;
    short vz;
    short pad;
} TitleSVec;
typedef struct TitleXY {
    int x;
    int y;
} TitleXY;
struct TitleObj {
    TitleXY pos_000;
    int z_008;
    unsigned short w_0c;
    unsigned short w_0e;
    short w_10;
    unsigned char unknown_012[0x14 - 0x12];
    short w_014;
    short w_016;
    short w_018;
    unsigned char unknown_01a[0x1e - 0x1a];
    unsigned char b_01e;
    unsigned char flags_01f;
    unsigned char byte_020;
    unsigned char b_021;
    unsigned char b_022;
    unsigned char byte_023;
    unsigned char b_024;
    unsigned char unknown_025[0x26 - 0x25];
    short w_026;
    short w_028;
    unsigned char unknown_02a[0x2c - 0x2a];
    unsigned short w_02c;
    unsigned char unknown_02e[0x34 - 0x2e];
    unsigned short w_034;
    unsigned short w_036;
    unsigned short w_038;
    unsigned short w_03a;
    unsigned short w_03c;
    unsigned short w_03e;
    unsigned char unknown_040[0x46 - 0x40];
    unsigned short w_046;
    unsigned char unknown_048[0x4a - 0x48];
    unsigned short w_04a;
    int dword_04c;
    unsigned char unknown_050[0x54 - 0x50];
    unsigned int flags_054;
    unsigned char unknown_058[0x5c - 0x58];
    unsigned char *stream_05c;
    unsigned char unknown_060[0x68 - 0x60];
    struct TitleObj *next_068;
    unsigned char unknown_06c[0x70 - 0x6c];
    TitleSVec rot_070;
    int trans_078[3];
    unsigned char unknown_084[0x120 - 0x84];
    unsigned int *list_120;
};

int title_195f0(TitleObj *o);
int title_19470(char *obj, int *vec);
void title_04410(void *p);
void title_02dc0(void *p);
void title_0ca40(short *angles, TitleMatrix *m);
void title_0c7d0(void *a);
void title_0c790(void);
int title_04d80(int index, int key);

void title_17b90(TitleObject *obj)
{
    int *list;
    int count;
    TitleObject *item;

    if (title_195f0((TitleObj *)obj) == -1) {
        obj->unknown_01f |= 8;
        return;
    }
    list = obj->unknown_120;
    count = *list++;
    while (count--) {
        item = (TitleObject *)*list++;
        title_04410(item);
        title_195f0((TitleObj *)item);
        title_02dc0(item);
    }
}

void title_17bf0(TitleObject *obj)
{
    unsigned short buf[4];
    TitleMatrix out;
    int r;
    int *list;
    int count;
    TitleObject *item;

    r = title_195f0((TitleObj *)obj);
    if (r == -1) {
        obj->unknown_01f |= 8;
        return;
    }
    list = obj->unknown_120;
    count = *list;
    list++;
    buf[0] = obj->unknown_070 << 2;
    buf[1] = r / 2 + (obj->unknown_072 << 2);
    buf[2] = obj->unknown_074 << 2;
    title_0ca40((short *)buf, &out);
    title_0c7d0(&out);
    title_0c790();

    while (count--) {
        item = (TitleObject *)*list++;
        if (item != 0) {
            if (title_19470((char *)&item->unknown_00c, (int *)item) != 0) {
                title_04410(item);
                title_02dc0(item);
            }
        }
    }
}

/* ---- objects, sprites and models ---- */

#if defined(HERCULES_SCENE_NOTIFICATIONS) && (!defined(_MSC_VER) || _MSC_VER > 1100)
#include "../shared/scene_notify.h"
#endif

typedef struct TitleRecord {      /* resource slot: file path and entry count */
    char *path_00;
    unsigned short count_04;
    unsigned char unknown_06[6];
    unsigned char *table_0c;
    unsigned short type_10;
    unsigned short state_12;
} TitleRecord;
typedef struct TitleStream {
    unsigned char unknown_000[0x5c];
    unsigned char *stream_05c;
} TitleStream;
typedef struct TitleSpanXY {
    int x;
    int y;
} TitleSpanXY;
typedef struct TitleSpan {         /* 16-byte child record of a group object */
    TitleSpanXY pos_000;
    int z_008;
    unsigned short id_00c;
    unsigned short flags_00e;
} TitleSpan;
typedef struct TitleTile {         /* 12-byte single-pixel tile primitive (code 0x68) */
    unsigned long *next_000;
    unsigned char r0, g0, b0, code;
    unsigned long xy_008;
} TitleTile;
typedef struct TitleVertex {
    unsigned long xy;
    long z;
} TitleVertex;

extern FrameBuffer *g_title_draw_buffer;
extern TitleRecord g_actor_resources[];
extern int g_camera_focal_70ce4;
extern TitleObj *g_2dfa0;
extern TitleTile *g_2df40;

void title_196f0(TitleObj *o, int v);
void title_02cc0(TitleObj *o);
void title_17cb0(TitleObj *obj);
void eng1_058e0(TitleObj *o, unsigned long *ot);

void title_17cb0(TitleObj *obj)
{
    unsigned int flags;
    int z;
    int xy[2];
    int acc;
    unsigned long *ot;
    int count;
    TitleSpan *span;
    int r;
    unsigned short id;
    unsigned short *e;

    flags = obj->flags_054;
    if (g_actor_resources[obj->b_022].type_10 != 3) {
        if (title_04d80(obj->b_022, obj->w_034) == 0) {
            return;
        }
    }
    r = title_195f0(obj);
    if (r == -1) {
        obj->flags_01f |= 8;
        return;
    }
    title_196f0(obj, r);
    title_0c790();
    span = (TitleSpan *)obj->stream_05c - 1;
    count = obj->w_036;
    g_2dfa0->byte_023 = 0;
    g_2dfa0->w_02c = obj->w_02c;
    acc = 0;
    g_2dfa0->b_022 = obj->b_022;
    g_2dfa0->w_04a = obj->w_04a;
    if (flags & 0x100000) {
        g_2dfa0->rot_070 = obj->rot_070;
    } else {
        g_2dfa0->rot_070.vx = g_2dfa0->rot_070.vy = g_2dfa0->rot_070.vz = 0;
    }
    z = obj->rot_070.vz;
    ot = &g_title_draw_buffer->ot[OT_SLOT(obj->w_10)];
#if defined(HERCULES_SCENE_NOTIFICATIONS) && (!defined(_MSC_VER) || _MSC_VER > 1100)
    HERC_SCENE_GROUP(obj, span, flags, count, 0, acc, 1)
#endif
    while (count--) {
        span++;
        if (span->flags_00e & 0x8000) {
            title_19470((char *)xy, (int *)span);
            g_2df40->xy_008 = xy[0];
            *(unsigned long *)&g_2df40->r0 = 0xffffff;
            g_2df40->code = 0x68;
            g_2df40->next_000 = (unsigned long *)*ot;
            *ot = (unsigned long)g_2df40;
            g_2df40++;
        } else if (span->id_00c != 0) {
            if (flags & 0x200000) {
                if (flags & 0x400000) {
                    title_0c790();
                    acc += span->z_008;
                } else {
                    acc = span->z_008;
                }
                g_2dfa0->rot_070.vz = z - acc;
                title_194e0((char *)&g_2dfa0->w_0c, (int *)span, acc);
            } else {
                if (flags & 0x400000) {
                    title_0c790();
                }
                title_19470((char *)&g_2dfa0->w_0c, (int *)span);
            }
            id = span->id_00c;
            e = (unsigned short *)g_actor_resources[g_2dfa0->b_022].table_0c + (short)(id * 2);
            if (e[0] != 0) {
                g_2dfa0->w_034 = id;
                g_2dfa0->flags_054 = (obj->flags_054 & 0xffff0000) | span->flags_00e;
                if ((g_2dfa0->flags_054 & 0x600) == 0x600) {
                    g_2dfa0->pos_000.x = obj->pos_000.x + span->pos_000.x;
                    g_2dfa0->pos_000.y = span->pos_000.y + obj->pos_000.y;
                }
                g_2dfa0->w_046 = e[1];
#if defined(HERCULES_SCENE_NOTIFICATIONS) && (!defined(_MSC_VER) || _MSC_VER > 1100)
                HERC_SCENE_GROUP(obj, span, flags, count, id, acc, 2)
#endif
                title_02cc0(g_2dfa0);
                title_02dc0(g_2dfa0);
            }
        }
    }
#if defined(HERCULES_SCENE_NOTIFICATIONS) && (!defined(_MSC_VER) || _MSC_VER > 1100)
    HERC_SCENE_GROUP(obj, span, flags, count, 0, acc, 0)
#endif
}

void title_0c850(void *p);
int title_18a90(TitleObj *o);
void title_0c770(void *a, void *b, void *c);

typedef struct TitleCell {
    unsigned short mask_00;
    unsigned short w_02;
    unsigned short next_04[4];
} TitleCell;
typedef struct TitleVtx {
    short x;
    short y;
    short z;
    short pad;
} TitleVtx;
typedef struct TitlePrim {
    struct TitlePrim *next_000;
    unsigned long tex_004;
    unsigned long xy_008;
    union {
        unsigned long packed;
        struct { unsigned short uv; unsigned short clut; } words;
    } uv_00c;
    unsigned long xy_010;
    union {
        unsigned long packed;
        struct { unsigned short uv; unsigned short tpage; } words;
    } uv_014;
    unsigned long xy_018;
    union {
        unsigned long packed;
        struct { unsigned short uv; unsigned short pad; } words;
    } uv_01c;
    unsigned long xy_020;
    union {
        unsigned long packed;
        struct { unsigned short uv; unsigned short pad; } words;
    } uv_024;
} TitlePrim;

extern int g_260c0[8];
extern TitleCell g_render_cells[];
extern signed char g_264f8[];
extern int g_display_draw_flag;

void title_0c810(void *e);
void title_0c7e0(void *p);
unsigned long make_colour(TitleObj *p);
void title_0c760(void *p);
void title_0c7f0(void *p);
void title_0c7c0(void);
void title_0c820(TitlePrim *p);
void eng1_059f0(TitleObj *o, unsigned long *ot);

void title_17f50(unsigned char *stream, TitleObj *obj, unsigned char count)
{
    unsigned char code;
    unsigned short w;
    unsigned long flags;
    int b;
    unsigned int row;
    unsigned long *ot;
    unsigned short clut;
    TitleVtx v0;
    TitleVtx v1;
    TitleVtx v2;
    int a;
    int h;
    int t;
    int c;
    unsigned int dw;
    int u;
    int vv;
    int x;
    int x2;
    int y;
    int y2;
    unsigned int off;
    TitlePrim *p;

    title_0c7d0(g_260c0);
    title_0c7f0(g_2dfa0->trans_078);
    g_2dfa0->trans_078[1] += obj->w_028 * 2;
    title_0c7e0(g_2dfa0->trans_078);
    v0.z = 0;
    v1.z = 0;
    v2.z = 0;
    a = (signed char)*stream++;
    b = (signed char)*stream++;
    clut = ((obj->b_01e + 0xe0) << 6) | 0x30;
    flags = obj->flags_054;
    code = *stream++;
    w = obj->w_046;
    ot = &g_title_draw_buffer->ot[OT_SLOT(obj->w_10)];
    p = (TitlePrim *)g_2df40;
    do {
        row = w >> 4;
        t = g_264f8[w & 15];
        vv = ((t >> 1) + row * 2) << 4;
        u = ((t & 1) + (w >> 8) * 2) << 4;
        if (code & 0x80) {
            u += (code & 15) * 8;
            vv += (code >> 1) & 0x38;
        }
        c = (signed char)*stream;
        dw = (c & 15) * 8;
        h = (c >> 1) & ~7;
        stream++;
        p->uv_00c.words.uv = (unsigned char)u + (vv << 8);
        p->uv_014.words.uv = (unsigned char)(u + dw - 1) + (vv << 8);
        p->uv_01c.words.uv = (unsigned char)u + ((vv + h + 0xff) << 8);
        p->uv_024.words.uv = (unsigned char)(u + dw - 1) + ((vv + h + 0xff) << 8);
        if ((unsigned short)flags & 0x10) {
            x = -a - (signed char)*stream++ * 2;
            x2 = x - dw;
        } else {
            x = a + (signed char)*stream++ * 2;
            x2 = x + dw;
        }
        y = b + (signed char)*stream++ * 2;
        y2 = y + h;
        v0.x = x;
        v0.y = y2;
        v1.x = x2;
        v1.y = y;
        v2.x = x;
        v2.y = y;
        title_0c770(&v2, &v1, &v0);
        title_0c7c0();
        off = row * sizeof(TitleCell);
        /* Original30985 reads cache row+2 (72882), as the initializer writes. */
        p->uv_014.words.tpage = ((TitleCell *)((char *)g_render_cells + off))->w_02;
        p->tex_004 = 0x2e000000;
        title_0c820(p);
        v0.x = v1.x;
        title_0c760(&v0);
        title_0c7b0();
        p->next_000 = (TitlePrim *)*ot;
        *ot = (unsigned long)p;
        p->uv_00c.words.clut = clut;
        if (!((code = *stream++) & 0x80)) {
            w = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[w & 15]];
        }
        title_0c810(&p->xy_020);
        p++;
    } while (--count);
    g_2df40 = (TitleTile *)p;
}

void title_181e0(unsigned char *stream, TitleObj *obj, unsigned char count)
{
    unsigned char code;
    unsigned short w;
    unsigned long flags;
    unsigned long sel;
    unsigned long colour;
    int zoff;
    unsigned long blend;
    int b;
    unsigned int row;
    unsigned long *ot;
    unsigned short clut;
    TitleVtx v0;
    TitleVtx v1;
    TitleVtx v2;
    int a;
    int h;
    int t;
    int c;
    unsigned int dw;
    int u;
    int vv;
    int x;
    int x2;
    int y;
    int y2;
    unsigned int off;
    TitlePrim *p;

    flags = obj->flags_054;
    if (flags & 0x2000) {
        obj->w_10 = obj->w_03e;
    }
    ot = &g_title_draw_buffer->ot[OT_SLOT(obj->w_10)];
    sel = flags & 0x10000;
    if (sel) {
        eng1_058e0(obj, ot);
    }
    if (g_display_draw_flag != 0) {
        title_196f0(obj, 0);
        title_0c790();
    }
    colour = make_colour(obj);
    zoff = 0;
    if (flags & 0x40000) {
        zoff = obj->w_026;
    }
    v0.z = 0;
    v1.z = 0;
    v2.z = 0;
    a = (signed char)*stream++;
    b = (signed char)*stream++;
    blend = (flags & 3) << 5;
    code = *stream++;
    clut = ((obj->b_01e + 0xe0) << 6) | 0x30;
    w = obj->w_046;
    p = (TitlePrim *)g_2df40;
    do {
        row = w >> 4;
        t = g_264f8[w & 15];
        vv = ((t >> 1) + row * 2) << 4;
        u = ((t & 1) + (w >> 8) * 2) << 4;
        if (code & 0x80) {
            u += (code & 15) * 8;
            vv += (code >> 1) & 0x38;
        }
        c = (signed char)*stream;
        dw = (c & 15) * 8;
        h = (c >> 1) & ~7;
        stream++;
        p->uv_00c.words.uv = (unsigned char)u + (vv << 8);
        p->uv_014.words.uv = (unsigned char)(u + dw - 1) + (vv << 8);
        p->uv_01c.words.uv = (unsigned char)u + ((vv + h + 0xff) << 8);
        p->uv_024.words.uv = (unsigned char)(u + dw - 1) + ((vv + h + 0xff) << 8);
        if ((unsigned short)flags & 0x10) {
            x = -a - (signed char)*stream++ * 2;
            x2 = x - dw;
        } else {
            x = a + (signed char)*stream++ * 2;
            x2 = x + dw;
        }
        y = b + (signed char)*stream++ * 2 + zoff;
        y2 = y + h;
        v0.x = x;
        v0.y = y2;
        v1.x = x2;
        v1.y = y;
        v2.x = x;
        v2.y = y;
        title_0c770(&v2, &v1, &v0);
        title_0c7c0();
        off = row * sizeof(TitleCell);
        /* Original30C49 reads cache row+2 (72882), then ORs blend bits. */
        p->uv_014.words.tpage = ((TitleCell *)((char *)g_render_cells + off))->w_02 | blend;
        p->tex_004 = colour;
        title_0c820(p);
        v0.x = v1.x;
        title_0c760(&v0);
        title_0c7b0();
        p->next_000 = (TitlePrim *)*ot;
        *ot = (unsigned long)p;
        p->uv_00c.words.clut = clut;
        if (!((code = *stream++) & 0x80)) {
            w = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[w & 15]];
        }
        title_0c810(&p->xy_020);
        p++;
    } while (--count);
    g_2df40 = (TitleTile *)p;
    if (sel) {
        eng1_059f0(obj, ot);
    }
}

int title_184c0(TitleObj *o, TitleFrameBox *box, int pass)
{
    int flip;
    int x;
    int y;
    int w;
    short right, left, bottom, top;
    int scale;
    int sx;
    short r, l, b, tp;
    short tmp;

    x = (short)o->w_0c;
    y = (short)o->w_0e;
    flip = o->flags_054 & 0x10;
    if (flip) {
        x -= box->dx_04;
    } else {
        x += box->dx_04;
    }
    y += box->dy_05;
    w = box->ext_00;
    right = (signed char)w;
    left = (signed char)(w >> 8);
    w = box->ext_02;
    bottom = (signed char)w;
    top = (signed char)(w >> 8);
    scale = (o->w_03a * (g_camera_focal_70ce4 >> 1)) / o->w_10;
    sx = scale;
    if (pass == 1) {
        sx = scale * 2;
        y += (o->w_028 * scale) >> 8;
    }
    r = (short)((sx * right) >> 7);
    l = (short)((sx * left) >> 7);
    b = (short)((scale * bottom) >> 7);
    tp = (short)((scale * top) >> 7);
    if (flip) {
        tmp = -r;
        r = -l;
        l = tmp;
    }
    if (x + l < 0) {
        return 1;
    }
    if (y + tp < 0) {
        return 1;
    }
    if (x + r > 0x140) {
        return 1;
    }
    return y + b > 0xf0;
}

struct title_pos {
    short x;
    short y;
};
unsigned char *resource_metadata_pointer(int index, int key);
int profile_extent_31ec0(TitleObj *o, short *out, int mode);

int extent_producer_30e40(TitleObj *o, short *out, int mode)
{
    unsigned char *p;
    signed char n;
    short x0, y0, z0, dx, dy, dz;

    if (o->w_034 == 0) {
        return 0;
    }
    if (o->b_022 == 0) {
        return profile_extent_31ec0(o, out, mode);
    }
    if (o->w_034 > g_actor_resources[o->b_022].count_04) {
        return 0;
    }
    p = resource_metadata_pointer(o->b_022, o->w_034);
    if (p == 0) {
        return 0;
    }
    n = *++p;
    if (mode == 0) {
        if (n == 0) {
            return 0;
        }
    } else {
        if (mode > n) {
            return 0;
        }
        p += mode * 6 - 6;
    }
    p++;
    if (((short *)p)[0] == 0 && ((short *)p)[1] == 0 && ((short *)p)[2] == 0) {
        return 0;
    }
    x0 = (signed char)*p++;
    y0 = (signed char)*p++;
    z0 = (signed char)*p++ >> 1;
    dx = (signed char)*p++ - x0;
    dy = (signed char)*p++ - y0;
    dz = ((signed char)*p >> 1) - z0;
    if (o->flags_054 & 0x80) {
        if (o->w_03a != 0x100) {
            x0 = (x0 * o->w_03a) >> 8;
            dx = (dx * o->w_03a) >> 8;
            z0 = (z0 * o->w_03a) >> 8;
            dz = (dz * o->w_03a) >> 8;
        }
        if (o->w_03c != 0x100) {
            y0 = (y0 * o->w_03a) >> 8;
            dy = (dy * o->w_03a) >> 8;
        }
    } else if (o->w_03a != 0x100) {
        x0 = (x0 * o->w_03a) >> 8;
        y0 = (y0 * o->w_03a) >> 8;
        z0 = (z0 * o->w_03a) >> 8;
        dx = (dx * o->w_03a) >> 8;
        dy = (dy * o->w_03a) >> 8;
        dz = (dz * o->w_03a) >> 8;
    }
    out[0] = x0;
    out[1] = y0;
    out[2] = z0;
    out[3] = dx;
    out[4] = dy;
    out[5] = dz;
    return n;
}

int title_18600(TitleObj *o, struct title_pos *pos)
{
    unsigned char *p;
    int n;

    pos->y = 0;
    pos->x = 0;
    if (o->w_034 > g_actor_resources[o->b_022].count_04) {
        return 0;
    }
    p = resource_metadata_pointer(o->b_022, o->w_034);
    if (p == 0) {
        return 0;
    }
    n = (signed char)*++p;
    p += n * 6 + 5;
    pos->x = (signed char)p[0];
    pos->y = (signed char)p[1];
    if (o->flags_054 & 0x10) {
        pos->x = -pos->x;
    }
    return 1;
}

unsigned char *resource_metadata_pointer(int index, int key)
{
    TitleRecord *rec;
    int *entries;
    int value;

    if (key == 0) {
        return 0;
    }
    if (g_actor_resources[index].type_10 != 3) {
        if (title_04d80(index, key) == 0) {
            return 0;
        }
    }
    rec = &g_actor_resources[index];
    entries = (int *)(rec->table_0c + rec->count_04 * 4 + 8);
    value = entries[(short)key];
    if (value == 0) {
        return 0;
    }
    return (unsigned char *)entries + (value >> 8);
}

#ifdef HERCULES_ENGINE1
extern unsigned char g_frame_setup_result_734ec;
void title_03050(unsigned char *stream, TitleObj *p, unsigned char count);

void eng1_310e0(unsigned char *stream, TitleObj *p, unsigned char count)
{
    unsigned int flags;
    int a;
    int pal;

    flags = p->flags_054;
    if (flags & 0x100) {
        a = p->w_04a;
        pal = p->b_01e;
        p->w_04a = 0x80 - (0x80 - a) * (0x80 - a) / 128;
        p->flags_054 = (flags & ~2) | 1;
        title_03050(stream, p, count);
        p->w_04a = a * a / 128;
        p->b_01e = g_frame_setup_result_734ec;
        p->flags_054 = (flags & ~1) | 2;
        title_03050(stream, p, count);
        p->b_01e = pal;
        p->w_04a = a;
        p->flags_054 = flags;
    } else {
        title_03050(stream, p, count);
    }
}

extern unsigned long g_mesh_colors_6f4e8[8][64];
extern int *g_header_pointer_70d50;
extern int g_frame_global_70cfc;
extern unsigned long g_frame_global_70cf4;

unsigned long make_colour(TitleObj *p)
{
    unsigned long flags;
    unsigned int w;
    unsigned long c;
    int v;
    short fx, fy;
    short lo, hi;
    int t0, t1;
    int base;
    unsigned int n;
    unsigned int r, g, b;

    flags = p->flags_054;
    if (flags & 0x600) {
        w = p->w_02c;
        if (w & 8) {
            c = g_mesh_colors_6f4e8[w & 7][(w >> 6) & 0xff];
        } else {
            v = g_header_pointer_70d50[w >> 4];
            if ((flags & 0x600) == 0x600) {
                fx = (p->pos_000.x >> 16) & 0x3f;
                fy = 0x3f - ((p->pos_000.y >> 16) & 0x3f);
                lo = (unsigned char)(v >> 8);
                hi = (unsigned char)(v >> 24);
                t0 = (((unsigned char)v - lo) * fx >> 6) + lo;
                t1 = (((unsigned char)(v >> 16) - hi) * fx >> 6) + hi;
                v = (((t1 - t0) * fy) >> 6) + t0;
            }
            base = g_frame_global_70cfc & 0xff;
            v = (((v - base) * p->b_024) >> 10) + base;
            if (v < 0) {
                v = 0;
            } else if (v > 0x3f) {
                v = 0x3f;
            }
            c = g_mesh_colors_6f4e8[w & 7][v];
        }
    } else {
        c = g_frame_global_70cf4;
    }
    n = p->w_04a;
    if (n != 0x80) {
        r = (unsigned char)((unsigned char)(c >> 16) * n >> 7);
        g = (unsigned char)((unsigned char)(c >> 8) * n >> 7);
        b = (unsigned char)((unsigned char)c * n >> 7);
        c = (((r << 8) + g) << 8) + b;
    }
    c |= 0x2c000000;
    if (flags & 4) {
        c |= 0x2000000;
    }
    return c;
}
#else
typedef struct Eng3Layer {            /* 16-byte track layer header; the signed shorts are self-relative offsets */
    unsigned char MapLink;
    unsigned char XposLink;  /* 2285f..22892: cell index within the linked layer. */
    unsigned char extent;
    unsigned char depth;
    unsigned short rotation;
    short entries;
    short neighbours;
    short shape;
    unsigned short placement_count;
    short placements;  /* 1c074 count, 1c0b8 signed displacement from this word. */
} Eng3Layer;

extern Eng3Layer *g_eng3_layers_40674;
extern unsigned long *g_eng3_lanes_40684[];
extern short g_eng3_lane_rows_40704[];
extern short g_eng3_lane_columns_40744[];
extern unsigned short (*g_eng3_cell_flags_4067c)[2];  /* special, light (1b564, 23ba3) */
extern int *g_eng3_shades_40678;
extern int g_eng3_ambient_40634;
extern long g_colour_now;
extern unsigned long g_eng3_colors_41460[512];

unsigned long make_colour(TitleObj *p)
{
    unsigned long flags;
    int mode;
    int x, z;
    int col, row;
    unsigned char *q;
    int count;
    int lane;
    unsigned long *e;
    int k;
    int w;
    long c;
    int v;
    short fz;
    int fx;
    short lo, hi;
    int t0, t1;
    int base;
    int n;

    k = 0;
    flags = p->flags_054;
    mode = flags & 0x600;
    if (mode) {
        x = (short)(p->pos_000.x >> 16) - 0x40;
        z = (short)(p->z_008 >> 16) + 0x300;
        q = (unsigned char *)&g_eng3_layers_40674[p->w_038].entries;
        q += *(short *)q;
        row = z >> 7;
        col = x >> 7;
        count = *q++;
        if (count != 0) {
            lane = *q;
            e = &g_eng3_lanes_40684[lane][(g_eng3_lane_rows_40704[lane] - col - 1) * g_eng3_lane_columns_40744[lane] + row];
            k = (*e >> 11) & 0x1fff;
        }
        v = g_eng3_cell_flags_4067c[k][1];
        w = v;
        if (v & 8) {
            v >>= 4;
        } else {
            v = g_eng3_shades_40678[v >> 4];
            if (mode == 0x600) {
                fz = z & 0x7f;
                fx = x & 0x7f;
                lo = (unsigned char)(v >> 8);
                hi = (unsigned char)(v >> 24);
                t0 = ((((v & 0xff) - lo) * fz) >> 7) + lo;
                t1 = ((((unsigned char)(v >> 16) - hi) * fz) >> 7) + hi;
                v = (((t1 - t0) * fx) >> 7) + t0;
            }
        }
        base = g_eng3_ambient_40634 & 0xff;
        v = ((((v - base) * p->b_024) >> 8) + base) >> 2;
        if (v < 0) {
            v = 0;
        } else if (v > 0x3f) {
            v = 0x3f;
        }
        c = g_eng3_colors_41460[(w & 7) * 64 + v];
    } else {
        c = g_colour_now;
    }
    n = p->w_04a;
    if (n != 0x80) {
        c = (((unsigned char)((unsigned char)(c >> 16) * n >> 7) << 8 | (unsigned char)((unsigned char)(c >> 8) * n >> 7)) << 8) |
            (unsigned char)((c & 0xff) * n >> 7);
    }
    if (flags & 4) {
        return c | 0x2e000000;
    }
    return c | 0x2c000000;
}
#endif

typedef struct TitlePair8 {
    unsigned int a_00;
    unsigned int b_04;
} TitlePair8;

extern TitlePair8 g_2b720[];
extern TitlePair8 *g_render_pair_cursor;

void title_18b20(TitleObj *o);
void title_19680(TitleObj *o);

void title_189e0(TitleObj *arg)
{
    TitleObj *cur;
    TitleObj *first;
    TitleObj *o;
    unsigned int *list;
    unsigned int count;
    unsigned int k;

    first = arg;
    if (arg != (TitleObj *)-1) {
        do {
            title_19680(arg);
            if (arg->flags_054 & 0x20000000) {
                list = arg->list_120;
                count = *list;
                list++;
                if (count-- != 0) {
                    k = count + 1;
                    do {
                        title_19680((TitleObj *)*list++);
                    } while (--k);
                }
            }
            arg = arg->next_068;
        } while (arg != (TitleObj *)-1);
    }
    o = first;
    g_render_pair_cursor = g_2b720;
    if (first != (TitleObj *)-1) {
        do {
            if (o->flags_054 & 0x20000000) {
                title_18b20(o);
            } else {
                o->flags_01f |= 8;
                if (o->flags_01f) {
                    o->byte_020 = (unsigned char)(g_render_pair_cursor - g_2b720);
                    title_18a90(o);
                }
            }
            o = o->next_068;
        } while (o != (TitleObj *)-1);
    }
}

typedef struct TitleShape {
    unsigned char unknown_000[0x0c];
    short unknown_00c;
    short unknown_00e;
    short unknown_010;
    unsigned char unknown_012[0x28 - 0x12];
    short unknown_028;
    unsigned char unknown_02a[0x3a - 0x2a];
    unsigned short unknown_03a;
    unsigned short unknown_03c;
    unsigned char unknown_03e[0x54 - 0x3e];
    unsigned long unknown_054;
} TitleShape;

extern void *g_260f0[8];         /* handler table */
#ifdef HERCULES_ENGINE3
extern signed char g_eng3_shape_count_40788;  /* g_eng3_map_40650.shape_count_188 */
#define SHAPE_COUNT g_eng3_shape_count_40788
#else
extern signed char g_header_byte_70ecd;
#define SHAPE_COUNT g_header_byte_70ecd
#endif
extern char *g_header_pointer_70d2c;

int title_18bf0(TitleObj *o, unsigned char *q, unsigned long c);
int title_19570(TitleShape *obj, int k);

int title_18a90(TitleObj *o)
{
    unsigned char *q;
    int idx;

    if ((unsigned int)(o->w_10 - 1) > FAR_DEPTH) {
        return 0;
    }
    if ((unsigned int)o->w_034 > (unsigned int)SHAPE_COUNT) {
        return 0;
    }
    o->b_022 = 0;
    idx = o->w_034;
    q = (unsigned char *)(g_header_pointer_70d2c + *(int *)(g_header_pointer_70d2c + idx * 4));
    q += idx * 4;
    if (o->w_0c > 0x140 || o->w_0e > 0xf0) {
        if (title_19570((TitleShape *)o, q[3]) != 0) {
            return 0;
        }
    }
    title_196f0(o, o->rot_070.pad);
    title_18bf0(o, q, make_colour(o));
    return 0;
}

void title_18b20(TitleObj *o)
{
    unsigned char *q;
    unsigned int *list;
    unsigned int count;
    unsigned long c;
    TitleObj *p;
    int idx;
    int n;

    title_196f0(o, o->rot_070.pad);
    title_0c7e0(o->trans_078);
    if (o->w_034 == 0) {
        return;
    }
    idx = o->w_034;
    q = (unsigned char *)(g_header_pointer_70d2c + *(int *)(g_header_pointer_70d2c + idx * 4));
    q += idx * 4 + 2;
    q += *q * 8 + 8;
    n = *(short *)q;
    q += 2;
    ((void (*)(TitleObj *, int *, int))g_260f0[o->byte_023])(o, (int *)q, n);
    list = o->list_120;
    count = *list;
    list++;
    c = make_colour(o);
    while (count--) {
        p = (TitleObj *)*list++;
        idx = p->w_034;
        q = (unsigned char *)(g_header_pointer_70d2c + *(int *)(g_header_pointer_70d2c + idx * 4));
        q += idx * 4;
        title_196f0(p, p->rot_070.pad);
        title_18bf0(p, q, c);
    }
}

typedef void (*TitleHandler)(TitleObj *o, unsigned char *p, int n);

#ifdef HERCULES_ENGINE3
#include "../eng3/map_hud_storage.h"
extern Eng3Map g_eng3_map_40650;
#define SHAPE_TABLE g_eng3_map_40650.table_50
extern unsigned char *g_eng3_uvs_40658;       /* g_eng3_map_40650.uvs_58 */
#define SHAPE_UVS g_eng3_uvs_40658
#else
extern unsigned int *g_header_pointer_70d28;
#define SHAPE_TABLE g_header_pointer_70d28
extern unsigned char *g_header_pointer_70d30;
#define SHAPE_UVS g_header_pointer_70d30
#endif
extern int g_2acf4;
extern int *g_2bb28;

void title_193e0(TitleObj *o, int k);
void title_0c740(unsigned long a, unsigned long b, unsigned long c);
void title_0c7a0(void);
void title_0c800(int *p);
void title_0c830(TitlePrim *p);

int title_18bf0(TitleObj *o, unsigned char *q, unsigned long c)
{
    short more;
    int lvl;
    int dbl;
    unsigned int u0;
    TitleVertex *v0;
    TitleVertex *v1;
    TitleVertex *v2;
    TitleVertex *v3;
    unsigned int u1;
    unsigned int u2;
    unsigned int *t;
    unsigned long xy1;
    unsigned short m;
    unsigned short h;
    unsigned short n;
    int k;
    unsigned int w;
    TitlePrim **ot;
    unsigned long col;
    int x;
    int clip;
    TitlePrim *prim;
    unsigned long xy3;
    int z;
    size_t rec;
    unsigned char *uvt;
    unsigned int uv;
    char *vtx;
    TitleVertex *d;
    unsigned short i;
    int cnt;

    g_2bb28 = 0;
    ot = (TitlePrim **)&g_title_draw_buffer->ot[OT_SLOT(0)];
    lvl = o->w_10 >> 5;
    if (lvl < 1) {
        lvl = 1;
    } else if (lvl > 0x1d) {
        lvl = 0x1d;
    }
    rec = (size_t)(SHAPE_TABLE + *(short *)q);
    q += 2;
    k = *q;
    q += 2;
    col = (lvl << 22) + 0x78300000;
    x = *(int *)q;
    q += k * 8 + 6;
    if (x != 0) {
        title_193e0(o, x);
    } else {
        title_0c7e0(o->trans_078);
    }
    uvt = SHAPE_UVS;
    o->flags_01f |= 2;
    h = o->byte_023;
    dbl = o->flags_054 & 0x40;
    vtx = (char *)g_engine_interface.data_010 + SCRATCH_VERTICES;
    prim = (TitlePrim *)g_2df40;
    if (g_engine_interface.context_004->unknown_040 != 0) {
        return 1;
    }
    do {
        cnt = *(short *)q;
        q += 2;
        ((TitleHandler)g_260f0[h])(o, q, cnt);
        n = ((short *)rec)[0];
        more = ((short *)rec)[1];
        /* Four-byte header, eight-byte pairs. Keep the preincrement bias in bytes. */
        rec -= 4;
        do {
            rec += sizeof(TitlePair8);
            w = ((TitlePair8 *)rec)->a_00;
            v0 = (TitleVertex *)(vtx + (w & 0x3f) * 8);
            w >>= 3;
            v1 = (TitleVertex *)(vtx + (w & 0x1f8));
            w >>= 6;
            v2 = (TitleVertex *)(vtx + (w & 0x1f8));
            w >>= 6;
            v3 = (TitleVertex *)(vtx + (w & 0x1f8));
            w >>= 9;
            if (w & 8) {
                if (w & 1) {
                    prim->xy_008 = v0->xy;
                    prim->xy_010 = v1->xy;
                    prim->xy_018 = v3->xy;
                    goto emit;
                }
                if ((w & 4) && g_2acf4 == 0) {
                    goto next;
                }
            }
            title_0c740(v0->xy, v1->xy, v3->xy);
            title_0c7a0();
            title_0c800(&clip);
            if (clip FACES_AWAY 0) {
                if (!(w & 0x40)) {
                    goto next;
                }
                xy1 = v1->xy;
                xy3 = v3->xy;
                title_0c740(xy1, v2->xy, xy3);
                title_0c7a0();
                prim->xy_008 = v0->xy;
                prim->xy_010 = xy1;
                prim->xy_018 = xy3;
                title_0c800(&clip);
                if (clip FACES_AWAY 0) {
                    goto next;
                }
            } else {
                title_0c830(prim);
            }
        emit:
            prim->xy_020 = v2->xy;
            if (dbl) {
                z = (v0->z + v1->z + v2->z + v3->z) >> 4;
            } else {
                z = (v0->z + v2->z) >> 3;
            }
            if ((unsigned int)z > OT_LAST) {
                z = OT_LAST;
            }
            prim->next_000 = ot[-z];
            ot[-z] = prim;
            prim->tex_004 = c;
            uv = ((TitlePair8 *)rec)->b_04;
            if (uv & 0xff000000) {
                uv = (unsigned short)uv;
                uv |= 0xff00;
                prim->uv_00c.packed = uv | col;
                prim->uv_014.packed = uv | 0x9c0000;
                prim->uv_01c.words.uv = (unsigned short)uv;
                prim->uv_024.words.uv = (unsigned short)uv;
            } else {
                t = (unsigned int *)(uvt + uv);
                u0 = t[0];
                u1 = t[1];
                u2 = t[2];
                prim->uv_00c.packed = col | u0;
                prim->uv_01c.words.uv = (unsigned short)u2;
                prim->uv_014.packed = u1;
                prim->uv_024.words.uv = (unsigned short)(u2 >> 16);
            }
            prim++;
        next:
            ;
        } while (--n);
        if (more == 0) {
            break;
        }
        rec += sizeof(TitlePair8);
        q += cnt * 4 + 2;
        m = (unsigned short)more >> 8;
        for (i = 0; i != m; i++) {
            d = (TitleVertex *)(vtx + (*(unsigned char *)rec & 0x3f) * 8);
            g_render_pair_cursor->a_00 = d->xy;
            g_render_pair_cursor->b_04 = d->z;
            g_render_pair_cursor++;
            rec++;
        }
        rec = (rec + 3) & ~(size_t)3;
    } while ((char)more != 0);
    g_2df40 = (TitleTile *)prim;
    return 1;
}

void title_0c840(void *b);

void title_18f80(int a1, int *vals, int count)
{
    int pair[2];
    unsigned char *dst;
    int v;

    dst = (unsigned char *)g_engine_interface.data_010 + SCRATCH_VERTICES - 8;
    v = *vals;
    vals++;
    pair[0] = v >> 8;
    pair[1] = (signed char)v;
    title_0c760(pair);
    title_0c7b0();
    v = *vals;
    vals++;
    pair[0] = v >> 8;
    pair[1] = (signed char)v;
    dst += 8;
    if (--count == 0) {
        goto tail;
    }
    do {
        title_0c810(dst);
        title_0c840(dst + 4);
        title_0c760(pair);
        title_0c7b0();
        v = *vals;
        vals++;
        pair[0] = v >> 8;
        pair[1] = (signed char)v;
        dst += 8;
    } while (--count);
tail:
    title_0c810(dst);
    dst += 4;
    title_0c840(dst);
}

void title_19040(TitleStream *s, int *vals, int n)
{
    TitlePair8 *dst = (TitlePair8 *)((char *)g_engine_interface.data_010 + SCRATCH_VERTICES);
    unsigned char *p = s->stream_05c;
    int pair[2];
    TitlePair8 *d0;
    TitlePair8 *d1;
    int v;
    n = *p++;
    do {
        d0 = dst + p[0];
        v = vals[p[0]];
        pair[0] = v >> 8;
        pair[1] = (signed char)v;
        title_0c760(pair);
        title_0c7b0();
        d1 = dst + p[1];
        d1->a_00 = d0->a_00;
        p += 2;
        d1->b_04 = d0->b_04;
        title_0c810(d0);
        title_0c840(&d0->b_04);
    } while (--n);
}

void title_190d0(TitleStream *s)
{
    TitlePair8 *dst = (TitlePair8 *)((char *)g_engine_interface.data_010 + SCRATCH_VERTICES);
    unsigned char *p = s->stream_05c;
    unsigned int n = *p++;
    do {
        unsigned int di = p[0];
        unsigned int src = p[1];
        TitlePair8 *d = dst + di;
        TitlePair8 *e = (TitlePair8 *)g_2b720 + src;
        p += 2;
        d->a_00 = e->a_00;
        d->b_04 = e->b_04;
    } while (--n);
}

void title_19120(TitleObj *o, int *vals, int count)
{
    int t;
    unsigned char *q;
    char *dst;
    char *dst4;
    int a, b, mid, hi;
    int pair[2];
    int *src;

    t = o->dword_04c;
    if (t == 0) {
        title_18f80((int)o, vals, count);
        return;
    }
    if (g_2bb28 != 0) {
        src = g_2bb28;
    } else {
        q = (unsigned char *)(g_header_pointer_70d2c + *(int *)(g_header_pointer_70d2c + o->w_036 * 4));
        q += o->w_036 * 4 + 2;
        src = (int *)(q + *q * 8 + 0xa);
    }
    dst = (char *)g_engine_interface.data_010 + SCRATCH_VERTICES - 8;
    dst4 = dst + 4;
    do {
        a = *vals++;
        b = *src++;
        mid = (a << 8) >> 16;
        title_0c810(dst);
        title_0c840(dst4);
        dst4 += 8;
        hi = (((b >> 24) - (a >> 24)) * t >> 8) + (a >> 24);
        pair[0] = ((((b << 8) >> 16) - mid) * t >> 8) + mid + (hi << 16);
        dst += 8;
        pair[1] = (((signed char)b - (signed char)a) * t >> 8) + (signed char)a;
        title_0c760(pair);
        title_0c7b0();
    } while (--count);
    title_0c810(dst);
    title_0c840(dst + 4);
    g_2bb28 = src + 1;
}

void title_19270(TitleObj *o, int *vals, int count)
{
    int *src;
    unsigned char *s;
    unsigned char *q;
    int t;
    int i;
    int n;
    int c;
    int a, b, mid, hi;
    int *dst;
    int *dst4;
    int pair[2];

    if (g_2bb28 != 0) {
        src = g_2bb28;
    } else {
        q = (unsigned char *)(g_header_pointer_70d2c + *(int *)(g_header_pointer_70d2c + o->w_036 * 4));
        q += o->w_036 * 4 + 2;
        src = (int *)(q + *q * 8 + 0xa);
    }
    dst = (int *)((char *)g_engine_interface.data_010 + SCRATCH_VERTICES);
    t = o->dword_04c;
    s = o->stream_05c + 1;
    n = *s;
    i = 0;
    dst4 = dst + 1;
    do {
        if (i == n) {
            vals++;
            c = s[1];
            s += 2;
            *dst = g_2b720[c].a_00;
            *dst4 = g_2b720[c].b_04;
            n = *s;
            src++;
        } else {
            a = *vals++;
            b = *src++;
            hi = a >> 24;
            hi += ((b >> 24) - hi) * t >> 8;
            mid = (a << 8) >> 16;
            pair[0] = ((((b << 8) >> 16) - mid) * t >> 8) + mid + (hi << 16);
            mid = (signed char)a;
            pair[1] = (((signed char)b - mid) * t >> 8) + mid;
            title_0c760(pair);
            title_0c7b0();
            title_0c810(dst);
            title_0c840(dst4);
        }
        dst += 2;
        dst4 += 2;
        i++;
    } while (i != count);
    g_2bb28 = src + 1;
}

void title_193e0(TitleObj *o, int k)
{
    int v[4];
    int ox = (signed char)k;
    int oy = (short)(k >> 8);
    int oz = k >> 24;

    v[0] = (ox * o->w_03a) >> 7;
    if (o->flags_054 & 0x80) {
        v[1] = (o->w_03c * oy) >> 7;
        v[2] = (o->w_03e * oz) >> 7;
    } else {
        v[1] = (oy * o->w_03a) >> 7;
        v[2] = (oz * o->w_03a) >> 7;
    }
    v[0] += o->trans_078[0];
    v[1] += o->trans_078[1];
    v[2] += o->trans_078[2];
    title_0c7e0(v);
}

int title_19470(char *obj, int *vec)
{
    short v[3];

    v[0] = (short)(vec[0] >> 16);
    v[1] = (short)(vec[1] >> 16);
    v[2] = (short)(vec[2] >> 16);
    title_0c760(v);
    title_0c7b0();
    title_0c810(obj);
    obj += 4;
    title_0c850(obj);
    return *(short *)obj > 0x40;
}

int title_194e0(char *obj, int *vec, int k)
{
    short v[3];

    v[0] = (short)((((short *)g_engine_interface.data_014)[(k * 4 - 0x400) & 0xfff] * (short)(vec[0] >> 16)) >> 12);
    v[1] = (short)((((short *)g_engine_interface.data_014)[(k & 0x3ff) * 4] * (short)(vec[0] >> 16)) >> 12);
    v[2] = 0;
    title_0c760(v);
    title_0c7b0();
    title_0c810(obj);
    obj += 4;
    title_0c850(obj);
    return *(short *)obj > 0x40;
}

int profile_extent_31ec0(TitleObj *o, short *out, int mode)
{
    unsigned char *q;
    unsigned int count;
    int base;
    int v;
    int sy, sz, sx;
    int x, y, z;
    unsigned int w, h, d;

    q = (unsigned char *)(g_header_pointer_70d2c + *(int *)(g_header_pointer_70d2c + o->w_034 * 4));
    q += o->w_034 * 4 + 2;
    count = *q;
    q += 2;
    base = *(int *)q;
    q += 4;
    if (mode == 0) {
        if (count == 0) {
            return 0;
        }
    } else {
        if (mode > (int)count) {
            return 0;
        }
        q += mode * 8 - 8;
    }
    v = *(int *)q;
    q += 4;
    z = (signed char)v;
    x = (short)(v >> 8);
    y = (signed char)(v >> 24);
    if (base != 0) {
        x += (signed char)base;
        y += (short)(base >> 8);
        z += base >> 24;
    }
    v = *(int *)q;
    d = (unsigned char)v;
    w = (unsigned short)(v >> 8);
    h = (unsigned char)(v >> 24);
    sx = o->w_03a;
    if (o->flags_054 & 0x80) {
        sy = o->w_03c;
        sz = o->w_03e;
        if ((sx | sy | sz) != 0x100) {
            x = x * sx >> 8;
            w = w * sx >> 8;
            y = y * sy >> 8;
            h = h * sy >> 8;
            z = z * sz >> 8;
            d = d * sz >> 8;
        }
    } else if (sx != 0x100) {
        x = x * sx >> 8;
        y = y * sx >> 8;
        z = z * sx >> 8;
        w = w * sx >> 8;
        h = h * sx >> 8;
        d = d * sx >> 8;
    }
    out[0] = x;
    out[1] = y;
    out[2] = z;
    out[3] = w;
    out[4] = h;
    out[5] = d;
    return count;
}

int title_19570(TitleShape *obj, int k)
{
    int h = g_camera_focal_70ce4 >> 1;
    int q1 = (obj->unknown_03a * h) / obj->unknown_010;
    int q = q1;
    int m1, m, b;

    if (obj->unknown_054 & 0x80) {
        q = (obj->unknown_03c * h) / obj->unknown_010;
    }
    m1 = (q1 * k) >> 8;
    m = (q * k) >> 8;
    if ((unsigned int)(obj->unknown_00c + m1) > (unsigned int)(m1 * 2 + 0x140)) {
        return 1;
    }
    b = obj->unknown_00e + m;
    return (unsigned int)(m * 2 + 0xf0) < (unsigned int)b;
}

/* ---- camera transforms ---- */

#ifdef HERCULES_ENGINE1
int title_196c0(TitleObj *o);

int title_195f0(TitleObj *o)
{
    int r;

    r = title_196c0(o);
    o->rot_070.pad = (short)r;
    title_0c810(&o->w_0c);
    title_0c7f0(o->trans_078);
    o->w_10 = (short)(o->trans_078[2] / 4);
    if ((unsigned int)(o->w_10 - 1) > 0x47f) {
        return -1;
    }
    return r;
}

extern unsigned char g_mode_table_value_70d00;
extern int g_frame_state_70c48;
extern int g_camera_z_base_70d1c;
extern long g_render_transform_70c60[8];
extern short *g_sine_table_70f34;
extern TitleMatrix g_5ce70;
void dispatch_engine_2c710(TitleMatrix *m);

void title_19680(TitleObj *o)
{
    short v[3];
    int t[3];
    unsigned int flags;
    int dz;
    int a;
    int r;
    unsigned short c;
    int s0, s1;
    int x, z;
    int b;

    if (g_mode_table_value_70d00 != 0 && g_frame_state_70c48 != 0) {
        flags = o->flags_054;
        dz = (short)(o->z_008 >> 16) - g_camera_z_base_70d1c;
        if (!(flags & 0x2000000)) {
            dz -= 0x28c;
        }
        a = 0x40 - (short)(o->pos_000.x >> 16) - g_render_transform_70c60[4];
        b = a - 0x400;
        r = a * 2;
        v[0] = (short)((g_sine_table_70f34[-b & 0xfff] * dz) >> 12);
        v[2] = (short)((g_sine_table_70f34[(-b - 0x400) & 0xfff] * dz) >> 12);
        v[1] = (short)((o->pos_000.y >> 16) - g_render_transform_70c60[1]);
        title_0c760(v);
        if (flags & 0x1000) {
            x = o->w_014;
            z = o->w_018;
            c = g_render_transform_70c60[4];
            s0 = g_sine_table_70f34[(c - 0x400) & 0xfff];
            s1 = g_sine_table_70f34[c & 0xfff];
            int rz = (z * s1 + x * s0) >> 12;
            x = (x * s1 - z * s0) >> 12;
            t[0] = x + g_5ce70.t[0];
            t[1] = o->w_016 + g_5ce70.t[1];
            t[2] = rz + g_5ce70.t[2];
            title_0c7e0(t);
        } else {
            dispatch_engine_2c710(&g_5ce70);
        }
        title_0c7b0();
    } else {
        r = title_196c0(o);
        if (r == -1) {
            o->flags_01f |= 8;
            return;
        }
    }
    o->rot_070.pad = (short)r;
    title_0c810(&o->w_0c);
    title_0c7f0(o->trans_078);
    o->w_10 = (short)(o->trans_078[2] / 4);
}

typedef struct TrackRef {         /* 4-byte cell reference (g_header_pointer_70d54) */
    unsigned short ref_000;
    unsigned short unknown_002;
} TrackRef;
typedef struct TrackCell {        /* 16-byte track cell (g_header_pointer_70d58) */
    long x;
    long z;
    unsigned long angle_008;
    unsigned short ref_00c;
    unsigned short row_00e;
} TrackCell;

extern long g_camera_z_70ca8;
extern char g_group_count_70ece;
extern short g_rebuilt_row_offsets_70e0c[32];
extern short g_element_width_70d14;
extern long *g_rebuilt_row_pointers_70dcc[16];
extern TrackRef *g_header_pointer_70d54;
extern TrackCell *g_header_pointer_70d58;
extern TrackCell *g_frame_state_70c4c;
extern TitleMatrix g_5ce90;
extern long g_mesh_scale_5ceb0[3];
void title_0ca60(TitleMatrix *m, long *s);

/* Native 32300..32806. Measured against the original instructions (lane f_gen1, 2026-12-25):
 *  - the order of the local declarations and of the six set-up stores in each inner block is a VC5 tie-break
 *    (operand order and register choice follow the symbol order in this C++ unit), found by search; it carries no logic;
 *  - the table reads are written in place: a value that contains a memory read is not moved past a store, which is what
 *    keeps z (block 0) and y (other blocks) in a register and lets the height sum accumulate in d;
 *  - h is the full difference and is narrowed at each use; d and m are reused for the later values, as the PS1 build
 *    (ENGINE1 8003ab4c) keeps them in one register each;
 *  - `base <<= 6` before the first vertex word gives the original shift order; base is not read afterwards. */
int title_196c0(TitleObj *o)
{
    short *v;
    int rows;
    TrackCell *cell;
    int key;
    int s;
    int curve;
    TrackCell *pc;
    int row;
    int c;
    int dz;
    int z;
    int dx;
    int m;
    int h;
    int d;
    int layer;
    int x;
    int y;
    int column;
    int a;
    int base;
    int yaw;
    int width;

    z = (short)(o->z_008 >> 16);
    d = z - g_camera_z_70ca8;
    if (d < 0x20) {
        return -1;
    }
    h = z - g_camera_z_base_70d1c;
    layer = (z + 0x40) >> 7;
    if (layer < 0) {
        layer = 0;
    } else if (layer > g_group_count_70ece - 1) {
        layer = g_group_count_70ece - 1;
    }
    column = (short)(o->pos_000.y >> 16) >> 6;
    rows = g_rebuilt_row_offsets_70e0c[layer];
    row = ((short)(o->pos_000.x >> 16) >> 6) - g_rebuilt_row_offsets_70e0c[layer + 16];
    width = g_element_width_70d14;
    if ((unsigned int)row > (unsigned int)(rows - 1)) {
        row = rows - 1;
    }
    if ((unsigned int)column > (unsigned int)(width - 1)) {
        column = width - 1;
    }
    key = (g_rebuilt_row_pointers_70dcc[layer][width * row + column] >> 11) & 0x1fff;
    cell = &g_header_pointer_70d58[g_header_pointer_70d54[key].ref_000];
    pc = &g_header_pointer_70d58[cell->ref_00c];
    o->w_02c = key >> 16;
    base = cell->row_00e & 0x3fff;
    curve = cell->row_00e >> 14;
    yaw = g_render_transform_70c60[4];
    if (curve == 0) {
        a = -((pc->angle_008 & 0xfff) + yaw);
        if (g_frame_state_70c4c != pc) {
            short angles[3];
            g_frame_state_70c4c = pc;
            dx = (pc->x - g_render_transform_70c60[0]) >> 6;
            dz = (pc->z - g_render_transform_70c60[2]) >> 6;
            z = (dz * g_sine_table_70f34[yaw & 0xfff] + dx * g_sine_table_70f34[(yaw - 0x400) & 0xfff]) >> 18;
            x = dx * g_sine_table_70f34[yaw & 0xfff] - dz * g_sine_table_70f34[(yaw - 0x400) & 0xfff];
            g_5ce90.t[0] = (x >> 18) << 1;
            g_5ce90.t[2] = (d - (short)h + z) * 2;
            angles[0] = (short)g_render_transform_70c60[3];
            g_5ce90.t[1] = 0;
            angles[2] = 0;
            angles[1] = (short)a;
            title_0ca40(angles, &g_5ce90);
            title_0ca60(&g_5ce90, g_mesh_scale_5ceb0);
        }
        title_0c7d0(&g_5ce90);
        dispatch_engine_2c710(&g_5ce90);
        v = (short *)g_engine_interface.data_010;
        base <<= 6;
        v[0] = (short)((o->pos_000.x >> 16) - base);
        v[1] = (short)((o->pos_000.y >> 16) - g_render_transform_70c60[1]);
        v[2] = (short)h;
        title_0c760(v);
        title_0c7b0();
        return a * 2;
    }
    a = (pc->angle_008 >> 24) + yaw;
    if (g_frame_state_70c48 != (int)pc) {
        short angles[3];
        g_frame_state_70c48 = (int)pc;
        dx = (pc->x - g_render_transform_70c60[0]) >> 6;
        dz = (pc->z - g_render_transform_70c60[2]) >> 6;
        x = (dx * g_sine_table_70f34[yaw & 0xfff] - dz * g_sine_table_70f34[(yaw - 0x400) & 0xfff]) >> 6;
        y = (dz * g_sine_table_70f34[yaw & 0xfff] + dx * g_sine_table_70f34[(yaw - 0x400) & 0xfff]) >> 6;
        if (curve == 1) {
            m = a + 0x400;
        } else {
            m = a - 0x400;
        }
        y = ((y + g_sine_table_70f34[(m - 0x400) & 0xfff] * 0x28c) >> 12) << 1;
        g_5ce70.t[0] = ((x + g_sine_table_70f34[m & 0xfff] * 0x28c) >> 12) << 1;
        g_5ce70.t[1] = 0;
        angles[2] = 0;
        g_5ce70.t[2] = y + (d - (short)h) * 2;
        angles[0] = (short)g_render_transform_70c60[3];
        angles[1] = 0;
        title_0ca40(angles, &g_5ce70);
        title_0ca60(&g_5ce70, g_mesh_scale_5ceb0);
    }
    title_0c7d0(&g_5ce70);
    if (curve == 1) {
        a = (base << 6) - (short)(o->pos_000.x >> 16) - a;
        m = a - 0x400;
        d = (short)h - 0x28c;
    } else {
        a = (short)(o->pos_000.x >> 16) - (base << 6) - a;
        m = a + 0x400;
        d = (short)h + 0x28c;
    }
    if (o->flags_054 & 0x1000) {
        int t[3];
        x = o->w_014;
        z = o->w_018;
        c = g_sine_table_70f34[(yaw - 0x400) & 0xfff];
        s = g_sine_table_70f34[yaw & 0xfff];
        dz = (z * s + x * c) >> 12;
        x = (x * s - z * c) >> 12;
        t[0] = x + g_5ce70.t[0];
        t[1] = o->w_016 + g_5ce70.t[1];
        t[2] = dz + g_5ce70.t[2];
        title_0c7e0(t);
    } else {
        dispatch_engine_2c710(&g_5ce70);
    }
    v = (short *)g_engine_interface.data_010;
    v[0] = (short)((g_sine_table_70f34[-m & 0xfff] * d) >> 12);
    v[2] = (short)((g_sine_table_70f34[(-0x400 - m) & 0xfff] * d) >> 12);
    v[1] = (short)((o->pos_000.y >> 16) - g_render_transform_70c60[1]);
    title_0c760(v);
    title_0c7b0();
    return a * 2;
}

extern int g_camera_angle_x_70cd0;
void eng1_2c900(short *r, int *m);

void title_196f0(TitleObj *o, int v)
{
    short src[4];
    int scale[4];
    int m[8];
    unsigned int flags;
    int s;

    src[0] = (short)((o->rot_070.vx << 2) + g_camera_angle_x_70cd0);
    src[1] = (short)((o->rot_070.vy << 2) + v / 2);
    src[2] = (short)(o->rot_070.vz << 2);
    flags = o->flags_054;
    if (flags & 0x4000) {
        eng1_2c900(src, m);
    } else {
        title_0ca40(src, (TitleMatrix *)m);
    }
    if (flags & 0x80) {
        scale[0] = o->w_03a << 5;
        scale[1] = o->w_03c << 5;
        scale[2] = o->w_03e << 5;
    } else if (o->w_03a != 0x100) {
        s = o->w_03a << 5;
        scale[2] = s;
        scale[1] = s;
        scale[0] = s;
    } else {
        title_0ca60((TitleMatrix *)m, g_mesh_scale_5ceb0);
        title_0c7d0(m);
        return;
    }
    title_0ca60((TitleMatrix *)m, (long *)scale);
    title_0c7d0(m);
}

void eng1_32920(TitleObj *o, int *vals, int count)
{
    short v[4];
    unsigned char *dst;
    unsigned char *dst4;
    int a;
    short ang, r;

    if (o->flags_054 & 0x2000000) {
        dst = (unsigned char *)g_engine_interface.data_010 + 0x10;
        dst4 = dst + 4;
        do {
            a = *vals++;
            ang = (short)((a >> 8) + 0x400);
            r = (short)((signed char)a - 0x28c);
            v[0] = (short)((g_sine_table_70f34[ang & 0xfff] * r) >> 12);
            v[2] = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * r) >> 12);
            v[1] = (short)(a >> 24);
            title_0c810(dst);
            title_0c840(dst4);
            title_0c760(v);
            title_0c7b0();
            dst += 8;
            dst4 += 8;
        } while (--count);
        title_0c810(dst);
        title_0c840(dst + 4);
        o->w_10 -= 0x146;
    } else {
        title_18f80((int)o, vals, count);
    }
}

void eng1_32a30(TitleObj *o, int *vals, int count)
{
    int pair[2];
    TitlePair8 *dst;
    int a;

    dst = (TitlePair8 *)((char *)g_engine_interface.data_010 + 0x10);
    do {
        a = *vals++;
        pair[0] = (a >> 8) << 1;
        pair[1] = (signed char)a << 1;
        title_0c760(pair);
        title_0c7b0();
        dst++;
        title_0c810(dst);
        dst->b_04 = 0xc00;
    } while (--count);
}

void eng1_32aa0(TitleObj *o, int *vals, int count)
{
    int pair[2];
    unsigned char *dst;
    unsigned char *dst4;
    int a;

    dst = (unsigned char *)g_engine_interface.data_010 + 0x10;
    dst4 = dst + 4;
    do {
        a = *vals++;
        pair[0] = (a >> 8) << 1;
        pair[1] = (signed char)a << 1;
        title_0c760(pair);
        title_0c7b0();
        dst += 8;
        dst4 += 8;
        title_0c810(dst);
        title_0c840(dst4);
    } while (--count);
}
#else

typedef struct Eng3Cell {             /* 16-byte track cell (g_cells_0[layer][column]) */
    long x;
    long z;
    short angle_08;
    short angle_0a;
    unsigned short unknown_0c;
    unsigned char curve;
    unsigned char start;  /* 228ac: first cell of this span. */
} Eng3Cell;
typedef struct Eng3View {             /* camera transform at 0x405a0 */
    long x, y, z;
    long pitch, yaw;
} Eng3View;
typedef struct Eng3Range {            /* 12-byte per-layer visible column range */
    long tick;
    long first;
    long end;
} Eng3Range;

extern Eng3Range *g_level_game_ranges_word_now;
extern Eng3Cell *g_cells_0[];
extern Eng3View g_eng3_view_405a0;
extern short g_eng3_height_40640;
extern TitleMatrix g_eng3_matrix_394d8;
extern TitleMatrix g_eng3_matrix_394f8;
extern long g_mesh_scale_5ceb0[];
void dispatch_engine_2c710(TitleMatrix *m);
void title_0ca60(TitleMatrix *m, long *scale);
int title_196c0(TitleObj *o);

int title_195f0(TitleObj *o)
{
    int col;
    int r;
    Eng3Range *range;

    col = (short)(o->pos_000.x >> 16) >> 7;
    range = &g_level_game_ranges_word_now[o->w_038];
    if (col < range->first) {
        return -1;
    }
    if (col >= range->end) {
        return -1;
    }
    r = title_196c0(o);
    title_0c810(&o->w_0c);
    title_0c850(&o->w_10);
    if ((unsigned int)(o->w_10 - 0x20) > 0x620) {
        return -1;
    }
    return r;
}

void title_19680(TitleObj *o)
{
    Eng3Range *range;
    int x;

    range = &g_level_game_ranges_word_now[o->w_038];
    x = (short)(o->pos_000.x >> 16);
    if (x >> 7 >= range->end) {
        o->w_10 = 0;
        o->flags_01f |= 8;
        return;
    }
    if ((x - ((o->w_03a << 5) >> 8) - 0x30) >> 7 < range->first) {
        o->w_10 = 0;
        o->flags_01f |= 8;
        return;
    }
    o->rot_070.pad = (short)title_196c0(o);
    title_0c810(&o->w_0c);
    title_0c7f0(o->trans_078);
    o->w_10 = (short)(o->trans_078[2] / 4);
}

int title_196c0(TitleObj *o)
{
    short angles[3];
    short *v;
    Eng3Cell *cell;
    Eng3Cell *pivot;
    unsigned int start;
    int col;
    int layer;
    int dx;
    int curve;
    int yaw;
    int r;
    int dz;
    int x;
    int z;
    int radius;
    int angle;

    v = (short *)g_engine_interface.data_010;
    col = (short)(o->pos_000.x >> 16) >> 7;
    if (col < 0) {
        col = 0;
    }
    layer = o->w_038;
    cell = &g_cells_0[layer][col];
    o->w_02c = 0;
    yaw = g_eng3_view_405a0.yaw;
    start = cell->start;
    curve = cell->curve;
    if (curve == 0) {
        r = -(cell->angle_08 + yaw);
        dx = (cell->x - g_eng3_view_405a0.x) >> 6;
        dz = (cell->z - g_eng3_view_405a0.z) >> 6;
        z = dz * ((short *)g_engine_interface.data_014)[yaw & 0xfff];
        z += dx * ((short *)g_engine_interface.data_014)[(yaw - 0x400) & 0xfff];
        x = dx * ((short *)g_engine_interface.data_014)[yaw & 0xfff];
        x -= dz * ((short *)g_engine_interface.data_014)[(yaw - 0x400) & 0xfff];
        z >>= 18;
        x >>= 18;
        z += g_eng3_height_40640;
        g_eng3_matrix_394f8.t[0] = x << 1;
        g_eng3_matrix_394f8.t[1] = 0;
        g_eng3_matrix_394f8.t[2] = z * 2;
        angles[0] = (short)g_eng3_view_405a0.pitch;
        angles[2] = 0;
        angles[1] = (short)r;
        title_0ca40(angles, &g_eng3_matrix_394f8);
        title_0ca60(&g_eng3_matrix_394f8, g_mesh_scale_5ceb0);
        title_0c7d0(&g_eng3_matrix_394f8);
        dispatch_engine_2c710(&g_eng3_matrix_394f8);
        v[0] = (short)(o->z_008 >> 16);
        v[2] = (short)((o->pos_000.x >> 16) - start * 128);
    } else {
        r = -(cell->angle_0a + yaw);
        pivot = &g_cells_0[layer][start];
        dx = (pivot->x - g_eng3_view_405a0.x) >> 6;
        dz = (pivot->z - g_eng3_view_405a0.z) >> 6;
        z = dz * ((short *)g_engine_interface.data_014)[yaw & 0xfff];
        z += dx * ((short *)g_engine_interface.data_014)[(yaw - 0x400) & 0xfff];
        x = dx * ((short *)g_engine_interface.data_014)[yaw & 0xfff];
        x -= dz * ((short *)g_engine_interface.data_014)[(yaw - 0x400) & 0xfff];
        z >>= 6;
        x >>= 6;
        if (curve == 1) {
            x += ((short *)g_engine_interface.data_014)[r & 0xfff] * 0x518;
            z += ((short *)g_engine_interface.data_014)[(r + 0x400) & 0xfff] * 0x518;
        } else {
            x += ((short *)g_engine_interface.data_014)[(r - 0x800) & 0xfff] * 0x518;
            z += ((short *)g_engine_interface.data_014)[(r - 0x400) & 0xfff] * 0x518;
        }
        g_eng3_matrix_394d8.t[0] = (x >> 12) << 1;
        g_eng3_matrix_394d8.t[1] = 0;
        g_eng3_matrix_394d8.t[2] = ((z >> 12) + g_eng3_height_40640) << 1;
        angles[0] = (short)g_eng3_view_405a0.pitch;
        angles[2] = 0;
        angles[1] = 0;
        title_0ca40(angles, &g_eng3_matrix_394d8);
        title_0ca60(&g_eng3_matrix_394d8, g_mesh_scale_5ceb0);
        title_0c7d0(&g_eng3_matrix_394d8);
        dispatch_engine_2c710(&g_eng3_matrix_394d8);
        if (curve == 1) {
            radius = 0x518 - (short)(o->z_008 >> 16);
            angle = r + (int)((short)(o->pos_000.x >> 16) - start * 128) / 2 - 0x400;
        } else {
            radius = (short)(o->z_008 >> 16) + 0x518;
            angle = r - (int)((short)(o->pos_000.x >> 16) - start * 128) / 2 + 0x400;
        }
        r = -(cell->angle_08 + yaw);
        v[0] = (short)((((short *)g_engine_interface.data_014)[(angle - 0x400) & 0xfff] * radius) >> 12);
        v[2] = (short)((((short *)g_engine_interface.data_014)[angle & 0xfff] * radius) >> 12);
    }
    v[1] = (short)((o->pos_000.y >> 16) - g_eng3_view_405a0.y);
    title_0c760(v);
    title_0c7b0();
    return r * 2;
}

void title_196f0(TitleObj *o, int v)
{
    short src[4];
    int scale[4];
    int m[8];
    int s;
    unsigned short x, z, y;

    src[0] = (short)(o->rot_070.vx << 2);
    src[1] = (short)((o->rot_070.vy << 2) + v / 2);
    src[2] = (short)(o->rot_070.vz << 2);
    title_0ca40(src, (TitleMatrix *)m);
    if (o->flags_054 & 0x80) {
        x = o->w_03a;
        z = o->w_03e;
        y = o->w_03c;
        if ((unsigned short)(x | y | z) != 0x100) {
            scale[0] = x << 5;
            scale[1] = y << 5;
            scale[2] = z << 5;
            title_0ca60((TitleMatrix *)m, (long *)scale);
        }
    } else if (o->w_03a != 0x100) {
        s = o->w_03a << 5;
        scale[2] = s;
        scale[1] = s;
        scale[0] = s;
        title_0ca60((TitleMatrix *)m, (long *)scale);
    } else {
        title_0ca60((TitleMatrix *)m, g_mesh_scale_5ceb0);
    }
    title_0c7d0(m);
}
#endif

} /* extern "C" */
