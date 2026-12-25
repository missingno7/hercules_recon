/* ENG3 0x1c010..0x1c282. Offset/stride views describe the native accesses;
 * they impose no group, placement or allocation capacity. */
typedef struct SpatialType {
    short x, y, z;
    unsigned short flags, kind;
} SpatialType;
typedef struct KindInfo {
    unsigned char *owner;
    long unknown;
} KindInfo;
typedef struct ProfileOffset { long dx, dy; } ProfileOffset;
typedef struct Eng3Layer Eng3Layer;
extern SpatialType *g_actor_spatial_types;
extern KindInfo g_kind_info[];
extern ProfileOffset g_eng3_offsets_40c40[];
extern unsigned short g_eng3_40bc6;
extern signed char g_eng3_layer_count_40786;
extern Eng3Layer *g_eng3_layers_40674;
extern void *title_0c450(void **, unsigned long, unsigned long);

#define U16(p, o) (*(unsigned short *)((unsigned char *)(p) + (o)))
#define S16(p, o) (*(short *)((unsigned char *)(p) + (o)))
#define U32(p, o) (*(unsigned long *)((unsigned char *)(p) + (o)))

void eng3_1c010(void)
{
    SpatialType *types = g_actor_spatial_types;
    unsigned char *block, *place, *record, *allocated;
    SpatialType *type;
    int group, i, count2, count4;
    if (!types) return;
    if (!g_eng3_40bc6) {
        /* MOVSX byte -> AX, then the native unsigned WORD group comparison. */
        g_eng3_40bc6 = g_eng3_layer_count_40786;
        for (group = 0; group < g_eng3_40bc6; group++) {
            block = (unsigned char *)g_eng3_layers_40674 + group * 16;
            g_kind_info[group].owner = 0;
            count2 = count4 = 0;
            g_kind_info[group].unknown = U16(block, 12);
            if (g_kind_info[group].unknown) {
                allocated = (unsigned char *)title_0c450(
                    (void **)&g_kind_info[group],
                    (g_kind_info[group].unknown + 1) * 20, 0);
                if (allocated) {
                    record = allocated + 20;
                    block = (unsigned char *)g_eng3_layers_40674 + group * 16 + 14;
                    place = block + S16(block, 0);
                    for (i = 0; i < g_kind_info[group].unknown; i++) {
                        type = types + U16(place, 6);
                        U32(record, 0) = (unsigned long)(U16(place, 0) + type->x) << 16;
                        U32(record, 4) = (unsigned long)(U16(place, 2) + type->y) << 16;
                        U32(record, 8) = (unsigned long)(U16(place, 4) + type->z) << 16;
                        U16(record, 12) = type->flags;
                        U16(record, 14) = 0;
                        U16(record, 16) = type->kind;
                        if (U16(record, 16) == 6 && (unsigned char)U16(record, 12) == 2) count2++;
                        if (U16(record, 16) == 6 && (unsigned char)U16(record, 12) == 4) count4++;
                        record += 20;
                        place += 8;
                    }
                }
            }
            g_eng3_offsets_40c40[group].dx = count4;
            g_eng3_offsets_40c40[group].dy = count2;
        }
        return;
    }
    for (group = 0; group < g_eng3_40bc6; group++) {
        if (!g_kind_info[group].owner) continue;
        record = g_kind_info[group].owner + 20;
        block = (unsigned char *)g_eng3_layers_40674 + group * 16 + 14;
        place = block + S16(block, 0);
        for (i = 0; i < g_kind_info[group].unknown; i++) {
            type = types + U16(place, 6);
            if (type->flags & 0x200) {
                U32(record, 0) = (unsigned long)(U16(place, 0) + type->x) << 16;
                U32(record, 4) = (unsigned long)(U16(place, 2) + type->y) << 16;
                U32(record, 8) = (unsigned long)(U16(place, 4) + type->z) << 16;
                U16(record, 12) = type->flags;
                U16(record, 14) = 0;
                U16(record, 16) = type->kind;
            }
            record += 20;
            place += 8;
        }
    }
}
