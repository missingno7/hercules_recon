/* The object views of the fixtures, and the functions of actor_unit.c with them. */
#ifndef BOUNDS_VIEW_H
#define BOUNDS_VIEW_H
typedef struct Bounds3D {
    short min_x, min_y, min_z;
    short max_x, max_y, max_z;
} Bounds3D;
int bounds_overlap(Bounds3D *a, Bounds3D *b);

int point_in_box_2a810(unsigned long x, unsigned long y, unsigned long z,
                       const Bounds3D *b);

int planar_bounds_overlap(Bounds3D *a, Bounds3D *b);
#endif
