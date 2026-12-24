#include <stdio.h>

/* The row shape and leading positions are observed in the archive initializer.
 * These views do not assert the original declarations or full capacities. */
#include "archive_arrays.h"

extern unsigned long g_archive_directory_count;
extern FILE *g_archive_stream;
extern int g_archive_last_stream_handle;
extern char * __cdecl archive_normalize_name(const char *path);
extern int __cdecl name_hash(const char *path);
extern char g_archive_open_error_format[];
extern void __cdecl archive_fatal(const char *message);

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
        sprintf(message, g_archive_open_error_format, path);
        archive_fatal(message);
    }

    g_archive_array_state_5177d0.fields.logical_positions[row] = 0;
    return row + 1;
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
