/* ENG1.DLL RVA 0x200e0: do the bounds of an actor overlap an area?
 * The map is 4096 units wide and wraps around; the area itself is moved into
 * the actor's half of the map, which the callers can see afterwards. */
typedef struct Actor Actor;
typedef struct Bounds3D {
    short min_x, min_y, min_z;
    short max_x, max_y, max_z;
} Bounds3D;

int __cdecl actor_bounds_2a880(void *actor, Bounds3D *bounds, unsigned long mode);

int __cdecl eng1_200e0(Bounds3D *area, Actor *actor)
{
    int below, above, behind, in_front, left, right;
    int delta;
    int separated;
    Bounds3D actor_bounds;

    if (actor_bounds_2a880(actor, &actor_bounds, 0)) {
        delta = area->min_x - actor_bounds.min_x;
        if (delta > 0x800) {
            area->min_x -= 4096;
            area->max_x -= 4096;
        }
        if (delta < -0x800) {
            actor_bounds.min_x -= 4096;
            actor_bounds.max_x -= 4096;
        }

        below = actor_bounds.max_y < area->min_y;
        above = area->max_y < actor_bounds.min_y;
        behind = actor_bounds.max_z < area->min_z;
        in_front = area->max_z < actor_bounds.min_z;
        left = actor_bounds.max_x < area->min_x;
        right = area->max_x < actor_bounds.min_x;
        separated = below | above | behind | in_front | left | right;
        return !separated;
    }
    return 0;
}
