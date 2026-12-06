/* Ordinary-C reconstruction of ENG1.DLL RVA 0x2a170.
 * Direct dependencies remain explicit externals; this is not FUNCTION_MATCH. */
#include "actor_pipeline_storage_views.h"
#include "incomplete.h"
#include "query_2a170.h"

typedef unsigned char query_u8;
typedef unsigned short query_u16;
typedef unsigned long query_u32;
typedef long query_s32;
typedef char query_2a170_requires_32bit_pointer[(sizeof(void *) == 4) ? 1 : -1];
typedef char query_2a170_requires_32bit_ulong[(sizeof(query_u32) == 4) ? 1 : -1];
typedef char query_2a170_bounds_is_12_bytes[(sizeof(Query2a170Bounds) == 12) ? 1 : -1];

/* Unrecovered services are independently recorded external dependencies. */
extern int __cdecl eng1_native_code_target_002a880(void *, Query2a170Bounds *, unsigned long);
extern unsigned long __cdecl eng1_native_code_target_0020d30(long, long, long, unsigned long);
/* Native SAR of a signed 16.16 DWORD yields a sign-extended upper WORD.
 * Express that mapping without relying on C's implementation-defined signed
 * right shift. */
static query_s32 query_2a170_integer_part(query_u32 fixed)
{
    query_u32 high = fixed >> 16;
    if ((high & 0x8000UL) != 0)
        return (query_s32)high - 0x10000L;
    return (query_s32)high;
}

static query_s32 query_2a170_live_count(void)
{
    return (query_s32)*(volatile query_u32 *)(void *)g_actor_worklist_71b20;
}
