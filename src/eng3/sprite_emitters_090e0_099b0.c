/* ENG3 native sprite emitters. TITLE twins supply measured field views;
 * native ENG3 operands select the masked depth, frame base and sine table.
 * No stream, cell, primitive-pool or ordering-table capacity is inferred. */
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
typedef struct Eng3SpriteCell {
    unsigned short mask00, w02, next04[4];
} Eng3SpriteCell;
extern Eng3SpriteCell g_eng3_sprite_cells_42560[256];
extern short g_eng3_sine_38688[];
extern unsigned long eng3_23b00(TitleObject *);

void eng3_90e0(unsigned char *stream, TitleObject *obj, unsigned char count)
{
    unsigned long tex;
    unsigned long flags;
    int d;
    int x0;
    int y0;
    unsigned short cell;
    unsigned char hb;
    unsigned char flag;
    unsigned long mode;
    unsigned short clut;
    unsigned long *ot;
    unsigned short flip;
    TitlePrim *prim;
    signed char *quad;
    unsigned char u;
    unsigned char v;
    int w;
    int h;
    int x;
    int y;
    int xa;
    int xb;
    unsigned int off;

    tex = eng3_23b00(obj);
    flags = obj->unknown_054;
    d = *(signed char *)stream++;
    if (flags & 0x10)
        d = -d;
    x0 = obj->unknown_00c + d;
    y0 = obj->unknown_00e + *(signed char *)stream++;
    hb = *stream++;
    cell = obj->unknown_046;
    mode = (flags & 3) << 5;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    flag = hb & 0x80;
    ot = (unsigned long *)((unsigned char *)g_eng3_frame_41448 + (0x820 - (obj->unknown_010 & ~3)) * 4);
    flip = flags & 0x10;
    prim = (TitlePrim *)g_eng3_prim_43164;
    do {
        quad = &g_264f8[cell & 15];
        v = ((cell >> 4) * 2 + (*quad >> 1)) << 4;
        u = ((cell >> 8) * 2 + (*quad & 1)) << 4;
        if (flag) {
            u += (hb & 15) << 3;
            v += (hb >> 1) & 0x38;
        }
        w = (*(signed char *)stream & 15) << 3;
        h = (*(signed char *)stream >> 1) & ~7;
        stream++;
        x = *(signed char *)stream++ * 2;
        y = *(signed char *)stream++ * 2;
        y += y0;
        if (flip) {
            xa = (x0 - x) & 0xffff;
            prim->xy_008 = ((unsigned long)y << 16) + xa;
            xb = (x0 - w - x) & 0xffff;
            prim->xy_010 = ((unsigned long)y << 16) + xb;
            y = (unsigned long)(y + h) << 16;
            prim->xy_018 = xa + y;
            prim->xy_020 = y + xb;
            if (u == 0) {
                u = 1;
                w--;
            }
            if (v + h == 0x100)
                h--;
            prim->w_014 = (unsigned char)(u + w - 1) + (v << 8);
            prim->w_00c = (unsigned char)(u - 1) + (v << 8);
            prim->w_01c = (unsigned char)(u - 1) + ((v + h) << 8);
            prim->w_024 = (unsigned char)(u + w - 1) + ((v + h) << 8);
        } else {
            xa = (x + x0) & 0xffff;
            prim->xy_008 = ((unsigned long)y << 16) + xa;
            xb = (x + w + x0) & 0xffff;
            prim->xy_010 = ((unsigned long)y << 16) + xb;
            y = (unsigned long)(y + h) << 16;
            prim->xy_018 = xa + y;
            prim->xy_020 = xb + y;
            if (u + w == 0x100)
                w--;
            if (v + h == 0x100)
                h--;
            prim->w_014 = (unsigned char)(u + w) + (v << 8);
            prim->w_00c = u + (v << 8);
            prim->w_01c = u + ((v + h) << 8);
            prim->w_024 = (unsigned char)(u + w) + ((v + h) << 8);
        }
        off = (cell >> 4) * sizeof(TitleCell);
        prim->w_016 = ((TitleCell *)((char *)g_eng3_sprite_cells_42560 + off))->w_02 | mode;
        prim->tex_004 = tex;
        prim->w_00e = clut;
        prim->next_000 = (TitlePrim *)*ot;
        *ot = (unsigned long)prim;
        hb = *stream;
        prim++;
        flag = hb & 0x80;
        stream++;
        if (!flag)
            cell = ((TitleCell *)((char *)g_eng3_sprite_cells_42560 + off))->next_04[*quad];
    } while (--count != 0);
    g_eng3_prim_43164 = (TitleTile *)prim;
}

void eng3_9420(unsigned char *stream, TitleObject *obj, unsigned char count)
{
    unsigned long tex;
    unsigned long flags;
    int dx;
    int x0;
    int y0;
    unsigned char hb;
    unsigned char flag;
    unsigned short cell;
    unsigned long attr;
    unsigned short clut;
    unsigned long *bucket;
    unsigned short flip;
    TitlePrim *prim;
    unsigned int u;
    unsigned int v;
    signed char *q;
    int g;
    int a;
    int w;
    int h;
    int A;
    int Vn;
    int B;
    int W;
    int sin2;
    int cos2;
    unsigned int off;

    tex = eng3_23b00(obj);
    flags = obj->unknown_054;
    dx = (signed char)*stream++;
    if (flags & 0x10)
        dx = -dx;
    x0 = obj->unknown_00c + dx;
    y0 = obj->unknown_00e + (signed char)*stream++;
    cell = obj->unknown_046;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    hb = *stream++;
    flag = hb & 0x80;
    sin2 = g_eng3_sine_38688[(short)obj->unknown_074 & 0x3ff] * 2;
    cos2 = g_eng3_sine_38688[((short)obj->unknown_074 + 0x100) & 0x3ff] * 2;
    attr = (flags & 3) << 5;
    bucket = (unsigned long *)((unsigned char *)g_eng3_frame_41448 + (0x820 - (obj->unknown_010 & ~3)) * 4);
    prim = (TitlePrim *)g_eng3_prim_43164;
    flip = (unsigned short)(flags & 0x10);
    do {
        q = &g_264f8[cell & 0xf];
        g = *q;
        u = ((cell >> 4) * 2 + (g >> 1)) << 4;
        v = ((cell >> 8) * 2 + (g & 1)) << 4;
        if (flag) {
            v += (hb & 0xf) * 8;
            u += (hb >> 1) & 0x38;
        }
        a = (signed char)*stream++;
        w = (a & 0xf) << 3;
        h = (a >> 1) & ~7;
        prim->w_00c = (unsigned char)v + (u << 8);
        prim->w_014 = (unsigned char)(v + w - 1) + (u << 8);
        prim->w_01c = (unsigned char)v + ((u + h + 0xff) << 8);
        prim->w_024 = (unsigned char)(v + w - 1) + ((u + h + 0xff) << 8);
        if (flip) {
            A = -(signed char)*stream++ * 2;
            Vn = A - w;
        } else {
            A = (signed char)*stream++ * 2;
            Vn = A + w;
        }
        B = (signed char)*stream++ * 2;
        W = B + h;
        prim->xy_008 = (unsigned short)(x0 + ((cos2 * A - sin2 * B) >> 16)) + ((y0 + ((sin2 * A + cos2 * B) >> 16)) << 16);
        prim->xy_010 = (unsigned short)(x0 + ((cos2 * Vn - sin2 * B) >> 16)) + ((y0 + ((sin2 * Vn + cos2 * B) >> 16)) << 16);
        prim->xy_018 = (unsigned short)(x0 + ((cos2 * A - sin2 * W) >> 16)) + ((y0 + ((sin2 * A + cos2 * W) >> 16)) << 16);
        prim->xy_020 = (unsigned short)(x0 + ((cos2 * Vn - sin2 * W) >> 16)) + ((y0 + ((sin2 * Vn + cos2 * W) >> 16)) << 16);
        off = (cell >> 4) * sizeof(TitleCell);
        prim->w_016 = ((TitleCell *)((char *)g_eng3_sprite_cells_42560 + off))->w_02 | attr;
        prim->tex_004 = tex;
        prim->next_000 = (TitlePrim *)*bucket;
        *bucket = (unsigned long)prim;
        prim->w_00e = clut;
        hb = *stream;
        prim++;
        flag = hb & 0x80;
        stream++;
        if (!flag)
            cell = ((TitleCell *)((char *)g_eng3_sprite_cells_42560 + off))->next_04[*q];
    } while (--count);
    g_eng3_prim_43164 = (TitleTile *)prim;
}

void eng3_9740(unsigned char *stream, TitleObject *obj, unsigned char count, int sx, int sy)
{
    unsigned long tex;
    unsigned long flags;
    int d;
    int x0;
    int y0;
    unsigned short cell;
    unsigned char hb;
    unsigned char flag;
    unsigned long mode;
    unsigned short clut;
    unsigned long *ot;
    unsigned short flip;
    TitlePrim *prim;
    signed char *quad;
    unsigned int k;
    int g;
    int u;
    int v;
    int w;
    int h;
    int xa;
    int xb;
    int y;
    unsigned short x1;
    unsigned short x2;
    int y1;
    int y2;
    int y3;
    unsigned int off;

    tex = eng3_23b00(obj);
    flags = obj->unknown_054;
    d = sx * *(signed char *)stream++ >> 8;
    if (flags & 0x10)
        d = -d;
    x0 = obj->unknown_00c + d;
    y0 = obj->unknown_00e + (sy * *(signed char *)stream++ >> 8);
    prim = (TitlePrim *)g_eng3_prim_43164;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    hb = *stream++;
    mode = (flags & 3) << 5;
    cell = obj->unknown_046;
    flag = hb & 0x80;
    ot = (unsigned long *)((unsigned char *)g_eng3_frame_41448 + (0x820 - (obj->unknown_010 & ~3)) * 4);
    flip = flags & 0x10;
    do {
        quad = &g_264f8[cell & 15];
        g = *quad;
        k = cell >> 4;
        v = (k * 2 + (g >> 1)) << 4;
        u = ((cell >> 8) * 2 + (g & 1)) << 4;
        if (flag) {
            u += (hb & 15) * 8;
            v += (hb >> 1) & 0x38;
        }
        w = (*(signed char *)stream & 15) << 3;
        h = (*(signed char *)stream >> 1) & ~7;
        stream++;
        prim->w_00c = (unsigned char)u + (v << 8);
        prim->w_014 = (unsigned char)(u + w - 1) + (v << 8);
        prim->w_01c = (unsigned char)u + ((v + h - 1) << 8);
        prim->w_024 = (unsigned char)(u + w - 1) + ((v + h - 1) << 8);
        if (flip) {
            xa = -*(signed char *)stream++ * 2;
            xb = xa - w;
        } else {
            xa = *(signed char *)stream++ * 2;
            xb = xa + w;
        }
        y = *(signed char *)stream++ * 2;
        xa *= sx;
        xb *= sx;
        y2 = (y + h) * sy;
        y *= sy;
        x1 = (xa >> 8) + x0;
        y1 = (y >> 8) + y0;
        prim->xy_008 = ((unsigned long)y1 << 16) + x1;
        x2 = (xb >> 8) + x0;
        prim->xy_010 = ((unsigned long)y1 << 16) + x2;
        y3 = (y2 >> 8) + y0;
        prim->xy_018 = ((unsigned long)y3 << 16) + x1;
        prim->xy_020 = ((unsigned long)y3 << 16) + x2;
        off = k * sizeof(TitleCell);
        prim->w_016 = ((TitleCell *)((char *)g_eng3_sprite_cells_42560 + off))->w_02 | mode;
        prim->tex_004 = tex;
        prim->w_00e = clut;
        prim->next_000 = (TitlePrim *)*ot;
        *ot = (unsigned long)prim;
        hb = *stream;
        prim++;
        flag = hb & 0x80;
        stream++;
        if (!flag)
            cell = ((TitleCell *)((char *)g_eng3_sprite_cells_42560 + off))->next_04[*quad];
    } while (--count != 0);
    g_eng3_prim_43164 = (TitleTile *)prim;
}

void eng3_99b0(unsigned char *stream, TitleObject *obj, unsigned char count, int sx, int sy)
{
    unsigned long tex;
    unsigned long flags;
    int dx;
    int x0;
    int y0;
    unsigned char hb;
    unsigned char flag;
    unsigned short cell;
    unsigned long attr;
    unsigned short clut;
    unsigned long *bucket;
    unsigned short flip;
    TitlePrim *prim;
    unsigned int u;
    unsigned int v;
    signed char *q;
    int g;
    int a;
    int w;
    int h;
    int A;
    int Vn;
    int B;
    int W;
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
    if (flags & 0x10)
        dx = -dx;
    x0 = obj->unknown_00c + dx;
    y0 = ((sy * (signed char)*stream) >> 8) + obj->unknown_00e;
    hb = stream[1];
    cos2 = g_eng3_sine_38688[((short)obj->unknown_074 + 0x100) & 0x3ff] * 2;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    attr = (flags & 3) << 5;
    bucket = (unsigned long *)((unsigned char *)g_eng3_frame_41448 + (0x820 - (obj->unknown_010 & ~3)) * 4);
    stream += 2;
    sin2 = g_eng3_sine_38688[(short)obj->unknown_074 & 0x3ff] * 2;
    flag = hb & 0x80;
    flip = (unsigned short)(flags & 0x10);
    prim = (TitlePrim *)g_eng3_prim_43164;
    cell = obj->unknown_046;
    do {
        q = &g_264f8[cell & 0xf];
        g = *q;
        v = ((cell >> 8) * 2 + (g & 1)) << 4;
        u = ((cell >> 4) * 2 + (g >> 1)) << 4;
        if (flag) {
            v += (hb & 0xf) * 8;
            u += (hb >> 1) & 0x38;
        }
        a = (signed char)*stream++;
        w = (a & 0xf) << 3;
        h = (a >> 1) & ~7;
        prim->w_00c = (unsigned char)v + (u << 8);
        prim->w_014 = (unsigned char)(v + w - 1) + (u << 8);
        prim->w_01c = (unsigned char)v + ((u + h + 0xff) << 8);
        prim->w_024 = (unsigned char)(v + w - 1) + ((u + h + 0xff) << 8);
        if (flip) {
            A = -(signed char)*stream++ * 2;
            Vn = A - w;
        } else {
            A = (signed char)*stream++ * 2;
            Vn = A + w;
        }
        A *= sx;
        Vn *= sx;
        A >>= 8;
        sa = sin2 * A;
        ca = cos2 * A;
        B = (signed char)*stream++ * 2;
        W = h + B;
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
        prim->xy_008 = (unsigned short)(((sb + ca) >> 16) + x0) + ((((cb + sa) >> 16) + y0) << 16);
        prim->xy_010 = (unsigned short)(((cv + sb) >> 16) + x0) + ((((sv + cb) >> 16) + y0) << 16);
        prim->xy_018 = (unsigned short)(((sw + ca) >> 16) + x0) + ((((sa + cw) >> 16) + y0) << 16);
        prim->xy_020 = (unsigned short)(((sw + cv) >> 16) + x0) + ((((sv + cw) >> 16) + y0) << 16);
        off = (cell >> 4) * sizeof(TitleCell);
        prim->w_016 = ((TitleCell *)((char *)g_eng3_sprite_cells_42560 + off))->w_02 | attr;
        prim->tex_004 = tex;
        prim->w_00e = clut;
        prim->next_000 = (TitlePrim *)*bucket;
        *bucket = (unsigned long)prim;
        hb = *stream;
        prim++;
        flag = hb & 0x80;
        stream++;
        if (!flag)
            cell = ((TitleCell *)((char *)g_eng3_sprite_cells_42560 + off))->next_04[*q];
    } while (--count);
    g_eng3_prim_43164 = (TitleTile *)prim;
}
