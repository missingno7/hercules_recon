/* Loader-zero weapon scratch, owned by the paired-actor weapon family.
 * Native 1a440 writes all six WORDs of twenty bounds at 71ee0, and fills ten
 * DWORDs (twenty angle WORDs) at 71fe0. The independent angle/ring cells are
 * WORD-wide. No storage is supplied for the intervening native gaps. */
#include "player_weapon_data.h"
WeaponBounds g_71ee0[20];
unsigned short g_eng1_weapon_angle_71fd0;
unsigned short g_eng1_weapon_trail_71fd2;
unsigned short g_eng1_weapon_angles_71fe0[20];
