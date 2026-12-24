#include "asset_archive.h"
#include "../src/pc/archive_arrays.h"

#include <SDL3/SDL.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum {
    archive_directory_rows = 1024,
    archive_directory_bytes = 12 * archive_directory_rows
};

typedef ArchiveOwnerDirectoryEntry ArchiveRow;
typedef char archive_row_is_12_bytes[sizeof(ArchiveRow) == 12 ? 1 : -1];

extern FILE *g_archive_stream;
extern unsigned long g_archive_directory_count;
extern int g_archive_last_stream_handle;
extern char g_archive_filename[], g_archive_read_mode[];
extern void __cdecl archive_initialize(void);
extern void __cdecl archive_shutdown(void);
extern char *__cdecl archive_normalize_name(const char *input);
extern int __cdecl name_hash(const char *name);

/* One validated, read-only CRT stream is transferred to canonical 5020's
 * fopen boundary. Its fread/fseek/fclose users all keep a real FILE pointer. */
static FILE *pending_archive;

FILE *__cdecl native_archive_fopen(const char *filename, const char *mode)
{
    FILE *stream;
    if (strcmp(filename, g_archive_filename) || strcmp(mode, g_archive_read_mode))
        return NULL;
    stream = pending_archive;
    pending_archive = NULL;
    return stream;
}

void asset_archive_close(void)
{
    archive_shutdown();
    g_archive_directory_count = 0;
    g_archive_last_stream_handle = -1;
}

bool asset_archive_open(const char *root)
{
    char *path = NULL;
    FILE *stream;
    Sint64 length;
    Uint32 previous = 0;
    size_t i;

    if (SDL_asprintf(&path, "%s/HERCULES.FS", root) < 0)
        return false;
    stream = fopen(path, "rb");
    SDL_free(path);
    if (!stream)
        return SDL_SetError("Cannot open HERCULES.FS read only");

    if (_fseeki64(stream, 0, SEEK_END) != 0 || (length = _ftelli64(stream)) < archive_directory_bytes ||
        fseek(stream, 0, SEEK_SET) != 0)
        goto invalid;
    for (i = 0; i < archive_directory_rows; ++i) {
        ArchiveRow row;
        if (fread(&row, sizeof(row), 1, stream) != 1)
            goto invalid;
        if (row.key == 0) {
            if (fseek(stream, 0, SEEK_SET) != 0)
                goto invalid;
            pending_archive = stream;
            archive_initialize();
            g_archive_last_stream_handle = -1;
            return true;
        }
        if (row.key <= previous || (Uint64)row.offset + row.length > (Uint64)length)
            goto invalid;
        previous = row.key;
    }

invalid:
    fclose(stream);
    return SDL_SetError("Invalid HERCULES.FS directory or member extent");
}

static int find_member(const char *path)
{
    const char *normalized;
    Uint32 key;
    size_t i;

    if (!g_archive_stream || !path || SDL_strlen(path) < 3 || SDL_strlen(path) > legacy_path_limit) {
        SDL_SetError("Unsupported TITLE archive path");
        return -1;
    }
    normalized = archive_normalize_name(path);
    key = (Uint32)name_hash(normalized);
    for (i = 0; i < g_archive_directory_count; ++i) {
        if (g_archive_array_state_5177d0.fields.directory[i].key == key)
            return (int)i;
    }
    SDL_SetError("Archive member missing: %s", normalized);
    return -1;
}

bool asset_archive_read(const char *prefix, const char *suffix, void *destination,
                        size_t requested, size_t *transferred)
{
    char path[legacy_path_limit + 1];
    int length = SDL_snprintf(path, sizeof(path), "%s%s", prefix, suffix);
    int index;
    const ArchiveRow *row;
    size_t bytes;

    if (length < 0 || length > legacy_path_limit)
        return SDL_SetError("Unsupported TITLE archive path length");
    index = find_member(path);
    if (index < 0)
        return false;
    row = &g_archive_array_state_5177d0.fields.directory[index];
    bytes = requested < row->length ? requested : row->length;
    /* This direct asset read shares the canonical stream. Force its next
     * archive_read call to seek even if it reuses the same logical handle. */
    g_archive_last_stream_handle = -1;
    if (fseek(g_archive_stream, (long)row->offset, SEEK_SET) != 0 ||
        fread(destination, 1, bytes, g_archive_stream) != bytes)
        return SDL_SetError("Cannot read archive member %s", path);
    *transferred = bytes;
    return true;
}

/* Canonical fatal control, reentry gate, shutdown and exit codes stay in
 * archive_fatal.c. The native host reports the message without a modal GDI UI. */
int __cdecl native_archive_message(void *window, const char *message, const char *caption, unsigned int type)
{
    (void)window;
    (void)type;
    fprintf(stderr, "%s: %s\n", caption, message);
    return 1;
}
