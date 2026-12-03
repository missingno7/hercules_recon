/* dA round3's native-bound 15 pickup records at 0x52b90. */
extern unsigned short g_eng1_config_word_pool_533c8[282];
typedef struct PickupType { long kind; void *image; } PickupType;
typedef char pickup_type_is8[sizeof(PickupType)==8?1:-1];
PickupType g_pickup_types_52b90[15] = {
    { 0x2019, &g_eng1_config_word_pool_533c8[48] },
    { 0x2019, &g_eng1_config_word_pool_533c8[48] },
    { 0x2018, &g_eng1_config_word_pool_533c8[24] },
    { 0x2013, &g_eng1_config_word_pool_533c8[192] },
    { 0x2012, &g_eng1_config_word_pool_533c8[172] },
    { 0x201a, &g_eng1_config_word_pool_533c8[216] },
    { 0x201b, &g_eng1_config_word_pool_533c8[216] },
    { 0x201c, &g_eng1_config_word_pool_533c8[216] },
    { 0x201d, &g_eng1_config_word_pool_533c8[216] },
    { 0x201d, &g_eng1_config_word_pool_533c8[216] },
    { 0x2002, &g_eng1_config_word_pool_533c8[184] },
    { 0x2015, &g_eng1_config_word_pool_533c8[72] },
    { 0x2016, &g_eng1_config_word_pool_533c8[92] },
    { 0x2017, &g_eng1_config_word_pool_533c8[112] },
    { 0x2014, &g_eng1_config_word_pool_533c8[152] },
};
