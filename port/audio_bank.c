#include <SDL3/SDL.h>
#include <windows.h>
#include <mmsystem.h>
#include <dsound.h>
#include <math.h>
#include <string.h>
#include "audio_bank.h"
#include "native_cd.h"
#include "../src/pc/host_sound_bank.h"
#include "../src/pc/host_sound_decoder_tables.h"
#include "../src/pc/host_sound_startup.h"

enum {
    bank_count = 1200, lanes_per_bank = 4, voice_count = 24,
    mix_rate = 48000, mix_channels = 2, mix_chunk_frames = 256,
    gain_scale = 65536
};

typedef struct AudioLane {
    unsigned int cursor, phase;
    int left_gain, right_gain;
    bool playing;
} AudioLane;

typedef struct AudioBank {
    SDL_AudioSpec format;
    void *pcm;
    unsigned int bytes;
    AudioLane lanes[lanes_per_bank];
} AudioBank;

/* Diagnostic PCM fixture. Windowed gameplay uses the canonical DirectSound
 * bank and voice providers, which own their buffers and cursors. */
static AudioBank banks[bank_count];
static SDL_AudioDeviceID audio_device;
static SDL_AudioStream *mix_stream;
static bool original_sound;
#ifdef HERCULES_TRACE_ENG1
static void (*capture_mix)(const void *, size_t);
static unsigned long submitted_frames;
/* One block is the maximum quantum used by the direct host drive. */
enum { capture_frames = mix_rate * 33 / 1000 };
static Sint16 captured_mix[capture_frames * mix_channels];
static unsigned int captured_frames;
#endif
extern unsigned long g_host_audio_channel_ids_799848[24];
extern unsigned long g_host_audio_channel_cursors_7998a8[24];
extern unsigned char g_host_sound_loop_flags_698a18[1200];
extern unsigned char g_registry_config[72];
extern short __cdecl host_0f900(void);
extern long __cdecl host_0fb10(short left, short right);
extern void __cdecl cleanup_native_ff40(int release);
extern char g_archive_read_mode[];
extern int __cdecl archive_open(const char *, const char *);
extern size_t __cdecl archive_read(void *, size_t, size_t, int);
extern int __cdecl archive_close(int);
extern _Noreturn void __cdecl archive_fatal(const char *);
extern HWND g_fatal_owner_window;
extern IDirectSound *g_exe_79e440;
extern IDirectSoundBuffer *g_exe_79e444;
extern void __cdecl host_service_fdf0(void);
extern void __cdecl directsound_host_sound_bank_initialize_f3d0(unsigned int);
extern void __cdecl directsound_host_audio_poll_f820(void);
extern int __cdecl directsound_host_0f7c0(unsigned int);
extern short __cdecl directsound_host_0f940(unsigned int);
extern void __cdecl directsound_audio_native_fa10(int, short);
extern void __cdecl directsound_host_0fbf0(int, short, short, short);
extern void __cdecl directsound_cleanup_native_f710(unsigned int);
extern unsigned char g_audio_cleanup_iteration_flag;

void __cdecl host_sound_bank_initialize_f3d0(unsigned int index)
{
    char name[256];
    AudioBank *bank;
    HostSoundHeaderPrefix *header = &g_host_sound_header_699838;
    signed char *compressed;
    short *decoded;
    unsigned int i;
    unsigned long bytes;
    bool narrow;
    int file;
    int decoder_state = 0;

    if (original_sound) {
        directsound_host_sound_bank_initialize_f3d0(index);
        return;
    }
    /* EXE 0xf3d0, host_sound_bank.cpp. Decode the ESF payload via EXE 2410. */
    if (index >= bank_count || banks[index].pcm)
        return;
    SDL_snprintf(name, sizeof(name), g_host_sound_filename_format, (long)index);
    file = archive_open(name, g_archive_read_mode);
    if (archive_read(header, sizeof(*header), 1, file) != 1 || header->magic != 0x03465345)
        archive_fatal(g_host_sound_create_error);
    bytes = header->sample_bytes;
    if (!bytes || bytes > 0xffffe || (bytes & 1) || !(header->rate_word & 0xffff))
        archive_fatal("ESF has an unsupported decoded size or rate");
    /* F3D0 ends each packed read just before its loader-zero scratch byte
     * at +0xfffff. The decoder uses its high nibble for a trailing sample. */
    compressed = SDL_calloc(bytes / 4 + 1, 1);
    decoded = SDL_malloc(bytes);
    if (!compressed || !decoded || archive_read(compressed, 1, bytes / 4, file) != bytes / 4)
        archive_fatal(g_host_sound_create_error);
    archive_close(file);
    host_sound_decode_2410(compressed, decoded, (int)bytes, &decoder_state);
    SDL_free(compressed);

    bank = &banks[index];
    narrow = (header->flags & 0xff00) != 0;
    bank->pcm = decoded;
    bank->bytes = (unsigned int)(narrow ? bytes / 2 : bytes);
    bank->format = (SDL_AudioSpec){narrow ? SDL_AUDIO_U8 : SDL_AUDIO_S16LE, 1,
                                   (int)(header->rate_word & 0xffff)};
    if (narrow) {
        unsigned char *pcm = bank->pcm;
        for (i = 0; i < bytes / 2; ++i)
            pcm[i] = (unsigned char)(127 - (decoded[i] >> 8));
    }
    g_host_sound_bank_counters_698ed8[index] = 0;
    g_host_sound_loop_flags_698a18[index] = (unsigned char)header->flags;
}

extern void __cdecl cleanup_native_9e10(void);
extern void __cdecl canonical_cd_play_9e60(DWORD, DWORD);

void __cdecl host_cd_play_9e60(unsigned long start, unsigned long end)
{
    static bool gap_reported;
    if (g_registry_config[13] == 1 && !native_cd_ready() && !gap_reported) {
        SDL_Log("CD audio unavailable. No original optical audio track is mounted.");
        gap_reported = true;
    }
    canonical_cd_play_9e60(start, end);
}

void initialize_headless_audio(void)
{
    unsigned int index;
    /* EXE 0xfdf0, host_sound_startup.cpp. All lanes start unassigned. */
    memset(g_host_audio_channel_ids_799848, 0xff, sizeof(g_host_audio_channel_ids_799848));
    memset(g_host_sound_channel_lanes_79e408, 0xff, sizeof(g_host_sound_channel_lanes_79e408));
    g_host_sound_volume_table_690a18[0] = -10000;
    for (index = 1; index < 16384; ++index)
        g_host_sound_volume_table_690a18[index] = (short)(1650.0 * log10(index / 16384.0) - 200.0);
}

bool open_native_audio_device(void)
{
    const SDL_AudioSpec format = {SDL_AUDIO_S16LE, mix_channels, mix_rate};
    if (!SDL_InitSubSystem(SDL_INIT_AUDIO))
        return false;
    audio_device = SDL_OpenAudioDevice(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &format);
    if (!audio_device)
        return false;
    mix_stream = SDL_CreateAudioStream(&format, &format);
    if (mix_stream && SDL_BindAudioStream(audio_device, mix_stream))
        return true;
    SDL_DestroyAudioStream(mix_stream);
    SDL_CloseAudioDevice(audio_device);
    mix_stream = NULL;
    audio_device = 0;
    return false;
}

bool open_original_sound_device(void *window)
{
    if (!window)
        return SDL_SetError("DirectSound requires the SDL window's Win32 HWND");
    g_fatal_owner_window = window;
    original_sound = true;
    host_service_fdf0();
    return (g_exe_79e440 && g_exe_79e444) || SDL_SetError("Canonical DirectSound startup did not create its primary buffer");
}

void native_audio_without_device(void) { original_sound = true; }

bool mount_native_cd(const char *cue_path)
{
    if (!audio_device) {
        /* In the DirectSound runtime SDL plays only the installed CD cue. */
        if (!SDL_InitSubSystem(SDL_INIT_AUDIO))
            return false;
        audio_device = SDL_OpenAudioDevice(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, NULL);
        if (!audio_device)
            return false;
    }
    return native_cd_mount(cue_path, audio_device);
}

void close_native_audio_device(void)
{
    native_cd_close();
    SDL_DestroyAudioStream(mix_stream);
    if (audio_device)
        SDL_CloseAudioDevice(audio_device);
    mix_stream = NULL;
    audio_device = 0;
}

/* EXE FF70 releases the sound voices before A120 shuts down CD audio. */
void __cdecl cleanup_native_ff70(void)
{
    cleanup_native_ff40(1);
    if (g_exe_79e444) {
        g_exe_79e444->lpVtbl->Release(g_exe_79e444);
        g_exe_79e444 = NULL;
    }
    if (g_exe_79e440) {
        g_exe_79e440->lpVtbl->Release(g_exe_79e440);
        g_exe_79e440 = NULL;
    }
    SDL_DestroyAudioStream(mix_stream);
    mix_stream = NULL;
}

void __cdecl cleanup_native_a120(void)
{
    cleanup_native_9e10();
    close_native_audio_device();
}

static AudioLane *voice_lane(unsigned long id)
{
    unsigned long bank = id >> 16;
    unsigned long lane = id & 0xffffUL;
    return bank < bank_count && lane < lanes_per_bank && banks[bank].pcm ? &banks[bank].lanes[lane] : NULL;
}

static int sample_at(const AudioBank *bank, unsigned int cursor)
{
    if (bank->format.format == SDL_AUDIO_U8)
        return (((const unsigned char *)bank->pcm)[cursor] - 128) * 256;
    return ((const Sint16 *)bank->pcm)[cursor / sizeof(Sint16)];
}

static void mix_lane(const AudioBank *bank, AudioLane *lane, bool loops, int *mix, unsigned int frames)
{
    unsigned int frame;
    unsigned int width = SDL_AUDIO_BYTESIZE(bank->format.format);
    /* Cursor stays in decoded source bytes for EXE F820. Integer phase
     * advances independently of SDL device requests and callback threads. */
    for (frame = 0; frame < frames && lane->playing; ++frame) {
        int sample = sample_at(bank, lane->cursor);
        mix[frame * 2] += (sample * lane->left_gain) / gain_scale;
        mix[frame * 2 + 1] += (sample * lane->right_gain) / gain_scale;
        lane->phase += (unsigned int)bank->format.freq;
        lane->cursor += (lane->phase / mix_rate) * width;
        lane->phase %= mix_rate;
        if (lane->cursor >= bank->bytes) {
            if (loops)
                lane->cursor %= bank->bytes;
            else {
                lane->cursor = bank->bytes;
                lane->playing = false;
            }
        }
    }
}

static void mix_block(unsigned int frames)
{
    unsigned int voice, i;
    int mix[mix_chunk_frames * mix_channels] = {0};
    Sint16 pcm[mix_chunk_frames * mix_channels];
    bool visited[bank_count][lanes_per_bank] = {{false}};
    for (voice = 0; voice < voice_count; ++voice) {
        unsigned long id = g_host_audio_channel_ids_799848[voice];
        AudioLane *lane = voice_lane(id);
        unsigned int bank_id = id >> 16;
        if (!lane || !lane->playing)
            continue;
        if (visited[bank_id][id & 0xffff])
            continue;
        visited[bank_id][id & 0xffff] = true;
        mix_lane(&banks[bank_id], lane, g_host_sound_loop_flags_698a18[bank_id] != 0, mix, frames);
    }
    for (i = 0; i < frames * mix_channels; ++i)
        pcm[i] = (Sint16)SDL_clamp(mix[i], -32768, 32767);
    if (mix_stream && !SDL_PutAudioStreamData(mix_stream, pcm, (int)(frames * mix_channels * sizeof(*pcm))))
        archive_fatal(SDL_GetError());
#ifdef HERCULES_TRACE_ENG1
    if (mix_stream)
        submitted_frames += frames;
    if (capture_mix) {
        memcpy(captured_mix + captured_frames * mix_channels, pcm, frames * mix_channels * sizeof(*pcm));
        captured_frames += frames;
    }
#endif
}

void advance_native_audio(unsigned int elapsed_ms)
{
    native_cd_pump();
    if (original_sound)
        return;
    unsigned int frames = elapsed_ms * (mix_rate / 1000);
#ifdef HERCULES_TRACE_ENG1
    captured_frames = 0;
    if (capture_mix && frames > capture_frames)
        archive_fatal("audio capture quantum exceeds one engine step");
#endif
    while (frames) {
        unsigned int chunk = SDL_min(frames, mix_chunk_frames);
        mix_block(chunk);
        frames -= chunk;
    }
#ifdef HERCULES_TRACE_ENG1
    if (capture_mix && captured_frames)
        capture_mix(captured_mix, captured_frames * mix_channels * sizeof(*captured_mix));
#endif
}

#ifdef HERCULES_TRACE_ENG1
void native_audio_capture(void (*observe)(const void *, size_t))
{
    capture_mix = observe;
}

unsigned long native_audio_submitted_frames(void)
{
    return submitted_frames;
}
#endif

void __cdecl host_audio_poll_f820(void)
{
    unsigned int voice;

    if (original_sound) {
        directsound_host_audio_poll_f820();
        return;
    }
    /* EXE 0xf820, host_warm_delivery.cpp. Publish status and cursors to
     * the same canonical channel map as the libsnd-style callbacks. */
    for (voice = 0; voice < voice_count; ++voice) {
        unsigned long id = g_host_audio_channel_ids_799848[voice];
        AudioLane *lane = voice_lane(id);
        if (id == 0xffffffffUL)
            continue;
        g_host_audio_channel_cursors_7998a8[voice] = 0;
        if (!lane || (g_registry_config[14] && !lane->playing))
            g_host_audio_channel_ids_799848[voice] = 0xffffffffUL;
        else if (g_registry_config[14])
            g_host_audio_channel_cursors_7998a8[voice] = (unsigned long)lane->cursor;
    }
}

/* EXE 0xf7c0, host_sound_voice_0f7c0.cpp. */
int __cdecl host_0f7c0(unsigned int bank)
{
    unsigned int lane;
    if (original_sound)
        return directsound_host_0f7c0(bank);
    if (bank < bank_count && banks[bank].pcm) {
        for (lane = 0; lane < lanes_per_bank; ++lane) {
            if (banks[bank].lanes[lane].playing)
                return g_host_sound_loop_flags_698a18[bank] ? 2 : 1;
        }
    }
    return 0;
}

short __cdecl host_0f940(unsigned int bank)
{
    short voice;
    unsigned int lane;

    if (original_sound)
        return directsound_host_0f940(bank);
    /* EXE 0xf940, host_sound_voice_0f7c0.cpp. F900 owns voice selection. */
    if (bank >= bank_count || !banks[bank].pcm ||
        (!g_registry_config[14] && !g_host_sound_loop_flags_698a18[bank]))
        return -1;
    voice = host_0f900();
    if (voice < 0)
        return -1;
    lane = g_host_sound_bank_counters_698ed8[bank];
    banks[bank].lanes[lane].left_gain = 0;
    banks[bank].lanes[lane].right_gain = 0;
    g_host_audio_channel_ids_799848[voice] = (bank << 16) | lane;
    if (g_registry_config[14])
        g_host_sound_channel_lanes_79e408[voice] = (short)lane;
    g_host_sound_bank_counters_698ed8[bank] = (WORD)((lane + 1) % lanes_per_bank);
    return voice;
}

static void apply_lane_levels(AudioLane *lane, long packed)
{
    /* FB10 returns centibels. DirectSound pan attenuates the farther side. */
    int pan = (short)(packed >> 16);
    int volume = (short)packed;
    int left = volume - SDL_max(pan, 0);
    int right = volume + SDL_min(pan, 0);
    lane->left_gain = (int)(gain_scale * pow(10.0, SDL_min(left, 0) / 2000.0) + 0.5);
    lane->right_gain = (int)(gain_scale * pow(10.0, SDL_min(right, 0) / 2000.0) + 0.5);
}

static void stop_lane(AudioLane *lane)
{
    lane->playing = false;
    lane->cursor = 0;
    lane->phase = 0;
}

void __cdecl audio_native_fa10(int bank, short voice)
{
    if (original_sound) {
        directsound_audio_native_fa10(bank, voice);
        return;
    }
    /* EXE 0xfa10, host_sound_channels.cpp. Treat bank 824 as reserved
     * both for a single voice release and for a bank-wide stop. */
    if (bank == -1) {
        unsigned long id;
        AudioLane *lane;
        if (voice < 0 || voice >= voice_count)
            return;
        id = g_host_audio_channel_ids_799848[voice];
        lane = voice_lane(id);
        if (!lane || (id >> 16) == 824)
            return;
        stop_lane(lane);
        g_host_audio_channel_ids_799848[voice] = 0xffffffffUL;
    } else if ((unsigned int)bank < bank_count && bank != 824 && banks[bank].pcm) {
        unsigned int lane;
        for (lane = 0; lane < lanes_per_bank; ++lane)
            stop_lane(&banks[bank].lanes[lane]);
    }
}

void __cdecl host_0fbf0(int bank, short voice, short left, short right)
{
    long packed;
    if (original_sound) {
        directsound_host_0fbf0(bank, voice, left, right);
        return;
    }
    if (bank == -1) {
        unsigned long id;
        AudioLane *lane;
        if (voice < 0 || voice >= voice_count)
            return;
        id = g_host_audio_channel_ids_799848[voice];
        lane = voice_lane(id);
        if (!lane)
            return;
        apply_lane_levels(lane, host_0fb10(left, right));
        /* EXE 0xfbf0, host_sound_voice_0f7c0.cpp. Creation and Play are
         * separate. Start the deferred buffer only on the first update. */
        if (g_registry_config[14] && g_host_sound_channel_lanes_79e408[voice] != -1) {
            if (!lane->playing) {
                lane->cursor = 0;
                lane->playing = true;
            }
            g_host_sound_channel_lanes_79e408[voice] = -1;
        }
    } else if ((unsigned int)bank < bank_count && banks[bank].pcm) {
        unsigned int lane;
        packed = host_0fb10(left, right);
        for (lane = 0; lane < lanes_per_bank; ++lane)
            apply_lane_levels(&banks[bank].lanes[lane], packed);
    }
}

/* EXE 0xf710, src/pc/audio_bank_release.cpp. The reserved index 824 is
 * kept for ordinary resets. Mix output already submitted remains queued. */
void __cdecl cleanup_native_f710(unsigned int bank)
{
    AudioBank *sample;
    if (original_sound) {
        directsound_cleanup_native_f710(bank);
        return;
    }
    if (bank >= bank_count || (bank == 824 && g_audio_cleanup_iteration_flag == 0))
        return;
    sample = &banks[bank];
    SDL_free(sample->pcm);
    memset(sample, 0, sizeof(*sample));
}

extern void __cdecl empty_host_callback(void);

/* Both cdecl call shapes fold to the original BE30 RET. Independent
 * binding evidence is evidence/q5_name_reconciliation_2026_11_26.json. */
void __cdecl host_sound_stub_1(short sequence)
{
    (void)sequence;
    empty_host_callback();
}

void __cdecl host_sound_stub_2(short left, short right)
{
    (void)left;
    (void)right;
    empty_host_callback();
}

void __cdecl host_sound_stub_3(short sequence, short left, short right)
{
    (void)sequence;
    (void)left;
    (void)right;
    empty_host_callback();
}

void __cdecl host_sound_stub_attr(void *attributes, short left, short right)
{
    (void)attributes;
    (void)left;
    (void)right;
    empty_host_callback();
}
