/* HERCULES.EXE original object 0x4e10..0x5350: archive
 * One unit from archive_names.c, exe_helpers.c, archive_lifecycle.c, archive_shutdown.c, archive_backend.c,
 * archive_positions.c, archive_read.c and the storage files of its cells. The order of functions, initialized data
 * and zero storage is the original's; names are working names. */
#include <string.h>

/* One shared-scratch view; these external bounds are intentionally unknown. */
extern char g_archive_scratch[];

char * __cdecl archive_normalize_name(const char *input)
{
    unsigned char value;
    int start;
    int i;

    start = 100;
    if (input != NULL && *input != '\0') {
    for (i = 0; input[i] != '\0'; ++i) {
        value = input[i];
        g_archive_scratch[100 + i] = (char)(value >= 'a' && value <= 'z' ?
                                            value - 0x20 : value);
    }
    g_archive_scratch[100 + i] = '\0';

    if (g_archive_scratch[101] != ':') {
        if (g_archive_scratch[100] != '\\') {
            start = 99;
            g_archive_scratch[99] = '\\';
        }
        --start;
        g_archive_scratch[start] = ':';
        --start;
        g_archive_scratch[start] = 'M';
    }

    switch ((signed char)g_archive_scratch[start]) {
    case 'O':
        start -= 12;
        memcpy(&g_archive_scratch[start], "M:\\GRAFIX\\MAPS", 15);
        g_archive_scratch[start + 14] = '\\';
        return &g_archive_scratch[start];
    case 'P':
        start -= 12;
        memcpy(&g_archive_scratch[start], "M:\\GRAFIX\\CHOP", 15);
        g_archive_scratch[start + 14] = '\\';
        return &g_archive_scratch[start];
    case 'Q':
    case 'R':
        start -= 15;
        memcpy(&g_archive_scratch[start], "M:\\LANGUAGE\\SONIX", 18);
        g_archive_scratch[start + 17] = '\\';
        return &g_archive_scratch[start];
    case 'N':
    default:
        start += 3;
        while (g_archive_scratch[start] != '\\' &&
               g_archive_scratch[start] != '\0')
            ++start;
        --start;
        g_archive_scratch[start] = ':';
        g_archive_scratch[start - 1] = 'M';
        return &g_archive_scratch[start - 1];
    case 'M':
        return &g_archive_scratch[start];
    }
    }
    return NULL;
}
int name_hash(const char *name)
{
    int length, sum = 0, shift = 0;
    for (length = 0; name[length]; length++) {
        sum += name[length] << shift;
        shift += 8;
        if (shift > 24) shift = 0;
    }
    return sum + length;
}
#include "archive_arrays.h"
#include <stdio.h>

extern FILE *g_archive_stream;
extern unsigned long g_archive_directory_count;

extern void __cdecl archive_fatal(const char *message);
extern char g_open_mode_rb[];             /* "rb" at 35fe4, a variable of the file unit */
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

    g_archive_stream = fopen("hercules.fs", g_open_mode_rb);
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

/* All reviewed paths reach this cleanup through a tail jump and discard EAX.
   Historical formal return type remains unproved. */
void __cdecl archive_shutdown(void)
{
    if (g_archive_stream != NULL)
        fclose(g_archive_stream);
    g_archive_stream = NULL;
}
extern int g_archive_last_stream_handle;
extern char * __cdecl archive_normalize_name(const char *path);
extern int __cdecl name_hash(const char *path);

int __cdecl archive_open(const char *path, const char *ignored_mode)
{
    char message[1024];
    unsigned long key;
    unsigned long row_key;
    int lower;
    int upper;
    int row;
    int old_row;

    (void)ignored_mode;
    key = name_hash(archive_normalize_name(path));
    row = (int)g_archive_directory_count;
    upper = row;
    lower = 0;
    row >>= 1;

    while (key != g_archive_array_state_5177d0.fields.directory[row].key && lower < upper - 1) {
        row_key = g_archive_array_state_5177d0.fields.directory[row].key;
        if (key < row_key) {
            upper = row;
            row = ((upper - lower) >> 1) + lower;
        } else {
            old_row = row;
            row = ((upper - lower) >> 1) + lower;
            lower = old_row;
        }
    }

    if (key != g_archive_array_state_5177d0.fields.directory[row].key) {
        sprintf(message, "PC_fopen(\"%s\")", path);
        archive_fatal(message);
    }

    g_archive_array_state_5177d0.fields.logical_positions[row] = 0;
    return row + 1;
}
int __cdecl archive_close(int handle)
{
    g_archive_array_state_5177d0.fields.logical_positions[handle - 1] = -1;
    return 0;
}

size_t __cdecl archive_read(
    void *destination, size_t item_size, size_t item_count, int handle)
{
    unsigned long position;
    unsigned long file_length;
    size_t divisor;
    size_t items_read;

    if (g_archive_last_stream_handle != handle ||
        (unsigned long)g_archive_array_state_5177d0.fields.logical_positions[handle - 1] == 0) {
        position = (unsigned long)g_archive_array_state_5177d0.fields.logical_positions[handle - 1];
        g_archive_last_stream_handle = handle;
        (void)fseek(g_archive_stream,
                    (long)(g_archive_array_state_5177d0.fields.directory[handle - 1].offset + position), 0);
    }

    position = (unsigned long)g_archive_array_state_5177d0.fields.logical_positions[handle - 1];
    file_length = g_archive_array_state_5177d0.fields.directory[handle - 1].length;
    if (position + item_size * item_count >= file_length) {
        divisor = item_size;
        if (divisor == 0)
            divisor = 1;
        item_count = (size_t)((file_length - position) / divisor);
    }

    items_read = fread(destination, item_size, item_count, g_archive_stream);
    g_archive_array_state_5177d0.fields.logical_positions[handle - 1] = (int)(
        (unsigned long)g_archive_array_state_5177d0.fields.logical_positions[handle - 1] +
        (unsigned long)(items_read * item_size));
    return items_read;
}

int __cdecl archive_seek(int handle, long offset, int origin)
{
    switch (origin) {
    default:
        g_archive_array_state_5177d0.fields.logical_positions[handle - 1] = offset;
        break;
    case 2:
        g_archive_array_state_5177d0.fields.logical_positions[handle - 1] = g_archive_array_state_5177d0.fields.directory[handle - 1].length + offset;
        break;
    case 1:
        g_archive_array_state_5177d0.fields.logical_positions[handle - 1] += offset;
        break;
    }
    if (g_archive_array_state_5177d0.fields.logical_positions[handle - 1] > g_archive_array_state_5177d0.fields.directory[handle - 1].length)
        g_archive_array_state_5177d0.fields.logical_positions[handle - 1] = g_archive_array_state_5177d0.fields.directory[handle - 1].length;
    return fseek(g_archive_stream, g_archive_array_state_5177d0.fields.directory[handle - 1].offset +
                 g_archive_array_state_5177d0.fields.logical_positions[handle - 1], 0);
}

long __cdecl archive_position(int handle)
{
    return g_archive_array_state_5177d0.fields.logical_positions[handle - 1];
}
/* @data begin: initialized variables of this object in original address order. */
extern struct EngineInterface g_host_engine_interface;
void *g_host_engine_source_table_cell_365a0 = &g_host_engine_interface;
int g_archive_last_stream_handle = -1;
/* @data end */
/* @zero-storage begin: this object's zero storage in original address order.
 * Explicit zero initializers keep definition order in VC5's .bss; names are provisional. */
#include "../shared/resource_context.h"
ResourceCallbackContext g_resource_context_storage = {0};                /* 215c98 interface table word 1 */
unsigned char g_host_source_arena[0x300000] = {0};                       /* 2177d0 interface table word 2, length word 3 */
ArchiveArrayState g_archive_array_state_5177d0 = {0};                    /* 5177d0 */
char g_archive_scratch[1024] = {0};                                      /* 51b7d0 */
FILE *g_archive_stream = 0;                                              /* 51bbd0 */
unsigned long g_archive_directory_count = 0;                             /* 51bbd4 */
/* Tentative definitions: C communal storage, which LINK places after every .bss. */
unsigned char g_host_source_auxiliary[1024];                             /* 7a25c0 */
/* @zero-storage end */
