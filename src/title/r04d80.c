/* TITLE region 0x4d80..0x5c60 (sound-effect unit and its neighbours), ascending RVA. */
/* Measured compiler steering (owner ruling 2026-12-24): one period SDK geometry
 * context closes 0x4fe0 and preserves all equal rows, including 0x54f0. It is the
 * smallest passing set in the measured families, not evidence of original includes. */
#include <d3d.h>
#include "title_engine.h"
#include "title_slots.h"
#include "title_screen.h"

extern int g_22148;

/* .data 0x22170: 18 ascending shorts before this unit's literals; no PC code reference. Ownership from layout
   (an object's initialized globals precede its literals); owner ruling 2026-10-20, hypothesis. */
short g_22170[18] = {
    4323, 4515, 4768, 5072, 5093, 5114, 5135, 5156, 5177,
    5198, 5219, 5241, 5542, 5563, 5571, 5575, 5596, 5636,
};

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

/* Layout-chosen FX names. VC5 hash order places the eight private cells
   (including 0x54f0's pending effect) at the relative offsets of 29da8..29e07.
   The seven pan temporaries precede the 24 voices in the separate communal
   group at 2cc6c..2d29f. Both gaps before the arrays are natural alignment. */
TitleRec64 g_2cca0[24];

int g_fx_pan_delta;
int g_fx_left_gain;
int g_sound_pan_right;
int g_pan_depth;
int g_fx_depth_gain;
int g_effect_scaled_left;
int g_fx_right_level_squared;

static unsigned long s_restore_volume;
static unsigned long fx_was_muted;
static unsigned long s_fx_tick_parity;
static unsigned long g_29da8;
static unsigned long fx_sound_bank;
static unsigned long sample_index;
static long voice_index;

/* ---- f_4d80 ---- */

void title_04b50(int a);
int title_04dd0(int idx, int start);

int title_04d80(int idx, int arg2)
{
    unsigned int st = g_26110[idx].state_10;

    if (st == 2) {
        return title_04dd0(idx, arg2);
    }
    if (st == 0) {
        title_04b50(idx);
        g_26110[idx].state_12 = 3;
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
    p = (int *)g_26110[idx].table_0c + 2 + g_26110[idx].count_04;
    for (;;) {
        if (start >= g_26110[idx].count_04)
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
    if (g_26110[i].state_10 == 2) {
        g_26110[i].state_10 = 3;
    }
}

/* ---- f_4e60 ---- */

void title_04b50(int a);
void title_04ea0(int a);
void title_04f00(int a);

void title_04e60(void)
{
    title_04ea0(g_22148);
    if (g_26110[g_22148].state_10 == 4) {
        title_04f00(g_22148);
        title_04b50(g_22148);
    }
}

/* ---- f_4ea0 ---- */

void title_0c2d0(void);

void title_04ea0(int idx)
{
    switch (g_26110[idx].state_10) {
    case 1:
        g_26110[idx].state_10 = 4;
        break;
    case 2:
        g_engine_interface.context_004->load_complete = 0;
        g_engine_interface.context_004->load_failed = 0;
        title_0c2d0();
        g_26110[idx].state_10 = 4;
        break;
    case 3:
        g_26110[idx].state_10 = 4;
        break;
    }
}

/* ---- f_4f00 ---- */

int title_0c330(int a);

void title_04f00(int idx)
{
    if (g_26110[idx].table_0c != 0) {
        title_0c330((int)g_26110[idx].table_0c);
        g_26110[idx].table_0c = 0;
    }
    g_26110[idx].state_10 = 0;
    g_26110[idx].state_12 = 0;
}

/* ---- f_4f40 ---- */

void title_04b00(void);
void title_04ea0(int idx);

void title_04f40(const unsigned char *a, const unsigned char *b)
{
    int i;
    unsigned char c;
    const unsigned char *p;

    for (i = 0; i < 18; i++) {
        if (g_26110[i].state_10 != 0) {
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

/* ---- f_50b0 ---- */

int title_0c490(void);
int dispatch_engine_2ca60(unsigned char *playing);
int dispatch_engine_2ca70(int channel, unsigned long *info);
int dispatch_engine_2caa0(void);
int dispatch_engine_2cab0(short left, short right);
int dispatch_engine_2caf0(void);
int dispatch_engine_2cb00(int channel, short *left, short *right);
int dispatch_engine_2cbb0(int channel, short left, short right);

static __inline void title_fx_pan(TitleRec64 *rec)
{
    g_fx_pan_delta = rec->owner_30->unknown_00c - 160;
    if (g_fx_pan_delta > -20 && g_fx_pan_delta < 20) {
        g_sound_pan_right = g_fx_left_gain = 0;
    } else {
        if (g_fx_pan_delta > -20)
            g_fx_left_gain = g_fx_pan_delta * 2 - 40;
        else
            g_fx_left_gain = 0 - (g_fx_pan_delta + 20);
        if (g_fx_pan_delta > 20)
            g_sound_pan_right = g_fx_pan_delta - 20;
        else
            g_sound_pan_right = (0 - (g_fx_pan_delta + 20)) * 2;
    }
    if (g_fx_left_gain < -640)
        g_fx_left_gain = -640;
    else if (g_fx_left_gain > 640)
        g_fx_left_gain = 640;
    if (g_sound_pan_right < -640)
        g_sound_pan_right = -640;
    else if (g_sound_pan_right > 640)
        g_sound_pan_right = 640;
    g_fx_left_gain = 127 - g_fx_left_gain / 5;
    g_sound_pan_right = 127 - g_sound_pan_right / 5;
    if (g_fx_left_gain < 0)
        g_fx_left_gain = 0;
    if (g_fx_left_gain > 127)
        g_fx_left_gain = 127;
    if (g_sound_pan_right < 0)
        g_sound_pan_right = 0;
    if (g_sound_pan_right > 127)
        g_sound_pan_right = 127;
    g_pan_depth = rec->owner_30->unknown_010 * 2 - 320;
    if (rec->flags_34 & 0x1000)
        g_pan_depth <<= 1;
    if (rec->flags_34 & 0x2000)
        g_pan_depth >>= 1;
    g_fx_depth_gain = 0x800 - g_pan_depth;
    if (g_fx_depth_gain < 0)
        g_fx_depth_gain = 0;
    if (g_fx_depth_gain > 0x800)
        g_fx_depth_gain = 0x800;
    g_fx_left_gain = (g_fx_left_gain * g_fx_depth_gain) >> 11;
    g_sound_pan_right = (g_sound_pan_right * g_fx_depth_gain) >> 11;
    if (rec->flags_34 & 0x4000) {
        rec->unknown_10 = g_fx_left_gain;
        rec->unknown_14 = g_sound_pan_right;
    } else {
        rec->unknown_10 += (g_fx_left_gain - rec->unknown_10) >> 1;
        rec->unknown_14 += (g_sound_pan_right - rec->unknown_14) >> 1;
    }
    if (g_engine_interface.context_004->unknown_000[4]) {
        rec->unknown_10 = 0;
        rec->unknown_14 = 0;
    }
    g_effect_scaled_left = rec->unknown_38 * rec->unknown_10;
    g_fx_right_level_squared = rec->unknown_38 * rec->unknown_14;
    g_effect_scaled_left *= g_effect_scaled_left;
    g_fx_right_level_squared *= g_fx_right_level_squared;
    rec->unknown_18 = g_effect_scaled_left / 0x4000;
    rec->unknown_1c = g_fx_right_level_squared / 0x4000;
    rec->unknown_18 = rec->unknown_18 * 129 / 128;
    rec->unknown_1c = rec->unknown_1c * 129 / 128;
}

void title_050b0(void)
{
    short left;
    short right;
    unsigned long info;
    unsigned char playing[24];
    int i;
    unsigned int j;

    s_fx_tick_parity = (s_fx_tick_parity - 1) & 1;
    if (s_fx_tick_parity != 0) {
        title_0c490();
    }
    dispatch_engine_2caf0();
    dispatch_engine_2ca60(playing);
    for (i = 0; i < 24; i++) {
        if (playing[i] != 0) {
            dispatch_engine_2ca70(i, &info);
            g_2cca0[i].active_3c = 1;
            if (g_2cca0[i].owner_30 != 0) {
                if (g_2cca0[i].flags_34 & 0x800) {
                    if (g_2cca0[i].unknown_0a > 1) {
                        if (g_2cca0[i].owner_30->unknown_068 != 0) {
                            if (g_2cca0[i].owner_30->unknown_010 != 0) {
                                title_fx_pan(&g_2cca0[i]);
                                if (g_engine_interface.context_004->unknown_1b24 == 0) {
                                    dispatch_engine_2cbb0(i,
                                                (short)((g_2cca0[i].unknown_18 + g_2cca0[i].unknown_1c) * g_engine_interface.context_004->unknown_1b18 >> 8),
                                                (short)((g_2cca0[i].unknown_18 + g_2cca0[i].unknown_1c) * g_engine_interface.context_004->unknown_1b18 >> 8));
                                } else {
                                    dispatch_engine_2cbb0(i,
                                                (short)(g_2cca0[i].unknown_18 * g_engine_interface.context_004->unknown_1b18 >> 7),
                                                (short)(g_2cca0[i].unknown_1c * g_engine_interface.context_004->unknown_1b18 >> 7));
                                }
                            } else if (g_engine_interface.context_004->unknown_000[4] != 0) {
                                dispatch_engine_2cbb0(i, 0, 0);
                            }
                        }
                    } else {
                        g_2cca0[i].unknown_0a++;
                    }
                } else if (g_engine_interface.context_004->unknown_000[4] != 0) {
                    dispatch_engine_2cbb0(i, 0, 0);
                }
            } else if (g_engine_interface.context_004->unknown_000[4] != 0) {
                if (fx_was_muted == 0) {
                    dispatch_engine_2cbb0(i, 0, 0);
                }
                s_restore_volume = 1;
            } else {
                if (s_restore_volume == 1) {
                    dispatch_engine_2cbb0(i, (short)g_2cca0[i].unknown_18, (short)g_2cca0[i].unknown_1c);
                }
                dispatch_engine_2cb00(i, &left, &right);
                g_2cca0[i].unknown_18 = left;
                g_2cca0[i].unknown_1c = right;
            }
        } else {
            g_2cca0[i].active_3c = 0;
        }
    }
    if (g_engine_interface.context_004->unknown_000[4] != 0) {
        fx_was_muted = 1;
    } else {
        fx_was_muted = 0;
        s_restore_volume = 0;
    }
    dispatch_engine_2caa0();
    if (g_engine_interface.context_004->unknown_1b28 != g_engine_interface.context_004->unknown_1b2c) {
        for (j = 0; j < g_engine_interface.context_004->unknown_1b30; j++) {
            if (g_engine_interface.context_004->unknown_1b28 != g_engine_interface.context_004->unknown_1b2c) {
                if (g_engine_interface.context_004->unknown_1b28 > g_engine_interface.context_004->unknown_1b2c) {
                    g_engine_interface.context_004->unknown_1b28--;
                } else {
                    g_engine_interface.context_004->unknown_1b28++;
                }
            }
        }
        dispatch_engine_2cab0((short)g_engine_interface.context_004->unknown_1b28, (short)g_engine_interface.context_004->unknown_1b28);
    }
}

/* ---- f_54f0 ---- */

void title_0c6f0(void);
void title_0c700(void);
int title_016e0(const char *fmt, ...);
short dispatch_engine_2cb80(short a, short b, short c, short d, short e, short f, short g);
int title_05080(int id);

void title_054f0(unsigned short id, TitleObject *owner)
{
    unsigned long vol;
    static TitleRec64 fx_pending_voice;  /* pending linked effect, used by this function only */

    title_0c6f0();
    g_29da8 = id & ~0xf800;
    fx_sound_bank = g_engine_interface.context_004->sound_2f0[g_29da8][0];
    sample_index = g_engine_interface.context_004->sound_2f0[g_29da8][1];
    title_016e0("\n LinkedSoundFx %d :: %d %d", g_29da8, fx_sound_bank, sample_index);
    title_016e0("\n 0x%x 0x%x 0x%x \n",
                g_engine_interface.context_004->unknown_150[fx_sound_bank],
                g_engine_interface.context_004->unknown_178[fx_sound_bank],
                g_engine_interface.context_004->unknown_18c[fx_sound_bank]);
    if (fx_sound_bank == 0xff || sample_index == 0xff)
        goto done;
    if (owner == 0 && (id & 0xf800))
        goto done;
    if ((id & 0x4000) && owner != 0 && owner->unknown_068 == 0) {
        /* Recovered control flow (owner ruling 2026-10-20): the matched unoptimized ENG1 (0x6da0) and ENG3 (0xbc47) copies of this function (src/eng1/sound_od.c)
           have this test with the same exit on both sides; its original content, if any, is not recoverable. */
        if (g_26110[owner->unknown_022].state_10 == 3)
            goto done;
        goto done;
    }
    if (title_05080(g_29da8) > 5)
        goto done;
    if (id & 0x4000) {
        fx_pending_voice.word_0c = (short)fx_sound_bank;
        fx_pending_voice.unknown_0e = (short)sample_index;
        fx_pending_voice.unknown_38 = g_engine_interface.context_004->sound_2f0[g_29da8][2];
        fx_pending_voice.owner_30 = owner;
        fx_pending_voice.flags_34 = id;
        title_fx_pan(&fx_pending_voice);
        if (g_engine_interface.context_004->unknown_1b24 == 0) {
            voice_index = dispatch_engine_2cb80((short)fx_sound_bank, (short)sample_index, 0, 0x3c, 0,
                                  (short)((fx_pending_voice.unknown_10 + fx_pending_voice.unknown_14) * g_engine_interface.context_004->unknown_1b18 >> 8),
                                  (short)((fx_pending_voice.unknown_10 + fx_pending_voice.unknown_14) * g_engine_interface.context_004->unknown_1b18 >> 8));
        } else {
            vol = g_engine_interface.context_004->unknown_1b18;
            voice_index = dispatch_engine_2cb80((short)fx_sound_bank, (short)sample_index, 0, 0x3c, 0,
                                  (short)(fx_pending_voice.unknown_10 * vol >> 7),
                                  (short)(fx_pending_voice.unknown_14 * vol >> 7));
        }
        if (voice_index >= 0) {
            g_2cca0[voice_index].unknown_00 = fx_pending_voice.unknown_00;
            g_2cca0[voice_index].unknown_04 = fx_pending_voice.unknown_04;
            g_2cca0[voice_index].unknown_10 = fx_pending_voice.unknown_10;
            g_2cca0[voice_index].unknown_14 = fx_pending_voice.unknown_14;
            g_2cca0[voice_index].unknown_18 = fx_pending_voice.unknown_18;
            g_2cca0[voice_index].unknown_1c = fx_pending_voice.unknown_1c;
        }
        id &= ~0x4000;
    } else if (id & 0x800) {
        voice_index = dispatch_engine_2cb80((short)fx_sound_bank, (short)sample_index, 0, 0x3c, 0, 0, 0);
        if (voice_index >= 0) {
            g_2cca0[voice_index].unknown_14 = 0;
            g_2cca0[voice_index].unknown_10 = 0;
        }
    } else {
        vol = g_engine_interface.context_004->unknown_1b18 * 127 >> 7;
        voice_index = dispatch_engine_2cb80((short)fx_sound_bank, (short)sample_index, 0, 0x3c, 0, (short)vol, (short)vol);
        if (voice_index >= 0) {
            g_2cca0[voice_index].unknown_14 = vol;
            g_2cca0[voice_index].unknown_10 = vol;
        }
    }
    if (voice_index >= 0) {
        g_2cca0[voice_index].unknown_20 = g_2cca0[voice_index].unknown_10;
        g_2cca0[voice_index].unknown_24 = g_2cca0[voice_index].unknown_14;
        g_2cca0[voice_index].word_0c = (short)fx_sound_bank;
        g_2cca0[voice_index].unknown_0e = (short)sample_index;
        g_2cca0[voice_index].owner_30 = owner;
        g_2cca0[voice_index].id_08 = (short)g_29da8;
        g_2cca0[voice_index].flags_34 = id;
        g_2cca0[voice_index].unknown_0a = 0;
        g_2cca0[voice_index].unknown_38 = g_engine_interface.context_004->sound_2f0[g_29da8][2];
        if (owner != 0)
            owner->unknown_06c = (void *)1;
    }
done:
    title_0c700();
}

/* ---- f_5a70 ---- */

void title_0c6f0(void);
void title_0c700(void);
void dispatch_engine_2cb70(int a);
int title_016e0(const char *fmt, ...);

void RemoveFxLinksKeep_7cde(int arg)
{
    int i;
    unsigned long mask;

    if (arg == 0) {
        return;
    }
    mask = 0x8000;
    title_0c6f0();
    title_016e0("\n RemoveFxLinks(0x%x)", arg);
    for (i = 0; i < 24; i++) {
        if (g_2cca0[i].owner_30 == (TitleObject *)arg) {
            if ((g_2cca0[i].flags_34 & mask) == 0) {
                dispatch_engine_2cb70(i);
            }
            g_2cca0[i].owner_30 = 0;
        }
    }
    title_0c700();
}

void title_05ad0(unsigned short id, TitleObject *owner)
{
    int bank;
    int sample;
    int i;

    title_0c6f0();
    bank = ((unsigned char *)g_engine_interface.context_004)[id * 3 + 0x2f0];
    sample = ((unsigned char *)g_engine_interface.context_004)[id * 3 + 0x2f1];
    title_016e0("\n RemoveFxIdLinks(%d,0x%x)", id & ~0xf800, owner);
    if (owner == 0) {
        for (i = 0; i < 24; i++) {
            if (bank == g_2cca0[i].word_0c && sample == g_2cca0[i].unknown_0e) {
                dispatch_engine_2cb70(i);
                if (g_2cca0[i].owner_30 != 0) {
                    g_2cca0[i].owner_30->unknown_06c = 0;
                    g_2cca0[i].owner_30 = 0;
                }
            }
        }
    } else {
        for (i = 0; i < 24; i++) {
            if (owner == g_2cca0[i].owner_30 && bank == g_2cca0[i].word_0c && sample == g_2cca0[i].unknown_0e) {
                dispatch_engine_2cb70(i);
                if (g_2cca0[i].owner_30 != 0) {
                    g_2cca0[i].owner_30->unknown_06c = 0;
                    g_2cca0[i].owner_30 = 0;
                }
            }
        }
    }
    title_0c700();
}


/* 0x5bc0 160 */
/* 0x5bc0: stop every playing effect except the given effect id's bank/sample pair and
   unlink it from its owner. */
void title_05bc0(unsigned short id)
{
    int bank;
    int sample;
    int i;

    title_0c6f0();
    bank = ((unsigned char *)g_engine_interface.context_004)[(id & ~0xf800) * 3 + 0x2f0];
    sample = ((unsigned char *)g_engine_interface.context_004)[(id & ~0xf800) * 3 + 0x2f1];
    title_016e0("\n ClearAllSoundFx_Excpt(%d)", id & ~0xf800u);
    for (i = 0; i < 24; i++) {
        if (bank != g_2cca0[i].word_0c || sample != g_2cca0[i].unknown_0e) {
            dispatch_engine_2cb70(i);
            g_2cca0[i].word_0c = 0xff;
            g_2cca0[i].unknown_0e = 0;
            g_2cca0[i].owner_30 = 0;
        }
    }
    title_0c700();
}

/* ---- f_5c60 ---- */

void title_0c5e0(void);
void title_0c550(int a);
void title_050b0(void);

void title_05c60(int a)
{
    int i;

    title_0c5e0();
    s_restore_volume = 0;
    fx_was_muted = 0;
    if (a == 0) {
        title_0c550((int)title_050b0);
    } else {
        title_0c550(0);
    }
    for (i = 0; i < 24; i++) {
        g_2cca0[i].word_0c = 0xff;
        g_2cca0[i].owner_30 = 0;
    }
}
