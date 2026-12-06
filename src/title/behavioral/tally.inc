/* Behavioral context and typed external bindings needed by title_1c500.
   Field offsets/signedness are copied from candidates/w1c500b/best.body.c;
   this declares dependencies only and creates no storage. */
typedef struct TallyState {
    signed char level_000;
    unsigned char unknown_001[0x0b];
    signed char unknown_00c;
    signed char unknown_00d;
    signed char unknown_00e;
    unsigned char unknown_00f;
    unsigned char unknown_010;
    unsigned char unknown_011;
    unsigned char unknown_012[2];
    unsigned short unknown_014;
    unsigned short unknown_016;
    unsigned short unknown_018;
    unsigned short unknown_01a;
    unsigned short unknown_01c;
    unsigned char unknown_01e[0x12];
    unsigned long flags_030;
} TallyState;

#define TS ((TallyState *)g_engine_interface.context_004)

/* Tally-only state absent from the previously recovered u197f0 declarations;
   candidate provenance and the target unit's native private BSS support these. */
static int g_2afc0;
static int g_2b1d4;
static int g_2b088;
static int g_2b310;
static int g_2afd8;
static int g_2b314;

extern int g_2b36c;       /* external cell; provider/ownership is not inferred here */
extern int g_25a30[];     /* existing 42x6 table in u0cc90; no extra row is defined */
extern char g_29128[];    /* shared loader buffer, defined by r01000.c */
extern char *g_screen_files[]; /* title_files.c / title_files.h provider */

void title_102f0(TitleProc *self);
void title_164b0(TitleProc *self);
