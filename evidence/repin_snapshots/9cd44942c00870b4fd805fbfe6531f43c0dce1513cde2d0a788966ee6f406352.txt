/* EXE 5177d0..51b7d0: one complete allocation. Native5020 clears
 * 0x3000 bytes and fills the immediately following0x1000 bytes. The last
 * directory lookahead reads the first position DWORD in this same object.
 * These observed extents do not assign capacity to the following scratch. */
#include "archive_arrays.h"

/* Portable declaration-only inclusion supplies the same complete-owner views
 * to legacy source compiles. It never defines member globals. */
#ifndef HERC_COMPLETE_OWNER_DECLARATIONS_ONLY
ArchiveArrayState g_archive_array_state_5177d0 = {0};
#endif
