/* EXE 5177d0..51b7d0: one complete allocation. Native5020 clears
 * 0x3000 bytes and fills the immediately following0x1000 bytes. The last
 * directory lookahead reads the first position DWORD in this same object.
 * These observed extents do not assign capacity to the following scratch. */
#ifndef HERC_ARCHIVE_ARRAY_VIEW
#define HERC_ARCHIVE_ARRAY_VIEW
#include <stddef.h>
typedef struct ArchiveOwnerDirectoryEntry {
    unsigned long key, offset, length;
} ArchiveOwnerDirectoryEntry;
typedef struct ArchiveArrayFields {
    ArchiveOwnerDirectoryEntry directory[1024];
    int logical_positions[1024];
} ArchiveArrayFields;
typedef union ArchiveArrayState {
    ArchiveArrayFields fields;
    unsigned long dwords[4096];
    unsigned char bytes[0x4000];
} ArchiveArrayState;
typedef char archive_complete_array_size[sizeof(ArchiveArrayState)==0x4000 ? 1:-1];
typedef char archive_positions_offset[offsetof(ArchiveArrayFields,logical_positions)==0x3000 ? 1:-1];
extern ArchiveArrayState g_archive_array_state_5177d0;
#define g_archive_directory (g_archive_array_state_5177d0.fields.directory)
#define g_archive_logical_positions (g_archive_array_state_5177d0.fields.logical_positions)
#endif

/* Portable declaration-only inclusion supplies the same complete-owner views
 * to legacy source compiles. It never defines member globals. */
#ifndef HERC_COMPLETE_OWNER_DECLARATIONS_ONLY
ArchiveArrayState g_archive_array_state_5177d0 = {0};
#endif
