#ifndef HERCULES_ENG1_PROBE_DRIVER_H
#define HERCULES_ENG1_PROBE_DRIVER_H

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdbool.h>

typedef struct Eng1TrainingState {
    long x, y, z;
    unsigned char mode;
    unsigned short state, sprite;
    short hits;
    long cruise, camera_x;
} Eng1TrainingState;

typedef void (__cdecl *Eng1StopObserver)(void);
FARPROC eng1_probe_load(bool eng3, Eng1StopObserver observer);
FARPROC eng1_probe_attach(HMODULE image, bool eng3, Eng1StopObserver observer);
void eng1_probe_detach(void);
void eng1_probe_log_slot(unsigned int slot, const void *return_address);
void eng1_probe_report_terminal_slot(void);
bool eng1_probe_training_state(Eng1TrainingState *state);
void eng1_probe_trace_actors(unsigned long tick);

#endif
