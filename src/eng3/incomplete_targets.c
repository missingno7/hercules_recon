/* ENG3-only fail-on-entry providers for original entries whose semantics remain unresolved.
   Their native neighbours remain in the shared TITLE and ENG3 handler units. */
#include "incomplete.h"

void eng3_dc20(void)
{
    eng3_incomplete_behavior(0xdc20UL, "virtual-tail sine data at 0x407b4, indirect callbacks, and helper semantics remain unverified");
}

