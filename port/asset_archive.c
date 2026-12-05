#include "asset_archive.h"
#include "archive_positions_view.h"

#include <SDL3/SDL.h>
#include <stdio.h>
#include <stdlib.h>

enum {
    archive_directory_rows = 1024,
    archive_directory_bytes = 12 * archive_directory_rows
};

typedef struct ArchiveRow {
    Uint32 key;
    Uint32 offset;
    Uint32 length;
} ArchiveRow;

static SDL_IOStream *archive;
static ArchiveRow directory[archive_directory_rows];
static size_t directory_count;
typedef char archive_positions_rows[
    sizeof(g_archive_logical_positions) == sizeof(int) * archive_directory_rows ? 1 : -1];

extern char *__cdecl archive_normalize_name(const char *input);
extern int __cdecl name_hash(const char *name);

void asset_archive_close(void)
{
    if (archive)
        SDL_CloseIO(archive);
    archive = NULL;
    directory_count = 0;
}

bool asset_archive_open(const char *root)
{
    char *path = NULL;
    Sint64 length;
    Uint32 previous = 0;
    size_t i;

    if (SDL_asprintf(&path, "%s/HERCULES.FS", root) < 0)
        return false;
    archive = SDL_IOFromFile(path, "rb");
    SDL_free(path);
    if (!archive)
        return false;
    SDL_memset(g_archive_logical_positions, 0xff, sizeof(g_archive_logical_positions));

    length = SDL_GetIOSize(archive);
    if (length < archive_directory_bytes)
        goto invalid;
    for (i = 0; i < archive_directory_rows; ++i) {
        ArchiveRow *row = &directory[i];
        if (!SDL_ReadU32LE(archive, &row->key) ||
            !SDL_ReadU32LE(archive, &row->offset) ||
            !SDL_ReadU32LE(archive, &row->length))
            goto invalid;
        if (row->key == 0) {
            directory_count = i;
            return true;
        }
        if (row->key <= previous || (Uint64)row->offset + row->length > (Uint64)length)
            goto invalid;
        previous = row->key;
    }

invalid:
    asset_archive_close();
    return SDL_SetError("Invalid HERCULES.FS directory or member extent");
}

static int find_member(const char *path)
{
    const char *normalized;
    Uint32 key;
    size_t i;

    if (!archive || !path || SDL_strlen(path) < 3 || SDL_strlen(path) > legacy_path_limit) {
        SDL_SetError("Unsupported TITLE archive path");
        return -1;
    }
    normalized = archive_normalize_name(path);
    key = (Uint32)name_hash(normalized);
    for (i = 0; i < directory_count; ++i) {
        if (directory[i].key == key)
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
    row = &directory[index];
    bytes = requested < row->length ? requested : row->length;
    if (SDL_SeekIO(archive, row->offset, SDL_IO_SEEK_SET) != row->offset ||
        SDL_ReadIO(archive, destination, bytes) != bytes)
        return SDL_SetError("Cannot read archive member %s", path);
    *transferred = bytes;
    return true;
}

_Noreturn void __cdecl archive_fatal(const char *message)
{
    fprintf(stderr, "TITLE host: archive: %s\n", message);
    exit(1);
}

/* SDL stream equivalents of EXE 0x5130/0x52c0 (archive_backend.c) and
 * 0x5210 (archive_read.c). Keep row-number handles and independent cursors. */
int __cdecl archive_open(const char *path, const char *mode)
{
    int row = find_member(path);
    if (row < 0)
        archive_fatal(SDL_GetError());
    if (SDL_strcmp(mode, "rb") != 0)
        archive_fatal("archive stream is read only");
    g_archive_logical_positions[row] = 0;
    return row + 1;
}

int __cdecl archive_seek(int handle, long offset, int origin)
{
    const ArchiveRow *row;
    Uint32 position = (Uint32)offset;
    Sint64 absolute;
    if (handle <= 0 || (size_t)handle > directory_count)
        archive_fatal("archive seek on an invalid handle");
    row = &directory[handle - 1];
    if (origin == 1)
        position += (Uint32)g_archive_logical_positions[handle - 1];
    else if (origin == 2)
        position += row->length;
    if (position > row->length)
        position = row->length;
    g_archive_logical_positions[handle - 1] = (int)position;
    absolute = (Sint64)row->offset + position;
    return SDL_SeekIO(archive, absolute, SDL_IO_SEEK_SET) == absolute ? 0 : -1;
}

size_t __cdecl archive_read(void *destination, size_t size, size_t count, int handle)
{
    const ArchiveRow *row;
    Uint32 position;
    size_t available;
    Sint64 absolute;
    size_t bytes;
    if (handle <= 0 || (size_t)handle > directory_count)
        archive_fatal("archive read on an invalid handle");
    row = &directory[handle - 1];
    position = (Uint32)g_archive_logical_positions[handle - 1];
    if (size == 0 || count == 0 || position >= row->length)
        return 0;
    available = (row->length - position) / size;
    if (count > available)
        count = available;
    absolute = (Sint64)row->offset + position;
    if (SDL_SeekIO(archive, absolute, SDL_IO_SEEK_SET) != absolute)
        archive_fatal(SDL_GetError());
    bytes = count * size;
    if (SDL_ReadIO(archive, destination, bytes) != bytes)
        archive_fatal(SDL_GetError());
    g_archive_logical_positions[handle - 1] += (int)bytes;
    return count;
}
