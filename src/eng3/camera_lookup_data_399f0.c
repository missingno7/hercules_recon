/* ENG3 initialized data. See evidence/campaign_s_dC_round2_storage_2026_12_01.json.
 * Sentinel-bounded unsigned camera tables and the existing four-long grid-row view.
 * Observed readable extents; no wider original allocation/capacity claim. */
unsigned short g_eng3_damp_x_399f0[17] = { 0, 20, 39, 57, 74, 90, 106, 123, 140, 158, 176, 195, 214, 234, 254, 296, 65535 };
unsigned short g_eng3_damp_y_39a18[17] = { 0, 20, 39, 57, 74, 90, 106, 123, 140, 158, 176, 195, 214, 234, 254, 296, 65535 };
unsigned short g_eng3_damp_z_39a40[17] = { 0, 20, 39, 57, 74, 90, 106, 123, 140, 158, 176, 195, 214, 234, 254, 296, 65535 };
typedef struct Eng3GridScale { long step, mask, scale, stride; } Eng3GridScale;
Eng3GridScale g_eng3_grid_39a68[5] = {
    { 4, 63, 4, 1 },
    { 8, 31, 8, 2 },
    { 16, 15, 16, 4 },
    { 32, 7, 32, 8 },
    { 64, 3, 64, 16 },
};
