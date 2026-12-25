/* ENG3 0x1c010..0x1c282: placement records of every map layer. The record views
 * describe the native accesses; they impose no group, placement or allocation
 * capacity. */
/* Measured VC5 compiler steering: with these headers VC5 loads the summands of
 * the z coordinates in the original order. The original include choices are
 * unknown. */
#include <windows.h>
#include <stdio.h>
#include "map_hud_storage.h"

typedef struct SpatialType {
    short x, y, z;
    unsigned short flags, kind;
} SpatialType;
typedef struct KindInfo {
    unsigned char *owner;
    long unknown;
} KindInfo;
typedef struct ProfileOffset { long dx, dy; } ProfileOffset;
typedef struct ForestPlacement {
    unsigned short x, y, z, type;
} ForestPlacement;
typedef struct ForestRecord {
    long x, y, z;
    unsigned short flags, state, kind;
    unsigned short unknown_12;
} ForestRecord;
struct Eng3Layer {
    unsigned char unknown_00[12];
    unsigned short count;
    short offset;                     /* from its own address to the placements */
};
extern SpatialType *g_actor_spatial_types;
extern KindInfo g_kind_info[];
extern ProfileOffset g_offsets_var[];
extern unsigned short g_engine_engine_eng3_word;
extern Eng3Map g_eng3_map_40650;
/* The allocator takes the address of the owner slot as an integer here: with a pointer parameter VC5
   shares that address with the earlier store to the slot, which the original does not (0x1c059,
   0x1c091). */
extern void *title_0c450(unsigned long slot, unsigned long bytes, unsigned long flags);

void eng3_1c010(void)
{
    SpatialType *types = g_actor_spatial_types;
    int group, i;
    int count2, count4;
    short *block;
    ForestPlacement *place;
    ForestRecord *record;
    SpatialType *type;
    if (!types)
        return;
    if (!g_engine_engine_eng3_word) {
        g_engine_engine_eng3_word = g_eng3_map_40650.layer_count_186;
        for (group = 0; group < g_engine_engine_eng3_word; group++) {
            g_kind_info[group].owner = 0;
            count4 = count2 = 0;
            g_kind_info[group].unknown = g_eng3_map_40650.layers_74[group].count;
            if (g_kind_info[group].unknown) {
                record = (ForestRecord *)title_0c450((unsigned long)&g_kind_info[group].owner,
                    (g_kind_info[group].unknown + 1) * sizeof(ForestRecord), 0);
                if (record) {
                    record++;
                    block = &g_eng3_map_40650.layers_74[group].offset;
                    place = (ForestPlacement *)((unsigned char *)block + *block);
                    for (i = 0; i < g_kind_info[group].unknown; i++) {
                        type = &types[place->type];
                        record->x = (unsigned long)(place->x + type->x) << 16;
                        record->y = (unsigned long)(place->y + type->y) << 16;
                        record->z = (unsigned long)(place->z + type->z) << 16;
                        record->flags = type->flags;
                        record->state = 0;
                        record->kind = type->kind;
                        if (record->kind == 6 && (unsigned char)record->flags == 2)
                            count2++;
                        if (record->kind == 6 && (unsigned char)record->flags == 4)
                            count4++;
                        record++;
                        place++;
                    }
                }
            }
            g_offsets_var[group].dx = count4;
            g_offsets_var[group].dy = count2;
        }
        return;
    }
    for (group = 0; group < g_engine_engine_eng3_word; group++) {
        if (!g_kind_info[group].owner)
            continue;
        record = (ForestRecord *)g_kind_info[group].owner + 1;
        block = &g_eng3_map_40650.layers_74[group].offset;
        place = (ForestPlacement *)((unsigned char *)block + *block);
        for (i = 0; i < g_kind_info[group].unknown; i++) {
            type = &types[place->type];
            if (type->flags & 0x200) {
                record->x = (unsigned long)(place->x + type->x) << 16;
                record->y = (unsigned long)(place->y + type->y) << 16;
                record->z = (unsigned long)(place->z + type->z) << 16;
                record->flags = type->flags;
                record->state = 0;
                record->kind = type->kind;
            }
            record++;
            place++;
        }
    }
}
