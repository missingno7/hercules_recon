/* ENG1 classifier and adjacent typed data. Native 0x40ecc indexes
 * base 0x66e88 with 0..17 or 255. Index 255 reads byte 3 of frame slot 3
 * (RVA 0x66f87), a HIGHLOW-relocated pointer. Keep ALL definitions below
 * together and in this order; normal compiler alignment supplies the gaps.
 * The 18 normal-case bytes are not a fabricated 256-entry allocation.
 * Existing external byte-view consumer intentionally retains the native
 * physical over-read. No portable C bounds-safety claim is made here. */
#include "row1_remaining_frames.h"
unsigned char g_eng1_spawn_kinds_66e88[18] = {
    0, 1, 1, 2, 1, 10, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
};

/* ENG1 initialized storage. See the dB extent/consumer receipt.
 * Typed observed footprint only; original C identity/capacity is unproved. */

/* RVA 0x66ea0; Five complete four-DWORD rows before independently pointed stream at 0x66ef0. Native 0x3f720 indexes by completed switches before marking the current incomplete switch. This is the five observed rows, not a claim about all corrupted-index or alias inputs. */
long g_switch_sound_rows_66ea0[5][4] = {
    { 167784449, 167784449, 167784449, 167784449 },
    { 167784449, 167784449, 167784450, 167784449 },
    { 167784450, 167784449, 167784450, 167784449 },
    { 167784450, 167784450, 167784450, 167784451 },
    { 167784449, 167784449, 167784449, 167784449 },
};


Eng1CommandPair g_eng1_row1_remaining_pair_066ef0[10] = {
    { 20, 2 },
    { 21, 2 },
    { 22, 2 },
    { 23, 2 },
    { 24, 2 },
    { 25, 2 },
    { 26, 2 },
    { 27, 2 },
    { 28, 2 },
    { -4, 0 },
};

Eng1CommandPair g_eng1_row1_remaining_pair_066f18[11] = {
    { 20, 2 },
    { 21, 2 },
    { 22, 2 },
    { 23, 2 },
    { 24, 2 },
    { 25, 2 },
    { -40, 16455 },
    { 26, 2 },
    { 27, 2 },
    { 28, 2 },
    { -4, 0 },
};

Eng1CommandPair g_eng1_row1_remaining_pair_066f48[12] = {
    { 29, 2 },
    { 30, 2 },
    { 31, 2 },
    { 32, 2 },
    { 33, 2 },
    { -40, 16456 },
    { 34, 2 },
    { 35, 2 },
    { 36, 2 },
    { 37, 2 },
    { 37, 2 },
    { -4, 0 },
};

void *g_eng1_row1_remaining_frames_066f78[46] = {
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66f78 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66f7c */
    (void *)(g_eng1_row1_remaining_pair_066f48 + 0), /* RVA 0x66f80 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66f84 */
    (void *)(g_eng1_row1_remaining_pair_066f18 + 0), /* RVA 0x66f88 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66f8c */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66f90 */
    (void *)(g_eng1_row1_remaining_pair_066f18 + 0), /* RVA 0x66f94 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66f98 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66f9c */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fa0 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fa4 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fa8 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fac */
    (void *)(g_eng1_row1_remaining_pair_066f48 + 0), /* RVA 0x66fb0 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fb4 */
    (void *)(g_eng1_row1_remaining_pair_066f48 + 0), /* RVA 0x66fb8 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fbc */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fc0 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fc4 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fc8 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fcc */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fd0 */
    (void *)(g_eng1_row1_remaining_pair_066f48 + 0), /* RVA 0x66fd4 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fd8 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fdc */
    (void *)(g_eng1_row1_remaining_pair_066f18 + 0), /* RVA 0x66fe0 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fe4 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fe8 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66fec */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66ff0 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66ff4 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66ff8 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x66ffc */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x67000 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x67004 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x67008 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x6700c */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x67010 */
    (void *)(g_eng1_row1_remaining_pair_066f48 + 0), /* RVA 0x67014 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x67018 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x6701c */
    (void *)(g_eng1_row1_remaining_pair_066f18 + 0), /* RVA 0x67020 */
    (void *)(g_eng1_row1_remaining_pair_066ef0 + 0), /* RVA 0x67024 */
    0, /* RVA 0x67028 */
    0, /* RVA 0x6702c */
};
