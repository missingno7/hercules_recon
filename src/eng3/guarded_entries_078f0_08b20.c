/* ENG3 original-backed offset views. Original compiler-unit boundary unknown.
 * These accesses describe effects, not inferred payload capacities. */
#include "../shared/engine_interface.h"
#include "../shared/resource_record.h"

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
extern signed char g_eng3_cell_count_4078a;
extern unsigned char *g_e3g_table_40664;
extern void *g_eng3_cells_40584;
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
extern unsigned short g_2bf6e, g_2bf58, g_2bf60;
extern unsigned long g_e3g_40528, g_e3g_4052c;
extern int g_eng3_42548;
extern unsigned char *g_frame_resource_list_734e4, *g_frame_owner_list_73490, *g_frame_actor_list_734f8;
extern unsigned short g_eng3_rect_35110[4];
extern void eng1_05370(void *, unsigned int, unsigned int);
extern void title_189e0(void *);
extern void title_02dc0(void *);
extern void eng3_08ca0(void *);
extern void (__cdecl *g_frame_callbacks_4d6f8[])(void *);
extern ActorResource *g_2d324;
extern unsigned long g_29d98, g_29d9c;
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
    unsigned char *frame = g_eng3_frame_41448;
    unsigned char *primitive = EP(owner,0x58);
    unsigned char *commands = EP(owner,0x5c);
    unsigned char *chain = frame + 0x2080;
    unsigned int count = E16(owner,0x40);
    short position[2];
    if (frame == g_eng3_frame_4144c)
        primitive += (unsigned int)E16(owner,0x44) * 32;
    title_0c760(commands);
    title_0c7b0();
    commands += 8;
    while (count-- != 0) {
        unsigned int x;
        int depth;
        unsigned char *link;
        title_0c810(primitive + 8);
        title_0c840(position);
        x = E16(primitive,8);
        E16(primitive,0x18) = (unsigned short)(offset + x);
        E16(primitive,0x10) = (unsigned short)(x - position[0] / 2048 + 2);
        E16(primitive,0x12) = E16(primitive,0xa);
        /* 0x7d7b and 0x7daf address the same first WORD across PUSH/cleanup. */
        depth = position[0] & ~3;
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
        unsigned char *stream = table + E32(table,0);
        unsigned int frames = E16(stream,0);
        unsigned int period = E16(stream,2);
        table += 4;
        stream += 4;
        if (period != 0 && (long)g_engine_interface.context_004->tick_038 % (int)period == 0) {
            short rectangle[4];
            long tick;
            int frame_index;
            unsigned long pixels;
            rectangle[0] = (short)E16(stream,0);
            rectangle[1] = (short)E16(stream,2);
            rectangle[2] = (short)E16(stream,4);
            rectangle[3] = (short)E16(stream,6);
            tick = g_engine_interface.context_004->tick_038;
            frame_index = (tick / (int)period) % (int)frames;
            pixels = (unsigned long)frame_index * (long)rectangle[2] * (long)rectangle[3];
            title_0c890(rectangle,stream + 8 + pixels * 2);
        }
    }
}


void eng3_08120(int index, int delta_x, int delta_y)
{
    unsigned char *entry;
    unsigned char *stream;
    unsigned int sx, sy, width, height, dx, dy;
    unsigned int x, y;
    unsigned long cell_offset = (unsigned long)index * 4;
    short rectangle[4];
    if (index >= g_eng3_cell_count_4078a)
        return;
    entry = g_e3g_table_40664 + (unsigned long)index * 4;
    stream = entry + E32(entry,0) + 6;
    sx = E16(stream,0);
    sy = E16(stream,2);
    width = E16(stream,4);
    height = E16(stream,6);
    dx = E16(stream,8);
    dy = E16(stream,10);
    x = ((unsigned long)(long)(short)E16(g_eng3_cells_40584,cell_offset) + (unsigned long)delta_x) % width;
    y = ((unsigned long)(long)(short)E16(g_eng3_cells_40584,cell_offset+2) + (unsigned long)delta_y) % height;
    E16(g_eng3_cells_40584,cell_offset) = (unsigned short)x;
    E16(g_eng3_cells_40584,cell_offset+2) = (unsigned short)y;
    rectangle[0] = (short)(dx+x);
    rectangle[1] = (short)(dy+y);
    rectangle[2] = (short)(width-x);
    rectangle[3] = (short)(height-y);
    dispatch_local_2c60(rectangle,sx,sy);
    rectangle[0] = (short)(dx+x);
    rectangle[1] = (short)dy;
    rectangle[2] = (short)(width-x);
    rectangle[3] = (short)y;
    dispatch_local_2c60(rectangle,sx,sy+height-y);
    sx += width-x;
    rectangle[0] = (short)dx;
    rectangle[1] = (short)(dy+y);
    rectangle[2] = (short)x;
    rectangle[3] = (short)(height-y);
    dispatch_local_2c60(rectangle,sx,sy);
    rectangle[0] = (short)dx;
    rectangle[1] = (short)dy;
    rectangle[2] = (short)x;
    rectangle[3] = (short)y;
    dispatch_local_2c60(rectangle,sx,sy+height-y);
}

typedef void (__cdecl *E3gActorIndexCallback)(void *, int);

int eng3_078f0(void *owner, const void *descriptor)
{
    unsigned char *first, *second;
    unsigned int count, bytes;
    int quotient, i;
    unsigned short page;
    unsigned char row;
    E32(owner,0) = (unsigned long)E16(descriptor,8) << 16;
    E32(owner,4) = (unsigned long)E16(descriptor,10) << 16;
    E32(owner,8) = (unsigned long)E16(descriptor,12) << 16;
    E16(owner,0x32) = E8(descriptor,14);
    E16(owner,0x46) = E8(descriptor,15);
    E16(owner,0x48) = E8(descriptor,16);
    E16(owner,0x44) = E16(descriptor,0);
    E16(owner,0x40) = E16(descriptor,2);
    E8(owner,0x21) = E8(descriptor,4);
    count = E16(owner,0x44);
    E16(owner,0x42) = E8(descriptor,7);
    E16(owner,0x3a) = 0x240;
    E32(owner,0x4c) = 0;
    E16(owner,0x34) = 0;
    E16(owner,0x30) = 0;
    E32(owner,0x110) = E32(descriptor,0x14);
    E32(owner,0x118) = E32(descriptor,0x18);
    E32(owner,0x6c) = E32(descriptor,0x1c);
    E32(owner,0xfc) = E32(descriptor,0x20);
    EP(owner,0x120) = (unsigned char *)descriptor;
    quotient = 256 / E8(descriptor,5);
    E16(owner,0x36) = (unsigned short)quotient;
    bytes = count * 72 + 0x400;
    if (title_0c450((void **)((unsigned char *)owner+0x58),bytes,0) == 0)
        return 0;
    first = EP(owner,0x58);
    EP(owner,0x5c) = first + count * 64;
    EP(owner,0x64) = first + count * 72;
    /* Native REP STOSD/STOSB 0x79fd..0x7a09 clears exactly this allocation. */
    {
        unsigned int j;
        for (j=0; j<bytes/4; ++j) E32(first,j*4) = 0;
        for (j=bytes & ~3U; j<bytes; ++j) E8(first,j) = 0;
    }
    eng1_02b30(owner,E8(descriptor,6));
    page = (unsigned short)(((E8(owner,0x42)&3)<<5)|0x195);
    second = first + count * 32;
    row = title_04710(EP(owner,0xfc),0x7650,256,0);
    E8(owner,0x1e) = row;
    E32(owner,0x100) = (unsigned short)dispatch_engine_2c7c0(0x300,row+0xe0);
    for (i=0;i<(int)count;++i) {
        int v;
        unsigned char high;
        dispatch_engine_2ca00(first);
        E8(first,7) |= 2;
        dispatch_engine_2ca00(second);
        E8(second,7) |= 2;
        E8(first,4) = E8(owner,0x32);
        E8(first,5) = E8(owner,0x46);
        E8(first,6) = E8(owner,0x48);
        E8(second,4) = E8(owner,0x32);
        E8(second,5) = E8(owner,0x46);
        E8(second,6) = E8(owner,0x48);
        E16(first,0x16) = page;
        E16(second,0x16) = page;
        E16(first,0xe) = E16(owner,0x100);
        E16(second,0xe) = E16(owner,0x100);
        v = (i*0x44 & ~3) % (256-quotient);
        E8(first,0xc) = 0xff;
        E8(first,0x14) = 0xff;
        E8(first,0x1c) = 0xff;
        high = (unsigned char)(quotient+v);
        E8(first,0x1d) = (unsigned char)v;
        E8(first,0xd) = high;
        E8(first,0x15) = high;
        E8(second,0xd) = high;
        E8(second,0x15) = high;
        E8(second,0xc) = 0xff;
        E8(second,0x14) = 0xff;
        E8(second,0x1c) = 0xff;
        E8(second,0x1d) = (unsigned char)v;
        first += 32;
        second += 32;
    }
    for (i=0;i<(int)count;++i)
        (*(E3gActorIndexCallback *)((unsigned char *)owner+0x110))(owner,i);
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
    rectangle[3] = (unsigned short)remainder;
    rectangle[0] = 0x7f;
    rectangle[1] = (unsigned short)(E16(owner,0x4c)+0x200);
    title_0c890(rectangle,EP(owner,0x64));
    rectangle[1] = 0x100;
    rectangle[3] = E16(owner,0x4c);
    rectangle[0] = 0x7f;
    rectangle[1] = 0x200;
    title_0c890(rectangle,EP(owner,0x64)+(unsigned long)(remainder/2)*4);
    E32(owner,0x4c) = (E8(owner,0x21)+E32(owner,0x4c)) & 0xff;
    for (i=0;i<4;++i) {
        long phase = (long)((unsigned long)i + g_engine_interface.context_004->tick_038*8);
        int frame = phase % (int)E16(owner,0x44);
        (*(E3gActorIndexCallback *)((unsigned char *)owner+0x110))(owner,frame);
    }
}


void eng3_08b20(void)
{
    unsigned char *node;
    g_e3g_40528 = 0;
    g_e3g_4052c = 0;
    g_eng3_42548 = 1;
    g_frame_resource_list_734e4 = (unsigned char *)-1;
    g_frame_owner_list_73490 = (unsigned char *)-1;
    g_frame_actor_list_734f8 = (unsigned char *)-1;
    eng1_05370(g_alternate_actor_pool,g_2bf6e,0x94);
    eng1_05370(g_eng3_middle_actor_pool,g_2bf58,0xec);
    eng1_05370(g_eng3_actor_42540,g_2bf60,0x134);
    g_eng3_rect_35110[3] = 0xf0;
    g_eng3_rect_35110[1] = (g_eng3_frame_41448 != g_eng3_frame_4144c) * 0x100;
    g_29d94 = 0;
    g_29d90 = 0;
    title_189e0(g_frame_owner_list_73490);
    node = g_frame_actor_list_734f8;
    while (node != (unsigned char *)-1) {
        if (E32(g_engine_interface.context_004,0x40) == 0)
            eng3_07b90(node);
        node = EP(node,0x68);
    }
    node = g_frame_resource_list_734e4;
    while (node != (unsigned char *)-1) {
        unsigned long flags = E32(node,0x54);
        if (flags & 0x40000000UL) {
            E16(node,0xc) = (unsigned short)((long)E32(node,0) >> 16);
            E16(node,0xe) = (unsigned short)((long)E32(node,4) >> 16);
            E16(node,0x10) = 4;
            title_02dc0(node);
        } else if (flags & 0x20000000UL) {
            g_frame_callbacks_4d6f8[E8(node,0x23)](node);
        } else if (eng3_24a80(node) == -1) {
            E8(node,0x1f) |= 8;
        } else {
            eng3_08ca0(node);
        }
        node = EP(node,0x68);
    }
}

int eng3_08610(int index, int mode)
{
    ActorResource *record;
    unsigned long bytes, end, allocation;
    unsigned long length;
    unsigned short *clear;
    int i;
    if (index >= 10) {
        dbg_printf("Illegal Dbase %d \n", index);
        return 1;
    }
    if (g_engine_interface.context_004->mode_09c == 1)
        return 0;
    if (g_engine_interface.context_004->blocked_0df != 0)
        return 0;
    if (g_eng3_records_39548[index].residency_state == 3)
        return 0;
    g_2d324 = &g_eng3_records_39548[index];
    bytes = (unsigned int)g_2d324->entry_count * 4 + 4;
    length = g_2d324->file_length;
    if (length == 0) {
        length = title_0c350(g_2d324->path, "\\ANIMPSX.BIN");
        g_2d324->file_length = length;
    }
    end = length + bytes;
    allocation = (end & 0xfffff800UL) + 0x1000;
    clear = title_0c450((void **)&g_eng3_records_39548[index].references, allocation, 0x20);
    if (clear == 0) {
        eng3_1a8f0(0);
        clear = title_0c450((void **)&g_eng3_records_39548[index].references, allocation, 0x20);
    }
    if (clear != 0) {
        record = g_2d324;
        for (i = 0; i < (int)record->entry_count + 1; ++i) {
            clear[0] = 0;
            clear[1] = 0;
            record = g_2d324;
            clear += 2;
        }
        g_eng3_records_39548[index].residency_state = 2;
        g_29d98 = end;
        g_22148 = index;
        g_eng3_records_39548[index].unknown_012 = 1;
        g_29d9c = g_engine_interface.context_004->tick_038;
        if (mode != 0) {
            g_engine_interface.context_004->load_complete = title_04e40;
            g_engine_interface.context_004->load_failed = title_04e60;
            record = g_2d324;
            title_0c2a0(record->path, "\\ANIMPSX.BIN", 0,
                        (unsigned char *)record->references + bytes, length);
            return -1;
        }
        if (title_0c3f0(record->path, "\\ANIMPSX.BIN",
                       (unsigned char *)record->references + bytes, length) != 0) {
            title_04e40();
            return 0;
        }
        title_04ea0(index);
        return 0;
    }
    if (mode == 0)
        g_eng3_records_39548[index].residency_state = 0;
    return 1;
}

void eng3_08340(const unsigned char *first, const unsigned char *second)
{
    ActorResource *record;
    int index;
    g_29d94 = 0;
    g_29d90 = 0;
    eng3_089e0(first, second);
    title_0c310(0);
    eng3_08a80();
    eng3_084b0(first, second);
    if (g_eng3_shape_count_40788 != 0)
        g_eng3_records_39548[0].residency_state = 3;
    for (record = &g_eng3_records_39548[1];
         record < &g_eng3_records_39548[10]; ++record) {
        unsigned short *clear = (unsigned short *)record->references;
        if (clear == 0 || record->residency_state != 3)
            continue;
        index = 0;
        do {
            clear[0] = 0;
            clear[1] = 0;
            clear += 2;
            ++index;
        } while (index <= (int)record->entry_count);
        for (index = 1; index <= (int)record->entry_count; ++index) {
            unsigned char *base = (unsigned char *)record->references +
                                  (unsigned int)record->entry_count * 4 + 8;
            long packed = ((long *)base)[index];
            if (packed & 0x40) {
                const unsigned char *frame = base + (packed >> 8);
                unsigned int count = *frame++;
                if (count != 0) {
                    unsigned short *slot =
                        (unsigned short *)record->references + index * 2;
                    const unsigned char *payload;
                    const unsigned long *pair;
                    slot[0] = 0x40;
                    payload = frame + (int)*(const signed char *)frame * 6 + 7;
                    pair = (const unsigned long *)(base +
                        (unsigned int)*(const unsigned short *)base * 4 + 4);
                    *(unsigned long *)g_engine_interface.opaque_010[0] = pair[0];
                    ((unsigned long *)g_engine_interface.opaque_010[0])[1] = pair[1];
                    slot[1] = eng3_9da0(payload, count, 0x40);
                }
            }
        }
    }
    title_0c6f0();
    title_041d0();
    title_0c6d0(0);
    title_0c700();
}
