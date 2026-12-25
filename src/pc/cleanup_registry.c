#include "../shared/engine_interface.h"

/* EXE source table, distinct from engine copied destination tables. The other registry functions of the former
 * cleanup_registry.c belong to u04a30_registry.c. */
extern EngineInterface g_host_engine_interface;

int __cdecl cleanup_native_1fe0(void)
{
    return ((signed char *)g_host_engine_interface.context_004)[14];
}
