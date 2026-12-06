/* Ordinary-C behavioral reconstruction of ENG1.DLL RVA 0x0ef10.
 * The only direct dependency is the existing bounded 0x20b50 grid query.
 */
#include "interpreters.h"
#include "grid_query_20b50.h"

typedef char eng1_ef10_pointer_is_32bit[(sizeof(void *) == 4) ? 1 : -1];
typedef char eng1_ef10_ulong_is_32bit[(sizeof(unsigned long) == 4) ? 1 : -1];
