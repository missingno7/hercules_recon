/* ENG1 initialized storage. See the dB extent/consumer receipt.
 * Typed observed footprint only; original C identity/capacity is unproved. */
#include "level_data_layouts.h"

/* RVA 0x65b98; Native 0x42390 tests kind at +6, strides 12, reads program at +8 and direction low byte at +10; first kind-zero record at 0x65c28 is included whole. 12 payload rows and terminal row. */
Eng1BurstEntry g_eng1_burst_65b98[13] = {
    { 0, 0, 0, 16447, 0, -1 },
    { 0, 8, 0, 16447, 0, 0 },
    { 0, 16, 0, 16447, 0, -1 },
    { -8, 0, 0, 16447, 1, 0 },
    { -16, 8, 0, 16447, 1, -1 },
    { -8, 16, 0, 16447, 0, 0 },
    { 8, 0, 0, 16447, 0, -1 },
    { 16, 8, 0, 16447, 1, 0 },
    { 8, 16, 0, 16447, 0, -1 },
    { -24, 0, 0, 16447, 0, 0 },
    { 24, 8, 0, 16447, 1, -1 },
    { 0, 24, 0, 16447, 1, 0 },
    { 0, 0, 0, 0, 0, 0 },
};

