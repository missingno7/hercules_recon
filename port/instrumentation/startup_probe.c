#include "startup_probe.h"
#include "replay_state.h"
#include "../cpu_video.h"
#include "../indexed_texture.h"
#include "../window_video.h"
#include "../../src/title/title_proc.h"
#include "hercules_packets.h"
#include "hercules_state_wire.h"

#include <windows.h>
#include <bcrypt.h>
#ifdef HERCULES_TRACE_ENG1
#include "eng1_probe_driver.h"
#include "../../src/pc/host_warm_delivery.h"
extern SDL_Scancode probe_title_password_key(int level);
#include "../../src/title/title_menu_result.h"
#endif
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern TitleProc g_29e18[16];
extern void title_07510(TitleProc *);
extern void title_0f460(TitleProc *);
extern int g_2a07c, g_2a038, g_2a068;
extern unsigned int g_2a030;

#ifdef HERCULES_GAME_SMOKE
#include "smoke_loader.h"
#define g_29e18 (*(TitleProc (*)[16])smoke_title_symbol("g_29e18"))
#define g_2a07c (*(int *)smoke_title_symbol("g_2a07c"))
#define g_2a038 (*(int *)smoke_title_symbol("g_2a038"))
#define g_2a068 (*(int *)smoke_title_symbol("g_2a068"))
#define g_2a030 (*(int *)smoke_title_symbol("g_2a030"))
#define g_menu_result (*(TitleMenuResult *)smoke_title_symbol("g_menu_result"))
#define title_07510 ((void (*)(TitleProc *))smoke_title_symbol("title_07510"))
#define title_0f460 ((void (*)(TitleProc *))smoke_title_symbol("title_0f460"))
#define title_164b0 ((void (*)(TitleProc *))smoke_title_symbol("title_164b0"))
#define probe_title_password_key ((SDL_Scancode (*)(int))smoke_title_symbol("probe_title_password_key"))
#endif

static long process_phase(void (*callback)(TitleProc *))
{
    size_t i;
    for (i = 0; i < sizeof(g_29e18) / sizeof(g_29e18[0]); ++i)
        if (g_29e18[i].fn_00 == callback)
            return (long)g_29e18[i].state_04;
    return -1;
}

static long menu_phase(void)
{
    return process_phase(title_07510);
}

bool probe_menu_interactive(void)
{
    /* TITLE 0x7510 case 2, subphase 2 enables directions and advances idle. */
    return menu_phase() == 2 && g_2a07c == 2 && g_2a038 > 0 && g_2a068 == 0;
}

unsigned long probe_script_input(void)
{
    static unsigned long previous;

    /* Keep a neutral sample between presses. Skip the walk-in via the
     * canonical confirm branch, then navigate with two Down presses. */
    if (previous != 0)
        previous = 0;
    else if (menu_phase() == 2)
        previous = g_2a07c != 2 || g_2a030 == 3 ? 0x4000 : 0x40;
    return previous;
}

static unsigned int password_steps;

bool probe_passwords_visible(void)
{
    return password_steps >= 14 && process_phase(title_0f460) == 1;
}

static void push_key(SDL_Scancode key, bool down)
{
    SDL_Event event;
    SDL_zero(event);
    event.type = down ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP;
    event.key.scancode = key;
    event.key.down = down;
    if (!SDL_PushEvent(&event)) {
        fprintf(stderr, "TITLE probe: SDL input event: %s\n", SDL_GetError());
        exit(1);
    }
    printf("{\"event\":{\"kind\":\"call\",\"site\":\"input.script_key\",\"depth\":0,"
           "\"args\":[[\"u32\",%u],[\"bool\",%s]],\"results\":[]}}\n", (unsigned int)key, down ? "true" : "false");
}

static SDL_Scancode held;
static enum { enter_menu, choose_passwords, leave_passwords, confirm_password,
              choose_start, wait_handoff } stage;
void probe_reset_title_walk(void)
{
    if (held) push_key(held, false);
    held = SDL_SCANCODE_UNKNOWN;
    stage = enter_menu;
    password_steps = 0;
}

void probe_walk_controls(int password_level)
{

    if (process_phase(title_0f460) == 1)
        ++password_steps;
    if (held) {
        push_key(held, false);
        held = SDL_SCANCODE_UNKNOWN;
        return;
    }
    switch (stage) {
    case enter_menu:
        if (menu_phase() == 2) {
            held = g_2a07c == 2 ? SDL_SCANCODE_DOWN : SDL_SCANCODE_RETURN;
            if (held == SDL_SCANCODE_DOWN)
                stage = choose_passwords;
        }
        break;
    case choose_passwords:
        if (probe_menu_interactive() && g_2a030 == 1) {
            held = SDL_SCANCODE_RETURN;
            stage = leave_passwords;
        }
        break;
    case leave_passwords:
        if (probe_passwords_visible()) {
            if (password_level > 0) {
                stage = confirm_password;
            } else {
                held = SDL_SCANCODE_ESCAPE;
                stage = choose_start;
            }
        }
        break;
    case confirm_password:
#ifdef HERCULES_TRACE_ENG1
        if (g_menu_result.use_password && g_menu_result.level == password_level) {
            stage = choose_start;
        } else {
            held = probe_title_password_key(password_level);
        }
#endif
        break;
    case choose_start:
        if (process_phase(title_0f460) < 0 && probe_menu_interactive()) {
            held = g_2a030 == 0 ? SDL_SCANCODE_RETURN : SDL_SCANCODE_UP;
            if (held == SDL_SCANCODE_RETURN)
                stage = wait_handoff;
        }
        break;
    case wait_handoff:
        break;
    }
    if (held)
        push_key(held, true);
}

#ifdef HERCULES_TRACE_ENG1
#ifndef HERCULES_GAME_SMOKE
extern void title_164b0(TitleProc *);
#endif

long probe_title_start_phase(void)
{
    return process_phase(title_164b0);
}

void probe_push_key(SDL_Scancode key, bool down)
{
    push_key(key, down);
}

bool probe_stage_forest_completion(ResourceCallbackContext *context)
{
    /* Supply the Forest level byte at the TITLE 0x164b0 phase 0x29
     * progression boundary. TITLE still increments and selects the engine. */
    if (process_phase(title_164b0) != 0x29)
        return false;
    context->unknown_000[0] = 3;
    puts("{\"title_progression_fixture\":{\"phase\":41,\"previous_level\":3}}");
    return true;
}

static Uint32 advance_sweep_rng(Uint32 value)
{
    value ^= value << 13;
    value ^= value >> 17;
    return value ^ (value << 5);
}

void probe_eng1_seeded_controls(unsigned long tick, unsigned long seed)
{
    static const SDL_Scancode keys[] = {
        SDL_SCANCODE_RIGHT, SDL_SCANCODE_LEFT, SDL_SCANCODE_UP, SDL_SCANCODE_DOWN,
        SDL_SCANCODE_Z, SDL_SCANCODE_X, SDL_SCANCODE_C, SDL_SCANCODE_D, SDL_SCANCODE_S,
    };
    static Uint32 rng, next_direction, next_action;
    static unsigned int direction, action, previous;
    unsigned int buttons, i;

    /* Separate xorshift32 stream. The engine's RNG state is untouched. */
    if (tick == 1) {
        rng = (Uint32)seed;
        next_direction = 31;
        next_action = 61;
    }
    if (tick == next_direction) {
        unsigned int choice;
        rng = advance_sweep_rng(rng);
        choice = rng % 5;
        direction = choice == 4 ? 0 : 1U << choice;
        next_direction = (Uint32)tick + 12 + (rng >> 8) % 39;
    }
    if (tick == next_action) {
        if (action) {
            action = 0;
            next_action = (Uint32)tick + 4 + (rng >> 16) % 16;
        } else {
            rng = advance_sweep_rng(rng);
            action = 1U << (4 + rng % 5);
            next_action = (Uint32)tick + 2 + (rng >> 8) % 8;
        }
    }
    buttons = direction | action;
    for (i = 0; i < sizeof(keys) / sizeof(keys[0]); ++i) {
        unsigned int bit = 1U << i;
        if ((buttons ^ previous) & bit)
            push_key(keys[i], (buttons & bit) != 0);
    }
    previous = buttons;
}

void probe_eng1_training_controls(unsigned long tick)
{
    /* Default virtual keys from EXE 0x36158 (host_startup_storage.c):
     * Right, Z (Jump), X (Sword). Send transitions through the same SDL
     * queue and EXE 0x7f30 keyboard filter as the TITLE walk. */
    static const struct { unsigned long tick; SDL_Scancode key; bool down; } tape[] = {
        {31, SDL_SCANCODE_RIGHT, true},
        {61, SDL_SCANCODE_Z, true}, {69, SDL_SCANCODE_Z, false},
        {91, SDL_SCANCODE_X, true}, {96, SDL_SCANCODE_X, false},
        {121, SDL_SCANCODE_Z, true}, {129, SDL_SCANCODE_Z, false},
        {145, SDL_SCANCODE_RIGHT, false},
        {151, SDL_SCANCODE_X, true}, {156, SDL_SCANCODE_X, false},
        {191, SDL_SCANCODE_RIGHT, true},
        {206, SDL_SCANCODE_Z, true}, {214, SDL_SCANCODE_Z, false},
        {228, SDL_SCANCODE_X, true}, {233, SDL_SCANCODE_X, false},
        {240, SDL_SCANCODE_RIGHT, false},
        {301, SDL_SCANCODE_RIGHT, true},
        {321, SDL_SCANCODE_Z, true}, {329, SDL_SCANCODE_Z, false},
        {348, SDL_SCANCODE_X, true}, {353, SDL_SCANCODE_X, false},
        {365, SDL_SCANCODE_RIGHT, false},
        {461, SDL_SCANCODE_Z, true}, {469, SDL_SCANCODE_Z, false},
        {511, SDL_SCANCODE_X, true}, {516, SDL_SCANCODE_X, false},
    };
    static size_t cursor;
    while (cursor < sizeof(tape) / sizeof(tape[0]) && tape[cursor].tick == tick) {
        push_key(tape[cursor].key, tape[cursor].down);
        ++cursor;
    }
}

#ifdef HERCULES_GAME_SMOKE
typedef struct GameInputTapeRun {
    unsigned long first, last, buttons;
} GameInputTapeRun;

static const struct {
    const char *name;
    SDL_Scancode key;
    unsigned long bit;
} game_input_controls[] = {
    {"RIGHT", SDL_SCANCODE_RIGHT, 1UL << 0},
    {"LEFT", SDL_SCANCODE_LEFT, 1UL << 1},
    {"UP", SDL_SCANCODE_UP, 1UL << 2},
    {"DOWN", SDL_SCANCODE_DOWN, 1UL << 3},
    {"JUMP", SDL_SCANCODE_Z, 1UL << 4},
    {"SWORD", SDL_SCANCODE_X, 1UL << 5},
    {"PUNCH", SDL_SCANCODE_C, 1UL << 6},
    {"POWER_PUNCH", SDL_SCANCODE_D, 1UL << 7},
    {"WEAPON", SDL_SCANCODE_S, 1UL << 8},
    {"START", SDL_SCANCODE_RETURN, 1UL << 9},
};

static GameInputTapeRun game_input_tape_runs[256];
static size_t game_input_tape_run_count;
static unsigned long game_input_tape_period, game_input_tape_previous;
static bool game_input_tape_loaded;

static char *game_input_tape_field(char **cursor)
{
    char *start;
    while (**cursor == ' ' || **cursor == '\t' || **cursor == '\r' || **cursor == '\n')
        ++*cursor;
    if (**cursor == 0 || **cursor == '#')
        return NULL;
    start = *cursor;
    while (**cursor && **cursor != ' ' && **cursor != '\t' && **cursor != '\r' &&
           **cursor != '\n' && **cursor != '#')
        ++*cursor;
    if (**cursor == '#')
        **cursor = 0;
    else if (**cursor)
        *(*cursor)++ = 0;
    return start;
}

static bool game_input_tape_number(const char *text, unsigned long *value)
{
    char *end;
    unsigned long number = strtoul(text, &end, 10);
    if (end == text || *end != 0 || number == 0 || number > 9600)
        return false;
    *value = number;
    return true;
}

static bool game_input_tape_buttons(char *text, unsigned long *buttons)
{
    char *cursor = text;
    unsigned long result = 0;
    if (strcmp(text, "-") == 0) {
        *buttons = 0;
        return true;
    }
    while (*cursor) {
        char *end = strchr(cursor, '+');
        size_t length = end ? (size_t)(end - cursor) : strlen(cursor);
        size_t i;
        bool found = false;
        if (length == 0 || length >= 32)
            return false;
        for (i = 0; i < sizeof(game_input_controls) / sizeof(game_input_controls[0]); ++i) {
            if (strlen(game_input_controls[i].name) == length &&
                memcmp(cursor, game_input_controls[i].name, length) == 0) {
                if (result & game_input_controls[i].bit)
                    return false;
                result |= game_input_controls[i].bit;
                found = true;
                break;
            }
        }
        if (!found)
            return false;
        if (!end)
            break;
        cursor = end + 1;
    }
    *buttons = result;
    return true;
}

bool probe_game_input_tape_load(const char *path)
{
    FILE *input = fopen(path, "rb");
    char line[256];
    unsigned long prior_end = 0;
    unsigned long line_number = 0;
    if (!input) {
        fprintf(stderr, "Game smoke input tape: cannot open %s\n", path);
        return false;
    }
    game_input_tape_run_count = 0;
    game_input_tape_period = 0;
    game_input_tape_previous = 0;
    while (fgets(line, sizeof(line), input)) {
        char *cursor = line;
        char *first, *second, *third, *extra;
        unsigned long start, last, buttons;
        ++line_number;
        first = game_input_tape_field(&cursor);
        if (!first)
            continue;
        second = game_input_tape_field(&cursor);
        third = game_input_tape_field(&cursor);
        extra = game_input_tape_field(&cursor);
        if (!second || extra) {
            fprintf(stderr, "Game smoke input tape: malformed line %lu\n", line_number);
            fclose(input);
            return false;
        }
        if (strcmp(first, "period") == 0) {
            if (third || game_input_tape_period || game_input_tape_run_count ||
                !game_input_tape_number(second, &game_input_tape_period)) {
                fprintf(stderr, "Game smoke input tape: invalid period on line %lu\n", line_number);
                fclose(input);
                return false;
            }
            continue;
        }
        if (!game_input_tape_period || !third || game_input_tape_run_count ==
                sizeof(game_input_tape_runs) / sizeof(game_input_tape_runs[0]) ||
            !game_input_tape_number(first, &start) || !game_input_tape_number(second, &last) ||
            !game_input_tape_buttons(third, &buttons) || start <= prior_end || last < start ||
            last > game_input_tape_period) {
            fprintf(stderr, "Game smoke input tape: invalid run on line %lu\n", line_number);
            fclose(input);
            return false;
        }
        game_input_tape_runs[game_input_tape_run_count].first = start;
        game_input_tape_runs[game_input_tape_run_count].last = last;
        game_input_tape_runs[game_input_tape_run_count].buttons = buttons;
        ++game_input_tape_run_count;
        prior_end = last;
    }
    fclose(input);
    if (!game_input_tape_period) {
        fprintf(stderr, "Game smoke input tape: missing period directive\n");
        return false;
    }
    game_input_tape_loaded = true;
    printf("{\"game_input_tape_loaded\":true,\"period\":%lu,\"runs\":%u}\n",
           game_input_tape_period, (unsigned int)game_input_tape_run_count);
    return true;
}

void probe_game_input_tape_tick(unsigned long tick)
{
    unsigned long local_tick, buttons = 0;
    size_t i;
    if (!game_input_tape_loaded || tick == 0)
        return;
    local_tick = (tick - 1) % game_input_tape_period + 1;
    for (i = 0; i < game_input_tape_run_count; ++i) {
        const GameInputTapeRun *run = &game_input_tape_runs[i];
        if (local_tick < run->first)
            break;
        if (local_tick <= run->last) {
            buttons = run->buttons;
            break;
        }
    }
    for (i = 0; i < sizeof(game_input_controls) / sizeof(game_input_controls[0]); ++i) {
        unsigned long bit = game_input_controls[i].bit;
        if ((buttons ^ game_input_tape_previous) & bit)
            push_key(game_input_controls[i].key, (buttons & bit) != 0);
    }
    game_input_tape_previous = buttons;
}

/* Replay of a recorded session's sampled pad masks (--input-log). The log
 * is this host's own stdout: one `input.packet_sample` line per call of the
 * port input poll (EXE 8040 via BCF0/BD50) and one `PC_DLLEngineMain (step
 * N, flags=F)` line per engine dispatch. The replay returns the N-th logged
 * mask at the N-th poll and passes the logged dispatch flag (EXE 5F20's
 * catch-up flag 7A01FC) to each step, so neither depends on key timing or
 * on the wall clock of the recorded session. Masks are read from the stdout
 * lines and flags from the stderr lines, each in its own order: a captured
 * log may interleave the two streams out of order around large lines, so the
 * per-step sample count is not taken from the log. */
static unsigned long *input_log_masks;
static unsigned char *input_log_step_flags;
static unsigned long input_log_mask_count, input_log_step_count, input_log_cursor;

static bool input_log_append(unsigned long **items, unsigned long count, unsigned long value)
{
    /* Capacity 1024, doubled whenever count reaches a power of two >= 1024. */
    if (count == 0 || (count >= 1024 && (count & (count - 1)) == 0)) {
        unsigned long *grown = realloc(*items, (count ? count * 2 : 1024) * sizeof(**items));
        if (!grown)
            return false;
        *items = grown;
    }
    (*items)[count] = value;
    return true;
}

bool probe_input_log_load(const char *path)
{
    static const char sample[] = "\"site\":\"input.packet_sample\"";
    static const char step[] = "PC_DLLEngineMain (step ";
    FILE *input = fopen(path, "rb");
    char *line = NULL;
    size_t capacity = 0, length = 0;
    unsigned long *flags = NULL;
    int c;
    if (!input) {
        fprintf(stderr, "Input log: cannot open %s\n", path);
        return false;
    }
    for (;;) {
        c = fgetc(input);
        if (c != EOF && c != '\n') {
            if (length + 1 >= capacity) {
                char *grown = realloc(line, capacity ? capacity * 2 : 4096);
                if (!grown)
                    goto fail;
                line = grown;
                capacity = capacity ? capacity * 2 : 4096;
            }
            line[length++] = (char)c;
            continue;
        }
        if (line) {
            const char *at;
            line[length] = 0;
            if (strstr(line, sample) && (at = strstr(line, "\"mask\":")) != NULL) {
                if (!input_log_append(&input_log_masks, input_log_mask_count++, strtoul(at + 7, NULL, 10)))
                    goto fail;
            } else if ((at = strstr(line, step)) != NULL) {
                char *end;
                unsigned long number = strtoul(at + sizeof(step) - 1, &end, 10);
                const char *flag = strstr(end, "flags=");
                if (number != input_log_step_count + 1 || !flag) {
                    fprintf(stderr, "Input log: step %lu out of sequence\n", number);
                    goto fail_closed;
                }
                if (!input_log_append(&flags, input_log_step_count, strtoul(flag + 6, NULL, 10) != 0))
                    goto fail;
                ++input_log_step_count;
            }
        }
        length = 0;
        if (c == EOF)
            break;
    }
    fclose(input);
    free(line);
    if (!input_log_step_count || !input_log_mask_count) {
        fprintf(stderr, "Input log: no dispatch steps or input samples in %s\n", path);
        free(flags);
        return false;
    }
    input_log_step_flags = malloc(input_log_step_count);
    if (!input_log_step_flags) {
        free(flags);
        return false;
    }
    for (length = 0; length < input_log_step_count; ++length)
        input_log_step_flags[length] = (unsigned char)flags[length];
    free(flags);
    printf("{\"input_log_loaded\":{\"steps\":%lu,\"samples\":%lu}}\n", input_log_step_count, input_log_mask_count);
    atexit(probe_input_log_finish);
    return true;
fail:
    fprintf(stderr, "Input log: out of memory\n");
fail_closed:
    fclose(input);
    free(line);
    free(flags);
    return false;
}

unsigned long probe_input_log_steps(void)
{
    return input_log_step_count;
}

/* Logged dispatch flag for a 1-based step. */
unsigned int probe_input_log_begin_step(unsigned long step)
{
    return step && step <= input_log_step_count ? input_log_step_flags[step - 1] : 0;
}

bool probe_input_log_next(unsigned long *mask)
{
    if (input_log_cursor >= input_log_mask_count)
        return false;
    *mask = input_log_masks[input_log_cursor++];
    return true;
}

void probe_input_log_finish(void)
{
    /* Once, at the last logged step or at process exit (a recorded session
     * may end inside a dispatch, e.g. TITLE's normal exit). */
    static bool finished;
    if (finished)
        return;
    finished = true;
    printf("{\"input_log_complete\":{\"steps\":%lu,\"samples\":%lu,\"replayed_samples\":%lu,\"all_samples_replayed\":%s}}\n",
           input_log_step_count, input_log_mask_count, input_log_cursor,
           input_log_cursor == input_log_mask_count ? "true" : "false");
}
#endif
#endif

void probe_report_input(unsigned long mask)
{
    printf("{\"event\":{\"kind\":\"input\",\"site\":\"input.packet_sample\",\"depth\":1,\"mask\":%lu}}\n", mask);
}

static void print_archive_id(const char *path)
{
    static const char digits[] = "0123456789abcdef";
    /* Hex-encode path bytes so distinct names retain distinct IDs. */
    while (*path) {
        unsigned char byte = (unsigned char)*path++;
        putchar(digits[byte >> 4]);
        putchar(digits[byte & 15]);
    }
}

void probe_report_engine(const char *site, const char *path, const char *suffix)
{
    printf("{\"event\":{\"kind\":\"call\",\"site\":\"%s\",\"depth\":0,\"args\":[[\"id\",\"path", site);
    if (path && *path) {
        putchar('.');
        print_archive_id(path);
    }
    fputs("\"],[\"id\",\"path", stdout);
    if (suffix && *suffix) {
        putchar('.');
        print_archive_id(suffix);
    }
    puts("\"]],\"results\":[]}}");
}

void probe_report_sync(const char *prefix, const char *suffix, unsigned long requested, int result)
{
    if (strlen(prefix) + strlen(suffix) > 123) {
        fputs("TITLE probe: resource ID exceeds the replay projection\n", stderr);
        exit(1);
    }
    fputs("{\"event\":{\"kind\":\"call\",\"site\":\"resource.sync_read\",\"depth\":0,\"args\":[[\"id\",\"archive.", stdout);
    print_archive_id(prefix);
    print_archive_id(suffix);
    printf("\"],[\"u32\",%lu]],\"results\":[[\"i32\",%d]]}}\n", requested, result);
}

static int hash_bytes(void *sink, const void *bytes, size_t count)
{
    return BCryptHashData((BCRYPT_HASH_HANDLE)sink, (PUCHAR)bytes, (ULONG)count, 0) >= 0;
}

static void report_module_state(const ResourceCallbackContext *context,
                                const unsigned char *pad, const char *boundary, const char *module, bool training)
{
    bool title = strcmp(module, "title") == 0;
    const struct replay_field common_fields[] = {
        {"engine.module", REPLAY_ID, 0, module},
        {"engine.tick", REPLAY_U32, context->tick_038, NULL},
        {"input.packet_buttons_active_low", REPLAY_U16, pad ? pad[2] | (pad[3] << 8) : 0, NULL},
        {"input.packet_status", REPLAY_U8, pad ? pad[0] : 0, NULL},
        {"input.packet_type", REPLAY_U8, pad ? pad[1] : 0, NULL},
        {"resource.blocked", REPLAY_U8, context->blocked_0df, NULL},
        {"resource.countdown", REPLAY_U32, context->countdown_0bc, NULL},
        {"resource.mode", REPLAY_U16, context->mode_09c, NULL},
        {"resource.remaining_sectors", REPLAY_I16, context->remaining_sectors_09e, NULL},
        {"resource.total_sectors", REPLAY_I16, context->total_sectors_0a0, NULL},
        {"resource.transfer_result", REPLAY_I32, context->transfer_result_0d8, NULL},
        {"resource.transfer_status", REPLAY_U16, context->transfer_status_0dc, NULL},
        {"rng.host.shared_first", REPLAY_U32, context->unknown_048, NULL},
        {"rng.host.shared_second", REPLAY_U32, context->unknown_04c, NULL},
        {"title.menu.highlight", REPLAY_U32, title ? g_2a030 : 0, NULL},
        {"title.menu.idle_ticks", REPLAY_I32, title ? g_2a038 : 0, NULL},
        {"title.menu.phase", REPLAY_I32, title ? menu_phase() : -1, NULL},
        {"title.menu.subphase", REPLAY_I32, title ? g_2a07c : 0, NULL},
    };
    enum { common_count = sizeof(common_fields) / sizeof(common_fields[0]), training_count = 9 };
    struct replay_field fields[common_count + training_count];
    size_t field_count = common_count;
    BCRYPT_ALG_HANDLE algorithm = NULL;
    BCRYPT_HASH_HANDLE hash = NULL;
    unsigned char digest[32];
    size_t i;
    int success = 0;

    memcpy(fields, common_fields, sizeof(common_fields));
    if (!title)
        field_count -= 4; /* TITLE process and menu state */
    if (!pad) {
        memmove(fields + 2, fields + 5, (field_count - 5) * sizeof(fields[0]));
        field_count -= 3;
    }
#ifdef HERCULES_TRACE_ENG1
    if (training) {
        Eng1TrainingState state;
        if (!eng1_probe_training_state(&state)) {
            fputs("ENG1 Training probe: player state is unavailable\n", stderr);
            exit(1);
        }
        const struct replay_field training_fields[training_count] = {
            {"eng1.camera.x", REPLAY_I32, state.camera_x, NULL},
            {"eng1.player.cruise", REPLAY_I32, state.cruise, NULL},
            {"eng1.player.hits", REPLAY_I16, state.hits, NULL},
            {"eng1.player.mode", REPLAY_U8, state.mode, NULL},
            {"eng1.player.sprite", REPLAY_U16, state.sprite, NULL},
            {"eng1.player.state", REPLAY_U16, state.state, NULL},
            {"eng1.player.x", REPLAY_I32, state.x, NULL},
            {"eng1.player.y", REPLAY_I32, state.y, NULL},
            {"eng1.player.z", REPLAY_I32, state.z, NULL},
        };
        /* n4 requires lexicographic field order. eng1.* precedes engine.*. */
        memmove(fields + training_count, fields, field_count * sizeof(fields[0]));
        memcpy(fields, training_fields, sizeof(training_fields));
        field_count += training_count;
    }
#else
    (void)training;
#endif
    if (BCryptOpenAlgorithmProvider(&algorithm, BCRYPT_SHA256_ALGORITHM, NULL, 0) >= 0 &&
        BCryptCreateHash(algorithm, &hash, NULL, 0, NULL, 0, 0) >= 0 &&
        replay_write_state(fields, field_count, hash_bytes, hash) &&
        BCryptFinishHash(hash, digest, sizeof(digest), 0) >= 0)
        success = 1;
    if (hash)
        BCryptDestroyHash(hash);
    if (algorithm)
        BCryptCloseAlgorithmProvider(algorithm, 0);
    if (!success) {
        fputs("TITLE probe: cannot encode or hash state\n", stderr);
        exit(1);
    }

    printf("{\"boundary\":\"%s\",\"state_sha256\":\"", boundary);
    for (i = 0; i < sizeof(digest); ++i)
        printf("%02x", digest[i]);
    fputs("\",\"state\":{", stdout);
    for (i = 0; i < field_count; ++i) {
        if (i != 0)
            putchar(',');
        printf("\"%s\":", fields[i].name);
        if (fields[i].type == REPLAY_ID)
            printf("\"%s\"", fields[i].identifier);
        else
            printf("%" PRId64, fields[i].number);
    }
    puts("}}");
}

void probe_report_state(const ResourceCallbackContext *context,
                        const unsigned char pad[4], const char *boundary)
{
#ifdef HERCULES_GAME_SMOKE
    if (!smoke_title_loaded()) return;
#endif
    report_module_state(context, pad, boundary, "title", false);
}

#ifdef HERCULES_TRACE_ENG1
void probe_report_eng1_frame_state(const ResourceCallbackContext *context, bool training)
{
    const HostInputPacketPrefix *packet = g_host_input_packet_68e78c;
    const unsigned char *pad = packet && packet->byte_000 == 0 && packet->byte_001 == 0x40
        ? (const unsigned char *)packet : NULL;
    report_module_state(context, pad, training ? "eng1_training_tick" : "eng1_frame_state", "eng1", training);
}

void probe_report_eng3_tick_state(const ResourceCallbackContext *context)
{
    const HostInputPacketPrefix *packet = g_host_input_packet_68e78c;
    const unsigned char *pad = packet && packet->byte_000 == 0 && packet->byte_001 == 0x40
        ? (const unsigned char *)packet : NULL;
    report_module_state(context, pad, "eng1_training_tick", "eng3", false);
}

#include "eng3_epoch.h"
static void print_hex(const unsigned char *data, size_t count);

typedef struct Eng3PublicationSnapshot {
    ResourceCallbackContext context;
    unsigned char pad[4];
    unsigned char pixels[cpu_video_width * cpu_video_height];
    unsigned char palette[256 * 3];
    unsigned long ordinal, epoch;
} Eng3PublicationSnapshot;

static ProbeEng3Epoch eng3_epochs;
static Eng3PublicationSnapshot eng3_publications[2];

const char *probe_eng3_epoch_failure(void)
{
    return eng3_epochs.error ? eng3_epochs.error : "unexpected ENG3 CPU publication delta";
}

bool probe_eng3_epoch_begin_dispatch(const ResourceCallbackContext *context, unsigned long dispatch)
{
    return probe_eng3_epoch_begin(&eng3_epochs, dispatch, context->tick_038);
}

bool probe_eng3_epoch_note_publication(const ResourceCallbackContext *context)
{
    const HostInputPacketPrefix *packet = g_host_input_packet_68e78c;
    unsigned long index = eng3_epochs.count;
    Eng3PublicationSnapshot *snapshot;
    if (!probe_eng3_epoch_publication(&eng3_epochs, context->tick_038,
                                      context->unknown_000[0], context->unknown_000[0xc], context->unknown_000[3])) {
        fprintf(stderr, "ENG3 epoch observation: count=%lu prior_counter=%lu prior_mode=%lu prior_lives=%lu counter=%lu mode=%u lives=%u\n",
                (unsigned long)eng3_epochs.count, (unsigned long)eng3_epochs.prior_raw,
                (unsigned long)eng3_epochs.prior_mode, (unsigned long)eng3_epochs.prior_lives,
                (unsigned long)context->tick_038, (unsigned int)context->unknown_000[3],
                (unsigned int)context->unknown_000[0xc]);
        return false;
    }
    if (!packet || packet->byte_000 != 0 || packet->byte_001 != 0x40)
        return probe_eng3_epoch_error(&eng3_epochs, "unavailable ENG3 publication input packet");
    snapshot = &eng3_publications[index];
    memcpy(&snapshot->context, context, sizeof(*context));
    memcpy(snapshot->pad, packet, sizeof(snapshot->pad));
    memcpy(snapshot->pixels, cpu_video_pixels(), sizeof(snapshot->pixels));
    memcpy(snapshot->palette, cpu_video_palette(), sizeof(snapshot->palette));
    snapshot->ordinal = cpu_video_frames();
    snapshot->epoch = eng3_epochs.epoch;
    return true;
}

bool probe_eng3_epoch_complete_dispatch(const ResourceCallbackContext *context)
{
    unsigned long index;
    if (!probe_eng3_epoch_end(&eng3_epochs, context->tick_038, context->unknown_000[3]))
        return false;
    for (index = 0; index < eng3_epochs.count; ++index) {
        const Eng3PublicationSnapshot *snapshot = &eng3_publications[index];
        unsigned long publication = eng3_epochs.first_publication + index;
        printf("{\"eng3_publication\":{\"ordinal\":%lu,\"dispatch\":%lu,\"epoch\":%lu,"
               "\"counter_pre_tail\":%lu,\"completed_counter\":%lu,\"cpu_ordinal\":%lu,"
               "\"level\":%u,\"lives\":%u,\"mode\":%u}}\n",
               publication, (unsigned long)eng3_epochs.dispatch, snapshot->epoch,
               (unsigned long)snapshot->context.tick_038, (unsigned long)snapshot->context.tick_038 + 1,
               snapshot->ordinal, (unsigned int)snapshot->context.unknown_000[0],
               (unsigned int)snapshot->context.unknown_000[0xc], (unsigned int)snapshot->context.unknown_000[3]);
        report_module_state(&snapshot->context, snapshot->pad, "eng3_publication_state", "eng3", false);
        printf("{\"frame_boundary\":\"eng3_publication\",\"publication\":%lu,\"ordinal\":%lu,\"indexed\":\"",
               publication, snapshot->ordinal);
        print_hex(snapshot->pixels, sizeof(snapshot->pixels));
        fputs("\",\"palette_rgb\":\"", stdout);
        print_hex(snapshot->palette, sizeof(snapshot->palette));
        puts("\"}");
    }
    printf("{\"eng3_dispatch_epoch\":{\"dispatch\":%lu,\"epoch_before\":%lu,\"epoch_after\":%lu,"
           "\"counter_before\":%lu,\"counter_after\":%lu,\"publication_first\":%lu,"
           "\"publication_last\":%lu,\"publication_count\":%lu,\"kind\":\"%s\"}}\n",
           (unsigned long)eng3_epochs.dispatch, (unsigned long)eng3_epochs.before_epoch,
           (unsigned long)eng3_epochs.epoch, (unsigned long)eng3_epochs.before_counter,
           (unsigned long)context->tick_038, (unsigned long)eng3_epochs.first_publication,
           (unsigned long)eng3_epochs.publications, (unsigned long)eng3_epochs.count,
           eng3_epochs.resets ? "life_loss_restart" : "advance");
    return true;
}
#endif

static void print_hex(const unsigned char *data, size_t count)
{
    static const char digits[] = "0123456789abcdef";
    char encoded[4096];
    while (count) {
        size_t i, chunk = count < sizeof(encoded) / 2 ? count : sizeof(encoded) / 2;
        for (i = 0; i < chunk; ++i) {
            encoded[2 * i] = digits[data[i] >> 4];
            encoded[2 * i + 1] = digits[data[i] & 15];
        }
        /* stdout remains unbuffered for loud stops. Batch the large frame
         * payload without changing its bytes or buffering other records. */
        fwrite(encoded, 2, chunk, stdout);
        data += chunk;
        count -= chunk;
    }
}

#ifdef HERCULES_TRACE_ENG1
static struct {
    unsigned long tick, ordinal;
    unsigned char pixels[cpu_video_width * cpu_video_height], palette[256 * 3];
} last_eng1_frame;

void probe_remember_eng1_frame(unsigned long tick)
{
    unsigned long ordinal = cpu_video_frames();
    if (ordinal == last_eng1_frame.ordinal)
        return;
    last_eng1_frame.tick = tick;
    last_eng1_frame.ordinal = ordinal;
    memcpy(last_eng1_frame.pixels, cpu_video_pixels(), sizeof(last_eng1_frame.pixels));
    memcpy(last_eng1_frame.palette, cpu_video_palette(), sizeof(last_eng1_frame.palette));
}

void probe_report_last_eng1_frame(void)
{
    if (!last_eng1_frame.tick)
        return;
    printf("{\"frame_boundary\":\"eng1_last_good\",\"tick\":%lu,\"ordinal\":%lu,\"indexed\":\"",
           last_eng1_frame.tick, last_eng1_frame.ordinal);
    print_hex(last_eng1_frame.pixels, sizeof(last_eng1_frame.pixels));
    fputs("\",\"palette_rgb\":\"", stdout);
    print_hex(last_eng1_frame.palette, sizeof(last_eng1_frame.palette));
    puts("\"}");
    last_eng1_frame.tick = 0;
}

void probe_report_audio(const void *pcm, size_t bytes)
{
    fputs("{\"eng1_pcm_s16le\":\"", stdout);
    print_hex(pcm, bytes);
    puts("\"}");
}
#endif

static void report_window(const char *boundary, SDL_Surface *surface)
{
    SDL_IOStream *output = SDL_IOFromDynamicMem();
    const unsigned char *bytes;
    Sint64 length;

    if (!surface || !output || !SDL_SavePNG_IO(surface, output, false)) {
        fprintf(stderr, "TITLE probe: window readback: %s\n", SDL_GetError());
        exit(1);
    }
    length = SDL_TellIO(output);
    bytes = SDL_GetPointerProperty(SDL_GetIOProperties(output), SDL_PROP_IOSTREAM_DYNAMIC_MEMORY_POINTER, NULL);
    if (!bytes || length <= 0 || length > 16 * 1024 * 1024)
        exit(1);
    printf("{\"window_boundary\":\"%s\",\"window_png\":\"", boundary);
    print_hex(bytes, (size_t)length);
    puts("\"}");
    SDL_DestroySurface(surface);
    SDL_CloseIO(output);
}

void probe_report_window(const char *boundary)
{
    report_window(boundary, window_video_readback());
}

#ifdef HERCULES_TRACE_ENG1
void probe_report_presented(const char *boundary)
{
    SDL_Surface *surface = window_video_take_presented();
    if (!surface) {
        fputs("ENG1 Training probe: no SDL presentation at capture tick\n", stderr);
        exit(1);
    }
    report_window(boundary, surface);
}
#endif

void probe_report_frame(const char *boundary)
{
    if (cpu_video_frames() == 0)
        return;
    printf("{\"frame_boundary\":\"%s\",\"ordinal\":%lu,\"indexed\":\"", boundary, cpu_video_frames());
    print_hex(cpu_video_pixels(), cpu_video_width * cpu_video_height);
    fputs("\",\"palette_rgb\":\"", stdout);
    print_hex(cpu_video_palette(), 256 * 3);
    puts("\"}");
}

static HrcCommand01WireView move_fixture;
static RendererSprite64Packet sprite_fixture;
static unsigned int fixture_callbacks;
static unsigned char fixture_locks[2];
extern unsigned char g_exe_ba01f0;
extern unsigned long __cdecl host_enable_clear_callbacks(void);
typedef void (__cdecl *RendererFixtureCallback)(void);
extern RendererFixtureCallback __cdecl host_set_callback_zero(RendererFixtureCallback);

static void __cdecl renderer_fixture_callback(void)
{
    if (fixture_callbacks < 2)
        fixture_locks[fixture_callbacks] = g_exe_ba01f0;
    if (fixture_callbacks++ == 0)
        move_fixture.ordering_link = (renderer_raw32)(uintptr_t)&sprite_fixture;
}

int probe_renderer_fixture(void)
{
    static renderer_raw32 order_table[TITLE_ORDER_TABLE_COUNT];
    const unsigned char *frame;

    cpu_video_initialize();
    if (!cpu_video_add_region(order_table, sizeof(order_table)) ||
        !cpu_video_add_region(&move_fixture, sizeof(move_fixture)) ||
        !cpu_video_add_region(&sprite_fixture, sizeof(sprite_fixture)))
        return 1;
    order_table[0] = (renderer_raw32)(uintptr_t)&move_fixture;
    move_fixture.tag = 1;
    move_fixture.destination_x = 15;
    move_fixture.destination_y = 240;
    move_fixture.source_x = 5;
    move_fixture.source_y = 224;
    move_fixture.width = 8;
    /* A8F0 calls BD80 for a zero-height copy. BD80 replaces the invalid
     * next pointer. The walker must reload it after the callback. */
    move_fixture.ordering_link = 0xdeadbeef;
    host_enable_clear_callbacks();
    host_set_callback_zero(renderer_fixture_callback);
    sprite_fixture.command = 0x64;
    sprite_fixture.x = 40;
    sprite_fixture.y = 25;
    sprite_fixture.width = 3;
    sprite_fixture.height = 2;
    indexed_vram[0] = 64;
    indexed_vram[2] = 96;
    indexed_vram[256] = 128;
    indexed_vram[257] = 192;
    indexed_vram[258] = 255;
    if (!cpu_video_submit((renderer_raw32)(uintptr_t)order_table, true) || fixture_callbacks != 2 ||
        fixture_locks[0] || fixture_locks[1] || cpu_video_frames() != 0)
        return 1;
    fixture_callbacks = 0;
    move_fixture.ordering_link = 0xdeadbeef;
    if (!cpu_video_submit((renderer_raw32)(uintptr_t)order_table, false)) {
        fprintf(stderr, "TITLE probe: %s\n", cpu_video_error());
        return 1;
    }
    frame = cpu_video_pixels() + 25 * cpu_video_width + 40;
    if (frame[0] != 64 || frame[1] != 0 || frame[2] != 96 ||
        frame[cpu_video_width] != 128 || frame[cpu_video_width + 1] != 192 ||
        frame[cpu_video_width + 2] != 255 || cpu_video_frames() != 1 ||
        fixture_callbacks != 2 || !fixture_locks[0] || fixture_locks[1])
        return 1;
    probe_report_frame("renderer_fixture");
    return 0;
}
