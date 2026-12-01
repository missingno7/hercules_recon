#ifndef ENG1_LEVEL_DATA_LAYOUTS_H
#define ENG1_LEVEL_DATA_LAYOUTS_H
/* Native four-WORD x/y/z/kind placement, as consumed by player_unit_36030.c. */
typedef struct Eng1BurstPlacement { short x, y, z, kind; } Eng1BurstPlacement;
/* Native actor_handlers_high.c 12-byte burst row. */
typedef struct Eng1BurstEntry { short x, y, z, kind, program, direction; } Eng1BurstEntry;
typedef struct Eng1FragmentPlacement { short x, y, z; unsigned short kind; } Eng1FragmentPlacement;
typedef char eng1_burst_placement8[sizeof(Eng1BurstPlacement)==8?1:-1];
typedef char eng1_burst_entry12[sizeof(Eng1BurstEntry)==12?1:-1];
typedef char eng1_fragment_placement8[sizeof(Eng1FragmentPlacement)==8?1:-1];
#endif
