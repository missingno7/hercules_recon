#ifndef HERCULES_SCENE_TIMING_H
#define HERCULES_SCENE_TIMING_H
/* Probe-only cost counters (QueryPerformanceCounter). Linked only with the
 * extraction/modern diagnostic hosts; they observe time, never game state. */
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
enum {
    SCENE_TIME_TICK,      /* scene_l2_begin..scene_l2_end: engine tick incl. hooks */
    SCENE_TIME_PRODUCER,  /* upload/move/allocation certificate maintenance, per call */
    SCENE_TIME_NOTIFY,    /* typed ENG1 notices and projection observers, per call */
    SCENE_TIME_EXTRACT,   /* completed-tick reader through publication */
    SCENE_TIME_REGIONS,   /* section54 validity partition */
    SCENE_TIME_RECEIVE,   /* modern: owned snapshot copy */
    SCENE_TIME_COMPOSE,   /* modern: compose + material filter (once per tick) */
    SCENE_TIME_PREPARE,   /* modern: CPU staging of vertices/atlas/tables */
    SCENE_TIME_ACQUIRE,   /* modern: swapchain acquire (VSYNC wait) */
    SCENE_TIME_SUBMIT,    /* modern: GPU passes, submit and fence */
    SCENE_TIME_FRAME,     /* modern: whole modern_draw */
    SCENE_TIME_COUNT
};
uint64_t scene_time_now(void);
void scene_time_add(int id, uint64_t start);
void scene_time_report(void);
#ifdef __cplusplus
}
#endif
#endif
