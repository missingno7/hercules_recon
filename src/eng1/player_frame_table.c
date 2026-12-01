/* ENG1 initialized storage. See the dB extent/consumer receipt.
 * Typed observed footprint only; original C identity/capacity is unproved. */
#include "frame_programs.h"
#include "player_animation_programs.h"
extern Eng1CommandPair g_player_program_633a0[];
extern Eng1CommandPair g_player_program_63410[];
extern Eng1CommandPair g_player_program_63458[];
extern Eng1CommandPair g_player_program_63470[];
extern Eng1CommandPair g_player_program_63480[];
extern Eng1CommandPair g_player_program_63490[];
extern Eng1CommandPair g_player_program_634a0[];
extern Eng1CommandPair g_player_program_634f8[];
extern Eng1CommandPair g_player_program_63518[];

/* RVA 0x634f8; Native table 0x63530 points at this stream. Signed-pair interpreter uses four-byte records, command/operand WORDs, through first -1/-4 terminal; native HIGHLOW table fields establish roots independently of adjacency. */
Eng1CommandPair g_player_program_634f8[7] = {
    { 114, 1 },
    { 115, 1 },
    { 116, 1 },
    { 117, 1 },
    { 118, 1 },
    { 119, 1 },
    { -4, 0 },
};

/* RVA 0x63518; Native table 0x63530 points at this stream. Signed-pair interpreter uses four-byte records, command/operand WORDs, through first -1/-4 terminal; native HIGHLOW table fields establish roots independently of adjacency. */
Eng1CommandPair g_player_program_63518[5] = {
    { 120, 2 },
    { 121, 2 },
    { 122, 2 },
    { 123, 2 },
    { -1, 0 },
};

/* RVA 0x63530; Native 0x376d5 assigns this table to player frames. Ten relocated frame cells followed by the null/restart-index pair consumed by advance_frame at 0x292a0. Keep terminal null and restart zero in the owner; do not treat them as unrelated padding. */
void * g_player_table_63530[12] = {
    (void *)g_player_program_633e8,
    (void *)g_player_program_633a0,
    (void *)g_player_program_63410,
    (void *)g_player_program_63458,
    (void *)g_player_program_63470,
    (void *)g_player_program_63480,
    (void *)g_player_program_63490,
    (void *)g_player_program_634a0,
    (void *)g_player_program_634f8,
    (void *)g_player_program_63518,
    0,
    0,
};

