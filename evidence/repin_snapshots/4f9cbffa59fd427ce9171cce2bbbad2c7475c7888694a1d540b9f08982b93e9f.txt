#include <string.h>
#include "host_setup_storage.h"

/* host_service_10690 and host_resource_reset_10760 of the former host_setup.c belong to u10690_setup.c,
 * host_input_packets_initialize_4180 to u04180_pads.c. */
extern int __cdecl virtual_file_close(int);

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
