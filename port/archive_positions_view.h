#ifndef HERCULES_PORT_ARCHIVE_POSITIONS_VIEW_H
#define HERCULES_PORT_ARCHIVE_POSITIONS_VIEW_H
/* Declarations-only view of the canonical EXE 5177d0..51b7d0 archive
 * allocation. g_archive_logical_positions names the 1024 position DWORDs at
 * +0x3000 of g_archive_array_state_5177d0; the canonical source defines the
 * allocation once (src/pc/archive_array_prefixes.c). */
#define HERC_COMPLETE_OWNER_DECLARATIONS_ONLY 1
#include "../src/pc/archive_array_prefixes.c"
#undef HERC_COMPLETE_OWNER_DECLARATIONS_ONLY
#endif
