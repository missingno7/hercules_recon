typedef struct Eng3LevelContext {
    signed char level;
} Eng3LevelContext;

typedef struct Eng3InterfacePrefix {
    unsigned long signature;
    Eng3LevelContext *context;
} Eng3InterfacePrefix;

typedef struct Eng3LevelConfig {
    unsigned char red, green, blue, mode;
    unsigned char flags, option5, option6, option7;
    unsigned long primitive_count;
    unsigned char limit, shift, optione, optionf;
    void (*after_draw)(void);
    char *overlay;
    long value18, value1c;
} Eng3LevelConfig;

extern Eng3InterfacePrefix g_engine_interface;
extern Eng3LevelConfig g_eng3_levels_39870[12];
extern unsigned char *g_eng3_prims_405c4;
extern unsigned char *g_eng3_prim_43164;
extern unsigned char *g_eng3_frame_41448;
extern unsigned char *g_eng3_frame_4144c;
extern unsigned long g_eng3_40628;
extern unsigned long g_eng3_4062c;
extern unsigned long g_eng3_431d0;
extern long g_eng3_colour_40630;
extern unsigned char g_eng3_ambient_40634;
extern short g_eng3_3fa44;
extern unsigned long g_eng3_colors_41460[512];

extern void title_0c690(void *, unsigned long);
extern void eng3_0ad60(int);

static __inline int eng3_color_clamp(int value)
{
    if (value < 0)
        return 0;
    return value > 255 ? 255 : value;
}

static __inline int eng3_color_clamp_high(int value)
{
    return value > 255 ? 255 : value;
}

static __inline unsigned long eng3_pack_rgb(int red, int green, int blue)
{
    return (unsigned long)red + (((unsigned long)green << 8) +
           ((unsigned long)blue << 16));
}

/* ENG3 0xaaa0: update the fade color and its eight 64-entry channel ramps. */
void eng1_color_grid_update_5a60(int base_red, int base_green, int base_blue,
                int rate_red, int rate_green, int rate_blue)
{
    int level;
    int scaled_red, scaled_green, scaled_blue;
    int red, green, blue, average;
    int red_accumulator, green_accumulator, blue_accumulator;
    int row;
    int table_red, table_green, table_blue;
    unsigned long new_color;

    level = *(volatile short *)&g_eng3_3fa44;
    scaled_red = (rate_red << 1) * level;
    scaled_green = (rate_green << 1) * level;
    scaled_blue = (rate_blue << 1) * level;

    g_eng3_4062c =
        (((unsigned long)scaled_blue & 0x00ffff00UL) << 8) +
        (unsigned long)(scaled_red >> 8) +
        ((unsigned long)scaled_green & 0xffffff00UL);

    red = ((scaled_red * (int)(*(volatile unsigned long *)&g_eng3_40628 & 0xffUL)) >> 15) +
          base_red;
    red = eng3_color_clamp_high(red);
    green = ((scaled_green * (int)((volatile unsigned char *)&g_eng3_40628)[1]) >> 15) +
            base_green;
    green = eng3_color_clamp_high(green);
    blue = ((scaled_blue * (int)((volatile unsigned char *)&g_eng3_40628)[2]) >> 15) +
           base_blue;
    blue = eng3_color_clamp_high(blue);

    average = (red + green + blue) / 3;
    g_eng3_ambient_40634 = (unsigned char)average;
    new_color = eng3_pack_rgb(red, green, blue);
    if (new_color == (unsigned long)g_eng3_colour_40630)
        return;

    g_eng3_colour_40630 = (long)new_color;
    red_accumulator = 0;
    green_accumulator = 0;
    blue_accumulator = 0;
    for (row = 0; row != 64; ++row) {
        table_red = eng3_color_clamp_high(base_red + (red_accumulator >> 13));
        table_green = eng3_color_clamp_high(base_green + (green_accumulator >> 13));
        table_blue = eng3_color_clamp_high(base_blue + (blue_accumulator >> 13));
        g_eng3_colors_41460[row] = eng3_pack_rgb(red, green, blue);
        g_eng3_colors_41460[64 + row] = eng3_pack_rgb(table_red, green, blue);
        g_eng3_colors_41460[128 + row] = eng3_pack_rgb(red, table_green, blue);
        g_eng3_colors_41460[192 + row] = eng3_pack_rgb(table_red, table_green, blue);
        g_eng3_colors_41460[256 + row] = eng3_pack_rgb(red, green, table_blue);
        g_eng3_colors_41460[320 + row] = eng3_pack_rgb(table_red, green, table_blue);
        g_eng3_colors_41460[384 + row] = eng3_pack_rgb(red, table_green, table_blue);
        g_eng3_colors_41460[448 + row] = eng3_pack_rgb(table_red, table_green, table_blue);
        red_accumulator += scaled_red;
        green_accumulator += scaled_green;
        blue_accumulator += scaled_blue;
    }

    eng3_0ad60(*(volatile short *)&g_eng3_3fa44);
}

/* ENG3 0xad60: write the level clear color to both 0x2088-byte frame buffers. */
void eng3_0ad60(int unused_level)
{
    unsigned long color;
    int red, green, blue;

    (void)unused_level;
    color = g_eng3_431d0;
    red = color & 0xff;
    green = (color >> 8) & 0xff;
    blue = ((unsigned char *)&g_eng3_431d0)[2];
    red = eng3_color_clamp(red);
    green = eng3_color_clamp(green);
    blue = eng3_color_clamp(blue);

    g_eng3_frame_4144c[0x19] = (unsigned char)red;
    g_eng3_frame_4144c[0x1a] = (unsigned char)green;
    g_eng3_frame_4144c[0x1b] = (unsigned char)blue;
    g_eng3_frame_4144c[0x20a1] = (unsigned char)red;
    g_eng3_frame_4144c[0x20a2] = (unsigned char)green;
    g_eng3_frame_4144c[0x20a3] = (unsigned char)blue;
}
