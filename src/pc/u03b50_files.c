/* HERCULES.EXE original object 0x3b50..0x4180: file callbacks
 * One unit from host_file_callbacks.c, host_file_open_close.c, host_sector_io.c, host_engine_switch.c and the storage
 * files of its cells. The order of functions, initialized data and zero storage is the original's; names are working
 * names. */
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
    sprintf(g_resource_filename, "%s%s", prefix, suffix);
    g_host_engine_interface.context_004->virtual_handle_0b8 = virtual_file_open(g_resource_filename, 0, 0);
    while (g_host_engine_interface.context_004->virtual_handle_0b8 != -1) {
        host_diagnostic("Loading %s @ 0x%x,size %d ", g_resource_filename, destination, (int)byte_count);
        (void)virtual_file_read(g_host_engine_interface.context_004->virtual_handle_0b8, destination, byte_count);
        if (virtual_file_close(g_host_engine_interface.context_004->virtual_handle_0b8) == 0) {
            g_host_engine_interface.context_004->transfer_status_0dc = 0;
            host_diagnostic("- Loaded \n");
            return byte_count;
        }
        g_host_engine_interface.context_004->virtual_handle_0b8 = virtual_file_open(g_resource_filename, 0, 0);
    }
    host_diagnostic("Unable to open %s \n", g_resource_filename);
    return 0;
}

/* Valid C physical return view; original formal return declaration is unproved. */
int __cdecl host_file_open_only(const char *prefix, const char *suffix)
{
    int opened;
    if (g_host_engine_interface.context_004->mode_09c == 1)
        return 0;
    host_file_prepare();
    sprintf(g_resource_filename, "%s%s", prefix, suffix);
    opened = virtual_file_open(g_resource_filename, 0, 0);
    g_host_engine_interface.context_004->virtual_handle_0b8 = opened;
    if (g_host_engine_interface.context_004->virtual_handle_0b8 == -1) {
        host_diagnostic("Unable to open %s \n", g_resource_filename);
        return 0;
    }
    host_diagnostic("Opening %s ", g_resource_filename);
    return opened;
}

long __cdecl host_sector_seek(unsigned long sector)
{
    return virtual_file_seek(g_host_engine_interface.context_004->virtual_handle_0b8,
                             (long)(sector << 11), 0);
}

size_t __cdecl host_sector_read(void *destination, unsigned long sectors)
{
    return virtual_file_read(g_host_engine_interface.context_004->virtual_handle_0b8,
                             destination, sectors << 11);
}

int __cdecl host_frame_close_state(void)
{
    if (virtual_file_close(g_host_engine_interface.context_004->virtual_handle_0b8) != 0) {
        host_diagnostic("- Failed \n");
        return 0;
    }
    g_host_engine_interface.context_004->unknown_0ac = 0;
    g_host_engine_interface.context_004->mode_09c = 0;
    host_diagnostic("- Closed \n");
    return 1;
}

int __cdecl host_file_async(
    const char *prefix, const char *suffix, int sector_offset,
    void *destination, unsigned long byte_count)
{
    int handle;

    if (g_host_engine_interface.context_004->mode_09c == 1)
        return 1;

    host_file_prepare();
    sprintf(g_resource_filename, "%s%s", prefix, suffix);
    handle = virtual_file_open(g_resource_filename, 0, 0);
    g_host_engine_interface.context_004->virtual_handle_0b8 = handle;
    handle = g_host_engine_interface.context_004->virtual_handle_0b8;
    if (handle == -1) {
        host_diagnostic("Unable to open %s (%d)\n",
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
        host_diagnostic("- Failed \n");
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
#include "host_callback_protocol_externs.h"
/* Observed callsite view: one ignored DWORD; common original leaf prototype
 * is unproved. */
extern int __cdecl host_zero_callback(unsigned long);
extern void __cdecl empty_host_callback(void);
extern void __cdecl host_free(void *);
extern void __cdecl bulk_free(unsigned long);
extern void __cdecl host_engine_select(const char *, const char *);

int __cdecl host_service_4040(const char *prefix, const char *suffix)
{
    (void)host_zero_callback(0);
    if (g_host_engine_interface.context_004->unknown_0e4 != 0)
        host_free(g_host_engine_interface.context_004->unknown_0e4);
    bulk_free(0);
    g_host_engine_interface.context_004->load_complete = 0;
    g_host_engine_interface.context_004->load_failed = 0;
    empty_host_callback();
    (void)host_set_callback_one(0);
    *(unsigned long *)(g_host_engine_interface.context_004->unknown_0e8 + 0x20) = 0x801ffff0UL;
    *(unsigned long *)(g_host_engine_interface.context_004->unknown_0e8 + 0x24) = 0;
    host_engine_select(prefix, suffix);
    return 0;
}

unsigned long __cdecl resource_file_length(const char *prefix, const char *suffix)
{
    unsigned long length;
    int opened;
    sprintf(g_resource_filename, "%s%s", prefix, suffix);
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
/* @data begin: initialized variables of this object in original address order. */
char g_open_mode_rb[] = "rb";
/* @data end */
/* @zero-storage begin: this object's zero storage in original address order.
 * Explicit zero initializers keep definition order in VC5's .bss; names are provisional. */
char g_resource_filename[128] = {0};                                     /* 215c10 */
/* @zero-storage end */
