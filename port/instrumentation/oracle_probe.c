#include "oracle_probe.h"
#include "startup_probe.h"
#include "../cpu_video.h"
#include <SDL3/SDL.h>
#include <stdio.h>

typedef struct {
    uint32_t coordinate;
    SDL_Scancode key;
    bool down;
} OracleKey;

typedef struct {
    OracleKey keys[256];
    size_t count, next;
} OracleKeys;

static OracleKeys display_keys, training_keys;
static SDL_IOStream *capture;
static uint32_t ordinal;

static SDL_Scancode scancode(unsigned int key)
{
    switch (key) {
    case 0x0d: return SDL_SCANCODE_RETURN;
    case 0x25: return SDL_SCANCODE_LEFT;
    case 0x26: return SDL_SCANCODE_UP;
    case 0x27: return SDL_SCANCODE_RIGHT;
    case 0x28: return SDL_SCANCODE_DOWN;
    case 'C': return SDL_SCANCODE_C;
    case 'D': return SDL_SCANCODE_D;
    case 'S': return SDL_SCANCODE_S;
    case 'X': return SDL_SCANCODE_X;
    case 'Z': return SDL_SCANCODE_Z;
    default: return SDL_SCANCODE_UNKNOWN;
    }
}

static bool read_tape(const char *path)
{
    FILE *file = fopen(path, "r");
    char row[128];
    bool held[SDL_SCANCODE_COUNT] = {false};
    size_t held_count = 0;
    OracleKeys *last = &display_keys;
    bool invalid = false;
    if (!file)
        return SDL_SetError("Cannot open oracle input tape: %s", path);
    while (fgets(row, sizeof(row), file)) {
        char phase, extra;
        unsigned int coordinate, key, down;
        if (sscanf(row, " %c %u %u %u %c", &phase, &coordinate, &key, &down, &extra) != 4 ||
            (phase != 'D' && phase != 'T') || down > 1 || scancode(key) == SDL_SCANCODE_UNKNOWN) {
            invalid = true;
            break;
        }
        OracleKeys *keys = phase == 'D' ? &display_keys : &training_keys;
        if ((keys == &display_keys && last == &training_keys) ||
            (keys != last && held_count != 0) || keys->count == SDL_arraysize(keys->keys) ||
            (keys->count && coordinate < keys->keys[keys->count - 1].coordinate)) {
            invalid = true;
            break;
        }
        SDL_Scancode scan = scancode(key);
        if (held[scan] == (down != 0)) {
            invalid = true;
            break;
        }
        held[scan] = down != 0;
        held_count = down ? held_count + 1 : held_count - 1;
        keys->keys[keys->count++] = (OracleKey){coordinate, scan, down != 0};
        last = keys;
    }
    bool valid = !invalid && feof(file) && !held_count && display_keys.count && training_keys.count;
    fclose(file);
    return valid || SDL_SetError("Invalid, incomplete, or unbalanced oracle input tape");
}

bool probe_oracle_open(const char *tape_path, const char *capture_path)
{
    static const char header[] = "HRCFRM1\n";
    if (!read_tape(tape_path))
        return false;
    capture = SDL_IOFromFile(capture_path, "wb");
    return capture && SDL_WriteIO(capture, header, sizeof(header) - 1) == sizeof(header) - 1;
}

static bool apply_keys(OracleKeys *keys, uint32_t coordinate)
{
    while (keys->next < keys->count) {
        const OracleKey *event = &keys->keys[keys->next];
        if (event->coordinate > coordinate)
            break;
        if (event->coordinate < coordinate)
            return SDL_SetError("Oracle capture skipped a scripted input coordinate");
        probe_push_key(event->key, event->down);
        ++keys->next;
    }
    return true;
}

bool probe_oracle_present(const unsigned char *pixels, const unsigned char *palette,
                         enum OraclePhase phase, uint32_t tick, uint32_t dispatch)
{
    const uint32_t fields[] = {ordinal, phase, tick, dispatch};
    const size_t pixel_bytes = cpu_video_width * cpu_video_height;
    const size_t palette_bytes = 768;
    if (SDL_WriteIO(capture, fields, sizeof(fields)) != sizeof(fields) ||
        SDL_WriteIO(capture, pixels, pixel_bytes) != pixel_bytes ||
        SDL_WriteIO(capture, palette, palette_bytes) != palette_bytes)
        return SDL_SetError("Failed to write indexed oracle capture");
    if (!apply_keys(&display_keys, ordinal++))
        return false;
    /* A displayed frame is already composed. Apply this boundary's keys
     * through the SDL queue before the next canonical warm input sample. */
    return phase != oracle_eng1_live || apply_keys(&training_keys, tick);
}

bool probe_oracle_finish(void)
{
    bool closed = SDL_CloseIO(capture);
    capture = NULL;
    return closed && ((display_keys.next == display_keys.count && training_keys.next == training_keys.count) ||
                      SDL_SetError("Oracle run ended before consuming all key transitions"));
}
