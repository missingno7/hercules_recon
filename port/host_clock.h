#ifndef HERCULES_PORT_HOST_CLOCK_H
#define HERCULES_PORT_HOST_CLOCK_H

#include <stdbool.h>
#include <windows.h>

void native_clock_initialize(bool realtime);
void native_clock_advance_fixture(unsigned int elapsed_ms);
unsigned long __cdecl native_clock_milliseconds(void);

#endif
