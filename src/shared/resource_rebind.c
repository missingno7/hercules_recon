#include "engine_interface.h"
#include "../eng1/resource_runtime_data.h"
#include "../eng1/incomplete.h"
#include "../eng1/read_policy.h"
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef short s16;
typedef unsigned long u32;
extern u8 g_mode_lookup_5df0b[];

/* Offsets are bytes from the complete 70d5c object. The three union arrays
 * share that allocation and retain the original BYTE/WORD/DWORD widths.
 * A diagnostic boundary is not a native clamp or a capacity claim. */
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
    /* The element index the union access uses, as the signed 32-bit
     * displacement of the native addressing (width is 2 or 4). */
    if (offset > (u32)sizeof(ResourceRebindState) - width)
        eng1_unproven_read(entry, entry, 0x70d5cUL,
            &g_resource_rebind_state_70d5c,
            (long)(offset & ~(width - 1UL)) / (long)width, width, width,
            "resource state access leaves the proven 70d5c..70ed8 object");
}
static u32 rebind_dword(u32 offset, u32 entry)
{
    rebind_read_range(offset, 4, entry);
    return g_resource_rebind_state_70d5c.dwords[offset >> 2];
}
static u16 rebind_word(u32 offset, u32 entry)
{
    rebind_read_range(offset, 2, entry);
    return g_resource_rebind_state_70d5c.words[offset >> 1];
}
static void rebind_store_dword(u32 offset, u32 value, u32 entry)
{
    rebind_range(offset, 4, entry);
    g_resource_rebind_state_70d5c.dwords[offset >> 2] = value;
}
static void rebind_store_word(u32 offset, u16 value, u32 entry)
{
    rebind_range(offset, 2, entry);
    g_resource_rebind_state_70d5c.words[offset >> 1] = value;
}

void __cdecl resource_select_group(int selector);

#define RELATIVE_FIELD(field) \
    ((field) + ((*(u32 *)(field) >> 2) * 4UL))

void __cdecl resource_rebuild_blob(void)
{
    u8 *root;
    u8 *cursor;
    u16 *header_words;
    u16 word_08;
    u16 word_0a;
    u16 word_0c;
    u16 word_0e;
    u16 word_10;
    u16 word_12;
    u32 packed;
    int i;

    root = g_resource_root;
    header_words = (u16 *)(root + 8);
    word_08 = header_words[0];
    word_0a = header_words[1];
    word_0c = header_words[2];
    word_0e = header_words[3];
    word_10 = header_words[4];
    word_12 = header_words[5];

    g_root_count_70ed0 = (u8)word_08;
    g_root_count_70ed1 = (u8)word_10;
    g_root_count_70ed2 = (u8)word_12;
    g_root_count_70ed3 = (u8)word_0a;
    g_header_byte_70ecd = (u8)word_0e;
    g_clear_byte_70ecc = 0;

    /* Native206b3 leaves EAX at root+0x12 after the six WORD reads;
     * native206ce adds0x12, so the first relative field is at root+0x24.
     * Starting at0x26 misreads both descriptor and group-pointer DWORDs. */
    cursor = root + 0x24;
    g_header_pointer_70d28 = RELATIVE_FIELD(cursor);
    cursor += 4;
    g_header_pointer_70d30 = RELATIVE_FIELD(cursor);
    cursor += 4;

    packed = *(u32 *)cursor;
    g_packed_byte_70cf0 = (u8)packed;
    g_packed_byte_70cf1 = (u8)(packed >> 8);
    g_packed_byte_70cf2 = (u8)(packed >> 16);
    cursor += 4;

    for (i = 0; i < (int)word_08; ++i) {
        rebind_store_dword((u32)i * 4UL,
            (u32)RELATIVE_FIELD(cursor), 0x20670UL);
        cursor += 4;
    }

    g_header_pointer_70d58 = RELATIVE_FIELD(cursor);
    cursor += 4;
    g_header_pointer_70d54 = RELATIVE_FIELD(cursor);
    cursor += 4;
    g_header_pointer_70d50 = RELATIVE_FIELD(cursor);
    cursor += 4;
    g_header_pointer_70d44 = RELATIVE_FIELD(cursor);
    cursor += 4;

    g_header_pointer_70d34 = cursor;
    g_header_pointer_70d2c = cursor + (long)word_0c * 4L - 4L;
    g_header_pointer_70d38 = cursor + ((long)word_0e + word_0c) * 4L;
    g_header_pointer_70d3c = cursor + ((long)word_10 + word_0e + word_0c) * 4L;
    g_header_pointer_70d4c = cursor + ((long)word_12 + word_10 + word_0e + word_0c) * 4L;
    g_header_pointer_70d40 = cursor + ((long)word_0a + word_10 + word_12 + word_0e + word_0c) * 4L;

    g_mode_table_value_70d00 = g_mode_lookup_5df0b[
        (int)(s8)g_engine_interface.context_004->unknown_000[0] * 28];
    resource_select_group((int)(s8)g_active_category_70cfe);
}

void __cdecl resource_select_group(int selector)
{
    int count;
    int i;
    u8 *row;
    u8 *relative_row;
    s16 relative_end;
    u32 total;
    u8 group_count;

    count = (int)(s8)g_root_count_70ed0;
    if (selector > count)
        return;

    row = (u8 *)rebind_dword((u32)selector * 4UL, 0x20830UL);
    group_count = row[0];
    g_group_count_70ece = group_count;
    g_group_flag_70ecf = row[2];
    g_selected_width_70d12 = *(u16 *)(row + 4);
    g_element_width_70d14 = (s16)*(u16 *)(row + 6);
    g_group_reset_count_70dac = 0;

    /* Native 2087d reloads this pointer after the reset-count store. */
    relative_row = (u8 *)rebind_dword((u32)selector * 4UL, 0x20830UL);
    relative_end = *(s16 *)(relative_row + 0x0a);
    g_header_pointer_70d6c = relative_row + 0x0a + relative_end;

    total = 0;
    for (i = 0; i < (int)(s8)group_count; ++i) {
        total += *(u32 *)(row + 0x0c + i * 4);
        rebind_store_word(0xf0UL + (u32)i * 2UL,
                          (u16)total, 0x20830UL);
        /* Native 208aa reloads the BYTE after the overlapping WORD store. */
        group_count = g_group_count_70ece;
    }

    g_header_pointer_70d48 = row + (int)(s8)group_count * 4 + 0x0c;
    for (i = 0; i < 15; ++i) {
        g_reset_dwords_70d70[i] = 0;
        g_reset_words_70dae[i] = 0;
    }
}

void __cdecl resource_rebuild_group_rows(void)
{
    int category;
    int row_number;
    int count;
    u32 column_step;
    int i;
    u16 base_offset;
    s16 width;
    s16 row_offset;
    u8 *block;

    category = (int)(s8)g_active_category_70cfe;
    row_number = (int)(s8)g_active_row_70d01;
    block = g_allocated_row_slots_71e40[category * 8 + row_number];
    base_offset = *(u16 *)block;
    count = (int)(s8)g_group_count_70ece;
    if (count <= 0)
        return;

    column_step = ((u32)count + 2UL) & ~1UL;
    i = 0;
    do {
        row_offset = *(s16 *)(block + 2 + i * 2);
        rebind_store_word(0xb0UL + (u32)i * 2UL,
                          (u16)row_offset, 0x208f0UL);
        rebind_store_word(0xd0UL + (u32)i * 2UL,
                          base_offset, 0x208f0UL);
        rebind_store_dword(0x70UL + (u32)i * 4UL,
                          (u32)block + column_step * 2UL, 0x208f0UL);
        /* Native 20956/2095d reload width and stored offset after pointer
         * publication: row32's pointer aliases its own offset WORD. */
        width = g_element_width_70d14;
        row_offset = (s16)rebind_word(0xb0UL + (u32)i * 2UL, 0x208f0UL);
        column_step += (u32)(long)width * (u32)(long)row_offset * 2UL;
        ++i;
        /* Native 2096d reloads count; row64 can replace that BYTE. */
    } while (i < (int)(s8)g_group_count_70ece);
}
