/* Measured compiler steering (owner ruling 2026-12-24): the Windows/stdio/time
 * translation-unit context fixes address operand order in 0x1330 while keeping
 * both attribute readers instruction/reference unchanged. With the strings as
 * literals, no set of fewer standard headers gives that order. Original includes
 * are not identified by this experiment. */
#ifdef _WIN32
#include <windows.h>
#endif
#include <stdio.h>
#include <time.h>
/* Original PC SFX loading source hypothesis; source names/TU unproved. */
#include <string.h>
#include "host_sfx.h"
#include "host_file_callbacks.h"
extern void __cdecl host_diagnostic(const char *,...);
extern void __cdecl empty_host_callback();
extern int __cdecl host_zero_callback(short);
extern short __cdecl return_true(int);
extern void *__cdecl host_allocate(void **,MusicU32,MusicU32);
extern void *__cdecl shrink_relocate(void *,MusicU32,MusicU32,MusicU32);
#define SFX_CONTEXT ((MusicU8 *)g_host_engine_interface.context_004)
#define SFX_DWORD(off) (*(MusicU32 *)(SFX_CONTEXT+(off)))
#define SFX_WORD(off) (*(unsigned short *)(SFX_CONTEXT+(off)))
#define SFX_BYTE(off) (*(MusicU8 *)(SFX_CONTEXT+(off)))
#define SFX_POINTER(off) (*(MusicU8 **)(SFX_CONTEXT+(off)))

short __cdecl host_sfx_program_attributes_be60(short bank,short program,HostSfxProgramAttributes *out)
{
    if (g_host_music_bank_headers_rva_68e790[bank]!=0 && program>=0 && program<=127) {
        memset(out,0,sizeof(*out));
        out->sample_006=*(short *)((MusicU8 *)g_host_music_bank_headers_rva_68e790[bank]+0x44+program*2);
        return 0;
    }
    return -1;
}

short __cdecl host_sfx_tone_attributes_bec0(short bank,short program,short ignored,HostSfxToneAttributes *out)
{
    if (g_host_music_bank_headers_rva_68e790[bank]!=0 && program>=0 && program<=127) {
        memset(out,0,sizeof(*out));
        out->byte_002=*((MusicU8 *)g_host_music_bank_headers_rva_68e790[bank]+0x144+program);
        return 0;
    }
    return -1;
}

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
    SFX_DWORD(0x178+slot_index*4)=(MusicU32)host_zero_callback((short)slot);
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
