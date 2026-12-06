/* ENG1.DLL 0x27410/0x27450. Original unchecked paths are recovered;
 * current source reports the unproved kind-info domain explicitly.
 * See evidence/eng1_actor_resource_helpers_2026_10_25.json.
 */
#include "actor_region.h"
#include "incomplete.h"

/* The native helpers use an unchecked 8-byte kind-info row index. Current
 * ENG1 source owns only row 0; other indices report incomplete data before
 * the read instead of borrowing adjacent storage. */
