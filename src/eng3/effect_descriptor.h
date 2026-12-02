#ifndef HERCULES_ENG3_EFFECT_DESCRIPTOR_H
#define HERCULES_ENG3_EFFECT_DESCRIPTOR_H
typedef struct Effect Effect;
typedef struct EffectPattern EffectPattern;
typedef struct EffectDescriptor {
    unsigned short prims, count;
    unsigned char scroll, divisor, density, blend;
    short x, y, z;
    unsigned char r, g, b;
    void (*place)(Effect *, int);
    void (*update)(Effect *, int);
    EffectPattern *pattern;
    unsigned short *palette;
} EffectDescriptor;
typedef char effect_descriptor_size[sizeof(EffectDescriptor)==36?1:-1];
extern EffectDescriptor g_eng3_effect_37b68;
#endif
