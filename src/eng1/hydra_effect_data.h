#ifndef ENG1_HYDRA_EFFECT_DATA_H
#define ENG1_HYDRA_EFFECT_DATA_H
#include <stddef.h>
#include "color_transition_views.h"

/* One measured initialized physical span, native588a8..58ac0. The pattern
 * reader overlaps the palette; the256-WORD palette upload overlaps every
 * following field. None of these views is a second allocation or capacity. */
struct Effect;
struct ColorEffect;
typedef struct Eng1HydraEffectDescriptor36 {
    unsigned short prims, count;
    unsigned char scroll, divisor, density, blend;
    short x, y, z;
    unsigned char r, g, b;
    void (__cdecl *place)(struct Effect *, int);
    void (__cdecl *update)(struct ColorEffect *, long);
    long *pattern;
    void *palette;
} Eng1HydraEffectDescriptor36;
typedef struct Eng1HydraRect16 { short x, y, w, h; } Eng1HydraRect16;
typedef struct Eng1HydraStaticFields {
    long pattern_prefix[6];
    unsigned short palette_prefix[16];
    Eng1HydraEffectDescriptor36 descriptors[6];
    Eng1ColorTransitionPair8 color_pairs[8];
    unsigned char color_presets[6][6];
    unsigned short palette_words_58a1c[2];
    unsigned char color_rows[10][6];
    unsigned short palette_words_58a5c[2];
    Eng1HydraRect16 clear_rect;
    char map_filename[12];
    /* Only the palette reader establishes this tail's WORD format. No
     * unobserved callback/header record or filename capacity is asserted. */
    unsigned short palette_words_58a74[38];
} Eng1HydraStaticFields;
typedef union Eng1HydraStaticData {
    Eng1HydraStaticFields fields;
    long pattern_words[134];
    unsigned short palette_words[268];
} Eng1HydraStaticData;
typedef char eng1_hydra_descriptor_layout[
    sizeof(Eng1HydraEffectDescriptor36)==36 &&
    offsetof(Eng1HydraEffectDescriptor36,place)==20 &&
    offsetof(Eng1HydraEffectDescriptor36,update)==24 &&
    offsetof(Eng1HydraEffectDescriptor36,pattern)==28 &&
    offsetof(Eng1HydraEffectDescriptor36,palette)==32 ? 1 : -1];
typedef char eng1_hydra_physical_layout[
    sizeof(Eng1HydraStaticData)==536 &&
    offsetof(Eng1HydraStaticFields,palette_prefix)==24 &&
    offsetof(Eng1HydraStaticFields,descriptors)==56 &&
    offsetof(Eng1HydraStaticFields,color_pairs)==272 &&
    offsetof(Eng1HydraStaticFields,color_presets)==336 &&
    offsetof(Eng1HydraStaticFields,color_rows)==376 &&
    offsetof(Eng1HydraStaticFields,clear_rect)==440 &&
    offsetof(Eng1HydraStaticFields,map_filename)==448 &&
    offsetof(Eng1HydraStaticFields,palette_words_58a74)==460 ? 1 : -1];
extern Eng1HydraStaticData g_eng1_hydra_static_data_588a8;
#endif
