/* ENG3-only fail-on-entry providers for original entries whose semantics remain unresolved.
   Their native neighbours remain in the shared TITLE and ENG3 handler units. */
#include "incomplete.h"

void eng3_90e0(void)
{
    eng3_incomplete_behavior(0x90e0UL, "native and candidate bodies diverge materially; sprite command semantics and helpers remain unresolved");
}

void eng3_9420(void)
{
    eng3_incomplete_behavior(0x9420UL, "native and candidate bodies diverge materially; rotated sprite command semantics remain unresolved");
}

void eng3_9740(void)
{
    eng3_incomplete_behavior(0x9740UL, "native and candidate bodies diverge materially; scaled sprite command semantics remain unresolved");
}

void eng3_99b0(void)
{
    eng3_incomplete_behavior(0x99b0UL, "native and candidate bodies diverge materially; scaled and rotated sprite command semantics remain unresolved");
}

void eng3_9da0(void)
{
    eng3_incomplete_behavior(0x9da0UL, "ENG3-owned cell table, quadrant maps, and RLE scratch data lack evidence");
}

void eng3_dc20(void)
{
    eng3_incomplete_behavior(0xdc20UL, "virtual-tail sine data at 0x407b4, indirect callbacks, and helper semantics remain unverified");
}

void eng3_1c010(void)
{
    eng3_incomplete_behavior(0x1c010UL, "ENG3 layer-count/counter data ownership and capacity remain unproven");
}

void eng3_22070(void)
{
    eng3_incomplete_behavior(0x22070UL, "modern compiler may discard the original WORD scan");
}
