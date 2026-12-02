#include "native_rng.h"
#include <stdint.h>
#include <stdlib.h>

#ifdef _MSC_VER
#define THREAD_LOCAL __declspec(thread)
#else
#define THREAD_LOCAL _Thread_local
#endif

/* TITLE 1DAD0 initializes its distinct, thread-local CRT cell to one.
 * The host owns the CRT in this executable and seeds it independently. */
static THREAD_LOCAL uint32_t title_holdrand = 1;

#ifdef HERCULES_TRACE_BOOT
#include <stdbool.h>
#include <stdio.h>
static bool trace_rng;
static THREAD_LOCAL bool title_seed_recorded;

void native_rng_enable_trace(void) { trace_rng = true; }

static void rng_event(const char *owner, const char *event, unsigned int value)
{
    if (trace_rng)
        fprintf(stderr, "rng %s %s %u\n", owner, event, value);
}
#else
#define rng_event(owner, event, value) ((void)0)
#endif

void host_crt_seed(unsigned int seed)
{
    srand(seed);
    rng_event("host", "seed", seed);
}

int __cdecl host_crt_rand(void)
{
    int value = rand();
    rng_event("host", "draw", (unsigned int)value);
    return value;
}

int __cdecl title_crt_rand(void)
{
#ifdef HERCULES_TRACE_BOOT
    if (!title_seed_recorded) {
        rng_event("title", "seed", title_holdrand);
        title_seed_recorded = true;
    }
#endif
    /* TITLE 1D7B0..1D7DC. Unsigned multiplication has native x86 wrap. */
    title_holdrand = title_holdrand * UINT32_C(214013) + UINT32_C(2531011);
    int value = (int)((title_holdrand >> 16) & 0x7fff);
    rng_event("title", "draw", (unsigned int)value);
    return value;
}
