/* ENG1.DLL 0x1e50, ENG3.DLL 0x19b0: puts the player actor at the start position of the level. In both engines this one
 * function stands between the first level object and the next one (ENG1: the frame unit, ENG3: the level handlers). Which
 * object it belonged to is not known, so it has a file of its own. */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned long u32;

/* Interface context (g_engine_interface.context_004). */
typedef struct LevelContext {
    signed char level;          /* 0x00 */
    signed char sublevel;       /* 0x01 */
    u8 unknown_02;
    u8 next_state;              /* 0x03 */
    u8 state;                   /* 0x04 */
    u8 paused;                  /* 0x05 */
    u8 mode;                    /* 0x06 */
    u8 unknown_07[0x38 - 0x07];
    long tick;                  /* 0x38 */
    u8 unknown_3c[0x5c - 0x3c];
    u8 held;                    /* 0x5c */
    u8 unknown_5d;
    u16 pressed;                /* 0x5e */
    u16 unknown_60;             /* 0x60 */
    u8 unknown_62[0x9c - 0x62];
    u16 mode_09c;               /* 0x9c */
    u8 unknown_9e[0xdc - 0x9e];
    u16 transfer_status;        /* 0xdc */
} LevelContext;

typedef struct EngineInterfaceHead {
    u32 signature;
    LevelContext *context;
    u32 unknown_008[3];
    short *sine_table_014;
} EngineInterfaceHead;

extern EngineInterfaceHead g_engine_interface;

/* Pipeline actor. */
typedef struct PipelineActor {
    long x;
    long y;
    long z;
    u8 unknown_0c[0x22 - 0x0c];
    u8 category;                /* 0x22 */
    u8 unknown_23[0x2e - 0x23];
    u16 kind;                   /* 0x2e */
} PipelineActor;

typedef struct ActorKindCallbacks {
    void (*init)(PipelineActor *);
    void (*update)(PipelineActor *);
    void (*start)(PipelineActor *);
} ActorKindCallbacks;

typedef struct LevelStart {
    u8 unknown_00[0x10];
    u16 x;
    u16 y;
    u16 z;
    u16 kind;
} LevelStart;

typedef struct DescriptorRow {
    void *pointer_000;
    u32 field_004;
    u32 field_008;
    LevelStart *starts;
    void *pointer_010;
    void *pointer_014;
} DescriptorRow;

extern void *g_title_frame_main_pool;
extern PipelineActor *g_pipeline_actor_7200c;
extern long g_camera_x_70ca0;
extern long g_camera_y_70ca4;
extern ActorKindCallbacks *g_title_object_normal_callbacks;
extern DescriptorRow eng1_descriptor_rows_5a690[];
extern void initialize_normal_actor(PipelineActor *actor);

/* 0x1e50 (ENG3 0x19b0) */
void eng1_call_01e50(void)
{
    LevelStart *start;

    g_pipeline_actor_7200c = (PipelineActor *)((u8 *)g_title_frame_main_pool + 0x134);
    initialize_normal_actor(g_pipeline_actor_7200c);
    start = &eng1_descriptor_rows_5a690[g_engine_interface.context->level]
                 .starts[g_engine_interface.context->sublevel];
    if (start->kind != 0) {
        g_pipeline_actor_7200c->x = start->x << 16;
        g_pipeline_actor_7200c->y = start->y << 16;
        g_pipeline_actor_7200c->z = start->z << 16;
        g_camera_x_70ca0 = start->x;
        g_camera_y_70ca4 = start->y;
        g_pipeline_actor_7200c->kind = start->kind;
        g_pipeline_actor_7200c->category = 1;
        g_title_object_normal_callbacks[g_pipeline_actor_7200c->kind & 0x3ff].init(g_pipeline_actor_7200c);
        g_title_object_normal_callbacks[g_pipeline_actor_7200c->kind & 0x3ff].start(g_pipeline_actor_7200c);
    }
}
