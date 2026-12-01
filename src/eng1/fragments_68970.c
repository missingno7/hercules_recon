/* ENG1 initialized storage. See the dB extent/consumer receipt.
 * Typed observed footprint only; original C identity/capacity is unproved. */
#include "level_data_layouts.h"

/* RVA 0x68970; Native 0x44000 starts z cursor at 0x68974 and advances by eight to exclusive 0x68a34; exactly 24 four-WORD records, ending at 0x68a30. The exclusive z cursor is +4 past this allocation and does not read the adjacent WORD pool. */
Eng1FragmentPlacement g_eng1_fragments_68970[24] = {
    { -5, 0, 10, 16425 },
    { -20, -10, 10, 16426 },
    { -10, -20, 0, 16427 },
    { 0, -5, 20, 16428 },
    { 10, -20, 0, 16429 },
    { 20, -10, 30, 16430 },
    { 5, 0, -10, 16431 },
    { 20, 10, 40, 16432 },
    { 10, 20, 0, 16425 },
    { 0, 5, 10, 16426 },
    { -10, 20, 10, 16427 },
    { -20, 10, 30, 16428 },
    { -5, 5, 80, 16429 },
    { -20, 20, -40, 16430 },
    { -10, 10, 80, 16431 },
    { 0, 0, -20, 16432 },
    { 10, -10, 80, 16425 },
    { 20, -20, 80, 16426 },
    { 5, -5, 80, 16427 },
    { 20, -20, -80, 16428 },
    { 10, -10, -80, 16429 },
    { 0, 0, -10, 16430 },
    { -10, 10, -30, 16431 },
    { -20, 20, -80, 16432 },
};

