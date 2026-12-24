/* ENG3 original-backed offset views. Original compiler-unit boundary unknown.
 * These accesses describe effects, not inferred payload capacities. */
#include "../shared/engine_interface.h"
#include "../shared/resource_record.h"
#include <string.h>

extern ActorResource g_eng3_records_39548[10];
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
extern unsigned short eng3_9da0(const unsigned char *, unsigned int, int);
extern void eng1_02b30(void *, int);
extern unsigned char title_04710(void *, int, int, int);
extern int dispatch_engine_2c7c0(int, int);
extern void dispatch_engine_2ca00(void *);
extern unsigned char *g_eng3_frame_41448, *g_eng3_frame_4144c;
extern int title_0c760(void *);
extern void title_0c7b0(void);
extern int title_0c810(void *);
extern int title_0c840(void *);
extern int title_0c890(const void *, const void *);
extern unsigned char *g_header_pointer_70d38;
extern signed char g_root_count_70ed1;
#include "map_hud_storage.h"
extern Eng3Map g_eng3_map_40650;
extern void dispatch_local_2c60(short *, int, int);
extern unsigned char g_eng3_4254c;
extern long g_effect_level_6ee64;
extern unsigned long g_e3g_draw_count_3fa28;
extern unsigned short g_e3g_rect_35100[4];
extern void eng1_02a10(void *);
extern int eng3_24a80(void *);
extern void title_0c790(void);
extern void eng3_24f50(void *, unsigned long);
extern unsigned char *g_alternate_actor_pool, *g_eng3_middle_actor_pool, *g_eng3_actor_42540;
extern unsigned short g_title_object_alternate_high_start, g_pool_middle_high_base, g_object_normal_split;
extern unsigned long g_e3g_40528, g_e3g_4052c;
extern int g_eng3_42548;
extern unsigned char *g_frame_resource_list_734e4, *g_frame_owner_list_73490, *g_frame_actor_list_734f8;
typedef struct Eng3Rect { short x, y, w, h; } Eng3Rect;
extern Eng3Rect g_4d800[2];
extern void eng1_05370(void *, unsigned int, unsigned int);
extern void title_189e0(void *);
extern void title_02dc0(void *);
extern void eng3_08ca0(void *);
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


void eng3_07d10(void *owner, int offset)
{
    unsigned char *primitive = EP(owner,0x58);
    unsigned char *frame = g_eng3_frame_41448;
    unsigned char *commands = EP(owner,0x5c);
    unsigned char *chain;
    int count;
    short screen[4];    /* 8-byte record in the frame; only the pair at +4 is written */
    if (frame == g_eng3_frame_4144c)
        primitive += E16(owner,0x44) * 32;
    count = E16(owner,0x40) + 1;
    chain = frame + 0x2080;
    title_0c760(commands);
    title_0c7b0();
    commands += 8;
    while (--count != 0) {
        unsigned short x;
        int depth;
        unsigned char *link;
        title_0c810(primitive + 8);
        title_0c840(screen + 2);
        x = E16(primitive,8);
        E16(primitive,0x10) = (unsigned short)(x - screen[2] / 2048 + 2);
        E16(primitive,0x18) = (unsigned short)(offset + x);
        E16(primitive,0x12) = E16(primitive,0xa);
        depth = screen[2] & ~3;
        if (depth < 0) depth = 0;
        else if (depth > 0x1ff4) depth = 0x1ff4;
        link = chain - depth;
        E32(primitive,0) = E32(link,0);
        EP(link,0) = primitive;
        primitive += 32;
        title_0c760(commands);
        title_0c7b0();
        commands += 8;
    }
}

void eng3_08050(void)
{
    unsigned char *table = g_header_pointer_70d38;
    int index;
    for (index = 0; index < g_root_count_70ed1; ++index) {
        unsigned short *stream = (unsigned short *)(table + E32(table,0));
        unsigned int frames = *stream++;
        unsigned int period = *stream++;
        table += 4;
        if (period != 0 && (long)g_engine_interface.context_004->tick_038 % (int)period == 0) {
            short rectangle[4];
            long tick;
            int frame_index;
            unsigned long pixels;
            rectangle[0] = (short)*stream++;
            rectangle[1] = (short)*stream++;
            rectangle[2] = (short)*stream++;
            rectangle[3] = (short)*stream++;
            tick = g_engine_interface.context_004->tick_038;
            frame_index = (tick / (int)period) % (int)frames;
            pixels = (unsigned long)frame_index * (long)rectangle[2] * (long)rectangle[3];
            title_0c890(rectangle,stream + pixels);
        }
    }
}


/* Scroll offsets of the wrapped tiles, read as signed WORDs here (8190, 81a3).
 * Declared next to its user: with the declaration in the block above, VC5
 * forms the address as index+base instead of the original base+index. */
typedef struct Eng3CellPair { short first, second; } Eng3CellPair;
extern Eng3CellPair *g_eng3_cells_40584;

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
    delta_x += g_eng3_cells_40584[index].first;
    delta_y += g_eng3_cells_40584[index].second;
    x = (unsigned int)delta_x % width;
    y = (unsigned int)delta_y % height;
    g_eng3_cells_40584[index].first = (short)x;
    g_eng3_cells_40584[index].second = (short)y;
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

typedef struct E3gPolyFT3 {
    unsigned long tag;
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

typedef void (__cdecl *E3gActorIndexCallback)(void *, int);

typedef struct E3gEmitterDescriptor {
    unsigned short count, unknown_02;
    unsigned char unknown_04, period, unknown_06, unknown_07;
    short x, y, z;
    unsigned char red, green, blue, unknown_11, unknown_12, unknown_13;
    unsigned long callback, unknown_18, unknown_1c, texture;
} E3gEmitterDescriptor;

typedef struct E3gEmitter {
    long x, y, z;
    unsigned char unknown_00c[0x12];
    unsigned char clut_row, unknown_01f, unknown_020, unknown_021;
    unsigned char unknown_022[0x0e];
    unsigned short unknown_030, red, unknown_034, v_range;
    unsigned char unknown_038[2];
    unsigned short unknown_03a;
    unsigned char unknown_03c[4];
    unsigned short unknown_040, kind, count, green, blue;
    unsigned char unknown_04a[2];
    unsigned long unknown_04c;
    unsigned char unknown_050[8];
    unsigned char *prims;
    E3gPolyFT3 *second_prims;
    unsigned char unknown_060[4];
    unsigned char *records;
    unsigned char unknown_068[4];
    unsigned long unknown_06c;
    unsigned char unknown_070[0x8c];
    unsigned long texture, clut;
    unsigned char unknown_104[0x0c];
    E3gActorIndexCallback callback;
    unsigned char unknown_114[4];
    unsigned long unknown_118;
    unsigned char unknown_11c[4];
    const E3gEmitterDescriptor *descriptor;
} E3gEmitter;

int eng3_078f0(E3gEmitter *owner, const E3gEmitterDescriptor *descriptor)
{
    E3gPolyFT3 *first, *second;
    int count, quotient, i, prim_bytes, rec_bytes, page;
    owner->x = descriptor->x << 16;
    owner->y = descriptor->y << 16;
    owner->z = descriptor->z << 16;
    owner->red = descriptor->red;
    owner->green = descriptor->green;
    owner->blue = descriptor->blue;
    owner->count = descriptor->count;
    owner->unknown_040 = descriptor->unknown_02;
    owner->unknown_021 = descriptor->unknown_04;
    owner->kind = descriptor->unknown_07;
    owner->unknown_03a = 0x240;
    owner->unknown_04c = 0;
    owner->unknown_034 = 0;
    owner->unknown_030 = 0;
    owner->callback = (E3gActorIndexCallback)descriptor->callback;
    owner->unknown_118 = descriptor->unknown_18;
    owner->unknown_06c = descriptor->unknown_1c;
    owner->texture = descriptor->texture;
    owner->descriptor = descriptor;
    quotient = 256 / descriptor->period;
    count = owner->count;
    owner->v_range = (unsigned short)quotient;
    rec_bytes = count * 8;
    prim_bytes = count * 2 * sizeof(E3gPolyFT3);
    if (title_0c450((void **)&owner->prims, rec_bytes + prim_bytes + 0x400, 0) == 0)
        return 0;
    first = (E3gPolyFT3 *)owner->prims;
    owner->second_prims = (E3gPolyFT3 *)((unsigned char *)owner->prims + prim_bytes);
    owner->records = (unsigned char *)owner->second_prims + rec_bytes;
    memset(first, 0, rec_bytes + prim_bytes + 0x400);
    eng1_02b30(owner, descriptor->unknown_06);
    page = ((owner->kind & 3) << 5) | 0x195;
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
        owner->callback(owner, i);
    return 1;
}

void eng3_07b90(void *owner)
{
    unsigned short *rectangle = g_e3g_rect_35100;
    int coordinate;
    int remainder;
    int i;
    if (g_eng3_4254c != 0 || g_effect_level_6ee64 != 0x80)
        eng1_02a10(owner);
    if (E16(owner,0x40) == 0)
        return;
    if (E16(owner,0x40) > 20)
        E16(owner,0x40) = 20;
    coordinate = eng3_24a80(owner);
    if (coordinate == -1)
        E8(owner,0x1f) |= 8;
    if ((unsigned int)((int)(short)E16(owner,0xc)+128) > 0x240 ||
        (unsigned int)((int)(short)E16(owner,0xe)+128) > 0x1f0)
        return;
    title_0c790();
    eng3_24f50(owner,g_e3g_draw_count_3fa28 + (unsigned long)coordinate);
    (*(E3gActorIndexCallback *)((unsigned char *)owner+0x118))(owner,(coordinate/2)&0xfff);
    if (E8(g_engine_interface.context_004,4) != 0)
        return;
    ++g_e3g_draw_count_3fa28;
    remainder = (int)(0x100UL-E32(owner,0x4c));
    rectangle[1] = (unsigned short)(E16(owner,0x4c)+0x100);
    rectangle[3] = (unsigned short)remainder;
    rectangle[0] = 0x7f;
    rectangle[1] += 0x100;
    title_0c890(rectangle,EP(owner,0x64));
    rectangle[1] = 0x100;
    rectangle[3] = E16(owner,0x4c);
    rectangle[0] = 0x7f;
    rectangle[1] += 0x100;
    title_0c890(rectangle,EP(owner,0x64)+(unsigned long)(remainder/2)*4);
    E32(owner,0x4c) = (E8(owner,0x21)+E32(owner,0x4c)) & 0xff;
    for (i=0;i<4;++i) {
        (*(E3gActorIndexCallback *)((unsigned char *)owner+0x110))(owner,
            (long)(g_engine_interface.context_004->tick_038*8 + i) % (int)E16(owner,0x44));
    }
}


void eng3_08b20(void)
{
    unsigned char *node;
    unsigned char *owners;
    g_e3g_40528 = 0;
    g_e3g_4052c = 0;
    g_eng3_42548 = 1;
    g_frame_resource_list_734e4 = (unsigned char *)-1;
    g_frame_owner_list_73490 = (unsigned char *)-1;
    g_frame_actor_list_734f8 = (unsigned char *)-1;
    eng1_05370(g_alternate_actor_pool,g_title_object_alternate_high_start,0x94);
    eng1_05370(g_eng3_middle_actor_pool,g_pool_middle_high_base,0xec);
    eng1_05370(g_eng3_actor_42540,g_object_normal_split,0x134);
    g_4d800[0].y = (g_eng3_frame_41448 != g_eng3_frame_4144c) * 0x100;
    g_4d800[0].h = 0xf0;
    g_29d94 = 0;
    g_29d90 = 0;
    owners = g_frame_owner_list_73490;
    title_189e0(owners);
    node = g_frame_actor_list_734f8;
    while (node != (unsigned char *)-1) {
        if (E32(g_engine_interface.context_004,0x40) == 0)
            eng3_07b90(node);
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
        } else if (eng3_24a80(node) == -1) {
            E8(node,0x1f) |= 8;
        } else {
            eng3_08ca0(node);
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
    if (g_eng3_records_39548[resource_id].residency_state == 3)
        return 0;
    g_title_frame_loading_slot = &g_eng3_records_39548[resource_id];
    size = g_title_frame_loading_slot->entry_count * 4 + 4;
    length = g_title_frame_loading_slot->file_length;
    if (length == 0) {
        length = title_0c350((const char *)g_title_frame_loading_slot->path, "\\ANIMPSX.BIN");
        g_title_frame_loading_slot->file_length = length;
    }
    end = length + size;
    clear = (unsigned short *)title_0c450((void **)&g_eng3_records_39548[resource_id].references,
                                                (end & ~0x7ff) + 0x1000, 0x20);
    if (clear == 0) {
        eng3_1a8f0(0);
        clear = (unsigned short *)title_0c450((void **)&g_eng3_records_39548[resource_id].references,
                                                    (end & ~0x7ff) + 0x1000, 0x20);
    }
    if (clear != 0) {
        for (i = 0; i < g_title_frame_loading_slot->entry_count + 1; i++) {
            clear[i * 2] = 0;
            clear[i * 2 + 1] = 0;
        }
        g_eng3_records_39548[resource_id].residency_state = 2;
        g_29d98 = end;
        g_22148 = resource_id;
        g_eng3_records_39548[resource_id].unknown_012 = 1;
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
        g_eng3_records_39548[resource_id].residency_state = 0;
    return 1;
}

void eng3_08340(const unsigned char *first, const unsigned char *second)
{
    ActorResource *record;
    int index;
    unsigned short *clear;
    g_29d94 = 0;
    g_29d90 = 0;
    eng3_089e0(first, second);
    title_0c310(0);
    eng3_08a80();
    eng3_084b0(first, second);
    if (g_eng3_shape_count_40788 != 0)
        g_eng3_records_39548[0].residency_state = 3;
    /* Native 0x847b..0x8485 uses a signed address comparison. ptrdiff_t keeps
     * the address width on the modern host as well as the original Win32 ABI. */
    for (record = g_eng3_records_39548 + 1;
         (ptrdiff_t)record < (ptrdiff_t)(g_eng3_records_39548 + 10); ++record) {
        clear = (unsigned short *)record->references;
        if (clear == 0 || record->residency_state != 3)
            continue;
        for (index = 0; index <= record->entry_count; ++index) {
            clear[0] = 0;
            clear[1] = 0;
            clear += 2;
        }
        index = 1;
        if (record->entry_count >= 1) do {
            unsigned char *base = (unsigned char *)record->references +
                                  record->entry_count * 4 + 8;
            long packed = ((long *)base)[index];
            if (packed & 0x40) {
                const unsigned char *frame = base + (packed >> 8);
                unsigned char count = *frame++;
                if (count != 0) {
                    unsigned short *slot =
                        (unsigned short *)record->references + index * 2;
                    const unsigned char *payload;
                    const unsigned long *pair;
                    slot[0] = 0x40;
                    payload = frame + *(const signed char *)frame * 6 + 5;
                    pair = (const unsigned long *)(base +
                        *(const unsigned short *)base * 4 + 4);
                    ((unsigned long *)g_engine_interface.opaque_010[0])[0] = pair[0];
                    ((unsigned long *)g_engine_interface.opaque_010[0])[1] = pair[1];
                    slot[1] = eng3_9da0(payload + 2, count, 0x40);
                }
            }
        } while (++index <= record->entry_count);
    }
    title_0c6f0();
    title_041d0();
    title_0c6d0(0);
    title_0c700();
}
