/* Player damage and the overlapping beam-rate prefix, native 55348..553d0.
 * Three genuine health rows followed by twenty observed rate WORDs. This is
 * one 136-byte owner, so the native difficulty-3 reads retain the same bytes.
 * The remaining bytes before the independent mask owner at 553e8 are unowned.
 */
#include "player_weapon_data.h"
PlayerDamageAndRates g_damage_table_55348 = {
    {
        { 5, 8, 10, 12, 15, 16, 20, 22 },
        { 12, 18, 25, 30, 35, 40, 45, 50 },
        { 15, 22, 30, 38, 45, 50, 55, 60 },
    },
    { 16, 16, 12, 12, 12, 9, 9, 9, 9, 9, 7, 7, 7, 7, 7, 5, 5, 5, 5, 5 }
};
