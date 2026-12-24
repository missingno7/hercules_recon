/* Behavioral source for TITLE.DLL 0x164b0. Source-unit ownership remains provisional;
   its four private cells are native BSS 0x2ace0..0x2acec. */
#include "../title_engine.h"
#include "../title_files.h"
#include "../title_screen.h"

typedef struct TitlePadMap {
    unsigned short button[8];
} TitlePadMap;

/* Game-state view of g_engine_interface.context_004 (offsets observed in 0x164b0). */
typedef struct TitleGameState {
    char level_000;
    unsigned char unknown_001[3 - 1];
    unsigned char unknown_003;
    unsigned char unknown_004;
    unsigned char unknown_005;
    unsigned char unknown_006;
    unsigned char unknown_007;
    unsigned char unknown_008;
    unsigned char unknown_009[0xb - 9];
    unsigned char unknown_00b;
    unsigned char unknown_00c;
    unsigned char unknown_00d;
    unsigned char unknown_00e;
    unsigned char unknown_00f;
    unsigned char unknown_010;
    unsigned char unknown_011;
    unsigned char unknown_012;
    unsigned char unknown_013;
    short unknown_014;
    short unknown_016;
    short unknown_018;
    short unknown_01a;
    short unknown_01c;
    unsigned char unknown_01e[0x30 - 0x1e];
    unsigned long flags_030;
    unsigned char unknown_034[0x6c - 0x34];
    TitlePadMap pad_06c;
    unsigned char unknown_07c[0x128 - 0x7c];
    unsigned char unknown_128;
    unsigned char unknown_129[0x138 - 0x129];
    unsigned short unknown_138;
} TitleGameState;

#define GS ((TitleGameState *)g_engine_interface.context_004)

/* Private loader-zero cells observed at RVAs 0x2ace0..0x2acef. */
static int g_2ace0, g_2ace4, g_2ace8, g_2acec;


extern int g_2bb30;
extern int g_2bb34;
extern int g_2bb38;
extern int g_2b370;
extern char g_29128[];
extern int g_26068[14];
extern TitlePadMap g_254e8[4];

int rand();
void title_01dd0();
void title_01de0(int a0, int a1, int a2, int a3, int a4);
void title_02a20(void);
void title_02a80(void);
void title_05c60(int a);
void title_05db0(void (*fn)(TitleProc *), int a, int b, int c);
int title_06350(int a);
int title_09980(int a, int b);
int title_0c280(char *a, char *b);
void title_0c320(void);
void title_0c330(void *p);
void title_0c370(int a, int b, int c, int d, int e);
int title_0c3f0(char *a, char *name, char *c, int d);
void title_0c410(int a, int b);
void title_0c430(int a, int b);
void title_0c450(void **out, int size, int flags);
void title_0c500(int a, int b);
void title_0c540(int a);
void title_0c5a0(void);
void title_0c5c0(void);
void title_0c6d0(int a);
void title_0c890(unsigned short *rect, int value);
void title_0c8b0(char *a0, int a1, int a2, int a3, int a4, int a5, int a6);
void title_0c990(int a, int b);
void title_0cc80(void (*callback)(void));
void title_16300(void);
void title_16470(void);

void title_01a70(TitleProc *self);
void title_07510(TitleProc *self);
void title_102f0(TitleProc *self);
void title_10670(TitleProc *self);
void title_109f0(TitleProc *self);
void title_12280(TitleProc *self);
void title_128e0(TitleProc *self);
void title_12e90(TitleProc *self);
void title_13500(TitleProc *self);
void title_13ba0(TitleProc *self);
void title_14300(TitleProc *self);
void title_14970(TitleProc *self);
void title_14ff0(TitleProc *self);
void title_15650(TitleProc *self);
void title_15cb0(TitleProc *self);
void title_1c500(TitleProc *self);
