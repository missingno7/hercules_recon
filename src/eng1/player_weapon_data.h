#ifndef ENG1_PLAYER_WEAPON_DATA_H
#define ENG1_PLAYER_WEAPON_DATA_H
#include <stddef.h>

/* Field views are corroborated by the original PC access widths. The record
 * counts below own the measured prefixes; historical allocation ends and
 * source spelling are not asserted. */
typedef struct WeaponAim { short angle, sprite, x, y, z_angle; } WeaponAim;
typedef struct WeaponEntry { long x, y, angle; unsigned short sprite, flags; } WeaponEntry;
typedef struct WeaponBounds { short lo[3], hi[3]; } WeaponBounds;
typedef struct PlayerDamageAndRates {
    long health[3][8];
    unsigned short beam_rate[20];
} PlayerDamageAndRates;

/* Native +96 is shared by the WORD-rate read and the legacy difficulty-3
 * DWORD view. One physical owner preserves that actual byte adjacency. */
extern PlayerDamageAndRates g_damage_table_55348;
extern unsigned short g_eng1_dirs_54c78[16];
extern WeaponAim g_eng1_rows_54c98[20], g_eng1_rows_54d60[6];
extern long g_eng1_weapon_velocity_55448[12];
extern WeaponEntry g_eng1_weapon_entries_55548[21];
extern WeaponEntry g_eng1_weapon_trail_entries_55698[4][22];
extern WeaponEntry *g_eng1_weapon_trails_55c18[4];
extern WeaponBounds g_71ee0[20];
extern unsigned short g_eng1_weapon_angle_71fd0, g_eng1_weapon_trail_71fd2;
extern unsigned short g_eng1_weapon_angles_71fe0[20];

typedef char weapon_data_layout[(sizeof(long)==4 && sizeof(void *)==4 &&
    sizeof(WeaponAim)==10 && sizeof(WeaponEntry)==16 &&
    offsetof(WeaponEntry,sprite)==12 && offsetof(WeaponEntry,flags)==14 &&
    sizeof(WeaponBounds)==12 && offsetof(PlayerDamageAndRates,beam_rate)==96 &&
    sizeof(PlayerDamageAndRates)==136)?1:-1];
#endif
