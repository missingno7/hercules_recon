#include "native_cd.h"

#include <windows.h>
#include <mmsystem.h>
#include <stdio.h>
#include <string.h>

enum { sectors_per_second = 75, sector_bytes = 2352, batch_sectors = 15 };

static SDL_IOStream *disc;
static SDL_AudioStream *stream;
static Sint64 audio_first_sector, disc_sectors, next_sector, end_sector;

static DWORD cd_endpoint(DWORD tmsf)
{
    return (DWORD)MCI_TMSF_TRACK(tmsf) << 16 | (DWORD)MCI_TMSF_MINUTE(tmsf) << 8 |
           (DWORD)MCI_TMSF_SECOND(tmsf);
}

MCIERROR __cdecl native_mci_cd_command(LPCSTR command, LPSTR reply, UINT bytes, HWND notify)
{
    int from, to, end = 0;
    if (notify)
        return MCIERR_UNSUPPORTED_FUNCTION;
    if (strcmp(command, "close cdaudio wait") == 0 && !reply && !bytes) {
        native_cd_close();
        return 0;
    }
    if (!native_cd_ready())
        return MCIERR_DEVICE_NOT_READY;
    if (strcmp(command, "open cdaudio shareable wait") == 0 && !reply && !bytes)
        return 0;
    if ((strcmp(command, "status cdaudio media present") == 0 ||
         strcmp(command, "status cdaudio ready") == 0) && reply && bytes >= sizeof("true")) {
        memcpy(reply, "true", sizeof("true"));
        return 0;
    }
    if (reply || bytes)
        return MCIERR_UNSUPPORTED_FUNCTION;
    if (strcmp(command, "set cdaudio time format tmsf") == 0)
        return 0;
    if (strcmp(command, "stop cdaudio wait") == 0) {
        native_cd_stop();
        return 0;
    }
    if (sscanf(command, "play cdaudio from %d to %d%n", &from, &to, &end) == 2 &&
        !command[end] && !MCI_TMSF_FRAME(from) && !MCI_TMSF_FRAME(to)) {
        if (native_cd_play(cd_endpoint((DWORD)from), cd_endpoint((DWORD)to)))
            return 0;
        SDL_Log("CD audio request failed: %s", SDL_GetError());
        return MCIERR_OUTOFRANGE;
    }
    SDL_Log("Unsupported canonical CD command: %s", command);
    return MCIERR_UNRECOGNIZED_COMMAND;
}

bool native_cd_mount(const char *cue_path, SDL_AudioDeviceID device)
{
    char image[256];
    char *cue, *line, *save = NULL, *path;
    const char *separator;
    Sint64 audio_start = -1, image_size;
    unsigned int track = 0;
    const SDL_AudioSpec format = {SDL_AUDIO_S16LE, 2, 44100};

    /* EXE 0x10520, u10460_system.c. The Hercules disc has one data track
     * followed by track 2 audio. Accept its single-image BIN/CUE layout. */
    cue = SDL_LoadFile(cue_path, NULL);
    if (!cue)
        return false;
    image[0] = '\0';
    for (line = SDL_strtok_r(cue, "\r\n", &save); line; line = SDL_strtok_r(NULL, "\r\n", &save)) {
        unsigned int number, minute, second, frame;
        char type[24];
        line += strspn(line, " \t");
        if (SDL_strncmp(line, "FILE ", 5) == 0) {
            if (image[0] || sscanf(line, "FILE \"%255[^\"]\" %23s", image, type) != 2 ||
                SDL_strcmp(type, "BINARY") || SDL_strpbrk(image, "\\/:") || SDL_strcmp(image, "..") == 0)
                goto invalid;
        } else if (SDL_strncmp(line, "TRACK ", 6) == 0) {
            if (sscanf(line, "TRACK %u %23s", &number, type) != 2 || number != track + 1 ||
                (number == 1 && SDL_strcmp(type, "MODE1/2352")) ||
                (number == 2 && SDL_strcmp(type, "AUDIO")) || number > 2)
                goto invalid;
            track = number;
        } else if (track == 2 && sscanf(line, "INDEX %u %u:%u:%u", &number, &minute, &second, &frame) == 4 && number == 1) {
            if (audio_start >= 0 || minute > 99 || second >= 60 || frame >= sectors_per_second)
                goto invalid;
            audio_start = ((minute * 60 + second) * sectors_per_second) + frame;
        }
    }
    if (!image[0] || track != 2 || audio_start < 0)
        goto invalid;
    SDL_free(cue);
    separator = SDL_strrchr(cue_path, '/');
    line = SDL_strrchr(cue_path, '\\');
    if (line && (!separator || line > separator))
        separator = line;
    if (SDL_asprintf(&path, "%.*s%s", separator ? (int)(separator - cue_path + 1) : 0, cue_path, image) < 0)
        return false;
    disc = SDL_IOFromFile(path, "rb");
    SDL_free(path);
    if (!disc)
        return false;
    image_size = SDL_GetIOSize(disc);
    disc_sectors = image_size / sector_bytes;
    if (image_size <= 0 || image_size % sector_bytes || audio_start >= disc_sectors ||
        (disc_sectors - audio_start) / (60 * sectors_per_second) != 34) {
        native_cd_close();
        return SDL_SetError("disc image does not have the 34-minute Hercules audio track");
    }
    stream = SDL_CreateAudioStream(&format, &format);
    if (!stream || !SDL_BindAudioStream(device, stream)) {
        native_cd_close();
        return false;
    }
    audio_first_sector = audio_start;
    return true;

invalid:
    SDL_free(cue);
    return SDL_SetError("expected a single-file Hercules BIN/CUE with tracks 01 data and 02 audio");
}

void native_cd_close(void)
{
    if (stream)
        SDL_DestroyAudioStream(stream);
    if (disc)
        SDL_CloseIO(disc);
    stream = NULL;
    disc = NULL;
}

bool native_cd_ready(void)
{
    return stream != NULL;
}

void native_cd_stop(void)
{
    next_sector = end_sector = 0;
    if (stream && !SDL_ClearAudioStream(stream))
        SDL_Log("CD audio clear: %s", SDL_GetError());
}

static Sint64 track_sector(unsigned long time)
{
    return (((time >> 8) & 255) * 60 + (time & 255)) * sectors_per_second;
}

bool native_cd_play(unsigned long start, unsigned long end)
{
    /* EXE 0x9e60, u09cd0_cd_audio.c. Both endpoints use the starting track
     * and pass minute, second and zero frame in MCI's TMSF format. */
    Sint64 first = audio_first_sector + track_sector(start);
    Sint64 last = audio_first_sector + track_sector(end);
    if ((start >> 16 & 255) != 2 || first >= last || last > disc_sectors)
        return SDL_SetError("CD request lies outside original audio track 02");
    if (SDL_SeekIO(disc, first * sector_bytes, SDL_IO_SEEK_SET) < 0)
        return false;
    next_sector = first;
    end_sector = last;
    native_cd_pump();
    if (!end_sector)
        return false;
    SDL_Log("CD audio queued from original track 02, sectors %lld through %lld (exclusive)",
            (long long)first, (long long)last);
    return true;
}

void native_cd_pump(void)
{
    unsigned char samples[batch_sectors * sector_bytes];
    int queued;
    if (next_sector >= end_sector)
        return;
    queued = SDL_GetAudioStreamQueued(stream);
    if (queued < 0)
        goto failed;
    while (next_sector < end_sector && queued < 2 * (int)sizeof(samples)) {
        Sint64 sectors = SDL_min(batch_sectors, end_sector - next_sector);
        int bytes = (int)sectors * sector_bytes;
        if (SDL_ReadIO(disc, samples, bytes) != (size_t)bytes || !SDL_PutAudioStreamData(stream, samples, bytes))
            goto failed;
        next_sector += sectors;
        queued += bytes;
    }
    if (next_sector == end_sector && !SDL_FlushAudioStream(stream))
        goto failed;
    return;

failed:
    SDL_Log("CD audio stream read/queue failed: %s", SDL_GetError());
    native_cd_stop();
}
