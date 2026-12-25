/* Complete existing HUD/map views in native loader-zero storage.
 * Arrays in the map retain the independently addressed native member offsets;
 * these declarations do not establish an unchecked lane count's upper bound. */
#include "map_hud_storage.h"
HudCells g_eng3_hud_40110;
Eng3Map g_eng3_map_40650;
/* Palette bank is selected with & 7, and color index is clamped to 0..63. */
unsigned long g_eng3_colors_41460[512];
