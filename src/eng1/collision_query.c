/* ENG1.DLL RVA 0x200e0. Measured VC5 compiler steering: <windows.h> selects
 * the native operand order; the original includes are unknown. */
#include <windows.h>
#include "../shared/engine_interface.h"
#include "actor_bounds_2a880.h"

int __cdecl actor_bounds_2a880(void *actor, Query2a170Bounds *bounds, unsigned long mode);
/* 0x200e0: do the bounds of an actor overlap an area? As 0x20030, with the
 * depth axis. The map is 4096 units wide and wraps around; the area itself is
 * moved into the actor's half of the map, which the callers can see. */
int __cdecl eng1_200e0(Query2a170Bounds *area, void *actor)
{
    int delta;
    int below, above, behind, in_front, left, right;
    int apart_x, apart_y, apart_z;
    Query2a170Bounds bounds;
    if (actor_bounds_2a880(actor, &bounds, 0)) {
        delta = area->mn[0] - bounds.mn[0];
        if (delta > 2048) {
            area->mn[0] -= 4096;
            area->mx[0] -= 4096;
        }
        if (delta < -2048) {
            bounds.mn[0] -= 4096;
            bounds.mx[0] -= 4096;
        }
        below = bounds.mx[1] < area->mn[1];
        above = area->mx[1] < bounds.mn[1];
        behind = bounds.mx[2] < area->mn[2];
        in_front = area->mx[2] < bounds.mn[2];
        left = bounds.mx[0] < area->mn[0];
        right = area->mx[0] < bounds.mn[0];
        apart_x = left | right;
        apart_y = below | above;
        apart_z = behind | in_front;
        return !(apart_x | apart_y | apart_z);
    }
    return 0;
}
