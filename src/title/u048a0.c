/* TITLE.DLL 0x48a0..0x50af, ENG1 0x3270..0x390f, ENG3 0x8340..0x8c9f: the resources of a level (files, images, metadata). In both
   engines this object stands in front of the sprite object, in TITLE behind it. Its initialized data start at 0x22148.
   Measured VC5 compiler steering: these four headers are the smallest set found that keeps 0x48a0, 0x4dd0 and 0x4fe0.
   The original include list is unknown. */
#include <stdio.h>
#include <io.h>
#include <wchar.h>
#include <d3d.h>
#include "title_engine.h"
#include "title_screen.h"
#include "title_slots.h"
#include "title_sprite_view.h"

unsigned short title_03da0(unsigned char *q, int n, int m);
/* Shared renderer counter; engine startup and sprite_cells_09da0 use it too. */
extern int g_29d94;
extern int g_29d90;
void title_0c6d0(int a);
void title_041d0(void);
int title_04b70(int idx, int flag);
void title_04f00(int i);

/* 0x48a0: reset the title animation state and rebuild every loaded slot's frame index.
   For each loaded slot (state 3) the count+1 index words are cleared; then each entry i whose
   descriptor word (in the descriptor array that follows the index, d = table + (count + 2) * 4)
   has bit 0x40 and a nonzero part count gets index flag 0x40 and the result of 0x3da0 over its
   part list, after the slot's 8-byte header entry (d + d[0].w * 4 + 4) is copied to *g_2bb50. */
int title_0c310(int a);
void title_04f40(const unsigned char *a, const unsigned char *b);
void title_04a10(const unsigned char *a, const unsigned char *b);
void title_04fe0(void);
void title_0c6f0(void);
void title_0c700(void);

void title_048a0(const unsigned char *a, const unsigned char *b)
{
    int j;
    unsigned short *p;
    long *d;
    long *src;
    unsigned char *s;
    unsigned char *q;
    unsigned short *e;
    unsigned char n;
    int i;

    g_29d94 = 0;
    g_29d90 = 0;
    title_04f40(a, b);
    title_0c310(0);
    title_04fe0();
    title_04a10(a, b);
    if (g_sprite_view.shape_count_22)
        g_actor_resources[0].state_10 = 3;
    for (j = 1; j < 18; j++) {
        p = (unsigned short *)g_actor_resources[j].table_0c;
        if (p != 0 && g_actor_resources[j].state_10 == 3) {
            for (i = 0; i <= g_actor_resources[j].count_04; i++) {
                p[0] = 0;
                p[1] = 0;
                p += 2;
            }
            for (i = 1; i <= g_actor_resources[j].count_04; i++) {
                d = (long *)g_actor_resources[j].table_0c + g_actor_resources[j].count_04 + 2;
                if (d[i] & 0x40) {
                    s = (unsigned char *)d + (d[i] >> 8);
                    n = *s++;
                    if (n != 0) {
                        e = (unsigned short *)g_actor_resources[j].table_0c + i * 2;
                        e[0] = 0x40;
                        q = s + (signed char)*s * 6 + 5;
                        src = d + *(unsigned short *)d + 1;
                        ((long *)g_engine_interface.data_010)[0] = src[0];
                        ((long *)g_engine_interface.data_010)[1] = src[1];
                        e[1] = title_03da0(q + 2, n, 0x40);
                    }
                }
            }
        }
    }
    title_0c6f0();
    title_041d0();
    title_0c6d0(0);
    title_0c700();
}

/* 0x4a10, moved from calibration/title_control.c */
void title_04a40(const unsigned char *s, int x);

void title_04a10(const unsigned char *first, const unsigned char *second)
{
    int index;
    for (index = 0; index < 18; ++index) {
        title_04a40(first, index);
        title_04a40(second, index);
    }
}

/* f_4a40 */
void title_04a40(const unsigned char *s, int x)
{
    unsigned int c;
    if (s == 0)
        return;
    c = *s++;
    if (c == 0xff)
        return;
    do {
        if (c == (unsigned int)x && g_actor_resources[c].table_0c == 0) {
            title_04b70(c, 0);
            g_actor_resources[c].state_12 = 2;
        }
        c = *s++;
    } while (c != 0xff);
}

/* 0x4aa0 96 */
/* 0x4aa0: start the asynchronous load of the next requested slot (state 1) after the last one. */
/* The three slot cells follow the decoder counters at 29d98..29da3.
   VC5 emits explicit zeros in definition order. */
static unsigned long g_29d98 = 0;
static unsigned long g_29d9c = 0;
static int g_29da0 = 0;

void title_04aa0(void)
{
    int n;

    if (g_engine_interface.context_004->mode_09c != 0 || g_engine_interface.context_004->blocked_0df != 0)
        return;
    for (n = 1; n < 18; n++) {
        g_29da0++;
        if (g_29da0 >= 18)
            g_29da0 = 1;
        if (g_actor_resources[g_29da0].state_10 == 1) {
            title_04b70(g_29da0, 1);
            return;
        }
    }
}

/* f_4b00 */
void title_04b00(void)
{
    int i;
    for (i = 1; i < 18; i++) {
        int s = g_actor_resources[i].state_10;
        if (s == 4)
            title_04f00(i);
        if (s == 7) {
            title_04f00(i);
            g_actor_resources[i].state_10 = 6;
        }
    }
}

/* f_4b50 */
void title_04b50(int idx)
{
    if (g_actor_resources[idx].state_10 == 0)
        g_actor_resources[idx].state_10 = 1;
}


/* f_4b70 */
extern TitleRecord *g_title_frame_loading_slot;
/* Slot of the database being loaded asynchronously (-1: none; 0x4b70, 0x4e40, 0x4e60). */
int g_22148 = -1;
int title_016e0(const char *fmt, ...);
int title_0c350(char *path, const char *archive);
int title_0c450(unsigned char **slot, unsigned long size, int align);
void title_1d770(int a);
int title_0c2a0(char *path, const char *archive, int a, unsigned char *dst, void *pos);
int title_0c3f0(char *path, const char *archive, unsigned char *dst, void *pos);
void title_04e40(void);
void title_04e60(void);
void title_04ea0(int idx);

int title_04b70(int idx, int flag)
{
    unsigned long size;
    unsigned long end;
    unsigned short *p;
    void *pos;
    int i;

    if (idx >= 18) {
        title_016e0("Illegal Dbase %d \n", idx);
        return 1;
    }
    if (g_engine_interface.context_004->mode_09c == 1) {
        return 0;
    }
    if (g_engine_interface.context_004->blocked_0df != 0) {
        return 0;
    }
    if (g_actor_resources[idx].state_10 == 3) {
        return 0;
    }
    g_title_frame_loading_slot = &g_actor_resources[idx];
    size = g_title_frame_loading_slot->count_04 * 4 + 4;
    pos = g_title_frame_loading_slot->unknown_08;
    if (pos == 0) {
        pos = (void *)title_0c350(g_title_frame_loading_slot->path_00, "\\ANIMPSX.BIN");
        g_title_frame_loading_slot->unknown_08 = pos;
    }
    end = (unsigned long)pos + size;
    p = (unsigned short *)title_0c450(&g_actor_resources[idx].table_0c, (end & ~0x7ff) + 0x1000, 0x20);
    if (p == 0) {
        title_1d770(0);
        p = (unsigned short *)title_0c450(&g_actor_resources[idx].table_0c, (end & ~0x7ff) + 0x1000, 0x20);
    }
    if (p != 0) {
        for (i = 0; i < g_title_frame_loading_slot->count_04 + 1; i++) {
            p[i * 2] = 0;
            p[i * 2 + 1] = 0;
        }
        g_actor_resources[idx].state_10 = 2;
        g_29d98 = end;
        g_22148 = idx;
        g_actor_resources[idx].state_12 = 1;
        g_29d9c = g_engine_interface.context_004->tick_038;
        if (flag != 0) {
            g_engine_interface.context_004->load_complete = title_04e40;
            g_engine_interface.context_004->load_failed = title_04e60;
            title_0c2a0(g_title_frame_loading_slot->path_00, "\\ANIMPSX.BIN", 0, g_title_frame_loading_slot->table_0c + size, pos);
            return -1;
        }
        if (title_0c3f0(g_title_frame_loading_slot->path_00, "\\ANIMPSX.BIN", g_title_frame_loading_slot->table_0c + size, pos) != 0) {
            title_04e40();
            return 0;
        }
        title_04ea0(idx);
        return 0;
    }
    if (flag == 0) {
        g_actor_resources[idx].state_10 = 0;
    }
    return 1;
}

typedef struct TitleRec64 {
    unsigned long unknown_00;
    unsigned long unknown_04;
    short id_08;
    short unknown_0a;
    short word_0c;
    short unknown_0e;
    long unknown_10;
    long unknown_14;
    long unknown_18;
    long unknown_1c;
    long unknown_20;
    long unknown_24;
    unsigned char unknown_28[0x30 - 0x28];
    TitleObject *owner_30;
    unsigned long flags_34;
    long unknown_38;
    unsigned long active_3c;
} TitleRec64;

extern TitleRec64 g_2cca0[24];

/* ---- f_4d80 ---- */

void title_04b50(int a);
int title_04dd0(int idx, int start);

int title_04d80(int idx, int arg2)
{
    unsigned int st = g_actor_resources[idx].state_10;

    if (st == 2) {
        return title_04dd0(idx, arg2);
    }
    if (st == 0) {
        title_04b50(idx);
        g_actor_resources[idx].state_12 = 3;
    }
    return 0;
}

int title_04dd0(int idx, int start)
{
    ResourceCallbackContext *ctx = g_engine_interface.context_004;
    int loaded = (ctx->total_sectors_0a0 - ctx->remaining_sectors_09e) << 11;
    int *p;
    int v;

    if (loaded < 0x1000)
        return 0;
    p = (int *)g_actor_resources[idx].table_0c + 2 + g_actor_resources[idx].count_04;
    for (;;) {
        if (start >= g_actor_resources[idx].count_04)
            return 0;
        v = p[++start] >> 8;
        if (v != 0)
            return loaded >= v;
    }
}


/* ---- f_4e40 ---- */

void title_04e40(void)
{
    int i = g_22148;
    if (g_actor_resources[i].state_10 == 2) {
        g_actor_resources[i].state_10 = 3;
    }
}
void title_04ea0(int a);
void title_04f00(int a);

void title_04e60(void)
{
    title_04ea0(g_22148);
    if (g_actor_resources[g_22148].state_10 == 4) {
        title_04f00(g_22148);
        title_04b50(g_22148);
    }
}

/* ---- f_4ea0 ---- */

void title_0c2d0(void);

void title_04ea0(int idx)
{
    switch (g_actor_resources[idx].state_10) {
    case 1:
        g_actor_resources[idx].state_10 = 4;
        break;
    case 2:
        g_engine_interface.context_004->load_complete = 0;
        g_engine_interface.context_004->load_failed = 0;
        title_0c2d0();
        g_actor_resources[idx].state_10 = 4;
        break;
    case 3:
        g_actor_resources[idx].state_10 = 4;
        break;
    }
}

/* ---- f_4f00 ---- */

int title_0c330(int a);

void title_04f00(int idx)
{
    if (g_actor_resources[idx].table_0c != 0) {
        title_0c330((int)g_actor_resources[idx].table_0c);
        g_actor_resources[idx].table_0c = 0;
    }
    g_actor_resources[idx].state_10 = 0;
    g_actor_resources[idx].state_12 = 0;
}

/* ---- f_4f40 ---- */

void title_04b00(void);

void title_04f40(const unsigned char *a, const unsigned char *b)
{
    int i;
    unsigned char c;
    const unsigned char *p;

    for (i = 0; i < 18; i++) {
        if (g_actor_resources[i].state_10 != 0) {
            if (a != 0) {
                c = *a;
                p = a + 1;
                while (c != 0xff) {
                    if (i == c) {
                        goto next;
                    }
                    c = *p;
                    p++;
                }
            }
            if (b != 0) {
                c = *b;
                p = b + 1;
                while (c != 0xff) {
                    if (i == c) {
                        goto next;
                    }
                    c = *p;
                    p++;
                }
            }
            title_04ea0(i);
        }
    next:
        ;
    }
    title_04b00();
}


typedef struct TitleCell {
    unsigned short mask_00;
    unsigned short w_02;
    unsigned short next_04[4];
} TitleCell;

extern TitleCell g_render_cells[256];

#define getTPage(tp, abr, x, y) \
    ((((tp) & 0x3) << 7) | (((abr) & 0x3) << 5) | (((y) & 0x100) >> 4) | (((x) & 0x3ff) >> 6) | (((y) & 0x200) << 2))

void title_04fe0(void)
{
    int i;
    int c;
    TitleCell *p;

    p = g_render_cells;
    for (i = 0; i < 256; i++) {
        p->mask_00 = 0;
        c = ((i / 64) & 2) + ((i / 8) & 1);
        p->w_02 = getTPage(1, 0, (c / 2) * 128 + 768, (c & 1) * 256);
        p++;
    }
    g_render_cells[0].mask_00 = 15;
    g_render_cells[16].mask_00 = 15;
    g_render_cells[4].mask_00 = 15;
    g_render_cells[1].mask_00 = 15;
}

/* ---- f_5080 ---- */

int title_05080(int id)
{
    int count = 0;
    int i;

    for (i = 0; i < 24; i++) {
        if (g_2cca0[i].active_3c != 0) {
            if (g_2cca0[i].id_08 == id) {
                count++;
            }
        }
    }
    return count;
}
