/* HERCULES.EXE original object 0x1000..0x1fb0: music, sfx, speech and CD-XA shim
 * One unit from host_music.c, host_sfx.c, host_sound_015d0.cpp, host_psx_shim_01bd0.c, host_file_prepare.c and the
 * storage files of its cells. The order of functions, initialized data and zero storage is the original's; names are
 * working names. */
/* Measured compiler steering (owner ruling 2026-12-24 on headers): this one context (lean Windows header, assert.h,
 * string.h) keeps the operand order of 1000, 1110, 1330 and all their neighbours. It does not identify the original includes. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <assert.h>
#include <string.h>
/* 1110: the sample-table loop of c090 uses program indices, which keeps its original byte induction. */
#include "host_music.h"
#include "host_file_callbacks.h"
extern void __cdecl host_diagnostic(const char *format, ...);
/* Historical C callsite views; common original ignored-argument declarations unproved. */
extern void __cdecl empty_host_callback();
typedef void (__cdecl *HostThreeWordCallback)(unsigned short, unsigned short, unsigned short);
typedef int (__cdecl *HostZeroShortCallback)(short);
extern int __cdecl host_zero_callback();
extern short __cdecl return_true(int);
extern void *__cdecl host_allocate(void **,MusicU32,MusicU32);
extern void *__cdecl shrink_relocate(void *,MusicU32,MusicU32,MusicU32);
extern void __cdecl host_sound_bank_initialize_f3d0(unsigned int);

/* Non-owning access to measured context bytes; no array extent/owner is invented. */
#define MUSIC_CONTEXT ((MusicU8 *)g_host_engine_interface.context_004)
#define MUSIC_DWORD(off) (*(MusicU32 *)(MUSIC_CONTEXT+(off)))
#define MUSIC_WORD(off) (*(unsigned short *)(MUSIC_CONTEXT+(off)))
#define MUSIC_POINTER(off) (*(MusicU8 **)(MUSIC_CONTEXT+(off)))

void __cdecl host_music_apply_1000(void)
{
    MUSIC_DWORD(0x1b14)=((*(volatile MusicU32 *)(MUSIC_CONTEXT+0x1b0c))*MUSIC_DWORD(0x1b04))>>8;
    MUSIC_DWORD(0x1b18)=(MUSIC_DWORD(0x1b10)*MUSIC_DWORD(0x1b08))>>8;
    if (MUSIC_DWORD(0x1afc)!=0xffffffffUL &&
        (MusicU32)MUSIC_WORD(0x1b1c)!=MUSIC_DWORD(0x1b14)) {
        ((HostThreeWordCallback)empty_host_callback)(MUSIC_WORD(0x1afc),MUSIC_WORD(0x1b14),MUSIC_WORD(0x1b14));
        MUSIC_WORD(0x1b1c)=MUSIC_WORD(0x1b14);
    }
}
void __cdecl host_music_signal_1090(void)
{
    if (MUSIC_DWORD(0x1afc)!=0xffffffffUL)
        ((void (__cdecl *)(unsigned short))empty_host_callback)(MUSIC_WORD(0x1afc));
}
void __cdecl host_music_set_bases_10b0(MusicU32 music,MusicU32 effects)
{
    MUSIC_DWORD(0x1b04)=music;
    MUSIC_DWORD(0x1b08)=effects;
    host_music_apply_1000();
}
void __cdecl host_music_initialize_10e0(void)
{
    host_diagnostic("\n InitSoundControls");
    MUSIC_DWORD(0x1b0c)=256;
    MUSIC_DWORD(0x1b10)=256;
}
int __cdecl host_music_load_1110(unsigned char bank,unsigned char slot)
{
    MusicU32 bytes,aligned;
    MusicU8 *base;
    MusicU32 *cursor;
    long delta_words;
    int bank_index = bank;
    int slot_index = slot;
    host_diagnostic("LoadMusic %d %d\n",bank_index,slot_index);
    MUSIC_WORD(0x2b0+slot_index*2)=(unsigned short)bank;
    bytes=resource_file_length(g_host_music_paths_rva_35178[bank_index].path,"MUSIC.MUS");
    aligned=bytes&0xfffff800UL;
    if (host_allocate((void **)(MUSIC_CONTEXT+(0x13c+slot_index*4)),aligned+0x1000UL,0x10)==0)
        return -1;
    host_file_sync(g_host_music_paths_rva_35178[bank_index].path,"MUSIC.MUS",
                   MUSIC_POINTER((0x13c+slot_index*4)),bytes);
    cursor=(MusicU32 *)MUSIC_POINTER((0x13c+slot_index*4));
    base=(MusicU8 *)cursor;
    MUSIC_POINTER(0x164+slot_index*4)=base+*cursor++;
    MUSIC_POINTER((0x150+slot_index*4))=base+*cursor++;
    MUSIC_POINTER(0x24c+slot_index*4)=base+*cursor++;
    MUSIC_POINTER(0x260+slot_index*4)=base+*cursor++;
    MUSIC_POINTER(0x274+slot_index*4)=base+*cursor++;
    MUSIC_POINTER(0x288+slot_index*4)=base+cursor[0];
    MUSIC_POINTER(0x29c+slot_index*4)=base+cursor[1];
    empty_host_callback();
    if (host_music_bank_register_c040(MUSIC_POINTER((0x150+slot_index*4)),(short)slot)<0) {
        host_diagnostic("\n Unable to open VAB");
        return -1;
    }
    if (host_music_bank_preload_c090(MUSIC_POINTER(0x164+slot_index*4),(short)slot)<0) {
        host_diagnostic("\n Unable to down load VAB");
        return -1;
    }
    (void)return_true(1);
    MUSIC_DWORD(0x178+slot_index*4)=(MusicU32)((HostZeroShortCallback)host_zero_callback)((short)slot);
    delta_words=((long)((MusicU32)MUSIC_POINTER((0x150+slot_index*4))-(MusicU32)MUSIC_POINTER(0x164+slot_index*4)))>>2;
    MUSIC_POINTER(0x18c+slot_index*4)=(MusicU8 *)(MUSIC_DWORD(0x178+slot_index*4)+((MusicU32)delta_words<<2));
    (void)shrink_relocate(MUSIC_POINTER((0x13c+slot_index*4)),
        (MusicU32)base-(MusicU32)MUSIC_POINTER((0x150+slot_index*4))+aligned+0x1000UL,0,1);
    return 0;
}
#include "host_sfx.h"
#define SFX_CONTEXT ((MusicU8 *)g_host_engine_interface.context_004)
#define SFX_DWORD(off) (*(MusicU32 *)(SFX_CONTEXT+(off)))
#define SFX_WORD(off) (*(unsigned short *)(SFX_CONTEXT+(off)))
#define SFX_BYTE(off) (*(MusicU8 *)(SFX_CONTEXT+(off)))
#define SFX_POINTER(off) (*(MusicU8 **)(SFX_CONTEXT+(off)))

int __cdecl host_sfx_load_1330(unsigned char bank,unsigned char slot)
{
    MusicU32 bytes,aligned;
    MusicU8 *base;
    MusicU32 *cursor;
    long delta_words;
    int program;
    HostSfxProgramAttributes attributes;
    HostSfxToneAttributes tone;
    int bank_index = bank;
    int slot_index = slot;
    host_diagnostic("LoadSfx %d %d\n",bank_index,slot_index);
    SFX_WORD(0x2b0+slot_index*2)=(unsigned short)bank;
    bytes=resource_file_length(g_host_music_paths_rva_35178[bank_index].path,"SFX.SFX");
    aligned=bytes&0xfffff800UL;
    if (host_allocate((void **)(SFX_CONTEXT+(0x13c+slot_index*4)),aligned+0x1000UL,0x10)==0)
        return -1;
    host_file_sync(g_host_music_paths_rva_35178[bank_index].path,"SFX.SFX",
                   SFX_POINTER((0x13c+slot_index*4)),bytes);
    cursor=(MusicU32 *)SFX_POINTER((0x13c+slot_index*4));
    base=(MusicU8 *)cursor;
    SFX_POINTER(0x164+slot_index*4)=base+cursor[0];
    SFX_POINTER((0x150+slot_index*4))=base+cursor[1];
    empty_host_callback();
    if (host_music_bank_register_c040(SFX_POINTER((0x150+slot_index*4)),(short)slot)<0) {
        host_diagnostic("\n Unable to open VAB");
        return -1;
    }
    if (host_music_bank_preload_c090(SFX_POINTER(0x164+slot_index*4),(short)slot)<0) {
        host_diagnostic("\n Unable to down load VAB");
        return -1;
    }
    (void)return_true(1);
    SFX_DWORD(0x178+slot_index*4)=(MusicU32)((HostZeroShortCallback)host_zero_callback)((short)slot);
    delta_words=((long)((MusicU32)SFX_POINTER((0x150+slot_index*4))-(MusicU32)SFX_POINTER(0x164+slot_index*4)))>>2;
    SFX_POINTER(0x18c+slot_index*4)=(MusicU8 *)(SFX_DWORD(0x178+slot_index*4)+((MusicU32)delta_words<<2));
    (void)shrink_relocate(SFX_POINTER((0x13c+slot_index*4)),
        (MusicU32)base-(MusicU32)SFX_POINTER((0x150+slot_index*4))+aligned+0x1000UL,0,1);
    for (program=0;program<127;++program) {
        (void)host_sfx_program_attributes_be60((short)slot,(short)program,&attributes);
        if (attributes.sample_006!=0) {
            if (SFX_BYTE(0x2f0+(long)attributes.sample_006*3)!=0xff) {
                host_diagnostic("\n***********************************************************");
                host_diagnostic("\n\nTwo or more sound effects have been assigned the same ");
                host_diagnostic("\nattribute number:: FX_ID %d Attribute %d",program,(int)attributes.sample_006);
                host_diagnostic("\n\n***********************************************************");
            }
            SFX_BYTE(0x2f0+(long)attributes.sample_006*3)=(MusicU8)slot;
            SFX_BYTE(0x2f1+(long)attributes.sample_006*3)=(MusicU8)program;
            (void)host_sfx_tone_attributes_bec0((short)slot,(short)program,0,&tone);
            SFX_BYTE(0x2f2+(long)attributes.sample_006*3)=tone.byte_002;
        }
    }
    return 0;
}
/* Sonix sound control 0x15d0..0x1bd0 */
#include "../shared/engine_interface.h"

extern EngineInterface g_host_engine_interface;
extern void __cdecl host_free(void *);
extern unsigned long __cdecl host_sequence_next(int);
extern short __cdecl return_false(int);
extern void __cdecl host_music_apply_1000(void);
extern void __cdecl host_music_initialize_10e0(void);
/* Observed call shape: both loaders receive BYTE arguments. */
extern int __cdecl host_music_load_1110(unsigned char, unsigned char);
extern int __cdecl host_sfx_load_1330(unsigned char, unsigned char);

/* One empty function at 0xbe30 (interface_callbacks.c) receives every one of these
 * calls. The casts are the observed argument shapes, as in host_music.c. Whether the
 * original had several empty sound-library functions that LINK folded is unknown. */
extern void __cdecl empty_host_callback(void);
typedef void (__cdecl *EmptyTwoShorts)(short, short);
typedef void (__cdecl *EmptyThreeShorts)(short, short, short);
typedef void (__cdecl *EmptyAttributes)(void *, short, short);

/* Sound-library replacements in 0xbfe0..0xc2d0. */
extern void __cdecl host_0bfe0(short);
extern short __cdecl host_0c140(short);
extern void __cdecl host_0c100(void);
extern void __cdecl host_0c200(short, short);
extern void __cdecl host_0c220(int);
extern short __cdecl host_0c250(void *, short);
extern void __cdecl host_0c280(short, short, short);
extern void __cdecl host_0c2b0(short);
extern int __cdecl host_0c2d0(int);
extern void __cdecl host_01f40(void);

extern unsigned long g_exe_43f738;

#define SONIX_CONTEXT ((unsigned char *)g_host_engine_interface.context_004)
#define SONIX_DWORD(off) (*(unsigned long *)(SONIX_CONTEXT + (off)))
#define SONIX_WORD(off) (*(unsigned short *)(SONIX_CONTEXT + (off)))
#define SONIX_SHORT(off) (*(short *)(SONIX_CONTEXT + (off)))
#define SONIX_BYTE(off) (*(unsigned char *)(SONIX_CONTEXT + (off)))
#define SONIX_POINTER(off) (*(unsigned char **)(SONIX_CONTEXT + (off)))

void __cdecl host_015d0(void)
{
    if (SONIX_DWORD(0x1afc) != 0xffffffffUL) {
        host_0c2b0(SONIX_SHORT(0x1afc));
        empty_host_callback();
        ((void (__cdecl *)(short))empty_host_callback)(SONIX_SHORT(0x1afc));
        empty_host_callback();
    }
}

void __cdecl host_01610(void)
{
    int slot;
    host_diagnostic("UnLoadAllSfxMusic\n");
    host_015d0();
    for (slot = 0; slot < 32; slot++) {
        if (((short *)(SONIX_CONTEXT + 0x2b0))[slot] != -1) {
            host_0bfe0((short)slot);
            host_free(((unsigned char **)(SONIX_CONTEXT + 0x13c))[slot]);
            ((short *)(SONIX_CONTEXT + 0x2b0))[slot] = -1;
        }
    }
    for (slot = 0; slot < 24; slot++)
        host_0c140((short)slot);
    empty_host_callback();
    host_0c2d0(0);
    empty_host_callback();
    empty_host_callback();
    host_sequence_next(3);
}

int __cdecl host_016b0(unsigned char *list)
{
    int i;
    int slot;
    for (i = 0; i < 0x800; i++) {
        SONIX_BYTE(0x2f0 + i * 3) = 0xff;
        SONIX_BYTE(0x2f1 + i * 3) = 0xff;
    }
    host_diagnostic("LoadLevelSonix ------- ------- ------\n");
    if (*list == 0xff) {
        list++;
        SONIX_DWORD(0x1b04) = *list++;
        SONIX_DWORD(0x1b08) = *list++;
    } else {
        SONIX_DWORD(0x1b04) = 0x80;
        SONIX_DWORD(0x1b08) = 0x80;
    }
    host_music_apply_1000();
    if (*list == 0xfe) {
        list++;
        ((EmptyTwoShorts)empty_host_callback)(*list, *list);
        list++;
        host_01f40();
    } else {
        ((EmptyTwoShorts)empty_host_callback)(0, 0);
    }
    host_diagnostic("\n LoadLevelSonix setting Music %d Sfx %d", SONIX_DWORD(0x1b04), SONIX_DWORD(0x1b08));
    host_music_load_1110(*list, 1);
    slot = 2;
    while (*++list != 0xff) {
        if (*list != 0x63) {
            host_diagnostic("\n Load Level Sonix %d\n", *list);
            host_sfx_load_1330(*list, (unsigned char)slot);
            slot++;
        }
    }
    return 0;
}

void __cdecl host_01b40(void);

void __cdecl host_017d0(unsigned char slot, unsigned char song)
{
    int vab;
    host_01b40();
    if (SONIX_DWORD(0x1b14) != 0) {
        slot++;
        vab = slot;
        if (vab == 0)
            vab = 1;
        if (SONIX_SHORT(0x2b0 + slot * 2) == -1) {
            host_diagnostic("ERROR Specified vabid is not loaded \n\n");
            return;
        }
        host_015d0();
        SONIX_SHORT(0x1af0 + slot * 2) = host_0c250(SONIX_POINTER(0x24c + (song * 5 + slot) * 4), vab);
        host_diagnostic("\n StartMusic 0x%x 0x%x 0x%x", SONIX_DWORD(0x1b04), SONIX_DWORD(0x1b0c), SONIX_DWORD(0x1b14));
        ((EmptyThreeShorts)empty_host_callback)(SONIX_SHORT(0x1af0 + slot * 2), SONIX_SHORT(0x1b14), SONIX_SHORT(0x1b14));
        host_0c280(SONIX_SHORT(0x1af0 + slot * 2), 1, 0);
        SONIX_DWORD(0x1afc) = SONIX_SHORT(0x1af0 + slot * 2);
        host_diagnostic("StartMusic %d %d\n", slot, song);
    }
}

void __cdecl host_018f0(unsigned char slot, unsigned char song)
{
    int vab;
    host_01b40();
    slot++;
    vab = slot;
        if (vab == 0)
            vab = 1;
    if (SONIX_SHORT(0x2b0 + slot * 2) == -1) {
        host_diagnostic("ERROR Specified vabid is not loaded \n\n");
        return;
    }
    host_015d0();
    SONIX_SHORT(0x1af0 + slot * 2) = host_0c250(SONIX_POINTER(0x24c + (song * 5 + slot) * 4), vab);
    host_diagnostic("\n StartMusic 0x%x 0x%x 0x%x", SONIX_DWORD(0x1b04), SONIX_DWORD(0x1b0c), SONIX_DWORD(0x1b14));
    ((EmptyThreeShorts)empty_host_callback)(SONIX_SHORT(0x1af0 + slot * 2), SONIX_SHORT(0x1b14), SONIX_SHORT(0x1b14));
    host_0c280(SONIX_SHORT(0x1af0 + slot * 2), 1, 0);
    SONIX_DWORD(0x1afc) = SONIX_SHORT(0x1af0 + slot * 2);
    host_diagnostic("StartMusic %d %d\n", slot, song);
}

void __cdecl host_01a00(int mode)
{
    int i;
    if (g_exe_43f738 == 0) {
        g_exe_43f738 = 1;
        host_music_initialize_10e0();
        SONIX_DWORD(0x1b24) = 1;
    }
    host_0c100();
    host_0c220(0x1000);
    ((EmptyAttributes)empty_host_callback)(SONIX_CONTEXT + 0x1a0, 1, 1);
    host_zero_callback(1);
    return_false(4);
    ((EmptyTwoShorts)empty_host_callback)(0, 0);
    empty_host_callback();
    SONIX_DWORD(0x1b20) = host_0c2d0(mode);
    if (mode == 0)
        host_0c220(0x1000);
    else
        host_0c220(5);
    empty_host_callback();
    SONIX_DWORD(0x1b28) = 0x69;
    SONIX_DWORD(0x1b2c) = 0x69;
    SONIX_DWORD(0x1b30) = 1;
    host_0c200(0x69, 0x69);
    SONIX_DWORD(0x1afc) = 0xffffffffUL;
    for (i = 0; i < 0x800; i++) {
        SONIX_BYTE(0x2f0 + i * 3) = 0xff;
        SONIX_BYTE(0x2f1 + i * 3) = 0xff;
    }
    for (i = 0; i < 32; i++)
        SONIX_WORD(0x2b0 + i * 2) = 0xffff;
}

void __cdecl host_01b40(void)
{
    SONIX_DWORD(0x1b2c) = 0x69;
    SONIX_DWORD(0x1b28) = 0x69;
    SONIX_DWORD(0x1b30) = 1;
    host_0c200(SONIX_SHORT(0x1b28), SONIX_SHORT(0x1b28));
}

void __cdecl host_01b90(int quiet)
{
    SONIX_DWORD(0x1b30) = 1;
    if (SONIX_DWORD(0x1afc) != 0xffffffffUL) {
        if (quiet == 0)
            SONIX_DWORD(0x1b2c) = 0x69;
        else
            SONIX_DWORD(0x1b2c) = 0;
    }
}
/* PSX display, CD-XA speech and pad shims 0x1bd0..0x1fb0 */
extern EngineNoArgCallback __cdecl host_set_callback_one(EngineNoArgCallback);
extern void __cdecl host_pair_frame_initialize(void *, void *);
extern int __cdecl frame_chain_write(void *, unsigned long);
extern void __cdecl audio_native_fa10(int, int);
extern void __cdecl host_0a150(int, int, int);
extern short __cdecl host_0f940(int);
extern void __cdecl host_0fbf0(int, int, int, int);
extern int __cdecl host_0f7c0(int);
extern void __cdecl host_041a0(void);

/* PSX double-buffer view: DRAWENV (0x5c) + DISPENV (0x14) + order-table words. */
typedef struct HostDisplayBuffer {
    unsigned char draw_000[0x16];
    unsigned char dtd_016;
    unsigned char dfe_017;
    unsigned char isbg_018;
    unsigned char draw_019[0x5c - 0x19];
    unsigned char disp_05c[0x14];
    unsigned long order_table_070[3];
} HostDisplayBuffer;

/* Speech index record: XA file name, track, byte length, playback ticks. */
typedef struct HostSpeechRecord {
    const char *path_000;
    long track_004;
    long bytes_008;
    long ticks_00c;
} HostSpeechRecord;

extern HostDisplayBuffer g_exe_ba2da0[2];
extern HostDisplayBuffer *g_exe_43f748;
extern long g_resource_prepare_scalar;
extern HostSpeechRecord g_exe_4352b8[];
extern HostSpeechRecord *g_exe_43e530;
extern int g_exe_43f744;
extern short g_exe_43e738[2048];
extern unsigned long g_exe_43f73c;

#define CTX (g_host_engine_interface.context_004)
#define CTX_BYTES ((unsigned char *)g_host_engine_interface.context_004)
#define CTX_DWORD(off) (*(unsigned long *)(CTX_BYTES + (off)))
#define CTX_WORD(off) (*(unsigned short *)(CTX_BYTES + (off)))
#define CTX_SHORT(off) (*(short *)(CTX_BYTES + (off)))
#define CTX_BYTE(off) (*(unsigned char *)(CTX_BYTES + (off)))

void __cdecl host_01d00(void);

void __cdecl host_01bd0(short x, short y, int horizontal, int vertical, short mode)
{
    host_01d00();
    CTX_SHORT(0x130) = x;
    CTX_SHORT(0x132) = y;
    CTX_SHORT(0x138) = mode;
    host_pair_frame_initialize(&g_exe_ba2da0[0], &g_exe_ba2da0[1]);
    g_exe_ba2da0[1].isbg_018 = 0;
    g_exe_ba2da0[0].isbg_018 = 0;
    g_exe_ba2da0[1].dtd_016 = 1;
    g_exe_ba2da0[0].dtd_016 = 1;
    CTX_BYTE(0x134) = 0;
    CTX_BYTE(0x135) = 0;
    CTX_BYTE(0x136) = 0;
    g_exe_43f748 = &g_exe_ba2da0[0];
    frame_chain_write(g_exe_ba2da0[0].order_table_070, 2);
    frame_chain_write(g_exe_ba2da0[1].order_table_070, 2);
    CTX_BYTE(0x129) = 1;
    CTX_SHORT(0x12e) = 0x80;
    CTX_SHORT(0x12c) = 0x80;
    if (vertical < 0)
        CTX_SHORT(0x12e) = 0;
    if (horizontal < 0)
        CTX_SHORT(0x12c) = 0;
    CTX_BYTE(0x12a) = (unsigned char)horizontal;
    CTX_BYTE(0x12b) = (unsigned char)vertical;
}

void __cdecl host_01d00(void)
{
    host_set_callback_one(0);
    host_zero_callback(0);
    host_sequence_next(0);
    CTX_BYTE(0x129) = 0;
}

void __cdecl host_01d30(void)
{
    host_set_callback_one(0);
    CTX_DWORD(0x124)++;
    host_set_callback_one(host_01d30);
}

void __cdecl host_file_prepare(void)
{
    empty_host_callback();
    g_host_engine_interface.context_004->prepare_state_1b00 = 0;
    g_resource_prepare_scalar = 0;
}

void __cdecl host_01d80(void)
{
    if (g_resource_prepare_scalar > -1 && CTX->prepare_state_1b00 == 2) {
        if (--g_resource_prepare_scalar < 0) {
            host_0a150(9, 0, 0);
            CTX->prepare_state_1b00 = 0;
            empty_host_callback();
        }
    }
}

long __cdecl host_01dd0(int speech)
{
    short voice;
    if (g_resource_prepare_scalar < 0)
        CTX->prepare_state_1b00 = 0;
    if (CTX->prepare_state_1b00 != 0)
        return 0;
    if (CTX_DWORD(0x30) & 0x20000)
        return 1;
    if (CTX->mode_09c == 1)
        return 1;
    if (CTX->blocked_0df)
        return 1;
    g_exe_43e530 = &g_exe_4352b8[speech];
    g_exe_43f744 = speech + 1000;
    voice = host_0f940(speech + 1000);
    host_0fbf0(-1, voice, 8000, 8000);
    CTX->prepare_state_1b00 = 2;
    g_resource_prepare_scalar = g_exe_43e530->ticks_00c;
    return g_exe_43e530->ticks_00c;
}

void __cdecl host_01e90(void)
{
    if (CTX->prepare_state_1b00 != 0) {
        audio_native_fa10(g_exe_43f744, 0);
        host_0a150(9, 0, 0);
        CTX->prepare_state_1b00 = 0;
        g_resource_prepare_scalar = 0;
        empty_host_callback();
    }
}

int __cdecl host_01ee0(void)
{
    int level = 0;
    int i;
    host_zero_callback(g_exe_43e738, 1);
    for (i = 512; i < 1024; i += 4)
        level = (abs(g_exe_43e738[i] >> 8) + level) >> 1;
    if (host_0f7c0(g_exe_43f744))
        return rand() & 0x1f;
    return 0;
}

void __cdecl host_01f40(void)
{
    g_exe_43f73c = 0x100;
}

void __cdecl host_01f50(void)
{
    g_exe_43f73c = 0;
}

unsigned int __cdecl host_01f60(unsigned long trigger)
{
    unsigned int pad;
    host_041a0();
    pad = CTX_SHORT(0x5e) & 0xffff;
    if ((trigger & 0x4000) && (pad & 0x5000))
        return pad;
    if ((trigger & 0x8000) && pad)
        return pad;
    if ((trigger & 0x20000) && pad && ((pad & 8) || (pad & 0x4000)))
        return pad;
    return 0;
}
/* @data begin: initialized variables of this object in original address order. */
HostMusicPathRecord g_host_music_paths_rva_35178[39] = {
    { "q:\\PLAYROOM\\", 0x3390bUL },
    { "q:\\TRAINING\\", 0x3390bUL },
    { "q:\\GAUNTLET\\", 0x2f051UL },
    { "q:\\FOREST\\", 0x39843UL },
    { "q:\\NESSUS\\", 0xae7fUL },
    { "q:\\THEBES\\", 0x32755UL },
    { "q:\\HYDRA\\", 0x2bfc0UL },
    { "q:\\MEDUSA\\", 0x2e539UL },
    { "q:\\CYCLOPS\\", 0x35f3cUL },
    { "q:\\TITANS\\", 0x3c986UL },
    { "q:\\TORMENT\\", 0x3aa56UL },
    { "q:\\VORTEX\\", 0x33389UL },
    { "q:\\OPTIONS\\", 0x6cc28UL },
    { "q:\\PLAYROOM\\", 0x2ececUL },
    { "q:\\TRAINING\\", 0x2ececUL },
    { "q:\\GAUNTLET\\", 0x3d70cUL },
    { "q:\\FOREST\\", 0x2a34cUL },
    { "q:\\NESSUS\\", 0x25afcUL },
    { "q:\\THEBES\\", 0x3620cUL },
    { "q:\\HYDRA\\", 0x39cbcUL },
    { "q:\\MEDUSA\\", 0x3ba9cUL },
    { "q:\\CYCLOPS\\", 0x3e55cUL },
    { "q:\\TITANS\\", 0x2de5cUL },
    { "q:\\TORMENT\\", 0x38b8cUL },
    { "q:\\VORTEX\\", 0x2f5dcUL },
    { "q:\\OPTIONS\\", 0x2c39cUL },
    { "q:\\HERC_TRA\\", 0x2f45cUL },
    { "q:\\HERC_GAU\\", 0x1f8ecUL },
    { "q:\\HERC_FOR\\", 0x2f45cUL },
    { "q:\\HERC_NES\\", 0x0UL },
    { "q:\\HERC_THE\\", 0x2cb5cUL },
    { "q:\\HERC_HYD\\", 0x2051cUL },
    { "q:\\HERC_MED\\", 0x2051cUL },
    { "q:\\HERC_CYC\\", 0x1ac7cUL },
    { "q:\\HERC_TIT\\", 0x23d4cUL },
    { "q:\\HERC_TOR\\", 0x1ac7cUL },
    { "q:\\HERC_VOR\\", 0x2881cUL },
    { "q:\\NESSUS\\", 0xae7fUL },
    { "q:\\TALLY\\", 0x1d48cUL },
};
long g_resource_prepare_scalar = -1;
HostSpeechRecord g_exe_4352b8[118] = {
    {"\\XA\\XA1.;1", 0, 1569792, 157},
    {"\\XA\\XA1.;1", 1, 1121280, 112},
    {"\\XA\\XA1.;1", 2, 1943552, 157},
    {"\\XA\\XA1.;1", 3, 598016, 67},
    {"\\XA\\XA1.;1", 4, 971776, 97},
    {"\\XA\\XA1.;1", 5, 1495040, 142},
    {"\\XA\\XA1.;1", 6, 2466816, 232},
    {"\\XA\\XA1.;1", 7, 2541568, 232},
    {"\\XA\\XA1.;1", 8, 1046528, 97},
    {"\\XA\\XA1.;1", 9, 598016, 70},
    {"\\XA\\XA1.;1", 10, 822272, 82},
    {"\\XA\\XA1.;1", 11, 0, 0},
    {"\\XA\\XA1.;1", 12, 1495040, 142},
    {"\\XA\\XA1.;1", 13, 897024, 82},
    {"\\XA\\XA1.;1", 14, 2616320, 247},
    {"\\XA\\XA1.;1", 15, 2541568, 240},
    {"\\XA\\XA1.;1", 16, 1719296, 150},
    {"\\XA\\XA1.;1", 17, 2765824, 262},
    {"\\XA\\XA1.;1", 18, 1569792, 157},
    {"\\XA\\XA1.;1", 19, 1046528, 105},
    {"\\XA\\XA1.;1", 20, 1345536, 135},
    {"\\XA\\XA1.;1", 21, 523264, 67},
    {"\\XA\\XA2.;1", 0, 1212416, 96},
    {"\\XA\\XA2.;1", 1, 1900544, 158},
    {"\\XA\\XA2.;1", 2, 1507328, 134},
    {"\\XA\\XA2.;1", 3, 2850816, 237},
    {"\\XA\\XA2.;1", 4, 2097152, 173},
    {"\\XA\\XA2.;1", 5, 1671168, 143},
    {"\\XA\\XA2.;1", 6, 2326528, 197},
    {"\\XA\\XA2.;1", 7, 4292608, 368},
    {"\\XA\\XA2.;1", 8, 1212416, 97},
    {"\\XA\\XA2.;1", 9, 1802240, 148},
    {"\\XA\\XA2.;1", 10, 2097152, 175},
    {"\\XA\\XA2.;1", 11, 1277952, 103},
    {"\\XA\\XA2.;1", 12, 1277952, 105},
    {"\\XA\\XA3.;1", 0, 753664, 58},
    {"\\XA\\XA3.;1", 1, 983040, 81},
    {"\\XA\\XA3.;1", 2, 983040, 81},
    {"\\XA\\XA3.;1", 3, 851968, 67},
    {"\\XA\\XA3.;1", 4, 753664, 105},
    {"\\XA\\XA3.;1", 5, 753664, 59},
    {"\\XA\\XA3.;1", 6, 1146880, 94},
    {"\\XA\\XA3.;1", 7, 983040, 78},
    {"\\XA\\XA3.;1", 8, 851968, 65},
    {"\\XA\\XA3.;1", 9, 524288, 39},
    {"\\XA\\XA3.;1", 10, 458752, 35},
    {"\\XA\\XA3.;1", 11, 393216, 27},
    {"\\XA\\XA3.;1", 12, 458752, 33},
    {"\\XA\\XA3.;1", 13, 851968, 66},
    {"\\XA\\XA3.;1", 14, 688128, 57},
    {"\\XA\\XA3.;1", 15, 753664, 62},
    {"\\XA\\XA3.;1", 16, 917504, 71},
    {"\\XA\\XA3.;1", 17, 917504, 72},
    {"\\XA\\XA3.;1", 18, 688128, 54},
    {"\\XA\\XA3.;1", 19, 688128, 53},
    {"\\XA\\XA3.;1", 20, 688128, 54},
    {"\\XA\\XA3.;1", 21, 753664, 58},
    {"\\XA\\XA3.;1", 22, 983040, 78},
    {"\\XA\\XA3.;1", 23, 622592, 45},
    {"\\XA\\XA3.;1", 24, 1048576, 85},
    {"\\XA\\XA3.;1", 25, 851968, 64},
    {"\\XA\\XA3.;1", 26, 983040, 81},
    {"\\XA\\XA3.;1", 27, 1277952, 108},
    {"\\XA\\XA3.;1", 28, 753664, 60},
    {"\\XA\\XA3.;1", 29, 753664, 60},
    {"\\XA\\XA3.;1", 30, 524288, 43},
    {"\\XA\\XA3.;1", 31, 983040, 80},
    {"\\XA\\XA4.;1", 0, 1146880, 93},
    {"\\XA\\XA4.;1", 1, 3276800, 268},
    {"\\XA\\XA4.;1", 2, 983040, 78},
    {"\\XA\\XA4.;1", 3, 1277952, 104},
    {"\\XA\\XA4.;1", 4, 1835008, 151},
    {"\\XA\\XA4.;1", 5, 2129920, 176},
    {"\\XA\\XA4.;1", 6, 819200, 66},
    {"\\XA\\XA4.;1", 7, 1671168, 139},
    {"\\XA\\XA4.;1", 8, 1048576, 83},
    {"\\XA\\XA4.;1", 9, 3112960, 259},
    {"\\XA\\XA4.;1", 10, 5963776, 498},
    {"\\XA\\XA4.;1", 11, 4489216, 375},
    {"\\XA\\XA4.;1", 12, 1048576, 83},
    {"\\XA\\XA4.;1", 13, 1048576, 83},
    {"\\XA\\XA4.;1", 14, 1671168, 137},
    {"\\XA\\XA4.;1", 15, 1277952, 107},
    {"\\XA\\XA4.;1", 16, 819200, 69},
    {"\\XA\\XA4.;1", 17, 2654208, 220},
    {"\\XA\\XA4.;1", 18, 688128, 53},
    {"\\XA\\XA4.;1", 19, 917504, 75},
    {"\\XA\\XA4.;1", 20, 589824, 51},
    {"\\XA\\XA4.;1", 21, 1277952, 79},
    {"\\XA\\XA4.;1", 22, 2752512, 227},
    {"\\XA\\XA4.;1", 23, 2129920, 177},
    {"\\XA\\XA4.;1", 24, 1441792, 119},
    {"\\XA\\XA4.;1", 25, 753664, 60},
    {"\\XA\\XA4.;1", 26, 1048576, 87},
    {"\\XA\\XA4.;1", 27, 1048576, 88},
    {"\\XA\\XA4.;1", 28, 1835008, 148},
    {"\\XA\\XA4.;1", 29, 1835008, 148},
    {"\\XA\\XA4.;1", 30, 1835008, 148},
    {"\\XA\\XA4.;1", 31, 1835008, 148},
    {"\\XA\\XA5.;1", 0, 1900544, 159},
    {"\\XA\\XA5.;1", 1, 2490368, 208},
    {"\\XA\\XA5.;1", 2, 1507328, 122},
    {"\\XA\\XA5.;1", 3, 1572864, 212},
    {"\\XA\\XA5.;1", 4, 3014656, 255},
    {"\\XA\\XA6.;1", 0, 1802240, 151},
    {"\\XA\\XA6.;1", 1, 2195456, 181},
    {"\\XA\\XA6.;1", 2, 1146880, 91},
    {"\\XA\\XA6.;1", 3, 1376256, 114},
    {"\\XA\\XA6.;1", 4, 1802240, 162},
    {"\\XA\\XA6.;1", 5, 1048576, 99},
    {"\\XA\\XA6.;1", 6, 688128, 66},
    {"\\XA\\XA6.;1", 7, 1572864, 148},
    {"\\XA\\XA6.;1", 8, 1212416, 113},
    {"\\XA\\XA6.;1", 9, 753664, 78},
    {"\\XA\\XA6.;1", 10, 1900544, 174},
    {"\\XA\\XA6.;1", 11, 851968, 80},
    {"\\XA\\XA6.;1", 12, 1736704, 159},
    {"\\XA\\XA6.;1", 13, 1441792, 132},
};
/* @data end */
/* @zero-storage begin: this object's zero storage in original address order.
 * Explicit zero initializers keep definition order in VC5's .bss; names are provisional. */
/* g_unreferenced_* are placeholders of unknown meaning, not recovered variables: no instruction and no data of HERCULES.EXE
 * refers to these bytes. Alignment does not explain them: a pointer ends at 3e534 and an array of short starts 516 bytes
 * later; a dword ends at 3f740 and the next used dword starts at 3f744. Without them every later cell lies too low. */
HostSpeechRecord *g_exe_43e530 = 0;                                      /* 3e530 */
unsigned char g_unreferenced_3e538[512] = {0};                           /* 3e538, 512 bytes, see above */
short g_exe_43e738[2048] = {0};                                          /* 3e738 */
unsigned long g_exe_43f738 = 0;                                          /* 3f738 */
unsigned long g_exe_43f73c = 0;                                          /* 3f73c */
long g_unreferenced_3f740 = 0;                                           /* 3f740, 4 bytes, see above */
int g_exe_43f744 = 0;                                                    /* 3f744 */
HostDisplayBuffer *g_exe_43f748 = 0;                                     /* 3f748 */
/* Tentative definitions: C communal storage, which LINK places after every .bss. */
HostDisplayBuffer g_exe_ba2da0[2];                                       /* 7a2da0 */
/* @zero-storage end */
