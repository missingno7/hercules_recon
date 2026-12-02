#ifndef HERCULES_PORT_AUDIO_BANK_H
#define HERCULES_PORT_AUDIO_BANK_H

#include <stdbool.h>
#include <stddef.h>

void initialize_headless_audio(void);
void advance_native_audio(unsigned int elapsed_ms);
bool open_native_audio_device(void);
bool open_original_sound_device(void *window);
void native_audio_without_device(void);
bool mount_native_cd(const char *cue_path);
void close_native_audio_device(void);

#ifdef HERCULES_TRACE_ENG1
void native_audio_capture(void (*observe)(const void *, size_t));
unsigned long native_audio_submitted_frames(void);
#endif

#endif
