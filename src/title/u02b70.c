/* TITLE.DLL 0x2b70..0x469f: the sprite object (ENG1 0x3cd0.., ENG3 0x8ca0..). Its initialized data are 0x220d0..0x220ff, its
   object zeros 0x29590..0x29d97. The palette cache (u046b0.c) and the resources (u048a0.c) follow it in TITLE only.
   The variables without a value at 0x2d2a0..0x2dfb7 are one group in the order of their names, with the palette cells and
   g_title_frame_loading_slot among those of the sprites. So this file declares them all, as a common header would.
   Measured VC5 compiler steering: <string.h> supplies memset. <wchar.h> and the declarations of the palette cells, which this
   file does not use, keep the operand order of 0x3100, 0x3420, 0x3740, 0x39b0 and 0x3da0. Original include choices are unknown. */
#include <string.h>
#include <wchar.h>
/* The enhanced ENG1 projection supplies the typed scene_notify.h interface as a
   forced include. Historical and ordinary builds do not load that interface. */
#include "title_engine.h"
#include "title_screen.h"
#include "title_slots.h"
#include "title_gpu.h"
#include "title_sprite_view.h"

/* Object passed as the second argument of 0x3420/0x3740/0x39b0/0x3d10. */
/* 40-byte primitive record taken from the pool at g_2df40. */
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

/* Layout-chosen names for the sprite communal group at 2d2a0..2dfb7.
   LINK orders this group by VC5 identifier hash. The two cells initialized
   by the later startup code fall between the draw-list heads here. */
TitlePrim *g_2df40;

unsigned long make_colour(TitleObject *obj);
void title_03100(unsigned char *stream, TitleObject *obj, unsigned char count);
void title_03420(unsigned char *stream, TitleObject *obj, unsigned char count);
void title_03740(unsigned char *stream, TitleObject *obj, unsigned char count, int sx, int sy);
void title_039b0(unsigned char *stream, TitleObject *obj, unsigned char count, int sx, int sy);

int g_display_draw_flag;
extern void (*g_220d0[8])();

#if defined(HERCULES_ENGINE3)
extern int g_camera_focal_70ce4;
#define SPRITE_FOCAL g_camera_focal_70ce4
#else
#define SPRITE_FOCAL g_sprite_view.focal_08
#endif
void title_04470(TitleObject *p, int count, int stride);
int title_189e0(int a);
int title_195f0(TitleObject *p);
void title_01dd0(TitleObject *p, unsigned char *q);
void title_02cc0(TitleObject *p);
void title_02dc0(TitleObject *p);
void title_03050(unsigned char *stream, TitleObject *p, unsigned char count);
unsigned short title_03da0(unsigned char *q, int n, int m);
void title_17f50(unsigned char *stream, TitleObject *p, unsigned char count);
int title_184c0(TitleObject *p, unsigned char *box, int pass);

/* OV10 SprtFRAME. ENG1 3dc6/3e16/3e30, ENG3 8e96/8ee6/8f00,
   TITLE 2eb6/2f06/2f20. The palette table instead stores a count and key. */
struct SprtFRAME { unsigned short Count; unsigned short Index; };
struct TitleTabEntry { unsigned short a_00; unsigned short b_02; };
struct TitleTabEntry g_sprite_clut_cache[32];
unsigned char g_title_palette_dirty;
int g_2df44;
extern TitleRect g_22100;
extern unsigned short g_22108[32];
unsigned char g_default_palette;
extern char *g_2bb24;
unsigned char title_04710(char *p, int b, int c, int d);
unsigned char title_046b0(unsigned short key, unsigned int f);
void title_047d0(int a, int v, int b);
void title_042d0(TitleObject *p);
struct TitleTabEntry *release_actor_token(TitleObject *c);
/* Shared renderer counter; engine startup and sprite_cells_09da0 use it too. */
extern int g_29d94;
int g_sprite_upload_staging;
unsigned short g_cell_uploads[0x20];
void title_0c890(void *p, int n);

extern TitleRect g_220f0[2];
extern int g_29d90;
extern unsigned short g_pool_middle_high_base;
extern unsigned short g_object_normal_split;
extern unsigned short g_title_object_alternate_high_start;
void *g_title_frame_main_pool;
TitleObject *g_sprite_projection_list;
void *g_2df4c;
void *g_2dfa0;
TitleObject *g_2dfa4;
TitleObject *g_objects_800;

void title_02b70(void)
{
    TitleObject *p;
    unsigned long f;

    g_display_draw_flag = 1;
    g_2dfa4 = (TitleObject *)-1;
    g_sprite_projection_list = (TitleObject *)-1;
    g_objects_800 = (TitleObject *)-1;
    title_04470(g_2dfa0, g_title_object_alternate_high_start, 0x94);
    title_04470(g_2df4c, g_pool_middle_high_base, 0xec);
    title_04470(g_title_frame_main_pool, g_object_normal_split, 0x134);
    g_220f0[0].h = 0xf0;
    g_220f0[0].y = (g_title_draw_buffer != g_draw_buffers) * 0x100;
    g_29d94 = 0;
    g_29d90 = 0;
    p = g_sprite_projection_list;
    title_189e0((int)p);
    p = g_2dfa4;
    if (p != (TitleObject *)-1) {
        do {
            f = p->unknown_054;
            if ((f & 0x40000000) == 0x40000000) {
                p->unknown_00c = (short)(p->unknown_000 >> 16);
                p->unknown_00e = (short)(p->unknown_004 >> 16);
                p->unknown_010 = 4;
                title_02dc0(p);
            } else if (f & 0x20000000) {
                g_220d0[p->unknown_023](p);
            } else if (title_195f0(p) == -1) {
                p->unknown_01f |= 8;
            } else {
                title_02cc0(p);
            }
            p = p->unknown_068;
        } while (p != (TitleObject *)-1);
    }
}

#ifndef HERCULES_ENGINE3
void title_02cc0(TitleObject *p)
{
    unsigned long flags;
    unsigned long sel;
    unsigned long saved34;
    unsigned long saved46;

    flags = p->unknown_054;
    sel = flags & 0x10000;
    if (sel) {
        title_01dd0(p, (unsigned char *)&g_title_draw_buffer->ot[TITLE_OT_SIZE - 2] - (p->unknown_010 << 2));
    }
    if ((flags & 0x8000000) && p->unknown_036 != 0) {
        if (!(flags & 0x4000000)) {
            title_02dc0(p);
            g_display_draw_flag = 0;
        }
        saved34 = p->unknown_034;
        saved46 = p->unknown_046;
        p->unknown_034 = p->unknown_036;
        p->unknown_046 = p->unknown_048;
        title_02dc0(p);
        g_display_draw_flag = 0;
        p->unknown_048 = p->unknown_046;
        p->unknown_034 = saved34;
        p->unknown_046 = saved46;
        if (flags & 0x4000000) {
            title_02dc0(p);
        }
        g_display_draw_flag = 1;
    } else {
        title_02dc0(p);
    }
    if (sel) {
        title_01dd0(p, (unsigned char *)&g_title_draw_buffer->ot[TITLE_OT_SIZE - 2] - (p->unknown_010 << 2));
    }
}
#else
/* ENG3 sorts by depth & ~3. */
void title_02cc0(TitleObject *p)
{
    extern void eng1_058e0(TitleObject *p, unsigned long *ot);
    extern void eng1_059f0(TitleObject *p, unsigned long *ot);
    unsigned long flags;
    unsigned long sel;
    unsigned long saved34;
    unsigned long saved46;

    flags = p->unknown_054;
    sel = flags & 0x10000;
    if (sel) {
        eng1_058e0(p, (unsigned long *)((unsigned char *)g_title_draw_buffer + 0x2080 - ((p->unknown_010 & ~3) << 2)));
    }
    if ((flags & 0x8000000) && p->unknown_036 != 0) {
        if (!(flags & 0x4000000)) {
            title_02dc0(p);
            g_display_draw_flag = 0;
        }
        saved34 = p->unknown_034;
        saved46 = p->unknown_046;
        p->unknown_034 = p->unknown_036;
        p->unknown_046 = p->unknown_048;
        title_02dc0(p);
        g_display_draw_flag = 0;
        p->unknown_048 = p->unknown_046;
        p->unknown_034 = saved34;
        p->unknown_046 = saved46;
        if (flags & 0x4000000) {
            title_02dc0(p);
        }
        g_display_draw_flag = 1;
    } else {
        title_02dc0(p);
    }
    if (sel) {
        eng1_059f0(p, (unsigned long *)((unsigned char *)g_title_draw_buffer + 0x2080 - ((p->unknown_010 & ~3) << 2)));
    }
}
#endif

void title_02dc0(TitleObject *p)
{
    unsigned int off;
    unsigned char count;
    unsigned char *stream;
    int clipped;
    unsigned long flags;
    unsigned char *base;
    long frame;
    unsigned char *s;
    unsigned short n;
    struct SprtFRAME *use;
    unsigned long *src;
    unsigned int pal;
    unsigned int slot;
    unsigned short cell;
    unsigned char *pals;
    int y;
    unsigned int key;
    unsigned char *q;

    n = g_actor_resources[p->unknown_022].count_04;
    if (p->unknown_034 > n)
        return;
    if (p->unknown_010 <= 0)
        return;
    base = g_actor_resources[p->unknown_022].table_0c + n * 4 + 8;
    frame = ((long *)base)[(short)p->unknown_034];
    if (frame == 0)
        return;
    s = base + (frame >> 8);
    count = *s++;
    if (count == 0)
        return;
    clipped = 0;
    s += *(signed char *)s * 6 + 1;
    flags = p->unknown_054;
    if (!(flags & 0x80000)) {
        y = p->unknown_00e;
        if ((unsigned short)p->unknown_00c > 0x140 || (unsigned int)y > 0xf0) {
            clipped = title_184c0(p, s, 0);
            if (clipped) {
                if (!(flags & 8))
                    return;
                if (title_184c0(p, s, 1))
                    return;
            }
        }
    }
    s += 4;
    stream = s;
    if (p->unknown_046 == 0xffff) {
        use = &((struct SprtFRAME *)g_actor_resources[p->unknown_022].table_0c)[(short)p->unknown_034];
        if (use->Count == 0) {
            src = (unsigned long *)(base + 4) + *(unsigned short *)base;
            ((unsigned long *)g_engine_interface.data_010)[0] = src[0];
            ((unsigned long *)g_engine_interface.data_010)[1] = src[1];
            cell = title_03da0(s += 2, count, frame);
            if (cell == 0xffff)
                return;
            use->Index = cell;
            if (frame & 0x40)
                use->Count = 0x40;
        }
        p->unknown_046 = use->Index;
        use->Count++;
    }
    if (p->unknown_01c != 0xff)
        pal = p->unknown_01c;
    else
        pal = frame & 0x1f;
    if (p->unknown_01d != pal) {
        release_actor_token(p);
        if (p->unknown_01d == 0xff) {
            off = pal * 2;
            key = (p->unknown_022 << 8) + pal;
        } else {
            off = p->unknown_01d * 2;
            key = (p->unknown_022 << 8) + p->unknown_01d;
        }
        p->unknown_01e = title_046b0(key, frame);
        if (p->unknown_01e & 0x80) {
            p->unknown_01e &= 0x7f;
            pals = (unsigned char *)((unsigned long *)(base + 4) + *(unsigned short *)base + 2);
            slot = *(unsigned short *)(pals + off);
            q = base + slot;
            title_047d0((int)(q + 4), p->unknown_01e, *(unsigned short *)q);
        }
        p->unknown_01d = (unsigned char)pal;
    }
    if (!clipped) {
        p->unknown_01f |= 2;
        if (g_engine_interface.context_004->unknown_040)
            return;
#if defined(HERCULES_SCENE_NOTIFICATIONS) && (!defined(_MSC_VER) || _MSC_VER > 1100)
        HERC_SCENE_SPRITE(p, stream, count, flags, 1, 1)
#endif
        if (p->unknown_023 == 0)
            title_03050(stream, p, count);
        else
            g_220d0[p->unknown_023](stream, p, count);
#if defined(HERCULES_SCENE_NOTIFICATIONS) && (!defined(_MSC_VER) || _MSC_VER > 1100)
        HERC_SCENE_SPRITE(p, stream, count, flags, 1, 0)
#endif
    }
    if (flags & 8) {
        p->unknown_01f |= 2;
        if (g_engine_interface.context_004->unknown_040)
            return;
#if defined(HERCULES_SCENE_NOTIFICATIONS) && (!defined(_MSC_VER) || _MSC_VER > 1100)
        HERC_SCENE_SPRITE(p, stream, count, flags, 2, 1)
#endif
        title_17f50(stream, p, count);
#if defined(HERCULES_SCENE_NOTIFICATIONS) && (!defined(_MSC_VER) || _MSC_VER > 1100)
        HERC_SCENE_SPRITE(p, stream, count, flags, 2, 0)
#endif
    }
}


void title_03050(int a1, TitleObject *p, int a3)
{
    long v1;
    long v2;
    short d;
    long half;

    d = p->unknown_010;
    if (d <= 0)
        return;
    half = SPRITE_FOCAL >> 1;
    v1 = v2 = (long)p->unknown_03a * half / d;
    if (p->unknown_054 & 0x80)
        v2 = (long)p->unknown_03c * half / d;
    if ((v2 | v1) == 0x100) {
        if (p->unknown_074 != 0)
            title_03420(a1, p, a3);
        else
            title_03100(a1, p, a3);
        return;
    }
    if (p->unknown_074 != 0)
        title_039b0(a1, p, a3, v1, v2);
    else
        title_03740(a1, p, a3, v1, v2);
}

typedef struct TitleCell {
    unsigned short mask_00;
    unsigned short w_02;
    unsigned short next_04[4];
} TitleCell;
TitleCell g_render_cells[256];
extern signed char g_264f8[];
extern short g_243e0[];

/* 0x3100: emit the object's sprite parts (unrotated, unscaled) as textured quads into the
   ordering table. stream: dx, dy, header byte, then per part size byte, x, y and the next
   header byte (bit 7: the part continues in the same cell). */
void title_03100(unsigned char *stream, TitleObject *obj, unsigned char count)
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
    TitlePrim *prim;
    unsigned char u;
    unsigned char v;
    int w;
    int h;
    int x;
    int xb;
    unsigned long y;
    int xa;
    unsigned int off;

    tex = make_colour(obj);
    flags = obj->unknown_054;
    d = *(signed char *)stream++;
    if (flags & 0x10)
        d = -d;
    cell = obj->unknown_046;
    x0 = obj->unknown_00c + d;
    y0 = obj->unknown_00e + *(signed char *)stream++;
    flag = *stream;
    hb = flag;
    mode = (flags & 3) << 5;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    flag &= 0x80;
    stream++;
    ot = &g_title_draw_buffer->ot[TITLE_OT_SIZE - 2 - obj->unknown_010];
    prim = g_2df40;
    do {
        v = ((cell >> 4) * 2u + (g_264f8[cell & 15] >> 1)) << 4;
        u = ((cell >> 8) * 2 + (g_264f8[cell & 15] & 1)) << 4;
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
        /* Measured VC5 steering: the word test lets C2 hoist the flip bit
           while keeping the original flags register across setup. */
        if ((unsigned short)(flags & 0x10)) {
            xa = (x0 - x) & 0xffff;
            prim->xy_008 = (y << 16) + xa;
            xb = (x0 - w - x) & 0xffff;
            prim->xy_010 = (y << 16) + xb;
            y = (y + h) << 16;
            prim->xy_018 = xa + y;
            prim->xy_020 = y + xb;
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
            xa = x + x0;
            prim->xy_008 = (y << 16) + (xa & 0xffff);
            xb = x + w + x0;
            prim->xy_010 = (y << 16) + (xb & 0xffff);
            y = (y + h) << 16;
            prim->xy_018 = (xa & 0xffff) + y;
            prim->xy_020 = (xb & 0xffff) + y;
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
        flag = *stream;
        hb = flag;
        flag &= 0x80;
        stream++;
        if (!flag)
            cell = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[cell & 15]];
    } while (--count != 0);
    g_2df40 = prim;
}

/* 0x3420: as 0x3100 with the part corners rotated by the object angle (+0x74, 1024 steps; sine table
   g_243e0, cos = entry + 0x100), 16.16 products. Origin: 2026-10-10 draft (src/title/behavioral/emitters.c). */
void title_03420(unsigned char *stream, TitleObject *obj, unsigned char count)
{
    unsigned long tex;
    unsigned long flags;
    int dx;
    unsigned char hb;
    unsigned short cell;
    unsigned long attr;
    unsigned short clut;
    unsigned long *bucket;
    int x0;
    int y0;
    TitlePrim *prim;
    unsigned int k;
    int g;
    int size;
    int w;
    int h;
    unsigned int u;
    unsigned int v;
    /* Measured VC5 steering: corner declaration order controls which
       products are computed first and whether the sum is an ADD or LEA. */
    int xb;
    int xa;
    int ya;
    int yb;
    int sin2;
    int cos2;
    int angle;
    unsigned int off;

    tex = make_colour(obj);
    flags = obj->unknown_054;
    dx = (signed char)*stream++;
    x0 = obj->unknown_00c + ((flags & 0x10) ? -dx : dx);
    y0 = obj->unknown_00e + (signed char)*stream++;
    cell = obj->unknown_046;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    hb = *stream++;
    angle = (short)obj->unknown_074;
    sin2 = g_243e0[angle & 0x3ff] * 2;
    cos2 = g_243e0[(angle + 0x100) & 0x3ff] * 2;
    attr = (flags & 3) << 5;
    bucket = &g_title_draw_buffer->ot[TITLE_OT_SIZE - 2 - obj->unknown_010];
    prim = g_2df40;
    do {
        g = g_264f8[cell & 15];
        k = cell >> 4;
        v = (k * 2 + (g >> 1)) << 4;
        u = ((cell >> 8) * 2 + ((unsigned char)g & 1)) << 4;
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
        if ((unsigned short)flags & 0x10) {
            xa = -(signed char)*stream++ * 2;
            xb = xa - w;
        } else {
            xa = (signed char)*stream++ * 2;
            xb = xa + w;
        }
        ya = (signed char)*stream++ * 2;
        yb = ya + h;
        prim->xy_008 = ((unsigned long)(((sin2 * xa + cos2 * ya) >> 16) + y0) << 16)
                     + (unsigned short)(((cos2 * xa - sin2 * ya) >> 16) + x0);
        prim->xy_010 = ((unsigned long)(((sin2 * xb + cos2 * ya) >> 16) + y0) << 16)
                     + (unsigned short)(((cos2 * xb - sin2 * ya) >> 16) + x0);
        prim->xy_018 = ((unsigned long)(((sin2 * xa + cos2 * yb) >> 16) + y0) << 16)
                     + (unsigned short)(((cos2 * xa - sin2 * yb) >> 16) + x0);
        prim->xy_020 = ((unsigned long)(((sin2 * xb + cos2 * yb) >> 16) + y0) << 16)
                     + (unsigned short)(((cos2 * xb - sin2 * yb) >> 16) + x0);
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
    g_2df40 = prim;
}

/* 0x3740: as 0x3100 with the part offsets and sizes scaled by sx/sy (8.8 fixed point). Origin: lane tA. */
void title_03740(unsigned char *stream, TitleObject *obj, unsigned char count, int sx, int sy)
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
    /* Measured VC5 steering: mask X and shift unsigned Y in corner order.
       This keeps U in EDX across the header test and preserves both lower stores. */
    int x1;
    unsigned long y1;
    int x2;
    unsigned long y3;
    unsigned int off;

    tex = make_colour(obj);
    flags = obj->unknown_054;
    d = sx * *(signed char *)stream++ >> 8;
    x0 = obj->unknown_00c + ((flags & 0x10) ? -d : d);
    y0 = obj->unknown_00e + (sy * *(signed char *)stream++ >> 8);
    cell = obj->unknown_046;
    hb = *stream;
    prim = g_2df40;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    stream++;
    flag = hb & 0x80;
    mode = (flags & 3) << 5;
    ot = &g_title_draw_buffer->ot[TITLE_OT_SIZE - 2 - obj->unknown_010];
    flip = flags & 0x10;
    do {
        /* Sign-extend the quadrant for V. The byte cast on the U bit
           constrains VC5 to a byte-addressable register. */
        g = g_264f8[cell & 15];
        k = cell >> 4;
        v = (k * 2 + (g >> 1)) << 4;
        u = ((cell >> 8) * 2 + ((unsigned char)g & 1)) << 4;
        if (flag) {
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
        x1 = ((xa >> 8) + x0) & 0xffff;
        y1 = (y >> 8) + y0;
        y1 <<= 16;
        prim->xy_008 = y1 + x1;
        x2 = ((xb >> 8) + x0) & 0xffff;
        prim->xy_010 = y1 + x2;
        y3 = (y2 >> 8) + y0;
        y3 <<= 16;
        prim->xy_018 = y3 + x1;
        prim->xy_020 = y3 + x2;
        off = k * sizeof(TitleCell);
        prim->w_016 = ((TitleCell *)((char *)g_render_cells + off))->w_02 | mode;
        prim->tex_004 = tex;
        prim->w_00e = clut;
        prim->next_000 = (TitlePrim *)*ot;
        *ot = (unsigned long)prim;
        prim++;
        flag = *stream;
        hb = flag;
        flag &= 0x80;
        stream++;
        if (!flag)
            cell = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[cell & 15]];
    } while (--count != 0);
    g_2df40 = prim;
}

/* Measured VC5 steering. These inline operations and the local angle
   keep sx and sy first in the origin multiplies and preserve the quadrant
   calculation at 0x3da0. Original helper boundaries are unknown. */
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
    return g_243e0[angle & 0x3ff] * 2;
}

/* 0x39b0 scales both corners in 8.8 before rotation. Keep the two
   negated sine products for reuse. The quadrant is read again after linking. */
void title_039b0(unsigned char *stream, TitleObject *obj, unsigned char count, int sx, int sy)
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

    tex = make_colour(obj);
    flags = obj->unknown_054;
    dx = (sx * (signed char)*stream++) >> 8;
    x0 = obj->unknown_00c + ((flags & 0x10) ? -dx : dx);
    y0 = ((sy * (signed char)*stream++) >> 8) + obj->unknown_00e;
    hb = *stream;
    clut = ((obj->unknown_01e + 0xe0) << 6) | 0x30;
    cell = obj->unknown_046;
    stream++;
    angle = (short)obj->unknown_074;
    sin2 = sprite_sin2(angle);
    cos2 = sprite_sin2(angle + 0x100);
    attr = (flags & 3) << 5;
    bucket = &g_title_draw_buffer->ot[TITLE_OT_SIZE - 2 - obj->unknown_010];
    prim = g_2df40;
    flag = hb & 0x80;
    flip = (unsigned short)(flags & 0x10);
    do {
        g = g_264f8[cell & 15];
        k = cell >> 4;
        v = (k * 2 + (g >> 1)) << 4;
        u = ((cell >> 8) * 2 + (g & 1)) << 4;
        if (flag) {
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
        if (flip) {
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
        hb = *stream;
        flag = hb & 0x80;
        stream++;
        if (!flag)
            cell = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[cell & 15]];
    } while (--count);
    g_2df40 = prim;
}

void title_03d10(unsigned char *stream, TitleObject *obj, unsigned long count)
{
    unsigned long edx; unsigned long eax; unsigned long esi;
    obj->unknown_010 = obj->unknown_03e;
    eax = obj->unknown_03a;
    edx = eax;
    if (obj->unknown_054 & 0x80) {
        eax = obj->unknown_03c;
    }
    esi = eax | edx;
    if (esi == 0x100) {
        if (obj->unknown_074 != 0) {
            title_03420(stream, obj, (unsigned char)count);
        } else {
            title_03100(stream, obj, count);
        }
    } else {
        if (obj->unknown_074 != 0) {
            title_039b0(stream, obj, count, edx, eax);
        } else {
            title_03740(stream, obj, count, edx, eax);
        }
    }
}

/* 0x3da0: place n sprite parts (4-byte headers at q, RLE pixel data after them) into free
   quadrants of the 0x2d340 cells; returns the first link (cell * 16 + quadrant bits). */
extern signed char g_264f0[4];
extern unsigned char g_26508[0x70];
/* Shared decoder storage is inside the object-zero region in TITLE and both
   engines. Keep external linkage for the engine users. The bound at 0x3da0
   only supports 0x400 bytes. Storage at 29990..29d8f remains unidentified. */
unsigned char g_frame_decode_scratch_6e660[0x400] = {0};
#ifndef HERCULES_ENGINE3
/* Unreferenced original storage, size from the original layout.
   Hypothesis, not recovered source. */
static unsigned char g_unused_29990[0x400] = {0};
#endif
int g_29d90 = 0;
int g_29d94 = 0;
void title_0c6d0(int a);
void title_041d0(void);

unsigned short title_03da0(unsigned char *q, int n, int m)
{
    unsigned char *src;
    unsigned short *link;
    int first;
    int cur;
    int cnt;
    int c;
    int quad;
    int i;
    int k;
    int pos;
    int bits;
    int slot;
    int rows;
    int w;
    int t;
    unsigned short mask;
    unsigned char *buf;
    unsigned short *dst;
    unsigned short *p;
    char b;
    unsigned int off;
    unsigned char *s;

    src = q + n * 4;
    link = 0;
    first = -1;
    cur = g_29d90;
    cnt = g_29d94;
    slot = 0;
    do {
        c = (char)*q;
        if (!(c & 0x80)) {
            quad = ((c >> 1) & 1) + ((c >> 2) & 2);
            if (quad != 3) {
                i = 0;
                if (i < cnt) {
                next:
                    pos = i;
                    k = g_cell_uploads[i];
                    mask = g_render_cells[k].mask_00;
                    if (mask != 15) {
                        if (quad == 0)
                            goto hit0;
                        if (quad == 1) {
                            if (!(mask & 3))
                                goto hit3;
                            if (!(mask & 12))
                                goto hit12;
                        }
                        if (quad == 2) {
                            if (!(mask & 5))
                                goto hit5;
                            if (mask == 0)
                                goto hit9;
                        }
                    }
                    if (++i < cnt)
                        goto next;
                }
                goto miss;
            hit0:
                slot = 0;
                bits = 1;
                if (mask & bits) {
                    bits = 2;
                    slot = 1;
                    if (mask & bits) {
                        bits = 4;
                        slot = 2;
                        if (mask & bits) {
                            bits = 8;
                            slot = 3;
                        }
                    }
                }
                g_render_cells[k].mask_00 |= bits;
                goto found;
            hit3:
                bits = 3;
                slot = 0;
                g_render_cells[k].mask_00 |= bits;
                goto found;
            hit12:
                bits = 12;
                slot = 2;
                g_render_cells[k].mask_00 |= bits;
                goto found;
            hit5:
                bits = 5;
                slot = 0;
                g_render_cells[k].mask_00 |= bits;
                goto found;
            hit9:
                bits = 9;
                slot = 1;
                g_render_cells[k].mask_00 |= bits;
                goto found;
            miss:
                slot = 0;
            }
            bits = g_264f0[quad];
            if (m & 0x40) {
                for (i = 0x6f; i > 0x54; i--) {
                    if (g_render_cells[g_26508[i]].mask_00 == 0) {
                        cur = i;
                        goto got;
                    }
                }
            }
            for (t = 0; t < 0x54; t++) {
                if (++cur > 0x53)
                    cur = 0;
                if (g_render_cells[g_26508[cur]].mask_00 == 0)
                    goto got;
            }
            g_29d90 = cur;
            g_29d94 = cnt;
            k = first;
            while ((unsigned short)k != 0xffff) {
                off = (k >> 4) * sizeof(TitleCell);
                ((TitleCell *)((char *)g_render_cells + off))->mask_00 &= 15 - (k & 15);
                k = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[k & 15]];
            }
            return 0xffff;
        got:
            if (cnt >= 0x20) {
                title_0c6d0(0);
                g_29d94 = cnt;
                title_041d0();
                title_0c6d0(0);
                cnt = 0;
            }
            k = g_26508[cur];
            g_cell_uploads[cnt] = g_26508[cur];
            pos = cnt++;
            g_render_cells[k].mask_00 = bits;
        found:
            if (link)
                *link = (k << 4) + bits;
            else
                first = (k << 4) + bits;
            link = &g_render_cells[k].next_04[slot];
            *link = 0xffff;
            c = (char)*q;
            w = (c & 3) * 2 + 2;
            rows = (c & 12) * 2 + 8;
            dst = (unsigned short *)(g_sprite_upload_staging + ((((slot & 2) + pos * 4) << 4) + (slot & 1) << 4));
            buf = g_frame_decode_scratch_6e660;
            s = src;
            for (;;) {
                b = *s++;
                if (b <= 0) {
                    *buf++ = b;
                    continue;
                }
                if (b == 2)
                    break;
                if (buf + (unsigned char)b > g_frame_decode_scratch_6e660 + sizeof(g_frame_decode_scratch_6e660)) {
                    if (cur > 0x53)
                        cur = 0;
                    g_29d90 = cur;
                    g_29d94 = cnt;
                    return first;
                }
                memset(buf, *s++, (unsigned char)b);
                buf += (unsigned char)b;
            }
            p = (unsigned short *)g_frame_decode_scratch_6e660;
            do {
                for (i = 0; i < w * 2; i++)
                    *dst++ = *p++;
                dst += (8 - w) * 2;
            } while (--rows != 0);
            src = s;
        }
        slot = 0;
        q += 4;
    } while (--n != 0);
    if (cur > 0x53)
        cur = 0;
    g_29d94 = cnt;
    g_29d90 = cur;
    return first;
}

void title_041d0(void)
{
    int a;
    TitleRect rect;
    unsigned short *p;
    int cnt;
    int x, hi, lo;
    int ohi, olo;

    if (g_29d94 == 0)
        return;
    a = g_sprite_upload_staging;
    x = g_cell_uploads[0];
    hi = x / 16;
    lo = x & 15;
    p = g_cell_uploads;
    rect.w = 0x10;
    do {
        rect.x = (hi + 0x30) << 4;
        rect.y = lo << 5;
        cnt = 0x20;
        while (--g_29d94 != 0) {
            ohi = hi;
            olo = lo;
            x = *++p;
            hi = x / 16;
            lo = x & 15;
            if ((hi - ohi) | (lo - olo - 1))
                break;
            cnt += 0x20;
        }
        rect.h = cnt;
        title_0c890(&rect, a);
        a += cnt << 5;
    } while (g_29d94 != 0);
}


/* 0x42d0: release a context's two cell chains in the 0x2d340 cell table (12-byte cells:
   bit mask, word, four next links). A link k names cell k >> 4 and one quadrant bit k & 15;
   g_264f8 maps the bit to its link slot. The cell is addressed through a byte offset: only
   that spelling gives the explicit row*12 base register + table displacement the original
   uses here (and at the 0x33a7/0x36c9/0x392f/0x3c92/0x18145 loads); indexing g_render_cells[k >> 4] directly
   makes VC5 refactor the address as ((row*6 + j)*2) or fold the table into an lea. */

void title_042d0(TitleObject *p)
{
    unsigned short k;
    int last;
    int state;
    unsigned int off;
    struct SprtFRAME *t;

    if (p->unknown_044 == 0xffff)
        return;
    state = g_actor_resources[p->unknown_044].state_10;
    k = p->unknown_046;
    if (k != 0xffff) {
        last = 0;
        t = (struct SprtFRAME *)g_actor_resources[p->unknown_044].table_0c;
        if (t) {
            t += (short)p->unknown_040;
            if (--t->Count == 0)
                last = 1;
        }
        if (state == 0)
            last = 1;
        if (last) {
            do {
                off = (k >> 4) * sizeof(TitleCell);
                ((TitleCell *)((char *)g_render_cells + off))->mask_00 &= 15 - (k & 15);
                k = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[k & 15]];
            } while (k != 0xffff);
        }
        p->unknown_046 = 0xffff;
    }
    k = p->unknown_048;
    if (k != 0xffff) {
        last = 0;
        t = (struct SprtFRAME *)g_actor_resources[p->unknown_044].table_0c;
        if (t) {
            t += (short)p->unknown_042;
            if (--t->Count == 0)
                last = 1;
        }
        if (state == 0)
            last = 1;
        if (last) {
            do {
                off = (k >> 4) * sizeof(TitleCell);
                ((TitleCell *)((char *)g_render_cells + off))->mask_00 &= 15 - (k & 15);
                k = ((TitleCell *)((char *)g_render_cells + off))->next_04[g_264f8[k & 15]];
            } while (k != 0xffff);
        }
        p->unknown_048 = 0xffff;
    }
    p->unknown_040 = p->unknown_034;
    p->unknown_044 = p->unknown_022;
}

void title_04410(TitleObject *p)
{
    if (p->unknown_044 == p->unknown_022 && p->unknown_040 == p->unknown_034 && p->unknown_042 == p->unknown_036)
        return;
    if (p->unknown_044 != p->unknown_022)
        release_actor_token(p);
    title_042d0(p);
    p->unknown_042 = p->unknown_036;
    p->unknown_040 = p->unknown_034;
    p->unknown_044 = p->unknown_022;
}

void clear_actor(TitleObject *p);
void title_0c690(void *p, int n);
void title_0c890(void *p, int n);

/* 0x4470 416 */
/* 0x4470: link the live objects of one pool (count records of stride bytes, walked from the
   last) into the per-frame lists: 0x800 objects onto g_objects_800, 0x10000000 objects onto g_sprite_projection_list,
   the rest (once their slot data is resident) onto the draw list g_2dfa4, an attached
   0x800000 partner first or after it by its 0x4000000 flag; hidden objects are released. */
extern TitleObject *g_2dfa4;
extern TitleObject *g_sprite_projection_list;
extern TitleObject *g_objects_800;
int title_04d80(int idx, int arg2);

void title_04470(TitleObject *p, int count, int stride)
{
    TitleObject *q;
    unsigned long f;
    int slot;

    p = (TitleObject *)((char *)p + (count - 1) * stride);
    while (count-- != 0) {
        if (p->unknown_02e != 0) {
            f = p->unknown_054;
            if ((f & 0x80000000) && ((f & 0x20000000) || p->unknown_034 != 0)) {
                if (f & 0x800) {
                    p->unknown_068 = g_objects_800;
                    g_objects_800 = p;
                } else if (f & 0x10000000) {
                    p->unknown_044 = p->unknown_022;
                    p->unknown_068 = g_sprite_projection_list;
                    g_sprite_projection_list = p;
                } else {
                    slot = p->unknown_022;
                    title_04410(p);
                    if (slot != 0 && (g_actor_resources[slot].state_10 == 3 || title_04d80(p->unknown_022, p->unknown_034) != 0)) {
                        if (f & 0x800000) {
                            q = p->unknown_060;
                            if (q != 0) {
                                title_04410(q);
                                q->unknown_000 = p->unknown_000 += p->unknown_014 << 16;
                                q->unknown_004 = p->unknown_004 += p->unknown_016 << 16;
                                q->unknown_008 = p->unknown_008 += p->unknown_018 << 16;
                                if (!(q->unknown_054 & 0x4000000)) {
                                    q->unknown_068 = g_2dfa4;
                                    g_2dfa4 = q;
                                }
                                p->unknown_068 = g_2dfa4;
                                g_2dfa4 = p;
                                if (q->unknown_054 & 0x4000000) {
                                    q->unknown_068 = g_2dfa4;
                                    g_2dfa4 = q;
                                }
                            }
                        } else {
                            p->unknown_068 = g_2dfa4;
                            g_2dfa4 = p;
                        }
                    }
                }
            } else {
                clear_actor(p);
            }
        }
        p->unknown_01f = 1;
        p = (TitleObject *)((char *)p - stride);
    }
}

/* ---- MASKED EQUAL functions, ascending RVA ---- */
/* f_4610 */
/* Duplicate retained for proof; canonical provider: src/shared/clear_actor.c. */
void clear_actor(TitleObject *p)
{
    unsigned int f = p->unknown_054;
    if (f & 0x10000800)
        return;
    title_042d0(p);
    release_actor_token(p);
    if (f & 0x800000) {
        TitleObject *q = p->unknown_060;
        if (q) {
            clear_actor(q);
            release_actor_token(q);
        }
    }
}

/* f_4660 */
void title_04660(void)
{
    title_0c690(g_title_draw_buffer->ot, TITLE_OT_SIZE);
    if (g_title_draw_buffer == g_draw_buffers)
        g_2df40 = (TitlePrim *)(g_2bb24 + 0x11800);
    else
        g_2df40 = (TitlePrim *)g_2bb24;
}
void title_0c6d0(int a);
unsigned short title_03da0(unsigned char *q, int n, int m);


/* The resource that 0x4b70 (u048a0.c) loads. */
TitleRecord *g_title_frame_loading_slot;

/* Initialized data of this unit (TITLE.DLL .data 0x220d0..0x220ff), in address order. */
void title_03100();
void title_17b90();
void title_17bf0();
void title_17cb0();
void title_181e0();
void title_186e0();
/* Render-mode emitters, indexed by the object's render mode (read by 0x2b70 and 0x2dc0). */
void (*g_220d0[8])() = {
    title_03050, title_03100, title_17b90, title_17bf0, title_17cb0, title_181e0, title_03d10, title_186e0,
};
/* Screen clip rectangles of the two display buffers (read by 0x2b70). */
TitleRect g_220f0[2] = {{0, 0, 0x140, 0xf0}, {0, 0, 0x140, 0xf0}};

void *g_sprite_buffer_2dfa8;
char *g_normal_pool_start;
