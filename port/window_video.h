#ifndef HERCULES_WINDOW_VIDEO_H
#define HERCULES_WINDOW_VIDEO_H

#include <SDL3/SDL.h>

bool window_video_open(void);
void *window_video_native_handle(void);
void window_video_close(void);
bool window_video_present(const unsigned char *indexed, const unsigned char *palette);
SDL_Surface *window_video_readback(void);
#ifdef HERCULES_TRACE_ENG1
void window_video_observe_present(void);
SDL_Surface *window_video_take_presented(void);
#endif
void window_video_events(void);
bool window_video_quit_requested(void);
bool window_video_should_tick(void);
void window_video_finish_idle(void);
#ifdef HERCULES_TRACE_BOOT
void window_video_use_fixture_keys(void);
#endif
short __cdecl window_virtual_key(int key);

#endif
