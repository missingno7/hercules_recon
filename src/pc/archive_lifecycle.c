#include "archive_arrays.h"
#include <stdio.h>

extern FILE *g_archive_stream;
extern unsigned long g_archive_directory_count;

/* The byte strings are read directly from the verified PC image. */
extern void __cdecl archive_fatal(const char *message);

void __cdecl archive_initialize(void)
{
    int outer;
    int inner;
    unsigned long clear_index;

    /* Original5035/5049 REP STOSD domains, without separate allocations. */
    for (clear_index = 0; clear_index < 3072UL; ++clear_index)
        g_archive_array_state_5177d0.dwords[clear_index] = 0;
    for (clear_index = 3072UL; clear_index < 4096UL; ++clear_index)
        g_archive_array_state_5177d0.dwords[clear_index] = 0xffffffffUL;

    g_archive_stream = fopen("hercules.fs", "rb");
    if (g_archive_stream == NULL)
        archive_fatal("PC_InitFileSys(1)");

    if (fread(g_archive_array_state_5177d0.fields.directory, 0x3000UL, 1UL, g_archive_stream) != 1UL)
        archive_fatal("PC_InitFileSys(2)");

    /* Native50b3 reads entry+0xc, including directory[1024]'s address (the
     * first logical position), so the read stays within the complete owner. */
    for (g_archive_directory_count = 0UL;
         g_archive_array_state_5177d0.dwords[g_archive_directory_count * 3UL] != 0UL;
         ++g_archive_directory_count) {
        if ((long)g_archive_directory_count >= 1024L)
            break;
    }

    for (outer = 0; outer < (int)g_archive_directory_count; ++outer) {
        for (inner = outer + 1; inner < (int)g_archive_directory_count; ++inner) {
            if (g_archive_array_state_5177d0.fields.directory[inner].key <= g_archive_array_state_5177d0.fields.directory[outer].key)
                archive_fatal("PC_InitFileSys(3)");
        }
    }
}
