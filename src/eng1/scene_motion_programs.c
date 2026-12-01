/* ENG1 0x64d80..0x650e8 timed command family. Native 0x3c230 reads
 * timer/opcode DWORDs and the opcode-specific argument. Jump operands use
 * actual program symbols. Preserve definition order: the zero delay after
 * 64e08/64ea8 causes an opcode read from the following program's first DWORD.
 * No fabricated stop opcode is added to the observed 9999-hold prefixes. */
#include "scene_motion_programs.h"

long g_eng1_program_64d80[12] = {
    20, 7, 32768,
    40, 7, -32768,
    40, 7, 32768,
    -1, 9, (long)(g_eng1_program_64d80 + 3),
};

long g_eng1_program_64db0[21] = {
    10, 6, 32768,
    -1, 7, 32768,
    10, 6, -32768,
    10, 7, -32768,
    10, 6, 32768,
    10, 7, 32768,
    -1, 9, (long)(g_eng1_program_64db0 + 6),
};

long g_eng1_program_64e08[39] = {
    120, 1, -262144,
    -1, 5, 2,
    -1, 10, 9,
    -1, 2, 196608,
    25, 6, 32768,
    -1, 2, 65536,
    50, 6, 0,
    -1, 5, 2,
    -1, 10, 9,
    -1, 2, 196608,
    25, 6, -32768,
    -1, 2, 0,
    9999, 6, 0,
};

long g_eng1_program_64ea8[39] = {
    120, 1, -262144,
    -1, 5, 2,
    -1, 10, 9,
    -1, 2, -196608,
    25, 6, 32768,
    -1, 2, -65536,
    50, 6, 0,
    -1, 5, 2,
    -1, 10, 9,
    -1, 2, -196608,
    25, 6, -32768,
    -1, 2, 0,
    9999, 6, 0,
};

long g_eng1_program_64f48[48] = {
    120, 1, -262144,
    -1, 5, 2,
    -1, 10, 9,
    -1, 3, -447392,
    -1, 2, 196608,
    25, 6, 32768,
    -1, 2, 65536,
    50, 6, 0,
    -1, 5, 2,
    -1, 10, 9,
    -1, 2, 196608,
    -1, 3, 0,
    25, 6, -32768,
    -1, 10, 16,
    -1, 2, 0,
    9999, 6, 0,
};

long g_eng1_program_65008[56] = {
    70, 1, -262144,
    -1, 7, 20480,
    30, 4,
    -1, 7, -49152,
    20, 4,
    -1, 5, 2,
    -1, 10, 9,
    8, 4,
    -1, 7, 32768,
    20, 6, 65536,
    6, 4,
    10, 6, -65536,
    -1, 5, 2,
    -1, 10, 9,
    7, 4,
    -1, 7, -28672,
    10, 4,
    -1, 7, -12288,
    -1, 6, 0,
    10, 4,
    9999, 6, 0,
};
