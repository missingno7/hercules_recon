/* ENG1 Hydra initialized shared data. See evidence/F1_round10_hydra.json.
 * Normal VC5 structure alignment supplies the descriptor's ABI gap after RGB;
 * no explicit padding or placement is imposed. Every palette-only WORD is
 * consumed by the native256-WORD read, including the zero-valued positions.
 * Original source-unit identity and a larger allocation are not claimed. */
#include "hydra_effect_data.h"
extern void __cdecl eng1_02ac0(struct Effect *, int);
extern void __cdecl eng1_native_code_target_001eb60(struct ColorEffect *, long);

Eng1HydraStaticData g_eng1_hydra_static_data_588a8 = { {
    { 4, (long)0xaaaabbbbUL, (long)0x88889999UL,
      0x66667777L, 0x44445555L, 0 },
    { 0x0000U, 0xc1cbU, 0xbdaaU, 0xb989U, 0xb968U, 0xb547U, 0xb126U, 0xb125U, 0xad04U, 0xa8e4U, 0xa8e3U, 0xa4c2U, 0xa0a2U, 0xa0a1U, 0x9c81U, 0x9c80U },
    {
        { 88, 56, 6, 2, 3, 1, 2176, 992, 640, 32, 64, 64,
          eng1_02ac0, eng1_native_code_target_001eb60,
          g_eng1_hydra_static_data_588a8.pattern_words,
          &g_eng1_hydra_static_data_588a8.palette_words[12] },
        { 96, 64, 7, 2, 3, 1, 2176, 992, 640, 32, 64, 64,
          eng1_02ac0, eng1_native_code_target_001eb60,
          g_eng1_hydra_static_data_588a8.pattern_words,
          &g_eng1_hydra_static_data_588a8.palette_words[12] },
        { 104, 72, 8, 2, 3, 1, 2176, 992, 640, 32, 64, 64,
          eng1_02ac0, eng1_native_code_target_001eb60,
          g_eng1_hydra_static_data_588a8.pattern_words,
          &g_eng1_hydra_static_data_588a8.palette_words[12] },
        { 112, 80, 9, 2, 3, 1, 2176, 992, 640, 32, 64, 64,
          eng1_02ac0, eng1_native_code_target_001eb60,
          g_eng1_hydra_static_data_588a8.pattern_words,
          &g_eng1_hydra_static_data_588a8.palette_words[12] },
        { 120, 88, 10, 2, 3, 1, 2176, 992, 640, 32, 64, 64,
          eng1_02ac0, eng1_native_code_target_001eb60,
          g_eng1_hydra_static_data_588a8.pattern_words,
          &g_eng1_hydra_static_data_588a8.palette_words[12] },
        { 128, 96, 10, 2, 3, 1, 2176, 992, 640, 32, 64, 64,
          eng1_02ac0, eng1_native_code_target_001eb60,
          g_eng1_hydra_static_data_588a8.pattern_words,
          &g_eng1_hydra_static_data_588a8.palette_words[12] }
    },
    { {100UL,100UL}, {90UL,125UL}, {80UL,150UL}, {70UL,175UL},
      {60UL,200UL}, {50UL,250UL}, {50UL,250UL}, {50UL,250UL} },
    { {0,0,0,112,112,112}, {0,0,0,90,90,90}, {0,0,0,70,70,70},
      {0,0,0,50,50,50}, {0,0,0,30,30,30}, {0,0,0,20,20,20} },
    { 0, 0 },
    { {0,0,0,96,96,96}, {0,0,0,48,48,48}, {0,0,0,32,32,32},
      {0,0,0,32,32,32}, {0,0,0,255,255,255}, {0,0,0,32,32,32},
      {0,0,0,255,255,255}, {0,0,0,123,128,128},
      {0,0,0,32,32,32}, {0,0,0,255,255,255} },
    { 0, 0 },
    { 0, 0, 320, 512 },
    "MAP_PSX.BIN",
    {
        0x0000U, 0x0000U, 0x0000U, 0x0000U, 0x0000U, 0x0000U, 0x0000U, 0x0000U,
        0x0014U, 0x0000U, 0xf600U, 0x0023U, 0x2e00U, 0x0001U, 0xd800U, 0x0002U,
        0x007fU, 0x0000U, 0x0000U, 0x0000U, 0x0000U, 0x0000U, 0x0000U, 0xfffeU,
        0x003fU, 0x0000U, 0x7fffU, 0x0000U, 0xffe7U, 0xffffU, 0x0000U, 0x0000U,
        0x0000U, 0x0000U, 0x7fffU, 0x0000U, 0xfffaU, 0xffffU
    }
} };
