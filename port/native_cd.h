#ifndef HERCULES_NATIVE_CD_H
#define HERCULES_NATIVE_CD_H

#include <SDL3/SDL.h>

bool native_cd_mount(const char *cue_path, SDL_AudioDeviceID device);
void native_cd_close(void);
bool native_cd_ready(void);
void native_cd_stop(void);
bool native_cd_play(unsigned long start, unsigned long end);
void native_cd_pump(void);

#endif
