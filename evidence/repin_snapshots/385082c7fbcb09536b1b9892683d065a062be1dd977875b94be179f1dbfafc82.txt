/* ENG3 address-based recovery for targets in the 0x7ee0..0x8a80 region.
 * This is a new owner unit; the original compiler-unit identity is unknown.
 * Instruction-level evidence is in work/m3a/packets/. */
#include "../shared/engine_interface.h"
#include "../shared/resource_record.h"

typedef struct Eng3SpriteCell {
    unsigned short mask_00;
    unsigned short w_02;
    unsigned short next_04[4];
} Eng3SpriteCell;

typedef char eng3_sprite_cell_size_is_12[sizeof(Eng3SpriteCell) == 12 ? 1 : -1];

/* Zero-filled ENG3 .data cells: direct whole-pointer access at RVA 0x40584,
 * signed-byte count at 0x4078a, and the index DWORD at 0x3fa34. */
void *g_eng3_cells_40584;
signed char g_eng3_cell_count_4078a;
long g_eng3_resource_scan_index_3fa34;

/* The native initializer touches mask_00/w_02 at each 12-byte stride for
 * indices 0..255; the renderer reads those records at the same stride. */
Eng3SpriteCell g_eng3_sprite_cells_42560[256];

extern void title_04a40(const unsigned char *values, int index);
extern void title_04ea0(int index);
extern void title_04f00(int index);
extern void title_0c330(void *value);
extern void *title_0c450(void **address, unsigned long bytes, unsigned long flags);

extern ActorResource g_eng3_records_39548[10];
extern void __cdecl eng3_07d10(void *owner, int offset);
extern void __cdecl eng3_08610(int index, int mode);

void __cdecl eng3_07ee0(void *owner, int coordinate)
{
    int delta;

    /* Native 0x7ee4..0x7f01 sign-extends the low 13 bits of (arg-0xc00),
     * then divides by 24 with truncation toward zero. */
    delta = (int)(((unsigned long)coordinate - 0x0c00UL) & 0x1fffUL);
    if (delta >= 0x1000)
        delta -= 0x2000;
    eng3_07d10(owner, delta / 24);
}

void __cdecl eng3_082d0(void)
{
    int count;
    int index;
    void *volatile *cell_address = &g_eng3_cells_40584;
    volatile signed char *cell_count = &g_eng3_cell_count_4078a;
    void *cells = *cell_address;

    if (cells != 0)
        title_0c330(cells);

    count = *cell_count;
    if (count != 0) {
        title_0c450(&g_eng3_cells_40584, (unsigned long)(count * 4), 0);
        count = *cell_count;
    }

    for (index = 0; index < count; ++index) {
        ((volatile unsigned short *)*cell_address)[index * 2] = 0;
        ((volatile unsigned short *)*cell_address)[index * 2 + 1] = 0;
        count = *cell_count;
    }
}

void __cdecl eng3_084b0(const unsigned char *first, const unsigned char *second)
{
    int index;

    for (index = 0; index < 10; ++index) {
        title_04a40(first, index);
        title_04a40(second, index);
    }
}

void __cdecl eng3_08540(void)
{
    int candidate;
    int probes;

    if (g_engine_interface.context_004->mode_09c != 0 ||
        g_engine_interface.context_004->blocked_0df != 0)
        return;

    candidate = (int)g_eng3_resource_scan_index_3fa34;
    probes = 1;
    for (;;) {
        ++candidate;
        if (candidate >= 10)
            candidate = 1;
        if (g_eng3_records_39548[candidate].residency_state == 1)
            break;
        ++probes;
        if (probes >= 10) {
            g_eng3_resource_scan_index_3fa34 = candidate;
            return;
        }
    }

    g_eng3_resource_scan_index_3fa34 = candidate;
    eng3_08610(candidate, 1);
}

void __cdecl eng3_085a0(void)
{
    int index;

    for (index = 1; index < 10; ++index) {
        unsigned short state = g_eng3_records_39548[index].residency_state;
        if (state == 4)
            title_04f00(index);
        if (state == 7) {
            title_04f00(index);
            g_eng3_records_39548[index].residency_state = 6;
        }
    }
}

static int eng3_list_contains(const unsigned char *list, int index)
{
    if (list == 0)
        return 0;
    while (*list != 0xff) {
        if ((int)*list == index)
            return 1;
        ++list;
    }
    return 0;
}

void __cdecl eng3_089e0(const unsigned char *keep_first,
                         const unsigned char *keep_second)
{
    int index;

    for (index = 0; index < 10; ++index) {
        if (g_eng3_records_39548[index].residency_state != 0 &&
            !eng3_list_contains(keep_first, index) &&
            !eng3_list_contains(keep_second, index))
            title_04ea0(index);
    }
    eng3_085a0();
}

void __cdecl eng3_08a80(void)
{
    int index;

    for (index = 0; index < 256; ++index) {
        int band;
        unsigned short value;

        /* Algebraic form of the positive-index x86 shifts and masks at
         * 0x8a90..0x8aeb. The source fields left untouched by the original
         * loop remain untouched here as well. */
        /* The native CDQ/AND corrections contribute zero because this loop's
         * index is always nonnegative. */
        band = ((index >> 3) & 1) + ((index >> 6) & 2);
        value = (unsigned short)(0x80 | ((band & 1) ? 0x10 : 0) |
                                ((band < 2) ? 0x0c : 0x0e));
        g_eng3_sprite_cells_42560[index].mask_00 = 0;
        g_eng3_sprite_cells_42560[index].w_02 = value;
    }

    g_eng3_sprite_cells_42560[0].mask_00 = 15;
    g_eng3_sprite_cells_42560[16].mask_00 = 15;
    g_eng3_sprite_cells_42560[4].mask_00 = 15;
    g_eng3_sprite_cells_42560[1].mask_00 = 15;
}
