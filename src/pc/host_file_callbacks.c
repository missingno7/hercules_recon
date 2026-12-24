/* Original PC file callbacks; source spelling, original prototypes/TU unproved. */
#include <stdio.h>
#include "../shared/engine_interface.h"
#include "host_file_callbacks.h"

extern EngineInterface g_host_engine_interface;
extern void __cdecl host_diagnostic(const char *format, ...);
extern int __cdecl virtual_file_open(const char *path, int mode, int flags);
extern long __cdecl virtual_file_seek(int handle, long offset, int origin);
extern size_t __cdecl virtual_file_read(int handle, void *destination, size_t bytes);
extern int __cdecl virtual_file_close(int handle);

unsigned long __cdecl host_file_sync(const char *prefix, const char *suffix,
                                     void *destination, unsigned long byte_count)
{
    host_file_prepare();
    sprintf(g_resource_filename, g_resource_filename_format, prefix, suffix);
    g_host_engine_interface.context_004->virtual_handle_0b8 = virtual_file_open(g_resource_filename, 0, 0);
    while (g_host_engine_interface.context_004->virtual_handle_0b8 != -1) {
        host_diagnostic(g_resource_loading_format, g_resource_filename, destination, (int)byte_count);
        (void)virtual_file_read(g_host_engine_interface.context_004->virtual_handle_0b8, destination, byte_count);
        if (virtual_file_close(g_host_engine_interface.context_004->virtual_handle_0b8) == 0) {
            g_host_engine_interface.context_004->transfer_status_0dc = 0;
            host_diagnostic(g_resource_sync_loaded_format);
            return byte_count;
        }
        g_host_engine_interface.context_004->virtual_handle_0b8 = virtual_file_open(g_resource_filename, 0, 0);
    }
    host_diagnostic(g_resource_sync_open_failure_format, g_resource_filename);
    return 0;
}

int __cdecl host_file_async(
    const char *prefix, const char *suffix, int sector_offset,
    void *destination, unsigned long byte_count)
{
    int handle;

    if (g_host_engine_interface.context_004->mode_09c == 1)
        return 1;

    host_file_prepare();
    sprintf(g_resource_filename, g_resource_filename_format, prefix, suffix);
    handle = virtual_file_open(g_resource_filename, 0, 0);
    g_host_engine_interface.context_004->virtual_handle_0b8 = handle;
    handle = g_host_engine_interface.context_004->virtual_handle_0b8;
    if (handle == -1) {
        host_diagnostic(g_resource_async_open_failure_format,
                        g_resource_filename, (int)byte_count);
        return 3;
    }

    if (sector_offset != 0)
        (void)virtual_file_seek(handle, sector_offset << 11, 0);

    g_host_engine_interface.context_004->destination_cursor_a4 = (unsigned char *)destination;
    g_host_engine_interface.context_004->mode_09c = 1;
    g_host_engine_interface.context_004->total_sectors_0a0 =
        (short)((long)(byte_count + 2047UL) / 2048L);
    g_host_engine_interface.context_004->remaining_sectors_09e =
        g_host_engine_interface.context_004->total_sectors_0a0;
    g_host_engine_interface.context_004->countdown_0bc = 0;
    return 2;
}

int __cdecl host_cancel_load(void)
{
    ResourceCallbackContext *context;
    int handle;

    context = g_host_engine_interface.context_004;
    if (context->mode_09c == 0)
        return 0;

    handle = context->virtual_handle_0b8;
    if (virtual_file_close(handle) != 0) {
        host_diagnostic(g_resource_close_failure_format);
        return 0;
    }

    g_host_engine_interface.context_004->mode_09c = 0;
    g_host_engine_interface.context_004->unknown_0ac = 0;
    return 0;
}

void __cdecl host_file_progress(void)
{
    ResourceCallbackContext *context;
    void (__cdecl *callback)();
    int sectors;
    long byte_count;

    context = g_host_engine_interface.context_004;
    if (context->countdown_0bc > 0) {
        --context->countdown_0bc;
        context = g_host_engine_interface.context_004;
        if (context->countdown_0bc == 0)
            context->mode_09c = 0;
    }

    context = g_host_engine_interface.context_004;
    if (context->mode_09c != 1)
        return;

    if (context->transfer_result_0d8 == -1) {
        context->transfer_status_0dc = 0x100;
        callback = g_host_engine_interface.context_004->load_failed;
        if (callback != 0)
            callback(0);
        g_host_engine_interface.context_004->mode_09c = 0;
        g_host_engine_interface.context_004->transfer_result_0d8 = 0;
        return;
    }

    sectors = 5;
    if (context->remaining_sectors_09e < sectors) {
        sectors = context->remaining_sectors_09e;
        context->remaining_sectors_09e = 0;
    } else {
        context->remaining_sectors_09e -= 5;
    }

    if (sectors != 0) {
        byte_count = sectors << 11;
        context = g_host_engine_interface.context_004;
        (void)virtual_file_read(context->virtual_handle_0b8,
                                context->destination_cursor_a4, byte_count);
        g_host_engine_interface.context_004->destination_cursor_a4 += byte_count;
    }

    if (g_host_engine_interface.context_004->remaining_sectors_09e != 0)
        return;

    g_host_engine_interface.context_004->transfer_status_0dc = 0;
    if (g_host_engine_interface.context_004->suppress_auto_close_0e0 == 0) {
        host_cancel_load();
        g_host_engine_interface.context_004->mode_09c = 4;
        g_host_engine_interface.context_004->countdown_0bc = 12;
    }

    callback = g_host_engine_interface.context_004->load_complete;
    if (callback != 0)
        callback(0);
}

unsigned long __cdecl resource_file_length(const char *prefix, const char *suffix)
{
    unsigned long length;
    int opened;
    sprintf(g_resource_filename, g_resource_filename_format, prefix, suffix);
    /* Native 40f6 calls open before 40fb reloads the context owner. Keep
     * that order explicit: open can replace context_004 on either compiler. */
    opened = virtual_file_open(g_resource_filename, 0, 0);
    g_host_engine_interface.context_004->virtual_handle_0b8 = opened;
    for (;;) {
        if (g_host_engine_interface.context_004->virtual_handle_0b8 == -1)
            return 0;
        length = (unsigned long)virtual_file_seek(g_host_engine_interface.context_004->virtual_handle_0b8, 0L, 2);
        if (virtual_file_close(g_host_engine_interface.context_004->virtual_handle_0b8) == 0)
            return length;
        /* Native 414b/4150 repeats the call-then-owner-reload sequence. */
        opened = virtual_file_open(g_resource_filename, 0, 0);
        g_host_engine_interface.context_004->virtual_handle_0b8 = opened;
    }
}
