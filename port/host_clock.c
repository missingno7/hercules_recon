#include "host_clock.h"
#include <SDL3/SDL.h>

static bool measured;
static unsigned long fixture_time;

void native_clock_initialize(bool realtime)
{
    measured = realtime;
    fixture_time = 0;
}

void native_clock_advance_fixture(unsigned int elapsed_ms)
{
    fixture_time += elapsed_ms;
}

/* timeGetTime's unsigned 32-bit millisecond domain, including wrap. */
unsigned long __cdecl native_clock_milliseconds(void)
{
    return measured ? (unsigned long)SDL_GetTicks() : fixture_time;
}
