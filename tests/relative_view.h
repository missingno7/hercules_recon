/* The object views of the fixtures, and the functions of actor_unit.c with them. */
#ifndef RELATIVE_VIEW_H
#define RELATIVE_VIEW_H
typedef struct FixedPosition { long x, y, z; } FixedPosition;
typedef struct RelativeMeasure {
    short x, y, z;
    short planar_distance;
    short distance;
    unsigned short direction;
} RelativeMeasure;

void measure_relative_vector(FixedPosition *a, FixedPosition *b, RelativeMeasure *out);

void measure_absolute_vector(FixedPosition *a, FixedPosition *b, RelativeMeasure *out);

void measure_xz_vector(FixedPosition *a, FixedPosition *b, RelativeMeasure *out);
#endif
