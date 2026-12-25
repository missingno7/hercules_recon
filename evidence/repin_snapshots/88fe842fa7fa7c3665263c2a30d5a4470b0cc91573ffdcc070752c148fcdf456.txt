/* lane x6: ENG1 0x2e3b0..0x30010 mesh preparation and primitive emitters. */

typedef struct SVec {           /* PSX SVECTOR */
    short vx, vy, vz, pad;
} SVec;
typedef struct LVec2 {
    long x, y;
} LVec2;
typedef struct Mat {            /* PSX MATRIX */
    short m[3][3];
    long t[3];
} Mat;
typedef struct MeshRef {        /* 16-byte reference record */
    long x, z, unknown_008, unknown_00c;
} MeshRef;
typedef struct MeshChild {
    long x, z;
    unsigned long angle_008;
    unsigned short ref_00c;
    unsigned short row_00e;
} MeshChild;
typedef struct MeshVisit {
    unsigned char *header_000;
    MeshRef *header_004;
    MeshChild *child_008;
    short projected_00c[2];
    short depth_010;
    unsigned char unknown_012[3];
    unsigned char column_counter_015;
    unsigned char column_stop_016;
    unsigned char row_stop_017;
    long row_018;
    long column_01c;
    unsigned long packed_020;
    unsigned char winding_024, variant_025, shift_026, limit_027;
    unsigned char mode_028, side_029;
    unsigned short cell_02a, flags_02c;
    unsigned char unknown_02e[6];
    long tick_034, layer_y_038, layer_z_03c, cached_040, cached_044;
    long row_local_048, column_local_04c, anchor_row_050;
    long transform_054[8];
} MeshVisit;

typedef struct Scratch {        /* scratchpad view at *(*(Scratch **)(void *)&g_engine_interface.opaque_010[0]) */
    Mat m0;
    Mat m1;
    SVec v[1];
} Scratch;

#include "../shared/engine_interface.h"
/* Native scratch pointer cell 0x70f30 is interface +0x10. */
#define g_sine_table_70f34 (*(short **)(void *)&g_engine_interface.opaque_010[1])
extern long g_camera_angle_x_70cd0;
extern long g_mesh_scale_5ceb0[3];
extern long g_mesh_cached_column_6ffb8;
extern unsigned long *g_header_pointer_70d50;
extern unsigned long g_mesh_colors_6f4e8[8][64];

void title_0c760(void *v);
void title_0c790(void);
void title_0c7b0(void);
void title_0c7d0(Mat *m);
void dispatch_engine_2c710(Mat *m);
void dispatch_engine_2c750(void *p);
void title_0c810(void *p);
void title_0c850(void *p);
void title_0ca40(SVec *r, Mat *m);
void title_0ca60(Mat *m, long *s);

int dispatch_local_2e3b0(MeshVisit *visit)
{
    Mat *m;
    SVec *sv;
    MeshChild *child;
    long turn, column, row;

    m = &(*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->m0;
    sv = (*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->v;
    child = visit->child_008;
    if (visit->cell_02a != visit->cached_040) {
        long theta, tx, tz, x, c, z;
        SVec ang;

        theta = visit->transform_054[4];
        visit->cached_040 = visit->cell_02a;
        x = child->x - visit->transform_054[0];
        z = child->z - visit->transform_054[2];
        x >>= 6;
        z >>= 6;
        c = g_sine_table_70f34[(theta - 0x400) & 0xfff];
        tz = z * g_sine_table_70f34[theta & 0xfff] + x * c;
        tx = x * g_sine_table_70f34[theta & 0xfff] - c * z;
        m->t[0] = (tx >> 18) << 1;
        m->t[2] = (visit->layer_z_03c + (tz >> 18)) * 2;
        turn = -(visit->transform_054[4] + (child->angle_008 & 0xfff));
        ang.vz = 0;
        ang.vy = (short)turn;
        ang.vx = (short)visit->transform_054[3];
        if (turn | g_camera_angle_x_70cd0)
            ang.vy = (short)(turn - 1);
        title_0ca40(&ang, m);
        title_0ca60(m, g_mesh_scale_5ceb0);
        title_0c7d0(m);
        visit->cached_044 = turn;
    } else {
        turn = visit->cached_044;
    }
    dispatch_engine_2c710(m);
    column = (visit->column_01c << 6) - visit->transform_054[1];
    row = (visit->row_018 - (child->row_00e & 0x3fff)) << 6;
    if ((turn | g_camera_angle_x_70cd0) == 0) {
        sv->vx = (short)row;
        sv->vy = (short)column;
        sv->vz = (short)visit->layer_y_038;
        title_0c760(sv);
        title_0c7b0();
        title_0c790();
        title_0c810(sv);
        if ((unsigned short)sv->vy > 240)
            visit->column_stop_016 = 1;
        if ((unsigned short)sv->vx > 320)
            visit->row_stop_017 = 1;
        dispatch_engine_2c750(visit->projected_00c);
        if (visit->depth_010 < 0xc0)
            return -1;
        visit->depth_010 >>= 2;
        return 0;
    }
    sv->vy = (short)column;
    sv->vx = (short)(row + 0x20);
    sv->vz = (short)visit->layer_y_038;
    title_0c760(sv);
    title_0c7b0();
    title_0c810(sv);
    if (visit->side_029 == 0) {
        if (sv->vx > 320)
            visit->row_stop_017 = 1;
    } else if (sv->vx < 0) {
        visit->row_stop_017 = 1;
    }
    dispatch_engine_2c750(visit->projected_00c);
    if (visit->depth_010 < 0x100)
        return -1;
    visit->depth_010 >>= 2;
    visit->row_local_048 = row;
    visit->column_local_04c = column;
    return 1;
}

void dispatch_local_2e600(unsigned long *stream, MeshVisit *visit, int count)
{
    SVec *sv;
    long w;

    sv = (*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->v;
    w = *stream++;
    if (visit->winding_024) {
        do {
            sv->vx = (char)w;
            sv->vy = (short)(w >> 8);
            sv->vz = (short)(w >> 24);
            title_0c760(sv);
            title_0c7b0();
            w = *stream++;
            *(long *)&sv->vz = 0;
            title_0c810(sv);
            sv++;
        } while (--count);
    } else {
        do {
            sv->vx = 0x40 - (char)w;
            sv->vy = (short)(w >> 8);
            sv->vz = (short)(w >> 24);
            title_0c760(sv);
            title_0c7b0();
            w = *stream++;
            *(long *)&sv->vz = 0;
            title_0c810(sv);
            sv++;
        } while (--count);
    }
}

void dispatch_local_2e6c0(unsigned long *stream, MeshVisit *visit, int count)
{
    SVec *sv;
    long w, row, column, layer;

    sv = (*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->v;
    w = *stream++;
    row = visit->row_local_048;
    column = visit->column_local_04c;
    layer = visit->layer_y_038;
    if (visit->winding_024) {
        do {
            sv->vx = (char)w + row;
            sv->vy = (short)((w >> 8) + column);
            sv->vz = (short)((w >> 24) + layer);
            title_0c760(sv);
            title_0c7b0();
            w = *stream++;
            title_0c810(sv);
            sv++;
        } while (--count);
    } else {
        row += 0x40;
        do {
            sv->vx = row - (char)w;
            sv->vy = (short)((w >> 8) + column);
            sv->vz = (short)((w >> 24) + layer);
            title_0c760(sv);
            title_0c7b0();
            w = *stream++;
            title_0c810(sv);
            sv++;
        } while (--count);
    }
}

static __inline long mesh_sin(long a) { return g_sine_table_70f34[a & 0xfff]; }
static __inline long mesh_cos(long a) { return g_sine_table_70f34[(a - 0x400) & 0xfff]; }

int dispatch_local_2e7a0(MeshVisit *visit)
{
    Mat *m;
    MeshChild *child;
    long theta;
    long orbit;
    long key;
    LVec2 *lv;
    long angle;
    long radius;
    long row;
    short depth;

    child = visit->child_008;
    m = &(*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->m1;
    theta = visit->transform_054[4];
    orbit = ((child->angle_008 >> 12) & 0xfff) + theta;
    key = orbit | 0x4000;
    if (key != visit->cached_044) {
        long tz;
        SVec ang;
        long c;
        long s;
        long z;
        long x;
        long tx;

        x = (visit->header_004[child->ref_00c].x - visit->transform_054[0]) >> 6;
        z = (visit->header_004[child->ref_00c].z - visit->transform_054[2]) >> 6;
        c = mesh_cos(theta);
        s = mesh_sin(theta);
        tx = (x * s - z * c) >> 6;
        tz = x * c + z * s;
        tz >>= 6;
        if (visit->variant_025 == 1) {
            tx += mesh_sin(orbit + 0x400) * 652;
            tz += mesh_sin(orbit) * 652;
        } else {
            tx += mesh_cos(orbit) * 652;
            tz += mesh_sin(orbit - 0x800) * 652;
        }
        m->t[0] = (tx >> 12) << 1;
        m->t[2] = (visit->layer_z_03c + (tz >> 12)) * 2;
        m->t[1] = ((visit->column_01c << 6) - visit->transform_054[1]) * 2;
        ang.vx = (short)visit->transform_054[3];
        ang.vz = 0;
        ang.vy = 0;
        title_0ca40(&ang, m);
        title_0ca60(m, g_mesh_scale_5ceb0);
        dispatch_engine_2c710(m);
        title_0c7d0(m);
        visit->cached_040 = visit->cell_02a;
        visit->cached_044 = key;
        visit->anchor_row_050 = child->row_00e & 0x3fff;
        g_mesh_cached_column_6ffb8 = visit->column_01c;
    } else {
        m->t[1] = ((visit->column_01c << 6) - visit->transform_054[1]) * 2;
        dispatch_engine_2c710(m);
        orbit = visit->cached_044;
    }
    lv = (LVec2 *)(*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->v;
    row = child->row_00e & 0x3fff;
    if (visit->variant_025 == 1) {
        radius = visit->layer_y_038 - 652;
        angle = ((visit->row_018 - row + 0x10) << 6) + orbit;
    } else {
        radius = -652 - visit->layer_y_038;
        angle = ((row - visit->row_018 - 0x11) << 6) + orbit;
    }
    lv->x = mesh_sin(angle + 0x40) * radius >> 12;
    lv->y = mesh_sin(angle - 0x3c0) * radius >> 12;
    title_0c760(lv);
    title_0c7b0();
    title_0c810(lv);
    if (((unsigned short *)lv)[1] > 240)
        visit->column_stop_016 = 1;
    if (((unsigned short *)lv)[0] > 320)
        visit->row_stop_017 = 1;
    title_0c850(&depth);
    if (depth < 0x40)
        return -1;
    visit->depth_010 = depth;
    return 0;
}

void dispatch_local_2ea50(unsigned long *stream, MeshVisit *visit, int count)
{
    SVec *sv;
    long w, anchor, orbit, a0, r0, x, z;
    unsigned short xl;
    short ang, d;

    sv = (*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->v;
    orbit = visit->cached_044;
    anchor = visit->anchor_row_050;
    w = *stream++;
    if (visit->variant_025 == 1) {
        r0 = 0x28c - visit->layer_y_038;
        a0 = ((anchor - visit->row_018 - 0x10) << 6) - orbit;
        if (visit->winding_024) {
            do {
                ang = (char)w - a0;
                d = (w >> 24) - r0;
                x = (g_sine_table_70f34[ang & 0xfff] * d) >> 12;
                z = (g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12;
                sv->vx = (short)x;
                sv->vy = (short)(w >> 8);
                sv->vz = (short)z;
                title_0c760(sv);
                title_0c7b0();
                w = *stream++;
                title_0c810(sv);
                sv++;
            } while (--count);
        } else {
            do {
                xl = 0x40 - (char)w;
                ang = xl - a0;
                d = (w >> 24) - r0;
                x = (g_sine_table_70f34[ang & 0xfff] * d) >> 12;
                z = (g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12;
                sv->vx = (short)x;
                sv->vy = (short)(w >> 8);
                sv->vz = (short)z;
                title_0c760(sv);
                title_0c7b0();
                w = *stream++;
                title_0c810(sv);
                sv++;
            } while (--count);
        }
    } else {
        a0 = ((visit->row_018 - anchor + 0x11) << 6) - orbit;
        r0 = -0x28c - visit->layer_y_038;
        if (visit->winding_024 == 0) {
            do {
                ang = (char)w - a0;
                d = r0 - (w >> 24);
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vy = (short)(w >> 8);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                title_0c760(sv);
                title_0c7b0();
                w = *stream++;
                title_0c810(sv);
                sv++;
            } while (--count);
        } else {
            do {
                xl = 0x40 - (char)w;
                ang = xl - a0;
                d = r0 - (w >> 24);
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vy = (short)(w >> 8);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                title_0c760(sv);
                title_0c7b0();
                w = *stream++;
                title_0c810(sv);
                sv++;
            } while (--count);
        }
    }
}

/* Fixed-point interpolation between two shades; the mirrored branch of 2ed10 divides, all others shift. */
static __inline long blend_shift(long a, long b, long t)
{
    a += (b - a) * t >> 6;
    return a;
}

static __inline long blend_divide(long a, long b, long t)
{
    a += (b - a) * t / 64;
    return a;
}

void dispatch_local_2ed10(unsigned long *stream, MeshVisit *visit, int count, int prepared)
{
    SVec *sv;
    unsigned long *shade;
    unsigned long col;
    long w, row, column, layer, top;
    short c[4];

    if (prepared) {
        row = visit->row_local_048;
        column = visit->column_local_04c;
        layer = visit->layer_y_038;
    } else {
        layer = 0;
        column = 0;
        row = 0;
    }
    col = g_header_pointer_70d50[visit->flags_02c >> 4];
    shade = g_mesh_colors_6f4e8[visit->flags_02c & 7];
    c[0] = col & 0xff;
    c[1] = (col >> 8) & 0xff;
    c[2] = (col >> 16) & 0xff;
    c[3] = (col >> 24) & 0xff;
    sv = (*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->v;
    w = *stream++;
    if (visit->winding_024) {
        do {
            short x, y, z;
            x = (char)w;
            y = (short)(w >> 8);
            z = (short)(w >> 24);
            sv->vx = x + row;
            sv->vy = y + column;
            sv->vz = z + layer;
            title_0c760(sv);
            title_0c7b0();
            top = c[1] + ((c[0] - c[1]) * x >> 6);
            *(unsigned long *)&sv->vz = shade[blend_shift(top, c[3] + ((c[2] - c[3]) * x >> 6), 0x20 - y) >> 2];
            title_0c810(sv);
            sv++;
            w = *stream++;
        } while (--count);
    } else {
        do {
            short x, y, z;
            x = (char)w;
            y = (short)(w >> 8);
            z = (short)(w >> 24);
            sv->vx = row - x + 0x40;
            sv->vy = y + column;
            sv->vz = z + layer;
            title_0c760(sv);
            title_0c7b0();
            top = c[0] + (c[1] - c[0]) * x / 64;
            *(unsigned long *)&sv->vz = shade[blend_divide(top, c[2] + (c[3] - c[2]) * x / 64, 0x20 - y) >> 2];
            title_0c810(sv);
            sv++;
            w = *stream++;
        } while (--count);
    }
}

void dispatch_local_2ef60(MeshVisit *visit)
{
    Mat *m;
    MeshChild *child;
    long theta, orbit, key;

    child = visit->child_008;
    m = &(*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->m1;
    theta = visit->transform_054[4];
    orbit = ((child->angle_008 >> 12) & 0xfff) + theta;
    key = orbit | 0x4000;
    if (key != visit->cached_044) {
        MeshRef *ref;
        long c, tz, x, z, tx;
        SVec ang;

        ref = visit->header_004 + child->ref_00c;
        x = (ref->x - visit->transform_054[0]) >> 6;
        z = (ref->z - visit->transform_054[2]) >> 6;
        c = mesh_cos(theta);
        tx = (x * mesh_sin(theta) - z * c) >> 6;
        tz = (z * mesh_sin(theta) + x * c) >> 6;
        if (visit->variant_025 == 1) {
            tx += mesh_sin(orbit + 0x400) * 652;
            tz += mesh_sin(orbit) * 652;
        } else {
            tx += mesh_cos(orbit) * 652;
            tz += mesh_sin(orbit - 0x800) * 652;
        }
        m->t[0] = (tx >> 12) << 1;
        m->t[2] = ((tz >> 12) + visit->layer_z_03c) * 2;
        m->t[1] = ((visit->column_01c << 6) - visit->transform_054[1]) * 2;
        ang.vx = (short)visit->transform_054[3];
        ang.vy = ang.vz = 0;
        title_0ca40(&ang, m);
        title_0ca60(m, g_mesh_scale_5ceb0);
        dispatch_engine_2c710(m);
        title_0c7d0(m);
        visit->cached_040 = visit->cell_02a;
        visit->cached_044 = key;
        visit->anchor_row_050 = child->row_00e & 0x3fff;
        g_mesh_cached_column_6ffb8 = visit->column_01c;
    }
}

void dispatch_local_2f120(unsigned long *stream, MeshVisit *visit, int count)
{
    SVec *out;
    SVec v;
    long w, a0, r0, cy;
    short ang, d, z;

    out = (*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->v;
    cy = (visit->column_01c - g_mesh_cached_column_6ffb8) << 5;
    r0 = 0x28c - visit->layer_y_038;
    a0 = ((visit->anchor_row_050 - visit->row_018 - 0x10) << 6) - visit->cached_044;
    w = *stream++;
    z = w >> 24;
    ang = ((0x40 - (char)w) << 1) - a0;
    d = z - r0;
    v.vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
    v.vy = (short)(((w >> 8) + cy) * 2 + 0x20);
    v.vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
    title_0c760(&v);
    title_0c7b0();
    w = *stream++;
    while (--count) {
        z = w >> 24;
        title_0c810(out);
        out++;
        ang = ((0x40 - (char)w) << 1) - a0;
        d = z - r0;
        v.vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
        v.vy = (short)(((w >> 8) + cy) * 2 + 0x20);
        v.vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
        title_0c760(&v);
        title_0c7b0();
        w = *stream++;
    }
    title_0c810(out);
    v.vx = (short)(-(g_sine_table_70f34[(0x40 - a0) & 0xfff] * r0) >> 12);
    v.vy = (short)(cy + 0x20);
    v.vz = (short)(-(g_sine_table_70f34[(-0x3c0 - a0) & 0xfff] * r0) >> 12);
    title_0c760(&v);
    title_0c7b0();
    title_0c850(&visit->depth_010);
}

void dispatch_local_2f340(unsigned long *stream, MeshVisit *visit, int count)
{
    SVec *sv;
    unsigned long col;
    long w, anchor, top;
    short c[4];

    col = g_header_pointer_70d50[visit->flags_02c >> 4];
    c[0] = col & 0xff;
    c[1] = (col >> 8) & 0xff;
    c[2] = (col >> 16) & 0xff;
    c[3] = col >> 24;
    sv = (*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->v;
    w = *stream++;
    anchor = visit->anchor_row_050;
    if (visit->variant_025 == 1) {
        long r0, a0;

        r0 = 0x28c - visit->layer_y_038;
        a0 = ((anchor - visit->row_018 - 0x10) << 6) - visit->cached_044;
        if (visit->winding_024) {
            do {
                short x, y, z, ang, d;

                x = (char)w;
                y = (short)(w >> 8);
                z = w >> 24;
                ang = x - a0;
                d = z - r0;
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                sv->vy = y;
                title_0c760(sv);
                title_0c7b0();
                top = c[1] + ((c[0] - c[1]) * x >> 6);
                *(unsigned long *)&sv->vz = g_mesh_colors_6f4e8[0][blend_shift(top, c[3] + ((c[2] - c[3]) * x >> 6), 0x20 - y) >> 2];
                title_0c810(sv);
                w = *stream++;
                sv++;
            } while (--count);
        } else {
            long mirrored = 0x40 - a0;

            do {
                short x, y, z, ang, d;

                x = (char)w;
                y = (short)(w >> 8);
                z = w >> 24;
                ang = mirrored - x;
                d = z - r0;
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                sv->vy = y;
                title_0c760(sv);
                title_0c7b0();
                top = c[0] + ((c[1] - c[0]) * x >> 6);
                *(unsigned long *)&sv->vz = g_mesh_colors_6f4e8[0][blend_shift(top, c[2] + ((c[3] - c[2]) * x >> 6), 0x20 - y) >> 2];
                title_0c810(sv);
                w = *stream++;
                sv++;
            } while (--count);
        }
    } else {
        long a0, r0;

        a0 = ((visit->row_018 - anchor + 0x11) << 6) - visit->cached_044;
        r0 = -0x28c - visit->layer_y_038;
        if (visit->winding_024 == 0) {
            do {
                short x, y, ang, d;

                x = (char)w;
                y = (short)(w >> 8);
                ang = x - a0;
                d = r0 - (w >> 24);
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                sv->vy = y;
                title_0c760(sv);
                title_0c7b0();
                top = c[0] + ((c[1] - c[0]) * x >> 6);
                *(unsigned long *)&sv->vz = g_mesh_colors_6f4e8[0][blend_shift(top, c[2] + ((c[3] - c[2]) * x >> 6), 0x20 - y) >> 2];
                title_0c810(sv);
                w = *stream++;
                sv++;
            } while (--count);
        } else {
            long mirrored = 0x40 - a0;

            do {
                short x, y, ang, d;

                x = (char)w;
                y = (short)(w >> 8);
                ang = mirrored - x;
                d = r0 - (w >> 24);
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                sv->vy = y;
                title_0c760(sv);
                title_0c7b0();
                top = c[1] + ((c[0] - c[1]) * x >> 6);
                *(unsigned long *)&sv->vz = g_mesh_colors_6f4e8[0][blend_shift(top, c[3] + ((c[2] - c[3]) * x >> 6), 0x20 - y) >> 2];
                title_0c810(sv);
                w = *stream++;
                sv++;
            } while (--count);
        }
    }
}

typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef unsigned long u32;

typedef struct CamActor {
    long x_000, y_004, z_008;
    short unknown_00c;
    short depth_00e;
    unsigned char unknown_010[0x94 - 0x10];
    unsigned char facing_094;
} CamActor;
typedef struct CellRef {
    unsigned short ref_000;
    unsigned short unknown_002;
} CellRef;

extern CamActor *g_frame_global_734f4;
extern long g_render_transform_70c60[8];
extern long g_camera_x_70ca0, g_camera_y_70ca4;
extern long g_camera_offset_x_70cb8, g_camera_offset_y_70cbc, g_camera_offset_z_70cc0;
extern long g_camera_angle_y_70cd4;
extern long g_camera_center_x_70cdc, g_camera_center_y_70ce0;
extern long g_camera_focal_70ce4;
extern unsigned char g_mode_table_value_70d00;
extern short g_camera_flags_70d10;
extern short g_element_width_70d14;
extern long g_camera_z_base_70d1c;
extern long *g_rebuilt_row_pointers_70dcc[16];
extern short g_rebuilt_row_offsets_70e0c[32];
extern char g_group_count_70ece;
extern CellRef *g_header_pointer_70d54;
extern MeshChild *g_header_pointer_70d58;
void dispatch_engine_2c9d0(long x, long y);
void dispatch_engine_2c9f0(long focal);

void dispatch_local_2f840(void)
{
    CamActor *actor;
    MeshChild *cell;
    unsigned long packed;
    unsigned short anchor;
    long z, column, row, layer, start, key, first, base, phase, angle, x, depth, s, c, yaw, dx, dz, height;
    long offset = 0;

    actor = g_frame_global_734f4;
    z = actor->z_008 >> 16;
    column = actor->y_004 >> 16;
    row = g_camera_x_70ca0 >> 6;
    column = (short)column >> 6;
    layer = ((short)z + 0x40) >> 7;
    if (layer < 0)
        layer = 0;
    else if (layer > g_group_count_70ece - 1)
        layer = g_group_count_70ece - 1;
    start = g_rebuilt_row_offsets_70e0c[layer + 16];
    row -= start;
    if (row < 0)
        row = 0;
    else if (row > g_rebuilt_row_offsets_70e0c[layer] - 1)
        row = g_rebuilt_row_offsets_70e0c[layer] - 1;
    if (column < 0)
        column = 0;
    else if (column > g_element_width_70d14 - 1)
        column = g_element_width_70d14 - 1;
    key = (g_rebuilt_row_pointers_70dcc[layer][g_element_width_70d14 * row + column] >> 11) & 0x1fff;
    row += start;
    cell = &g_header_pointer_70d58[g_header_pointer_70d54[key].ref_000];
    packed = cell->angle_008;
    base = (long)(packed >> 24) * 16;
    first = packed & 0xfff;
    if (g_mode_table_value_70d00)
        offset = 0x20;
    angle = ((((first - base) << 20 >> 20) * (g_camera_x_70ca0 & 0x3f) >> 6) + offset + base) & 0xfff;
    x = cell->x;
    depth = cell->z;
    anchor = cell->row_00e;
    if ((anchor & 0xc000) == 0) {
        row = (row - (anchor & 0x3fff)) << 6;
        x += g_sine_table_70f34[first & 0xfff] * row;
        depth += g_sine_table_70f34[(first - 0x400) & 0xfff] * row;
    }
    s = g_sine_table_70f34[angle & 0xfff];
    x += s * (g_camera_x_70ca0 & 0x3f);
    c = g_sine_table_70f34[(angle - 0x400) & 0xfff];
    depth += c * (g_camera_x_70ca0 & 0x3f);
    yaw = g_camera_angle_y_70cd4 + 0x400;
    height = z - g_camera_z_base_70d1c;
    dz = (0x1000 - g_sine_table_70f34[(yaw - 0x400) & 0xfff]) * height >> 6;
    dx = g_sine_table_70f34[yaw & 0xfff] * height >> 6;
    if (g_camera_flags_70d10 & 0x10) {
        long ahead = g_camera_x_70ca0 - (g_frame_global_734f4->x_000 >> 16);

        dz -= g_sine_table_70f34[(g_camera_angle_y_70cd4 - 0x400) & 0xfff] * ahead >> 6;
        dx -= (0x1000 - g_sine_table_70f34[g_camera_angle_y_70cd4 & 0xfff]) * ahead >> 6;
    }
    depth += (c * dx + s * dz) >> 6;
    x += (dx * s - dz * c) >> 6;
    dx = g_camera_offset_x_70cb8 >> 10;
    dz = g_camera_offset_z_70cc0 >> 10;
    depth += (c * dx + s * dz) >> 6;
    x += (dx * s - dz * c) >> 6;
    g_render_transform_70c60[0] = x;
    g_render_transform_70c60[2] = depth;
    g_render_transform_70c60[1] = (short)(g_camera_offset_y_70cbc >> 16) + g_camera_y_70ca4;
    if (angle == 1)
        angle = 0;
    g_render_transform_70c60[3] = g_camera_angle_x_70cd0;
    g_render_transform_70c60[4] = g_camera_angle_y_70cd4 - angle;
    g_render_transform_70c60[6] = (g_camera_x_70ca0 - 0x20) >> 6;
    g_render_transform_70c60[7] = ((g_camera_y_70ca4 - 0x20) >> 6) + 2;
    dispatch_engine_2c9d0(g_camera_center_x_70cdc, g_camera_center_y_70ce0);
    dispatch_engine_2c9f0(g_camera_focal_70ce4);
}

extern long g_camera_z_70ca8;
extern long g_camera_grid_x_70cac, g_camera_grid_y_70cb0, g_camera_grid_z_70cb4;
extern long g_camera_prior_x_70cc4, g_camera_prior_y_70cc8;
extern long g_frame_global_70ce8, g_frame_global_70cec;
extern char g_camera_iterations_70cfd, g_camera_bounds_id_70cff;
extern short g_camera_adjust_x_70d02, g_camera_adjust_y_70d04, g_camera_adjust_z_70d06;
extern short g_camera_depth_low_70d0c, g_camera_depth_high_70d0e;
extern long g_camera_z_offset_70d18;
extern unsigned short g_camera_threshold_x_5e058[];
extern unsigned short g_camera_threshold_y_5e080[];
extern unsigned short g_camera_threshold_z_5e0a8[];
int dispatch_local_20ea0(short *bounds, int id, int mode, long x);

/* The camera flag cell is tested as a 16-bit value. */
static __inline int camera_flag(short flags, unsigned long bits)
{
    short on = (short)(flags & bits);

    return on != 0;
}

static __inline long depth_scaled(short a, short b, long delta)
{
    long d = (a - b + 0x10) << 4;
    if (d > 0x200)
        d = 0x200;
    return d * delta >> 8;
}

void dispatch_local_2fb70(void)
{
    short bounds[7];
    unsigned short *p;
    int bounded;
    long x;
    long size;
    short depth;
    long value;
    long y;
    long delta;
    long z;
    long step;
    long index;

    /* The original tests the camera flags as a byte and as the whole dword at 0x70d10 (as
     * simulation_iteration.c does); it never loads them as a 16-bit value. */
    g_camera_prior_y_70cc8 = g_camera_y_70ca4;
    bounded = 0;
    x = g_camera_x_70ca0;
    g_camera_prior_x_70cc4 = x;
    if (g_camera_flags_70d10 & 0x80) {
        bounded = dispatch_local_20ea0(bounds, g_camera_bounds_id_70cff, 0x18, x);
        x = g_camera_x_70ca0;
    }
    for (index = 0; index < g_camera_iterations_70cfd; index++) {
        if (!(short)(*(long *)&g_camera_flags_70d10 & 0x100)) {
            if (*(long *)&g_camera_flags_70d10 & 2) {
                delta = (short)(g_frame_global_734f4->x_000 >> 16);
                delta -= x;
                if ((short)(*(long *)&g_camera_flags_70d10 & 1))
                    delta = delta << 20 >> 20;
                delta = (delta + g_camera_center_x_70cdc) * 2 - 0x140;
                if ((short)(*(long *)&g_camera_flags_70d10 & 1))
                    delta = delta << 19 >> 19;
                value = g_camera_adjust_x_70d02;
                if (g_frame_global_734f4->facing_094 == 0)
                    value = -value;
                delta -= value;
                size = delta;
                if (delta < 0)
                    delta = -delta;
                p = g_camera_threshold_x_5e058;
                while (*p++ < (unsigned short)delta)
                    ;
                step = p - g_camera_threshold_x_5e058 - 1;
                if ((short)(*(long *)&g_camera_flags_70d10 & 1)) {
                    if (size > 0)
                        x += step;
                    else
                        x -= step;
                    x = ((x - 0x80) & 0xfff) + 0x80;
                    g_camera_x_70ca0 = x;
                } else if (step) {
                    if (size > 0) {
                        x += step;
                        g_camera_x_70ca0 = x;
                        if (x > g_frame_global_70cec) {
                            x = g_frame_global_70cec;
                            g_camera_x_70ca0 = x;
                        }
                    } else {
                        x -= step;
                        g_camera_x_70ca0 = x;
                        if (x < g_frame_global_70ce8) {
                            x = g_frame_global_70ce8;
                            g_camera_x_70ca0 = x;
                        }
                    }
                }
            } else {
                x = (short)(g_frame_global_734f4->x_000 >> 16);
                g_camera_x_70ca0 = x;
                if (x > g_frame_global_70cec) {
                    x = g_frame_global_70cec;
                    g_camera_x_70ca0 = x;
                } else if (x < g_frame_global_70ce8) {
                    x = g_frame_global_70ce8;
                    g_camera_x_70ca0 = x;
                }
            }
        }
        if (g_camera_flags_70d10 & 8) {
            z = g_camera_z_70ca8;
            delta = (short)(g_frame_global_734f4->z_008 >> 16) - z + g_camera_z_offset_70d18 - g_camera_focal_70ce4;
            delta = delta * 2 + g_camera_adjust_z_70d06;
            size = delta;
            if (delta < 0)
                delta = -delta;
            p = g_camera_threshold_z_5e0a8;
            while (*p++ < (unsigned short)delta)
                ;
            step = p - g_camera_threshold_z_5e0a8 - 1;
            if (step) {
                if (size > 0)
                    z += step;
                else
                    z -= step;
            }
            g_camera_z_70ca8 = z;
            if ((index > 0) & step)
                continue;
        } else {
            g_camera_z_70ca8 = (short)(g_frame_global_734f4->z_008 >> 16) + g_camera_z_offset_70d18 - g_camera_focal_70ce4;
        }
        if ((short)(*(long *)&g_camera_flags_70d10 & 0x200))
            continue;
        if (*(long *)&g_camera_flags_70d10 & 4) {
            y = g_camera_y_70ca4;
            delta = (short)(g_frame_global_734f4->y_004 >> 16) - y + g_camera_center_y_70ce0;
            delta = delta * 2 - 0x168;
            if (g_camera_flags_70d10 & 0x40) {
                short high;
                short low;

                depth = g_frame_global_734f4->depth_00e;
                low = g_camera_depth_low_70d0c;
                if (depth < low)
                    delta = depth_scaled(low, depth, delta);
                high = g_camera_depth_high_70d0e;
                if (depth > high)
                    delta = depth_scaled(depth, high, delta);
            }
            delta += g_camera_adjust_y_70d04;
            size = delta;
            if (delta < 0)
                delta = -delta;
            p = g_camera_threshold_y_5e080;
            while (*p++ < (unsigned short)delta)
                ;
            step = p - g_camera_threshold_y_5e080 - 1;
            if (step) {
                if (size > 0) {
                    y += step;
                    if (y > (g_element_width_70d14 - 1) * 64)
                        y = (g_element_width_70d14 - 1) * 64;
                } else {
                    y -= step;
                    if (y < 0x7c)
                        y = 0x7c;
                }
            }
            if (bounded) {
                if (y < bounds[0])
                    y = bounds[0];
                else if (y > bounds[2])
                    y = bounds[2];
            }
        } else {
            y = (short)(g_frame_global_734f4->y_004 >> 16);
            if (bounded) {
                if (y < bounds[0])
                    y = bounds[0];
                else if (y > bounds[2])
                    y = bounds[2];
            } else {
                if (y > (g_element_width_70d14 - 1) * 64)
                    y = (g_element_width_70d14 - 1) * 64;
            }
        }
        g_camera_y_70ca4 = y;
    }
    g_camera_grid_y_70cb0 = g_camera_y_70ca4 >> 6;
    g_camera_grid_x_70cac = x >> 6;
    g_camera_grid_z_70cb4 = g_camera_z_70ca8 >> 6;
}

typedef struct CollisionActor {
    long unknown_000, unknown_004, z_008;
} CollisionActor;
typedef void (*CollisionAction)(int arg);
extern unsigned short *g_configuration_dword_713bc;
extern CollisionAction *g_configuration_dword_713c0;
extern CollisionActor *g_native_pointer_7217c;
#include "actor_pipeline_storage.h"
#define g_pipeline_word_71c5c \
    (*(short *)((char *)&g_actor_pipeline_storage_71440 + 0x81c))
#define g_pipeline_word_71bc4 \
    (*(short *)((char *)&g_actor_pipeline_storage_71440 + 0x784))
#define g_pipeline_dword_71840 \
    (*(unsigned long *)((char *)&g_actor_pipeline_storage_71440 + 0x400))

void eng1_2ff50(int index)
{
    int w;
    short lo, hi;

    w = g_configuration_dword_713bc[index];
    if (w & 0x8000) {
        g_configuration_dword_713c0[(w >> 8) & 0x7f](w & 0xff);
        return;
    }
    if (w & 0x10) {
        lo = (g_native_pointer_7217c->z_008 >> 16) & 0x7f80;
        hi = lo + 0x80;
        if (g_pipeline_word_71c5c > lo)
            g_pipeline_word_71c5c = lo;
        if (g_pipeline_word_71bc4 < hi)
            g_pipeline_word_71bc4 = hi;
        g_pipeline_dword_71840++;
    }
    if (w & 0x20) {
        lo = ((g_native_pointer_7217c->z_008 >> 16) - 0x40) & 0x7f80;
        hi = lo + 0x80;
        if (g_pipeline_word_71c5c > lo)
            g_pipeline_word_71c5c = lo;
        if (g_pipeline_word_71bc4 < hi)
            g_pipeline_word_71bc4 = hi;
        g_pipeline_dword_71840++;
    }
}
