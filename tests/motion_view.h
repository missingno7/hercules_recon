/* The object views of the fixtures, and the functions of action_unit.c with them. */
#ifndef MOTION_VIEW_H
#define MOTION_VIEW_H
typedef struct AxisMotion {
    long speed;
    long limit;
    long acceleration;
    long deceleration;
} AxisMotion;

typedef struct MovingObject {
    long x, y, z;
    unsigned char unknown_00c[0x94 - 0x0c];
    unsigned char negative_x, negative_y, negative_z;
    unsigned char unknown_097[0xa8 - 0x97];
    AxisMotion axis[3];
    long target_x, target_y, target_z;
} MovingObject;

void advance_object_motion(MovingObject *p);

void advance_planar_motion(MovingObject *p);

void advance_vertical_motion(MovingObject *p);

unsigned char advance_target_motion(MovingObject *p, unsigned char flags);
#endif
