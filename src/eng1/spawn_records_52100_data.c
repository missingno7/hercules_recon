/* ENG1 0x52100: native 0x119a0 calls random_limit(12) and loads all four WORD fields with an eight-byte index stride.
 * Minimum native-backed typed storage; no historical TU/capacity claim. */
typedef struct SpawnRecord { unsigned short x,y,z,kind; } SpawnRecord;
SpawnRecord g_eng1_spawn_records_52100[12] = {
    { 10864, 1120, 0, 57 },
    { 10864, 1120, 0, 58 },
    { 10864, 1120, 0, 59 },
    { 8864, 1120, 0, 57 },
    { 8864, 1120, 0, 58 },
    { 8864, 1120, 0, 59 },
    { 10480, 992, 128, 57 },
    { 10480, 992, 128, 58 },
    { 10480, 992, 128, 59 },
    { 9232, 992, 128, 57 },
    { 9232, 992, 128, 58 },
    { 9232, 992, 128, 59 },
};
