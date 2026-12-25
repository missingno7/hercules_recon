/* The object views of the fixtures, and the functions of actor_unit.c with them. */
#ifndef FRAME_STATE_VIEW_H
#define FRAME_STATE_VIEW_H
typedef struct Actor Actor;
typedef struct Step2 { short x, y; } Step2;
typedef struct Step3 { short x, y, z; } Step3;
struct Actor {
    long x, y, z;
    unsigned char unknown_00c[0x22 - 0x0c];
    unsigned char category;
    unsigned char unknown_023[0x2e - 0x23];
    unsigned short kind;
    short frame_ticks, frame_state;
    unsigned char unknown_034[0x50 - 0x34];
    unsigned long flags, render_flags;
    void *unknown_058;
    Actor *attachment, *child;
    void *image;
    void *unknown_068;
    void *buffer;
    unsigned char unknown_070[0x94 - 0x70];
    unsigned char negative_x, negative_y, negative_z, tag;
    short vertical_step;
    unsigned char unknown_09a[0xe4 - 0x9a];
    Actor *prev_scene, *next_scene;
    void *unknown_0ec;
    void *steps;
    long step_index;
    unsigned char unknown_0f8[0x110 - 0xf8];
    void **frames;
    short frame_index;
    short unknown_116;
    void *initial_steps;
    short unknown_11c, active_step;
    unsigned char unknown_120[8];
    unsigned short **command;
    Actor *prev_chain, *next_chain;
};

void reset_frame_state(Actor *p);

void advance_frame(Actor *p);

void restart_steps(Actor *p);

void select_frame(Actor *p, int index);

int count_chain(Actor *p);

void append_chain(Actor *p, Actor *next);
#endif
