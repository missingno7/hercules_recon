/* TU-context hypothesis (lane tJ 2026-10-20; adopted under the owner's per-unit real-header policy):
   <windows.h> gives g_engine_interface front-end id 21823, whose hash bits 11..9 (=010) make c2 sort the
   0c9b0 level-switch operands as the original does (cases 3/5/6 c|e, others e|c), restoring the 3712-byte
   size. <memory.h> stands for any genuine +1..+8 (mod 16) id shift; it selects the numerator/denominator
   load order parity. Header identity is not established. */
#include <windows.h>
#include <memory.h>
/* TITLE unit 0x197f0..0x1d380 (one C object; 0x1c500, the tally screen, is its last function and owns
   the literal that ends its .data). Its functions share one private .bss
   block (scripts/unit_bounds.py). Declarations unified from six region files; random_limit is
   unsigned here because callers compare its result unsigned. */
#include "title_engine.h"
#include "title_screen.h"
typedef struct TitleTallyContext {   /* engine context: player-presence mask at +0x1c */
    signed char unknown_00;           /* level */
    unsigned char unknown_01[0x0c - 0x01];
    signed char unknown_0c;
    signed char unknown_0d;
    signed char unknown_0e;
    unsigned char unknown_0f;
    unsigned char unknown_10;
    unsigned char unknown_11;
    unsigned char unknown_12[0x14 - 0x12];
    unsigned short unknown_14;
    unsigned short unknown_16;
    unsigned short unknown_18;
    unsigned short unknown_1a;
    unsigned short unknown_1c;
    unsigned char unknown_1e[0x30 - 0x1e];
    unsigned long unknown_30;
} TitleTallyContext;

struct title_pos {
    short x;
    short y;
};

struct DigitSprite {
    char unknown_00[0x34];
    short frame;
    char unknown_36[0x54-0x36];
    unsigned long flags;
};

/* Layout-chosen definition order. VC5 emits explicit zeros in this
   order within the unit, preserving the original TITLE storage offsets. */
static int g_2acf8 = 0;
static int g_2acfc = 0;
static int g_2ad00[48] = {0};
static TitleObject *g_2adc0 = 0;
static int g_2adc4 = 0;
static int g_2adc8[48] = {0};
static int g_2ae88[8] = {0};
static int g_2aea8[48] = {0};
static int g_2af68 = 0;
static TitleObject *g_2af70[20] = {0};
static int g_2afc0 = 0;
static int g_2afc4 = 0;
static TitleObject *g_2afc8 = 0;
static int g_2afcc = 0;
static TitleObject *g_2afd0 = 0;
static int g_2afd4 = 0;
static int g_2afd8 = 0;
static int g_2afdc = 0;
static int g_2afe0 = 0;
static int g_2afe4 = 0;
static int g_2afe8 = 0;
static int g_2afec = 0;
static int g_2aff0 = 0;
static int g_2aff4 = 0;
static int g_2aff8[4] = {0};
static int g_2b008 = 0;
static int g_2b00c = 0;
static int g_2b010 = 0;
static TitleObject *g_2b014 = 0;
static int g_2b018[8] = {0};
static int g_2b038[8] = {0};
static TitleObject *g_2b058[2] = {0};
static TitleObject *g_2b060 = 0;
static int g_2b068[8] = {0};
static int g_2b088 = 0;
static int g_2b08c = 0;
static int g_2b090 = 0;
static int g_2b098[20] = {0};
static TitleObject *g_2b0e8 = 0;
static int g_2b0ec = 0;
static int g_2b0f0[4] = {0};
static int g_2b100 = 0;
/* Constant slots at 2b104 and 2b108. VC5 requires eight-byte alignment
   for a two-pointer array, incompatible with the first cell's address. */
static TitleObject *g_2b104 = 0;
static TitleObject *g_2b108 = 0;
static TitleObject *g_2b10c = 0;
static TitleObject *g_2b110 = 0;
static TitleObject *g_2b118[7] = {0};
static TitleObject *g_2b134 = 0;
static int g_2b138[8] = {0};
static int g_2b158[8] = {0};
static unsigned int g_2b178 = 0;
static int g_2b180[20] = {0};
static int g_2b1d0 = 0;
static int g_2b1d4 = 0;
static TitleObject *g_2b1d8[4] = {0};
static int g_2b1e8[20] = {0};
static TitleObject *g_2b238 = 0;
static TitleObject *g_2b240[48] = {0};
static TitleObject *g_2b300 = 0;
static TitleObject *g_2b304 = 0;
static int g_2b308 = 0;
static TitleObject *g_2b30c = 0;
static int g_2b310 = 0;
static int g_2b314 = 0;
static int g_2b318 = 0;
static TitleObject *g_2b31c = 0;
static int g_2b320 = 0;
static int g_2b324 = 0;
static int g_2b328 = 0;
static TitleObject *g_2b330[8] = {0};
static int g_2b350 = 0;
static int g_2b354 = 0;
static int g_2b358 = 0;
static int g_2b35c = 0;
static int g_2b360 = 0;
/* A single eight-byte array starts at 2b368 under VC5. */
/* Unreferenced original storage, size from the original layout.
   Hypothesis, not recovered source. */
static int g_unused_2b364 = 0;
/* Unreferenced original storage, size from the original layout.
   Hypothesis, not recovered source. */
static int g_unused_2b368 = 0;
static int g_2b36c = 0;
extern int g_2cc64;
extern TitleObject *g_29e08;
extern int g_2cc60;
extern int g_2cc68;
extern signed char g_23270[];
extern signed char g_23290[];

void release_actor(void *p);
unsigned int random_limit(int a);
int title_0c4d0(int a);
void title_054f0(int a, int b);
void title_05ad0(int a, void *b);
void title_05cc0(int a1, signed char *buf, int reset, int a4, int a5);
TitleObject *title_17ad0(int a0, int a1, int a2, int size, int a4);
void title_18600(TitleObject *o, struct title_pos *pos);
void title_19820(void);
void title_19a40(int a1, int a2, int a3, int a4, int a5, int a6, int a7);
void set_decimal_digits(struct DigitSprite *thousands, struct DigitSprite *hundreds,
                        struct DigitSprite *tens, struct DigitSprite *units, int value);

/* Initialized data of this unit (TITLE.DLL .data 0x264f0..0x26717), in address order. Arrays of 8+ bytes
   are 8-aligned, so 0x265b4 and 0x26634 are not arrays of their own (0x26634 is g_26630[i + 1]). */
unsigned char g_264f0[4] = {  /* read by 0x3da0 (element type pending) */
    1, 3, 5, 15,
};
unsigned char g_264f8[16] = {  /* read by 0x3100..0x3da0 and 0x17f50..0x186e0 (element type pending) */
    0, 0, 1, 0, 2, 0, 0, 0, 3, 1, 0, 0, 2, 0, 0, 0,
};
unsigned char g_26508[172] = {  /* read by 0x3da0 (element type pending) */
    16, 17, 18, 19, 20, 21, 22, 32, 33, 34, 35, 36, 37, 38, 48, 49,
    50, 51, 52, 53, 54, 64, 65, 66, 67, 68, 69, 70, 80, 81, 82, 83,
    84, 85, 86, 96, 97, 98, 99, 100, 101, 102, 144, 145, 146, 147, 148, 149,
    150, 160, 161, 162, 163, 164, 165, 166, 176, 177, 178, 179, 180, 181, 182, 192,
    193, 194, 195, 196, 197, 198, 208, 209, 210, 211, 212, 213, 214, 224, 225, 226,
    227, 228, 229, 230, 240, 241, 242, 243, 244, 245, 246, 134, 133, 132, 131, 130,
    129, 128, 112, 113, 114, 115, 116, 117, 118, 6, 5, 4, 3, 2, 1, 0,
    4, 12, 20, 28, 6, 14, 22, 30, 7, 15, 23, 31, 8, 16, 24, 32,
    9, 17, 25, 33, 10, 18, 26, 34, 12, 20, 28, 36, 12, 28, 44, 60,
    14, 30, 46, 62, 15, 31, 47, 63, 17, 33, 49, 65, 18, 34, 50, 66,
    20, 36, 52, 68, 31, 63, 95, 127, 33, 65, 97, 129,
};
int g_265b8[7] = {
    32, 96, 104, 116, 128, 140, 156,
};
int g_265d8[8] = {  /* read by 0x1b150 */
    597, 621, 645, 669, 693, 717, 621, 741,
};
int g_265f8[8] = {  /* read by 0x1b150 */
    24, 24, 24, 24, 24, 24, 24, 24,
};
int g_26618[6] = {  /* frame list ending in -1 */
    821, 821, 822, 822, -1, 0,
};
int g_26630[58] = {  /* frame/delay pairs ending in -1, -1 */
    797, 5, 797, 5, 798, 5, 798, 5,
    799, 5, 799, 5, 800, 5, 800, 5,
    801, 5, 801, 5, 802, 5, 802, 5,
    803, 100, 803, 100, 804, 100, 804, 100,
    805, 100, 805, 100, 806, 100, 806, 100,
    807, 100, 807, 100, 808, 100, 808, 100,
    809, 100, 809, 100, 821, 5, 821, 5,
    -1, -1,
};

void title_197f0(void)
{
    int i;

    for (i = 0; i < 0x14; i++) {
        g_2b1e8[i] = -1;
    }
    for (i = 0; i < 0x30; i++) {
        g_2aea8[i] = -1;
    }
    for (i = 0; i < 0x30; i++) {
        g_2b240[i] = 0;
    }
}

void title_19820(void)
{
    int i;

    for (i = 0; i < 0x30; i++) {
        if (g_2aea8[i] == 0) {
            if (g_2b240[i] != 0) {
                release_actor(g_2b240[i]);
                g_2b240[i] = 0;
            }
            g_2aea8[i] = 2;
        }
    }
}

void title_19870(int limit)
{
    int tab[16];
    int i;

    tab[0] = 0;
    tab[1] = 0;
    tab[2] = 2;
    tab[3] = 0;
    tab[4] = 1;
    tab[5] = 0;
    tab[6] = 0;
    tab[7] = 0;
    tab[8] = 0;
    tab[9] = 0;
    tab[10] = -2;
    tab[11] = 0;
    tab[12] = -1;
    tab[13] = 0;
    tab[14] = 0;
    tab[15] = 0;
    for (i = 0; i < 0x30; i++) {
        if (g_2aea8[i] == 0) {
            if (g_2b240[i]->unknown_04a > 0) {
                g_2b240[i]->unknown_04a -= 4;
                if ((int)g_2b240[i]->unknown_034 > limit) {
                    g_2b240[i]->unknown_034--;
                }
                g_2b240[i]->unknown_000 += tab[(g_2b240[i]->unknown_004 >> 16) & 0xf] << 16;
                g_2b240[i]->unknown_004 += g_2adc8[i];
                g_2b240[i]->unknown_074 += random_limit(7);
                g_2ad00[i] -= g_2ad00[i] >> 2;
                if (g_2b240[i]->unknown_004 > 0x1000000) {
                    if (g_2b240[i] != 0) {
                        release_actor(g_2b240[i]);
                        g_2b240[i] = 0;
                    }
                    g_2aea8[i] = -1;
                }
            } else {
                if (g_2b240[i] != 0) {
                    release_actor(g_2b240[i]);
                    g_2b240[i] = 0;
                }
                g_2aea8[i] = -1;
            }
        }
    }
}

void title_199b0(int limit)
{
    int i;

    for (i = 0; i < 0x30; i++) {
        if (g_2aea8[i] == 0) {
            if (g_2b240[i]->unknown_04a > 0) {
                g_2b240[i]->unknown_04a -= 8;
                if ((int)g_2b240[i]->unknown_034 > limit) {
                    g_2b240[i]->unknown_034--;
                }
                g_2b240[i]->unknown_074 += random_limit(0x2f);
            } else {
                if (g_2b240[i] != 0) {
                    release_actor(g_2b240[i]);
                    g_2b240[i] = 0;
                }
                g_2aea8[i] = -1;
            }
        }
    }
}

void title_19a40(int a1, int a2, int a3, int a4, int a5, int a6, int a7)
{
    int i;

    if (g_2b1d0 == 4) {
        return;
    }
    for (i = 0; i < 0x30; i++) {
        if (g_2aea8[i] == -1) {
            g_2b240[i] = title_17ad0(0, 0, 0, a2, 0);
            if (g_2b240[i] == 0) {
                return;
            }
            g_2b240[i]->unknown_034 = (short)(a6 + a1);
            g_2b240[i]->unknown_000 = a3;
            g_2b240[i]->unknown_004 = a4;
            g_2b240[i]->unknown_008 = a5;
            g_2b240[i]->unknown_04a = (unsigned short)a7;
            g_2b240[i]->unknown_023 = 6;
            g_2b240[i]->unknown_03e = 0xa;
            g_2b240[i]->unknown_074 += random_limit(0x1000);
            g_2b240[i]->unknown_054 |= 5;
            g_2ad00[i] = 0;
            g_2adc8[i] = 0x10000;
            g_2aea8[i] = 0;
            return;
        }
    }
}

void title_19b40(void)
{
    switch (g_2b090) {
    case 0:
        g_2afc8 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2afc8->unknown_034 = 1;
        g_2b110 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b110->unknown_034 = 1;
        g_2afc8->unknown_023 = 6;
        g_2afc8->unknown_03e = 10;
        g_2b110->unknown_023 = 6;
        g_2b110->unknown_03e = 20;
        g_2afc8->unknown_04a = 0x80;
        g_2b110->unknown_04a = 0xff;
        g_2b110->unknown_000 = 0x20000;
        g_2b110->unknown_004 = 0x20000;
        g_2afc8->unknown_008 = 0x3e80000;
        g_2b110->unknown_008 = 0x3e80000;
        g_2b110->unknown_054 |= 6;
        g_2b090 = 1;
        /* fall through */
    case 1:
        if (g_2afc8->unknown_008 > 0) {
            g_2afc8->unknown_008 -= 0x4b0000;
            g_2b110->unknown_008 -= 0x4b0000;
        } else {
            g_2afc8->unknown_008 = 0;
            g_2b110->unknown_008 = 0;
            g_2b090 = 2;
            g_2afe8 = 0x80;
        }
        break;
    }
    g_2afc8->unknown_04a = (unsigned short)g_2afe4;
    g_2b110->unknown_04a = (unsigned short)(g_2afe4 * 2);
}

void title_19c90(void)
{
#include "../shared/vc5_compat.h"
#line 358
    int i;

    g_2b350 ^= 1;
    for (i = 0; i < 20; i++) {
        switch (g_2b1e8[i]) {
        case 0:
            g_2af70[i] = title_17ad0(0, 0, 0, 0x2012, 0);
            g_2af70[i]->unknown_034 = random_limit(8) + 0x24d;
            g_2af70[i]->unknown_000 = 0x500000;
            g_2af70[i]->unknown_004 = 0x3c0000;
            g_2af70[i]->unknown_023 = 6;
            g_2af70[i]->unknown_03e = 20;
            g_2b180[i] = -0xa0000;
            g_2b098[i] = (random_limit(8) - 5) << 16;
            g_2b1e8[i] = 1;
            break;
        case 1:
            g_2af70[i]->unknown_000 += g_2b098[i];
            g_2b098[i] -= g_2b098[i] >> 4;
            g_2af70[i]->unknown_004 += g_2b180[i];
            if (random_limit(100) < 50) {
                /* Native TITLE+0x19dad/+0x19db9/+0x19dd5 is frame/Y/X; sequence that order on modern compilers. */
#if HERC_VC5
                title_19a40(0x23f, 0x2012,
                            ((random_limit(16) - 8) << 16) + g_2af70[i]->unknown_000,
                            ((random_limit(16) - 8) << 16) + g_2af70[i]->unknown_004,
                            0, random_limit(3), g_2afe4);
#else
                int palette;
                unsigned int frame;
                unsigned int dy;
                unsigned int dx;
                int y;
                int x;

                palette = g_2afe4;
                frame = random_limit(3);
                dy = random_limit(16);
                y = ((dy - 8) << 16) + g_2af70[i]->unknown_004;
                dx = random_limit(16);
                x = ((dx - 8) << 16) + g_2af70[i]->unknown_000;
                title_19a40(0x23f, 0x2012, x, y, 0, frame, palette);
#endif
            }
            if (g_2af70[i]->unknown_004 < 0x460000) {
                g_2b00c = 0;
            }
            if (g_2af70[i]->unknown_004 > 0x460000) {
                g_2af70[i]->unknown_004 = 0x460000;
                g_2b180[i] = -(g_2b180[i] >> 2);
            }
            if (g_29e08->unknown_000 > g_2af70[i]->unknown_000) {
                if (g_2b0ec == 0) {
                    title_054f0(0x4322, (int)g_29e08);
                }
                g_2b1e8[i] = 2;
                title_19a40(0x23f, 0x2012,
                            ((random_limit(16) - 8) << 16) + g_2af70[i]->unknown_000,
                            ((random_limit(16) - 8) << 16) + g_2af70[i]->unknown_004,
                            0, 9, g_2afe4);
            }
            g_2b180[i] += 0x8000;
            g_2af70[i]->unknown_034++;
            if (g_2af70[i]->unknown_034 == 0x255) {
                g_2af70[i]->unknown_034 = 0x24d;
            }
            if (g_2b1e8[i] != -1) {
                g_2af70[i]->unknown_04a = g_2afe4;
            }
            break;
        case 2:
            g_2af70[i]->unknown_000 += g_2b098[i];
            g_2b098[i] -= g_2b098[i] >> 4;
            g_2af70[i]->unknown_054 |= 5;
            if (g_2af70[i]->unknown_04a > 0) {
                g_2af70[i]->unknown_04a -= 4;
            } else {
                g_2b1e8[i] = 3;
            }
            if (g_2af70[i]->unknown_004 > -0xc80000) {
                g_2af70[i]->unknown_004 -= 0x30000;
            }
            g_2af70[i]->unknown_034++;
            if (g_2af70[i]->unknown_034 == 0x255) {
                g_2af70[i]->unknown_034 = 0x24d;
            }
            break;
        }
    }
}

void title_19fa0(void)
{
    g_2b354 ^= 1;
    switch (g_2adc4) {
    case 0:
        g_2b014 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b014->unknown_034 = 0x2b;
        g_2b014->unknown_000 = 0xffc00000;
        g_2b014->unknown_004 = 0xffcc0000;
        g_2b014->unknown_008 = g_2afd4 << 16;
        g_2b014->unknown_054 &= 0x7fffffff;
        g_2b014->unknown_023 = 6;
        g_2b014->unknown_03e = 0x1e;
        g_2b0e8 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b0e8->unknown_034 = 0x41;
        g_2b0e8->unknown_000 = 0;
        g_2b0e8->unknown_004 = 0xffcc0000;
        g_2b0e8->unknown_008 = g_2afd4 << 16;
        g_2b0e8->unknown_054 &= 0x7fffffff;
        g_2b0e8->unknown_023 = 6;
        g_2b0e8->unknown_03e = 0x1e;
        g_2adc4 = 2;
        break;
    case 1:
        g_2b014->unknown_054 |= 0x80000000;
        g_2b014->unknown_008 = g_2afd4;
        if (g_2b354) {
            g_2b014->unknown_034++;
            if (g_2b014->unknown_034 == 0x41) {
                g_2b014->unknown_034 = 0x2b;
            }
        }
        g_2b0e8->unknown_054 |= 0x80000000;
        g_2b0e8->unknown_008 = g_2afd4;
        if (g_2b354) {
            g_2b0e8->unknown_034++;
            if (g_2b0e8->unknown_034 == 0x57) {
                g_2b0e8->unknown_034 = 0x41;
            }
        }
        if (g_2afd4 > 0) {
            g_2afd4 -= 0x4b0000;
        } else {
            g_2afd4 = 0;
        }
        g_2b014->unknown_04a = g_2afe4;
        g_2b0e8->unknown_04a = g_2afe4;
        break;
    }
}

void title_1a180(void)
{
    g_2b358 ^= 1;
    if (g_2b358 != 0) {
        return;
    }
    switch (g_2b010) {
    case 0:
        g_2b31c = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b31c->unknown_034 = 0x1eb;
        g_2b31c->unknown_000 = 0x6e0000;
        g_2b31c->unknown_004 = 0x420000;
        g_2b31c->unknown_023 = 6;
        g_2b31c->unknown_03e = 0x32;
        g_2b31c->unknown_054 |= 0x10;
        g_2b010 = 1;
        break;
    case 1:
        if (random_limit(100) <= 10) {
            g_2b010 = 2;
        }
        break;
    case 2:
        g_2b31c->unknown_034++;
        if (g_2b31c->unknown_034 == 0x1f7) {
            g_2b31c->unknown_034 = 0x1eb;
            g_2b010 = 1;
            if (random_limit(100) < 25 && g_2b0ec == 0) {
                title_054f0(0x4320, (int)g_2b31c);
            }
        }
        break;
    }
    g_2b31c->unknown_04a = g_2afe4;
}

void set_decimal_digits(struct DigitSprite *thousands, struct DigitSprite *hundreds,
                        struct DigitSprite *tens, struct DigitSprite *units, int value)
{
    int r1, r2, r3, d1, d2, d3;

    /* The quotients are taken from the remainder expression, not only from the named remainder. */
    d1 = value / 1000;
    r1 = value - d1 * 1000;
    thousands->frame = d1;
    d2 = (value - d1 * 1000) / 100;
    r2 = r1 - d2 * 100;
    hundreds->frame = d2;
    d3 = r2 / 10;
    tens->frame = d3;
    r3 = r2 - d3 * 10;
    units->frame = r3;
    thousands->frame += 90;
    hundreds->frame += 90;
    tens->frame += 90;
    units->frame += 90;
    if (value < 1000) thousands->flags &= 0x7fffffff;
    else thousands->flags |= 0x80000000;
    if (value < 100) hundreds->flags &= 0x7fffffff;
    else hundreds->flags |= 0x80000000;
    if (value < 10) tens->flags &= 0x7fffffff;
    else tens->flags |= 0x80000000;
}

void title_1a3a0(void)
{
    int j;
    int k;
    int r;

    switch (g_2afe0) {
    case 0:
        for (j = 0; j < 7; j++) {
            g_2b118[j] = title_17ad0(0, 0, 0, 0x2012, 0);
            g_2b118[j]->unknown_034 = 0x5a;
            g_2b118[j]->unknown_023 = 6;
            g_2b118[j]->unknown_03e = 0x1e;
            g_2b118[j]->unknown_000 = (g_265b8[j] - 0x40) << 16;
            g_2b118[j]->unknown_004 = 0xffcc0000;
            g_2b118[j]->unknown_008 = g_2afd4;
            g_2b118[j]->unknown_054 &= 0x7fffffff;
        }
        g_2b118[0]->unknown_034 = 0x64;
        g_2b118[1]->unknown_034 = 0x65;
        g_2b118[6]->unknown_034 = 0x66;
        g_2afe0 = 2;
        break;
    case 1:
        if (g_2afd4 <= 0 && g_2afdc < g_2b318) {
            if (g_2b0ec == 0) {
                r = g_2afdc % 10;
                if (r == 0) {
                    title_054f0(0x31b, r);
                }
            }
            g_2afdc++;
        }
        if (g_2afdc == g_2b318 && g_2afd4 == 0 && g_2cc64 != 2) {
            g_29e08->unknown_034 = 3;
            g_2afe0 = 3;
            g_2cc64 = 2;
            g_2b008 = 10;
            if (g_2aff0 < 10) {
                title_0c4d0(0x16);
            } else if (g_2aff0 < 0x14) {
                title_0c4d0(0x1a);
            } else if (g_2aff0 < 0x28) {
                title_0c4d0(0x1c);
            } else if (g_2aff0 < 0x3c) {
                title_0c4d0(0x22);
            } else if (g_2aff0 < 0x50) {
                title_0c4d0(0x21);
            } else if (g_2aff0 < 0x64) {
                title_0c4d0(0x1b);
            } else {
                title_0c4d0(0x1f);
            }
        }
        set_decimal_digits((struct DigitSprite *)g_2b118[2], (struct DigitSprite *)g_2b118[3],
                           (struct DigitSprite *)g_2b118[4], (struct DigitSprite *)g_2b118[5], g_2afdc);
        break;
    case 2:
        break;
    case 3:
        if (g_2aff0 >= g_2b328 && g_2b08c != 0 && g_2b324 < g_2b328) {
            if (g_2b0ec == 0) {
                title_054f0(0x31d, 0);
            }
            g_2b1e8[g_2b324] = 0;
            g_2b324++;
        }
        g_2afe0 = 4;
        /* fall through */
    case 4:
        if (g_2b08c != 0 && g_2cc64 == 1) {
            g_2cc64 = 5;
        }
        break;
    }
    for (k = 0; k < 7; k++) {
        g_2b118[k]->unknown_04a = g_2afe4;
        g_2b118[k]->unknown_008 = g_2afd4;
    }
}

void title_1a630(void)
{
    switch (g_2afc4) {
    case 0:
        g_2b060 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b060->unknown_034 = 0x21c;
        g_2b060->unknown_023 = 6;
        g_2b060->unknown_03e = 0x32;
        g_2b060->unknown_000 = 0xff830000;
        g_2b060->unknown_004 = 0xfea20000;
        g_2afc4 = 2;
        break;
    case 1:
        break;
    case 2:
        if (g_2b060->unknown_004 < 0x6a0000) {
            g_2b060->unknown_004 += 0x80000;
        } else {
            if (g_2b0ec == 0) {
                title_054f0(0x431f, (int)g_2b060);
            }
            g_2afc4 = 3;
            g_2b060->unknown_004 = 0x6a0000;
        }
        break;
    case 3:
        g_2b35c ^= 1;
        if (g_2b35c == 0) {
            g_2b060->unknown_034++;
            if (g_2b060->unknown_034 == 0x229) {
                g_2b060->unknown_034 = 0x20b;
                g_2afc4 = 4;
            }
        }
        break;
    case 4:
        g_2b35c ^= 1;
        if (g_2b35c == 0) {
            g_2b060->unknown_034++;
            if (g_2b060->unknown_034 == 0x21c) {
                g_2b060->unknown_034 = 0x20b;
            }
        }
        break;
    }
    g_2b060->unknown_04a = g_2afe4;
}

void title_1a7c0(void)
{
    g_2b360 ^= 1;
    switch (g_2cc64) {
    case 0:
        g_29e08 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_29e08->unknown_034 = 0x229;
        g_29e08->unknown_023 = 6;
        g_29e08->unknown_03e = 0x32;
        g_29e08->unknown_000 = 0xffab0000;
        g_29e08->unknown_004 = 0x210000;
        g_2cc64 = 1;
        g_2b238 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b238->unknown_034 = 0x17;
        g_2b238->unknown_023 = 6;
        g_2b238->unknown_03e = 0x32;
        g_2b238->unknown_000 = 0xffab0000;
        g_2b238->unknown_004 = 0x210000;
        g_2cc60 = 0;
        g_2cc68 = 0;
        g_29e08->unknown_034 = 0x229;
        break;
    case 2:
        g_2cc64 = 3;
        break;
    case 3:
        if (g_2b360 != 0) {
            g_2b238->unknown_034++;
            g_29e08->unknown_034++;
            if (g_29e08->unknown_034 == 8) {
                if (g_2b0ec == 0) {
                    title_054f0(0x4321, (int)g_29e08);
                }
            }
            if (g_29e08->unknown_034 == 0xf) {
                if (g_2b0ec == 0) {
                    title_054f0(0x430f, (int)g_29e08);
                }
            }
            if (g_29e08->unknown_034 == 0x16) {
                g_29e08->unknown_034 = 3;
                g_2b238->unknown_034 = 0x17;
                g_2cc64 = 1;
                g_2afec = 1;
                g_29e08->unknown_034 = 0x229;
            }
        }
        break;
    case 4:
        break;
    case 5:
        g_2cc60 = 0;
        g_2cc68 = 0;
        g_29e08->unknown_034 = 0x229;
        g_2b00c = 0;
        g_2cc64 = 6;
        break;
    case 6:
        title_05cc0(0x229, g_23270, 0, 0, 0);
        g_2b00c = g_2b00c + 1;
        if (g_2b00c > 5) {
            g_2cc64 = 7;
            g_2cc60 = 0;
            g_2cc68 = 0;
            g_29e08->unknown_034 = 0x231;
        }
        break;
    case 7:
        title_05cc0(0x231, g_23290, 4, 6, 0);
        if (g_29e08->unknown_000 > 0xc80000) {
            g_29e08->unknown_054 |= 0x10;
            g_2cc64 = 8;
        }
        break;
    case 8:
        title_05cc0(0x231, g_23290, 4, 6, 0);
        if (g_29e08->unknown_000 < 0) {
            g_2cc60 = 0;
            g_2cc68 = 0;
            g_29e08->unknown_034 = 0x229;
            if (g_2b0ec == 0) {
                title_054f0(0x4323, (int)g_2b238);
            }
            g_2cc64 = 9;
        }
        break;
    case 1:
    case 9:
        title_05cc0(0x229, g_23270, 0, 0, 0);
        break;
    }
    switch (g_2afec) {
    case 0:
        break;
    case 1:
        g_2b238->unknown_034 = 0x302;
        g_2afec = 2;
        break;
    case 2:
        if (g_2b360 != 0) {
            g_2b238->unknown_034++;
            if (g_2b238->unknown_034 == 0x30d) {
                g_2b238->unknown_034 = 0x30d;
                g_2afec = 3;
            }
        }
        break;
    case 3:
        if (g_2b360 != 0) {
            if (random_limit(0x64) < 0x32) {
                g_2b238->unknown_034++;
            }
            if (g_2b238->unknown_034 == 0x31c) {
                g_2b238->unknown_034 = 0x30d;
            }
        }
        break;
    }
    g_29e08->unknown_04a = g_2afe4;
    g_2b238->unknown_04a = g_2afe4;
}

void title_1ab70(int which)
{
    switch (which) {
    case 0:
        g_2b1d8[0]->unknown_034++;
        if (g_2b1d8[0]->unknown_034 >= 0x1e6) {
            g_2b1d8[0]->unknown_034 = 0x18e;
        }
        break;
    case 1:
        g_2b1d8[1]->unknown_034++;
        if (g_2b1d8[1]->unknown_034 >= 0x124) {
            g_2b1d8[1]->unknown_034 = 0xcc;
        }
        break;
    case 2:
        g_2b1d8[2]->unknown_034++;
        if (g_2b1d8[2]->unknown_034 >= 0x185) {
            g_2b1d8[2]->unknown_034 = 0x12d;
        }
        break;
    case 3:
        g_2b1d8[3]->unknown_034++;
        if (g_2b1d8[3]->unknown_034 >= 0xc3) {
            g_2b1d8[3]->unknown_034 = 0x6b;
        }
        break;
    }
}

void title_1ac10(int which)
{
    int n;

    if (g_2b0f0[which] == 4) {
        return;
    }
    for (n = 5; n != 0; n--) {
        title_19a40(0x23f, 0x2012,
            ((random_limit(0x20) - 0x10) << 16) + g_2b1d8[which]->unknown_000,
            ((random_limit(0x20) - 0x30) << 16) + g_2b1d8[which]->unknown_004,
            0, random_limit(3), g_2afe4);
    }
}

void title_1ac90(void)
{
    int i;

    for (i = 0; i < 4; i++) {
        switch (g_2aff8[i]) {
        case 0:
            g_2b1d8[i] = title_17ad0(0, 0, 0, 0x2012, 0);
            switch (i) {
            case 0:
                g_2b1d8[0]->unknown_034 = g_2b0f0[0] + 0x14a;
                if (g_2b1d8[0]->unknown_034 < 0x18e)
                    g_2b1d8[0]->unknown_034 += 0x5c;
                break;
            case 1:
                g_2b1d8[1]->unknown_034 = g_2b0f0[1] + 0x88;
                if (g_2b1d8[1]->unknown_034 < 0xcc)
                    g_2b1d8[1]->unknown_034 += 0x5c;
                break;
            case 2:
                g_2b1d8[2]->unknown_034 = g_2b0f0[2] + 0xe9;
                if (g_2b1d8[2]->unknown_034 < 0x12d)
                    g_2b1d8[2]->unknown_034 += 0x5c;
                break;
            case 3:
                g_2b1d8[3]->unknown_034 = g_2b0f0[3] + 0x27;
                if (g_2b1d8[3]->unknown_034 < 0x6b)
                    g_2b1d8[3]->unknown_034 += 0x5c;
                break;
            }
            g_2b1d8[i]->unknown_000 = (i * 15 << 18) - 0x5a0000;
            g_2b1d8[i]->unknown_004 = 0x80000;
            g_2b1d8[i]->unknown_008 = 0x3e80000;
            g_2b1d8[i]->unknown_054 &= 0x7fffffff;
            g_2aff8[i] = 1;
            break;
        case 1:
            break;
        case 2:
            g_2b1d8[i]->unknown_054 |= 0x80000000;
            if (g_2b1d8[i]->unknown_008 > 0) {
                g_2b1d8[i]->unknown_008 -= 0x640000;
                title_1ab70(i);
            } else {
                if (g_2b0ec == 0)
                    title_054f0(0x4319, (int)g_2b1d8[i]);
                g_2b1d8[i]->unknown_008 = 0;
                g_2aff8[i] = 4;
                title_1ab70(i);
            }
            break;
        case 3:
            break;
        case 4:
            title_1ab70(i);
            switch (i) {
            case 0:
                if (g_2b0f0[0] != -1 && g_2b0f0[0] == (int)g_2b1d8[0]->unknown_034 - 0x18a) {
                    title_05ad0(0x319, g_2b1d8[0]);
                    if (g_2b0ec == 0)
                        title_054f0(0x31a, 0);
                    g_2aff8[0] = 5;
                    g_2b1d8[0]->unknown_04a = 0xff;
                    title_1ac10(0);
                }
                break;
            case 1:
                if (g_2aff8[0] > 4 && g_2b0f0[1] != -1 && g_2b0f0[1] == (int)g_2b1d8[1]->unknown_034 - 0xc8) {
                    title_05ad0(0x319, g_2b1d8[1]);
                    if (g_2b0ec == 0)
                        title_054f0(0x31a, 0);
                    g_2aff8[1] = 5;
                    g_2b1d8[1]->unknown_04a = 0xff;
                    title_1ac10(1);
                }
                break;
            case 2:
                if (g_2aff8[1] > 4 && g_2b0f0[2] != -1 && g_2b0f0[2] == (int)g_2b1d8[2]->unknown_034 - 0x129) {
                    title_05ad0(0x319, g_2b1d8[2]);
                    if (g_2b0ec == 0)
                        title_054f0(0x31a, 0);
                    g_2aff8[2] = 5;
                    g_2b1d8[2]->unknown_04a = 0xff;
                    title_1ac10(2);
                }
                break;
            case 3:
                if (g_2aff8[2] > 4 && g_2b0f0[3] != -1 && g_2b0f0[3] == (int)g_2b1d8[3]->unknown_034 - 0x67) {
                    title_05ad0(0x319, g_2b1d8[3]);
                    if (g_2b0ec == 0) {
                        title_054f0(0x31a, 0);
                        if (((ScreenContext *)g_engine_interface.context_004)->unknown_00[0x11] == 0xf)
                            title_054f0(0x31e, 0);
                    }
                    g_2aff8[3] = 5;
                    g_2b1d8[3]->unknown_04a = 0xff;
                    title_1ac10(3);
                }
                break;
            }
            break;
        case 5:
            if (g_2b1d8[i]->unknown_04a > 0x80)
                g_2b1d8[i]->unknown_04a -= 4;
            else
                g_2aff8[i] = 6;
            if (g_2b1d0 != 4 && random_limit(0x14) == 0) {
                /* Native TITLE+0x1b08e/+0x1b09a/+0x1b0b7 is frame/Y/X; sequence that order on modern compilers. */
#if HERC_VC5
                title_19a40(0x23f, 0x2012,
                            ((random_limit(0x20) - 0x10) << 16) + g_2b1d8[i]->unknown_000,
                            ((random_limit(4) - 8) << 16) + g_2b1d8[i]->unknown_004,
                            0, random_limit(3), g_2afe4);
#else
                int palette;
                unsigned int frame;
                unsigned int dy;
                unsigned int dx;
                int y;
                int x;

                palette = g_2afe4;
                frame = random_limit(3);
                dy = random_limit(4);
                y = ((dy - 8) << 16) + g_2b1d8[i]->unknown_004;
                dx = random_limit(0x20);
                x = ((dx - 0x10) << 16) + g_2b1d8[i]->unknown_000;
                title_19a40(0x23f, 0x2012, x, y, 0, frame, palette);
#endif
            }
            break;
        default:
            break;
        }
        if (g_2aff8[i] != 5)
            g_2b1d8[i]->unknown_04a = (unsigned short)g_2afe4;
    }
}

void title_1b150(void)
{
    int i;
    int k;
    int v;

    g_2b308 = 0;
    for (i = 0; i < 8; i++) {
        switch (g_2ae88[i]) {
        case 0:
            g_2b330[i] = title_17ad0(0, 0, 0, 0x2012, 0);
            g_2b018[i] = (i << 21) - 0x700000;
            g_2b038[i] = 0xffd60000;
            g_2b138[i] = 0;
            g_2b158[i] = 0;
            g_2b330[i]->unknown_034 = (unsigned short)g_265d8[i];
            g_2b330[i]->unknown_023 = 6;
            g_2b330[i]->unknown_03e = 0x1e;
            g_2b330[i]->unknown_000 = (random_limit(0x140) - 0xa0) << 16;
            g_2b330[i]->unknown_004 = (random_limit(0x100) - 0x80) << 16;
            g_2b330[i]->unknown_008 = g_2b320;
            g_2b330[i]->unknown_054 &= 0x7fffffff;
            g_2b068[i] = 0;
            g_2ae88[i] = 4;
            break;
        case 1:
            g_2b330[i]->unknown_034++;
            if ((int)g_2b330[i]->unknown_034 == g_265f8[i] + g_265d8[i])
                g_2b330[i]->unknown_034 = (unsigned short)g_265d8[i];
            if (g_2b320 > 0)
                g_2b320 -= 0x4b0000;
            else
                g_2b320 = 0;
            g_2b330[i]->unknown_008 = g_2b320;
            if (g_2b320 == 0)
                g_2ae88[i] = 2;
            break;
        case 2:
            if (g_2b1d0 != 4 && g_2b068[i] != -1) {
                g_2b068[i]++;
                if ((int)g_2b330[i]->unknown_034 == g_265d8[i] && g_2b068[i] >= 5 * (5 * i) + 0x1e) {
                    g_2b068[i] = -1;
                    if (((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c == 0xff && g_2af68 == 1)
                        g_2af68 = 2;
                    if (i == 7) {
                        if (((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c == 0xff) {
                            if (g_2b0ec == 0)
                                title_054f0(0x325, 0);
                            switch (random_limit(2)) {
                            case 0:
                                title_0c4d0(0x5f);
                                break;
                            case 1:
                                title_0c4d0(0x5a);
                                break;
                            case 2:
                                title_0c4d0(0x55);
                                break;
                            }
                        }
                        g_2ae88[0] = 9;
                    }
                } else {
                    g_2b330[i]->unknown_034++;
                    if ((int)g_2b330[i]->unknown_034 == g_265f8[i] + g_265d8[i])
                        g_2b330[i]->unknown_034 = (unsigned short)g_265d8[i];
                }
            }
            break;
        case 4:
            g_2b330[i]->unknown_054 |= 0x80000000;
            if (!(((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c & 1))
                g_2b330[0]->unknown_054 |= 5;
            if (!(((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c & 2))
                g_2b330[1]->unknown_054 |= 5;
            if (!(((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c & 4))
                g_2b330[2]->unknown_054 |= 5;
            if (!(((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c & 8))
                g_2b330[3]->unknown_054 |= 5;
            if (!(((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c & 0x10))
                g_2b330[4]->unknown_054 |= 5;
            if (!(((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c & 0x20))
                g_2b330[5]->unknown_054 |= 5;
            if (!(((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c & 0x40))
                g_2b330[6]->unknown_054 |= 5;
            if (!(((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c & 0x80))
                g_2b330[7]->unknown_054 |= 5;
            g_2ae88[i] = 1;
            break;
        case 9:
            if (((TitleTallyContext *)g_engine_interface.context_004)->unknown_1c == 0xff) {
                if (g_2acfc == 0x63)
                    g_2acfc = 1;
                if (g_2af68 == 4 && g_2acfc == 2)
                    g_2ae88[0] = 13;
            } else {
                g_2ae88[0] = 13;
            }
            break;
        case 13:
            v = 0x3c;
            k = 0;
            do {
                g_2ae88[k] = 0xa;
                g_2b068[k] = v;
                v -= 4;
                k++;
            } while (v > 0x1c);
            break;
        case 10:
            if (++g_2b068[i] >= 0x3c) {
                g_2b158[i] = 0;
                g_2ae88[i] = 11;
            }
            break;
        case 11:
            g_2b330[i]->unknown_004 += g_2b158[i];
            g_2b158[i] += -0x10000;
            if (g_2b330[i]->unknown_004 < (int)0xff600000)
                g_2ae88[i] = 12;
            break;
        case 12:
            g_2b308++;
            break;
        default:
            break;
        }
        if (g_2ae88[i] != 12) {
            if (!(g_2b330[i]->unknown_054 & 5) && g_2ae88[i] != 3 && random_limit(0x64) < 3) {
                /* Native TITLE+0x1b5d4/+0x1b5ea/+0x1b604 is frame/Y/X; sequence modern draws and keep Z before Y. */
#if HERC_VC5
                title_19a40(0x23f, 0x2012,
                            ((random_limit(0x10) - 8) << 16) + g_2b330[i]->unknown_000,
                            g_2b330[i]->unknown_004 - (int)(random_limit(0x18) << 16),
                            g_2b330[i]->unknown_008,
                            random_limit(3),
                            g_2afe4);
#else
                {
                    int palette;
                    unsigned int frame;
                    int z;
                    unsigned int dy;
                    unsigned int dx;
                    int y;
                    int x;

                    palette = g_2afe4;
                    frame = random_limit(3);
                    z = g_2b330[i]->unknown_008;
                    dy = random_limit(0x18);
                    y = g_2b330[i]->unknown_004 - (int)(dy << 16);
                    dx = random_limit(0x10);
                    x = ((dx - 8) << 16) + g_2b330[i]->unknown_000;
                    title_19a40(0x23f, 0x2012, x, y, z, frame, palette);
                }
#endif
            }
            if (!(g_2b330[i]->unknown_054 & 5))
                g_2b330[i]->unknown_04a = (unsigned short)g_2afe4;
            else
                g_2b330[i]->unknown_04a = (unsigned short)(g_2afe4 >> 1);
            if (g_2ae88[i] > 0 && g_2ae88[i] <= 2) {
                g_2b330[i]->unknown_000 += g_2b138[i];
                g_2b330[i]->unknown_004 += g_2b158[i];
                g_2b138[i] = (g_2b018[i] - g_2b330[i]->unknown_000) >> 3;
                g_2b158[i] = (g_2b038[i] - g_2b330[i]->unknown_004) >> 3;
            }
        }
    }
}

void title_1b710(void)
{
    switch (g_2acfc) {
    case 0:
        g_2b134 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b300 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b134->unknown_034 = 0x31c;
        g_2b300->unknown_034 = 0x31c;
        g_2b300->unknown_023 = 6;
        g_2b300->unknown_03e = 0x1e;
        g_2b300->unknown_04a = 0;
        g_2b134->unknown_023 = 6;
        g_2b134->unknown_03e = 0x14;
        g_2b134->unknown_04a = 0;
        g_2b300->unknown_054 |= 6;
        g_2b300->unknown_000 = 0x20000;
        g_2b300->unknown_004 = 0x20000;
        g_2b300->unknown_04a = 0;
        g_2b134->unknown_04a = 0;
        g_2b134->unknown_054 &= 0x7fffffff;
        g_2b300->unknown_054 &= 0x7fffffff;
        g_2acfc = 0x63;
        break;
    case 1:
        g_2b134->unknown_054 |= 0x80000000;
        g_2b300->unknown_054 |= 0x80000000;
        if (g_2b134->unknown_04a < 0x80) {
            g_2b134->unknown_04a += 0x10;
        } else {
            g_2acfc = 2;
        }
        break;
    case 2:
        if (g_2b308 == 8) {
            g_2b134->unknown_004 += 0xfffc0000;
            g_2b300->unknown_004 += 0xfffc0000;
            if (g_2b134->unknown_004 < 0x1000000) {
                g_2acfc = 3;
            }
        }
        break;
    case 3:
        g_2b134->unknown_054 &= 0x7fffffff;
        g_2b300->unknown_054 &= 0x7fffffff;
        break;
    case 4:
        g_2b134->unknown_04a = g_2afe4;
        break;
    }
    if (g_2acfc != 0) {
        g_2b300->unknown_04a = g_2b134->unknown_04a << 1;
    }
}

void title_1b900(void)
{
    switch (g_2acf8) {
    case 3:
        g_2b10c->unknown_04a = g_2afe4;
        break;
    case 2:
        if (g_2b10c->unknown_04a < 0x80) {
            g_2b10c->unknown_04a += 8;
        } else {
            g_2acf8 = 3;
        }
        break;
    case 1:
        g_2b10c = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b304 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b10c->unknown_034 = 0x2fd;
        if (g_2aff0 > 0x50) {
            g_2b10c->unknown_034 = 0x301;
        } else if (g_2aff0 > 0x3c) {
            g_2b10c->unknown_034 = 0x300;
        } else if (g_2aff0 > 0x28) {
            g_2b10c->unknown_034 = 0x2ff;
        } else if (g_2aff0 > 0x14) {
            g_2b10c->unknown_034 = 0x2fe;
        }
        g_2b304->unknown_034 = g_2b10c->unknown_034;
        g_2b304->unknown_023 = 6;
        g_2b304->unknown_03e = 0x14;
        g_2b304->unknown_04a = 0;
        g_2b10c->unknown_023 = 6;
        g_2b10c->unknown_03e = 0xa;
        g_2b10c->unknown_04a = 0;
        g_2b304->unknown_054 |= 6;
        g_2b10c->unknown_004 = 0xff900000;
        g_2b304->unknown_000 = g_2b10c->unknown_000 + 0x20000;
        g_2b304->unknown_004 = g_2b10c->unknown_004 + 0x20000;
        g_2acf8 = 2;
        break;
    }
    if (g_2acf8 != 0) {
        g_2b304->unknown_04a = g_2b10c->unknown_04a << 1;
    }
}

void title_1bab0(void)
{
    int value;

    if (g_2b100 == 0) {
        value = 6;
        g_2b104 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b104->unknown_034 = 0x57;
        g_2b104->unknown_023 = value;
        g_2b104->unknown_03e = 0x14;
        g_2b104->unknown_04a = 0x80;
        g_2b058[0] = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b058[0]->unknown_034 = 0x57;
        g_2b058[0]->unknown_023 = value;
        g_2b058[0]->unknown_03e = 0x1e;
        g_2b058[0]->unknown_04a = 0xff;
        g_2b058[0]->unknown_054 |= value;
        g_2b058[0]->unknown_000 = 0x20000;
        g_2b058[0]->unknown_004 = 0x20000;
        g_2b108 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b108->unknown_023 = value;
        g_2b108->unknown_03e = 0x14;
        g_2b108->unknown_04a = 0x80;
        g_2b058[1] = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b058[1]->unknown_023 = value;
        g_2b058[1]->unknown_03e = 0x1e;
        g_2b058[1]->unknown_04a = 0xff;
        g_2b058[1]->unknown_054 |= value;
        g_2b058[1]->unknown_000 = 0x20000;
        g_2b058[1]->unknown_004 = 0x20000;
        g_2b108->unknown_034 = 0x59;
        g_2b058[1]->unknown_034 = 0x59;
        g_2b100 = 1;
    }
    g_2b104->unknown_04a = (unsigned short)g_2afe4;
    g_2b058[0]->unknown_04a = (unsigned short)(g_2afe4 * 2);
    g_2b108->unknown_04a = (unsigned short)g_2afe4;
    g_2b058[1]->unknown_04a = (unsigned short)(g_2afe4 * 2);
}

void title_1bc60(void)
{
    TitleObject **p;

    if (g_2b308 == 8) {
        g_2b178++;
    }
    if (g_2b178 > 0 && g_2afe0 == 2) {
        for (p = g_2b118; (int)p < (int)(g_2b118 + 7); p++) {
            (*p)->unknown_054 |= 0x80000000;
        }
        g_2b014->unknown_054 |= 0x80000000;
        g_2afe0 = 1;
        g_2adc4 = 1;
    }
    if (g_2b178 > 0x78 && g_2acf8 == 0) {
        g_2acf8 = 1;
    }
}

void title_1bcf0(void)
{
    if (++g_2b178 != 0 && g_2aff8[0] == 1) {
        if (g_2b0ec == 0) {
            title_054f0(0x318, 0);
        }
        g_2aff8[0] = 2;
    }
    if (g_2b178 > 0xa && g_2aff8[1] == 1) {
        if (g_2b0ec == 0) {
            title_054f0(0x318, 0);
        }
        g_2aff8[1] = 2;
    }
    if (g_2b178 > 0x14 && g_2aff8[2] == 1) {
        if (g_2b0ec == 0) {
            title_054f0(0x318, 0);
        }
        g_2aff8[2] = 2;
    }
    if (g_2b178 > 0x1e && g_2aff8[3] == 1) {
        if (g_2b0ec == 0) {
            title_054f0(0x318, 0);
        }
        g_2aff8[3] = 2;
    }
}

void title_1bdc0(void)
{
    switch (g_2afcc) {
    case 0:
        g_2b30c = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2b30c->unknown_034 = 2;
        g_2adc0 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2adc0->unknown_034 = 2;
        g_2adc0->unknown_023 = 6;
        g_2b30c->unknown_023 = 6;
        g_2b30c->unknown_03e = 0x14;
        g_2adc0->unknown_03e = 0x1e;
        g_2adc0->unknown_004 = 0x20000;
        g_2adc0->unknown_000 = 0x20000;
        g_2adc0->unknown_054 |= 6;
        g_2adc0->unknown_04a = 0;
        g_2b30c->unknown_04a = 0;
        g_2afcc = 1;
        break;
    case 1:
        g_2b30c->unknown_04a = (unsigned short)g_2afe4;
        g_2adc0->unknown_04a = (unsigned short)(g_2afe4 + g_2afe4);
        break;
    }
}

void title_1beb0(void)
{
    struct title_pos pos;

    switch (g_2af68) {
    case 0:
        g_2afd0 = title_17ad0(0, 0, 0, 0x2012, 0);
        g_2afd0->unknown_034 = 0x335;
        g_2adc0->unknown_023 = 6;
        g_2afd0->unknown_023 = 6;
        g_2afd0->unknown_03e = 5;
        g_2aff4 = 0;
        g_2af68 = 1;
        g_2afd0->unknown_000 = 0xff380000;
        g_2afd0->unknown_004 = 0xffe00000;
        break;
    case 1:
        break;
    case 2:
        g_2afd0->unknown_034 = g_26618[g_2aff4];
        g_2aff4++;
        if (g_26618[g_2aff4] == -1) {
            g_2aff4 = 0;
        }
        title_18600(g_2afd0, &pos);
        /* TITLE+0x1bf97/+0x1bfa4/+0x1bfc3 is frame(1)/Y/X; preserve the consuming frame draw and native order. */
        #if HERC_VC5
        title_19a40(0x23f, 0x2012,
                    ((random_limit(0x10) + pos.x - 8) << 16) + g_2afd0->unknown_000,
                    ((random_limit(0x10) + pos.y - 8) << 16) + g_2afd0->unknown_004,
                    0, random_limit(1), g_2afe4);
        #else
        {
            int palette;
            unsigned int frame;
            unsigned int dy;
            unsigned int dx;
            int y;
            int x;

            palette = g_2afe4;
            frame = random_limit(1);
            dy = random_limit(0x10);
            y = ((dy + pos.y - 8) << 16) + g_2afd0->unknown_004;
            dx = random_limit(0x10);
            x = ((dx + pos.x - 8) << 16) + g_2afd0->unknown_000;
            title_19a40(0x23f, 0x2012, x, y, 0, frame, palette);
        }
        #endif
        g_2afd0->unknown_000 += 0x30000;
        if (g_2afd0->unknown_000 > -0x800000) {
            g_2af68 = 3;
            g_2aff4 = 0;
        }
        break;
    case 3:
        title_18600(g_2afd0, &pos);
        /* TITLE+0x1c051/+0x1c05e/+0x1c080 is frame(1)/Y/X; preserve the consuming frame draw and native order. */
        #if HERC_VC5
        title_19a40(0x23f, 0x2012,
                    ((random_limit(0x10) + pos.x - 8) << 16) + g_2afd0->unknown_000,
                    ((random_limit(0x10) + pos.y - 8) << 16) + g_2afd0->unknown_004,
                    0, random_limit(1), g_2afe4);
        #else
        {
            int palette;
            unsigned int frame;
            unsigned int dy;
            unsigned int dx;
            int y;
            int x;

            palette = g_2afe4;
            frame = random_limit(1);
            dy = random_limit(0x10);
            y = ((dy + pos.y - 8) << 16) + g_2afd0->unknown_004;
            dx = random_limit(0x10);
            x = ((dx + pos.x - 8) << 16) + g_2afd0->unknown_000;
            title_19a40(0x23f, 0x2012, x, y, 0, frame, palette);
        }
        #endif
        g_2afd0->unknown_034 = g_26630[g_2aff4];
        g_2afd0->unknown_03e = g_26630[g_2aff4 + 1];
        g_2aff4 += 2;
        if (g_26630[g_2aff4] == -1) {
            g_2aff4 = 0;
        }
        g_2afd0->unknown_000 += 0x30000;
        if (g_2afd0->unknown_000 > 0x400000 && g_2afd0->unknown_034 == 0x335) {
            g_2af68 = 4;
            g_2aff4 = 0;
        }
        break;
    case 4:
        if (g_2afd0->unknown_000 < 0xc80000) {
            g_2afd0->unknown_034 = g_26618[g_2aff4];
            g_2aff4++;
            if (g_26618[g_2aff4] == -1) {
                g_2aff4 = 0;
            }
            title_18600(g_2afd0, &pos);
            /* TITLE+0x1c1ad/+0x1c1ba/+0x1c1dc is frame(1)/Y/X; preserve the consuming frame draw and native order. */
            #if HERC_VC5
            title_19a40(0x23f, 0x2012,
                        ((random_limit(0x10) + pos.x - 8) << 16) + g_2afd0->unknown_000,
                        ((random_limit(0x10) + pos.y - 8) << 16) + g_2afd0->unknown_004,
                        0, random_limit(1), g_2afe4);
            #else
            {
                int palette;
                unsigned int frame;
                unsigned int dy;
                unsigned int dx;
                int y;
                int x;

                palette = g_2afe4;
                frame = random_limit(1);
                dy = random_limit(0x10);
                y = ((dy + pos.y - 8) << 16) + g_2afd0->unknown_004;
                dx = random_limit(0x10);
                x = ((dx + pos.x - 8) << 16) + g_2afd0->unknown_000;
                title_19a40(0x23f, 0x2012, x, y, 0, frame, palette);
            }
            #endif
            g_2afd0->unknown_000 += 0x30000;
        }
        break;
    }
    g_2afd0->unknown_04a = (unsigned short)g_2afe4;
}

void title_1c240(void)
{
    TitleObject **p;
    int off;

    if (g_2afd0 != 0) {
        release_actor(g_2afd0);
        g_2afd0 = 0;
    }
    if (g_2b134 != 0) {
        release_actor(g_2b134);
        g_2b134 = 0;
    }
    if (g_2b300 != 0) {
        release_actor(g_2b300);
        g_2b300 = 0;
    }
    if (g_29e08 != 0) {
        release_actor(g_29e08);
        g_29e08 = 0;
    }
    if (g_2b238 != 0) {
        release_actor(g_2b238);
        g_2b238 = 0;
    }
    if (g_2b31c != 0) {
        release_actor(g_2b31c);
        g_2b31c = 0;
    }
    if (g_2b060 != 0) {
        release_actor(g_2b060);
        g_2b060 = 0;
    }
    if (g_2afc8 != 0) {
        release_actor(g_2afc8);
        g_2afc8 = 0;
    }
    if (g_2b110 != 0) {
        release_actor(g_2b110);
        g_2b110 = 0;
    }
    if (g_2b30c != 0) {
        release_actor(g_2b30c);
        g_2b30c = 0;
    }
    if (g_2adc0 != 0) {
        release_actor(g_2adc0);
        g_2adc0 = 0;
    }
    for (off = 0; off < 0x50; off += 4) {
        if (*(int *)((char *)g_2b1e8 + off) != -1 && *(void **)((char *)g_2af70 + off) != 0) {
            release_actor(*(void **)((char *)g_2af70 + off));
            *(void **)((char *)g_2af70 + off) = 0;
        }
    }
    for (p = g_2b118; (int)p < (int)(g_2b118 + 7); p++) {
        if (*p != 0) {
            release_actor(*p);
            *p = 0;
        }
    }
    for (p = g_2b330; (int)p < (int)(g_2b330 + 8); p++) {
        if (*p != 0) {
            release_actor(*p);
            *p = 0;
        }
    }
    if (g_2b014 != 0) {
        release_actor(g_2b014);
        g_2b014 = 0;
    }
    if (g_2b0e8 != 0) {
        release_actor(g_2b0e8);
        g_2b0e8 = 0;
    }
    if (g_2b10c != 0) {
        release_actor(g_2b10c);
        g_2b10c = 0;
    }
    if (g_2b304 != 0) {
        release_actor(g_2b304);
        g_2b304 = 0;
    }
}

void title_1c430(void)
{
    if (g_2b104) {
        release_actor(g_2b104);
        g_2b104 = 0;
    }
    if (g_2b058[0]) {
        release_actor(g_2b058[0]);
        g_2b058[0] = 0;
    }
    if (g_2b108) {
        release_actor(g_2b108);
        g_2b108 = 0;
    }
    if (g_2b058[1]) {
        release_actor(g_2b058[1]);
        g_2b058[1] = 0;
    }
    if (g_2b1d8[0]) {
        release_actor(g_2b1d8[0]);
        g_2b1d8[0] = 0;
    }
    if (g_2b1d8[1]) {
        release_actor(g_2b1d8[1]);
        g_2b1d8[1] = 0;
    }
    if (g_2b1d8[2]) {
        release_actor(g_2b1d8[2]);
        g_2b1d8[2] = 0;
    }
    if (g_2b1d8[3]) {
        release_actor(g_2b1d8[3]);
        g_2b1d8[3] = 0;
    }
    title_19820();
}

extern int g_25a30[];
extern char g_29128[];
extern char *g_sequence_files[];
void title_016e0(const char *format, ...);
void title_01dd0();
void title_01de0(int a, int b, int c, int d, int e);
void title_028c0(int a0, int a1, int a2, int a3, int a4, int a5, int a6, int a7, int a8, int a9, int a10);
void title_04b70(int c, int d);
void title_04ea0(int a);
void title_05db0();
void title_05e90();
void title_05f10(void *target);
void title_0c330();
void title_0c3c0(void);
void title_0c3f0();
int title_0c450();
void title_0c4e0(void);
void title_0c4f0(int a);
void title_0c560(int a, int b);
void title_0c5a0(void);
void title_0c5d0(int a);
void title_0c6d0(int a);
void title_0c8b0();
void title_0c920(int a);
void title_0c930(int a);
void title_0c970(int a, int b);
void title_0c990(int a, int b);
void title_0c9b0(int a);
void title_0c9c0(int a, int b);
void title_102f0(TitleProc *self);
void title_164b0(TitleProc *self);
void title_1c240(void);
void title_1c430(void);
void title_1d770(void);
void title_1d790(int a);

#define TS ((TitleTallyContext *)g_engine_interface.context_004)

#line 1562
void title_1c500(TitleProc *self)
{
    int local;
    int x = ((ScreenContext *)g_engine_interface.context_004)->cursor_5c;
    unsigned long buttons = (unsigned short)((ScreenContext *)g_engine_interface.context_004)->cursor_5e;
    int k;

    switch (self->state_04) {
    case 1:
        switch (g_2b1d0) {
        case 0:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (g_2afe4 < 0x80) {
                g_2afe4 += 8;
            } else {
                g_2b1d0 = 1;
            }
            break;
        case 1:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            break;
        case 2:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (!(buttons & 0x4000)) {
                g_2b1d0 = 3;
            }
            break;
        case 3:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (buttons & 0x4000) {
                title_054f0(0x302, 0);
                g_2afe8 = 0x80;
                title_0c4f0(1);
                g_2b1d0 = 4;
            }
            break;
        case 4:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (g_2afe4 > 0) {
                g_2afe4 -= 8;
            } else {
                g_2b1d0 = 0;
                g_2b178 = 0;
                g_2afe4 = 0;
                title_1c240();
                g_2b100 = 0;
                if (TS->unknown_11 != 0xf) {
                    self->state_04 = 0xfffe;
                    self->delay_08 = 1;
                    return;
                }
                self->state_04 = 2;
                self->delay_08 = 2;
                return;
            }
            break;
        case 5:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (g_2afe4 > 0) {
                g_2afe4 -= 8;
            } else {
                g_2b1d0 = 0;
                g_2b178 = 0;
                g_2afe4 = 0;
                g_2b100 = 0;
                self->state_04 = 2;
                self->delay_08 = 2;
                return;
            }
            break;
        }
        if (g_2afe8 > 0) {
            title_028c0(0, 0, 0x140, 0x100, 0xff, 0xff, 0xff, g_2afe8, 1, 0, 0x4fe);
            g_2afe8 -= 8;
        } else {
            g_2afe8 = 0;
        }
        title_1bc60();
        title_1b710();
        title_19870(0x23f);
        title_1a630();
        title_1a3a0();
        title_19b40();
        title_1bdc0();
        title_1beb0();
        title_1a180();
        title_1a7c0();
        title_19c90();
        title_19fa0();
        title_1b150();
        title_1b900();
        if (g_2b1d0 == 1 && (buttons & 0x4000)) {
            g_2b1d0 = 4;
            title_054f0(0x302, 0);
            g_2afe8 = 0x80;
        }
        self->state_04 = 1;
        self->delay_08 = 1;
        return;
    case 2:
        title_0c9c0(0x4000, 8);
        switch (TS->unknown_00) {
        case 1:
            title_0c970(2, TS->unknown_0e);
            break;
        case 2:
            title_0c970(3, TS->unknown_0e);
            break;
        case 3:
            title_0c970(5, TS->unknown_0e);
            break;
        case 5:
            title_0c970(6, TS->unknown_0e);
            break;
        case 6:
            title_0c970(7, TS->unknown_0e);
            break;
        case 7:
            title_0c970(8, TS->unknown_0e);
            break;
        case 8:
            title_0c970(9, TS->unknown_0e);
            break;
        case 9:
            title_0c970(10, TS->unknown_0e);
            break;
        case 10:
            title_0c970(11, TS->unknown_0e);
            break;
        case 11:
            title_0c970(11, TS->unknown_0e);
            break;
        }
        switch (g_2b1d0) {
        case 0:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (g_2afe4 < 0x80) {
                g_2afe4 += 8;
            } else {
                g_2b1d0 = 1;
            }
            break;
        case 1:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            break;
        case 2:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (!(buttons & 0x4000)) {
                g_2b1d0 = 3;
            }
            break;
        case 3:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (buttons & 0x4000) {
                title_054f0(0x302, 0);
                g_2afe8 = 0x80;
                title_0c4f0(1);
                g_2b1d0 = 4;
            }
            break;
        case 4:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (g_2afe4 > 0) {
                g_2afe4 -= 8;
            } else {
                g_2b1d0 = 0;
                g_2afe4 = 0;
                title_1c430();
                self->state_04 = 0xfffe;
                self->delay_08 = 2;
                return;
            }
            break;
        case 5:
            title_01de0(0x140, 0, g_2afe4, 0, 0);
            if (g_2afe4 > 0) {
                g_2afe4 -= 8;
            } else {
                g_2b1d0 = 0;
                g_2afe4 = 0;
                title_1c430();
                self->state_04 = 3;
                self->delay_08 = 2;
                return;
            }
            break;
        }
        if (g_2afe8 > 0) {
            title_028c0(0, 0, 0x140, 0x100, 0xff, 0xff, 0xff, g_2afe8, 1, 0, 0x4fe);
            g_2afe8 -= 8;
        } else {
            g_2afe8 = 0;
        }
        title_1bcf0();
        title_19870(0x23f);
        title_1ac90();
        title_1bab0();
        g_2b108->unknown_034 = 0x59;
        g_2b058[1]->unknown_034 = 0x59;
        if ((g_2b1d0 == 1 || g_2b1d0 == 2 || g_2b1d0 == 3) && (buttons & 8)) {
            g_2b0ec = 0;
            for (k = 0; k < 4; k++) {
                g_2aff8[k] = 6;
            }
            switch (TS->unknown_00) {
            case 1:
                title_0c9b0(((2 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            case 2:
                title_0c9b0(((3 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            case 3:
                title_0c9b0(((5 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            case 5:
                title_0c9b0(((6 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            case 6:
                title_0c9b0(((7 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            case 7:
                title_0c9b0(((8 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            case 8:
                title_0c9b0(((9 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            case 9:
                title_0c9b0(((10 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            case 10:
                title_0c9b0(((11 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            case 11:
                title_0c9b0(((11 << 8 | TS->unknown_0e) << 8) | TS->unknown_0c);
                break;
            }
            g_2b1d0 = 4;
            title_054f0(0x302, 0);
        }
        if (g_2b1d0 == 1 && (buttons & 0x4000)) {
            for (k = 0; k < 4; k++) {
                g_2aff8[k] = 6;
            }
            g_2b1d0 = 4;
            title_054f0(0x302, 0);
            g_2afe8 = 0x80;
        }
        self->state_04 = 2;
        self->delay_08 = 1;
        return;
    case 3:
        title_05db0(title_102f0, 0, 1, 0);
        self->state_04 = 4;
        self->delay_08 = 0;
        return;
    case 4:
        g_2b36c = 1;
        title_0c4e0();
        title_0c5a0();
        self->state_04 = 0xffff;
        self->delay_08 = 1;
        return;
    case 0xfffe:
        title_0c930(0x435);
        title_0c930(0x431);
        title_0c930(0x432);
        title_0c930(0x433);
        title_0c930(0x434);
        title_0c930(0x447);
        title_0c930(0x442);
        title_0c930(0x43d);
        title_0c930(0x3fe);
        title_0c930(0x402);
        title_0c930(0x404);
        title_0c930(0x40a);
        title_0c930(0x409);
        title_0c930(0x403);
        title_0c930(0x407);
        title_0c9c0(0, 0);
        title_0c4e0();
        title_0c5a0();
        title_04ea0(0xc);
        title_05e90(title_164b0, 0);
        title_05f10(self);
        return;
    case 0xffff:
        title_0c920(0x435);
        title_0c920(0x431);
        title_0c920(0x432);
        title_0c920(0x433);
        title_0c920(0x434);
        title_0c920(0x447);
        title_0c920(0x442);
        title_0c920(0x43d);
        title_0c920(0x3fe);
        title_0c920(0x402);
        title_0c920(0x404);
        title_0c920(0x40a);
        title_0c920(0x409);
        title_0c920(0x403);
        title_0c920(0x407);
        title_0c990(-6, 0);
        title_0c9c0(0x4000, 0x4000);
        title_1d770();
        local = 0;
        if (title_0c450(&local, 0x15000, 0) == 0) {
            title_016e0("\n Error Unable to malloc memory for tally screen ");
            title_05e90(title_164b0, 0);
            title_05f10(self);
        }
        title_0c3f0(g_29128, g_sequence_files[33], local, 0x14312);
        title_01dd0(local);
        title_0c8b0(local + 0x312, 2, 0, 0x140, 0, 0xa0, 0x100);
        title_0c6d0(0);
        title_0c330(local);
        title_04b70(0xc, 0);
        g_2af68 = 0;
        g_2b178 = 0;
        if (TS->unknown_30 & 0x800000) {
            TS->unknown_11 = 0xf;
        }
        if (TS->unknown_11 == 0xf) {
            k = TS->unknown_0e * 12;
            g_2b0f0[0] = g_25a30[(k + TS->unknown_00) * 6 + 0];
            g_2b0f0[1] = g_25a30[(k + TS->unknown_00) * 6 + 1];
            g_2b0f0[2] = g_25a30[(k + TS->unknown_00) * 6 + 2];
            g_2b0f0[3] = g_25a30[(k + TS->unknown_00) * 6 + 3];
        } else {
            g_2b0f0[0] = 4;
            g_2b0f0[1] = 4;
            g_2b0f0[2] = 4;
            g_2b0f0[3] = 4;
        }
        g_2afc0 = 0;
        g_2b1d4 = 0;
        g_2b088 = 0xf;
        title_0c560(0, 4);
        title_197f0();
        for (k = 0; k < 8; k++) {
            g_2b330[k] = 0;
            if (TS->unknown_00 == 6 || TS->unknown_00 == 7) {
                g_2ae88[k] = 0xc;
            } else if (TS->unknown_00 == 11) {
                g_2ae88[k] = 0xc;
            } else {
                g_2ae88[k] = 0;
            }
        }
        g_2afcc = 0;
        g_2acf8 = 0;
        g_2b324 = 0;
        g_2acfc = 0;
        g_2b310 = 0;
        g_2afdc = 0;
        g_2b318 = 0;
        g_2afd8 = 0;
        g_2b314 = 0;
        g_2afe0 = 0;
        g_2adc4 = 0;
        g_2cc64 = 0;
        g_2afc4 = 0;
        g_2afec = 0;
        g_2aff8[0] = 0;
        g_2aff8[1] = 0;
        g_2aff8[2] = 0;
        g_2aff8[3] = 0;
        g_2b090 = 0;
        g_2b010 = 0;
        g_2afd4 = 0x3e80000;
        g_2b320 = 0x3e80000;
        g_2afe4 = 0;
        g_2afe8 = 0;
        g_2b1d0 = 0;
        g_2b0ec = 0;
        switch (TS->unknown_0e) {
        case 0:
            g_2b328 = 0x28;
            break;
        case 1:
            g_2b328 = 0x3c;
            break;
        case 2:
            g_2b328 = 0x50;
            break;
        }
        if (TS->unknown_1c == 0xff) {
            TS->unknown_10++;
        }
        switch (TS->unknown_00) {
        case 2:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        case 3:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        case 5:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        case 4:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        case 6:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        case 7:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        case 8:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        case 9:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        case 10:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        case 11:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        default:
            g_2aff0 = ((TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16)) / 2 + 50;
            break;
        }
        g_2aff0 -= TS->unknown_0d * 25;
        if (g_2aff0 < 0) {
            g_2aff0 = 0;
        }
        if (g_2aff0 > 100) {
            g_2aff0 = 100;
        }
        g_2b318 = (TS->unknown_1a + TS->unknown_16) == 0 ? 0 : (TS->unknown_18 + TS->unknown_14) * 100 / (TS->unknown_1a + TS->unknown_16);
        if (g_2b318 < 0) {
            g_2b318 = 0;
        }
        if (g_2b318 > 100) {
            g_2b318 = 100;
        }
        g_2b08c = 0;
        title_0c5d0(4);
        title_0c3c0();
        if (g_2b36c == 0) {
            if (g_2aff0 > g_2b328 && TS->unknown_0c < 9) {
                TS->unknown_0c++;
                g_2b08c = 1;
            }
        } else {
            g_2b1d0 = 5;
        }
        title_1d790(1);
        break;
    default:
        return;
    }
    self->state_04 = 1;
    self->delay_08 = 1;
}
