/* Sample-bank registration and preload 0xc040 and 0xc090. The loop in 0xc090 uses program
 * indices, which keeps its original byte induction. The rest of the former file belongs to u01000_sound.c. */
#include "host_music.h"
extern void __cdecl host_sound_bank_initialize_f3d0(unsigned int);

short __cdecl host_music_bank_register_c040(void *header,short slot)
{
    if (slot < -1 || slot >= 16)
        return -1;
    if (slot == -1) {
        for (slot=0;slot<16;++slot)
            if (g_host_music_bank_headers_rva_68e790[slot]==0)
                break;
        if (slot>=16)
            return -1;
    }
    g_host_music_bank_headers_rva_68e790[slot]=header;
    return slot;
}
short __cdecl host_music_bank_preload_c090(void *ignored,short slot)
{
    int program;
    if (g_host_music_bank_headers_rva_68e790[slot]!=0) {
        for (program=0;program<128;++program) {
            short sample=((short *)g_host_music_bank_headers_rva_68e790[slot])[program+0x22];
            if (sample!=0)
                host_sound_bank_initialize_f3d0((unsigned int)(int)sample);
        }
    }
    return slot;
}
