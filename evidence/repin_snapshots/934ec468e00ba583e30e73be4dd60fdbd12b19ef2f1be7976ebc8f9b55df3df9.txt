/* Original PsyQ types, with PC spellings and the witnessed 32-bit pointer ABI. */
typedef void (*ActorCallback)(void *);
typedef struct TypeFill { void *Atable, *Aux1Ptr, *Aux2Ptr; unsigned short Dbase; } TypeFill;
typedef struct TypeSFill { void *Atable; short Athing; unsigned short Dbase; } TypeSFill;
typedef struct NasJump { ActorCallback init, preanim, postanim; } NasJump;
typedef struct SpasJump { ActorCallback init, handler; } SpasJump;
typedef struct NasSpec { long *(*contour)(void *); } NasSpec;
typedef struct NasFink { ActorCallback fink; } NasFink;
typedef struct SpecJump { ActorCallback special; } SpecJump;
typedef struct LupTrig { short Xpos, Ypos, Zpos; unsigned short status, Type; } LupTrig;
typedef struct NasMetrics {
    unsigned short LEVEL, TNas, TSpas, TTas, FNas, FSpas, FTas, LNas, LSpas, LTas, SpLMax, SpLNum;
    TypeFill *NFill; NasJump *NProc; TypeSFill *SFill; SpasJump *SProc;
    TypeSFill *TFill; SpasJump *TProc; NasSpec *NSpec; NasFink *NFink;
    SpecJump *SPJump; void *SXJump; LupTrig *LUPTab; unsigned short *SpecBits;
} NasMetrics;
typedef char config_metrics_size[sizeof(NasMetrics)==72?1:-1];
typedef char config_fill_size[sizeof(TypeFill)==16?1:-1];
typedef char config_small_fill_size[sizeof(TypeSFill)==8?1:-1];
typedef char config_lup_size[sizeof(LupTrig)==10?1:-1];

extern TypeFill g_eng3_config_338b8[74];
extern NasJump g_eng3_config_33d58[74];
extern TypeSFill g_eng3_config_340d0[52];
extern SpasJump g_eng3_config_34270[52];
extern TypeSFill g_eng3_config_34410[64];
extern SpasJump g_eng3_config_34610[64];
extern NasSpec g_eng3_config_34810[6];
extern NasFink g_eng3_config_34828[10];
extern SpecJump g_eng3_config_34850[6];
extern LupTrig g_eng3_config_34868[102];
extern unsigned short g_eng3_config_34c68[408];
extern TypeFill g_eng3_config_35e10[77];
extern NasJump g_eng3_config_362e0[77];
extern TypeSFill g_eng3_config_36680[48];
extern SpasJump g_eng3_config_36800[48];
extern TypeSFill g_eng3_config_36980[64];
extern SpasJump g_eng3_config_36b80[64];
extern NasSpec g_eng3_config_36d80[6];
extern NasFink g_eng3_config_36d98[6];
extern SpecJump g_eng3_config_36db0[6];
extern LupTrig g_eng3_config_36dc8[100];
extern unsigned short g_eng3_config_371b0[512];
extern TypeFill g_eng3_config_3a158[74];
extern NasJump g_eng3_config_3a5f8[74];
extern TypeSFill g_eng3_config_3a970[44];
extern SpasJump g_eng3_config_3aad0[44];
extern TypeSFill g_eng3_config_3ac30[64];
extern SpasJump g_eng3_config_3ae30[64];
extern NasSpec g_eng3_config_3b030[6];
extern NasFink g_eng3_config_3b048[10];
extern SpecJump g_eng3_config_3b070[6];
extern LupTrig g_eng3_config_3b088[78];
extern unsigned short g_eng3_config_3b398[692];
NasMetrics g_26980[4] = {
    { 2, 85, 145, 68, 17, 1, 15, 85, 145, 68, 50, 15, g_eng3_config_35e10, g_eng3_config_362e0, g_eng3_config_36680, g_eng3_config_36800, g_eng3_config_36980, g_eng3_config_36b80, g_eng3_config_36d80, g_eng3_config_36d98, g_eng3_config_36db0, 0, g_eng3_config_36dc8, g_eng3_config_371b0 },
    { 8, 107, 140, 50, 17, 2, 11, 107, 140, 50, 20, 15, g_eng3_config_338b8, g_eng3_config_33d58, g_eng3_config_340d0, g_eng3_config_34270, g_eng3_config_34410, g_eng3_config_34610, g_eng3_config_34810, g_eng3_config_34828, g_eng3_config_34850, 0, g_eng3_config_34868, g_eng3_config_34c68 },
    { 10, 207, 160, 88, 17, 1, 11, 207, 160, 88, 30, 4, g_eng3_config_3a158, g_eng3_config_3a5f8, g_eng3_config_3a970, g_eng3_config_3aad0, g_eng3_config_3ac30, g_eng3_config_3ae30, g_eng3_config_3b030, g_eng3_config_3b048, g_eng3_config_3b070, 0, g_eng3_config_3b088, g_eng3_config_3b398 },
    { 999, 10, 10, 10, 2, 2, 2, 10, 10, 10, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 },
};
