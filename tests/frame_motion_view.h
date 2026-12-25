/* The object views of the fixtures, and the functions of actor_unit.c with them. */
#ifndef FRAME_MOTION_VIEW_H
#define FRAME_MOTION_VIEW_H
typedef struct FrameMotionObject {
    long x, y, z;
    unsigned char unknown_00c[0x94 - 0x0c];
    unsigned char negative_x, negative_y, negative_z;
    unsigned char unknown_097;
    short vertical_step;
    unsigned char unknown_09a[0xf0 - 0x9a];
    void *steps;
    long step_index;
    unsigned char unknown_0f8[0x11e - 0xf8];
    short active_step;
} FrameMotionObject;

typedef struct Step2D { short x, y; } Step2D;
typedef struct Step3D { short x, y, z; } Step3D;

void apply_frame_motion_2d(FrameMotionObject *p);

void apply_frame_motion_3d(FrameMotionObject *p);
#endif
