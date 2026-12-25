/* HERCULES.EXE original object 0x10690..0x107c0: engine setup
 * Its other callees (4180, a1a0, ac00) belong to other original objects and stay in host_setup.c for now. */
#include <string.h>
#include "host_setup_storage.h"

extern int __cdecl identity_value(int);
/* Callsite-only, non-prototype views: accepted leaf definitions unchanged. */
extern int __cdecl host_zero_callback();
extern void __cdecl empty_host_callback();
extern int __cdecl host_return_one(void);
extern void __cdecl host_input_packets_initialize_4180(void);
extern int __cdecl host_setup_slots_reset_a1a0(void);
extern int __cdecl host_frame_notify_zero(const void *, unsigned long, unsigned long, unsigned long);
void __cdecl host_resource_reset_10760(unsigned long ignored);

void __cdecl host_service_10690(void)
{
    unsigned char local[32] = {0};
    initialize_pool(g_host_pool.saved_arena, g_host_pool.saved_bytes, 0);
    (void)identity_value(g_host_engine_interface.context_004->unknown_000[9]);
    (void)host_zero_callback(0);
    empty_host_callback(0);
    (void)host_enable_clear_callbacks();
    (void)host_zero_callback(0);
    host_input_packets_initialize_4180();
    (void)host_return_one();
    memcpy(g_host_engine_interface.context_004->unknown_066 + 6,
           g_host_setup_prefix_3a630.context_defaults_010, 16);
    host_resource_reset_10760(0);
    (void)host_frame_notify_zero(&g_host_setup_prefix_3a630, 0, 0, 0);
    (void)host_setup_slots_reset_a1a0();
    (void)host_zero_callback();
}

void __cdecl host_resource_reset_10760(unsigned long ignored)
{
    g_host_engine_interface.context_004->mode_09c = 0;
    g_host_engine_interface.context_004->blocked_0df = 0;
    g_host_engine_interface.context_004->transfer_status_0dc = 0;
    memcpy(g_host_engine_interface.context_004->unknown_066 + 0x16,
           g_host_engine_interface.context_004->unknown_066 + 6, 16);
    g_host_engine_interface.context_004->unknown_000[15] =
        g_host_engine_interface.context_004->unknown_000[14];
}
/* @data begin: initialized variables of this object in original address order. */
HostSetupObservedPrefix g_host_setup_prefix_3a630 = {
    {0, 0x02000402UL, 0, 0x02000140UL},
    {0x8000, 0x4000, 0x2000, 0x1000, 0x0400, 0x0800, 0x0100, 0x0200}
};
/* @data end */
