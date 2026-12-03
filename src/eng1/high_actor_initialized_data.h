#ifndef ENG1_HIGH_ACTOR_INITIALIZED_DATA_H
#define ENG1_HIGH_ACTOR_INITIALIZED_DATA_H
#include <stddef.h>

/* Measured PC record views, not claims about original type names or TUs. */
typedef struct Eng1AttachmentRecord {
    long x, y, z;
    unsigned short frame, angle;
} Eng1AttachmentRecord;

typedef struct AmbientFrameRow {
    long first, end, repeat;
    unsigned long successors;
} AmbientFrameRow;

/* Same four-DWORD record consumed by cursor_init.c. PSX FXPCamPath
 * independently corroborates XYZ plus a fourth signed DWORD. */
typedef struct Entry16 { int w[4]; } Entry16;

typedef char eng1_attachment_record_is_16[
    sizeof(Eng1AttachmentRecord) == 16 &&
    offsetof(Eng1AttachmentRecord, frame) == 12 &&
    offsetof(Eng1AttachmentRecord, angle) == 14 ? 1 : -1];
typedef char eng1_ambient_record_is_16[
    sizeof(AmbientFrameRow) == 16 &&
    offsetof(AmbientFrameRow, repeat) == 8 &&
    offsetof(AmbientFrameRow, successors) == 12 ? 1 : -1];
typedef char eng1_path_record_is_16[sizeof(Entry16) == 16 ? 1 : -1];
typedef char eng1_program_word_is_2[sizeof(short) == 2 ? 1 : -1];

extern Eng1AttachmentRecord g_eng1_attachments_66a20[19];
extern short g_eng1_program_670a8[10];
extern short g_eng1_program_670c0[10];
extern AmbientFrameRow g_eng1_animation_rows_69388[6];
extern Entry16 g_eng1_path_696e8[23];

#endif
