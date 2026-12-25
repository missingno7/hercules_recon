/* Measured VC5 compiler steering: these standard headers give 0xaaa0 the
 * original register order and the original order of its packed sum. The
 * original include choices are unknown. */
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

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
extern unsigned char *g_prims_word;
extern unsigned char *g_2df40;
extern unsigned char *g_title_draw_buffer;
extern unsigned char *g_dispatch_frame_base_71ec8;
/* 0xaaa0 reads red with a masked dword load and green and blue as separate
 * bytes, as its ENG1 twin 0x5a60 does. */
typedef struct Eng1Rgb {
    unsigned char r, g, b, cd;
} Eng1Rgb;
extern Eng1Rgb g_engine_eng3;
extern unsigned char g_engine_eng3_value;
extern unsigned char g_cur_eng3_now;
extern unsigned long g_level_eng3_state;
extern unsigned long g_level_eng3_value;
extern long g_colour_now;
extern unsigned char g_eng3_ambient_40634;
extern short g_frame_word_6ee84;
extern unsigned long g_eng3_colors_41460[8][64];

extern void title_0c690(void *, unsigned long);
extern void eng3_0ad60(int);

static __inline int eng3_color_clamp(int value)
{
    if (value < 0)
        return 0;
    return value > 255 ? 255 : value;
}

/* ENG3 0xaaa0: base colour (r0, g0, b0) plus per-channel rates scaled by the
 * fade level. It builds the current colour and the 8 x 64 table of per-step
 * colours (bank bit 0/1/2 selects the stepped r/g/b). */
void eng1_color_grid_update_5a60(int r0, int g0, int b0, int rr, int rg, int rb)
{
    int r;
    int g;
    int b;
    int ar;
    int ag;
    int ab;
    int tr;
    int tg;
    int tb;
    unsigned long c;
    int i;

    rr = ((unsigned int)rr << 1) * g_frame_word_6ee84;
    rg = ((unsigned int)rg << 1) * g_frame_word_6ee84;
    rb = ((unsigned int)rb << 1) * g_frame_word_6ee84;
    /* The original masks the two higher rates before packing. Work in
       unsigned bits for the shifts, including when a rate is negative. */
    g_level_eng3_state = (rr >> 8) + (rg & ~0xffu) + ((rb & ~0xffu) << 8);
    r = ((rr * g_engine_eng3.r) >> 15) + r0;
    if (r > 0xff)
        r = 0xff;
    g = ((rg * g_engine_eng3_value) >> 15) + g0;
    if (g > 0xff)
        g = 0xff;
    b = ((rb * g_cur_eng3_now) >> 15) + b0;
    if (b > 0xff)
        b = 0xff;
    g_eng3_ambient_40634 = (r + g + b) / 3;
    g = (unsigned int)g << 8;
    b = (unsigned int)b << 16;
    c = r + g + b;
    if (c == g_colour_now)
        return;
    g_colour_now = c;
    ab = 0;
    ag = 0;
    ar = 0;
    for (i = 0; i < 64; i++) {
        tr = (ar >> 13) + r0;
        if (tr > 0xff)
            tr = 0xff;
        tg = (ag >> 13) + g0;
        if (tg > 0xff)
            tg = 0xff;
        tg = (unsigned int)tg << 8;
        tb = (ab >> 13) + b0;
        if (tb > 0xff)
            tb = 0xff;
        tb = (unsigned int)tb << 16;
        g_eng3_colors_41460[0][i] = r + g + b;
        g_eng3_colors_41460[1][i] = tr + g + b;
        g_eng3_colors_41460[2][i] = r + tg + b;
        g_eng3_colors_41460[3][i] = tr + tg + b;
        g_eng3_colors_41460[4][i] = r + g + tb;
        g_eng3_colors_41460[5][i] = tr + g + tb;
        g_eng3_colors_41460[6][i] = r + tg + tb;
        g_eng3_colors_41460[7][i] = tr + tg + tb;
        ar += rr;
        ag += rg;
        ab += rb;
    }
    eng3_0ad60(g_frame_word_6ee84);
}

/* ENG3 0xad60: write the level clear color to both 0x2088-byte frame buffers. */
void eng3_0ad60(int unused_level)
{
    unsigned long color;
    int red, green, blue;

    (void)unused_level;
    color = g_level_eng3_value;
    red = color & 0xff;
    green = (color >> 8) & 0xff;
    blue = ((unsigned char *)&g_level_eng3_value)[2];
    red = eng3_color_clamp(red);
    green = eng3_color_clamp(green);
    blue = eng3_color_clamp(blue);

    g_dispatch_frame_base_71ec8[0x19] = (unsigned char)red;
    g_dispatch_frame_base_71ec8[0x1a] = (unsigned char)green;
    g_dispatch_frame_base_71ec8[0x1b] = (unsigned char)blue;
    g_dispatch_frame_base_71ec8[0x20a1] = (unsigned char)red;
    g_dispatch_frame_base_71ec8[0x20a2] = (unsigned char)green;
    g_dispatch_frame_base_71ec8[0x20a3] = (unsigned char)blue;
}
