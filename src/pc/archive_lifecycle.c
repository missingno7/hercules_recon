#include <stdio.h>

#define HERC_COMPLETE_OWNER_DECLARATIONS_ONLY 1
#include "archive_array_prefixes.c"
#undef HERC_COMPLETE_OWNER_DECLARATIONS_ONLY
extern FILE *g_archive_stream;
extern unsigned long g_archive_directory_count;

/* The byte strings are read directly from the verified PC image. */
extern char g_archive_read_mode[];
extern char g_archive_filename[];
extern char g_archive_init_open_failure[];
extern char g_archive_init_read_failure[];
extern char g_archive_init_sort_failure[];
extern void __cdecl archive_fatal(const char *message);

void __cdecl archive_initialize(void)
{
    ArchiveOwnerDirectoryEntry *entry;
    unsigned long next_key;
    int outer;
    int inner;
    unsigned long clear_index;
    unsigned long next_offset;

    /* Original5035/5049 REP STOSD domains, without separate allocations. */
    for (clear_index = 0; clear_index < 3072UL; ++clear_index)
        g_archive_array_state_5177d0.dwords[clear_index] = 0;
    for (clear_index = 3072UL; clear_index < 4096UL; ++clear_index)
        g_archive_array_state_5177d0.dwords[clear_index] = 0xffffffffUL;

    g_archive_stream = fopen(g_archive_filename, g_archive_read_mode);
    if (g_archive_stream == NULL)
        archive_fatal(g_archive_init_open_failure);

    if (fread(g_archive_directory, 0x3000UL, 1UL, g_archive_stream) != 1UL)
        archive_fatal(g_archive_init_read_failure);

    g_archive_directory_count = 0UL;
    if (g_archive_directory[0].key != 0UL) {
        entry = g_archive_directory;
        while (entry < g_archive_directory + 1024) {
            /* Native50b3 reads entry+0xc, including directory[1024]'s
             * address (the first logical position). Form the read within
             * the complete owner, not through a one-past row pointer. */
            next_offset = (unsigned long)((unsigned char *)entry -
                g_archive_array_state_5177d0.bytes) + 12UL;
            next_key = g_archive_array_state_5177d0.dwords[next_offset >> 2];
            ++entry;
            ++g_archive_directory_count;
            if (next_key == 0UL)
                break;
        }
    }

    if ((long)g_archive_directory_count <= 0L)
        return;

    for (outer = 0; outer < (int)g_archive_directory_count; ++outer) {
        for (inner = outer + 1; inner < (int)g_archive_directory_count; ++inner) {
            if (g_archive_directory[inner].key <= g_archive_directory[outer].key)
                archive_fatal(g_archive_init_sort_failure);
        }
    }
}
