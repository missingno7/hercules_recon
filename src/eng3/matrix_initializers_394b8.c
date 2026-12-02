/* ENG3 initialized data. See evidence/campaign_s_dC_round2_storage_2026_12_01.json.
 * Three existing MATRIX views; the preceding unclassified DWORD at 0x394b0 is deliberately outside this owner.
 * Observed readable extents; no wider original allocation/capacity claim. */
typedef struct Eng3Matrix { short m[3][3]; long t[3]; } Eng3Matrix;
Eng3Matrix g_eng3_matrix_394b8 = {
    { { 8192, 0, 0 }, { 0, 0, 8192 }, { 0, -8192, 0 } },
    { 0, 0, 0 }
};
Eng3Matrix g_eng3_matrix_394d8 = {
    { { 8192, 0, 0 }, { 0, 8192, 0 }, { 0, 0, 8192 } },
    { 0, 0, 0 }
};
Eng3Matrix g_eng3_matrix_394f8 = {
    { { 8192, 0, 0 }, { 0, 8192, 0 }, { 0, 0, 8192 } },
    { 0, 0, 0 }
};
