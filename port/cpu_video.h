#ifndef HERCULES_PORT_CPU_VIDEO_H
#define HERCULES_PORT_CPU_VIDEO_H

#include "hercules_frame.h"
#include <stdbool.h>

enum { cpu_video_width = 320, cpu_video_height = 240 };

void cpu_video_initialize(void);
void cpu_video_set_presenter(bool (*present)(const unsigned char *, const unsigned char *));
void cpu_video_repaint(void);
#ifdef HERCULES_TRACE_BOOT
void cpu_video_enable_event_trace(void);
#endif
#ifdef HERCULES_TRACE_ENG1
void cpu_video_trace_packets(bool enable);
#endif
bool cpu_video_add_region(void *base, renderer_u32 length);
void cpu_video_remove_region(void *base);
int cpu_video_submit(renderer_raw32 table, bool suppress);
/* e3up/259: explicit module-specific measured decoder boundary. */
int cpu_video_submit_slots(renderer_raw32 table, bool suppress, renderer_u32 slot_count);
const unsigned char *cpu_video_pixels(void);
const unsigned char *cpu_video_palette(void);
unsigned long cpu_video_frames(void);
const char *cpu_video_error(void);
int __cdecl cpu_video_set_shade(int shade);
void __cdecl cpu_video_palette_entry(short, unsigned char, unsigned char, unsigned char);

#endif
