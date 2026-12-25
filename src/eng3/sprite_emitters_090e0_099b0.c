/* ENG3 native sprite emitters. TITLE twins supply measured field views;
 * native ENG3 operands select the masked depth, frame base and sine table.
 * No stream, cell, primitive-pool or ordering-table capacity is inferred.
 * The names are those of the TITLE and ENG1 twins; ENG3 0x90e0, 0x9420, 0x9740, 0x99b0. */
/* Measured VC5 compiler steering: this context gives the original commutative orders in the four functions.
 * The original include choices are unknown. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <time.h>
#include <assert.h>
#include "../title/title_screen.h"
typedef struct TitlePrim {
    struct TitlePrim *next_000;
    unsigned long tex_004;
    unsigned long xy_008;
    unsigned short w_00c;
    unsigned short w_00e;
    unsigned long xy_010;
    unsigned short w_014;
    unsigned short w_016;
    unsigned long xy_018;
    unsigned short w_01c;
    unsigned short unknown_01e;
    unsigned long xy_020;
    unsigned short w_024;
    unsigned short unknown_026;
} TitlePrim;

typedef struct TitleCell {
    unsigned short mask_00, w_02, next_04[4];
} TitleCell;
typedef struct TitleTile {
    unsigned long *next_000;
    unsigned char r0, g0, b0, code;
    unsigned long xy_008;
} TitleTile;
typedef struct Eng3Buffer Eng3Buffer;
extern Eng3Buffer *g_eng3_frame_41448;
extern TitleTile *g_eng3_prim_43164;
extern signed char g_264f8[];
extern TitleCell g_render_cells[256];
extern short g_eng3_sine_38688[];
extern unsigned long eng3_23b00(TitleObject *);

static __inline unsigned long sprite_xy(int x, int y)
{
    return (x & 0xffff) + ((unsigned long)y << 16);
}

static __inline unsigned short sprite_uv(unsigned int u, unsigned int v)
{
    return (unsigned char)u + (v << 8);
}

static __inline int sprite_sin2(int angle)
{
    return g_eng3_sine_38688[angle & 0x3ff] * 2;
}

void title_03100(unsigned char *stream, TitleObject *obj, unsigned char count)
{
    unsigned long tex;
    unsigned long flags;
    int d;
    int x0;
    int y0;
    unsigned short cell;
    unsigned char hb;
    unsigned long mode;
    unsigned short clut;
    unsigned long *ot;
    TitlePrim *prim;
    unsigned char u;
    unsigned char v;
    int w;
    int h;
    int x;
    unsigned long y;
    unsigned int off;

    tex = eng3_23b00(obj);
    flags = obj->unknown_054;
    d = *(signed char *)stream++;
    if (flags & 0x10)
        d = -d;
    x0 = obj->unknown_00c + d;
    y0 = obj->unknown_00e + *(signed char *)stream++;
    cell = obj->unknown_046;
    mode = (flags & 3) << 5;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    hb = *stream++;
    ot = (unsigned long *)((unsigned char *)g_eng3_frame_41448 + (0x820 - (obj->unknown_010 & ~3)) * 4);
    prim = (TitlePrim *)g_eng3_prim_43164;
    do {
        v = ((cell >> 4) * 2u + (g_264f8[cell & 15] >> 1)) << 4;
        u = ((cell >> 8) * 2 + (g_264f8[cell & 15] & 1)) << 4;
        if (hb & 0x80) {
            u += (hb & 15) << 3;
            v += (hb >> 1) & 0x38;
        }
        w = (*(signed char *)stream & 15) << 3;
        h = (*(signed char *)stream >> 1) & ~7;
        stream++;
        x = *(signed char *)stream++ * 2;
        y = *(signed char *)stream++ * 2;
        y += y0;
        /* Measured VC5 steering: the word test lets C2 hoist the flip bit
           while keeping the original flags register across setup. */
        if ((unsigned short)(flags & 0x10)) {
            int near_x;
            x = x0 - x;
            near_x = x & 0xffff;
            prim->xy_008 = (y << 16) + near_x;
            x -= w;
            prim->xy_010 = (y << 16) + (x & 0xffff);
            y = (y + h) << 16;
            prim->xy_018 = near_x + y;
            prim->xy_020 = (x & 0xffff) + y;
            if (u == 0) {
                u = 1;
                w--;
            }
            if (v + h == 0x100)
                h--;
            prim->w_00c = (unsigned char)(u - 1) + (v << 8);
            prim->w_014 = (unsigned char)(u + w - 1) + (v << 8);
            prim->w_01c = (unsigned char)(u - 1) + ((v + (unsigned int)h) << 8);
            prim->w_024 = (unsigned char)(u + w - 1) + ((v + (unsigned int)h) << 8);
        } else {
            int far_x;
            prim->xy_008 = (y << 16) + ((x + x0) & 0xffff);
            far_x = (x + w + x0) & 0xffff;
            prim->xy_010 = (y << 16) + far_x;
            y = (y + h) << 16;
            prim->xy_018 = ((x + x0) & 0xffff) + y;
            prim->xy_020 = far_x + y;
            if (u + w == 0x100)
                w--;
            if (v + h == 0x100)
                h--;
            prim->w_00c = u + (v << 8);
            prim->w_014 = (unsigned char)(u + w) + (v << 8);
            prim->w_01c = u + ((v + (unsigned int)h) << 8);
            prim->w_024 = (unsigned char)(u + w) + ((v + (unsigned int)h) << 8);
        }
        off = (cell >> 4) * sizeof(TitleCell);
        prim->w_016 = ((TitleCell *)((char *)g_render_cells + off))->w_02 | mode;
        prim->tex_004 = tex;
        prim->w_00e = clut;
        prim->next_000 = (TitlePrim *)*ot;
        *ot = (unsigned long)prim;
        prim++;
        if (!((hb = *stream++) & 0x80))
            cell = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[cell & 15]];
    } while (--count != 0);
    g_eng3_prim_43164 = (TitleTile *)prim;
}

void title_03420(unsigned char *stream, TitleObject *obj, unsigned char count)
{
    unsigned long tex;
    unsigned long *bucket;
    unsigned long flags;
    int dx;
    int h;
    unsigned short cell;
    unsigned long attr;
    int angle;
    unsigned short clut;
    int x0;
    int y0;
    TitlePrim *prim;
    int g;
    unsigned int k;
    int w;
    unsigned int u;
    unsigned int v;
    int xb;
    int xa;
    int ya;
    int yb;
    int size;
    int sin2;
    unsigned char hb;
    int cos2;
    unsigned int off;

    tex = eng3_23b00(obj);
    flags = obj->unknown_054;
    dx = (signed char)*stream++;
    x0 = obj->unknown_00c + ((flags & 0x10) ? -dx : dx);
    y0 = obj->unknown_00e + (signed char)*stream++;
    cell = obj->unknown_046;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    hb = *stream++;
    angle = (short)obj->unknown_074;
    sin2 = sprite_sin2(angle);
    cos2 = sprite_sin2(angle + 0x100);
    attr = (flags & 3) << 5;
    bucket = (unsigned long *)((unsigned char *)g_eng3_frame_41448 + (0x820 - (obj->unknown_010 & ~3)) * 4);
    prim = (TitlePrim *)g_eng3_prim_43164;
    do {
        g = g_264f8[cell & 15];
        k = cell >> 4;
        v = (k * 2 + (g >> 1)) << 4;
        u = ((cell >> 8) * 2 + (g & 1)) << 4;
        if (hb & 0x80) {
            u += (hb & 15) * 8;
            v += (hb >> 1) & 0x38;
        }
        size = *(signed char *)stream;
        w = (size & 15) << 3;
        h = (size >> 1) & ~7;
        stream++;
        prim->w_00c = (unsigned char)u + (v << 8);
        prim->w_014 = (unsigned char)(u + w - 1) + (v << 8);
        prim->w_01c = (unsigned char)u + ((v + h - 1) << 8);
        prim->w_024 = (unsigned char)(u + w - 1) + ((v + h - 1) << 8);
        if ((unsigned short)(flags & 0x10)) {
            xa = -(signed char)*stream++ * 2;
            xb = xa - w;
        } else {
            xa = (signed char)*stream++ * 2;
            xb = xa + w;
        }
        ya = (signed char)*stream++ * 2;
        yb = ya + h;
        prim->xy_008 = ((unsigned long)(((sin2 * xa + cos2 * ya) >> 16) + y0) << 16) + (unsigned short)(((cos2 * xa - sin2 * ya) >> 16) + x0);
        prim->xy_010 = ((unsigned long)(((sin2 * xb + cos2 * ya) >> 16) + y0) << 16) + (unsigned short)(((cos2 * xb - sin2 * ya) >> 16) + x0);
        prim->xy_018 = ((unsigned long)(((sin2 * xa + cos2 * yb) >> 16) + y0) << 16) + (unsigned short)(((cos2 * xa - sin2 * yb) >> 16) + x0);
        prim->xy_020 = ((unsigned long)(((sin2 * xb + cos2 * yb) >> 16) + y0) << 16) + (unsigned short)(((cos2 * xb - sin2 * yb) >> 16) + x0);
        off = k * sizeof(TitleCell);
        prim->w_016 = ((TitleCell *)((char *)g_render_cells + off))->w_02 | attr;
        prim->tex_004 = tex;
        prim->next_000 = (TitlePrim *)*bucket;
        *bucket = (unsigned long)prim;
        prim->w_00e = clut;
        prim++;
        if (!((hb = *stream++) & 0x80))
            cell = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[cell & 15]];
    } while (--count);
    g_eng3_prim_43164 = (TitleTile *)prim;
}

void title_03740(unsigned char *stream, TitleObject *obj, unsigned char count, int sx, int sy)
{
    unsigned long tex;
    unsigned long flags;
    int d;
    int x0;
    int y0;
    unsigned short cell;
    unsigned char hb;
    unsigned long mode;
    unsigned short clut;
    unsigned long *ot;
    TitlePrim *prim;
    unsigned int k;
    int g;
    int size;
    int w;
    int h;
    unsigned int u;
    unsigned int v;
    int xa;
    int xb;
    int y;
    int y2;
    unsigned int off;

    tex = eng3_23b00(obj);
    flags = obj->unknown_054;
    d = sx * *(signed char *)stream++ >> 8;
    x0 = obj->unknown_00c + ((flags & 0x10) ? -d : d);
    y0 = obj->unknown_00e + (sy * *(signed char *)stream++ >> 8);
    cell = obj->unknown_046;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    hb = *stream++;
    mode = (flags & 3) << 5;
    prim = (TitlePrim *)g_eng3_prim_43164;
    ot = (unsigned long *)((unsigned char *)g_eng3_frame_41448 + (0x820 - (obj->unknown_010 & ~3)) * 4);
    do {
        g = g_264f8[cell & 15];
        k = cell >> 4;
        v = (k * 2 + (g >> 1)) << 4;
        u = ((cell >> 8) * 2 + (g & 1)) << 4;
        if (hb & 0x80) {
            u += (hb & 15) * 8;
            v += (hb >> 1) & 0x38;
        }
        size = *(signed char *)stream;
        w = (size & 15) << 3;
        h = (size >> 1) & ~7;
        stream++;
        prim->w_00c = (unsigned char)u + (v << 8);
        prim->w_014 = (unsigned char)(u + w - 1) + (v << 8);
        prim->w_01c = (unsigned char)u + ((v + h - 1) << 8);
        prim->w_024 = (unsigned char)(u + w - 1) + ((v + h - 1) << 8);
        if ((unsigned short)(flags & 0x10)) {
            xa = -*(signed char *)stream++ * 2;
            xb = xa - w;
        } else {
            xa = *(signed char *)stream++ * 2;
            xb = xa + w;
        }
        y = *(signed char *)stream++ * 2;
        y2 = y + h;
        prim->xy_008 = ((unsigned long)((y * sy >> 8) + y0) << 16) + (unsigned short)((xa * sx >> 8) + x0);
        prim->xy_010 = ((unsigned long)((y * sy >> 8) + y0) << 16) + (unsigned short)((xb * sx >> 8) + x0);
        prim->xy_018 = ((unsigned long)((y2 * sy >> 8) + y0) << 16) + (unsigned short)((xa * sx >> 8) + x0);
        prim->xy_020 = ((unsigned long)((y2 * sy >> 8) + y0) << 16) + (unsigned short)((xb * sx >> 8) + x0);
        off = k * sizeof(TitleCell);
        prim->w_016 = ((TitleCell *)((char *)g_render_cells + off))->w_02 | mode;
        prim->tex_004 = tex;
        prim->w_00e = clut;
        prim->next_000 = (TitlePrim *)*ot;
        *ot = (unsigned long)prim;
        prim++;
        if (!((hb = *stream++) & 0x80))
            cell = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[cell & 15]];
    } while (--count != 0);
    g_eng3_prim_43164 = (TitleTile *)prim;
}

void title_039b0(unsigned char *stream, TitleObject *obj, unsigned char count, int sx, int sy)
{
    unsigned long tex;
    unsigned long flags;
    int dx;
    int x0;
    int y0;
    unsigned char hb;
    unsigned short cell;
    unsigned long attr;
    unsigned short clut;
    unsigned long *bucket;
    TitlePrim *prim;
    unsigned int k;
    int g;
    int size;
    int w;
    int h;
    unsigned int u;
    unsigned int v;
    int A;
    int Vn;
    int B;
    int W;
    int angle;
    int sin2;
    int cos2;
    int sa;
    int ca;
    int sb;
    int cb;
    int sv;
    int cv;
    int sw;
    int cw;
    unsigned int off;

    tex = eng3_23b00(obj);
    flags = obj->unknown_054;
    dx = (sx * (signed char)*stream++) >> 8;
    x0 = obj->unknown_00c + ((flags & 0x10) ? -dx : dx);
    y0 = ((sy * (signed char)*stream++) >> 8) + obj->unknown_00e;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    cell = obj->unknown_046;
    hb = *stream++;
    angle = (short)obj->unknown_074;
    sin2 = sprite_sin2(angle);
    cos2 = sprite_sin2(angle + 0x100);
    attr = (flags & 3) << 5;
    bucket = (unsigned long *)((unsigned char *)g_eng3_frame_41448 + (0x820 - (obj->unknown_010 & ~3)) * 4);
    prim = (TitlePrim *)g_eng3_prim_43164;
    do {
        g = g_264f8[cell & 15];
        k = cell >> 4;
        v = (k * 2 + (g >> 1)) << 4;
        u = ((cell >> 8) * 2 + (g & 1)) << 4;
        if (hb & 0x80) {
            u += (hb & 15) * 8;
            v += (hb >> 1) & 0x38;
        }
        size = *(signed char *)stream;
        w = (size & 15) << 3;
        h = (size >> 1) & ~7;
        stream++;
        prim->w_00c = sprite_uv(u, v);
        prim->w_014 = sprite_uv(u + w - 1, v);
        prim->w_01c = sprite_uv(u, v + h - 1);
        prim->w_024 = sprite_uv(u + w - 1, v + h - 1);
        if ((unsigned short)(flags & 0x10)) {
            A = -(signed char)*stream++ * 2;
            Vn = A - w;
        } else {
            A = (signed char)*stream++ * 2;
            Vn = A + w;
        }
        B = (signed char)*stream++ * 2;
        W = h + B;
        A *= sx;
        Vn *= sx;
        A >>= 8;
        sa = sin2 * A;
        ca = cos2 * A;
        B *= sy;
        W *= sy;
        B >>= 8;
        sb = -(sin2 * B);
        cb = cos2 * B;
        Vn >>= 8;
        sv = sin2 * Vn;
        cv = cos2 * Vn;
        W >>= 8;
        sw = -(sin2 * W);
        cw = cos2 * W;
        prim->xy_008 = sprite_xy(((sb + ca) >> 16) + x0, ((cb + sa) >> 16) + y0);
        prim->xy_010 = sprite_xy(((cv + sb) >> 16) + x0, ((sv + cb) >> 16) + y0);
        prim->xy_018 = sprite_xy(((sw + ca) >> 16) + x0, ((sa + cw) >> 16) + y0);
        prim->xy_020 = sprite_xy(((sw + cv) >> 16) + x0, ((sv + cw) >> 16) + y0);
        off = k * sizeof(TitleCell);
        prim->w_016 = ((TitleCell *)((char *)g_render_cells + off))->w_02 | attr;
        prim->tex_004 = tex;
        prim->w_00e = clut;
        prim->next_000 = (TitlePrim *)*bucket;
        *bucket = (unsigned long)prim;
        prim++;
        if (!((hb = *stream++) & 0x80))
            cell = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[cell & 15]];
    } while (--count);
    g_eng3_prim_43164 = (TitleTile *)prim;
}
