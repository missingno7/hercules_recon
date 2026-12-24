/* 30290 reads the first 16 eight-byte event rows. The flag program at
 * 51b20 and the 14 motion pairs at 51b28 overlap these WORDs and extend to
 * 51b60. This observed 160-byte allocation owns all three mutable views. */
#include "event_motion_51ac0.h"
unsigned short g_51ac0[20][4] = {
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
    { 16393, 16392, 16393, 16393 },
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
    { 2, 0, 65535, 0 },
    { 6, 0, 65535, 0 },
    { 999, 9, 65535, 0 },
    { 1, 0, 2, 0 },
    { 3, 0, 4, 0 },
    { 5, 0, 6, 0 },
    { 7, 0, 8, 0 },
    { 9, 0, 10, 0 },
    { 11, 0, 12, 0 },
    { 13, 0, 14, 0 },
};
