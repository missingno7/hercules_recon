#include "engine_interface.h"
#include "../eng1/resource_runtime_data.h"
#include "port_diagnostics.h"
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef short s16;
typedef unsigned long u32;
extern u8 g_mode_lookup_5df0b[];

#if HERC_PORT_DIAGNOSTICS
#include "../eng1/incomplete.h"
#include "../eng1/read_policy.h"
/* Port-only checks (docs/port_instrumentation.md). Offsets are bytes from the
 * complete 70d5c object, which owns every group row, cumulative word, offset
 * and pointer below. A diagnostic boundary is not a native clamp or a
 * capacity claim; accesses past the object stay in config/eng1/incomplete.json. */
static void rebind_range(u32 offset, u32 width, u32 entry)
{
    if (offset > (u32)sizeof(ResourceRebindState) - width)
        eng1_incomplete_behavior(entry,
            "resource state access leaves the proven 70d5c..70ed8 object");
}
/* Reads only: strict verification keeps the boundary; the playable
 * diagnostic host may admit an unproven section-image read at the native
 * element address (owner ruling 2026-12-06). Stores keep rebind_range. */
static void rebind_read_range(u32 offset, u32 width, u32 entry)
{
    /* The element index of the access, as the signed 32-bit displacement
     * of the native addressing (width is 2 or 4). */
    if (offset > (u32)sizeof(ResourceRebindState) - width)
        eng1_unproven_read(entry, entry, 0x70d5cUL,
            &g_resource_rebind_state_70d5c,
            (long)(offset & ~(width - 1UL)) / (long)width, width, width,
            "resource state access leaves the proven 70d5c..70ed8 object");
}
#endif

/* The original indexes these tables without a bound, so a large count writes
 * later fields of the same object: they are reached through its WORD and
 * DWORD views. */
void __cdecl resource_select_group(int selector);

/* A field holds the byte distance from itself to its target. */
#define RELATIVE(field) ((u8 *)((field) + (*(field) >> 2)))

void __cdecl resource_rebuild_blob(void)
{
    u32 count_2;
    u32 count_3;
    u16 *header;
    int rows;
    u32 count_1;
    long packed;
    int i;
    u32 count_4;
    u32 *field;
    u16 count_5;

    header = (u16 *)(g_resource_root + 8);
    rows = *header++;
    count_1 = *header++;
    count_2 = *header++;
    count_3 = *header++;
    count_4 = *header++;
    count_5 = *header;
    g_header_byte_70ecd = count_3;
    g_root_count_70ed2 = count_5;
    g_root_count_70ed0 = rows;
    g_root_count_70ed1 = count_4;
    g_root_count_70ed3 = count_1;
    g_clear_byte_70ecc = 0;

    field = (u32 *)(header + 9);
    g_header_pointer_70d28 = RELATIVE(field);
    field++;
    g_header_pointer_70d30 = RELATIVE(field);
    field++;
    packed = *field;
    field++;
    g_packed_byte_70cf0 = (u8)packed;
    g_packed_byte_70cf1 = (u8)(packed >> 8);
    g_packed_byte_70cf2 = (u8)(packed >> 16);

    i = 0;
    while (i < rows) {
        HERC_PORT_ONLY(rebind_range((u32)i * 4UL, 4, 0x20670UL));
        g_resource_rebind_state_70d5c.dwords[i++] = (u32)RELATIVE(field);
        field++;
    }

    g_header_pointer_70d58 = RELATIVE(field);
    field++;
    g_header_pointer_70d54 = RELATIVE(field);
    field++;
    g_header_pointer_70d50 = RELATIVE(field);
    field++;
    g_header_pointer_70d44 = RELATIVE(field);
    field++;
    g_header_pointer_70d34 = (u8 *)field;
    g_header_pointer_70d2c = (u8 *)&field[count_2 - 1];
    g_engine_header_pointer_cell = (u8 *)&field[count_2 + count_3];
    g_header_pointer_70d3c = (u8 *)&field[count_2 + count_3 + count_4];
    g_header_pointer_70d4c = (u8 *)&field[count_2 + count_3 + count_4 + count_5];
    g_header_pointer_70d40 = (u8 *)&field[count_2 + count_3 + count_4 + count_5 + count_1];
    g_mode_table_value_70d00 = g_mode_lookup_5df0b[(s8)g_engine_interface.context_004->unknown_000[0] * 28];
    resource_select_group((int)g_special_frame_index_value);
}

void __cdecl resource_select_group(int selector)
{
    u8 *row;
    int i;
    int total;

    if (selector > g_root_count_70ed0)
        return;

    HERC_PORT_ONLY(rebind_read_range((u32)selector * 4UL, 4, 0x20830UL));
    row = (u8 *)g_resource_rebind_state_70d5c.dwords[selector];
    g_group_count_70ece = row[0];
    g_group_flag_70ecf = row[2];
    g_selected_width_70d12 = *(u16 *)(row + 4);
    g_element_width_70d14 = *(u16 *)(row + 6);
    g_group_reset_count_70dac = 0;
    /* 0x2087d reads the row pointer again after the reset-count store. */
    HERC_PORT_ONLY(rebind_read_range((u32)selector * 4UL, 4, 0x20830UL));
    g_header_pointer_70d6c = (u8 *)g_resource_rebind_state_70d5c.dwords[selector]
        + *(s16 *)((u8 *)g_resource_rebind_state_70d5c.dwords[selector] + 10) + 10;

    total = 0;
    for (i = 0; i < g_group_count_70ece; i++) {
        total += *(u32 *)(row + 12 + i * 4);
        HERC_PORT_ONLY(rebind_range(0xf0UL + (u32)i * 2UL, 2, 0x20830UL));
        g_resource_rebind_state_70d5c.words[0xf0 / 2 + i] = (u16)total;
        /* 0x208aa reads the count again: the WORD store can replace it. */
    }
    g_header_pointer_70d48 = row + 12 + g_group_count_70ece * 4;
    for (i = 0; i < 15; i++) {
        g_reset_dwords_70d70[i] = 0;
        g_reset_words_70dae[i] = 0;
    }
}

void __cdecl resource_rebuild_group_rows(void)
{
    u16 *block;
    int base;
    int step;
    int count;
    int i;
    s16 width;
    s16 offset;

    block = (u16 *)g_allocated_row_slots_71e40[g_special_frame_index_value * 8 + g_active_row_70d01];
    base = *block;
    count = g_group_count_70ece;
    step = (count + 2) & ~1;
    if (count > 0) {
        i = 0;
        do {
            HERC_PORT_ONLY(rebind_range(0xb0UL + (u32)i * 2UL, 2, 0x208f0UL));
            g_resource_rebind_state_70d5c.words[0xb0 / 2 + i] = block[i + 1];
            HERC_PORT_ONLY(rebind_range(0xd0UL + (u32)i * 2UL, 2, 0x208f0UL));
            g_resource_rebind_state_70d5c.words[0xd0 / 2 + i] = (u16)base;
            HERC_PORT_ONLY(rebind_range(0x70UL + (u32)i * 4UL, 4, 0x208f0UL));
            g_resource_rebind_state_70d5c.dwords[0x70 / 4 + i] = (u32)(block + step);
            /* 0x20956 and 0x2095d read the width and the stored offset after
             * the pointer store: the pointer of row 32 covers its offset. */
            width = g_element_width_70d14;
            HERC_PORT_ONLY(rebind_read_range(0xb0UL + (u32)i * 2UL, 2, 0x208f0UL));
            offset = (s16)g_resource_rebind_state_70d5c.words[0xb0 / 2 + i];
            step += (u32)(width * offset) * 2;
        } while (++i < g_group_count_70ece);
    }
}
