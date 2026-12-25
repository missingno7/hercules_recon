/* HERCULES.EXE original object 0xa1a0..0xa3a0: files by handle
 * One unit from host_setup.c, virtual_file.c, host_zero_callback.c, public_file_handles.c, host_setup_storage.c and one
 * cell of archive_storage.c. The order of functions, initialized data and zero storage is the original's; names are
 * working names. */
#include <string.h>
#include <stdio.h>
#include "host_setup_storage.h"

extern void __cdecl archive_fatal(const char *message);
extern int __cdecl archive_open(const char *path, const char *mode);
extern int __cdecl archive_close(int handle);
extern long __cdecl archive_position(int handle);
extern int __cdecl archive_seek(int handle, long offset, int origin);
extern size_t __cdecl archive_read(void *destination, size_t size, size_t count, int handle);
/* "rb" at 35fe4, a variable of the file unit; all its users name it together */
extern char g_open_mode_rb[];
int __cdecl virtual_file_close(int handle);

int __cdecl host_setup_slots_reset_a1a0(void)
{
    int *slot;
    int file_number;
    if (g_host_setup_slots_first_3744c != 0) {
        g_host_setup_slots_first_3744c = 0;
        g_public_file_count = 0;
        memset(g_public_file_handles, 0, sizeof(g_public_file_handles));
    }
    file_number = 1;
    slot = &g_public_file_handles[1];
    do {
        if (slot[-1] != 0)
            (void)virtual_file_close(file_number);
        ++slot;
        ++file_number;
    } while ((long)slot <= (long)&g_public_file_handles[16]);
    g_public_file_count = 0;
    return 0;
}

int __cdecl virtual_file_open(const char *path, int mode, int ignored)
{
    int slot;
    if (g_public_file_count >= 16)
        archive_fatal("PCopen(1)");
    if (mode != 0)
        archive_fatal("PCopen(2)");
    for (slot=0;slot<16;++slot)
        if (g_public_file_handles[slot]==0)
            break;
    g_public_file_handles[slot]=archive_open(path,g_open_mode_rb);
    ++g_public_file_count;
    return slot+1;
}

long __cdecl virtual_file_seek(int handle, long offset, int mode)
{
    int origin;
    if (handle>g_public_file_count || handle<1 || g_public_file_handles[handle-1]==0)
        archive_fatal("PClseek(1)");
    origin = mode==0 ? 0 : mode==1 ? 1 : 2;
    archive_seek(g_public_file_handles[handle-1],offset,origin);
    return archive_position(g_public_file_handles[handle-1]);
}

size_t __cdecl virtual_file_read(int handle, void *destination, size_t bytes)
{
    if (handle>g_public_file_count || handle<1 || g_public_file_handles[handle-1]==0)
        archive_fatal("PCread(1)");
    return archive_read(destination,1,bytes,g_public_file_handles[handle-1]);
}

int __cdecl host_zero_callback(void)
{
    return 0;
}

int __cdecl virtual_file_close(int handle)
{
    int result;
    if (handle>g_public_file_count || handle<1 || g_public_file_handles[handle-1]==0)
        return -1;
    result=archive_close(g_public_file_handles[handle-1]);
    if (g_public_file_count>0)
        --g_public_file_count;
    g_public_file_handles[handle-1]=0;
    return result;
}

/* @data begin: initialized data of this object in original address order */
unsigned long g_host_setup_slots_first_3744c = 1;
/* @data end */
/* @zero-storage begin: this object's zero storage in original address order. Explicit zero initializers keep the
 * definition order in VC5's .bss. */
int g_public_file_count = 0;                                             /* 56e638 */
int g_public_file_handles[16] = {0};                                     /* 56e640 */
/* @zero-storage end */
