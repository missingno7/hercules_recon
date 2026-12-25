/* Sample attribute readers 0xbe60 and 0xbec0. The loader of the former file belongs to u01000_sound.c. */
#include <string.h>
#include "host_sfx.h"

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

