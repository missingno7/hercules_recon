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

/* ENG3 0xa700: clear the current frame ordering table and select the primitive
 * half for the active level when rendering into the first frame buffer. */
void eng3_0a700(void)
{
    unsigned long primitive_count;

    title_0c690((void *)(g_eng3_frame_41448 + 0x88), 0x800);
    if (g_eng3_frame_41448 == g_eng3_frame_4144c) {
        primitive_count =
            g_eng3_levels_39870[(int)g_engine_interface.context->level]
                .primitive_count;
        g_eng3_prim_43164 = g_eng3_prims_405c4 + primitive_count * 40;
    } else {
        g_eng3_prim_43164 = g_eng3_prims_405c4;
    }
}

