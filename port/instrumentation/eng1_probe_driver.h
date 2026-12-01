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

FARPROC eng1_probe_load(void);
void eng1_probe_log_slot(unsigned int slot, const void *return_address);
bool eng1_probe_training_state(Eng1TrainingState *state);

#endif
