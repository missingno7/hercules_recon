/* ENG3 twelve 32-byte level/camera/render rows. Existing consumers index by
 * the shared level IDs 0..11, copy/read the color, mode, flags, primitive count,
 * limit/shift and callback fields. Strings remain ordinary NUL-terminated literals. */
typedef struct Eng3LevelConfig {
    unsigned char red, green, blue, mode;
    unsigned char flags, option5, option6, option7;
    unsigned long primitive_count;
    unsigned char limit, shift, optione, optionf;
    void (*after_draw)(void);
    char *overlay;
    long value18, value1c;
} Eng3LevelConfig;
typedef char level_config_size[sizeof(Eng3LevelConfig)==32?1:-1];
extern void eng3_16c40(void);
extern void eng3_071a0(void);
Eng3LevelConfig g_eng3_levels_39870[12] = {
    { 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, "------", 0, 0 },
    { 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, "------", 0, 0 },
    { 66, 123, 121, 0, 2, 0, 0, 0, 2048, 29, 5, 0, 0, eng3_16c40, "GT.OVL", 0, 0 },
    { 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, "------", 0, 0 },
    { 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, "------", 0, 0 },
    { 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, "------", 0, 0 },
    { 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, "------", 0, 0 },
    { 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, "------", 0, 0 },
    { 0, 0, 0, 0, 2, 0, 0, 0, 2048, 29, 5, 0, 0, eng3_071a0, "CY.OVL", 0, 0 },
    { 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, "------", 0, 0 },
    { 0, 0, 0, 0, 2, 0, 0, 0, 2048, 30, 6, 0, 0, 0, "TO.OVL", 0, 0 },
    { 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, "------", 0, 0 },
};
