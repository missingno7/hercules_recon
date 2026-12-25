/* Rows of the per-level actor table (g_26980): original PsyQ types, with PC spellings and the
 * witnessed 32-bit pointer ABI. Every module has its own rows. */
#ifndef SHARED_OBJECT_CONFIG_TYPES_H
#define SHARED_OBJECT_CONFIG_TYPES_H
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
#endif
