/* Existing native consumer record definitions; member offsets are unchanged. */
#ifndef ENG3_MAP_HUD_STORAGE_H
#define ENG3_MAP_HUD_STORAGE_H
typedef struct HudCells {
    unsigned short cell[2];
    unsigned short cached[2];
    unsigned short gauge;
    unsigned short unknown_0a;
} HudCells;
typedef struct Eng3Layer Eng3Layer;
typedef struct Eng3Map {
    unsigned long *table_50;
    unsigned long *shape_table_54;
    unsigned char *uvs_58;
    short *shapes_5c;
    unsigned long *table_60;
    unsigned long *table_64;
    unsigned long *table_68;
    unsigned long *table_6c;
    unsigned long *table_70;
    Eng3Layer *layers_74;
    unsigned long *shades_78;
    unsigned short (*cell_flags_7c)[2];  /* OV10 MAPindex: special, light (1b564, 20761). */
    unsigned long *table_80;
    unsigned long *lanes_84[32];
    short lane_rows_104[32];
    short lane_columns_144[32];
    signed char lane_limit_184;
    signed char groups_185;
    signed char layer_count_186;
    signed char lane_count_187;
    signed char shape_count_188;
    signed char count_189;
    signed char count_18a;
} Eng3Map;
#endif
