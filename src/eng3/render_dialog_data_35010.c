#include "dialog_data.h"
/* ENG3 render-mode callbacks and dialog font data. Native dialog c=(ch-1)&31
 * reads byte triples. The 29 observed glyph records end before the separately
 * referenced initialized object at 0x350c8; no 31/32-entry allocation is inferred.
 * Strings are ordinary literals, including the original two backslashes. */
extern void title_03050();
extern void title_03100();
extern void title_17b90();
extern void title_17bf0();
extern void title_17cb0();
extern void title_181e0();
extern void title_03d10();
extern void eng3_empty_2390();
void (*g_220d0[8])() = { title_03050, title_03100, title_17b90, title_17bf0, title_17cb0, title_181e0, title_03d10, eng3_empty_2390 };
char *g_eng1_dialog_scripts_4d720[16] = {
    "PAUSED",
    "CONTINUE",
    "QUIT",
    "ARE YOU SURE \\",
    "NO",
    "YES",
    "PLEASE INSERT A",
    "CONTROLLER INTO",
    "CONTROLLER PORT [",
    "UNABLE TO READ",
    "CDROM",
    "PLEASE CORRECT",
    "PLEASE INSERT CD",
    "LOADING",
    "DEMO MODE",
    0
};
/* The font has 29 initialized glyphs. The indexed character reader
 * also observes the adjacent pattern representation; retain that read view. */
DialogGlyphAndPattern g_eng1_dialog_operations_4d760 = { { {

    { 96, 40, 20 },
    { 122, 77, 15 },
    { 116, 40, 13 },
    { 129, 40, 18 },
    { 147, 40, 13 },
    { 0, 0, 0 },
    { 137, 77, 17 },
    { 0, 0, 0 },
    { 160, 40, 8 },
    { 0, 0, 0 },
    { 0, 0, 0 },
    { 168, 40, 12 },
    { 96, 59, 23 },
    { 180, 40, 21 },
    { 201, 40, 18 },
    { 120, 59, 14 },
    { 134, 59, 19 },
    { 153, 59, 15 },
    { 168, 59, 12 },
    { 180, 59, 15 },
    { 195, 59, 16 },
    { 0, 0, 0 },
    { 0, 0, 0 },
    { 0, 0, 0 },
    { 211, 59, 17 },
    { 0, 0, 0 },
    { 228, 59, 11 },
    { 219, 40, 14 },
    { 233, 40, 6 },
}, { 4, { 0xaaaabbbb, 0x88889999, 0x66667777, 0x44445555 } } } };
unsigned short g_eng3_effect_palette_350e0[16] = { 0, 18432, 20480, 22528, 24576, 26624, 28672, 30720, 16384, 18432, 20480, 22528, 24576, 26624, 28672, 30720 };
