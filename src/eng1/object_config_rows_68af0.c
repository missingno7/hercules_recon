/* RVA 0x68af0: ENG1's rows of the per-level actor table, selected by level; 999 ends it.
 * TITLE (0x26980) and ENG3 (0x3b900) have the same table with their own rows. */
#include "../shared/object_config_types.h"

extern TypeFill g_eng1_row0_config_action_5c408[40];
extern NasJump g_eng1_row0_handler_triples_5c688[40];
extern TypeSFill g_eng1_row0_action_flags_5c868[40];
extern SpasJump g_eng1_row0_callback_pairs_5c9a8[40];
extern TypeSFill g_eng1_row0_initializer_flags_5cae8[40];
extern SpasJump g_eng1_row0_factory_pairs_5cc28[40];
extern NasSpec g_eng1_row0_callback_words_5cd68[6];
extern NasFink g_eng1_row0_shared_callback_words_5cd80[12];
extern LupTrig g_eng1_spatial_identity_06ff90;
extern unsigned short g_eng1_row0_word_map_prefix_5cdb0[30];
extern TypeFill g_eng1_config_assets_067118[79];
extern NasJump g_eng1_callback_record_block_067608[];
extern TypeSFill g_eng1_action_flags_0679c0[66];
extern SpasJump g_eng1_callback_record_prefix_067bd0[66];
extern TypeSFill g_eng1_initializer_flags_067de0[52];
extern SpasJump g_eng1_callback_record_prefix_067f80[52];
extern NasSpec g_eng1_config_aux_callbacks_068120[6];
extern NasFink g_eng1_config_aux_callbacks_068138[8];
extern SpecJump g_eng1_config_aux_callbacks_068158[6];
extern LupTrig g_eng1_spatial_types_068170[97];
extern unsigned short g_eng1_collision_map_068590[36];
extern TypeFill g_eng1_config_assets_04dcf8[87];
extern NasJump g_eng1_callback_record_block_04e268[];
extern TypeSFill g_eng1_action_flags_04e680[73];
extern SpasJump g_eng1_callback_record_prefix_04e8c8[73];
extern TypeSFill g_eng1_initializer_flags_04eb10[40];
extern SpasJump g_eng1_callback_record_prefix_04ec50[40];
extern NasSpec g_eng1_config_aux_callbacks_04ed90[6];
extern NasFink g_eng1_config_aux_callbacks_04eda8[10];
extern SpecJump g_eng1_config_aux_callbacks_04edd0[6];
extern LupTrig g_eng1_spatial_types_04ede8[101];
extern unsigned short g_eng1_collision_map_04f1e0[32];
extern TypeFill g_eng1_config_assets_0602c8[75];
extern NasJump g_eng1_callback_record_block_060778[];
extern TypeSFill g_eng1_action_flags_060b00[46];
extern SpasJump g_eng1_callback_record_prefix_060c70[46];
extern TypeSFill g_eng1_initializer_flags_060de0[47];
extern SpasJump g_eng1_callback_record_prefix_060f58[47];
extern NasSpec g_eng1_config_aux_callbacks_0610d0[6];
extern NasFink g_eng1_config_aux_callbacks_0610e8[18];
extern LupTrig g_eng1_spatial_types_061130[148];
extern unsigned short g_eng1_collision_map_0616f8[32];
extern TypeFill g_eng1_config_assets_057bb0[54];
extern NasJump g_eng1_callback_record_prefix_057f10[54];
extern TypeSFill g_eng1_action_flags_058198[41];
extern SpasJump g_eng1_callback_record_prefix_0582e0[41];
extern TypeSFill g_eng1_initializer_flags_058428[51];
extern SpasJump g_eng1_callback_record_prefix_0585c0[51];
extern NasSpec g_eng1_config_aux_callbacks_058758[6];
extern NasFink g_eng1_config_aux_callbacks_058770[6];
extern SpecJump g_eng1_config_aux_callbacks_058788[6];
extern LupTrig g_eng1_spatial_types_0587a0[13];
extern unsigned short g_eng1_collision_map_058830[24];
extern TypeFill g_eng1_config_assets_0593c0[54];
extern NasJump g_eng1_callback_record_prefix_059720[54];
extern TypeSFill g_eng1_action_flags_0599a8[42];
extern SpasJump g_eng1_callback_record_prefix_059af8[42];
extern TypeSFill g_eng1_initializer_flags_059c48[52];
extern SpasJump g_eng1_callback_record_prefix_059de8[52];
extern NasSpec g_eng1_config_aux_callbacks_059f88[6];
extern NasFink g_eng1_config_aux_callbacks_059fa0[14];
extern LupTrig g_eng1_spatial_types_06fe60[7];
extern unsigned short g_eng1_collision_map_059fd8[32];
extern TypeFill g_eng1_config_assets_061840[116];
extern NasJump g_eng1_callback_record_block_061f80[];
extern TypeSFill g_eng1_action_flags_062638[43];
extern SpasJump g_eng1_callback_record_prefix_062790[50];
extern TypeSFill g_eng1_initializer_flags_062920[40];
extern SpasJump g_eng1_callback_record_prefix_062a60[40];
extern NasSpec g_eng1_config_aux_callbacks_062ba0[6];
extern NasFink g_eng1_config_aux_callbacks_062bb8[10];
extern SpecJump g_eng1_config_aux_callbacks_062be0[6];
extern LupTrig g_eng1_spatial_types_062bf8[82];
extern unsigned short g_eng1_collision_map_0630a8[30];
extern TypeFill g_eng1_config_assets_06a6b8[43];
extern NasJump g_eng1_callback_record_block_06a968[];
extern TypeSFill g_eng1_action_flags_06ab70[40];
extern SpasJump g_eng1_callback_record_prefix_06acb0[40];
extern TypeSFill g_eng1_initializer_flags_06adf0[46];
extern SpasJump g_eng1_callback_record_prefix_06af60[46];
extern NasSpec g_eng1_config_aux_callbacks_06b0d0[6];
extern NasFink g_eng1_config_aux_callbacks_06b0e8[6];
extern SpecJump g_eng1_config_aux_callbacks_06b100[6];
extern LupTrig g_eng1_spatial_identity_0702a8;
extern unsigned short g_eng1_collision_map_06b118[32];
NasMetrics g_26980[9] = {
    { 0, 20, 60, 40, 2, 3, 2, 20, 60, 40, 30, 4, g_eng1_row0_config_action_5c408, g_eng1_row0_handler_triples_5c688, g_eng1_row0_action_flags_5c868, g_eng1_row0_callback_pairs_5c9a8, g_eng1_row0_initializer_flags_5cae8, g_eng1_row0_factory_pairs_5cc28, g_eng1_row0_callback_words_5cd68, g_eng1_row0_shared_callback_words_5cd80, (SpecJump *)(g_eng1_row0_shared_callback_words_5cd80 + 6), 0, &g_eng1_spatial_identity_06ff90, g_eng1_row0_word_map_prefix_5cdb0 },
    { 1, 60, 120, 98, 2, 3, 10, 60, 120, 98, 20, 8, g_eng1_config_assets_067118, g_eng1_callback_record_block_067608, g_eng1_action_flags_0679c0, g_eng1_callback_record_prefix_067bd0, g_eng1_initializer_flags_067de0, g_eng1_callback_record_prefix_067f80, g_eng1_config_aux_callbacks_068120, g_eng1_config_aux_callbacks_068138, g_eng1_config_aux_callbacks_068158, 0, g_eng1_spatial_types_068170, g_eng1_collision_map_068590 },
    { 3, 60, 80, 76, 2, 3, 10, 60, 80, 76, 24, 8, g_eng1_config_assets_04dcf8, g_eng1_callback_record_block_04e268, g_eng1_action_flags_04e680, g_eng1_callback_record_prefix_04e8c8, g_eng1_initializer_flags_04eb10, g_eng1_callback_record_prefix_04ec50, g_eng1_config_aux_callbacks_04ed90, g_eng1_config_aux_callbacks_04eda8, g_eng1_config_aux_callbacks_04edd0, 0, g_eng1_spatial_types_04ede8, g_eng1_collision_map_04f1e0 },
    { 5, 50, 80, 110, 2, 3, 10, 50, 80, 108, 30, 2, g_eng1_config_assets_0602c8, g_eng1_callback_record_block_060778, g_eng1_action_flags_060b00, g_eng1_callback_record_prefix_060c70, g_eng1_initializer_flags_060de0, g_eng1_callback_record_prefix_060f58, g_eng1_config_aux_callbacks_0610d0, g_eng1_config_aux_callbacks_0610e8, (SpecJump *)(g_eng1_config_aux_callbacks_0610e8 + 12), 0, g_eng1_spatial_types_061130, g_eng1_collision_map_0616f8 },
    { 6, 38, 100, 96, 3, 3, 10, 38, 22, 84, 12, 20, g_eng1_config_assets_057bb0, g_eng1_callback_record_prefix_057f10, g_eng1_action_flags_058198, g_eng1_callback_record_prefix_0582e0, g_eng1_initializer_flags_058428, g_eng1_callback_record_prefix_0585c0, g_eng1_config_aux_callbacks_058758, g_eng1_config_aux_callbacks_058770, g_eng1_config_aux_callbacks_058788, 0, g_eng1_spatial_types_0587a0, g_eng1_collision_map_058830 },
    { 7, 80, 40, 148, 2, 3, 10, 80, 40, 128, 30, 12, g_eng1_config_assets_0593c0, g_eng1_callback_record_prefix_059720, g_eng1_action_flags_0599a8, g_eng1_callback_record_prefix_059af8, g_eng1_initializer_flags_059c48, g_eng1_callback_record_prefix_059de8, g_eng1_config_aux_callbacks_059f88, g_eng1_config_aux_callbacks_059fa0, (SpecJump *)(g_eng1_config_aux_callbacks_059fa0 + 8), 0, g_eng1_spatial_types_06fe60, g_eng1_collision_map_059fd8 },
    { 9, 60, 40, 41, 2, 5, 2, 60, 40, 40, 12, 20, g_eng1_config_assets_061840, g_eng1_callback_record_block_061f80, g_eng1_action_flags_062638, g_eng1_callback_record_prefix_062790, g_eng1_initializer_flags_062920, g_eng1_callback_record_prefix_062a60, g_eng1_config_aux_callbacks_062ba0, g_eng1_config_aux_callbacks_062bb8, g_eng1_config_aux_callbacks_062be0, 0, g_eng1_spatial_types_062bf8, g_eng1_collision_map_0630a8 },
    { 11, 20, 60, 148, 2, 3, 10, 20, 60, 128, 30, 4, g_eng1_config_assets_06a6b8, g_eng1_callback_record_block_06a968, g_eng1_action_flags_06ab70, g_eng1_callback_record_prefix_06acb0, g_eng1_initializer_flags_06adf0, g_eng1_callback_record_prefix_06af60, g_eng1_config_aux_callbacks_06b0d0, g_eng1_config_aux_callbacks_06b0e8, g_eng1_config_aux_callbacks_06b100, 0, &g_eng1_spatial_identity_0702a8, g_eng1_collision_map_06b118 },
    { 999, 10, 10, 10, 2, 2, 2, 10, 10, 10, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 },
};
