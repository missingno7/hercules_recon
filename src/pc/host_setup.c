#include <string.h>
#include "host_setup_storage.h"

/* host_service_10690 and host_resource_reset_10760 of the former host_setup.c belong to u10690_setup.c. */
extern unsigned char g_host_setup_input_buffer0_7a2a00[];
extern unsigned char g_host_setup_input_buffer1_7a2a40[];
/* Native4180 supplies four arguments; existing packet owner consumes only the
 * first. Original common source prototype and buffer capacities are open. */
extern unsigned long __cdecl host_register_input_packet_bd30();
extern int __cdecl virtual_file_close(int);

void __cdecl host_input_packets_initialize_4180(void)
{
    (void)host_register_input_packet_bd30(g_host_setup_input_buffer1_7a2a40,
        0x22UL, g_host_setup_input_buffer0_7a2a00, 0x22UL);
}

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

int __cdecl host_frame_notify_zero(const void *ignored0, unsigned long ignored1,
                                 unsigned long ignored2, unsigned long ignored3)
{
    host_invoke_callback_zero();
    return 0;
}
