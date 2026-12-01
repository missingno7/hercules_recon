#ifndef ENG1_TRAIN_EFFECT_DATA_H
#define ENG1_TRAIN_EFFECT_DATA_H
#include "initial_custom_roots.h"
typedef struct Eng1TrainSpawnPair { short dy, frame; } Eng1TrainSpawnPair;
/* Attached entries: native consumers load LONGs +0,+4,+8 and WORDs +12,+14. */
typedef struct Eng1TrainEntry16 { long x,y,z; unsigned short sprite,tag; } Eng1TrainEntry16;
typedef char eng1_train_entry_size[(sizeof(Eng1TrainEntry16)==16)?1:-1];
extern Eng1CustomMaskPalette56 g_train_mask_palette_64498;
extern Eng1CustomImage36 g_effect_descriptor_644d0;
extern Eng1TrainSpawnPair g_spawn_offsets_644f8[6];
extern Eng1TrainEntry16 g_entries_64510[29];
#endif
