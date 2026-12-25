/* Module behavior selection for this experiment, not an original build define.
 * HERCULES_ENGINE3 omits the measured ENG1-only case1/2 operations. */
/* Ordinary-C semantic experiment for the observed ENG1 control handler.
 * The routine/prototype names are experiment labels, not recovered source names. */
#include "engine_interface.h"
#include "resource_record.h"

extern ActorResource g_actor_resources[];
extern short g_control_threshold;
extern unsigned long g_control_forwarded_value;
extern unsigned long g_control_global_71ec0;
extern unsigned char g_control_argument_6eef8[];
extern unsigned char g_control_argument_6eefc[];
extern unsigned char g_control_argument_6ef00[];

/* Real internal engine wrappers/helpers are extern dependencies, not stubs. */
extern void __cdecl resource_destroy(int resource_id);
extern void __cdecl host_cancel(void);
extern void __cdecl resource_reclaim(int wait_mode);
extern void __cdecl host_two_argument(void *first, unsigned long second);
extern void __cdecl host_free_allocation(void *allocation);
extern void __cdecl resource_cleanup(void);
extern int __cdecl demo_title_646c(void);
extern void __cdecl host_worker(void);
extern void __cdecl host_two_argument_update(void *first, unsigned long second);
extern EngineNoArgCallback __cdecl host_register_callback_a(EngineNoArgCallback callback);
extern EngineNoArgCallback __cdecl host_register_callback_b(EngineNoArgCallback callback);
extern void __cdecl host_reset_resource(unsigned long value);
extern void __cdecl host_clean(unsigned long value);
extern void __cdecl engine_init(void);
extern void __cdecl engine_shutdown(void);
extern void __cdecl host_poll(void);
extern void __cdecl resource_test(void);
extern void __cdecl host_busy_callback(void);
extern void __cdecl host_zero_argument(void);
