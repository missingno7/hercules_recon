#include "host_startup_storage.h"

/* Working source storage for one measured cell. The other cells of the header belong to u10460_system.c,
 * u04a30_registry.c and u07aa0_input.c. */
DWORD g_startup_apply_guard_rva_51c450 = 0;

typedef char input_caps_prefix_is_measured[
    (sizeof(g_host_input_joy_caps_rva_79e8b0) == 6464) ? 1 : -1];
