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
extern unsigned long g_engine_eng3;
extern unsigned long g_level_eng3_state;
extern unsigned long g_level_eng3_value;
extern long g_colour_now;
extern unsigned char g_eng3_ambient_40634;
extern short g_frame_word_6ee84;
extern unsigned long g_eng3_colors_41460[512];

extern void title_0c690(void *, unsigned long);
extern void eng3_0ad60(int);

/* ENG3 0xa700: clear the current frame ordering table and select the primitive
 * half for the active level when rendering into the first frame buffer. */
void eng3_0a700(void)
{
    unsigned long primitive_count;

    title_0c690((void *)(g_title_draw_buffer + 0x88), 0x800);
    if (g_title_draw_buffer == g_dispatch_frame_base_71ec8) {
        primitive_count =
            g_eng3_levels_39870[(int)g_engine_interface.context->level]
                .primitive_count;
        g_2df40 = g_prims_word + primitive_count * 40;
    } else {
        g_2df40 = g_prims_word;
    }
}

