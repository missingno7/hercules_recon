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
typedef struct Eng3CellPair {
    unsigned short first;
    unsigned short second;
} Eng3CellPair;
Eng3CellPair *g_eng3_cells_40584;
#include "map_hud_storage.h"
extern Eng3Map g_eng3_map_40650;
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
    delta = (int)((unsigned int)(coordinate - 0xc00) << 19) >> 19;
    eng3_07d10(owner, delta / 24);
}

void __cdecl eng3_082d0(void)
{
    int index;

    if (g_eng3_cells_40584 != 0)
        title_0c330(g_eng3_cells_40584);

    if (g_eng3_map_40650.count_18a != 0)
        title_0c450((void **)&g_eng3_cells_40584,
                    (unsigned long)(g_eng3_map_40650.count_18a * 4), 0);

    for (index = 0; index < g_eng3_map_40650.count_18a; ++index) {
        g_eng3_cells_40584[index].first = 0;
        g_eng3_cells_40584[index].second = 0;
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
    for (probes = 1; probes < 10; ++probes) {
        if (++candidate >= 10)
            candidate = 1;
        if (g_eng3_records_39548[candidate].residency_state == 1) {
            g_eng3_resource_scan_index_3fa34 = candidate;
            eng3_08610(candidate, 1);
            return;
        }
    }
    g_eng3_resource_scan_index_3fa34 = candidate;
}

void __cdecl eng3_085a0(void)
{
    int index;

    for (index = 1; index < 10; ++index) {
        int state = g_eng3_records_39548[index].residency_state;
        if (state == 4)
            title_04f00(index);
        if (state == 7) {
            title_04f00(index);
            g_eng3_records_39548[index].residency_state = 6;
        }
    }
}

/* Unload every resident actor kind that neither 0xff-terminated list names. */
void __cdecl eng3_089e0(const unsigned char *keep_first,
                         const unsigned char *keep_second)
{
    int index;

    for (index = 0; index < 10; ++index) {
        unsigned char value;

        if (g_eng3_records_39548[index].residency_state == 0)
            continue;
        if (keep_first != 0) {
            const unsigned char *entry = keep_first;
            for (value = *entry++; value != 0xff; value = *entry++)
                if (index == value)
                    goto next_index;
        }
        if (keep_second != 0) {
            const unsigned char *entry = keep_second;
            for (value = *entry++; value != 0xff; value = *entry++)
                if (index == value)
                    goto next_index;
        }
        title_04ea0(index);
    next_index:;
    }
    eng3_085a0();
}

/* Arithmetic of the PSX getTPage() libgpu macro. */
#define ENG3_TPAGE(tp, abr, x, y) \
    ((((tp) & 3) << 7) | (((abr) & 3) << 5) | (((y) & 0x100) >> 4) | \
     (((x) & 0x3ff) >> 6) | (((y) & 0x200) << 2))

void __cdecl eng3_08a80(void)
{
    int index;
    Eng3SpriteCell *cell = g_eng3_sprite_cells_42560;

    for (index = 0; index < 256; ++index, ++cell) {
        int band;

        cell->mask_00 = 0;
        band = ((index / 8) & 1) + ((index / 64) & 2);
        /* Native 0x8abd..0x8ac2 keeps the row sign at the 0x100 place. */
        cell->w_02 = (unsigned short)ENG3_TPAGE(1, 0, (band / 2) * 128 + 768,
                                             -((band & 1) << 8) & 0x100);
    }

    g_eng3_sprite_cells_42560[0].mask_00 = 15;
    g_eng3_sprite_cells_42560[16].mask_00 = 15;
    g_eng3_sprite_cells_42560[4].mask_00 = 15;
    g_eng3_sprite_cells_42560[1].mask_00 = 15;
}
