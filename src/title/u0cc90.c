#include <string.h>
#include "title_engine.h"
#include "title_screen.h"
#include "title_files.h"

typedef struct TitleCtxView {
    unsigned char unknown_000[6];
    unsigned char byte_006;
    unsigned char unknown_007[0x0e - 0x07];
    unsigned char byte_00e;
    unsigned char unknown_00f[0x12 - 0x0f];
    unsigned char byte_012;
    unsigned char unknown_013[0x2e - 0x13];
    unsigned short word_02e;
    unsigned long dword_030;
} TitleCtxView;

/* Layout-chosen names for the 33 private password cells at 2a250..2a9c3.
   VC5 orders these by identifier hash. The four stop tables are indexed by
   sprite frame minus the corresponding dial's base frame in 0xd910. */
static TitleObject *pw_main_sprite;
static TitleObject *password_offset_sprite;
static TitleObject *s_pw_actor;
static TitleObject *pass_dial_1;
static TitleObject *pass_dial_2;
static TitleObject *pass_dial_3;
static TitleObject *s_fourth_dial;
static int s_password_state;
/* Signed frame sequences consumed by the 0xd910 state handler.
   Each sequence ends at its consumed -1 sentinel. The 999/776 pair is
   an audio marker/argument pair consumed together by the reader. */
short g_25860[] = { 1, 1, 2, 2, 3, 3, 4, 4, -1 };
short g_25878[] = { 4, 4, 3, 3, 2, 2, 1, 1, -1 };
short g_25890[] = { 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, -1 };
short g_258b0[] = {
    8, 8, 9, 9, 9, 10, 10, 7, 7, 7, 8, 8, 9, 9, 9, 9,
    10, 10, 8, 8, 9, 9, 9, 10, 10, 7, 7, 7, 8, 8, 9, 9,
    9, 9, 10, 10, -1
};
short g_25900[] = {
    10, 10, 9, 9, 9, 9, 8, 8, 7, 7, 7, 10, 10, 9, 9, 9,
    8, 8, 10, 10, 9, 9, 9, 9, 8, 8, 7, 7, 7, 10, 10, 9,
    9, 9, 8, 8, -1
};
short g_25950[] = { 11, 11, 12, 12, 13, 13, 14, 14, 14, 14, -1 };
short g_25968[] = {
    1, 1, 1, 2, 2, 3, 4, 5, 5, 6, 6, 7, 7, 8, 8, 8,
    9, 9, 9, 9, 9, 10, 10, 11, 11, 12, 999, 776, 12, 12, 9, 9,
    10, 10, 11, 11, -1
};
short g_259b8[] = { 12, 12, 999, 776, 12, 9, 9, 10, 10, 11, 11, -1 };
short g_259d0[] = { 3, 3, 3, 2, 2, 2, 1, 1, 1, -1 };
short g_259e8[] = {
    1, 1, 2, 2, 3, 4, 5, 5, 6, 6, 7, 7, 7, 7, 7, 7,
    7, 7, 9, 3, 3, 3, 3, 2, 2, 2, 2, 1, 1, 1, 1, -1
};

volatile unsigned int g_25a28 = 1;  /* volatile: owner-approved codegen hypothesis (0xd720) */
static TitleObject *s_password_sprite_list[64];
static int s_smoothed_value;
/* Password/level records: four sprite codes, result code, difficulty.
   The PC data has 42 six-int rows at 0x25a30..0x25e1f, followed by the
   0xd910 trace literal at 0x25e20. title_0cd30 intentionally retains its
   native 43-iteration bound; the shipped extra read always rejects that
   literal's first word. The named trace array below reproduces those bytes
   and adjacency, but proves neither the original declaration nor defined C
   behavior for the extra read. */
int g_25a30[] = {
    56, 65, 40, 72, 1, 0,
    8, 48, 24, 24, 2, 0,
    72, 56, 72, 16, 3, 0,
    16, 81, 40, 72, 5, 0,
    72, 89, 48, 56, 5, 0,
    24, 56, 72, 16, 6, 0,
    32, 65, 81, 72, 7, 0,
    24, 32, 32, 40, 8, 0,
    24, 24, 64, 56, 9, 0,
    72, 48, 24, 56, 12, 0,
    32, 40, 81, 16, 12, 0,
    64, 48, 40, 64, 12, 0,
    80, 89, 81, 48, 1, 1,
    40, 48, 56, 48, 2, 1,
    32, 8, 89, 16, 3, 1,
    32, 56, 40, 8, 5, 1,
    80, 40, 16, 80, 5, 1,
    56, 65, 56, 80, 6, 1,
    16, 24, 16, 32, 7, 1,
    64, 24, 8, 16, 8, 1,
    80, 56, 56, 72, 9, 1,
    48, 81, 32, 24, 10, 1,
    80, 73, 81, 32, 11, 1,
    24, 81, 32, 80, 12, 1,
    24, 16, 89, 48, 1, 2,
    32, 40, 64, 72, 2, 2,
    72, 89, 81, 80, 3, 2,
    89, 48, 40, 48, 5, 2,
    16, 65, 16, 56, 5, 2,
    48, 81, 24, 56, 6, 2,
    40, 81, 24, 32, 7, 2,
    64, 24, 89, 48, 8, 2,
    40, 24, 24, 64, 9, 2,
    80, 8, 48, 56, 10, 2,
    56, 40, 89, 80, 11, 2,
    32, 48, 64, 40, 12, 2,
    80, 89, 40, 56, 100, 0,
    56, 8, 48, 80, 101, 0,
    64, 40, 89, 56, 102, 0,
    40, 48, 48, 80, 103, 0,
    48, 32, 89, 56, 104, 0,
    89, 48, 89, 32, 105, 0,
};
/* Address-labelled view of the format text consumed by0xd910. A named char
   array is a reconstruction hypothesis; the original may use a pooled literal. */
char g_25e20[] = " Meg_Speech_Time %d";
extern int g_29f98;
static int g_2a250;
#include "title_menu_result.h"
TitleMenuResult g_menu_result;
static int s_pass_speech_ticks;
static int pw_anim_index;
static int pw_resume_state;
static int s_pass_at_stop;
static int pass_speech_cycle;
static int s_password_animation_tick;
static int s_code_100;
static int pw_code_102;
static int s_pw_code104_seen;

TitleObject *title_17ad0(int a, int b, int c, int d, int e);
int random_limit(int a);
int title_0c4c0(void);
int title_0cce0(void);
int title_0cd30(void);
void title_0c4e0(void);
void title_054f0(int a, TitleObject *b);
int title_0c4d0(int a);
int rand();

static int s_held;
static int password_grid_shade;
static int s_pw_brightness;
static int pw_stage;
static int s_pw_input_delay;
static int password_unknown_2a3a8;
static int s_pw_image;
static int pw_stops1[96];
static int pw_stops2[96];
static int pw_stops3[96];
static int pw_stops4[96];
static int pw_step;
static int s_pw_ticks;
extern int g_257e8[];
extern char g_29128[];
int sentinel_count(short *p);
void title_016e0();
void title_0c2a0();
void title_01dd0();
void title_01de0(int a, int b, int c, int d, int e);
void title_02350(void);
void title_023c0(int a, int b);
void title_025c0(int a, int b);
void title_02860(void);
void title_04b70(int c, int d);
void title_04ea0(int a);
void title_05bc0(int a);
void title_05e90();
void title_05f10(void *target);
void title_07510();
void release_actor(TitleObject *p);
void title_0c330();
void title_0c3f0();
void title_0c450();
void title_0c4f0(int a);
void title_0c560(int a, int b);
void title_0c5a0(void);
void title_0c6d0(int a);
void title_0c8b0();
void title_0c920(int a);
void title_0c930(int a);
void title_0c990(int a, int b);
void title_0c9c0(int a, int b);
void title_1d790(int a);

int title_0cc90(void) {
    int d = title_0c4c0();
    s_smoothed_value = s_smoothed_value + ((d - s_smoothed_value) >> 1);
    if (s_smoothed_value > 30) return 5;
    if (s_smoothed_value > 24) return 4;
    if (s_smoothed_value > 18) return 2;
    if (s_smoothed_value > 6) return 3;
    return 1;
}

int title_0cce0(void) {
    int i = 0;
    int p = (int)s_password_sprite_list;
    while (p < (int)(s_password_sprite_list + 64)) {
        if (*(int *)p == 0) return i;
        p += 4;
        i++;
    }
    return -1;
}

int title_0cd00(int v) {
    int p = (int)s_password_sprite_list;
    while (p < (int)(s_password_sprite_list + 64)) {
        if (*(int *)p == v) *(int *)p = 0;
        p += 4;
    }
    return -1;
}

int title_0cd30(void)
{
    int k;

    for (k = 0; k < 43; k++) {
        if (g_25a30[k * 6 + 0] == pass_dial_1->unknown_034 - 0x1e3 &&
            g_25a30[k * 6 + 1] == pass_dial_2->unknown_034 - 0x121 &&
            g_25a30[k * 6 + 2] == pass_dial_3->unknown_034 - 0x182 &&
            g_25a30[k * 6 + 3] == s_fourth_dial->unknown_034 - 0xc0)
            goto found;
    }
    return -1;
found:
    if (g_25a30[k * 6 + 4] == 0x64) {
        s_code_100 = 1;
        return g_25a30[k * 6 + 4];
    }
    if (g_25a30[k * 6 + 4] == 0x65 && s_code_100 == 1) {
        ((TitleCtxView *)g_engine_interface.context_004)->dword_030 |= 0x80000000;
        ((TitleCtxView *)g_engine_interface.context_004)->word_02e = 0;
        return g_25a30[k * 6 + 4];
    }
    if (g_25a30[k * 6 + 4] == 0x66) {
        pw_code_102 = 1;
        return g_25a30[k * 6 + 4];
    }
    if (g_25a30[k * 6 + 4] == 0x67 && pw_code_102 == 1) {
        ((TitleCtxView *)g_engine_interface.context_004)->dword_030 |= 0x80000000;
        ((TitleCtxView *)g_engine_interface.context_004)->word_02e = 1;
        return g_25a30[k * 6 + 4];
    }
    if (g_25a30[k * 6 + 4] == 0x68) {
        s_pw_code104_seen = 1;
        return g_25a30[k * 6 + 4];
    }
    if (g_25a30[k * 6 + 4] == 0x69 && s_pw_code104_seen == 1) {
        ((TitleCtxView *)g_engine_interface.context_004)->dword_030 |= 0x80000008;
        ((TitleCtxView *)g_engine_interface.context_004)->byte_006 = 3;
        return 1;
    }
    ((TitleCtxView *)g_engine_interface.context_004)->byte_00e = (unsigned char)g_25a30[k * 6 + 5];
    ((TitleCtxView *)g_engine_interface.context_004)->byte_012 = (unsigned char)k;
    return g_25a30[k * 6 + 4];
}

/* 0xcee0, moved from src/title/pilot.c */
int sentinel_count(short *p)
{
    int count = 0;
    while (*p != -1) { ++p; ++count; }
    return count - 1;
}

void title_0cf00(void) {
    pw_main_sprite = title_17ad0(0, 0, 0, 0x2006, 0);
    pw_main_sprite->unknown_034 = 1;
    pw_main_sprite->unknown_000 = 0x100000;
    pw_main_sprite->unknown_004 = 0x6c0000;
    pw_main_sprite->unknown_04a = 0;
    pw_main_sprite->unknown_054 |= 5;
    pw_main_sprite->unknown_03e = 0;
    pw_main_sprite->unknown_023 = 6;

    password_offset_sprite = title_17ad0(0, 0, 0, 0x2006, 0);
    password_offset_sprite->unknown_034 = 1;
    password_offset_sprite->unknown_000 = 0x110000;
    password_offset_sprite->unknown_004 = 0x6d0000;
    password_offset_sprite->unknown_04a = 0;
    password_offset_sprite->unknown_054 |= 6;
    password_offset_sprite->unknown_03e = 0xa;
    password_offset_sprite->unknown_023 = 6;

    s_pw_actor = title_17ad0(0, 0, 0, 0x2005, 0);
    s_pw_actor->unknown_034 = 2;
    s_pw_actor->unknown_04a = 0;
    s_pw_actor->unknown_000 = 0xff440000;
    s_pw_actor->unknown_004 = 0x5d0000;
    s_pw_actor->unknown_054 |= 0x2000;
    s_pw_actor->unknown_03e = 0xf;
    s_pw_actor->unknown_023 = 6;
    s_password_state = 0;
    g_25a28 = 1;

    pass_dial_1 = title_17ad0(0, 0, 0, 0x2006, 0);
    pass_dial_1->unknown_034 = 0x1fb;
    pass_dial_1->unknown_000 = 0xffab0000;
    pass_dial_1->unknown_004 = 0xfffe0000;
    pass_dial_1->unknown_04a = 0;
    pass_dial_1->unknown_054 |= 0x2000;
    pass_dial_1->unknown_03e = 0x1e;
    pass_dial_1->unknown_023 = 6;

    pass_dial_2 = title_17ad0(0, 0, 0, 0x2006, 0);
    pass_dial_2->unknown_034 = 0x139;
    pass_dial_2->unknown_000 = 0xffee0000;
    pass_dial_2->unknown_004 = 0xfffe0000;
    pass_dial_2->unknown_04a = 0;
    pass_dial_2->unknown_054 |= 0x2000;
    pass_dial_2->unknown_03e = 0x1e;
    pass_dial_2->unknown_023 = 6;

    pass_dial_3 = title_17ad0(0, 0, 0, 0x2006, 0);
    pass_dial_3->unknown_034 = 0x19a;
    pass_dial_3->unknown_000 = 0x2d0000;
    pass_dial_3->unknown_004 = 0xfffe0000;
    pass_dial_3->unknown_04a = 0;
    pass_dial_3->unknown_054 |= 0x2000;
    pass_dial_3->unknown_03e = 0x1e;
    pass_dial_3->unknown_023 = 6;

    s_fourth_dial = title_17ad0(0, 0, 0, 0x2006, 0);
    s_fourth_dial->unknown_034 = 0xd8;
    s_fourth_dial->unknown_000 = 0x6d0000;
    s_fourth_dial->unknown_004 = 0xfffe0000;
    s_fourth_dial->unknown_04a = 0;
    s_fourth_dial->unknown_054 |= 0x2000;
    s_fourth_dial->unknown_03e = 0x1e;
    s_fourth_dial->unknown_023 = 6;

    {
        int idx;
        if (((TitleCtxView *)g_engine_interface.context_004)->byte_012 == 0xff) return;
        idx = (signed char)((TitleCtxView *)g_engine_interface.context_004)->byte_012;
        pass_dial_1->unknown_034 = g_25a30[idx * 6 + 0] + 0x1e3;
        idx = (signed char)((TitleCtxView *)g_engine_interface.context_004)->byte_012;
        pass_dial_2->unknown_034 = g_25a30[idx * 6 + 1] + 0x121;
        idx = (signed char)((TitleCtxView *)g_engine_interface.context_004)->byte_012;
        pass_dial_3->unknown_034 = g_25a30[idx * 6 + 2] + 0x182;
        idx = (signed char)((TitleCtxView *)g_engine_interface.context_004)->byte_012;
        s_fourth_dial->unknown_034 = g_25a30[idx * 6 + 3] + 0xc0;
    }
}

void title_0d250(TitleObject *s) {
    s->unknown_03e = 0x14;
    s->unknown_054 |= 5;
    s->unknown_023 = 6;
    s->unknown_034 = random_limit(3) + 0xb6;
    s->unknown_074 += rand(0x400);
}

/* 0xd290 240 */
/* 0xd290: per-frame update of a password-screen sprite: step its frame down to 0xb6 on odd
   ticks, run its 0x4a timer down by two, wobble x by a 16-entry table indexed by the y
   coordinate while it rises by one pixel; when the timer is out, release it and clear its
   table entry. */
void title_0d290(TitleObject *p)
{
    int wobble[16] = {0, 0, 2, 0, 1, 0, 0, 0, 0, 0, -2, 0, -1, 0, 0, 0};

    if (g_29f98 != 0)
        return;
    if (((unsigned char *)g_engine_interface.context_004)[0x38] & 1) {
        if (p->unknown_034 > 0xb6)
            p->unknown_034--;
    }
    if (p->unknown_04a > 0)
        p->unknown_04a--;
    if (p->unknown_04a > 0)
        p->unknown_04a--;
    p->unknown_074++;
    p->unknown_000 += wobble[(p->unknown_004 >> 16) & 15] << 16;
    p->unknown_004 += 0x10000;
    if (p->unknown_04a == 0) {
        if (p) {
            release_actor(p);
            p = 0;
        }
        title_0cd00((int)p);
    }
}

int title_0d380(int a, int b)
{
    int idx;

    if (++s_password_animation_tick < 8) {
        return ++s_password_animation_tick;
    }
    s_password_animation_tick = 0;
    idx = title_0cce0();
    if (idx != -1) {
        s_password_sprite_list[idx] = title_17ad0(0, 0, 0, 0x2007, 0);
        if (s_password_sprite_list[idx] != 0) {
            s_password_sprite_list[idx]->unknown_000 = a;
            s_password_sprite_list[idx]->unknown_004 = b;
            s_password_sprite_list[idx]->unknown_04a = random_limit(0x80);
            return (unsigned int)s_password_sprite_list[idx]->unknown_04a >> 1;
        }
    }
    return 0;
}

/* 0xd410, moved from src/title/title_handlers.c */
typedef struct TlActor TlActor;
struct TlActor {
    long x, y, z;
    unsigned char unknown_0c[0x22 - 0x0c];
    unsigned char category;
    unsigned char mode;
    unsigned char unknown_24[0x2a - 0x24];
    short state;
    unsigned char unknown_2c[0x30 - 0x2c];
    short ticks, phase;
    unsigned short sprite;
    unsigned char unknown_36[0x3a - 0x36];
    short scale;
    unsigned char unknown_3c[0x3e - 0x3c];
    unsigned short unknown_3e;
    unsigned char unknown_40[0x4a - 0x40];
    unsigned short unknown_4a;
    long parameter;
    unsigned long flags, render_flags;
    unsigned char unknown_58[0x5c - 0x58];
    TlActor *attachment;
    unsigned char unknown_60[0x70 - 0x60];
    short speed, step;
};

void init_title_fields_d410(TlActor *p)
{
    p->unknown_3e = 0x14;
    p->render_flags |= 0x2005;
    p->mode = 6;
    p->unknown_4a = 0xff;
    p->sprite = 0xb6;
}

void title_0d440(TitleObject *p)
{
    if (g_29f98 == 0) {
        if (p->unknown_04a > 0) {
            p->unknown_04a--;
        }
        if (p->unknown_04a > 0) {
            p->unknown_04a--;
        }
        if (p->unknown_04a > 0) {
            p->unknown_04a--;
        }
        if (p->unknown_04a > 0) {
            p->unknown_04a--;
        }
        if (((unsigned char *)g_engine_interface.context_004)[0x38] & 1) {
            p->unknown_034++;
            if (p->unknown_034 == 0xc0) {
                p->unknown_034 = 0xb6;
            }
        }
    }
}

void title_0d4b0(void)
{
    if ((g_2a250 & 0x8) || (g_2a250 & 0x4000)) {
        g_menu_result.decoded = title_0cd30();
        if (g_menu_result.decoded != -1) {
            if (g_menu_result.decoded < 0x64) {
                s_password_state = 0x18;
            } else {
                title_054f0(0x302, 0);
            }
        } else {
            s_password_state = 0x14;
        }
    }
    if (g_2a250 & 0x80) {
        if (g_25a28 > 0) {
            title_0c4e0();
            s_pass_speech_ticks = 0;
            pw_anim_index = 0;
            s_password_state = 0xa;
        } else {
            title_0c4e0();
            s_pass_speech_ticks = 0;
            pw_anim_index = 0;
            pw_resume_state = 5;
            s_password_state = 0x1a;
        }
        title_054f0(0x301, 0);
    }
    if (g_2a250 & 0x20) {
        if (g_25a28 < 3) {
            title_0c4e0();
            s_pass_speech_ticks = 0;
            pw_anim_index = 0;
            s_password_state = 0xc;
        } else {
            title_0c4e0();
            s_pass_speech_ticks = 0;
            pw_anim_index = 0;
            pw_resume_state = 5;
            s_password_state = 0x1b;
        }
        title_054f0(0x300, 0);
    }
    if (g_2a250 & 0x40) {
        pw_resume_state = 5;
        pw_anim_index = 0;
        s_password_state = 8;
        s_pass_at_stop = 0;
        switch (g_25a28) {
        case 0: title_054f0(0x4311, pass_dial_1); break;
        case 1: title_054f0(0x4311, pass_dial_2); break;
        case 2: title_054f0(0x4311, pass_dial_3); break;
        case 3: title_054f0(0x4311, s_fourth_dial); break;
        }
        title_0c4e0();
        s_pass_speech_ticks = 0;
    }
    if (g_2a250 & 0x10) {
        pw_resume_state = 5;
        pw_anim_index = 0;
        s_password_state = 9;
        s_pass_at_stop = 0;
        switch (g_25a28) {
        case 0: title_054f0(0x4311, pass_dial_1); break;
        case 1: title_054f0(0x4311, pass_dial_2); break;
        case 2: title_054f0(0x4311, pass_dial_3); break;
        case 3: title_054f0(0x4311, s_fourth_dial); break;
        }
        title_0c4e0();
        s_pass_speech_ticks = 0;
    }
}

void title_0d6c0(void)
{
    switch (pass_speech_cycle) {
    case 0: s_pass_speech_ticks = title_0c4d0(1); break;
    case 1: s_pass_speech_ticks = title_0c4d0(2); break;
    case 2: s_pass_speech_ticks = title_0c4d0(3); break;
    case 3: s_pass_speech_ticks = title_0c4d0(4); break;
    case 4: s_pass_speech_ticks = title_0c4d0(5); break;
    }
    pass_speech_cycle++;
    if (pass_speech_cycle == 5) {
        pass_speech_cycle = 0;
    }
}

void title_0d720(void)
{
    if ((g_2a250 & 0x8) || (g_2a250 & 0x4000)) {
        g_menu_result.decoded = title_0cd30();
        if (g_menu_result.decoded != -1) {
            if (g_menu_result.decoded < 0x64) {
                s_password_state = 0x18;
            } else {
                title_054f0(0x302, 0);
            }
        } else {
            s_password_state = 0x14;
        }
    }
    if (g_2a250 & 0x80) {
        if (g_25a28 > 0) {
            pw_anim_index = 0;
            s_password_state = 0xf;
            title_0c4e0();
            s_pass_speech_ticks = 0;
            title_054f0(0x301, 0);
        }
    }
    if (g_2a250 & 0x20) {
        if (g_25a28 < 3) {
            title_0c4e0();
            s_pass_speech_ticks = 0;
            pw_anim_index = 0;
            s_password_state = 0x12;
        } else {
            title_0c4e0();
            s_pass_speech_ticks = 0;
            pw_anim_index = 0;
            pw_resume_state = 4;
            s_password_state = 0x1b;
        }
        title_054f0(0x300, 0);
    }
    if (g_2a250 & 0x10) {
        pw_resume_state = 4;
        pw_anim_index = 0;
        s_password_state = 9;
        s_pass_at_stop = 0;
        switch (g_25a28) {
        case 0: title_054f0(0x4311, pass_dial_1); break;
        case 1: title_054f0(0x4311, pass_dial_2); break;
        case 2: title_054f0(0x4311, pass_dial_3); break;
        case 3: title_054f0(0x4311, s_fourth_dial); break;
        }
        title_0c4e0();
        s_pass_speech_ticks = 0;
    }
    if (g_2a250 & 0x40) {
        pw_resume_state = 4;
        pw_anim_index = 0;
        s_password_state = 8;
        s_pass_at_stop = 0;
        switch (g_25a28) {
        case 0: title_054f0(0x4311, pass_dial_1); break;
        case 1: title_054f0(0x4311, pass_dial_2); break;
        case 2: title_054f0(0x4311, pass_dial_3); break;
        case 3: title_054f0(0x4311, s_fourth_dial); break;
        }
        title_0c4e0();
        s_pass_speech_ticks = 0;
    }
}

/* How an animation sound relates to its object: 0x54f0 tests 0x4000 of the sound number for an effect
   that follows its owner. Same helper as in u09a40.c; its form is a hypothesis: the switch keeps the number
   in a variable of its own, which the original register assignment of 0xd910 shows. */
enum { TITLE_SOUND_PLAIN, TITLE_SOUND_LINKED };

static __inline void play_object_sound(int id, TitleObject *owner, int mode)
{
    switch (mode) {
    case TITLE_SOUND_PLAIN:
        break;
    case TITLE_SOUND_LINKED:
        id |= 0x4000;
        break;
    }
    title_054f0(id, owner);
}

void title_0d910(TitleObject *obj)
{
    int s0, s1, s2, s3;
    int idx;

    if (g_29f98 != 0) {
        if (s_pass_speech_ticks != 0) {
            title_0c4e0();
            s_pass_speech_ticks = 0;
        }
        return;
    }
    switch (s_password_state) {
    case 0:
        obj->unknown_000 += g_257e8[obj->unknown_034];
        obj->unknown_034++;
        if (obj->unknown_034 == 0x16) {
            obj->unknown_034 = 9;
            s_password_state = 1;
        }
        break;
    case 1:
        obj->unknown_000 += g_257e8[obj->unknown_034];
        obj->unknown_034++;
        if (obj->unknown_034 == 0x1d) {
            obj->unknown_034 = 0xa7;
            s_password_state = 2;
        }
        break;
    case 2:
        obj->unknown_034++;
        if (obj->unknown_034 == 0xab) {
            s_pass_speech_ticks = title_0c4d0(0);
            s_password_state = 3;
        }
        break;
    case 3:
        obj->unknown_034 = title_0cc90() + 0x2d;
        if (s_pass_speech_ticks <= 0) {
            title_0c4e0();
            s_pass_speech_ticks = 0;
            pw_anim_index = sentinel_count(g_25890);
            s_pw_ticks = 0;
            s_password_state = 4;
        }
        s_pass_speech_ticks--;
        break;
    case 4:
        switch (g_25a28) {
        case 1: obj->unknown_000 = 0xffb30000; break;
        case 2: obj->unknown_000 = 0xfff40000; break;
        case 3: obj->unknown_000 = 0x350000; break;
        }
        obj->unknown_054 &= ~0x10;
        if (g_25890[pw_anim_index] != -1) {
            obj->unknown_034 = g_25890[pw_anim_index] + 0xa6;
            pw_anim_index++;
            s_pw_ticks = 0;
        }
        s_pw_ticks++;
        if (s_pw_ticks == 0x3c) {
            obj->unknown_034 = 0x21;
            s_password_state = 6;
            pw_step = 0;
            pw_anim_index = 0;
        }
        title_0d720();
        break;
    case 6:
        switch (pw_step) {
        case 0:
            obj->unknown_034 = g_25968[pw_anim_index] + 0x20;
            pw_anim_index++;
            while (g_25968[pw_anim_index] == 999) {
                play_object_sound(g_25968[pw_anim_index + 1], 0, TITLE_SOUND_PLAIN);
                pw_anim_index += 2;
            }
            if (g_25968[pw_anim_index] == -1) {
                pw_step = 1;
                pw_anim_index = 0;
                s_pw_ticks = 0;
            }
            break;
        case 1:
            obj->unknown_034 = g_259b8[pw_anim_index] + 0x20;
            while (g_259b8[++pw_anim_index] == 999) {
                play_object_sound(g_259b8[pw_anim_index + 1], 0, TITLE_SOUND_PLAIN);
                pw_anim_index++;
            }
            if (g_259b8[pw_anim_index] == -1) {
                pw_step = 1;
                pw_anim_index = 1;
            }
            s_pw_ticks++;
            if (s_pw_ticks >= 0x3c) {
                pw_step = 4;
                pw_anim_index = 0;
            }
            break;
        case 4:
            obj->unknown_034 = g_259d0[pw_anim_index] + 0x20;
            pw_anim_index++;
            while (g_259d0[pw_anim_index] == -1) {
                pw_step = 2;
                pw_anim_index = 0;
            }
            break;
        case 2:
            title_0d6c0();
            pw_step = 3;
            pw_anim_index = 0;
            break;
        case 3:
            obj->unknown_034 = title_0cc90() + 0x2d;
            if (s_pass_speech_ticks <= 0) {
                title_0c4e0();
                s_pass_speech_ticks = 0;
                pw_step = 0;
                s_pw_ticks = 0;
                pw_anim_index = 0;
            }
            s_pass_speech_ticks--;
            break;
        }
        title_0d720();
        break;
    case 5:
        switch (g_25a28) {
        case 0: obj->unknown_000 = 0xffe20000; break;
        case 1: obj->unknown_000 = 0x230000; break;
        case 2: obj->unknown_000 = 0x630000; break;
        }
        obj->unknown_054 |= 0x10;
        if (g_25890[pw_anim_index] != -1) {
            obj->unknown_034 = g_25890[pw_anim_index] + 0xa6;
            pw_anim_index++;
            s_pw_ticks = 0;
        }
        s_pw_ticks++;
        if (s_pw_ticks == 10) {
            obj->unknown_034 = 0x21;
            s_password_state = 7;
            pw_step = 0;
            pw_anim_index = 0;
        }
        title_0d4b0();
        break;
    case 7:
        switch (pw_step) {
        case 0:
            obj->unknown_034 = g_25968[pw_anim_index] + 0x20;
            pw_anim_index++;
            while (g_25968[pw_anim_index] == 999) {
                play_object_sound(g_25968[pw_anim_index + 1], 0, TITLE_SOUND_PLAIN);
                pw_anim_index += 2;
            }
            if (g_25968[pw_anim_index] == -1) {
                pw_step = 1;
                pw_anim_index = 0;
                s_pw_ticks = 0;
            }
            break;
        case 1:
            obj->unknown_034 = g_259b8[pw_anim_index] + 0x20;
            while (g_259b8[++pw_anim_index] == 999) {
                play_object_sound(g_259b8[pw_anim_index + 1], 0, TITLE_SOUND_PLAIN);
                pw_anim_index++;
            }
            if (g_259b8[pw_anim_index] == -1) {
                pw_step = 1;
                pw_anim_index = 1;
            }
            s_pw_ticks++;
            if (s_pw_ticks >= 0x3c) {
                title_0d6c0();
                pw_step = 4;
                pw_anim_index = 0;
            }
            break;
        case 4:
            obj->unknown_034 = g_259d0[pw_anim_index] + 0x20;
            pw_anim_index++;
            while (g_259d0[pw_anim_index] == -1) {
                pw_step = 2;
                pw_anim_index = 0;
            }
            break;
        case 2:
            obj->unknown_034 = title_0cc90() + 0x2d;
            if (s_pass_speech_ticks <= 0) {
                title_0c4e0();
                s_pass_speech_ticks = 0;
                pw_step = 0;
                s_pw_ticks = 0;
                pw_anim_index = 0;
            }
            s_pass_speech_ticks--;
            pw_anim_index++;
            break;
        }
        title_0d4b0();
        break;
    case 26:
        obj->unknown_034 = g_259e8[pw_anim_index] + 0x20;
        if (g_259e8[pw_anim_index] != 9 || !(s_held & 0x80)) {
            pw_anim_index++;
        }
        if (g_259e8[pw_anim_index] == -1) {
            pw_anim_index = sentinel_count(g_25890);
            s_password_state = pw_resume_state;
            s_pw_ticks = 0;
        }
        break;
    case 27:
        obj->unknown_034 = g_259e8[pw_anim_index] + 0x20;
        if (g_259e8[pw_anim_index] != 9 || !(s_held & 0x20)) {
            pw_anim_index++;
        }
        if (g_259e8[pw_anim_index] == -1) {
            pw_anim_index = sentinel_count(g_25890);
            s_password_state = pw_resume_state;
            s_pw_ticks = 0;
        }
        break;
    case 8:
        if (g_25900[pw_anim_index] != -1 && s_pass_at_stop != 1) {
            obj->unknown_034 = g_25900[pw_anim_index] + 0xa6;
            pw_anim_index++;
            if ((pw_anim_index & 1) == 0) {
                if (obj->unknown_054 & 0x10) {
                    switch (g_25a28) {
                    case 0:
                        pass_dial_1->unknown_034++;
                        if (pass_dial_1->unknown_034 >= 0x23f) pass_dial_1->unknown_034 = 0x1e7;
                        break;
                    case 1:
                        pass_dial_2->unknown_034++;
                        if (pass_dial_2->unknown_034 >= 0x17d) pass_dial_2->unknown_034 = 0x125;
                        break;
                    case 2:
                        pass_dial_3->unknown_034++;
                        if (pass_dial_3->unknown_034 >= 0x1de) pass_dial_3->unknown_034 = 0x186;
                        break;
                    case 3:
                        s_fourth_dial->unknown_034++;
                        if (s_fourth_dial->unknown_034 >= 0x11c) s_fourth_dial->unknown_034 = 0xc4;
                        break;
                    }
                } else {
                    switch (g_25a28) {
                    case 0:
                        pass_dial_1->unknown_034--;
                        if (pass_dial_1->unknown_034 <= 0x1e7) pass_dial_1->unknown_034 = 0x23f;
                        break;
                    case 1:
                        pass_dial_2->unknown_034--;
                        if (pass_dial_2->unknown_034 <= 0x125) pass_dial_2->unknown_034 = 0x17d;
                        break;
                    case 2:
                        pass_dial_3->unknown_034--;
                        if (pass_dial_3->unknown_034 <= 0x186) pass_dial_3->unknown_034 = 0x1de;
                        break;
                    case 3:
                        s_fourth_dial->unknown_034--;
                        if (s_fourth_dial->unknown_034 <= 0xc4) s_fourth_dial->unknown_034 = 0x11c;
                        break;
                    }
                }
                switch (g_25a28) {
                case 0: s_pass_at_stop = pw_stops1[pass_dial_1->unknown_034 - 0x1e3]; break;
                case 1: s_pass_at_stop = pw_stops2[pass_dial_2->unknown_034 - 0x121]; break;
                case 2: s_pass_at_stop = pw_stops3[pass_dial_3->unknown_034 - 0x182]; break;
                case 3: s_pass_at_stop = pw_stops4[s_fourth_dial->unknown_034 - 0xc0]; break;
                }
            }
        } else {
            pw_anim_index = sentinel_count(g_25890);
            s_password_state = pw_resume_state;
            s_pw_ticks = 0;
            s_pass_at_stop = 0;
            if ((s_held & 0x2000) || (s_held & 0x8000)) {
                pw_anim_index = 0;
                if (!(obj->unknown_054 & 0x10)) {
                    if (s_held & 0x2000) s_password_state = 9; else s_password_state = 8;
                } else {
                    if (s_held & 0x2000) s_password_state = 8; else s_password_state = 9;
                }
                switch (g_25a28) {
                case 0: play_object_sound(0x311, pass_dial_1, TITLE_SOUND_LINKED); break;
                case 1: play_object_sound(0x311, pass_dial_2, TITLE_SOUND_LINKED); break;
                case 2: play_object_sound(0x311, pass_dial_3, TITLE_SOUND_LINKED); break;
                case 3: play_object_sound(0x311, s_fourth_dial, TITLE_SOUND_LINKED); break;
                }
            }
        }
        break;
    case 9:
        if (g_258b0[pw_anim_index] != -1 && s_pass_at_stop != 1) {
            obj->unknown_034 = g_258b0[pw_anim_index] + 0xa6;
            pw_anim_index++;
            if ((pw_anim_index & 1) == 0) {
                if (!(obj->unknown_054 & 0x10)) {
                    switch (g_25a28) {
                    case 0:
                        pass_dial_1->unknown_034++;
                        if (pass_dial_1->unknown_034 >= 0x23f) pass_dial_1->unknown_034 = 0x1e7;
                        break;
                    case 1:
                        pass_dial_2->unknown_034++;
                        if (pass_dial_2->unknown_034 >= 0x17d) pass_dial_2->unknown_034 = 0x125;
                        break;
                    case 2:
                        pass_dial_3->unknown_034++;
                        if (pass_dial_3->unknown_034 >= 0x1de) pass_dial_3->unknown_034 = 0x186;
                        break;
                    case 3:
                        s_fourth_dial->unknown_034++;
                        if (s_fourth_dial->unknown_034 >= 0x11c) s_fourth_dial->unknown_034 = 0xc4;
                        break;
                    }
                } else {
                    switch (g_25a28) {
                    case 0:
                        pass_dial_1->unknown_034--;
                        if (pass_dial_1->unknown_034 <= 0x1e7) pass_dial_1->unknown_034 = 0x23f;
                        break;
                    case 1:
                        pass_dial_2->unknown_034--;
                        if (pass_dial_2->unknown_034 <= 0x125) pass_dial_2->unknown_034 = 0x17d;
                        break;
                    case 2:
                        pass_dial_3->unknown_034--;
                        if (pass_dial_3->unknown_034 <= 0x186) pass_dial_3->unknown_034 = 0x1de;
                        break;
                    case 3:
                        s_fourth_dial->unknown_034--;
                        if (s_fourth_dial->unknown_034 <= 0xc4) s_fourth_dial->unknown_034 = 0x11c;
                        break;
                    }
                }
                switch (g_25a28) {
                case 0: s_pass_at_stop = pw_stops1[pass_dial_1->unknown_034 - 0x1e3]; break;
                case 1: s_pass_at_stop = pw_stops2[pass_dial_2->unknown_034 - 0x121]; break;
                case 2: s_pass_at_stop = pw_stops3[pass_dial_3->unknown_034 - 0x182]; break;
                case 3: s_pass_at_stop = pw_stops4[s_fourth_dial->unknown_034 - 0xc0]; break;
                }
            }
        } else {
            pw_anim_index = sentinel_count(g_25890);
            s_password_state = pw_resume_state;
            s_pw_ticks = 0;
            if ((s_held & 0x2000) || (s_held & 0x8000)) {
                pw_anim_index = 0;
                s_pass_at_stop = 0;
                if (!(obj->unknown_054 & 0x10)) {
                    if (s_held & 0x2000) s_password_state = 9; else s_password_state = 8;
                } else {
                    if (s_held & 0x2000) s_password_state = 8; else s_password_state = 9;
                }
                switch (g_25a28) {
                case 0: play_object_sound(0x311, pass_dial_1, TITLE_SOUND_LINKED); break;
                case 1: play_object_sound(0x311, pass_dial_2, TITLE_SOUND_LINKED); break;
                case 2: play_object_sound(0x311, pass_dial_3, TITLE_SOUND_LINKED); break;
                case 3: play_object_sound(0x311, s_fourth_dial, TITLE_SOUND_LINKED); break;
                }
            }
        }
        break;
    case 18:
        if (g_25950[pw_anim_index] != -1) {
            obj->unknown_034 = g_25950[pw_anim_index] + 0xa6;
            pw_anim_index++;
        } else {
            s_password_state = 0x13;
            obj->unknown_034 = 2;
        }
        break;
    case 19:
        obj->unknown_034++;
        obj->unknown_000 += g_257e8[obj->unknown_034];
        if (obj->unknown_034 == 0x1a) g_25a28++;
        if (obj->unknown_034 == 0x1d) {
            pw_anim_index = 0;
            s_password_state = 4;
            s_pw_ticks = 0;
        }
        break;
    case 10:
        if (g_25950[pw_anim_index] != -1) {
            obj->unknown_034 = g_25950[pw_anim_index] + 0xa6;
            pw_anim_index++;
        } else {
            s_password_state = 0xb;
            obj->unknown_034 = 2;
        }
        break;
    case 11:
        obj->unknown_034++;
        obj->unknown_000 -= g_257e8[obj->unknown_034];
        if (obj->unknown_034 == 0x1a) g_25a28--;
        if (obj->unknown_034 == 0x1d) {
            pw_anim_index = 0;
            s_password_state = 5;
            s_pw_ticks = 0;
        }
        break;
    case 15:
        if (g_25950[pw_anim_index] != -1) {
            obj->unknown_034 = g_25950[pw_anim_index] + 0xa6;
            pw_anim_index++;
        } else {
            s_password_state = 0x10;
            obj->unknown_034 = 0xc;
        }
        break;
    case 16:
        obj->unknown_034++;
        obj->unknown_000 += g_257e8[obj->unknown_034];
        if (obj->unknown_034 == 0x1d) {
            pw_anim_index = 0;
            s_password_state = 0x11;
        }
        break;
    case 17:
        if (g_25860[pw_anim_index] != -1) {
            obj->unknown_034 = g_25860[pw_anim_index] + 0x1c;
            pw_anim_index++;
        } else {
            s_password_state = 5;
            pw_anim_index = 0;
            g_25a28--;
        }
        break;
    case 12:
        if (g_25950[pw_anim_index] != -1) {
            obj->unknown_034 = g_25950[pw_anim_index] + 0xa6;
            pw_anim_index++;
        } else {
            s_password_state = 0xd;
            obj->unknown_034 = 0xc;
        }
        break;
    case 13:
        obj->unknown_034++;
        obj->unknown_000 -= g_257e8[obj->unknown_034];
        if (obj->unknown_034 == 0x1d) {
            pw_anim_index = 0;
            s_password_state = 0xe;
        }
        break;
    case 14:
        obj->unknown_054 &= ~0x10;
        if (g_25878[pw_anim_index] != -1) {
            obj->unknown_034 = g_25878[pw_anim_index] + 0x1c;
            pw_anim_index++;
        } else {
            s_password_state = 4;
            pw_anim_index = 0;
            g_25a28++;
        }
        break;
    case 20:
        ((TitleCtxView *)g_engine_interface.context_004)->byte_012 = 0xff;
        switch (random_limit(5)) {
        case 0: s_pass_speech_ticks = title_0c4d0(7); break;
        case 1: s_pass_speech_ticks = title_0c4d0(0x14); break;
        case 2: s_pass_speech_ticks = title_0c4d0(6); break;
        case 3: s_pass_speech_ticks = title_0c4d0(0x15); break;
        case 4: s_pass_speech_ticks = title_0c4d0(0x13); break;
        }
        s_password_state = 0x16;
        break;
    case 22:
        s_password_state = 0x17;
        break;
    case 23:
        obj->unknown_034 = title_0cc90() + 0x2d;
        s_pass_speech_ticks--;
        if (s_pass_speech_ticks <= 0 && pw_stage != 5) {
            title_0c4f0(1);
            pw_stage = 5;
        }
        break;
    case 24:
        g_menu_result.use_password = 1;
        g_menu_result.level = g_menu_result.decoded;
        switch (g_menu_result.decoded) {
        case 1: s_pass_speech_ticks = title_0c4d0(9); break;
        case 2: s_pass_speech_ticks = title_0c4d0(0xa); break;
        case 3: s_pass_speech_ticks = title_0c4d0(0xc); break;
        case 5: s_pass_speech_ticks = title_0c4d0(0x12); break;
        case 7: s_pass_speech_ticks = title_0c4d0(8); break;
        case 6: s_pass_speech_ticks = title_0c4d0(0xe); break;
        case 8: s_pass_speech_ticks = title_0c4d0(0xf); break;
        case 9: s_pass_speech_ticks = title_0c4d0(0x10); break;
        case 10: s_pass_speech_ticks = title_0c4d0(9); break;
        case 11: s_pass_speech_ticks = title_0c4d0(9); break;
        case 12: s_pass_speech_ticks = title_0c4d0(0x11); break;
        }
        title_016e0(g_25e20, s_pass_speech_ticks);
        pw_step = 0;
        s_password_state = 0x19;
        obj->unknown_034 = 0x33;
    case 25:
        if (s_pass_speech_ticks > 0) {
            s_pass_speech_ticks--;
            obj->unknown_034 = title_0cc90() + 0x3c;
        } else {
            title_0c4e0();
            s_pass_speech_ticks = 0;
        }
        random_limit(0xdebd7);
        switch (pw_step) {
        case 4:
        case 5:
        case 6:
            s_fourth_dial->unknown_04a += title_0d380(((random_limit(0x18) - 0xc) << 16) + s_fourth_dial->unknown_000,
                                                s_fourth_dial->unknown_004 - (random_limit(0xc) << 16));
            s_fourth_dial->unknown_034++;
            if (s_fourth_dial->unknown_034 >= 0x11c) s_fourth_dial->unknown_034 = 0xc4;
        case 3:
            pass_dial_3->unknown_04a += title_0d380(((random_limit(0x18) - 0xc) << 16) + pass_dial_3->unknown_000,
                                                pass_dial_3->unknown_004 - (random_limit(0xc) << 16));
            pass_dial_3->unknown_034++;
            if (pass_dial_3->unknown_034 >= 0x1de) pass_dial_3->unknown_034 = 0x186;
        case 2:
            pass_dial_2->unknown_04a += title_0d380(((random_limit(0x18) - 0xc) << 16) + pass_dial_2->unknown_000,
                                                pass_dial_2->unknown_004 - (random_limit(0xc) << 16));
            pass_dial_2->unknown_034++;
            if (pass_dial_2->unknown_034 >= 0x17d) pass_dial_2->unknown_034 = 0x125;
        case 1:
            pass_dial_1->unknown_04a += title_0d380(((random_limit(0x18) - 0xc) << 16) + pass_dial_1->unknown_000,
                                                pass_dial_1->unknown_004 - (random_limit(0xc) << 16));
            pass_dial_1->unknown_034++;
            if (pass_dial_1->unknown_034 >= 0x23f) pass_dial_1->unknown_034 = 0x1e7;
            pass_dial_1->unknown_04a += (0x80 - pass_dial_1->unknown_04a) >> 1;
            pass_dial_2->unknown_04a += (0x80 - pass_dial_2->unknown_04a) >> 1;
            pass_dial_3->unknown_04a += (0x80 - pass_dial_3->unknown_04a) >> 1;
            s_fourth_dial->unknown_04a += (0x80 - s_fourth_dial->unknown_04a) >> 1;
        }
        s3 = ((short *)g_engine_interface.data_014)[((s_pw_ticks - 4) * 256) & 0xfff] << 3;
        s2 = ((short *)g_engine_interface.data_014)[((s_pw_ticks - 8) * 256) & 0xfff] << 3;
        s1 = ((short *)g_engine_interface.data_014)[((s_pw_ticks + 4) * 256) & 0xfff] << 3;
        s0 = ((short *)g_engine_interface.data_014)[(s_pw_ticks * 256) & 0xfff] << 3;
        switch (pw_step) {
        case 5:
        case 6:
            s_fourth_dial->unknown_004 -= s3;
            pass_dial_3->unknown_004 -= s2;
            pass_dial_2->unknown_004 -= s1;
            pass_dial_1->unknown_004 -= s0;
            break;
        case 4:
            pass_dial_3->unknown_004 -= s2;
            pass_dial_2->unknown_004 -= s1;
            pass_dial_1->unknown_004 -= s0;
            if (s_pw_ticks < 0x10) s_fourth_dial->unknown_004 -= s_pw_ticks << 12;
            else s_fourth_dial->unknown_004 -= s3;
            break;
        case 3:
            pass_dial_2->unknown_004 -= s1;
            pass_dial_1->unknown_004 -= s0;
            if (s_pw_ticks < 0x10) pass_dial_3->unknown_004 -= s_pw_ticks << 12;
            else pass_dial_3->unknown_004 -= s2;
            break;
        case 2:
            pass_dial_1->unknown_004 -= s0;
            if (s_pw_ticks < 0x10) pass_dial_2->unknown_004 -= s_pw_ticks << 12;
            else pass_dial_2->unknown_004 -= s1;
            break;
        case 1:
            if (s_pw_ticks < 0x10) pass_dial_1->unknown_004 -= s_pw_ticks << 12;
            else pass_dial_1->unknown_004 -= s0;
            break;
        }
        switch (pw_step) {
        case 0:
            idx = title_0cce0();
            if (idx != -1) {
                s_password_sprite_list[idx] = title_17ad0(0, 0, 0, 0x2008, 0);
                s_password_sprite_list[idx]->unknown_000 = pass_dial_1->unknown_000;
                s_password_sprite_list[idx]->unknown_004 = pass_dial_1->unknown_004 - 0x100000;
            }
            pw_step = 1;
            s_pw_ticks = 0;
            play_object_sound(0x316, pass_dial_1, TITLE_SOUND_LINKED);
            break;
        case 1:
            s_pw_ticks++;
            if (s_pw_ticks > 0x20) {
                idx = title_0cce0();
                if (idx != -1) {
                    s_password_sprite_list[idx] = title_17ad0(0, 0, 0, 0x2008, 0);
                    s_password_sprite_list[idx]->unknown_000 = pass_dial_2->unknown_000;
                    s_password_sprite_list[idx]->unknown_004 = pass_dial_2->unknown_004 - 0x100000;
                }
                pw_step = 2;
                s_pw_ticks = 0;
                play_object_sound(0x316, pass_dial_2, TITLE_SOUND_LINKED);
            }
            break;
        case 2:
            s_pw_ticks++;
            if (s_pw_ticks > 0x20) {
                idx = title_0cce0();
                if (idx != -1) {
                    s_password_sprite_list[idx] = title_17ad0(0, 0, 0, 0x2008, 0);
                    s_password_sprite_list[idx]->unknown_000 = pass_dial_3->unknown_000;
                    s_password_sprite_list[idx]->unknown_004 = pass_dial_3->unknown_004 - 0x100000;
                }
                pw_step = 3;
                s_pw_ticks = 0;
                play_object_sound(0x316, pass_dial_3, TITLE_SOUND_LINKED);
            }
            break;
        case 3:
            s_pw_ticks++;
            if (s_pw_ticks > 0x20) {
                idx = title_0cce0();
                if (idx != -1) {
                    s_password_sprite_list[idx] = title_17ad0(0, 0, 0, 0x2008, 0);
                    s_password_sprite_list[idx]->unknown_000 = s_fourth_dial->unknown_000;
                    s_password_sprite_list[idx]->unknown_004 = s_fourth_dial->unknown_004 - 0x100000;
                }
                pw_step = 4;
                s_pw_ticks = 0;
                play_object_sound(0x316, s_fourth_dial, TITLE_SOUND_LINKED);
            }
            break;
        case 4:
            s_pw_ticks++;
            if (s_pass_speech_ticks <= 0 && s_pw_ticks >= 0x30) {
                title_0c4e0();
                s_pass_speech_ticks = 0;
                pw_step = 5;
                s_pw_ticks = 0;
            }
            break;
        case 5:
            s_pw_ticks++;
            s_pw_image = 0;
            title_0c450(&s_pw_image, 0x15000, 0);
            switch (g_menu_result.decoded) {
            case 1: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV1], 0, s_pw_image, 0x14312); break;
            case 2: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV2], 0, s_pw_image, 0x14312); break;
            case 3: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV3], 0, s_pw_image, 0x14312); break;
            case 5: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV4], 0, s_pw_image, 0x14312); break;
            case 6: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV6], 0, s_pw_image, 0x14312); break;
            case 7: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV7], 0, s_pw_image, 0x14312); break;
            case 8: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV8], 0, s_pw_image, 0x14312); break;
            case 9: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV9], 0, s_pw_image, 0x14312); break;
            case 10: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV10], 0, s_pw_image, 0x14312); break;
            case 11: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV11], 0, s_pw_image, 0x14312); break;
            case 12: title_0c2a0(g_29128, g_sequence_files[TITLE_SEQ_PSWD_LEV12], 0, s_pw_image, 0x14312); break;
            }
            pw_step = 6;
            break;
        case 6:
            s_pw_ticks++;
            if (g_engine_interface.context_004->mode_09c == 0) {
                switch (g_menu_result.decoded) {
                case 1: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV1]); break;
                case 2: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV2]); break;
                case 3: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV3]); break;
                case 5: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV4]); break;
                case 6: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV6]); break;
                case 7: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV7]); break;
                case 8: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV8]); break;
                case 9: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV9]); break;
                case 10: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV10]); break;
                case 11: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV11]); break;
                case 12: title_0c990(0, (int)g_sequence_files[TITLE_SEQ_PSWD_LEV12]); break;
                }
                title_01dd0(s_pw_image);
                title_0c8b0(s_pw_image + 0x312, 2, 0, 0x140, 0x100, 0xa0, 0x100);
                title_0c6d0(0);
                title_0c330(s_pw_image);
                pass_dial_1->unknown_04a = 0xff;
                pass_dial_1->unknown_054 |= 5;
                pass_dial_2->unknown_04a = 0xff;
                pass_dial_2->unknown_054 |= 5;
                pass_dial_3->unknown_04a = 0xff;
                pass_dial_3->unknown_054 |= 5;
                s_fourth_dial->unknown_04a = 0xff;
                s_fourth_dial->unknown_054 |= 5;
                pw_stage = 2;
                pw_step = 7;
                s_pw_ticks = 0;
            }
            break;
        case 7:
            s_pw_ticks++;
            if (s_pw_ticks > 0x3c) pw_stage = 4;
            break;
        }
        break;
    }
}

void title_0f460(TitleProc *out)
{
    s_held = (unsigned short)((ScreenContext *)g_engine_interface.context_004)->cursor_5c;
    g_2a250 = (unsigned short)((ScreenContext *)g_engine_interface.context_004)->cursor_5e;

    switch (out->state_04) {
    case 1:
        switch (pw_stage) {
        case 0:
            title_01de0(0x140, 0, s_pw_brightness, 0, 0);
            title_01de0(0x140, 0x100, s_pw_brightness - (s_pw_brightness >> 1), 1, 0x4fe);
            if (g_29f98 == 0) {
                if (s_pw_brightness < 0x80) {
                    s_pw_brightness = s_pw_brightness + 0x10;
                } else {
                    s_pw_brightness = 0x80;
                    pw_stage = 1;
                }
                s_fourth_dial->unknown_04a = s_pw_brightness;
                pass_dial_3->unknown_04a = s_pw_brightness;
                pass_dial_2->unknown_04a = s_pw_brightness;
                pass_dial_1->unknown_04a = s_pw_brightness;
                password_offset_sprite->unknown_04a = s_pw_brightness;
                pw_main_sprite->unknown_04a = s_pw_brightness;
                s_pw_actor->unknown_04a = s_pw_brightness;
            }
            break;
        case 1:
            title_01de0(0x140, 0, 0x80, 0, 0);
            title_01de0(0x140, 0x100, 0x40, 1, 0x4fe);
            break;
        case 2:
            title_01de0(0x140, 0, s_pw_brightness, 0, 0);
            title_01de0(0x140, 0x100, s_pw_brightness - (s_pw_brightness >> 1), 1, 0x4fe);
            pw_stage = 3;
            password_grid_shade = 0;
            s_pw_brightness = 0x80;
            break;
        case 3:
            title_01de0(0x140, 0, s_pw_brightness, 0, 0);
            title_01de0(0x140, 0x100, s_pw_brightness - (s_pw_brightness >> 1), 1, 0x4fe);
            title_025c0(password_grid_shade, 1);
            title_02860();
            if (g_29f98 == 0) {
                s_pw_actor->unknown_054 |= 5;
                s_fourth_dial->unknown_04a = s_pw_brightness;
                pass_dial_3->unknown_04a = s_pw_brightness;
                pass_dial_2->unknown_04a = s_pw_brightness;
                pass_dial_1->unknown_04a = s_pw_brightness;
                s_pw_actor->unknown_04a = s_pw_brightness;
                pw_main_sprite->unknown_04a = s_pw_brightness;
                password_offset_sprite->unknown_04a = s_pw_brightness;
                if (s_pw_brightness > 0) {
                    s_pw_brightness = s_pw_brightness - 0x10;
                }
                if (password_grid_shade < 0x80) {
                    password_grid_shade = password_grid_shade + 0x10;
                } else {
                    pw_main_sprite->unknown_054 &= 0x7fffffff;
                    password_offset_sprite->unknown_054 &= 0x7fffffff;
                    s_pw_actor->unknown_054 &= 0x7fffffff;
                    pass_dial_1->unknown_054 &= 0x7fffffff;
                    pass_dial_2->unknown_054 &= 0x7fffffff;
                    pass_dial_3->unknown_054 &= 0x7fffffff;
                    s_fourth_dial->unknown_054 &= 0x7fffffff;
                }
            }
            break;
        case 4:
            title_0c4f0(1);
            title_025c0(password_grid_shade, 1);
            title_02860();
            if (g_29f98 == 0) {
                if (password_grid_shade > 0) {
                    password_grid_shade = password_grid_shade - 4;
                } else {
                    out->state_04 = 10;
                    out->delay_08 = 1;
                    return;
                }
            }
            break;
        case 5:
            title_01de0(0x140, 0, s_pw_brightness, 0, 0);
            title_01de0(0x140, 0x100, s_pw_brightness - (s_pw_brightness >> 1), 1, 0x4fe);
            if (g_29f98 == 0) {
                if (s_pw_brightness > 0) {
                    s_pw_brightness = s_pw_brightness - 8;
                    s_fourth_dial->unknown_04a = s_pw_brightness;
                    pass_dial_3->unknown_04a = s_pw_brightness;
                    pass_dial_2->unknown_04a = s_pw_brightness;
                    pass_dial_1->unknown_04a = s_pw_brightness;
                    password_offset_sprite->unknown_04a = s_pw_brightness;
                    pw_main_sprite->unknown_04a = s_pw_brightness;
                    s_pw_actor->unknown_04a = s_pw_brightness;
                } else {
                    s_pw_brightness = 0;
                    out->state_04 = 10;
                    out->delay_08 = 1;
                    return;
                }
            }
            break;
        }
        if (s_held == 0) {
            s_pw_input_delay = 0;
        }
        if (s_pw_input_delay == 0) {
            if ((s_held & 0x1000) && pw_stage != 5) {
                title_054f0(0x303, 0);
                title_0c4e0();
                s_pass_speech_ticks = 0;
                title_0c4f0(1);
                pw_stage = 5;
            }
        } else {
            s_pw_input_delay = s_pw_input_delay - 1;
        }
        out->state_04 = 1;
        out->delay_08 = 1;
        return;
    case 10:
        title_0c5a0();
        title_0c4e0();
        s_pass_speech_ticks = 0;
        title_05bc0(0x303);
        {
            int i;
            for (i = 0; i < 64; i++) {
                if (s_password_sprite_list[i] != 0) {
                    release_actor(s_password_sprite_list[i]);
                    s_password_sprite_list[i] = 0;
                }
            }
        }
        if (pw_main_sprite != 0) {
            release_actor(pw_main_sprite);
            pw_main_sprite = 0;
        }
        if (password_offset_sprite != 0) {
            release_actor(password_offset_sprite);
            password_offset_sprite = 0;
        }
        if (pass_dial_1 != 0) {
            release_actor(pass_dial_1);
            pass_dial_1 = 0;
        }
        if (pass_dial_2 != 0) {
            release_actor(pass_dial_2);
            pass_dial_2 = 0;
        }
        if (pass_dial_3 != 0) {
            release_actor(pass_dial_3);
            pass_dial_3 = 0;
        }
        if (s_fourth_dial != 0) {
            release_actor(s_fourth_dial);
            s_fourth_dial = 0;
        }
        if (s_pw_actor != 0) {
            release_actor(s_pw_actor);
            s_pw_actor = 0;
        }
        title_02350();
        title_04ea0(3);
        out->state_04 = 0xfffe;
        out->delay_08 = 1;
        return;
    case 0xffff:
        title_0c920(0x3e9);
        title_0c920(0x3ea);
        title_0c920(0x3eb);
        title_0c920(0x3ec);
        title_0c920(0x3ed);
        title_0c920(0x3e8);
        title_0c920(0x3ef);
        title_0c920(0x3fc);
        title_0c920(0x3ee);
        title_0c920(0x3fd);
        title_0c920(0x3fb);
        title_0c920(0x3f1);
        title_0c920(0x3f2);
        title_0c920(0x3f4);
        title_0c920(0x3fa);
        title_0c920(0x3f0);
        title_0c920(0x3f6);
        title_0c920(0x3f7);
        title_0c920(0x3f8);
        title_0c920(0x3f1);
        title_0c920(0x3f9);
        title_0c9c0(0x1000, 0x4000);
        title_0c990(-5, 0);
        pw_stops1[8] = 1;
        pw_stops1[16] = 1;
        pw_stops1[24] = 1;
        pw_stops1[32] = 1;
        pw_stops1[40] = 1;
        pw_stops1[48] = 1;
        pw_stops1[56] = 1;
        pw_stops1[64] = 1;
        pw_stops1[72] = 1;
        pw_stops1[80] = 1;
        pw_stops1[89] = 1;
        pw_stops2[8] = 1;
        pw_stops2[16] = 1;
        pw_stops2[24] = 1;
        pw_stops2[32] = 1;
        pw_stops2[40] = 1;
        pw_stops2[48] = 1;
        pw_stops2[56] = 1;
        pw_stops2[65] = 1;
        pw_stops2[73] = 1;
        pw_stops2[81] = 1;
        pw_stops2[89] = 1;
        pw_stops3[8] = 1;
        pw_stops3[16] = 1;
        pw_stops3[24] = 1;
        pw_stops3[32] = 1;
        pw_stops3[40] = 1;
        pw_stops3[48] = 1;
        pw_stops3[56] = 1;
        pw_stops3[64] = 1;
        pw_stops3[72] = 1;
        pw_stops3[81] = 1;
        pw_stops3[89] = 1;
        pw_stops4[8] = 1;
        pw_stops4[16] = 1;
        pw_stops4[24] = 1;
        pw_stops4[32] = 1;
        pw_stops4[40] = 1;
        pw_stops4[48] = 1;
        pw_stops4[56] = 1;
        pw_stops4[64] = 1;
        pw_stops4[72] = 1;
        pw_stops4[80] = 1;
        pw_stops4[89] = 1;
        s_code_100 = 0;
        pw_code_102 = 0;
        s_pw_code104_seen = 0;
        g_engine_interface.context_004->unknown_048 = 0x13546547;
        g_engine_interface.context_004->unknown_04c = 0xecab9ab8;
        memset(s_password_sprite_list, 0, sizeof(s_password_sprite_list));
        password_unknown_2a3a8 = 0;
        s_pw_input_delay = 0xf;
        title_0c560(0, 1);
        title_1d790(1);
        s_pw_image = 0;
        title_0c450(&s_pw_image, 0x29000, 0);
        title_0c3f0(g_29128, g_sequence_files[TITLE_SEQ_PSWD], s_pw_image, 0x14312);
        memset((void *)(s_pw_image + 0x14312), 0, 0x14312);
        title_01dd0(s_pw_image);
        title_0c8b0(s_pw_image + 0x312, 2, 0, 0x140, 0, 0xa0, 0x100);
        title_0c6d0(0);
        title_01dd0(s_pw_image + 0x14312);
        title_0c8b0(s_pw_image + 0x14624, 2, 0, 0x140, 0x100, 0xa0, 0x100);
        title_0c6d0(0);
        title_0c330(s_pw_image);
        title_04b70(3, 0);
        title_0cf00();
        title_023c0(0x140, 0x100);
        pw_stage = 0;
        s_pw_brightness = 0;
        password_grid_shade = 0;
        break;
    case 0xfffe:
        title_0c930(0x3e9);
        title_0c930(0x3ea);
        title_0c930(0x3eb);
        title_0c930(0x3ec);
        title_0c930(0x3ed);
        title_0c930(0x3e8);
        title_0c930(0x3ef);
        title_0c930(0x3fc);
        title_0c930(0x3ee);
        title_0c930(0x3fd);
        title_0c930(0x3fb);
        title_0c930(0x3f1);
        title_0c930(0x3f2);
        title_0c930(0x3f4);
        title_0c930(0x3fa);
        title_0c930(0x3f0);
        title_0c930(0x3f6);
        title_0c930(0x3f7);
        title_0c930(0x3f8);
        title_0c930(0x3f1);
        title_0c930(0x3f9);
        title_0c9c0(0, 0);
        title_0c4e0();
        s_pass_speech_ticks = 0;
        title_05e90(title_07510, 0);
        title_05f10(out);
        return;
    default:
        return;
    }
    out->state_04 = 1;
    out->delay_08 = 1;
}
