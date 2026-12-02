#ifndef HERCULES_PORT_NATIVE_RNG_H
#define HERCULES_PORT_NATIVE_RNG_H

#include <windows.h>

void host_crt_seed(unsigned int seed);
int __cdecl host_crt_rand(void);
int __cdecl title_crt_rand(void);
#ifdef HERCULES_TRACE_BOOT
void native_rng_enable_trace(void);
#endif

#endif
