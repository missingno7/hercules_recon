#include <SDL3/SDL.h>
#include <math.h>
#include <string.h>
#include "native_cd.h"
#include "../src/pc/host_sound_bank.h"
#include "../src/pc/host_sound_decoder_tables.h"
#include "../src/pc/host_sound_startup.h"

enum { bank_count = 1200, lanes_per_bank = 4, voice_count = 24 };

typedef struct AudioLane {
    SDL_AudioStream *stream;
    SDL_AudioStream *right_stream;
    int cursor;
    unsigned int remainder;
    bool playing;
} AudioLane;

typedef struct AudioBank {
    SDL_AudioSpec format;
    void *pcm;
    void *stereo_pcm;
    int bytes;
    AudioLane lanes[lanes_per_bank];
} AudioBank;

/* A bank owns decoded PCM shared by its four playback lanes. The headless
 * host drains mono streams with the software clock. */
static AudioBank banks[bank_count];
static unsigned long logical_audio_ms;
static SDL_AudioDeviceID audio_device;
extern unsigned long g_host_audio_channel_ids_799848[24];
extern unsigned long g_host_audio_channel_cursors_7998a8[24];
extern unsigned char g_host_sound_loop_flags_698a18[1200];
extern unsigned char g_registry_config[72];
extern short __cdecl host_0f900(void);
extern long __cdecl host_0fb10(short left, short right);
extern char g_archive_read_mode[];
extern int __cdecl archive_open(const char *, const char *);
extern size_t __cdecl archive_read(void *, size_t, size_t, int);
extern int __cdecl archive_close(int);
extern _Noreturn void __cdecl archive_fatal(const char *);
unsigned char g_audio_cleanup_iteration_flag;

void __cdecl host_sound_bank_initialize_f3d0(unsigned int index)
{
    char name[256];
    AudioBank *bank;
    HostSoundHeaderPrefix *header = &g_host_sound_header_699838;
    signed char *compressed;
    short *decoded;
    unsigned int lane, i;
    unsigned long bytes;
    bool narrow;
    int file;
    int decoder_state = 0;

    /* EXE 0xf3d0, host_sound_bank.cpp. Decode the actual ESF payload via
     * EXE 2410 and create four independent SDL streams for the bank. */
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
    bank->bytes = (int)(narrow ? bytes / 2 : bytes);
    bank->format = (SDL_AudioSpec){narrow ? SDL_AUDIO_U8 : SDL_AUDIO_S16LE, 1,
                                   (int)(header->rate_word & 0xffff)};
    if (narrow) {
        unsigned char *pcm = bank->pcm;
        for (i = 0; i < bytes / 2; ++i)
            pcm[i] = (unsigned char)(127 - (decoded[i] >> 8));
    }
    for (lane = 0; lane < lanes_per_bank; ++lane) {
        AudioLane *voice = &bank->lanes[lane];
        SDL_AudioSpec format = bank->format;
        if (audio_device)
            format.channels = 2;
        voice->stream = SDL_CreateAudioStream(&format, &format);
        if (!voice->stream)
            archive_fatal(SDL_GetError());
        if (audio_device) {
            const int left[] = {0, -1}, right[] = {-1, 1};
            voice->right_stream = SDL_CreateAudioStream(&format, &format);
            if (!voice->right_stream || !SDL_SetAudioStreamInputChannelMap(voice->stream, left, 2) ||
                !SDL_SetAudioStreamInputChannelMap(voice->right_stream, right, 2) ||
                !SDL_BindAudioStream(audio_device, voice->stream) ||
                !SDL_BindAudioStream(audio_device, voice->right_stream))
                archive_fatal(SDL_GetError());
        }
    }
    if (audio_device) {
        size_t width = SDL_AUDIO_BYTESIZE(bank->format.format);
        const unsigned char *mono = bank->pcm;
        unsigned char *stereo = SDL_malloc(2 * bank->bytes);
        if (!stereo)
            archive_fatal(SDL_GetError());
        bank->stereo_pcm = stereo;
        for (i = 0; i < (unsigned int)bank->bytes; i += width) {
            memcpy(stereo + 2 * i, mono + i, width);
            memcpy(stereo + 2 * i + width, mono + i, width);
        }
    }
    g_host_sound_bank_counters_698ed8[index] = 0;
    g_host_sound_loop_flags_698a18[index] = (unsigned char)header->flags;
}

extern unsigned long g_exe_96e62c, g_exe_96e620, g_exe_96e61c, g_exe_96e628, g_exe_96e624;
extern int g_exe_91c46c; /* EXE 0x9e60 publishes the clock-reset request. */

void __cdecl cleanup_native_9e10(void)
{
    /* EXE 0x9e10, audio_cleanup_dependencies.c. Stop the CD stream and reset
     * the shared CD timing cells. */
    native_cd_stop();
    g_exe_96e62c = 0;
    g_exe_96e620 = 0;
    g_exe_96e61c = 0;
    g_exe_96e628 = 0;
    g_exe_96e624 = 0;
}

void __cdecl host_cd_play_9e60(unsigned long start, unsigned long end)
{
    static bool gap_reported;
    /* EXE 0x9e60, host_cd_play.c. Retain the request and clock-reset effect
     * even on the absent-device branch. */
    cleanup_native_9e10();
    g_exe_96e61c = start;
    g_exe_96e620 = end;
    g_exe_96e624 = logical_audio_ms;
    g_exe_91c46c = 1;
    if (native_cd_ready()) {
        g_exe_96e62c = native_cd_play(start, end);
        if (!g_exe_96e62c)
            SDL_Log("CD audio request failed: %s", SDL_GetError());
    } else if (!gap_reported) {
        SDL_Log("CD audio unavailable. No original optical audio track is mounted.");
        gap_reported = true;
    }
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
    if (!SDL_InitSubSystem(SDL_INIT_AUDIO))
        return false;
    audio_device = SDL_OpenAudioDevice(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, NULL);
    return audio_device != 0;
}

bool mount_native_cd(const char *cue_path)
{
    if (!audio_device)
        return SDL_SetError("SDL audio device unavailable");
    return native_cd_mount(cue_path, audio_device);
}

void close_native_audio_device(void)
{
    native_cd_close();
    if (audio_device)
        SDL_CloseAudioDevice(audio_device);
}

static AudioLane *voice_lane(unsigned long id)
{
    unsigned long bank = id >> 16;
    unsigned long lane = id & 0xffffUL;
    return bank < bank_count && lane < lanes_per_bank && banks[bank].pcm ? &banks[bank].lanes[lane] : NULL;
}

static void queue_lane(AudioBank *bank, AudioLane *lane)
{
    if (lane->right_stream) {
        if (!SDL_PutAudioStreamData(lane->stream, bank->stereo_pcm, 2 * bank->bytes) ||
            !SDL_PutAudioStreamData(lane->right_stream, bank->stereo_pcm, 2 * bank->bytes) ||
            !SDL_FlushAudioStream(lane->stream) || !SDL_FlushAudioStream(lane->right_stream))
            archive_fatal(SDL_GetError());
    } else if (!SDL_PutAudioStreamData(lane->stream, bank->pcm, bank->bytes) || !SDL_FlushAudioStream(lane->stream)) {
        archive_fatal(SDL_GetError());
    }
    lane->playing = true;
    lane->cursor = 0;
}

void advance_headless_audio(unsigned int elapsed_ms)
{
    unsigned int bank_id, voice;
    unsigned char scratch[512];
    bool visited[bank_count][lanes_per_bank] = {{false}};

    logical_audio_ms += elapsed_ms;
    native_cd_pump();
    if (g_exe_96e62c && logical_audio_ms - g_exe_96e624 >=
        (((g_exe_96e620 >> 8 & 255) - (g_exe_96e61c >> 8 & 255)) * 60 +
         (g_exe_96e620 & 255) - (g_exe_96e61c & 255)) * 1000)
        /* EXE 0x9cd0, host_cd_timer.c. Repeat the requested range. */
        host_cd_play_9e60(g_exe_96e61c, g_exe_96e620);
    for (voice = 0; voice < voice_count; ++voice) {
        unsigned long id = g_host_audio_channel_ids_799848[voice];
        AudioLane *lane = voice_lane(id);
        AudioBank *bank;
        unsigned int samples, remaining;
        if (!lane || !lane->playing)
            continue;
        bank_id = id >> 16;
        if (visited[bank_id][id & 0xffff])
            continue;
        visited[bank_id][id & 0xffff] = true;
        bank = &banks[bank_id];
        if (lane->right_stream) {
            int queued = SDL_GetAudioStreamQueued(lane->stream);
            int right_queued = SDL_GetAudioStreamQueued(lane->right_stream);
            if (queued < 0 || right_queued < 0)
                archive_fatal(SDL_GetError());
            queued = SDL_max(queued, right_queued);
            lane->cursor = bank->bytes - queued / 2;
            if (queued == 0) {
                if (g_host_sound_loop_flags_698a18[bank_id])
                    queue_lane(bank, lane);
                else
                    lane->playing = false;
            }
            continue;
        }
        samples = (unsigned int)bank->format.freq * elapsed_ms + lane->remainder;
        lane->remainder = samples % 1000;
        remaining = (samples / 1000) * SDL_AUDIO_BYTESIZE(bank->format.format);
        while (remaining && lane->playing) {
            unsigned int wanted = remaining < sizeof(scratch) ? remaining : sizeof(scratch);
            int read = SDL_GetAudioStreamData(lane->stream, scratch, (int)wanted);
            if (read < 0)
                archive_fatal(SDL_GetError());
            if (!read && lane->cursor < bank->bytes)
                archive_fatal("SDL audio stream ended before its decoded extent");
            remaining -= (unsigned int)read;
            lane->cursor += read;
            if (read == 0 || lane->cursor >= bank->bytes) {
                if (g_host_sound_loop_flags_698a18[bank_id])
                    queue_lane(bank, lane);
                else
                    lane->playing = false;
            }
        }
    }
}

void __cdecl host_audio_poll_f820(void)
{
    unsigned int voice;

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

    /* EXE 0xf940, host_sound_voice_0f7c0.cpp. F900 owns voice selection. */
    if (bank >= bank_count || !banks[bank].pcm ||
        (!g_registry_config[14] && !g_host_sound_loop_flags_698a18[bank]))
        archive_fatal("TITLE sound needs a loaded ESF bank and an available voice");
    voice = host_0f900();
    if (voice < 0)
        archive_fatal("TITLE sound voice pool is full");
    lane = g_host_sound_bank_counters_698ed8[bank];
    if (!SDL_SetAudioStreamGain(banks[bank].lanes[lane].stream, 0.00001f) ||
        (banks[bank].lanes[lane].right_stream &&
         !SDL_SetAudioStreamGain(banks[bank].lanes[lane].right_stream, 0.00001f)))
        archive_fatal(SDL_GetError());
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
    int left = lane->right_stream ? volume - SDL_max(pan, 0) : volume;
    int right = volume + SDL_min(pan, 0);
    if (!SDL_SetAudioStreamGain(lane->stream, (float)pow(10.0, left / 2000.0)) ||
        (lane->right_stream && !SDL_SetAudioStreamGain(lane->right_stream, (float)pow(10.0, right / 2000.0))))
        archive_fatal(SDL_GetError());
}

static void stop_lane(AudioLane *lane)
{
    if ((lane->stream && !SDL_ClearAudioStream(lane->stream)) ||
        (lane->right_stream && !SDL_ClearAudioStream(lane->right_stream)))
        archive_fatal(SDL_GetError());
    lane->playing = false;
    lane->cursor = 0;
    lane->remainder = 0;
}

void __cdecl audio_native_fa10(int bank, short voice)
{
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
            AudioBank *sample = &banks[id >> 16];
            if (!lane->playing)
                queue_lane(sample, lane);
            g_host_sound_channel_lanes_79e408[voice] = -1;
        }
    } else if ((unsigned int)bank < bank_count && banks[bank].pcm) {
        unsigned int lane;
        packed = host_0fb10(left, right);
        for (lane = 0; lane < lanes_per_bank; ++lane)
            apply_lane_levels(&banks[bank].lanes[lane], packed);
    }
}

/* EXE 0xf710, src/pc/audio_bank_release.cpp. Destruction of an SDL stream
 * replaces Stop/Release. The reserved index 824 is kept for ordinary resets. */
void __cdecl cleanup_native_f710(unsigned int bank)
{
    unsigned int lane;
    AudioBank *sample;
    if (bank >= bank_count || (bank == 824 && g_audio_cleanup_iteration_flag == 0))
        return;
    sample = &banks[bank];
    for (lane = 0; lane < lanes_per_bank; ++lane) {
        if (sample->lanes[lane].stream)
            SDL_DestroyAudioStream(sample->lanes[lane].stream);
        if (sample->lanes[lane].right_stream)
            SDL_DestroyAudioStream(sample->lanes[lane].right_stream);
    }
    SDL_free(sample->pcm);
    SDL_free(sample->stereo_pcm);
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
