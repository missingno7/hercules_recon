/* HERCULES.EXE original object 0xf3d0..0x100d0: DirectSound
 * One unit from host_sound_bank.cpp, audio_bank_release.cpp, host_sound_channels.cpp, host_sound_voice_0f7c0.cpp,
 * host_warm_delivery.cpp, host_sound_startup.cpp, audio_small_helpers.c, audio_cleanup_dependencies.c,
 * cleanup_services.c and the storage files of its cells. The order of functions, initialized data and zero storage is
 * the original's; names are working names. */
#include <windows.h>
#include <mmsystem.h>
#include <dsound.h>
#include <stdio.h>
#include <stddef.h>
#include <math.h>
#include <string.h>

#include "host_sound_bank.h"
#include "host_sound_channel_storage.h"
#include "host_sound_decoder_tables.h"
#include "host_sound_startup.h"
#include "host_warm_delivery.h"
extern "C" {

typedef char header_prefix_is_16[(sizeof(HostSoundHeaderPrefix)==16)?1:-1];
typedef char pcm_is_16[(sizeof(PCMWAVEFORMAT)==16)?1:-1];
typedef char descriptor_is_20[(sizeof(DSBUFFERDESC)==20)?1:-1];
typedef char pcm_bits_are_at_14[(offsetof(PCMWAVEFORMAT,wBitsPerSample)==14)?1:-1];

extern IDirectSound *g_exe_79e440;
extern IDirectSoundBuffer *g_exe_79e444;
extern HWND g_fatal_owner_window;
extern BYTE g_registry_config[72];
extern unsigned char g_audio_cleanup_iteration_flag;
extern short g_exe_79e438;
extern short g_exe_79e43c;
extern IDirectSoundBuffer *g_exe_799908[4800];
int __cdecl archive_open(const char *,const char *);
extern char g_open_mode_rb[];             /* "rb" at 35fe4, a variable of the file unit */
int __cdecl archive_close(int);
size_t __cdecl archive_read(void *,size_t,size_t,int);
void __cdecl archive_fatal(const char *);
void __cdecl cleanup_native_f710(unsigned int);
void __cdecl audio_native_fdd0(unsigned short,unsigned short);
void __cdecl host_sound_bank_initialize_f3d0(unsigned int index)
{
    void *block1=0;
    void *block2=0;
    DWORD bytes1=0;
    DWORD bytes2=0;
    char filename[256];
    int file;
    IDirectSoundBuffer **slot;
    if(index>=1200)
        return;
    slot=&g_exe_799908[index*4];
    if(g_exe_799908[index*4]!=0)
        return;
    sprintf(filename,"m:\\language\\sonix\\pc_%ld.esf",index&0xffff);
    file=archive_open(filename,g_open_mode_rb);
    archive_read(&g_host_sound_header_699838,16,1,file);
    if(g_host_sound_header_699838.magic!=0x03465345)
        archive_fatal("PC_CreateSFX(1)");

    PCMWAVEFORMAT pcm;
    memset(&pcm,0,sizeof pcm);
    pcm.wf.wFormatTag=WAVE_FORMAT_PCM;
    pcm.wf.nChannels=1;
    pcm.wf.nSamplesPerSec=g_host_sound_header_699838.rate_word&0xffff;
    pcm.wBitsPerSample=g_host_sound_header_699838.eight_bit?8:16;
    pcm.wf.nBlockAlign=pcm.wBitsPerSample>>3;
    pcm.wf.nAvgBytesPerSec=pcm.wf.nBlockAlign*(g_host_sound_header_699838.rate_word&0xffff);
    DSBUFFERDESC desc;
    memset(&desc,0,sizeof desc);
    desc.dwFlags=(index<1000?DSBCAPS_STATIC:DSBCAPS_LOCSOFTWARE)|
        DSBCAPS_CTRLFREQUENCY|DSBCAPS_CTRLPAN|DSBCAPS_CTRLVOLUME;
    desc.dwSize=sizeof(desc);
    desc.dwBufferBytes=g_host_sound_header_699838.sample_bytes/(g_host_sound_header_699838.eight_bit?2:1);
    /* Genuine PCM prefix passed through the SDK's extended-format parameter. */
    desc.lpwfxFormat=(WAVEFORMATEX *)&pcm;
    if(g_exe_79e440!=0)
        g_exe_79e440->CreateSoundBuffer(&desc,slot,0);
    if(*slot!=0) {
        int state;
        (*slot)->SetCurrentPosition(0);
        (*slot)->SetFrequency(0);
        (*slot)->SetPan(0);
        (*slot)->SetVolume(0);
        /* Actual observed offset; no declared scratch capacity is supplied. */
        BYTE *compressed=(BYTE *)g_host_sound_scratch_699848+0xfffff-(g_host_sound_header_699838.sample_bytes>>2);
        archive_read(compressed,g_host_sound_header_699838.sample_bytes>>2,1,file);
        (*slot)->Lock(0,g_host_sound_header_699838.sample_bytes/(g_host_sound_header_699838.eight_bit?2:1),
                      &block1,&bytes1,&block2,&bytes2,0);
        if(block1!=0 && bytes1!=0) {
            state=0;
            host_sound_decode_2410((const signed char *)compressed,g_host_sound_scratch_699848,(int)g_host_sound_header_699838.sample_bytes,&state);
            if(g_host_sound_header_699838.eight_bit) {
                for(state=0;state<bytes1;++state)
                    ((BYTE *)block1)[state]=(BYTE)(127-(g_host_sound_scratch_699848[state]>>8));
            } else {
                for(state=0;state<(bytes1>>1);++state)
                    ((short *)block1)[state]=g_host_sound_scratch_699848[state];
            }
            (*slot)->Unlock(block1,bytes1,block2,bytes2);
        }
        for(state=1;state<4;++state) {
            g_exe_79e440->DuplicateSoundBuffer(*slot,g_exe_799908+index*4+state);
            if(g_exe_799908[index*4+state]==0) {
                cleanup_native_f710(index);
                break;
            }
        }
    }
    g_host_sound_bank_counters_698ed8[index]=0;
    g_host_sound_loop_flags_698a18[index]=g_host_sound_header_699838.loop_flag;
    archive_close(file);
}

void __cdecl cleanup_native_f710(unsigned int index)
{
    IDirectSoundBuffer **slot;
    unsigned int remaining;

    if (index >= 1200)
        return;
    if (g_audio_cleanup_iteration_flag == 0 && index == 824)
        return;

    slot = g_exe_799908 + index * 4;
    remaining = 4;
    do {
        if (*slot != 0) {
            (*slot)->Stop();
            (*slot)->Release();
            *slot = 0;
        }
        ++slot;
    } while (--remaining != 0);
}

void __cdecl host_sound_bank_restore_f760(void)
{
    int bank;
    DWORD status;
    for (bank = 0; bank < 1200; ++bank) {
        if (g_exe_799908[bank * 4] != 0) {
            g_exe_799908[bank * 4]->GetStatus(&status);
            if (status == DSBSTATUS_BUFFERLOST) {
                g_exe_799908[bank * 4]->Restore();
                cleanup_native_f710(bank);
                host_sound_bank_initialize_f3d0(bank);
            }
        }
    }
}

/* 0 = bank idle, 1 = a lane plays once, 2 = a lane loops. */
int __cdecl host_0f7c0(unsigned int bank)
{
    int lane;
    DWORD status;
    if (bank < 1200 && g_exe_799908[bank * 4] != 0) {
        for (lane = 0; lane < 4; ++lane) {
            g_exe_799908[bank * 4 + lane]->GetStatus(&status);
            if (status & DSBSTATUS_PLAYING)
                return (status & DSBSTATUS_LOOPING) ? 2 : 1;
        }
    }
    return 0;
}

void __cdecl host_audio_poll_f820(void)
{
    int slot;
    DWORD id;
    DWORD status;
    DWORD write_cursor;
    IDirectSoundBuffer *buffer;

    for (slot = 0; slot < 24; ++slot) {
        id = g_host_audio_channel_ids_799848[slot];
        if (id != 0xffffffffUL) {
            g_host_audio_channel_cursors_7998a8[slot] = 0;
            buffer = g_exe_799908[(id & 0xffffUL) + (id >> 16) * 4];
            if (buffer == 0) {
                g_host_audio_channel_ids_799848[slot] = 0xffffffffUL;
            } else if (g_registry_config[0x0e] != 0) {
                buffer->GetStatus(&status);
                if ((status & DSBSTATUS_PLAYING) == 0) {
                    g_host_audio_channel_ids_799848[slot] = 0xffffffffUL;
                } else {
                    /* Native reloads the channel id and sound-bank entry after
                     * GetStatus, before invoking GetCurrentPosition. */
                    id = g_host_audio_channel_ids_799848[slot];
                    buffer = g_exe_799908[(id & 0xffffUL) + (id >> 16) * 4];
                    buffer->GetCurrentPosition(
                        &g_host_audio_channel_cursors_7998a8[slot], &write_cursor);
                }
            }
        }
    }
}

void __cdecl host_0f8d0(BYTE *active)
{
    int voice;
    for (voice = 0; voice < 24; ++voice)
        active[voice] = g_host_audio_channel_ids_799848[voice] != 0xffffffff;
}

/* Round-robin search for a free voice after the last one handed out. */
short __cdecl host_0f900(void)
{
    short voice;
    for (voice = g_host_sound_next_slot_79e448 + 1; ; ++voice) {
        if (voice >= 24)
            voice = 0;
        if (g_host_audio_channel_ids_799848[voice] == 0xffffffff)
            return g_host_sound_next_slot_79e448 = voice;
        if (voice == (short)g_host_sound_next_slot_79e448)
            return -1;
    }
}

short __cdecl host_0f940(unsigned int bank)
{
    short voice;
    int lane;
    if (bank < 1200 && g_exe_799908[bank * 4] != 0 &&
        (g_registry_config[14] != 0 || g_host_sound_loop_flags_698a18[bank] != 0)) {
        voice = host_0f900();
        if (voice != -1) {
            lane = g_host_sound_bank_counters_698ed8[bank];
            g_host_audio_channel_ids_799848[voice] = (lane & 0xffff) | (bank << 16);
            g_exe_799908[lane + bank * 4]->SetVolume(-10000);
            if (g_registry_config[14] != 0)
                g_host_sound_channel_lanes_79e408[voice] = g_host_sound_bank_counters_698ed8[bank];
            g_host_sound_bank_counters_698ed8[bank] = (g_host_sound_bank_counters_698ed8[bank] + 1) % 4;
        }
        return voice;
    }
    return -1;
}

void __cdecl audio_native_fa10(int value, short slot_index)
{
    DWORD id;
    unsigned int bank;
    int lane;
    short slot;
    if (value == -1) {
        slot = (short)slot_index;
        id = g_host_audio_channel_ids_799848[slot];
        if ((id & 0xffff0000UL) == 0x03380000UL ||
            slot < 0 || slot > 24 || id == 0xffffffffUL)
            return;
        bank = id >> 16;
        if (g_exe_799908[bank * 4] == 0)
            return;
        g_exe_799908[bank * 4 + (id & 0xffffUL)]->Stop();
        id = g_host_audio_channel_ids_799848[slot];
        g_exe_799908[(id >> 16) * 4 + (id & 0xffffUL)]->SetCurrentPosition(0);
        g_host_audio_channel_ids_799848[slot] = 0xffffffffUL;
    } else {
        if ((unsigned int)value >= 1200 || value == 824)
            return;
        for (lane = 0; lane < 4; ++lane) {
            if (g_exe_799908[value * 4] != 0) {
                g_exe_799908[value * 4 + lane]->Stop();
                g_exe_799908[value * 4 + lane]->SetCurrentPosition(0);
            }
        }
    }
}

/* Packs (DirectSound pan << 16) | DirectSound volume for 15-bit signed left/right levels. */
long __cdecl host_0fb10(short left, short right)
{
    double loud;
    double diff;
    double pan;
    left <<= 1;
    right <<= 1;
    if (left < 0)
        left = -left;
    if (right < 0)
        right = -right;
    left = ((left >> 1) * g_exe_79e438 >> 14) & 0x3fff;
    right = ((right >> 1) * g_exe_79e43c >> 14) & 0x3fff;
    if (left != 0 && right != 0) {
        loud = left > right ? left : right;
        diff = right - left;
        pan = diff * diff * 10000.0;
        pan = pan / (loud * loud);
        if (pan > 10000.0)
            pan = 10000.0;
    } else {
        pan = 10000.0;
    }
    if (left > right)
        pan = -pan;
    return ((long)pan << 16) | (WORD)g_host_sound_volume_table_690a18[left > right ? left : right];
}

/* bank == -1 addresses one playing voice (and starts its deferred lane); otherwise all lanes of bank. */
void __cdecl host_0fbf0(int bank, short voice, short left, short right)
{
    long level;
    int lane;
    if (bank == -1) {
        if (voice < 0 || voice > 24)
            return;
        if (g_host_audio_channel_ids_799848[voice] == 0xffffffff)
            return;
        bank = g_host_audio_channel_ids_799848[voice] >> 16;
        if (g_exe_799908[bank * 4] == 0)
            return;
        level = host_0fb10(left, right);
        g_exe_799908[bank * 4 + (g_host_audio_channel_ids_799848[voice] & 0xffff)]->SetVolume((level << 16) >> 16);
        g_exe_799908[bank * 4 + (g_host_audio_channel_ids_799848[voice] & 0xffff)]->SetPan(level >> 16);
        if (g_registry_config[14] != 0 && g_host_sound_channel_lanes_79e408[voice] != -1) {
            g_exe_799908[bank * 4 + g_host_sound_channel_lanes_79e408[voice]]->Play(
                0, 0, g_host_sound_loop_flags_698a18[bank] != 0);
            g_host_sound_channel_lanes_79e408[voice] = -1;
        }
    } else if ((unsigned int)bank < 1200 && g_exe_799908[bank * 4] != 0) {
        level = host_0fb10(left, right);
        for (lane = 0; lane < 4; ++lane) {
            g_exe_799908[bank * 4 + lane]->SetVolume((level << 16) >> 16);
            g_exe_799908[bank * 4 + lane]->SetPan(level >> 16);
        }
    }
}

DWORD __cdecl host_sound_primary_format_fd50(DWORD rate)
{
    DWORD previous = 0;
    if (g_exe_79e440 != 0 && g_exe_79e444 != 0) {
        previous = g_host_sound_primary_format_698ec8.wf.nSamplesPerSec;
        memset(&g_host_sound_primary_format_698ec8,0,sizeof(g_host_sound_primary_format_698ec8));
        g_host_sound_primary_format_698ec8.wf.wFormatTag = WAVE_FORMAT_PCM;
        g_host_sound_primary_format_698ec8.wf.nChannels = 2;
        g_host_sound_primary_format_698ec8.wf.nSamplesPerSec = rate;
        g_host_sound_primary_format_698ec8.wBitsPerSample = 16;
        g_host_sound_primary_format_698ec8.wf.nBlockAlign = 4;
        g_host_sound_primary_format_698ec8.wf.nAvgBytesPerSec = rate * 4;
        g_exe_79e444->SetFormat((WAVEFORMATEX *)&g_host_sound_primary_format_698ec8);
    }
    return previous;
}

void __cdecl audio_native_fdd0(unsigned short first, unsigned short second)
{
    g_exe_79e438 = first;
    g_exe_79e43c = second;
}

void __cdecl host_service_fdf0(void)
{
    int index;
    double volume;
    DSBUFFERDESC descriptor;
    g_host_sound_paused_79e44c = 0;
    g_host_sound_volume_table_690a18[0] = -10000;
    for (index = 1; index < 16384; ++index) {
        volume = 1650.0 * log10(index * (1.0 / 16384.0));
        if (volume < -10000.0)
            volume = -10000.0;
        else if (volume > 0.0)
            volume = 0.0;
        g_host_sound_volume_table_690a18[index] = (SHORT)(volume - 200.0);
    }
    audio_native_fdd0((WORD)*(DWORD *)(g_registry_config + 16),
                      (WORD)*(DWORD *)(g_registry_config + 16));
    memset(g_exe_799908,0,sizeof(g_exe_799908));
    memset(g_host_sound_bank_counters_698ed8,0,sizeof(g_host_sound_bank_counters_698ed8));
    memset(g_host_audio_channel_ids_799848,-1,sizeof(g_host_audio_channel_ids_799848));
    memset(g_host_sound_channel_lanes_79e408,-1,sizeof(g_host_sound_channel_lanes_79e408));
    g_host_sound_next_slot_79e448 = 0;
    DirectSoundCreate(0,&g_exe_79e440,0);
    if (g_exe_79e440 != 0) {
        g_exe_79e440->SetCooperativeLevel(g_fatal_owner_window,DSSCL_EXCLUSIVE);
        memset(&descriptor,0,sizeof(descriptor));
        descriptor.dwSize = sizeof(descriptor);
        descriptor.dwFlags = DSBCAPS_PRIMARYBUFFER;
        g_exe_79e440->CreateSoundBuffer(&descriptor,&g_exe_79e444,0);
    }
    host_sound_primary_format_fd50(22050);
}

void __cdecl cleanup_native_ff40(int value)
{
    int index;

    g_audio_cleanup_iteration_flag = (unsigned char)value;
    for (index = 0; index < 1200; ++index)
        cleanup_native_f710(index);
    g_audio_cleanup_iteration_flag = 0;
}

#define RELEASE_COM(slot) \
    do { \
        if ((slot) != 0) { \
            (slot)->Release(); \
            (slot) = 0; \
        } \
    } while (0)

void __cdecl cleanup_native_ff70(void)
{
    cleanup_native_ff40(1);
    RELEASE_COM(g_exe_79e444);
    RELEASE_COM(g_exe_79e440);
}

void __cdecl host_sound_pause_ffb0(void)
{
    int slot;
    DWORD id;
    if (g_host_sound_paused_79e44c == 0) {
        g_host_sound_paused_79e44c = 1;
        host_audio_poll_f820();
        for (slot = 0; slot < 24; ++slot) {
            id = g_host_audio_channel_ids_799848[slot];
            if (id != 0xffffffffUL && g_exe_799908[(id >> 16) * 4] != 0)
                g_exe_799908[(id >> 16) * 4 + (id & 0xffffUL)]->Stop();
        }
    }
}

void __cdecl audio_native_10010(void)
{
    int slot;
    for (slot = 0; slot < 24; ++slot)
        audio_native_fa10(-1, slot);
}

void __cdecl host_sound_resume_10030(void)
{
    int slot;
    DWORD id;
    if (g_host_sound_paused_79e44c != 0) {
        g_host_sound_paused_79e44c = 0;
        host_sound_bank_restore_f760();
        for (slot = 0; slot < 24; ++slot) {
            id = g_host_audio_channel_ids_799848[slot];
            if (id != 0xffffffffUL && g_exe_799908[(id >> 16) * 4] != 0) {
                g_exe_799908[(id >> 16) * 4 + (id & 0xffffUL)]->SetCurrentPosition(
                    g_host_audio_channel_cursors_7998a8[slot]);
                if (g_registry_config[14] != 0) {
                    id = g_host_audio_channel_ids_799848[slot];
                    g_exe_799908[(id >> 16) * 4 + (id & 0xffffUL)]->Play(
                        0, 0, g_host_sound_loop_flags_698a18[id >> 16] != 0);
                }
            }
        }
    }
}
}
/* @zero-storage begin: this object's zero storage in original address order.
 * Explicit zero initializers keep definition order in VC5's .bss; names are provisional. */
extern "C" {
SHORT g_host_sound_volume_table_690a18[16384] = {0};                     /* 690a18 */
BYTE g_host_sound_loop_flags_698a18[1200] = {0};                         /* 698a18 */
PCMWAVEFORMAT g_host_sound_primary_format_698ec8 = {0};                  /* 698ec8 */
short g_host_sound_bank_counters_698ed8[1200] = {0};                     /* 698ed8 */
HostSoundHeaderPrefix g_host_sound_header_699838 = {0};                  /* 699838 */
short g_host_sound_scratch_699848[524288] = {0};                         /* 699848 */
DWORD g_host_audio_channel_ids_799848[24] = {0};                         /* 799848 */
DWORD g_host_audio_channel_cursors_7998a8[24] = {0};                     /* 7998a8 */
IDirectSoundBuffer *g_exe_799908[4800] = {0};                            /* 799908 */
short g_host_sound_channel_lanes_79e408[24] = {0};                       /* 79e408 */
short g_exe_79e438 = 0;                                                  /* 79e438 */
short g_exe_79e43c = 0;                                                  /* 79e43c */
IDirectSound *g_exe_79e440 = 0;                                          /* 79e440 */
IDirectSoundBuffer *g_exe_79e444 = 0;                                    /* 79e444 */
int g_host_sound_next_slot_79e448 = 0;                                   /* 79e448 */
DWORD g_host_sound_paused_79e44c = 0;                                    /* 79e44c */
unsigned char g_audio_cleanup_iteration_flag = 0;                        /* 79e450 */
}
/* @zero-storage end */
