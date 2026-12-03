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

void eng3_078f0(void)
{
    eng3_incomplete_behavior(0x78f0UL, "actor payload and dynamically allocated 0x58+ buffer layouts and extents are unsupported");
}

void eng3_07b90(void)
{
    eng3_incomplete_behavior(0x7b90UL, "callback signatures, actor-list extent and dynamic buffer layouts are unknown");
}

void eng3_07d10(void)
{
    eng3_incomplete_behavior(0x7d10UL, "frame/primitive object shapes and linked buffer capacities are unknown");
}

void eng3_08050(void)
{
    eng3_incomplete_behavior(0x8050UL, "runtime command buffer length and record boundaries are unknown");
}

void eng3_08120(void)
{
    eng3_incomplete_behavior(0x8120UL, "parsed record stream and output rectangle capacity are unknown");
}

void eng3_08340(void)
{
    eng3_incomplete_behavior(0x8340UL, "resource frame table and input-list/resource payload bounds are unknown");
}

void eng3_08610(void)
{
    eng3_incomplete_behavior(0x8610UL, "external animation resource contents and allocation/read failure continuation are unknown");
}

void eng3_08b20(void)
{
    eng3_incomplete_behavior(0x8b20UL, "actor-node layouts, terminal-link extents and callback table semantics are unknown");
}
