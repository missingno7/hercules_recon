/* ENG3 original-backed offset views. Original compiler-unit boundary unknown.
 * These accesses describe effects, not inferred payload capacities. */
/* Measured compiler steering (owner ruling 2026-12-24): the whole-unit context <math.h> closes 0x7d10 and
 * preserves all equal rows; the ENG1 unit with the twins of these functions needs the same header.
 * It does not identify the original includes. */
#include <math.h>
#include "../shared/engine_interface.h"
#include "../shared/resource_record.h"
#include <string.h>

extern ActorResource g_actor_resources[10];
extern int g_29d90, g_29d94;
extern signed char g_eng3_shape_count_40788;
extern void eng3_089e0(const unsigned char *, const unsigned char *);
extern void eng3_084b0(const unsigned char *, const unsigned char *);
extern void eng3_08a80(void);
extern unsigned long title_0c310(int);
extern void title_0c6f0(void);
extern void title_041d0(void);
extern void title_0c6d0(int);
extern void title_0c700(void);
extern unsigned short title_03da0(const unsigned char *, unsigned int, int);
extern void eng1_02b30(void *, int);
extern unsigned char title_04710(void *, int, int, int);
extern int dispatch_engine_2c7c0(int, int);
extern void dispatch_engine_2ca00(void *);
extern unsigned char *g_title_draw_buffer, *g_dispatch_frame_base_71ec8;
extern int title_0c760(void *);
extern void title_0c7b0(void);
extern int title_0c810(void *);
extern int title_0c840(void *);
extern int title_0c890(const void *, const void *);
#include "map_hud_storage.h"
extern Eng3Map g_eng3_map_40650;
extern void dispatch_local_2c60(short *, int, int);
extern unsigned char g_level_eng3_data;
extern long g_effect_level_6ee64;
extern unsigned long g_e3g_draw_count_3fa28;
extern void eng1_02a10(void *);
extern int title_195f0(void *);
extern void title_0c790(void);
extern void title_196f0(void *, unsigned long);
extern unsigned char *g_2dfa0, *g_2df4c, *g_title_frame_main_pool;
extern unsigned short g_title_object_alternate_high_start, g_pool_middle_high_base, g_object_normal_split;
extern unsigned long g_e3g_40528, g_e3g_value;
extern int g_display_draw_flag;
extern unsigned char *g_frame_resource_list_734e4, *g_frame_owner_list_state, *g_frame_actor_list_734f8;
typedef struct Eng3Rect { short x, y, w, h; } Eng3Rect;
extern Eng3Rect g_220f0[2];
extern Eng3Rect g_e3g_rect_35100;
extern void eng1_05370(void *, unsigned int, unsigned int);
extern void title_189e0(void *);
extern void title_02dc0(void *);
extern void title_02cc0(void *);
extern void (__cdecl *g_220d0[])(void *);
extern ActorResource *g_title_frame_loading_slot;
extern unsigned long g_29d98, g_6ee70;
extern int g_22148;
extern void dbg_printf(const char *, ...);
extern unsigned long title_0c350(const char *, const char *);
extern void *title_0c450(void **, unsigned long, unsigned long);
extern void eng3_1a8f0(int);
extern int title_0c2a0(const char *, const char *, int, void *, unsigned long);
extern unsigned long title_0c3f0(const char *, const char *, void *, unsigned long);
extern void title_04e40(void);
extern void title_04e60(void);
extern void title_04ea0(int);


#define E8(p,o) (*(unsigned char *)((unsigned char *)(p)+(o)))
#define E16(p,o) (*(unsigned short *)((unsigned char *)(p)+(o)))
#define E32(p,o) (*(unsigned long *)((unsigned char *)(p)+(o)))
#define EP(p,o) (*(unsigned char **)((unsigned char *)(p)+(o)))


typedef struct E3gPolyFT3 {
    void *tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    unsigned char u0, v0;
    unsigned short clut;
    short x1, y1;
    unsigned char u1, v1;
    unsigned short tpage;
    short x2, y2;
    unsigned char u2, v2;
    unsigned short pad;
} E3gPolyFT3;

typedef struct E3gSVector {
    short x, y, z, pad;
} E3gSVector;

typedef void (__cdecl *E3gActorIndexCallback)(void *, int);

typedef struct E3gEmitterDescriptor {
    unsigned short prims, count;
    unsigned char scroll, period, density, blend;
    short x, y, z;
    unsigned char red, green, blue, unknown_11, unknown_12, unknown_13;
    unsigned long place, update, unknown_1c, texture;
} E3gEmitterDescriptor;

typedef struct E3gEmitter {
    long x, y, z;
    short sx, sy;
    unsigned char unknown_010[0x0e];
    unsigned char clut_row, flags, unknown_020, scroll;
    unsigned char unknown_022[0x0e];
    unsigned short unknown_030, red, unknown_034, v_range;
    unsigned char unknown_038[2];
    unsigned short range;
    unsigned char unknown_03c[4];
    unsigned short count, blend, prims, green, blue;
    unsigned char unknown_04a[2];
    long offset;
    unsigned char unknown_050[8];
    E3gPolyFT3 *polys;
    E3gSVector *verts;
    unsigned char unknown_060[4];
    long *image;
    unsigned char unknown_068[4];
    unsigned long unknown_06c;
    unsigned char unknown_070[0x8c];
    unsigned long texture, clut;
    unsigned char unknown_104[0x0c];
    E3gActorIndexCallback place;
    unsigned char unknown_114[4];
    E3gActorIndexCallback update;
    unsigned char unknown_11c[4];
    const E3gEmitterDescriptor *descriptor;
} E3gEmitter;

/* Vertical strip triangles of an effect; the twin of ENG1 0x2920. */
void eng3_07d10(E3gEmitter *e, int width)
{
    struct {
        void **unused_00;
        long z;
    } locals;
    E3gSVector *v;
    E3gPolyFT3 *p;
    int n;
    int d;

    v = e->verts;
    p = e->polys;
    if (g_title_draw_buffer == g_dispatch_frame_base_71ec8)
        p += e->prims;
    n = e->count + 1;
    e = (E3gEmitter *)(void *)(g_title_draw_buffer + 0x2080);
    title_0c760(v);
    title_0c7b0();
    v++;
    while (--n) {
        title_0c810(&p->x0);
        title_0c840(&locals.z);
        p->x1 = p->x0 - (short)locals.z / 0x800 + 2;
        p->x2 = p->x0 + width;
        p->y1 = p->y0;
        d = (short)locals.z & ~3;
        if (d < 0)
            d = 0;
        else if (d > 0x1ff4)
            d = 0x1ff4;
        p->tag = *(void **)((unsigned char *)e - d);
        *(void **)((unsigned char *)e - d) = p;
        p++;
        title_0c760(v);
        title_0c7b0();
        v++;
    }
}

/* Animated texture blocks: each entry is a self-relative offset to
 * { frame count, period, rectangle, pixels of all frames }. The twin of ENG1 0x2cb0. */
void eng3_08050(void)
{
    long *entry;
    int i;
    unsigned short *p;
    int frames;
    int period;
    Eng3Rect r;

    entry = (long *)g_eng3_map_40650.table_60;
    for (i = 0; i < g_eng3_map_40650.count_189; i++) {
        p = (unsigned short *)((unsigned char *)entry + *entry);
        entry++;
        frames = *p++;
        period = *p++;
        if (period != 0 && (long)g_engine_interface.context_004->tick_038 % period == 0) {
            r.x = *p++;
            r.y = *p++;
            r.w = *p++;
            r.h = *p++;
            title_0c890(&r, p + (long)g_engine_interface.context_004->tick_038 / period % frames * r.w * r.h);
        }
    }
}


/* Scroll offsets of the wrapped tiles, read as signed WORDs here (8190, 81a3).
 * Declared next to its user: with the declaration in the block above, VC5
 * forms the address as index+base instead of the original base+index. */
typedef struct Eng3CellPair { short first, second; } Eng3CellPair;
extern Eng3CellPair *g_cur_cells_var;

void eng3_08120(int index, int delta_x, int delta_y)
{
    unsigned char *entry;
    unsigned short *stream; /* Six WORDs: source x, y, tile width, height, target x, y. */
    unsigned int sx;
    unsigned int sy;
    unsigned int width;
    unsigned int height;
    unsigned int dx;
    unsigned int dy;
    unsigned int x, y;
    short rectangle[4];

    if (index >= g_eng3_map_40650.count_18a)
        return;
    entry = (unsigned char *)g_eng3_map_40650.table_64;
    entry += index * 4;
    stream = (unsigned short *)(entry + *(unsigned long *)entry + 6);
    sx = *stream++;
    sy = *stream++;
    width = *stream++;
    height = *stream++;
    dx = *stream++;
    dy = *stream++;
    delta_x += g_cur_cells_var[index].first;
    delta_y += g_cur_cells_var[index].second;
    x = (unsigned int)delta_x % width;
    y = (unsigned int)delta_y % height;
    g_cur_cells_var[index].first = (short)x;
    g_cur_cells_var[index].second = (short)y;
    rectangle[0] = (short)(dx + x);
    rectangle[1] = (short)(dy + y);
    rectangle[2] = (short)(width - x);
    rectangle[3] = (short)(height - y);
    dispatch_local_2c60(rectangle, sx, sy);
    rectangle[0] = (short)(dx + x);
    rectangle[1] = (short)dy;
    rectangle[2] = (short)(width - x);
    rectangle[3] = (short)y;
    dispatch_local_2c60(rectangle, sx, sy + height - y);
    rectangle[0] = (short)dx;
    rectangle[1] = (short)(dy + y);
    rectangle[2] = (short)x;
    rectangle[3] = (short)(height - y);
    dispatch_local_2c60(rectangle, sx + width - x, sy);
    rectangle[0] = (short)dx;
    rectangle[1] = (short)dy;
    rectangle[2] = (short)x;
    rectangle[3] = (short)y;
    dispatch_local_2c60(rectangle, sx + width - x, sy + height - y);
}

int eng1_02500(E3gEmitter *owner, const E3gEmitterDescriptor *descriptor)
{
    E3gPolyFT3 *first, *second;
    int count, quotient, i, prim_bytes, rec_bytes, page;
    owner->x = descriptor->x << 16;
    owner->y = descriptor->y << 16;
    owner->z = descriptor->z << 16;
    owner->red = descriptor->red;
    owner->green = descriptor->green;
    owner->blue = descriptor->blue;
    owner->prims = descriptor->prims;
    owner->count = descriptor->count;
    owner->scroll = descriptor->scroll;
    owner->blend = descriptor->blend;
    owner->range = 0x240;
    owner->offset = 0;
    owner->unknown_034 = 0;
    owner->unknown_030 = 0;
    owner->place = (E3gActorIndexCallback)descriptor->place;
    owner->update = (E3gActorIndexCallback)descriptor->update;
    owner->unknown_06c = descriptor->unknown_1c;
    owner->texture = descriptor->texture;
    owner->descriptor = descriptor;
    quotient = 256 / descriptor->period;
    count = owner->prims;
    owner->v_range = (unsigned short)quotient;
    rec_bytes = count * 8;
    prim_bytes = count * 2 * sizeof(E3gPolyFT3);
    if (title_0c450((void **)&owner->polys, rec_bytes + prim_bytes + 0x400, 0) == 0)
        return 0;
    first = owner->polys;
    owner->verts = (E3gSVector *)((unsigned char *)owner->polys + prim_bytes);
    owner->image = (long *)((unsigned char *)owner->verts + rec_bytes);
    memset(first, 0, rec_bytes + prim_bytes + 0x400);
    eng1_02b30(owner, descriptor->density);
    page = ((owner->blend & 3) << 5) | 0x195;
    second = first + count;
    owner->clut_row = title_04710((void *)owner->texture, 0x7650, 256, 0);
    owner->clut = (unsigned short)dispatch_engine_2c7c0(0x300, owner->clut_row + 0xe0);
    for (i = 0; i < count; ++i) {
        unsigned char high;
        dispatch_engine_2ca00(first);
        first->code |= 2;
        dispatch_engine_2ca00(second);
        second->code |= 2;
        first->r0 = (unsigned char)owner->red;
        first->g0 = (unsigned char)owner->green;
        first->b0 = (unsigned char)owner->blue;
        second->r0 = (unsigned char)owner->red;
        second->g0 = (unsigned char)owner->green;
        second->b0 = (unsigned char)owner->blue;
        first->tpage = (unsigned short)page;
        second->tpage = (unsigned short)page;
        first->clut = (unsigned short)owner->clut;
        second->clut = (unsigned short)owner->clut;
        high = (unsigned char)(quotient + (((i*0x44) & ~3) % (256 - quotient)));
        first->u0 = 0xff;
        first->u1 = 0xff;
        first->u2 = 0xff;
        first->v2 = (unsigned char)(((i*0x44) & ~3) % (256 - quotient));
        first->v0 = high;
        first->v1 = high;
        second->v0 = high;
        second->v1 = high;
        second->u0 = 0xff;
        second->u1 = 0xff;
        second->u2 = 0xff;
        second->v2 = (unsigned char)(((i*0x44) & ~3) % (256 - quotient));
        ++second;
        ++first;
    }
    for (i = 0; i < count; ++i)
        owner->place(owner, i);
    return 1;
}

/* Draw and advance one scrolling effect. The twin of ENG1 0x27a0. */
void eng3_07b90(E3gEmitter *e)
{
    int depth;
    int i;
    int h;

    if (g_level_eng3_data != 0 || g_effect_level_6ee64 != 0x80)
        eng1_02a10(e);
    if (e->count == 0)
        return;
    if (e->count > 20)
        e->count = 20;
    depth = title_195f0(e);
    if (depth == -1)
        e->flags |= 8;
    if ((unsigned int)(e->sx + 0x80) > 0x240)
        return;
    if ((unsigned int)(e->sy + 0x80) > 0x1f0)
        return;
    title_0c790();
    title_196f0(e, depth + g_e3g_draw_count_3fa28);
    e->update(e, (depth / 2) & 0xfff);
    if (E8(g_engine_interface.context_004, 4) != 0)
        return;
    g_e3g_draw_count_3fa28++;
    h = 0x100 - e->offset;
    g_e3g_rect_35100.y = e->offset + 0x100;
    g_e3g_rect_35100.h = h;
    g_e3g_rect_35100.x = 0x7f;
    g_e3g_rect_35100.y += 0x100;
    title_0c890(&g_e3g_rect_35100, e->image);
    g_e3g_rect_35100.y = 0x100;
    g_e3g_rect_35100.h = e->offset;
    g_e3g_rect_35100.x = 0x7f;
    g_e3g_rect_35100.y += 0x100;
    title_0c890(&g_e3g_rect_35100, e->image + h / 2);
    e->offset = (e->scroll + e->offset) & 0xff;
    for (i = 0; i < 4; i++)
        e->place(e, (long)(i + g_engine_interface.context_004->tick_038 * 8) % e->prims);
}


void eng3_08b20(void)
{
    unsigned char *node;
    unsigned char *owners;
    g_e3g_40528 = 0;
    g_e3g_value = 0;
    g_display_draw_flag = 1;
    g_frame_resource_list_734e4 = (unsigned char *)-1;
    g_frame_owner_list_state = (unsigned char *)-1;
    g_frame_actor_list_734f8 = (unsigned char *)-1;
    eng1_05370(g_2dfa0,g_title_object_alternate_high_start,0x94);
    eng1_05370(g_2df4c,g_pool_middle_high_base,0xec);
    eng1_05370(g_title_frame_main_pool,g_object_normal_split,0x134);
    g_220f0[0].y = (g_title_draw_buffer != g_dispatch_frame_base_71ec8) * 0x100;
    g_220f0[0].h = 0xf0;
    g_29d94 = 0;
    g_29d90 = 0;
    owners = g_frame_owner_list_state;
    title_189e0(owners);
    node = g_frame_actor_list_734f8;
    while (node != (unsigned char *)-1) {
        if (E32(g_engine_interface.context_004,0x40) == 0)
            eng3_07b90((E3gEmitter *)(void *)node);
        node = EP(node,0x68);
    }
    node = g_frame_resource_list_734e4;
    while (node != (unsigned char *)-1) {
        unsigned long flags = E32(node,0x54);
        if ((flags & 0x40000000UL) == 0x40000000UL) {
            E16(node,0xc) = (unsigned short)((long)E32(node,0) >> 16);
            E16(node,0xe) = (unsigned short)((long)E32(node,4) >> 16);
            E16(node,0x10) = 4;
            title_02dc0(node);
        } else if (flags & 0x20000000UL) {
            g_220d0[E8(node,0x23)](node);
        } else if (title_195f0(node) == -1) {
            E8(node,0x1f) |= 8;
        } else {
            title_02cc0(node);
        }
        node = EP(node,0x68);
    }
}

int title_04b70(int resource_id, int async_mode)
{
    unsigned long size;
    unsigned long end;
    unsigned long length;
    unsigned short *clear;
    int i;

    if (resource_id >= 10) {
        dbg_printf("Illegal Dbase %d \n", resource_id);
        return 1;
    }
    if (g_engine_interface.context_004->mode_09c == 1)
        return 0;
    if (g_engine_interface.context_004->blocked_0df != 0)
        return 0;
    if (g_actor_resources[resource_id].residency_state == 3)
        return 0;
    g_title_frame_loading_slot = &g_actor_resources[resource_id];
    size = g_title_frame_loading_slot->entry_count * 4 + 4;
    length = g_title_frame_loading_slot->file_length;
    if (length == 0) {
        length = title_0c350((const char *)g_title_frame_loading_slot->path, "\\ANIMPSX.BIN");
        g_title_frame_loading_slot->file_length = length;
    }
    end = length + size;
    clear = (unsigned short *)title_0c450((void **)&g_actor_resources[resource_id].references,
                                                (end & ~0x7ff) + 0x1000, 0x20);
    if (clear == 0) {
        eng3_1a8f0(0);
        clear = (unsigned short *)title_0c450((void **)&g_actor_resources[resource_id].references,
                                                    (end & ~0x7ff) + 0x1000, 0x20);
    }
    if (clear != 0) {
        for (i = 0; i < g_title_frame_loading_slot->entry_count + 1; i++) {
            clear[i * 2] = 0;
            clear[i * 2 + 1] = 0;
        }
        g_actor_resources[resource_id].residency_state = 2;
        g_29d98 = end;
        g_22148 = resource_id;
        g_actor_resources[resource_id].unknown_012 = 1;
        g_6ee70 = g_engine_interface.context_004->tick_038;
        if (async_mode != 0) {
            g_engine_interface.context_004->load_complete = title_04e40;
            g_engine_interface.context_004->load_failed = title_04e60;
            title_0c2a0((const char *)g_title_frame_loading_slot->path, "\\ANIMPSX.BIN", 0,
                (unsigned char *)g_title_frame_loading_slot->references + size, length);
            return -1;
        }
        if (title_0c3f0((const char *)g_title_frame_loading_slot->path, "\\ANIMPSX.BIN",
                (unsigned char *)g_title_frame_loading_slot->references + size, length) != 0) {
            title_04e40();
            return 0;
        }
        title_04ea0(resource_id);
        return 0;
    }
    if (async_mode == 0)
        g_actor_resources[resource_id].residency_state = 0;
    return 1;
}

/* Resource list change: unload, upload the shape cells of every resident kind. The twin of TITLE 0x48a0. */
void eng3_08340(const unsigned char *first, const unsigned char *second)
{
    int j;
    unsigned short *p;
    long *d;
    long *src;
    unsigned char *s;
    unsigned char *q;
    unsigned short *e;
    unsigned char n;
    int i;

    g_29d94 = 0;
    g_29d90 = 0;
    eng3_089e0(first, second);
    title_0c310(0);
    eng3_08a80();
    eng3_084b0(first, second);
    if (g_eng3_shape_count_40788)
        g_actor_resources[0].residency_state = 3;
    for (j = 1; j < 10; j++) {
        p = (unsigned short *)g_actor_resources[j].references;
        if (p != 0 && g_actor_resources[j].residency_state == 3) {
            for (i = 0; i <= g_actor_resources[j].entry_count; i++) {
                p[0] = 0;
                p[1] = 0;
                p += 2;
            }
            for (i = 1; i <= g_actor_resources[j].entry_count; i++) {
                d = (long *)g_actor_resources[j].references + g_actor_resources[j].entry_count + 2;
                if (d[i] & 0x40) {
                    s = (unsigned char *)d + (d[i] >> 8);
                    n = *s++;
                    if (n != 0) {
                        e = (unsigned short *)g_actor_resources[j].references + i * 2;
                        e[0] = 0x40;
                        q = s + (signed char)*s * 6 + 5;
                        src = d + *(unsigned short *)d + 1;
                        ((long *)g_engine_interface.opaque_010[0])[0] = src[0];
                        ((long *)g_engine_interface.opaque_010[0])[1] = src[1];
                        e[1] = title_03da0(q + 2, n, 0x40);
                    }
                }
            }
        }
    }
    title_0c6f0();
    title_041d0();
    title_0c6d0(0);
    title_0c700();
}
