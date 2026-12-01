/* Keep this complete typed contribution together and in definition order.
 * The native palette upload reads 256 WORDs at mask_cells[5] (RVA 0x644b0),
 * crossing the descriptor, spawn offsets and part of the attached entries.
 * Symbolic callbacks and palette/mask pointers preserve relocated contents. */
#include "train_effect_data.h"
extern void __cdecl eng1_3a340(void *,int);
extern void __cdecl eng1_3a390(void *,int);
Eng1CustomMaskPalette56 g_train_mask_palette_64498 = {
    4UL, { 2863315899UL, 2290653593UL, 1717991287UL, 1145328981UL, 0UL, 3251306496UL, 3112811946UL, 3041376616UL, 2972037414UL, 2833558788UL, 2764220643UL, 2694946978UL }, 2625674369UL
};
Eng1CustomImage36 g_effect_descriptor_644d0 = {
    224, 224, 12, 3, 3, 1, 0, 0, 0, 64, 48, 48, { 0, 0, 0 },
    eng1_3a340, eng1_3a390, &g_train_mask_palette_64498.columns,
    (unsigned short *)&g_train_mask_palette_64498.mask_cells[5]
};
Eng1TrainSpawnPair g_spawn_offsets_644f8[6] = {
    { 0, 0 },
    { 56, 1 },
    { 144, 2 },
    { 32, 3 },
    { 80, 5 },
    { 192, 2 },
};
Eng1TrainEntry16 g_entries_64510[29] = {
    { 2097152L, 0L, 0L, 1U, 0U },
    { 0L, 6291456L, 2097152L, 2U, 0U },
    { -2097152L, 7340032L, 0L, 3U, 0U },
    { 0L, 0L, -2097152L, 4U, 0U },
    { 2097152L, 2097152L, 0L, 5U, 0U },
    { 0L, 4194304L, 2097152L, 1U, 0U },
    { 2097152L, 0L, 2097152L, 2U, 0U },
    { -4194304L, 0L, 0L, 3U, 0U },
    { 0L, 7340032L, -4194304L, 4U, 0U },
    { 4194304L, 7340032L, 0L, 5U, 0U },
    { 0L, 6291456L, 4194304L, 1U, 0U },
    { -4194304L, -2097152L, 0L, 2U, 0U },
    { 0L, -4194304L, -4194304L, 3U, 0U },
    { -4194304L, 0L, -4194304L, 4U, 0U },
    { 6291456L, 0L, 0L, 5U, 0U },
    { 0L, 6291456L, 6291456L, 1U, 0U },
    { -6291456L, 0L, 0L, 2U, 0U },
    { 0L, 7340032L, -6291456L, 3U, 0U },
    { 6291456L, 2097152L, 0L, 4U, 0U },
    { 0L, 6291456L, 6291456L, 5U, 0U },
    { 6291456L, 2097152L, 6291456L, 1U, 0U },
    { -7340032L, 4194304L, 0L, 2U, 0U },
    { 0L, 0L, -7340032L, 3U, 0U },
    { 7340032L, 7340032L, 0L, 4U, 0U },
    { 0L, 0L, 7340032L, 5U, 0U },
    { -7340032L, -7340032L, 0L, 1U, 0U },
    { 0L, -2097152L, -7340032L, 2U, 0U },
    { -7340032L, 6291456L, -7340032L, 3U, 0U },
    { -1L, -1L, -1L, 65535U, 65535U },
};
