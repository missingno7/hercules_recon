#include "startup_probe.h"
#include "replay_state.h"
#include "../cpu_video.h"
#include "../indexed_texture.h"
#include "../../src/title/title_proc.h"
#include "hercules_packets.h"

#include <windows.h>
#include <bcrypt.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern TitleProc g_29e18[16];
extern void title_07510(TitleProc *);
extern int g_2a07c, g_2a038, g_2a068;
extern unsigned int g_2a030;

static long menu_phase(void)
{
    size_t i;
    for (i = 0; i < sizeof(g_29e18) / sizeof(g_29e18[0]); ++i)
        if (g_29e18[i].fn_00 == title_07510)
            return (long)g_29e18[i].state_04;
    return -1;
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

void probe_report_state(const ResourceCallbackContext *context,
                        const unsigned char pad[4], const char *boundary)
{
    const struct replay_field fields[] = {
        {"engine.module", REPLAY_ID, 0, "title"},
        {"engine.tick", REPLAY_U32, context->tick_038, NULL},
        {"input.packet_buttons_active_low", REPLAY_U16, pad[2] | (pad[3] << 8), NULL},
        {"input.packet_status", REPLAY_U8, pad[0], NULL},
        {"input.packet_type", REPLAY_U8, pad[1], NULL},
        {"resource.blocked", REPLAY_U8, context->blocked_0df, NULL},
        {"resource.countdown", REPLAY_U32, context->countdown_0bc, NULL},
        {"resource.mode", REPLAY_U16, context->mode_09c, NULL},
        {"resource.remaining_sectors", REPLAY_I16, context->remaining_sectors_09e, NULL},
        {"resource.total_sectors", REPLAY_I16, context->total_sectors_0a0, NULL},
        {"resource.transfer_result", REPLAY_I32, context->transfer_result_0d8, NULL},
        {"resource.transfer_status", REPLAY_U16, context->transfer_status_0dc, NULL},
        {"rng.host.shared_first", REPLAY_U32, context->unknown_048, NULL},
        {"rng.host.shared_second", REPLAY_U32, context->unknown_04c, NULL},
        {"title.menu.highlight", REPLAY_U32, g_2a030, NULL},
        {"title.menu.idle_ticks", REPLAY_I32, g_2a038, NULL},
        {"title.menu.phase", REPLAY_I32, menu_phase(), NULL},
        {"title.menu.subphase", REPLAY_I32, g_2a07c, NULL},
    };
    const size_t field_count = sizeof(fields) / sizeof(fields[0]);
    BCRYPT_ALG_HANDLE algorithm = NULL;
    BCRYPT_HASH_HANDLE hash = NULL;
    unsigned char digest[32];
    size_t i;
    int success = 0;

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

static void print_hex(const unsigned char *data, size_t count)
{
    static const char digits[] = "0123456789abcdef";
    size_t i;
    for (i = 0; i < count; ++i) {
        putchar(digits[data[i] >> 4]);
        putchar(digits[data[i] & 15]);
    }
}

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

int probe_renderer_fixture(void)
{
    static renderer_raw32 order_table[TITLE_ORDER_TABLE_COUNT];
    static RendererSprite64Packet sprite;
    const unsigned char *frame;

    cpu_video_initialize();
    if (!cpu_video_add_region(order_table, sizeof(order_table)) ||
        !cpu_video_add_region(&sprite, sizeof(sprite)))
        return 1;
    order_table[0] = (renderer_raw32)(uintptr_t)&sprite;
    sprite.command = 0x64;
    sprite.x = 40;
    sprite.y = 25;
    sprite.width = 3;
    sprite.height = 2;
    indexed_vram[0] = 64;
    indexed_vram[2] = 96;
    indexed_vram[256] = 128;
    indexed_vram[257] = 192;
    indexed_vram[258] = 255;
    if (!cpu_video_submit((renderer_raw32)(uintptr_t)order_table, false)) {
        fprintf(stderr, "TITLE probe: %s\n", cpu_video_error());
        return 1;
    }
    frame = cpu_video_pixels() + 25 * cpu_video_width + 40;
    if (frame[0] != 64 || frame[1] != 0 || frame[2] != 96 ||
        frame[cpu_video_width] != 128 || frame[cpu_video_width + 1] != 192 ||
        frame[cpu_video_width + 2] != 255 || cpu_video_frames() != 1)
        return 1;
    probe_report_frame("renderer_fixture");
    return 0;
}
