/* Full existing level-frame descriptor; position consumers share this declaration. */
#include "effect_descriptor.h"
#include "dialog_data.h"
extern void eng1_02ac0(Effect *, int);
extern void eng3_07ee0(Effect *, int);
EffectDescriptor g_eng3_effect_37b68 = {
    128, 128, 8, 2, 3, 1, 200, 448, 0, 0, 32, 64,
    eng1_02ac0, eng3_07ee0, &g_eng1_dialog_operations_4d760.image.pattern, g_eng3_effect_palette_350e0
};
