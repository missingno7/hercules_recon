/* ENG1 initialized storage. See the dB extent/consumer receipt.
 * Typed observed footprint only; original C identity/capacity is unproved. */
#include "level_data_layouts.h"

/* RVA 0x63c80; Native 0x36e90 has 8-byte stride and six/12 iterations from 0x632bc (+4); native 0x38880 strides +8 from 0x63c84 (+4) to exclusive 0x63ce4. Four 16-bit fields x/y/z/kind. */
Eng1BurstPlacement g_burst_records_63c80[12] = {
    { -20, 0, 40, 104 },
    { -70, -40, 40, 104 },
    { -40, 70, 0, 104 },
    { 0, 20, 70, 104 },
    { 40, -70, 0, 104 },
    { 70, -40, 30, 104 },
    { 20, 0, -40, 104 },
    { 70, 40, 40, 104 },
    { 40, -70, 0, 104 },
    { 0, -20, 40, 104 },
    { -40, 70, 40, 104 },
    { -70, 40, 30, 104 },
};

