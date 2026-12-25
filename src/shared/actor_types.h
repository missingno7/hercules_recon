#ifndef HERCULES_ACTOR_TYPES_H
#define HERCULES_ACTOR_TYPES_H
/* Actor records and level tables of the engine. Type names, member names, order and widths are the original ones: the
 * USA v1.0 PlayStation disc still holds their PsyQ debug records (evidence/psx_ov10_sym_types_2026_11_25.h), and the
 * PC code uses the same offsets and widths. Not in those records: the first 0x1c bytes of NStype (taken from its two
 * shorter siblings) and the member names of the collision box. SVECTOR and VECTOR are the PsyQ names of the two vector
 * records. Angle is an SVECTOR in the debug records; ENG1 0x28aa0 reads it as plain members. */

typedef struct SVECTOR { short vx, vy, vz, pad; } SVECTOR;
typedef struct VECTOR { long vx, vy, vz, pad; } VECTOR;
typedef struct CollisionBox { short min_x, min_y, min_z, max_x, max_y, max_z; } CollisionBox;

typedef struct NStype NStype;
typedef struct SPtype SPtype;
typedef struct TStype TStype;

/* Normal actor (pool NAS). */
struct NStype {
    long Xpos, Ypos, Zpos;                                      /* 000 */
    SVECTOR Vec, XYZOffset;                                     /* 00c */
    unsigned char Palette, SysPal, PALIndex, pFlag;             /* 01c */
    unsigned char Container, StepRate2, Dbase, SpecialFX;       /* 020 */
    unsigned char Ambience, Failure;                            /* 024 */
    short ClipOffset, ShadowYoffs;                              /* 026 */
    unsigned short NAStatus, Light;                             /* 02a */
    unsigned short Type;                                        /* 02e: 0 = free slot */
    short Aspeed, Aindex;                                       /* 030 */
    unsigned short Frame, SubFrame, CurMap;                     /* 034 */
    unsigned short Scale, ScaleY, ScaleZ;                       /* 03a */
    unsigned short LastFrame, LastSubFrame, LastDbase;          /* 040 */
    unsigned short VRAMindex, VRAMindexSub, FadeLevel;          /* 046 */
    long StepRate;                                              /* 04c */
    unsigned long Class, pCtrl;                                 /* 050 */
    void *Trigger;                                              /* 058: byte offset in the trigger list of CurMap */
    void *Shadow;                                               /* 05c */
    TStype *Extra;                                              /* 060 */
    void *Atable, *Tag, *SFX;                                   /* 064 */
    short AngleX, AngleY, AngleZ, AnglePad;                     /* 070 */
    VECTOR Lvtr;                                                /* 078 */
    CollisionBox DefCol;                                        /* 088 */
    unsigned char Xdir, Ydir, Zdir, Boomshanka;                 /* 094 */
    short Zmove, Bumblesprout;                                  /* 098 */
    long Old_Xpos, Old_Ypos, Old_Zpos;                          /* 09c */
    long XvelActing, XmaxActing, XaccActing, XdecActing;        /* 0a8 */
    long YvelActing, YmaxActing, YaccActing, YdecActing;        /* 0b8 */
    long ZvelActing, ZmaxActing, ZaccActing, ZdecActing;        /* 0c8 */
    long Xaim, Yaim, Zaim;                                      /* 0d8 */
    NStype *PlParent, *PlChild;                                 /* 0e4 */
    unsigned char Immunity, WeaponLog;                          /* 0ec */
    short Strength;                                             /* 0ee */
    long Ptable, Pindex, Pspeed;                                /* 0f0 */
    long YvelReacting, YmaxReacting, YaccReacting;              /* 0fc */
    long Special1, Special2;                                    /* 108 */
    void *Aux1Ptr;                                              /* 110 */
    short Aux1Index, Aux1Count;
    void *Aux2Ptr;                                              /* 118 */
    short Aux2Index, Aux2Count;
    void *Aux3Ptr;                                              /* 120 */
    short Aux3Index, Aux3Count;
    void *Extension;                                            /* 128 */
    NStype *Parent, *Child;                                     /* 12c */
};

/* Special actor (pool SPAS): the first 0xec bytes of a normal actor. */
struct SPtype {
    long Xpos, Ypos, Zpos;                                      /* 000 */
    SVECTOR Vec, XYZOffset;                                     /* 00c */
    unsigned char Palette, SysPal, PALIndex, pFlag;             /* 01c */
    unsigned char Container, StepRate2, Dbase, SpecialFX;       /* 020 */
    unsigned char Ambience, Failure;                            /* 024 */
    short ClipOffset, ShadowYoffs;                              /* 026 */
    unsigned short NAStatus, Light;                             /* 02a */
    unsigned short Type;                                        /* 02e: 0 = free slot */
    short Aspeed, Aindex;                                       /* 030 */
    unsigned short Frame, SubFrame, CurMap;                     /* 034 */
    unsigned short Scale, ScaleY, ScaleZ;                       /* 03a */
    unsigned short LastFrame, LastSubFrame, LastDbase;          /* 040 */
    unsigned short VRAMindex, VRAMindexSub, FadeLevel;          /* 046 */
    long StepRate;                                              /* 04c */
    unsigned long Class, pCtrl;                                 /* 050 */
    void *Trigger;                                              /* 058: byte offset in the trigger list of CurMap */
    void *Shadow;                                               /* 05c */
    TStype *Extra;                                              /* 060 */
    void *Atable, *Tag, *SFX;                                   /* 064 */
    short AngleX, AngleY, AngleZ, AnglePad;                     /* 070 */
    VECTOR Lvtr;                                                /* 078 */
    CollisionBox DefCol;                                        /* 088 */
    unsigned char Xdir, Ydir, Zdir, Boomshanka;                 /* 094 */
    short Zmove, Bumblesprout;                                  /* 098 */
    long Old_Xpos, Old_Ypos, Old_Zpos;                          /* 09c */
    long XvelActing, XmaxActing, XaccActing, XdecActing;        /* 0a8 */
    long YvelActing, YmaxActing, YaccActing, YdecActing;        /* 0b8 */
    long ZvelActing, ZmaxActing, ZaccActing, ZdecActing;        /* 0c8 */
    long Xaim, Yaim, Zaim;                                      /* 0d8 */
    NStype *PlParent, *PlChild;                                 /* 0e4 */
};

/* Temporary actor (pool TAS): the first 0x94 bytes of a normal actor. */
struct TStype {
    long Xpos, Ypos, Zpos;                                      /* 000 */
    SVECTOR Vec, XYZOffset;                                     /* 00c */
    unsigned char Palette, SysPal, PALIndex, pFlag;             /* 01c */
    unsigned char Container, StepRate2, Dbase, SpecialFX;       /* 020 */
    unsigned char Ambience, Failure;                            /* 024 */
    short ClipOffset, ShadowYoffs;                              /* 026 */
    unsigned short NAStatus, Light;                             /* 02a */
    unsigned short Type;                                        /* 02e: 0 = free slot */
    short Aspeed, Aindex;                                       /* 030 */
    unsigned short Frame, SubFrame, CurMap;                     /* 034 */
    unsigned short Scale, ScaleY, ScaleZ;                       /* 03a */
    unsigned short LastFrame, LastSubFrame, LastDbase;          /* 040 */
    unsigned short VRAMindex, VRAMindexSub, FadeLevel;          /* 046 */
    long StepRate;                                              /* 04c */
    unsigned long Class, pCtrl;                                 /* 050 */
    void *Trigger;                                              /* 058: byte offset in the trigger list of CurMap */
    void *Shadow;                                               /* 05c */
    TStype *Extra;                                              /* 060 */
    void *Atable, *Tag, *SFX;                                   /* 064 */
    short AngleX, AngleY, AngleZ, AnglePad;                     /* 070 */
    VECTOR Lvtr;                                                /* 078 */
    CollisionBox DefCol;                                        /* 088 */
};

typedef char NStype_is_134[sizeof(NStype) == 0x134 ? 1 : -1];
typedef char SPtype_is_0ec[sizeof(SPtype) == 0xec ? 1 : -1];
typedef char TStype_is_094[sizeof(TStype) == 0x94 ? 1 : -1];

/* Placement record of a level map; status 0x8000 is set while its actor exists. */
typedef struct NAStrig {
    long Xpos, Ypos, Zpos;
    unsigned short status, special, Type, fred;
} NAStrig;

typedef struct TriggerWorld {
    NAStrig *triggers;
    int trigsize;
} TriggerWorld;

/* Actor types of a level: what a new actor starts with, and its handlers. */
typedef void (*ActorHandler)(void *actor);
typedef struct TypeFill { void *Atable, *Aux1Ptr, *Aux2Ptr; unsigned short Dbase; } TypeFill;
typedef struct TypeSFill { void *Atable; short Athing; unsigned short Dbase; } TypeSFill;
typedef struct NASjump { ActorHandler init, preanim, postanim; } NASjump;
typedef struct SPASjump { ActorHandler init, handler; } SPASjump;
typedef struct NASspec { long *(*contour)(void *actor); } NASspec;
typedef struct NASfink { ActorHandler fink; } NASfink;
typedef struct SPECjump { ActorHandler special; } SPECjump;
typedef struct LUPtrig { short Xpos, Ypos, Zpos; unsigned short status, Type; } LUPtrig;

/* One row per level: pool sizes (T), first slots of the low (F) and high (L) part of each pool, and the type tables. */
typedef struct NasMetrics {
    unsigned short LEVEL;
    unsigned short TNas, TSpas, TTas;
    unsigned short FNas, FSpas, FTas;
    unsigned short LNas, LSpas, LTas;
    unsigned short SpLMax, SpLNum;
    TypeFill *NFill;
    NASjump *NProc;
    TypeSFill *SFill;
    SPASjump *SProc;
    TypeSFill *TFill;
    SPASjump *TProc;
    NASspec *NSpec;
    NASfink *NFink;
    SPECjump *SPJump;
    void *SXJump;
    LUPtrig *LUPTab;
    unsigned short *SpecBits;
} NasMetrics;
typedef char NasMetrics_is_48[sizeof(NasMetrics) == 0x48 ? 1 : -1];

/* ---- animation, motion and distance records ---- */

typedef struct AnimT2 { short frame, delay; } AnimT2;
typedef struct Anim3D { short frame, mval, delay; } Anim3D;
typedef struct ExtAnim3D {                                      /* turning and morphing state of a 3D animation */
    unsigned short id;
    short mst, mend, dm;
    short Ax, dAx, Ay, dAy, Az, dAz;
} ExtAnim3D;
typedef struct PathT1 { short x, y; } PathT1;
typedef struct Path3D1 { short x, y, z; } Path3D1;
typedef struct REL {                                            /* distance of two points and the octant it lies in */
    short Dx, Dy, Dz;
    unsigned short hypo, hypo3, dir;
} REL;
typedef struct SPListTab { short x, y, z, type, frame, val; } SPListTab;

#endif
