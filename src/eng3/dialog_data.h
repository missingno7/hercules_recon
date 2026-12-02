#ifndef HERCULES_ENG3_DIALOG_DATA_H
#define HERCULES_ENG3_DIALOG_DATA_H
typedef struct DialogGlyph { unsigned char u, v, width; } DialogGlyph;
typedef struct EffectPattern { long width; unsigned long cells[4]; } EffectPattern;
typedef struct DialogPatternLayout { DialogGlyph glyphs[29]; EffectPattern pattern; } DialogPatternLayout;
typedef union DialogGlyphAndPattern {
    DialogPatternLayout image;
    unsigned char font_read_bytes[93]; /* Native c=0..30 read footprint, not 31 font initializers. */
} DialogGlyphAndPattern;
typedef char dialog_pattern_size[sizeof(DialogGlyphAndPattern)==108?1:-1];
extern DialogGlyphAndPattern g_eng1_dialog_operations_4d760;
extern unsigned short g_eng3_effect_palette_350e0[16];
#endif
