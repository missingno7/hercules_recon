/* TITLE.DLL 0x46b0..0x489f, ENG1 0x5660..0x58df, ENG3 0xa8b0..0xaa9f: the palette cache of the sprites. ENG3 has 0xa760 and 0xa870
   between the sprite object and these functions and ENG1 has 0x58e0 and 0x59f0 behind them, so they are an object of their own. */
#include "title_screen.h"
#include "title_gpu.h"

struct TitleTabEntry { unsigned short a_00; unsigned short b_02; };
extern struct TitleTabEntry g_sprite_clut_cache[32];
extern unsigned char g_title_palette_dirty;
extern int g_2df44;
extern TitleRect g_22100;
extern unsigned short g_22108[32];
extern unsigned char g_default_palette;
unsigned char title_04710(char *p, int b, int c, int d);
unsigned char title_046b0(unsigned short key, unsigned int f);
void title_047d0(int a, int v, int b);
struct TitleTabEntry *release_actor_token(TitleObject *c);
void title_0c890(void *p, int n);

/* f_46b0 */
unsigned char title_046b0(unsigned short key, unsigned int f)
{
    unsigned int flag = ((f & 0x80) | 2) >> 1;
    struct TitleTabEntry *p;
    int i;
    for (p = g_sprite_clut_cache, i = 0; i < 0x20; p++, i++) {
        if (p->b_02 == key) {
            p->a_00++;
            return (unsigned char)i;
        }
    }
    for (p = g_sprite_clut_cache, i = 0; i < 0x20; p++, i++) {
        if (p->a_00 == 0) {
            g_sprite_clut_cache[i].b_02 = key;
            g_sprite_clut_cache[i].a_00 = (unsigned short)flag;
            return (unsigned char)(i | 0x80);
        }
    }
    return (unsigned char)(i | 0xff);
}

unsigned char title_04710(char *p, int b, int c, int d)
{
    unsigned int v = title_046b0(b, d);
    if ((v & 0x80) == 0x80) {
        v &= 0x7f;
        title_047d0((int)p, v, c);
    }
    return v;
}

/* f_4760 */
void title_04760(void)
{
    struct TitleTabEntry *p = g_sprite_clut_cache;
    int i = 0x20;
    do {
        p->b_02 = 0xffff;
        p->a_00 = 0;
        p++;
    } while (--i != 0);
    g_default_palette = title_04710((char *)g_22108, 0x7641, 0x20, 5);
}

/* f_47a0 (integrator) */
struct TitleTabEntry *release_actor_token(TitleObject *c)
{
    struct TitleTabEntry *entry;
    if (c->unknown_01e != 0xff) {
        entry = &g_sprite_clut_cache[c->unknown_01e];
        entry->a_00--;
        c->unknown_01e = 0xff;
        c->unknown_01d = 0xff;
        return entry;
    }
}

/* f_47d0 */
void title_047d0(unsigned short *src, int row, int n)
{
    unsigned short *dst;
    int i;
    dst = (unsigned short *)(g_2df44 + (row << 9));
    if (n != 0x100) {
        *dst++ = 0;
        for (i = 1; i < n; i++)
            *dst++ = src[i] | 0x8000;
    } else {
        for (i = 0x100; i != 0; i--)
            *dst++ = *src++;
    }
    if (n != 0x100 && n < 0x100) {
        i = 0x100 - n;
        do {
            *dst = dst[-n];
            dst++;
        } while (--i != 0);
    }
    g_title_palette_dirty = 1;
}

/* f_4870 */
void title_04870(void)
{
    if (g_title_palette_dirty) {
        title_0c890(&g_22100, g_2df44);
        g_title_palette_dirty = 0;
    }
}

/* Initialized data (TITLE.DLL .data 0x22100..0x22147). */
/* VRAM rectangle of the palette upload (0x4870). */
TitleRect g_22100 = {0x300, 0xe0, 0x100, 0x20};
/* 32-entry palette uploaded through 0x4710 (0x4760). */
unsigned short g_22108[32] = {
    0x0000, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff,
    0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff,
    0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff,
    0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff,
};
