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
extern short *g_sine_table_70f34;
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
    SVec ang;
    long theta, x, z, c, s, turn, column, row;

    m = &(*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->m0;
    sv = (SVec *)(m + 2);
    child = visit->child_008;
    if (visit->cell_02a != visit->cached_040) {
        visit->cached_040 = visit->cell_02a;
        theta = visit->transform_054[4];
        x = (child->x - visit->transform_054[0]) >> 6;
        z = (child->z - visit->transform_054[2]) >> 6;
        c = g_sine_table_70f34[(theta - 0x400) & 0xfff];
        s = g_sine_table_70f34[theta & 0xfff];
        m->t[0] = ((x * s - z * c) >> 18) << 1;
        m->t[2] = (visit->layer_z_03c + ((z * s + x * c) >> 18)) * 2;
        turn = -((long)(child->angle_008 & 0xfff) + visit->transform_054[4]);
        ang.vx = (short)visit->transform_054[3];
        ang.vy = (short)turn;
        ang.vz = 0;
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

int dispatch_local_2e7a0(MeshVisit *visit)
{
    Mat *m;
    LVec2 *lv;
    MeshChild *child;
    MeshRef *ref;
    SVec ang;
    long theta, orbit, key, x, z, c, s, tx, tz, curve, angle, radius, row;
    short depth;

    m = &(*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->m1;
    child = visit->child_008;
    theta = visit->transform_054[4];
    orbit = ((child->angle_008 >> 12) & 0xfff) + theta;
    key = orbit | 0x4000;
    if (key != visit->cached_044) {
        ref = &visit->header_004[child->ref_00c];
        x = (ref->x - visit->transform_054[0]) >> 6;
        z = (ref->z - visit->transform_054[2]) >> 6;
        c = g_sine_table_70f34[(theta - 0x400) & 0xfff];
        s = g_sine_table_70f34[theta & 0xfff];
        tx = (x * s - z * c) >> 6;
        tz = (z * s + x * c) >> 6;
        if (visit->variant_025 == 1) {
            tx += g_sine_table_70f34[(orbit + 0x400) & 0xfff] * 652;
            curve = orbit;
        } else {
            tx += g_sine_table_70f34[(orbit - 0x400) & 0xfff] * 652;
            curve = orbit - 0x800;
        }
        tz += g_sine_table_70f34[curve & 0xfff] * 652;
        m->t[0] = (tx >> 12) << 1;
        m->t[2] = (visit->layer_z_03c + (tz >> 12)) * 2;
        m->t[1] = ((visit->column_01c << 6) - visit->transform_054[1]) * 2;
        ang.vx = (short)visit->transform_054[3];
        ang.vy = ang.vz = 0;
        title_0ca40(&ang, m);
        title_0ca60(m, g_mesh_scale_5ceb0);
        dispatch_engine_2c710(m);
        title_0c7d0(m);
        visit->cached_044 = key;
        visit->cached_040 = visit->cell_02a;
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
        angle = ((visit->row_018 - row + 0x10) << 6) + orbit;
        radius = visit->layer_y_038 - 652;
    } else {
        angle = ((row - visit->row_018 - 0x11) << 6) + orbit;
        radius = -652 - visit->layer_y_038;
    }
    lv->x = (g_sine_table_70f34[(angle + 0x40) & 0xfff] * radius) >> 12;
    lv->y = (g_sine_table_70f34[(angle - 0x3c0) & 0xfff] * radius) >> 12;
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

void dispatch_local_2ed10(unsigned long *stream, MeshVisit *visit, int count, int prepared)
{
    SVec *sv;
    unsigned long *shade;
    unsigned long col;
    long w, row, column, layer, top;
    short c[4], x, y, z;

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
            x = (char)w;
            y = (short)(w >> 8);
            z = (short)(w >> 24);
            sv->vx = x + row;
            sv->vy = y + column;
            sv->vz = z + layer;
            title_0c760(sv);
            title_0c7b0();
            top = c[1] + ((x * (c[0] - c[1])) >> 6);
            *(unsigned long *)&sv->vz = shade[(top + (((c[3] + ((x * (c[2] - c[3])) >> 6)) - top) * (0x20 - y) >> 6)) >> 2];
            title_0c810(sv);
            sv++;
            w = *stream++;
        } while (--count);
    } else {
        do {
            x = (char)w;
            y = (short)(w >> 8);
            z = (short)(w >> 24);
            sv->vx = row - x + 0x40;
            sv->vy = y + column;
            sv->vz = z + layer;
            title_0c760(sv);
            title_0c7b0();
            top = c[0] + x * (c[1] - c[0]) / 64;
            *(unsigned long *)&sv->vz = shade[(top + ((c[2] + x * (c[3] - c[2]) / 64) - top) * (0x20 - y) / 64) >> 2];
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
    MeshRef *ref;
    SVec ang;
    long theta, orbit, key, x, z, c, s, tx, tz, curve;

    m = &(*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->m1;
    child = visit->child_008;
    theta = visit->transform_054[4];
    orbit = ((child->angle_008 >> 12) & 0xfff) + theta;
    key = orbit | 0x4000;
    if (key != visit->cached_044) {
        ref = &visit->header_004[child->ref_00c];
        x = (ref->x - visit->transform_054[0]) >> 6;
        z = (ref->z - visit->transform_054[2]) >> 6;
        c = g_sine_table_70f34[(theta - 0x400) & 0xfff];
        s = g_sine_table_70f34[theta & 0xfff];
        tx = (x * s - z * c) >> 6;
        tz = (z * s + x * c) >> 6;
        if (visit->variant_025 == 1) {
            tx += g_sine_table_70f34[(orbit + 0x400) & 0xfff] * 652;
            curve = orbit;
        } else {
            tx += g_sine_table_70f34[(orbit - 0x400) & 0xfff] * 652;
            curve = orbit - 0x800;
        }
        m->t[0] = (tx >> 12) << 1;
        tz += g_sine_table_70f34[curve & 0xfff] * 652;
        m->t[2] = (visit->layer_z_03c + (tz >> 12)) * 2;
        m->t[1] = ((visit->column_01c << 6) - visit->transform_054[1]) * 2;
        ang.vx = (short)visit->transform_054[3];
        ang.vy = ang.vz = 0;
        title_0ca40(&ang, m);
        title_0ca60(m, g_mesh_scale_5ceb0);
        dispatch_engine_2c710(m);
        title_0c7d0(m);
        visit->cached_044 = key;
        visit->cached_040 = visit->cell_02a;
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
    long w, anchor, a0, r0, top;
    short c[4], x, y, z, ang, d;

    col = g_header_pointer_70d50[visit->flags_02c >> 4];
    c[0] = col & 0xff;
    c[1] = (col >> 8) & 0xff;
    c[2] = (col >> 16) & 0xff;
    c[3] = col >> 24;
    sv = (*(Scratch **)(void *)&g_engine_interface.opaque_010[0])->v;
    w = *stream++;
    anchor = visit->anchor_row_050;
    if (visit->variant_025 == 1) {
        r0 = 0x28c - visit->layer_y_038;
        a0 = ((anchor - visit->row_018 - 0x10) << 6) - visit->cached_044;
        if (visit->winding_024) {
            do {
                x = (char)w;
                y = (short)(w >> 8);
                z = (short)(w >> 24);
                ang = x - a0;
                d = z - r0;
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                sv->vy = y;
                title_0c760(sv);
                title_0c7b0();
                top = c[1] + ((x * (c[0] - c[1])) >> 6);
                *(unsigned long *)&sv->vz = g_mesh_colors_6f4e8[0][(top + (((c[3] + ((x * (c[2] - c[3])) >> 6)) - top) * (0x20 - y) >> 6)) >> 2];
                title_0c810(sv);
                w = *stream++;
                sv++;
            } while (--count);
        } else {
            do {
                x = (char)w;
                y = (short)(w >> 8);
                z = (short)(w >> 24);
                d = z - r0;
                ang = 0x40 - x - a0;
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                sv->vy = y;
                title_0c760(sv);
                title_0c7b0();
                top = c[0] + ((x * (c[1] - c[0])) >> 6);
                *(unsigned long *)&sv->vz = g_mesh_colors_6f4e8[0][(top + (((c[2] + ((x * (c[3] - c[2])) >> 6)) - top) * (0x20 - y) >> 6)) >> 2];
                title_0c810(sv);
                w = *stream++;
                sv++;
            } while (--count);
        }
    } else {
        a0 = ((visit->row_018 - anchor + 0x11) << 6) - visit->cached_044;
        r0 = -0x28c - visit->layer_y_038;
        if (visit->winding_024 == 0) {
            do {
                x = (char)w;
                y = (short)(w >> 8);
                ang = x - a0;
                z = (short)(w >> 24);
                d = r0 - z;
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                sv->vy = y;
                title_0c760(sv);
                title_0c7b0();
                top = c[0] + ((x * (c[1] - c[0])) >> 6);
                *(unsigned long *)&sv->vz = g_mesh_colors_6f4e8[0][(top + (((c[2] + ((x * (c[3] - c[2])) >> 6)) - top) * (0x20 - y) >> 6)) >> 2];
                title_0c810(sv);
                w = *stream++;
                sv++;
            } while (--count);
        } else {
            do {
                x = (char)w;
                ang = 0x40 - x - a0;
                z = (short)(w >> 24);
                y = (short)(w >> 8);
                d = r0 - z;
                sv->vx = (short)((g_sine_table_70f34[ang & 0xfff] * d) >> 12);
                sv->vz = (short)((g_sine_table_70f34[(ang - 0x400) & 0xfff] * d) >> 12);
                sv->vy = y;
                title_0c760(sv);
                title_0c7b0();
                top = c[1] + ((x * (c[0] - c[1])) >> 6);
                *(unsigned long *)&sv->vz = g_mesh_colors_6f4e8[0][(top + (((c[3] + ((x * (c[2] - c[3])) >> 6)) - top) * (0x20 - y) >> 6)) >> 2];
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

/* Ordinary unsigned intermediates specify the x86 low32 arithmetic. */
static __inline long add32(long a, long b) { return (long)((u32)a + (u32)b); }
static __inline long sub32(long a, long b) { return (long)((u32)a - (u32)b); }
static __inline long mul32(long a, long b) { return (long)((u32)a * (u32)b); }
static __inline long shift32(long a, int n) { return (long)((u32)a << n); }
static __inline long neg32(long a) { return (long)(0UL - (u32)a); }
static __inline long actor_long(const u8 *p, int off) { return *(const long *)(p + off); }
static __inline long actor_coord(const u8 *p, int off)
{ return (long)(short)(actor_long(p, off) >> 16); }

static __inline int camera_step(const u16 *table, long distance)
{
    u16 magnitude;
    int index;
    if (distance < 0) distance = neg32(distance);
    magnitude = (u16)distance;
    index = 1;
    if (table[0] < magnitude)
        /* Native pointer advances after every read, including the last one. */
        while (table[index++] < magnitude) {}
    return index - 1;
}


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
extern unsigned short g_camera_flags_70d10;
extern short g_element_width_70d14;
extern long g_camera_z_base_70d1c;
extern long *g_rebuilt_row_pointers_70dcc[16];
extern short g_rebuilt_row_offsets_70e0c[32];
extern char g_group_count_70ece;
extern CellRef *g_header_pointer_70d54;
extern MeshChild *g_header_pointer_70d58;
void dispatch_engine_2c9d0(long x, long y);
void dispatch_engine_2c9f0(long focal);

void __cdecl dispatch_local_2f840(void)
{
    long actor_z, row, column, layer, row_start, packed, key;
    long angle, initial_angle, base_x, base_y, phase, offset;
    long sine, cosine, z_shift, x_shift, screen_x, screen_y;
    u8 *descriptor, *row_data;
    short *trig;
    short field;
    u32 flags;
    u8 *actor;

    actor = (u8 *)g_frame_global_734f4;
    actor_z = actor_long(actor, 8) >> 16;
    column = actor_long(actor, 4) >> 16;
    layer = add32((long)(short)actor_z, 0x40) >> 7;
    row = g_camera_x_70ca0 >> 6;
    column = (long)(short)column >> 6;
    if (layer < 0) layer = 0;
    else if (layer > (int)(s8)g_group_count_70ece - 1)
        layer = (int)(s8)g_group_count_70ece - 1;
    row_start = (long)(short)g_rebuilt_row_offsets_70e0c[layer + 16];
    row = sub32(row, row_start);
    if (row < 0) row = 0;
    else if (row > (long)(short)g_rebuilt_row_offsets_70e0c[layer] - 1)
        row = (long)(short)g_rebuilt_row_offsets_70e0c[layer] - 1;
    if (column < 0) column = 0;
    else if (column > (long)g_element_width_70d14 - 1)
        column = (long)g_element_width_70d14 - 1;
    key = *(long *)((u8 *)g_rebuilt_row_pointers_70dcc[layer] +
        mul32(add32(mul32(row, (long)g_element_width_70d14), column), 4));
    row = add32(row, row_start);
    key = (key >> 11) & 0x1fff;
    row_data = (u8 *)g_header_pointer_70d54;
    descriptor = (u8 *)g_header_pointer_70d58 +
        shift32((long)*(u16 *)(row_data + key * 4), 4);
    packed = *(long *)(descriptor + 8);
    initial_angle = (long)(((u32)packed >> 24) << 4);
    angle = packed & 0xfff;
    offset = g_mode_table_value_70d00 ? 0x20 : 0;
    phase = g_camera_x_70ca0 & 0x3f;
    angle = sub32(angle, initial_angle);
    angle = shift32(angle, 20) >> 20;
    angle = add32(mul32(angle, phase) >> 6, offset);
    angle = add32(angle, initial_angle) & 0xfff;
    base_x = *(long *)descriptor;
    base_y = *(long *)(descriptor + 4);
    field = *(short *)(descriptor + 0xe);
    trig = g_sine_table_70f34;
    if (!((u16)field & 0xc000)) {
        row = shift32(sub32(row, field & 0x3fff), 6);
        base_x = add32(base_x, mul32((long)trig[packed & 0xfff], row));
        base_y = add32(base_y, mul32((long)trig[sub32(packed & 0xfff, 0x400) & 0xfff], row));
    }
    sine = (long)trig[angle & 0xfff];
    cosine = (long)trig[sub32(angle, 0x400) & 0xfff];
    base_x = add32(base_x, mul32(sine, phase));
    base_y = add32(base_y, mul32(cosine, phase));
    actor_z = sub32(actor_z, g_camera_z_base_70d1c);
    initial_angle = add32(g_camera_angle_y_70cd4, 0x400);
    z_shift = mul32(sub32(0x1000, (long)trig[sub32(initial_angle, 0x400) & 0xfff]), actor_z) >> 6;
    x_shift = mul32((long)trig[initial_angle & 0xfff], actor_z) >> 6;
    flags = g_camera_flags_70d10;
    if ((u8)flags & 0x10) {
        actor = (u8 *)g_frame_global_734f4;
        row = sub32(g_camera_x_70ca0, actor_long(actor, 0) >> 16);
        z_shift = sub32(z_shift, mul32((long)trig[sub32(g_camera_angle_y_70cd4, 0x400) & 0xfff], row) >> 6);
        x_shift = sub32(x_shift, mul32(sub32(0x1000, (long)trig[g_camera_angle_y_70cd4 & 0xfff]), row) >> 6);
    }
    base_x = add32(base_x, sub32(mul32(x_shift, sine), mul32(z_shift, cosine)) >> 6);
    base_y = add32(base_y, add32(mul32(x_shift, cosine), mul32(z_shift, sine)) >> 6);
    x_shift = g_camera_offset_x_70cb8 >> 10;
    z_shift = g_camera_offset_z_70cc0 >> 10;
    base_x = add32(base_x, sub32(mul32(x_shift, sine), mul32(z_shift, cosine)) >> 6);
    base_y = add32(base_y, add32(mul32(x_shift, cosine), mul32(z_shift, sine)) >> 6);
    g_render_transform_70c60[0] = base_x;
    g_render_transform_70c60[2] = base_y;
    g_render_transform_70c60[1] = add32((long)(short)(g_camera_offset_y_70cbc >> 16), g_camera_y_70ca4);
    if (angle == 1) angle = 0;
    g_render_transform_70c60[3] = g_camera_angle_x_70cd0;
    g_render_transform_70c60[4] = sub32(g_camera_angle_y_70cd4, angle);
    g_render_transform_70c60[7] = add32(sub32(g_camera_y_70ca4, 0x20) >> 6, 2);
    screen_y = g_camera_center_y_70ce0;
    screen_x = g_camera_center_x_70cdc;
    g_render_transform_70c60[6] = sub32(g_camera_x_70ca0, 0x20) >> 6;
    dispatch_engine_2c9d0((u32)screen_x, (u32)screen_y);
    dispatch_engine_2c9f0((u32)g_camera_focal_70ce4);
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

void __cdecl dispatch_local_2fb70(void)
{
    long x, delta, step, value, scale;
    int index, bounded;
    u32 flags;
    u8 *actor;
    /* 20ea0 writes seven WORDs for every nonzero mode, including 0x18. */
    short bounds[7];

    g_camera_prior_y_70cc8 = g_camera_y_70ca4;
    x = g_camera_x_70ca0;
    g_camera_prior_x_70cc4 = x;
    bounded = 0;
    if ((u8)g_camera_flags_70d10 & 0x80) {
        bounded = dispatch_local_20ea0(bounds,
            (int)(s8)g_camera_bounds_id_70cff, 0x18, x);
        x = g_camera_x_70ca0;
    }

    index = 0;
    if ((int)(s8)g_camera_iterations_70cfd > 0) {
        flags = g_camera_flags_70d10;
        actor = (u8 *)g_frame_global_734f4;
        do {
            flags = g_camera_flags_70d10;
            if (!(flags & 0x100)) {
                if ((u8)flags & 2) {
                    delta = sub32(actor_coord(actor, 0), x);
                    if (flags & 1) delta = shift32(delta, 20) >> 20;
                    delta = add32(delta, g_camera_center_x_70cdc);
                    delta = sub32(shift32(delta, 1), 0x140);
                    if (flags & 1) delta = shift32(delta, 19) >> 19;
                    value = (long)g_camera_adjust_x_70d02;
                    if (actor[0x94] == 0) value = neg32(value);
                    delta = sub32(delta, value);
                    step = camera_step(g_camera_threshold_x_5e058, delta);
                    if (flags & 1) {
                        x = delta > 0 ? add32(x, step) : sub32(x, step);
                        x = (long)(((u32)sub32(x, 0x80) & 0xfffUL) + 0x80UL);
                        g_camera_x_70ca0 = x;
                    } else if (step != 0) {
                        if (delta > 0) {
                            x = add32(x, step);
                            g_camera_x_70ca0 = x;
                            if (x <= (long)g_frame_global_70cec) goto camera_z;
                            x = (long)g_frame_global_70cec;
                        } else {
                            x = sub32(x, step);
                            g_camera_x_70ca0 = x;
                            if (x >= (long)g_frame_global_70ce8) goto camera_z;
                            x = (long)g_frame_global_70ce8;
                        }
                        g_camera_x_70ca0 = x;
                    }
                } else {
                    x = actor_coord(actor, 0);
                    g_camera_x_70ca0 = x;
                    if (x > (long)g_frame_global_70cec)
                        x = (long)g_frame_global_70cec;
                    else if (x < (long)g_frame_global_70ce8)
                        x = (long)g_frame_global_70ce8;
                    g_camera_x_70ca0 = x;
                }
            }
camera_z:
            if ((u8)g_camera_flags_70d10 & 8) {
                delta = sub32(actor_coord(actor, 8), g_camera_z_70ca8);
                delta = sub32(add32(delta, g_camera_z_offset_70d18),
                              g_camera_focal_70ce4);
                delta = add32(shift32(delta, 1), (long)g_camera_adjust_z_70d06);
                step = camera_step(g_camera_threshold_z_5e0a8, delta);
                value = g_camera_z_70ca8;
                if (step != 0)
                    value = delta > 0 ? add32(value, step) : sub32(value, step);
                g_camera_z_70ca8 = value;
                /* Native TEST step,(index>0), not step!=0 && index>0. */
                if (((u32)step & (u32)(index > 0)) != 0) goto next_iteration;
            } else {
                value = sub32(add32(actor_coord(actor, 8), g_camera_z_offset_70d18),
                              g_camera_focal_70ce4);
                g_camera_z_70ca8 = value;
            }

            flags = g_camera_flags_70d10;
            if (!(flags & 0x200)) {
                if ((u8)flags & 4) {
                    value = g_camera_y_70ca4;
                    delta = sub32(actor_coord(actor, 4), value);
                    delta = add32(delta, g_camera_center_y_70ce0);
                    delta = sub32(shift32(delta, 1), 0x168);
                    if ((u8)g_camera_flags_70d10 & 0x40) {
                        short depth;
                        depth = *(short *)(actor + 0xe);
                        if (depth < g_camera_depth_low_70d0c) {
                            scale = shift32(add32(sub32(g_camera_depth_low_70d0c, depth), 0x10), 4);
                            if (scale > 0x200) scale = 0x200;
                            delta = mul32(scale, delta) >> 8;
                        }
                        if (depth > g_camera_depth_high_70d0e) {
                            scale = shift32(add32(sub32(depth, g_camera_depth_high_70d0e), 0x10), 4);
                            if (scale > 0x200) scale = 0x200;
                            delta = mul32(scale, delta) >> 8;
                        }
                    }
                    delta = add32(delta, (long)g_camera_adjust_y_70d04);
                    step = camera_step(g_camera_threshold_y_5e080, delta);
                    if (step != 0) {
                        if (delta > 0) {
                            value = add32(value, step);
                            scale = sub32(shift32((long)g_element_width_70d14, 6), 0x40);
                            if (value > scale) value = scale;
                        } else {
                            value = sub32(value, step);
                            if (value < 0x7c) value = 0x7c;
                        }
                    }
                } else {
                    value = actor_coord(actor, 4);
                    if (!bounded) {
                        scale = sub32(shift32((long)g_element_width_70d14, 6), 0x40);
                        if (value > scale) value = scale;
                    }
                }
                if (bounded) {
                    if (value < (long)bounds[0]) value = (long)bounds[0];
                    else if (value > (long)bounds[2]) value = (long)bounds[2];
                }
                g_camera_y_70ca4 = value;
            }
next_iteration:
            ++index;
        } while (index < (int)(s8)g_camera_iterations_70cfd);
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
extern short g_pipeline_word_71c5c;
extern short g_pipeline_word_71bc4;
extern unsigned long g_pipeline_dword_71840;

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
