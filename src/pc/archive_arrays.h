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
#endif

