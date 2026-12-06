/* Behavioral append for the original 0x9a40..0xc1f0 TITLE unit.
   State, tables, callbacks and control flow are shared with the existing unit. */
#include "title_slots.h"
#include "title_files.h"

/* Additional file-private state shared by the animation and options handlers. */
static int g_2a1b4;
static int g_2a1bc;
static TitleObject *g_2a1c8;
static TitleObject *g_2a1cc;
static TitleObject *g_2a1d0;
static TitleObject *g_2a1d4;
static TitleObject *g_2a1dc;
static int g_2a1e4;
static int g_2a1ec;
static TitleObject *g_2a1f4;
static TitleObject *g_2a1f8;
static TitleObject *g_2a1fc;
static TitleObject *g_2a200;
static TitleObject *g_2a204;
static int g_2a20c;
static int g_2a210;
static int g_2a214;
static int g_2a218;
static TitleObject *g_2a21c;
static int g_2a224;
static TitleObject *g_2a228;
static TitleObject *g_2a22c;
static TitleObject *g_2a230;
static TitleObject *g_2a234;
static int g_2a240;
static int g_2a1c0;
static int g_2a1d8;
static int g_2a1f0;

/* The screen view follows context offsets observed by the original handler. */
typedef struct TitleOptionsView {
    unsigned char unknown_000[0xb];
    char byte_00b;                   /* 2..4 */
    unsigned char unknown_00c[0xe - 0xc];
    char byte_00e;                   /* 0..2 */
    unsigned char unknown_00f[0x6c - 0xf];
    TitlePadMap pad_06c;             /* active pad mapping */
    unsigned char unknown_07c[0x1b0c - 0x7c];
    unsigned long volume_1b0c;       /* 0..0xff */
    unsigned long volume_1b10;       /* 0..0xff */
    unsigned char unknown_1b14[0x1b24 - 0x1b14];
    unsigned long unknown_1b24;      /* stereo mode */
} TitleOptionsView;


extern int g_29f98;
extern char g_29128[];
TitleObject *title_17ad0(int a, int b, int c, int d, int e);
int title_016e0(const char *format, ...);
void title_01dd0();
void title_028c0(int a0, int a1, int a2, int a3, int a4, int a5, int a6, int a7, int a8, int a9, int a10);
void title_04b50(int a);
int title_04d80(int idx, int key);
void title_04ea0(int a);
void title_054f0(int a, TitleObject *b);
void title_05bc0(unsigned short id);
void title_05e90(void (*fn)(TitleProc *), unsigned long arg);
void title_05f10(TitleProc *target);
void title_07510(TitleProc *self);
void title_0c2e0(void);
int title_0c330(int value);
int title_0c3f0(char *archive, char *name, int destination, int size);
int title_0c450(int *out, int size, int flags);
int title_0c580(int a, int b);
void title_0c5a0(void);
int title_0c6d0(int a);
int title_0c8b0(int a0, int a1, int a2, int a3, int a4, int a5, int a6);
void title_1d790(int a);

/* title_09a40 draft from candidates/h9a40/base.c; ordinary C behavior reconstruction. */



/* title_09c90 draft from candidates/wr4/pi_9c90_110.c; ordinary C behavior reconstruction. */



/* title_0a020 draft from candidates/wr4/pi_a020_11.c; ordinary C behavior reconstruction. */



/* title_0a450 draft from candidates/wa450/u09a40_ctx.c; ordinary C behavior reconstruction. */
