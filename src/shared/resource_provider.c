#include "resource_record.h"
#include "engine_interface.h"

extern ActorResource g_actor_resources[81];
extern ActorResource *g_active_resource_record;
extern int g_loading_resource;
extern unsigned long g_reported_total_bytes;
extern unsigned long g_6ee70;
extern EngineInterface g_engine_interface;
extern const char g_resource_suffix[];
extern const char g_provider_bad_id_format[];

extern void __cdecl dbg_printf(const char *format, ...);
extern unsigned long __cdecl title_0c350(const char *path, const char *suffix);
extern ActorReference *__cdecl title_0c450(
    ActorReference **output_slot, unsigned long bytes, unsigned long flags);
extern void __cdecl resource_reclaim(int reason);
extern int __cdecl title_0c2a0(
    const char *path, const char *suffix, int sector_offset,
    void *destination, unsigned long bytes);
extern unsigned long __cdecl title_0c3f0(
    const char *path, const char *suffix, void *destination,
    unsigned long bytes);
extern void __cdecl resource_cancel(int resource_id);
extern void __cdecl resource_load_complete(void);
extern void __cdecl resource_load_failed(void);

int __cdecl title_04b70(int resource_id, int async_mode)
{
    unsigned long size;
    unsigned long end;
    unsigned long length;
    unsigned short *clear;
    int i;

    if (resource_id >= 81) {
        dbg_printf(g_provider_bad_id_format, resource_id);
        return 1;
    }
    if (g_engine_interface.context_004->mode_09c == 1)
        return 0;
    if (g_engine_interface.context_004->blocked_0df != 0)
        return 0;
    if (g_actor_resources[resource_id].residency_state == 3)
        return 0;
    g_active_resource_record = &g_actor_resources[resource_id];
    size = g_active_resource_record->entry_count * 4 + 4;
    length = g_active_resource_record->file_length;
    if (length == 0) {
        length = title_0c350((const char *)g_active_resource_record->path,
                                      g_resource_suffix);
        g_active_resource_record->file_length = length;
    }
    end = length + size;
    clear = (unsigned short *)title_0c450(&g_actor_resources[resource_id].references,
                                                (end & ~0x7ff) + 0x1000, 0x20);
    if (clear == 0) {
        resource_reclaim(0);
        clear = (unsigned short *)title_0c450(&g_actor_resources[resource_id].references,
                                                    (end & ~0x7ff) + 0x1000, 0x20);
    }
    if (clear != 0) {
        for (i = 0; i < g_active_resource_record->entry_count + 1; i++) {
            clear[i * 2] = 0;
            clear[i * 2 + 1] = 0;
        }
        g_actor_resources[resource_id].residency_state = 2;
        g_reported_total_bytes = end;
        g_loading_resource = resource_id;
        g_actor_resources[resource_id].unknown_012 = 1;
        g_6ee70 = g_engine_interface.context_004->tick_038;
        if (async_mode != 0) {
            g_engine_interface.context_004->load_complete = resource_load_complete;
            g_engine_interface.context_004->load_failed = resource_load_failed;
            title_0c2a0((const char *)g_active_resource_record->path, g_resource_suffix, 0,
                (unsigned char *)g_active_resource_record->references + size, length);
            return -1;
        }
        if (title_0c3f0((const char *)g_active_resource_record->path, g_resource_suffix,
                (unsigned char *)g_active_resource_record->references + size, length) != 0) {
            resource_load_complete();
            return 0;
        }
        resource_cancel(resource_id);
        return 0;
    }
    if (async_mode == 0)
        g_actor_resources[resource_id].residency_state = 0;
    return 1;
}
