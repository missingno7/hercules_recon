#ifndef HERCULES_ENG1_PROBE_DRIVER_H
#define HERCULES_ENG1_PROBE_DRIVER_H

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

FARPROC eng1_probe_load(void);
void eng1_probe_log_slot(unsigned int slot, const void *return_address);

#endif
