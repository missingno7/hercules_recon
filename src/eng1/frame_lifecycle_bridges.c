#include "../shared/frame_lifecycle_bridges.h"

/* Actual copied-table forwarding; original formal prototypes/TU unproved. */
/* Duplicate retained for proof; canonical provider: src/eng3/interface_wrappers.c. */
void __cdecl title_0c300(void)
{
    g_engine_interface.dispatch_2c280_030();
}

/* Duplicate retained for proof; canonical provider: src/eng3/interface_wrappers.c. */
void __cdecl title_0c330(void *value)
{
    g_engine_interface.free_allocation_040(value);
}

/* Duplicate retained for proof; canonical provider: src/eng3/interface_wrappers.c. */
void __cdecl title_0c340(unsigned long value)
{
    g_engine_interface.bulk_release_044(value);
}

/* Duplicate retained for proof; canonical provider: src/eng3/interface_wrappers.c. */
void __cdecl title_0c670(const void *first, unsigned long second,
                                   unsigned long third, unsigned long fourth)
{
    g_engine_interface.dispatch_2c5e0_140(first, second, third, fourth);
}

/* Duplicate retained for proof; canonical provider: src/eng3/actor_services_1e000.c. */
void __cdecl title_0c520(void *first, void *second)
{
    g_engine_interface.dispatch_2c500_0c8(first, second);
}

void __cdecl dispatch_engine_2c980(void *first, unsigned long second,
                                   unsigned long third, unsigned long fourth,
                                   unsigned long fifth)
{
    g_engine_interface.dispatch_2c980_2ac(first, second, third, fourth, fifth);
}

/* Duplicate retained for proof; canonical provider: src/eng3/actor_services_1e000.c. */
void __cdecl title_0ca20(void *value)
{
    g_engine_interface.dispatch_2c8f0_280(value);
}

/* Duplicate retained for proof; canonical provider: src/eng3/actor_services_1e000.c. */
void __cdecl title_0ca10(void *value)
{
    g_engine_interface.dispatch_2c8e0_27c(value);
}

/* Duplicate retained for proof; canonical provider: src/eng3/actor_services_1e000.c. */
void __cdecl title_0c880(void)
{
    g_engine_interface.dispatch_2c7e0_1f8();
}

/* Duplicate retained for proof; canonical provider: src/eng3/interface_wrappers.c. */
EngineNoArgCallback __cdecl title_0c6e0(
    EngineNoArgCallback callback)
{
    return g_engine_interface.dispatch_2c640_170(callback);
}
