/*
 * Ordinary-C reconstruction of ENG1.DLL RVA 0x20d30.
 *
 * The native routine is cdecl and takes signed whole-coordinate x/y/z plus
 * an ignored DWORD step. Its caller uses only the returned low WORD. The
 * first-word lane has a measured source prefix through index 6, then aliases
 * the existing mutable sequence owner for indices 7..13. The fourth-word lane
 * aliases that owner for indices 6..12. Higher indices remain explicitly
 * incomplete until their source owners and caller domain are proven.
 */
#include "incomplete.h"
#include "resource_runtime_data.h"
#include "grid_query_20d30.h"

typedef unsigned char grid_u8;
typedef unsigned short grid_u16;
typedef unsigned long grid_u32;
typedef long grid_s32;

typedef char grid_20d30_requires_32bit_pointer[(sizeof(void *) == 4) ? 1 : -1];
typedef char grid_20d30_requires_32bit_ulong[(sizeof(grid_u32) == 4) ? 1 : -1];

/* Existing mutable owner; do not copy its overlapping bytes into this file. */
extern grid_u8 g_actor_group_sequence_5e138[0x70];

static grid_u32 grid_20d30_sar8(grid_u32 bits)
{
    grid_u32 shifted;

    shifted = bits >> 8;
    if ((bits & 0x80000000UL) != 0)
        shifted |= 0xff000000UL;
    return shifted;
}

static void grid_20d30_unavailable(grid_u32 rva, const char *reason)
{
    eng1_incomplete_behavior(rva, reason);
    for (;;)
        ;
}

static grid_u32 grid_20d30_sequence_word(grid_u32 offset)
{
    grid_u8 *p;
    p = g_actor_group_sequence_5e138 + offset;
    return *(volatile grid_u32 *)(void *)p;
}

static grid_u32 grid_20d30_first_coefficient(grid_u32 index)
{
    if (index <= 6UL)
        return ((volatile grid_u32 *)g_eng1_grid_query_coefficient_prefix_5e0d0)[index * 4UL];
    if (index <= 13UL)
        return grid_20d30_sequence_word(index * 16UL - 104UL);
    grid_20d30_unavailable(0x5e0d0UL + index * 16UL,
        "0x20d30 first coefficient index has no source-owned value/view");
    return 0UL;
}

static grid_u32 grid_20d30_fourth_coefficient(grid_u32 index)
{
    if (index <= 5UL)
        return ((volatile grid_u32 *)g_eng1_grid_query_coefficient_prefix_5e0d0)[index * 4UL + 3UL];
    if (index <= 12UL)
        return grid_20d30_sequence_word(index * 16UL - 92UL);
    grid_20d30_unavailable(0x5e0dcUL + index * 16UL,
        "0x20d30 fourth coefficient index has no source-owned value/view");
    return 0UL;
}
