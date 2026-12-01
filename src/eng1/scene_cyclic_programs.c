/* Native timed interpreter 0x3c230. The first 20 commands fall directly
 * into the independently selected 0x652e8 suffix; the final relocated jump
 * returns to the 0x651f8 symbol. Keep both definitions in this order. */
#include "scene_cyclic_programs.h"
long g_script_651f8[60] = {
    20, 7, 32768,
    20, 7, -32768,
    20, 7, -32768,
    20, 7, 32768,
    10, 7, 65536,
    10, 7, -65536,
    10, 7, -65536,
    10, 7, 65536,
    5, 7, 131072,
    5, 7, -131072,
    5, 7, -131072,
    5, 7, 131072,
    5, 7, 65536,
    5, 7, -65536,
    5, 7, -65536,
    5, 7, 65536,
    -1, 5, 3,
    5, 7, 65536,
    5, 7, -65536,
    5, 7, -65536,
};
long g_script_652e8[42] = {
    5, 7, 65536,
    -1, 5, 1,
    -1, 10, 34,
    -1, 7, 0,
    -1, 2, 0,
    12, 6, -131072,
    4, 6, 393216,
    10, 6, 0,
    -1, 5, 0,
    12, 6, 131072,
    4, 6, -393216,
    -1, 10, 2,
    10, 6, 0,
    -1, 9, (long)g_script_651f8,
};
