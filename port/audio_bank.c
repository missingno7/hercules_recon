#include <SDL3/SDL.h>
#include <math.h>
#include <string.h>
#include "../src/pc/host_sound_bank.h"
#include "../src/pc/host_sound_decoder_tables.h"
#include "../src/pc/host_sound_startup.h"

enum { bank_count = 1200, lanes_per_bank = 4, voice_count = 24 };

typedef struct AudioLane {
    SDL_AudioStream *stream;
    int cursor;
    unsigned int remainder;
    short pan;
    bool playing;
} AudioLane;

typedef struct AudioBank {
    SDL_AudioSpec format;
    void *pcm;
    int bytes;
    AudioLane lanes[lanes_per_bank];
} AudioBank;

/* A software clock drains the four lane streams. The headless host opens
 * no playback device, and a bank owns one shared decoded PCM allocation. */
static AudioBank banks[bank_count];
static unsigned long logical_audio_ms;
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
        bank->lanes[lane].stream = SDL_CreateAudioStream(&bank->format, &bank->format);
        if (!bank->lanes[lane].stream)
            archive_fatal(SDL_GetError());
    }
    g_host_sound_bank_counters_698ed8[index] = 0;
    g_host_sound_loop_flags_698a18[index] = (unsigned char)header->flags;
}

extern unsigned long g_exe_96e62c, g_exe_96e620, g_exe_96e61c, g_exe_96e628, g_exe_96e624;
extern int g_exe_91c46c; /* EXE 0x9e60 publishes the clock-reset request. */

void __cdecl cleanup_native_9e10(void)
{
    /* EXE 0x9e10, audio_cleanup_dependencies.c. No optical audio device
     * is opened by the headless host. Reset its shared CD timing cells. */
    g_exe_96e62c = 0;
    g_exe_96e620 = 0;
    g_exe_96e61c = 0;
    g_exe_96e628 = 0;
    g_exe_96e624 = 0;
}

void __cdecl host_cd_play_9e60(unsigned long start, unsigned long end)
{
    /* EXE 0x9e60, host_cd_play.c. The absent-device branch retains the
     * request and clock-reset effect without opening a physical drive. */
    cleanup_native_9e10();
    g_exe_96e61c = start;
    g_exe_96e620 = end;
    g_exe_96e624 = logical_audio_ms;
    g_exe_91c46c = 1;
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

static AudioLane *voice_lane(unsigned long id)
{
    unsigned long bank = id >> 16;
    unsigned long lane = id & 0xffffUL;
    return bank < bank_count && lane < lanes_per_bank && banks[bank].pcm ? &banks[bank].lanes[lane] : NULL;
}

static void queue_lane(AudioBank *bank, AudioLane *lane)
{
    if (!SDL_PutAudioStreamData(lane->stream, bank->pcm, bank->bytes) || !SDL_FlushAudioStream(lane->stream))
        archive_fatal(SDL_GetError());
    lane->playing = true;
    lane->cursor = 0;
}

void advance_headless_audio(unsigned int elapsed_ms)
{
    unsigned int bank_id, voice;
    unsigned char scratch[512];
    bool visited[bank_count][lanes_per_bank] = {{false}};

    logical_audio_ms += elapsed_ms;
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
    if (!SDL_SetAudioStreamGain(banks[bank].lanes[lane].stream, 0.00001f))
        archive_fatal(SDL_GetError());
    g_host_audio_channel_ids_799848[voice] = (bank << 16) | lane;
    if (g_registry_config[14])
        g_host_sound_channel_lanes_79e408[voice] = (short)lane;
    g_host_sound_bank_counters_698ed8[bank] = (WORD)((lane + 1) % lanes_per_bank);
    return voice;
}

static void apply_lane_levels(AudioLane *lane, long packed)
{
    lane->pan = (short)(packed >> 16);
    if (!SDL_SetAudioStreamGain(lane->stream, (float)pow(10.0, (short)packed / 2000.0)))
        archive_fatal(SDL_GetError());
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
    }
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
