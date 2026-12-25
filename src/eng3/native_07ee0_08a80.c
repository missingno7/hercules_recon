/* ENG3 address-based recovery for targets in the 0x7ee0..0x8a80 region.
 * This is a new owner unit; the original compiler-unit identity is unknown.
 * Instruction-level evidence is in work/m3a/packets/. */
/* Measured compiler steering (owner ruling 2026-12-24): one whole-unit context, <windows.h>, closes 0x8a80
 * and preserves all equal rows. It does not identify the original includes. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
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
Eng3CellPair *g_cur_cells_var;
#include "map_hud_storage.h"
extern Eng3Map g_eng3_map_40650;
long g_eng3_resource_scan_index_3fa34;

/* The native initializer touches mask_00/w_02 at each 12-byte stride for
 * indices 0..255; the renderer reads those records at the same stride. */
Eng3SpriteCell g_render_cells[256];

extern void title_04a40(const unsigned char *values, int index);
extern void title_04ea0(int index);
extern void title_04f00(int index);
extern void title_0c330(void *value);
extern void *title_0c450(void **address, unsigned long bytes, unsigned long flags);

extern ActorResource g_actor_resources[10];
extern void __cdecl eng3_07d10(void *owner, int offset);
extern int title_04b70(int resource_id, int async_mode);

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

    if (g_cur_cells_var != 0)
        title_0c330(g_cur_cells_var);

    if (g_eng3_map_40650.count_18a != 0)
        title_0c450((void **)&g_cur_cells_var,
                    (unsigned long)(g_eng3_map_40650.count_18a * 4), 0);

    for (index = 0; index < g_eng3_map_40650.count_18a; ++index) {
        g_cur_cells_var[index].first = 0;
        g_cur_cells_var[index].second = 0;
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

/* Start loading the next requested resource kind, round robin. The twin of TITLE 0x4aa0. */
void __cdecl eng3_08540(void)
{
    int n;

    if (g_engine_interface.context_004->mode_09c != 0 ||
        g_engine_interface.context_004->blocked_0df != 0)
        return;
    for (n = 1; n < 10; n++) {
        g_eng3_resource_scan_index_3fa34++;
        if (g_eng3_resource_scan_index_3fa34 >= 10)
            g_eng3_resource_scan_index_3fa34 = 1;
        if (g_actor_resources[g_eng3_resource_scan_index_3fa34].residency_state == 1) {
            title_04b70(g_eng3_resource_scan_index_3fa34, 1);
            return;
        }
    }
}

void __cdecl eng3_085a0(void)
{
    int index;

    for (index = 1; index < 10; ++index) {
        int state = g_actor_resources[index].residency_state;
        if (state == 4)
            title_04f00(index);
        if (state == 7) {
            title_04f00(index);
            g_actor_resources[index].residency_state = 6;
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

        if (g_actor_resources[index].residency_state == 0)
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
#define getTPage(tp, abr, x, y) \
    ((((tp) & 3) << 7) | (((abr) & 3) << 5) | (((y) & 0x100) >> 4) | \
     (((x) & 0x3ff) >> 6) | (((y) & 0x200) << 2))

void __cdecl eng3_08a80(void)
{
    int i;
    int c;
    Eng3SpriteCell *p;

    p = g_render_cells;
    for (i = 0; i < 256; i++) {
        p->mask_00 = 0;
        c = ((i / 64) & 2) + ((i / 8) & 1);
        p->w_02 = getTPage(1, 0, (c / 2) * 128 + 768, (c & 1) * 256);
        p++;
    }
    g_render_cells[0].mask_00 = 15;
    g_render_cells[16].mask_00 = 15;
    g_render_cells[4].mask_00 = 15;
    g_render_cells[1].mask_00 = 15;
}
