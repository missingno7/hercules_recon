/* Six signed X/Y velocity pairs, native 55448..55478. The six coarse
 * angle bytes map to even indices 0,2,4,6,8,10; the following existing WORD
 * program owner starts exactly at 55478. Flat spelling preserves its users. */
#include "player_weapon_data.h"
long g_eng1_weapon_velocity_55448[12] = {
    655360, 0,
    463339, 324337,
    198574, 458752,
    198574, 458752,
    463339, 324337,
    655360, 0,
};
