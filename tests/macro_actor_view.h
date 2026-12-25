/* The object views of the fixtures, and the functions of actor_unit.c with them. */
#ifndef MACRO_ACTOR_VIEW_H
#define MACRO_ACTOR_VIEW_H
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

typedef struct Asset8 {
    void *image;
    unsigned short unknown_004;
    unsigned char category, unknown_007;
} Asset8;
typedef struct Asset16 {
    void *image;
    unsigned char unknown_004[8];
    unsigned char category;
    unsigned char unknown_00d[3];
} Asset16;
typedef void (__cdecl *ActorCallback)(Actor *);
typedef struct Callback8 { ActorCallback init; void *unknown_004; } Callback8;
typedef struct Callback12 { ActorCallback init; void *unknown_004, *unknown_008; } Callback12;
extern Asset8 *g_actor_pool_middle_types, *g_object_alternate_kinds;
extern Asset16 *g_actor_pool_normal_kinds;
extern Callback8 *g_middle_dispatch, *g_pool_alternate_dispatch;
extern Callback12 *g_title_object_normal_callbacks;
extern Actor *g_scene_anchor;
extern long g_actor_pipeline_storage_71440[];
extern unsigned short **allocate_command(unsigned int opcode);
extern void release_actor(Actor *p);
extern void RemoveFxLinksKeep_7cde(Actor *p);
extern void interpret_word_stream(Actor *p);

void apply_frame_motion_2d(Actor *p);

void apply_frame_motion_3d(Actor *p);

void reset_frame_state(Actor *p);

void advance_frame(Actor *p);

void restart_steps(Actor *p);

void select_frame(Actor *p, int index);

void change_kind(Actor *p, unsigned short kind);

int create_command(Actor *p);

int count_chain(Actor *p);

void append_chain(Actor *p, Actor *next);

void unlink_12c(Actor *p);

void detach_attachment(Actor *p);

void detach_child(Actor *p);

void detach_buffer(Actor *p);

Actor *insert_scene(Actor *p, Actor *after);

void unlink_0e4(Actor *p);

Actor *find_tag(int tag);

void hide_and_unlink(Actor *p);
#endif
