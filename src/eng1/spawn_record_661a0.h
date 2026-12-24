#ifndef ENG1_SPAWN_RECORD_661A0_H
#define ENG1_SPAWN_RECORD_661A0_H
typedef struct SpawnRecord {        /* 12-byte child placement: offsets, kind, sprite, direction */
    short x, y, z;
    short kind;
    short sprite;
    unsigned char direction_x;
    unsigned char unknown_0b;
} SpawnRecord;
#endif
