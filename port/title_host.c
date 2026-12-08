#define SDL_MAIN_HANDLED
#include <SDL3/SDL.h>
#ifdef HERCULES_TRACE_ENG1
#include "instrumentation/eng1_probe_driver.h"
#ifdef HERCULES_GAME_SMOKE
#include "instrumentation/smoke_loader.h"
extern void __cdecl host_engine_resolve(void);
extern void __cdecl host_engine_select(const char *, const char *);
#endif
#include "instrumentation/oracle_probe.h"
#endif
#include <SDL3/SDL_main.h>

#include <errno.h>
#include <stdint.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>
#include <mmsystem.h>

#include "audio_bank.h"
#include "host_clock.h"
#include "native_profile.h"
#include "native_rng.h"
#include "../src/title/title_engine.h"
#include "../src/pc/host_engine_cells.h"
#include "../src/pc/host_file_callbacks.h"
#include "asset_archive.h"
#include "hercules_host_abi.h"
#include "indexed_texture.h"
#include "cpu_video.h"
#include "render/renderer.h"
#include "render/scene_capture.h"
#include "window_video.h"
#ifdef HERCULES_MODERN_RENDERER
#include "modern/modern.h"
#endif
#include "hercules_state.h"

typedef int (__cdecl *TitleSlot)();
typedef struct HostRect { short x, y, w, h; } HostRect;
typedef struct HostSVector HostSVector;
typedef struct HostVector HostVector;
typedef struct HostMatrix HostMatrix;

/* The canonical link plan exports title_0c1f0 as PC_DLLEngineMain. */
extern void __cdecl title_0c1f0(TitleEngineInterface *source, unsigned long flags);

extern void __cdecl save_arena(unsigned char *, unsigned long);
extern void __cdecl initialize_pool(unsigned char *, unsigned long, unsigned long);
extern void __cdecl reinitialize_pool0(unsigned char *);
extern void *__cdecl host_allocate(void **, unsigned long, unsigned long);
extern void __cdecl host_free(void *);
extern void __cdecl bulk_free(unsigned long);
extern unsigned long __cdecl compact_all_wrapper(unsigned long);
extern unsigned long __cdecl compact_pool(unsigned long, unsigned long);
extern unsigned long __cdecl host_enable_clear_callbacks(void);
extern void __cdecl host_invoke_callback_zero(void);
extern void __cdecl empty_host_callback(void);
extern int __cdecl host_zero_callback(void); /* EXE 0xa340 */
extern unsigned long __cdecl host_sequence_next(int); /* EXE 0xac10 */
extern void __cdecl host_resource_reset_10760(unsigned long);
extern void __cdecl host_01bd0(short, short, int, int, short);
extern void __cdecl host_01d00(void);
extern void __cdecl host_01d30(void);
extern long __cdecl host_01dd0(int);
extern void __cdecl host_01e90(void);
extern void __cdecl host_01f50(void);
extern void __cdecl host_01d80(void);
extern int __cdecl host_01ee0(void);
extern void __cdecl host_041a0(void);
extern unsigned long __cdecl host_04260(unsigned long);
extern unsigned long __cdecl host_04280(void);
extern void __cdecl host_04240(void *);
extern void __cdecl host_pair_frame_initialize(void *, void *);
extern void __cdecl host_mode_packet_adapter(void *, unsigned long, unsigned long, unsigned long, unsigned long);
extern int __cdecl host_frame_header_copy(const unsigned long *);
extern int __cdecl host_frame_notify_zero(const void *, unsigned long, unsigned long, unsigned long);
extern int __cdecl frame_chain_write(void *, unsigned long);
extern void __cdecl host_0a710(HostRect *, unsigned long *);
extern unsigned short __cdecl host_0a640(unsigned char *, int, int, int, int, int, int);
extern int __cdecl host_0a8f0(HostRect *, int, int);
extern void __cdecl host_0ac40(void);
extern void __cdecl host_0a4c0(unsigned char *, int, int, int);
extern unsigned short __cdecl host_0a3a0(int, int);
extern unsigned short __cdecl host_0a3f0(int, int, int, int);
extern void __cdecl host_0b2f0(HostVector *);
extern void __cdecl host_0b310(long *);
extern void __cdecl host_0b320(void);
extern void __cdecl host_0b430(HostSVector *, HostSVector *, HostSVector *);
extern void __cdecl host_0b4a0(long *);
extern void __cdecl host_0b4b0(void);
extern void __cdecl host_0b740(void);
extern void __cdecl host_0b570(unsigned char *);
extern void __cdecl host_0b5c0(unsigned char *);
extern void __cdecl host_0b6b0(long, long, long);
extern void __cdecl host_0b6f0(HostSVector *);
extern void __cdecl host_0b720(short *);
extern void __cdecl host_0b810(short *);
extern void __cdecl host_0b660(unsigned char *);
extern void __cdecl host_0b840(void);
extern void __cdecl host_0b870(short *);
extern void __cdecl host_0b880(HostMatrix *);
extern void __cdecl host_0b8c0(HostVector *);
extern void __cdecl host_0b8f0(HostMatrix *);
extern void __cdecl host_0b920(void);
extern void __cdecl host_0b970(long, long);
extern void __cdecl host_0b990(long);
extern HostMatrix *__cdecl host_0b9e0(HostSVector *, HostMatrix *);
extern void __cdecl host_callback_ac50(void *, void *);
extern void __cdecl host_callback_42e0(unsigned long);
extern void __cdecl host_packet_command_0a570(void *);
extern void __cdecl host_packet_command_0a580(void *);
extern void __cdecl host_packet_command_0a590(void *);
extern void __cdecl host_packet_command_0a5a0(void *);
extern void __cdecl host_packet_command_0a5b0(void *);
extern void __cdecl host_packet_command_0a5c0(void *);
extern void __cdecl host_0a480(unsigned char *, int);
extern void __cdecl host_packet_command_0a5d0(void *);
extern void __cdecl host_packet_command_0a5e0(void *);
extern void __cdecl host_packet_fields_0a5f0(void *, const unsigned long *);
extern void __cdecl host_packet_fields_0a610(void *, const unsigned long *, unsigned short, unsigned short);
extern void __cdecl host_01a00(int);
extern void __cdecl host_015d0(void);
extern void __cdecl host_01610(void);
extern int __cdecl host_016b0(unsigned char *);
extern void __cdecl host_017d0(unsigned char, unsigned char);
extern void __cdecl host_018f0(unsigned char, unsigned char);
extern void __cdecl host_01b40(void);
extern void __cdecl host_01b90(int);
struct HostCdLoc;
extern int __cdecl host_0a150(unsigned char, struct HostCdLoc *, unsigned char *);
extern int __cdecl host_0a190(void);
extern void __cdecl host_music_apply_1000(void);
extern void __cdecl host_music_signal_1090(void);
extern void __cdecl host_music_set_bases_10b0(unsigned long, unsigned long);
extern int __cdecl host_music_load_1110(unsigned int, unsigned int);
extern short __cdecl host_music_bank_register_c040(void *, short);
extern short __cdecl host_music_bank_preload_c090(void *, short);
extern int __cdecl host_sfx_load_1330(unsigned int, unsigned int);
struct HostSfxProgramAttributes;
struct HostSfxToneAttributes;
extern short __cdecl host_sfx_program_attributes_be60(short, short, struct HostSfxProgramAttributes *);
extern short __cdecl host_sfx_tone_attributes_bec0(short, short, short, struct HostSfxToneAttributes *);
extern void __cdecl host_0bfe0(short);
extern int __cdecl host_0c0f0(int);
extern void __cdecl host_0c0e0(short, long *);
extern void __cdecl host_0c100(void);
extern void __cdecl host_0c200(short, short);
extern void __cdecl host_0c220(int);
extern int __cdecl host_0c250(unsigned long *);
extern void __cdecl host_0c280(short);
extern void __cdecl host_0c2b0(void);
extern void (__cdecl * __cdecl host_0c2d0(void (__cdecl *)(void)))(void);
extern short __cdecl host_0bf20(short, short, short, short, short, short, short);
extern short __cdecl host_0c160(short, short, short);
extern short __cdecl host_0c1c0(short, short *, short *);
extern void __cdecl host_warm_delivery_bcf0(void);
extern void __cdecl host_input_initialize_7bb0(void);
extern void __cdecl host_input_packets_initialize_4180(void);
extern void __cdecl host_input_set_last_state_7f10(unsigned long, unsigned long);
extern void __cdecl host_set_config_apply_guard_5750(unsigned long);
extern void (__cdecl * __cdecl host_set_callback_one(void (__cdecl *)(void)))(void);
extern void (__cdecl * __cdecl host_set_callback_zero(void (__cdecl *)(void)))(void);
extern int __cdecl host_return_one(void);
extern int __cdecl identity_value(int);
extern long __cdecl host_0bcd0(long, long);
extern HostMatrix *__cdecl host_0bb00(HostSVector *, HostMatrix *);
extern HostMatrix *__cdecl host_0bc30(HostMatrix *, HostVector *);
extern void __cdecl host_sound_bank_initialize_f3d0(unsigned int);
extern void __cdecl cleanup_native_f710(unsigned int);
extern short __cdecl host_0c140(short);
extern void __cdecl host_04b10(int, int);
extern long __cdecl host_packed_code_04bc0(long);
extern int __cdecl host_service_4040(const char *, const char *);
extern unsigned long __cdecl host_input_collect_8040(void);
extern void native_video_cleanup(void);
extern char g_host_engine_path_91bbd8[1024];
extern unsigned char g_host_setup_input_buffer1_7a2a40[];
extern short *g_exe_4361cc;
void bind_host_context(ResourceCallbackContext *, void *, unsigned long);
void __cdecl cleanup_native_9e10(void);
extern void __cdecl cleanup_native_ff40(int);
extern unsigned char g_fatal_entered;
extern void *__cdecl shrink_relocate(void *, unsigned long, unsigned long, unsigned long);
extern long __cdecl host_sector_seek(unsigned long);
extern size_t __cdecl host_sector_read(void *, unsigned long);
extern int __cdecl cleanup_native_4b50(int);
extern void __cdecl cleanup_native_4be0(void);
bool register_native_packet_regions(void);
bool register_packet_image(void *module);
extern void __cdecl cleanup_native_74c0(void);
extern void __cdecl archive_shutdown(void);
bool host_stack_contains(const void *destination, size_t bytes);

enum { arena_bytes = 0x300000, unsupported_service_exit = 2 };

typedef int (__cdecl *UnsupportedCallback)(void);
typedef char title_host_table_size[
    sizeof(TitleEngineInterface) == ENGINE_TABLE_WORD_COUNT * sizeof(renderer_u32) ? 1 : -1];
typedef char title_host_callback_size[sizeof(UnsupportedCallback) == sizeof(renderer_u32) ? 1 : -1];

extern ResourceCallbackContext g_resource_context_storage;
extern unsigned char g_host_source_arena[arena_bytes];
extern unsigned char g_host_source_auxiliary[1024];
static ResourceCallbackContext *const context = &g_resource_context_storage;
static unsigned char *const arena = g_host_source_arena;
static const char *asset_root;
static TitleEngineInterface host_table;
static bool windowed;
static unsigned long dispatch_count, dispatch_limit = 1;
static bool dispatch_complete;
static bool startup_complete;
void *g_host_engine_source_table_cell_365a0;
extern BYTE g_host_engine_call_flag_7a01fc;
extern int g_exe_91c46c;
extern LONG g_exe_cell_91c470;
extern DWORD g_exe_cell_91c474;
extern void __cdecl host_engine_dispatch_5ec0(void);
extern void __cdecl host_timing_dispatch_5f20(void);
extern void __cdecl host_timing_service_409cd0(void);
extern void __cdecl host_registry_read_config(void);
extern void __cdecl cleanup_native_4ac0(void);
extern void __cdecl host_set_config_apply_guard_5750(DWORD value);
extern void __cdecl host_normal_exit_104d0(void);
extern void __cdecl fatal_shutdown_chain(void);

#ifdef HERCULES_TRACE_BOOT
#include "instrumentation/startup_probe.h"
#include "instrumentation/traced_slots.h"
static unsigned long scripted_mask;
static bool script_walk;
static bool menu_reported, passwords_reported;
static bool timing_trace;
static bool resource_trace;
#ifdef HERCULES_TRACE_ENG1
static bool engine_active;
static bool eng3_active;
static unsigned long eng1_frame_watermark;
static int eng1_probe_level = -1;
static unsigned long eng1_training_ticks;
static unsigned long eng1_training_tick;
static unsigned long eng1_sweep_seed;
static int title_password_level;
static bool title_advance_from_forest;
static bool title_forest_completion_staged;
static bool eng1_capture_pcm;
static bool eng1_live_audio;
static bool eng1_training_idle;
static bool eng1_password_idle;
static bool eng3_password_idle;
static bool eng3_epoch_dispatch;
static const char *oracle_tape, *oracle_capture;
static bool oracle_slot89;
static unsigned long oracle_detail_tick = ULONG_MAX;
static bool eng1_extra_checkpoints[9601];
static unsigned long eng1_audio_start;

static bool training_checkpoint(unsigned long tick)
{
#ifdef HERCULES_MODERN_RENDERER
    /* A live motion clip uses only the endpoint visual checkpoint: synchronous
     * native-window hex reports stall display. State hashing stays per tick. */
    if (modern_motion_capture())
        return tick == eng1_training_ticks;
#endif
    return
#ifndef HERCULES_GAME_SMOKE
        eng3_password_idle ||
#endif
        tick == 30 || tick == 60 || tick == 120 || tick == 300 ||
#ifdef HERCULES_GAME_SMOKE
        tick % 250 == 0 ||
#endif
        tick == eng1_training_ticks ||
           eng1_extra_checkpoints[tick];
}

static void __cdecl report_eng1_boundary(void)
{
    probe_report_last_eng1_frame();
    eng1_probe_report_terminal_slot();
}

static bool present_oracle_frame(const unsigned char *pixels, const unsigned char *palette)
{
    enum OraclePhase phase = !engine_active ? oracle_title : oracle_slot89 ? oracle_eng1_live : oracle_eng1_setup;
    return probe_oracle_present(pixels, palette, phase, context->tick_038, dispatch_count);
}
#endif
static bool script_exit;
#ifdef HERCULES_GAME_SMOKE
static bool game_input_tape;
static bool input_log; /* --input-log: recorded per-poll masks and step flags */
#endif
#define BOOT_TRACE(...) fprintf(stderr, __VA_ARGS__)
#define REPORT_STATE(boundary) probe_report_state(context, g_host_setup_input_buffer1_7a2a40, boundary)
#else
#define BOOT_TRACE(...) ((void)0)
#define REPORT_STATE(boundary) ((void)0)
#endif

static _Noreturn void stop_host(const char *operation, const char *detail, int code)
{
    fprintf(stderr, "TITLE host: %s: %s\n", operation, detail);
    exit(code);
}

#ifdef HERCULES_TRACE_ENG1
static void begin_eng3_epoch_dispatch(void)
{
    /* Its first engine call can start inside TITLE's dispatch, so slot89
     * also arms this observer lazily. Only the headless password probe. */
    if (
#ifdef HERCULES_GAME_SMOKE
        false &&
#endif
        !eng3_epoch_dispatch && engine_active && eng3_active &&
        eng3_password_idle && !windowed && eng1_training_ticks) {
        if (!probe_eng3_epoch_begin_dispatch(context, eng1_training_tick + 1))
            stop_host("ENG3 epoch capture", probe_eng3_epoch_failure(), 1);
        eng3_epoch_dispatch = true;
    }
}
#endif

static _Noreturn void missing_slot(unsigned int slot)
{
    fprintf(stderr, "TITLE host: unimplemented host slot %u (+0x%03x)\n", slot, 4 * slot);
    REPORT_STATE("unsupported_host_slot");
    exit(unsupported_service_exit);
}

#define TITLE_HOST_SLOT(slot) \
    static int __cdecl missing_##slot(void) { missing_slot(slot); }
#include "title_host_slots.inc"
#undef TITLE_HOST_SLOT

int __cdecl hercules_port_card_open(const char *path, int flags, ...)
{
    (void)flags;
    stop_host("unimplemented memory-card file service", path, unsupported_service_exit);
}

static int __cdecl save_title_arena(int address, int bytes)
{
    if ((uintptr_t)address != (uintptr_t)arena || bytes != arena_bytes)
        stop_host("cold entry", "unexpected arena argument", 1);
    save_arena((unsigned char *)(uintptr_t)address, (unsigned long)bytes);
    BOOT_TRACE("TITLE entry copied table and called arena-save (+0x050)\n");
    return 0; /* EAX ignored at the cold-entry call. */
}

static int __cdecl reinitialize_title_pool(int address)
{
    reinitialize_pool0((unsigned char *)(uintptr_t)address);
    return 0; /* EAX ignored by TITLE startup. */
}

static int __cdecl reset_title_resources(void)
{
    /* EXE 0x10760 (src/pc/host_setup.c); its extra formal is ignored. */
    host_resource_reset_10760(0);
    return 0;
}

static int __cdecl reset_display_context(void)
{
    /* EXE 0x01d00 (src/pc/host_psx_shim_01bd0.c). */
    host_01d00();
    BOOT_TRACE("TITLE reset display context (+0x060)\n");
    return 0;
}

#ifndef HERCULES_GAME_SMOKE
void hercules_title_display_environment(int x, int y, int horizontal, int vertical, int mode)
{
    /* Port compatibility call sites provide the observed EXE 0x01bd0
     * operands explicitly. Keep the copied-table boundary. */
    g_engine_interface.slot_04c(x, y, horizontal, vertical, mode);
}

#endif

static int __cdecl allocate_title_block(int output, int bytes, int flags)
{
    void *result = host_allocate((void **)(uintptr_t)output, (unsigned long)bytes,
                                 (unsigned long)flags);
    if (!result)
        stop_host("arena allocation", "recovered pool exhausted", 1);
    return (int)(uintptr_t)result;
}

static int __cdecl release_title_block(int address)
{
    host_free((void *)(uintptr_t)address);
    return 0;
}

static int __cdecl compact_title_pool(int pool)
{
    return (int)compact_all_wrapper((unsigned long)pool);
}

static void check_resource_name(const char *prefix, const char *suffix)
{
    size_t prefix_size = strlen(prefix);
    if (prefix_size > legacy_path_limit || strlen(suffix) > legacy_path_limit - prefix_size)
        stop_host("archive path", "resource name exceeds the port buffer", 1);
}

static int __cdecl open_title_resource(const char *prefix, const char *suffix)
{
    /* EXE 0x3c50, host_file_open_close.c, with SDL archive backing. */
    check_resource_name(prefix, suffix);
    return host_file_open_only(prefix, suffix);
}

static bool arena_contains(uintptr_t destination, size_t bytes)
{
    uintptr_t offset = destination - (uintptr_t)arena;
    return offset <= arena_bytes && bytes <= arena_bytes - offset;
}

static void check_arena_span(uintptr_t destination, size_t bytes)
{
    if (!arena_contains(destination, bytes))
        stop_host("archive read", "destination outside the TITLE arena", 1);
}

static int __cdecl load_title_resource(const char *prefix, const char *suffix, void *destination, unsigned long requested)
{
    int result;
    /* EXE 0x3b50, host_file_callbacks.c. The provider keeps the native
     * request-size result on a short archive member. */
    check_resource_name(prefix, suffix);
    /* ENG1 dispatch_local_1f750 (0x1f750) first reads the eight-byte file
     * header into its stack frame, then requests the payload into the arena. */
    if (!arena_contains((uintptr_t)destination, requested) && !host_stack_contains(destination, requested))
        stop_host("archive read", "destination outside the arena or writable caller stack", 1);
    BOOT_TRACE("TITLE archive read (+0x068): %s%s (request %lu)\n", prefix, suffix, requested);
    result = (int)host_file_sync(prefix, suffix, destination, requested);
#ifdef HERCULES_TRACE_BOOT
    probe_report_sync(prefix, suffix, requested, result);
#endif
    return result;
}

static int __cdecl load_title_resource_async(const char *prefix, const char *suffix, int sector,
                                             void *destination, unsigned long requested)
{
    /* EXE 0x3d90, host_file_callbacks.c. A successful open on this path reads
     * whole sectors into the buffer, up to five per progress callback. */
    if (context->mode_09c != 1) {
        check_resource_name(prefix, suffix);
        if (requested > arena_bytes)
            stop_host("asynchronous archive read", "request exceeds the TITLE arena", 1);
        check_arena_span((uintptr_t)destination, (requested + 2047) & ~2047UL);
    }
    return host_file_async(prefix, suffix, sector, destination, requested);
}

static int __cdecl title_resource_length(const char *prefix, const char *suffix)
{
    /* EXE 0x40d0, host_file_callbacks.c. */
    check_resource_name(prefix, suffix);
    return (int)resource_file_length(prefix, suffix);
}

#ifdef HERCULES_TRACE_BOOT
static long __cdecl trace_sector_seek(unsigned long sector)
{
    long result = host_sector_seek(sector);
    fprintf(stderr, "resource sector_seek=%lu result=%ld\n", sector, result);
    return result;
}

static size_t __cdecl trace_sector_read(void *destination, unsigned long sectors)
{
    size_t result = host_sector_read(destination, sectors);
    fprintf(stderr, "resource sector_read=%lu bytes=%u\n", sectors, (unsigned)result);
    return result;
}
#endif

unsigned long __cdecl native_input_poll(void)
{
    unsigned long mask;
    /* EXE 0x8040 is called by BCF0 before its packet write, audio poll
     * and two callbacks. Process events before sampling configured keys. */
    window_video_events();
    mask = host_input_collect_8040();
#ifdef HERCULES_TRACE_BOOT
    if (script_exit)
        mask = scripted_mask;
#ifdef HERCULES_GAME_SMOKE
    if (input_log && !probe_input_log_next(&mask))
        stop_host("input log", "the replay polled input after the last logged sample", 1);
#endif
    probe_report_input(mask);
#endif
    return mask;
}

static int __cdecl original_empty_callback(void)
{
    empty_host_callback(); /* EXE 0xbe30, shared by several original slots. */
    return 0; /* EAX ignored by title_1d380. */
}

static bool upload_rect_supported(const HERC_TEX_RECT16 *rect)
{
    renderer_u32 last_byte;
    int right = rect->x + rect->width;
    int bottom = rect->y + rect->height;

    if (herc_tex_rect_supported(rect))
        return true;
    /* A710's cold-panel upload starts at y=512 and fills the last two
     * pages. The high-entry mapping is latched, as documented by
     * renderer_contract/texture_producer_domains.md. */
    return rect->x >= 0 && rect->width > 0 && rect->height > 0 &&
           rect->y >= 512 && right <= 1024 && bottom <= 1024 &&
           herc_tex_upload_high_y_byte_address((short)(right - 1), (short)(bottom - 1), 1, &last_byte) &&
           last_byte - HERC_TEX_MAP_BASE < sizeof(g_host_vram);
}

static int __cdecl upload_title_rect(int rect_address, int pixels)
{
    HERC_TEX_RECT16 rect;
    HostRect native_rect;
    uintptr_t offset = (uintptr_t)pixels - (uintptr_t)arena;
    unsigned long bytes;

    memcpy(&rect, (const void *)(uintptr_t)rect_address, sizeof(rect));
    /* EXE A710: A73A/A810 skip all pixel access for signed height<=0,
     * then A8DB still invokes BD80. ENG1 027A0 reaches height zero.
     * Keep the backend callback; no source or VRAM span is accessed.
     * Evidence: evidence/gp6b_empty_upload.json. */
    if (rect.height <= 0) {
        memcpy(&native_rect, &rect, sizeof(native_rect));
        port_renderer_upload_rect(&native_rect, (unsigned long *)(uintptr_t)pixels);
        return 0;
    }
    if (!upload_rect_supported(&rect))
        stop_host("texture upload slot 129 (+0x204)", "unsupported texture rectangle", unsupported_service_exit);
    bytes = (unsigned long)rect.width * rect.height * 2;
    if (offset > arena_bytes || bytes > arena_bytes - offset)
        stop_host("texture upload slot 129 (+0x204)", "source outside the TITLE arena", unsupported_service_exit);
    /* EXE 0xa710 (host_gpu_0a3a0.c) including its BD80 call. */
    memcpy(&native_rect, &rect, sizeof(native_rect));
    port_renderer_upload_rect(&native_rect, (unsigned long *)(uintptr_t)pixels);
#ifdef HERCULES_TRACE_BOOT
    {
        uint32_t hash = UINT32_C(2166136261);
        size_t i;
        size_t extent = rect.y >= 512 ? sizeof(g_host_vram) : indexed_texture_bytes;
        for (i = 0; i < extent; ++i) {
            hash ^= indexed_vram[i];
            hash *= UINT32_C(16777619);
        }
        BOOT_TRACE("TITLE texture upload (+0x204): (%d,%d) %dx%d, %lu bytes, map FNV-1a %08lx\n",
                   rect.x, rect.y, rect.width, rect.height, bytes, (unsigned long)hash);
    }
#endif
    return 0; /* EAX ignored by title_1d380. */
}

static int __cdecl pack_projection_page(int tp, int abr, int x, int y)
{
    /* EXE 0xa3f0, narrow unsigned return, host_gpu_0a3a0.c. */
    return host_0a3f0(tp, abr, x, y);
}

static int __cdecl upload_title_page(unsigned char *pixels, int tp, int abr,
                                     int x, int y, int width, int height)
{
    /* EXE 0xa640, host_gpu_0a3a0.c. Low WORDs are rectangle coordinates,
     * while full DWORD arguments matter to the packed return. */
    HERC_TEX_RECT16 rect = {(short)x, (short)y, (short)width, (short)height};
    if (!upload_rect_supported(&rect))
        stop_host("texture page slot 130 (+0x208)", "unsupported texture rectangle", unsupported_service_exit);
    check_arena_span((uintptr_t)pixels, (size_t)rect.width * rect.height * 2);
    return port_renderer_upload_page(pixels, tp, abr, x, y, width, height);
}

int title_vram_move(const HerculesCommand01Move *move)
{
    HostRect source = {(short)move->source_x, (short)move->source_y, (short)move->width, (short)move->height};
    HERC_TEX_RECT16 source_bounds;
    HERC_TEX_RECT16 destination = {(short)move->destination_x, (short)move->destination_y,
                                  source.w, source.h};
    memcpy(&source_bounds, &source, sizeof(source_bounds));
    /* A8F0 skips all copy setup when signed height <= 0, but still
     * invokes BD80. live_capture.md proves the zero-height branch. */
    if (source.h <= 0) {
        port_renderer_move_rect(&source, move->destination_x, move->destination_y);
        return 1;
    }
    if (move->destination_x != destination.x || move->destination_y != destination.y)
        return 0;
    if (source.y >= 512) {
        /* A8F0 latches high-entry mapping for both endpoints. Stay within
         * the observed 128-word panel page so the rectangle overlap test
         * also describes the physical bytes. See texture_row_mapping.md. */
        if (destination.y < 512 || source.x + source.w > 128 ||
            destination.x + destination.width > 128 ||
            !upload_rect_supported(&source_bounds) || !upload_rect_supported(&destination))
            return 0;
    } else if (!herc_tex_rect_supported(&source_bounds) || !herc_tex_rect_supported(&destination)) {
        return 0;
    }
    /* A8F0's fast path in the current canonical C uses memcpy, so restrict
     * it to a disjoint move. Native byte-forward overlap needs its own path. */
    if (source.x < destination.x + source.w && destination.x < source.x + source.w &&
        source.y < destination.y + source.h && destination.y < source.y + source.h)
        return 0;
    port_renderer_move_rect(&source, move->destination_x, move->destination_y);
    return 1;
}

static int __cdecl move_title_rect(const HERC_TEX_RECT16 *rectangle, int x, int y)
{
    /* EXE 0xa8f0, host_gpu_0a3a0.c and renderer_contract/texture_row_mapping.md. */
    const HerculesCommand01Move move = {x, y, rectangle->x, rectangle->y,
                                        rectangle->width, rectangle->height};
    if (!title_vram_move(&move))
        stop_host("texture move slot 131 (+0x20c)", "unsupported VRAM move", unsupported_service_exit);
    return 0;
}

static int __cdecl submit_title_frame(unsigned long *table)
{
    /* AC60 reads BA01FC even if an engine restart clears context +0x40. */
#ifdef HERCULES_TRACE_ENG1
    bool prior_slot89 = oracle_slot89;
    unsigned long epoch_frame = cpu_video_frames();
    begin_eng3_epoch_dispatch();
    oracle_slot89 = true;
    bool detail = oracle_tape && engine_active && context->tick_038 == oracle_detail_tick;
    if (detail) {
        eng1_probe_trace_actors(oracle_detail_tick);
        cpu_video_trace_packets(true);
    }
#endif
#ifdef HERCULES_TRACE_ENG1
    /* e3up/259: ENG3 has 0x800 OT entries; TITLE/ENG1 use 0x500. */
    renderer_u32 slot_count = eng3_active ? ENG3_FRAME_ORDER_TABLE_COUNT : TITLE_ORDER_TABLE_COUNT;
    bool submitted = port_renderer_submit((renderer_raw32)(uintptr_t)table,
                                          g_host_engine_call_flag_7a01fc != 0, slot_count);
#else
    bool submitted = port_renderer_submit((renderer_raw32)(uintptr_t)table, g_host_engine_call_flag_7a01fc != 0,
                                         TITLE_ORDER_TABLE_COUNT);
#endif
#ifdef HERCULES_TRACE_ENG1
    oracle_slot89 = prior_slot89;
    if (detail)
        cpu_video_trace_packets(false);
    if (submitted && eng3_epoch_dispatch && cpu_video_frames() != epoch_frame) {
        if (cpu_video_frames() != epoch_frame + 1 ||
            !probe_eng3_epoch_note_publication(context))
            stop_host("ENG3 epoch capture", probe_eng3_epoch_failure(), 1);
    }
#endif
    if (!submitted) {
        REPORT_STATE("unsupported_renderer_route");
        stop_host("frame submission slot 89 (+0x164)", cpu_video_error(), unsupported_service_exit);
    }
    return 0;
}

static int __cdecl apply_title_palette(int level, const char *path)
{
    extern void __cdecl host_05760(int, const char *);
    port_renderer_palette(level, path); /* EXE 0x5760, host_movie_05350.cpp. */
    return 0; /* The original writer's caller ignores EAX. */
}

static int __cdecl play_title_movie(int movie, unsigned long trigger)
{
    char *path = NULL;
    SDL_IOStream *file;
    (void)trigger;

    /* EXE 0x5450/0x5350 (host_movie_05350.cpp, movie_writer.md).
     * The supplied asset root is the only media root in headless mode. */
    cleanup_native_9e10();
    if (SDL_asprintf(&path, "%s/data/%d.etv", asset_root, movie) < 0)
        stop_host("movie path", SDL_GetError(), 1);
    file = SDL_IOFromFile(path, "rb");
    BOOT_TRACE("TITLE movie (+0x250): %d (%s)\n", movie, file ? "present" : "absent");
    SDL_free(path);
    if (file) {
        SDL_CloseIO(file);
        stop_host("movie slot 148 (+0x250)", "ETV decoding is unsupported", unsupported_service_exit);
    }
    return 0; /* Original returns zero at 0x5489 for an absent movie. */
}

static int __cdecl normal_title_exit(void)
{
    BOOT_TRACE("TITLE requested normal exit (+0x238)\n");
    REPORT_STATE("normal_exit");
    host_normal_exit_104d0();
    abort();
}

static int __cdecl request_title_engine(const char *prefix, const char *suffix)
{
#ifdef HERCULES_TRACE_BOOT
    probe_report_engine("engine.switch_request", prefix, suffix);
#endif
#ifdef HERCULES_GAME_SMOKE
    if (!engine_active && prefix && suffix) {
        const bool eng3 = strstr(prefix, "ENGINE3") != NULL || strstr(prefix, "engine3") != NULL;
        REPORT_STATE(eng3 ? "eng3_handoff" : "eng1_handoff");
    }
#endif
    return host_service_4040(prefix, suffix); /* EXE 0x4040, host_engine_switch.c */
}

#ifdef HERCULES_GAME_SMOKE
static unsigned long smoke_entries, smoke_title_entries;
static bool smoke_title_pending;

void __cdecl native_engine_resolve(void)
{
    bool was_engine = engine_active;
    bool returned_eng3 = eng3_active;
    bool eng1 = strstr(g_host_engine_path_91bbd8, "\\eng1.dll") != NULL;
    bool eng3 = strstr(g_host_engine_path_91bbd8, "\\eng3.dll") != NULL;
    probe_report_engine("engine.resolve", g_host_engine_path_91bbd8, "");
    if (was_engine) {
        unsigned int mode = context->unknown_000[3];
        unsigned int initial_lives = context->unknown_000[0xb];
        unsigned int lives = context->unknown_000[0xc];
        printf("{\"smoke_engine_return\":{\"entry\":%lu,\"engine\":\"%s\",\"completed_ticks\":%lu,\"level\":%u,\"mode\":%u,\"initial_lives\":%u,\"lives\":%u}}\n",
               smoke_entries, returned_eng3 ? "eng3" : "eng1", eng1_training_tick,
               (unsigned int)context->unknown_000[0], mode, initial_lives, lives);
        /* Original ENG3 RVA 0xb059 sends modes above 33 through its default
         * branch at 0xb20b; when the context callback is null, 0xb2b0..0xb2c0
         * requests the host engine switch. ENG1 returns with the same mode-34,
         * zero-lives context in every measured game over (9,600-tick sweep).
         * Record that TITLE request as an endpoint before TITLE's idle walk. */
        if (game_input_tape && mode == 34 && lives == 0) {
            printf("{\"smoke_title_endpoint\":{\"password_level\":%u,\"module\":\"%s\",\"reason\":\"game_over_lives_exhausted\",\"engine_ticks\":%lu,\"mode\":%u,\"initial_lives\":%u,\"lives\":%u}}\n",
                   (unsigned int)title_password_level, returned_eng3 ? "eng3" : "eng1",
                   eng1_training_tick, mode, initial_lives, lives);
            dispatch_complete = true;
        }
        report_eng1_boundary();
    }
    engine_active = false;
    eng3_active = false;
    host_engine_resolve(); /* canonical 0x5c20, port-restricted Win32 leaves */
    if (eng1 || eng3) {
        printf("{\"title_level_selection\":{\"level\":%u,\"difficulty\":%u,\"module\":\"%s\"}}\n",
               (unsigned int)context->unknown_000[0], (unsigned int)context->unknown_000[0xe], eng3 ? "eng3" : "eng1");
        if (title_password_level && context->unknown_000[0] != title_password_level)
            stop_host("TITLE password selection", "selected level disagrees with requested route", 1);
        /* Handoff was recorded before unloading TITLE by the switch callback. */
        if (!eng1_probe_attach(g_host_engine_module_91c468, eng3, report_eng1_boundary))
            stop_host("smoke diagnostic attach", SDL_GetError(), 1);
        ++smoke_entries;
        eng1_frame_watermark = cpu_video_frames();
        engine_active = true;
        eng3_active = eng3;
    } else {
        ++smoke_title_entries;
        smoke_title_pending = was_engine;
        probe_reset_title_walk();
        menu_reported = passwords_reported = false;
    }
}
#else
/* The ordinary diagnostic resolves only a source-built image at the fixed
 * path beside this host. Read-only preflight happens before executable load. */
#ifdef HERCULES_TRACE_ENG1
static bool native_engine_source_preflight(const char *path)
{
    HMODULE mapping = LoadLibraryExA(path, NULL, LOAD_LIBRARY_AS_DATAFILE_EXCLUSIVE | LOAD_LIBRARY_AS_IMAGE_RESOURCE);
    unsigned char *image = (unsigned char *)((ULONG_PTR)mapping & ~(ULONG_PTR)3);
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)image;
    IMAGE_NT_HEADERS *pe;
    IMAGE_EXPORT_DIRECTORY *exports;
    DWORD *names, *functions;
    WORD *ordinals;
    DWORD i;
    bool found = false;
    if (!mapping)
        return false;
    if (dos->e_magic != IMAGE_DOS_SIGNATURE)
        goto done;
    pe = (IMAGE_NT_HEADERS *)(image + dos->e_lfanew);
    if (pe->Signature != IMAGE_NT_SIGNATURE || pe->OptionalHeader.Magic != IMAGE_NT_OPTIONAL_HDR32_MAGIC ||
        !pe->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXPORT].VirtualAddress)
        goto done;
    exports = (IMAGE_EXPORT_DIRECTORY *)(image + pe->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXPORT].VirtualAddress);
    names = (DWORD *)(image + exports->AddressOfNames);
    functions = (DWORD *)(image + exports->AddressOfFunctions);
    ordinals = (WORD *)(image + exports->AddressOfNameOrdinals);
    for (i = 0; i < exports->NumberOfNames; ++i) {
        if (!strcmp((const char *)image + names[i], "hercules_source_build_marker") &&
            ordinals[i] < exports->NumberOfFunctions &&
            !strcmp((const char *)image + functions[ordinals[i]], "hercules-source-smoke-v1"))
            found = true;
    }
done:
    FreeLibrary(mapping);
    return found;
}
#endif

static HMODULE WINAPI native_engine_load_library(LPCSTR basename)
{
#ifdef HERCULES_TRACE_ENG1
    const char *base = SDL_GetBasePath();
    char *path;
    char actual[MAX_PATH];
    HMODULE module;
    DWORD length;
    const char *marker;
    bool eng3 = _stricmp(basename, "eng3.dll") == 0;
    Eng1StopObserver observe = windowed || eng1_training_ticks ? report_eng1_boundary : NULL;
    if ((!eng3 && _stricmp(basename, "eng1.dll")) || !base ||
        SDL_asprintf(&path, "%shercules_%s_diagnostic.dll", base, eng3 ? "eng3" : "eng1") < 0)
        return NULL;
    if (!native_engine_source_preflight(path)) {
        SDL_free(path);
        SetLastError(ERROR_BAD_EXE_FORMAT);
        return NULL;
    }
    module = LoadLibraryExA(path, NULL, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!module) {
        SDL_free(path);
        return NULL;
    }
    length = GetModuleFileNameA(module, actual, sizeof(actual));
    marker = (const char *)GetProcAddress(module, "hercules_source_build_marker");
    if (!length || length >= sizeof(actual) || _stricmp(actual, path) || !marker ||
        strcmp(marker, "hercules-source-smoke-v1") || !register_packet_image(module) ||
        !eng1_probe_attach(module, eng3, observe)) {
        eng1_probe_detach();
        FreeLibrary(module);
        module = NULL;
    }
    SDL_free(path);
    return module;
#else
    (void)basename;
    SetLastError(ERROR_MOD_NOT_FOUND);
    return NULL;
#endif
}

static BOOL WINAPI native_engine_free_library(HMODULE module)
{
#ifdef HERCULES_TRACE_ENG1
    eng1_probe_detach();
#endif
    return FreeLibrary(module);
}

#define FreeLibrary native_engine_free_library
#define LoadLibraryA native_engine_load_library
#include "../src/pc/host_engine_loader.c"
#undef LoadLibraryA
#undef FreeLibrary
#undef HOST_ENGINE_MODULE_RELOAD

/* Host EngineSelect at 0x5b30 normalizes the request before resolution. */
void __cdecl native_engine_resolve(void)
{
#ifdef HERCULES_TRACE_BOOT
    bool eng1 = SDL_strcmp(g_host_engine_path_91bbd8, "m:\\pc\\eng1\\release\\eng1.dll") == 0;
    probe_report_engine("engine.resolve", g_host_engine_path_91bbd8, "");
#ifdef HERCULES_TRACE_ENG1
    bool eng3 = (eng1_sweep_seed || eng3_password_idle) &&
        SDL_strcmp(g_host_engine_path_91bbd8, "m:\\pc\\eng3\\release\\eng3.dll") == 0;
    if ((eng1_sweep_seed || eng3_password_idle || eng1_password_idle) && script_walk && (eng1 || eng3)) {
        printf("{\"title_level_selection\":{\"level\":%u,\"difficulty\":%u,\"module\":\"%s\"}}\n",
               (unsigned int)context->unknown_000[0], (unsigned int)context->unknown_000[0xe],
               eng3 ? "eng3" : "eng1");
        if (title_password_level && context->unknown_000[0] != title_password_level)
            stop_host("TITLE password selection", "selected level disagrees with the requested password", 1);
        if (eng1_password_idle) {
            if (!eng1)
                stop_host("ENG1 password idle", "TITLE selected a different engine", 1);
            printf("{\"eng1_password_idle\":{\"level\":%u,\"difficulty\":%u,\"initial_lives\":%u,\"lives\":%u,\"input\":\"%s\"}}\n",
                   (unsigned int)context->unknown_000[0], (unsigned int)context->unknown_000[0xe],
                   (unsigned int)context->unknown_000[0xb], (unsigned int)context->unknown_000[0xc],
                   game_input_tape ? "scripted" : "neutral");
        }
        if (eng3_password_idle) {
            if (!eng3)
                stop_host("ENG3 password idle", "TITLE selected a different engine", 1);
            /* Observe only: u0cc90.c:252 selects password difficulty;
             * u06bb0.cpp:1004-1011 and r16110.c:331 select/copy lives. */
            printf("{\"eng3_password_idle\":{\"level\":%u,\"difficulty\":%u,\"initial_lives\":%u,\"lives\":%u,\"input\":\"%s\"}}\n",
                   (unsigned int)context->unknown_000[0], (unsigned int)context->unknown_000[0xe],
                   (unsigned int)context->unknown_000[0xb], (unsigned int)context->unknown_000[0xc],
                   game_input_tape ? "scripted" : "neutral");
        }
        if (title_advance_from_forest &&
            (!title_forest_completion_staged || !eng1 || context->unknown_000[0] != 5))
            stop_host("TITLE Forest progression", "expected phase 0x29 to select Thebes", 1);
    }
    if ((script_walk || windowed) && (eng1 || eng3)) {
#else
    if (script_walk && eng1) {
#endif
        if (script_walk)
            probe_report_slot_trace();
#ifdef HERCULES_TRACE_ENG1
        REPORT_STATE(eng3 ? "eng3_handoff" : "eng1_handoff");
        /* EXE 0x5c10, host_engine_loader.c. Resume the active dispatcher
         * with the resolved entry of the separate source-built image. */
        /* Resolving and formatting a PDB line for every geometry call can
         * stall the window for seconds. Keep the first caller and final
         * boundary, plus the full slot counts and order fingerprint. */
        host_engine_resolve();
        if (eng1_probe_level >= 0) {
            /* A diagnostic level variant at the copied-context boundary.
             * The regular scripted scenario keeps TITLE's selection. */
            printf("{\"eng1_probe_level\":{\"title\":%u,\"forced\":%d}}\n",
                   (unsigned int)context->unknown_000[0], eng1_probe_level);
            context->unknown_000[0] = (unsigned char)eng1_probe_level;
        }
        eng1_frame_watermark = cpu_video_frames();
        engine_active = true;
        eng3_active = eng3;
#ifdef HERCULES_SCENE_CAPTURE
        scene_capture_engine(eng3 ? 3 : 1, context->unknown_000[0]);
#endif
        if (eng1_sweep_seed)
            probe_eng1_seeded_controls(1, eng1_sweep_seed);
        if (eng1_capture_pcm)
            native_audio_capture(probe_report_audio);
        if (eng1_live_audio)
            eng1_audio_start = native_audio_submitted_frames();
        if (windowed && eng1_training_ticks == 1)
            window_video_observe_present();
        return;
#else
        REPORT_STATE("eng1_handoff");
        exit(0);
#endif
    }
#endif
    host_engine_resolve();
}

#endif

static void bind_opaque_slot(unsigned long *word, TitleSlot provider)
{
    memcpy(word, &provider, sizeof(provider));
}

static void initialize_title_host(void)
{
    static const unsigned short input_defaults[] = {
        0x8000, 0x4000, 0x2000, 0x1000, 0x0400, 0x0800, 0x0100, 0x0200
    };
    /* Copy the representation only at the x86 table boundary. This covers
     * code cells that TITLE declares opaque as well as named callback cells. */
#define TITLE_HOST_SLOT(slot) do { \
        UnsupportedCallback callback = missing_##slot; \
        memcpy((unsigned char *)&host_table + (slot) * sizeof(callback), \
               &callback, sizeof(callback)); \
    } while (0);
#include "title_host_slots.inc"
#undef TITLE_HOST_SLOT

    host_table.signature_000 = ENGINE_TABLE_SIGNATURE;
    host_table.context_004 = context;
    host_table.arena_008 = arena;
    host_table.arena_bytes_00c = arena_bytes;
    host_table.data_010 = g_host_source_auxiliary;
    host_table.data_014 = g_exe_4361cc;
    host_table.slot_018 = original_empty_callback; /* EXE 0xbe30, interface_callbacks.c */
    host_table.slot_01c = host_zero_callback; /* EXE 0xa340, host_zero_callback.c */
    host_table.slot_020 = load_title_resource_async;
    host_table.slot_024 = host_cancel_load; /* EXE 0x3ea0, host_file_callbacks.c */
    host_table.slot_028 = (TitleSlot)host_music_apply_1000; /* EXE 0x1000, host_music.c */
    host_table.slot_02c = (TitleSlot)host_file_progress; /* EXE 0x3f00, host_file_callbacks.c */
    host_table.slot_030 = host_frame_close_state; /* EXE 0x3d30, host_file_open_close.c */
    host_table.slot_034 = compact_title_pool;
    bind_opaque_slot(&host_table.unused_038, (TitleSlot)compact_pool); /* EXE 0x48a0, host_pool_lifecycle_repaired.c */
    host_table.slot_03c = (TitleSlot)host_01d30; /* EXE 0x01d30, host_psx_shim_01bd0.c */
    host_table.slot_040 = release_title_block;
    host_table.slot_044 = (TitleSlot)bulk_free; /* EXE 0x47c0, host_pool_lifecycle_repaired.c */
    host_table.slot_048 = title_resource_length;
    host_table.slot_04c = (TitleSlot)host_01bd0; /* EXE 0x01bd0, host_psx_shim_01bd0.c */
    host_table.slot_050 = save_title_arena;
    host_table.slot_05c = reset_title_resources;
    host_table.slot_060 = reset_display_context;
    host_table.slot_064 = request_title_engine;
    host_table.slot_068 = load_title_resource;
    bind_opaque_slot(&host_table.unused_06c, (TitleSlot)host_016b0); /* EXE 0x16b0, host_sound_015d0.cpp */
    host_table.slot_070 = host_music_load_1110; /* EXE 0x1110, host_music.c */
    host_table.slot_074 = host_sfx_load_1330; /* EXE 0x1330, host_sfx.c */
    host_table.slot_078 = allocate_title_block;
    bind_opaque_slot(&host_table.unused_080, open_title_resource); /* EXE 0x3c50, host_file_open_close.c */
    /* EXE 0x41a0, 0x4260, 0x4240: host_psx_shim_041a0.c. */
    host_table.slot_084 = (TitleSlot)host_041a0;
    host_table.slot_088 = original_empty_callback; /* EXE 0xbe30, interface_callbacks.c */
    host_table.slot_08c = (TitleSlot)host_01d80; /* EXE 0x01d80, host_psx_shim_01bd0.c */
    bind_opaque_slot(&host_table.unused_090, (TitleSlot)host_music_signal_1090); /* EXE 0x1090, host_music.c */
    host_table.slot_094 = (TitleSlot)host_04260;
    bind_opaque_slot(&host_table.unused_098, (TitleSlot)host_04280); /* EXE 0x4280, host_psx_shim_041a0.c */
    bind_opaque_slot(&host_table.unused_09c, (TitleSlot)host_sector_read); /* EXE 0x3d00, host_sector_io.c */
#ifdef HERCULES_TRACE_BOOT
    if (resource_trace)
        bind_opaque_slot(&host_table.unused_09c, (TitleSlot)trace_sector_read);
#endif
    bind_opaque_slot(&host_table.unused_0a0, (TitleSlot)shrink_relocate); /* EXE 0x4690, host_pool_shrink.c */
    host_table.slot_0a4 = reinitialize_title_pool;
    host_table.slot_0ac = host_01ee0; /* EXE 0x01ee0, host_psx_shim_01bd0.c */
    host_table.slot_0b0 = (TitleSlot)host_01dd0; /* EXE 0x01dd0, host_psx_shim_01bd0.c */
    host_table.slot_0b4 = (TitleSlot)host_01e90; /* EXE 0x01e90, host_psx_shim_01bd0.c */
    host_table.slot_0b8 = (TitleSlot)host_01b90; /* EXE 0x1b90, host_sound_015d0.cpp */
    bind_opaque_slot(&host_table.unused_0bc, (TitleSlot)host_01b40); /* EXE 0x1b40, host_sound_015d0.cpp */
    bind_opaque_slot(&host_table.unused_0c0, (TitleSlot)host_sector_seek); /* EXE 0x3ce0, host_sector_io.c */
#ifdef HERCULES_TRACE_BOOT
    if (resource_trace)
        bind_opaque_slot(&host_table.unused_0c0, (TitleSlot)trace_sector_seek);
#endif
    host_table.slot_0c4 = (TitleSlot)host_music_set_bases_10b0; /* EXE 0x10b0, host_music.c */
    /* EXE 0x4300, 0xa4a0: host_frame_adapters.c. */
    host_table.slot_0c8 = (TitleSlot)host_pair_frame_initialize;
    host_table.slot_280 = (TitleSlot)host_frame_header_copy;
    bind_opaque_slot(&host_table.unused_2ac, (TitleSlot)host_mode_packet_adapter); /* EXE 0xa540, host_mode_packet.c */
    host_table.slot_0cc = (TitleSlot)host_callback_42e0; /* EXE 0x42e0 */
    host_table.slot_0d0 = (TitleSlot)host_01a00; /* EXE 0x1a00, host_sound_015d0.cpp */
    host_table.slot_0d4 = (TitleSlot)host_017d0; /* EXE 0x17d0, host_sound_015d0.cpp */
    host_table.slot_0d8 = (TitleSlot)host_018f0; /* EXE 0x18f0, host_sound_015d0.cpp */
    host_table.slot_0dc = (TitleSlot)host_015d0; /* EXE 0x15d0, host_sound_015d0.cpp */
    host_table.slot_0e0 = (TitleSlot)host_04240;
    host_table.slot_0e4 = (TitleSlot)host_01610; /* EXE 0x1610, host_sound_015d0.cpp */
    bind_opaque_slot(&host_table.unused_0e8, (TitleSlot)host_music_signal_1090); /* EXE 0x1090, host_music.c */
    host_table.slot_0ec = original_empty_callback; /* EXE 0xbe30, interface_callbacks.c */
    host_table.slot_0f0 = (TitleSlot)host_01f50; /* EXE 0x01f50, host_psx_shim_01bd0.c */
    host_table.slot_0f4 = original_empty_callback; /* EXE 0xbe30, interface_callbacks.c */
    host_table.slot_0f8 = host_return_one; /* EXE 0xbd40, host_return_one.c */
    host_table.slot_0fc = host_return_one;
    host_table.slot_100 = host_return_one;
    host_table.slot_104 = host_zero_callback; /* EXE 0xa340, host_zero_callback.c */
    host_table.slot_108 = (TitleSlot)host_callback_ac50; /* EXE 0xac50, host_callback_leaves.c */
    bind_opaque_slot(&host_table.unused_10c, (TitleSlot)host_0a150); /* EXE 0xa150, host_cd_shim_0a150.c */
    bind_opaque_slot(&host_table.unused_13c, (TitleSlot)host_0a190); /* EXE 0xa190, host_cd_shim_0a150.c */
    host_table.slot_140 = (TitleSlot)host_frame_notify_zero; /* EXE 0xac00, host_setup.c */
    host_table.slot_144 = (TitleSlot)frame_chain_write; /* EXE 0xac20, frame_chain_write.c */
    host_table.slot_164 = submit_title_frame; /* EXE 0xac60, renderer_contract/screen_ownership.md */
    host_table.slot_168 = (TitleSlot)port_renderer_flush; /* EXE 0xac40, host_gpu_0a3a0.c */
    host_table.slot_16c = host_zero_callback;
    host_table.slot_170 = (TitleSlot)host_set_callback_zero; /* EXE 0xbda0, host_callback_protocol.c */
    host_table.slot_178 = original_empty_callback;
    host_table.slot_180 = original_empty_callback;
    host_table.slot_184 = (TitleSlot)host_0bcd0; /* EXE 0xbcd0, host_gte_0b2f0.c */
    host_table.slot_18c = host_return_one; /* EXE 0xbd40, host_return_one.c */
    /* Each suffix below is the original EXE RVA, host_gte_0b2f0.c. */
    host_table.slot_190 = (TitleSlot)host_0b6b0;
    host_table.slot_194 = (TitleSlot)host_0b6f0;
    host_table.slot_198 = (TitleSlot)host_0b430;
    host_table.slot_19c = (TitleSlot)host_0b840;
    host_table.slot_1a0 = (TitleSlot)host_0b4b0;
    bind_opaque_slot(&host_table.unused_1a4, (TitleSlot)host_0b740); /* EXE B740, host_gte_0b2f0.c */
    host_table.slot_1a8 = (TitleSlot)host_0b920;
    host_table.slot_1ac = (TitleSlot)host_0b320;
    host_table.slot_1b0 = (TitleSlot)host_0b880;
    bind_opaque_slot(&host_table.unused_1b4, (TitleSlot)host_0b8f0); /* EXE 0xb8f0, host_gte_0b2f0.c */
    host_table.slot_1b8 = (TitleSlot)host_0b8c0;
    host_table.slot_1bc = (TitleSlot)host_0b2f0;
    host_table.slot_1c0 = (TitleSlot)host_0b4a0;
    bind_opaque_slot(&host_table.unused_1c4, (TitleSlot)host_0b810); /* EXE B810, geometry.md */
    host_table.slot_1c8 = (TitleSlot)host_0b720;
    host_table.slot_1d4 = (TitleSlot)host_0b5c0;
    host_table.slot_1d8 = (TitleSlot)host_0b570;
    bind_opaque_slot(&host_table.unused_1dc, (TitleSlot)host_0b660); /* EXE B660, module_packets.md */
    host_table.slot_1e0 = (TitleSlot)host_0b310;
    host_table.slot_1e4 = (TitleSlot)host_0b870;
    bind_opaque_slot(&host_table.unused_1e8, (TitleSlot)host_0a3a0); /* EXE 0xa3a0, host_gpu_0a3a0.c */
    host_table.slot_1f4 = pack_projection_page;
    host_table.slot_1f8 = original_empty_callback;
    host_table.slot_204 = upload_title_rect;
    host_table.slot_208 = upload_title_page;
    host_table.slot_20c = move_title_rect;
    host_table.slot_210 = identity_value; /* EXE 0xbce0, exe_helpers.c */
    host_table.slot_224 = cleanup_native_4b50; /* EXE 0x4b50, host_restart_selector.c */
    host_table.slot_22c = (TitleSlot)host_sound_bank_initialize_f3d0; /* EXE 0xf3d0, host_sound_bank.cpp */
    host_table.slot_230 = (TitleSlot)cleanup_native_f710; /* EXE 0xf710, audio_bank_release.cpp */
    host_table.slot_234 = (TitleSlot)host_set_config_apply_guard_5750; /* EXE 0x5750, host_startup_guard.c */
    host_table.slot_238 = normal_title_exit;
    host_table.slot_23c = port_renderer_shade;
    host_table.slot_240 = (TitleSlot)host_04b10; /* EXE 0x4b10, host_registry_04b10.c */
    host_table.slot_244 = apply_title_palette;
    host_table.slot_248 = (TitleSlot)host_packed_code_04bc0; /* EXE 0x4bc0, host_packed_code.c */
    host_table.slot_24c = (TitleSlot)host_input_set_last_state_7f10; /* EXE 0x7f10, host_input.c */
    host_table.slot_250 = play_title_movie;
    host_table.slot_258 = (TitleSlot)host_warm_delivery_bcf0; /* EXE 0xbcf0, host_warm_delivery.cpp */
    host_table.slot_27c = host_zero_callback;
    host_table.slot_284 = (TitleSlot)host_enable_clear_callbacks; /* EXE 0xbdf0, host_callback_protocol.c */
    bind_opaque_slot(&host_table.unused_28c, (TitleSlot)host_0b9e0); /* EXE B9E0, host_gte_0b2f0.c */
    host_table.slot_290 = (TitleSlot)host_0bb00; /* EXE 0xbb00, host_gte_0b2f0.c */
    host_table.slot_294 = (TitleSlot)host_0bc30; /* EXE 0xbc30, host_gte_0b2f0.c */
    host_table.slot_298 = host_zero_callback;
    host_table.slot_29c = host_zero_callback;
    host_table.slot_2a0 = original_empty_callback; /* EXE 0xbe30, interface_callbacks.c */
    bind_opaque_slot(&host_table.unused_2a4, (TitleSlot)host_packet_fields_0a5f0); /* EXE 0xa5f0, packet_field_neighbors.c, F3 clipping packet */
    bind_opaque_slot(&host_table.unused_2b0, (TitleSlot)host_packet_fields_0a610); /* EXE 0xa610, packet_field_neighbors.c, command 01 VRAM move */
    host_table.slot_2b4 = (TitleSlot)host_0a4c0; /* EXE 0xa4c0, host_gpu_0a3a0.c */
    host_table.slot_2b8 = (TitleSlot)host_0b970; /* EXE 0xb970, host_gte_0b2f0.c */
    host_table.slot_2bc = (TitleSlot)host_0b990; /* EXE 0xb990, host_gte_0b2f0.c */
    host_table.slot_2c8 = (TitleSlot)host_packet_command_0a570; /* EXE 0xa570, packet_command_setters.c */
    bind_opaque_slot(&host_table.unused_2cc, (TitleSlot)host_packet_command_0a580); /* EXE 0xa580, packet_command_setters.c */
    bind_opaque_slot(&host_table.unused_2d0, (TitleSlot)host_packet_command_0a590); /* EXE 0xa590, packet_command_setters.c */
    bind_opaque_slot(&host_table.unused_2d4, (TitleSlot)host_packet_command_0a5a0); /* EXE 0xa5a0, packet_command_setters.c */
    bind_opaque_slot(&host_table.unused_2d8, (TitleSlot)host_packet_command_0a5b0); /* EXE 0xa5b0, packet_command_setters.c */
    bind_opaque_slot(&host_table.unused_2dc, (TitleSlot)host_packet_command_0a5c0); /* EXE 0xa5c0, packet_command_setters.c */
    bind_opaque_slot(&host_table.unused_2e8, (TitleSlot)host_0a480); /* EXE 0xa480, host_gpu_0a3a0.c */
    host_table.slot_2e0 = (TitleSlot)host_packet_command_0a5d0; /* EXE 0xa5d0, packet_command_setters.c */
    bind_opaque_slot(&host_table.unused_2f0, (TitleSlot)host_packet_command_0a5e0); /* e3up/153, EXE 0xa5e0 */
    host_table.slot_2ec = host_zero_callback;
    host_table.slot_300 = host_0c0f0; /* EXE 0xc0f0, host_libsnd_0bf20.c */
    host_table.slot_310 = (TitleSlot)host_0c0e0; /* EXE 0xc0e0, host_libsnd_0bf20.c */
    bind_opaque_slot(&host_table.unused_324, (TitleSlot)empty_host_callback); /* EXE 0xbe30, interface_callbacks.c */
    bind_opaque_slot(&host_table.unused_328, (TitleSlot)host_0c100); /* EXE 0xc100, host_libsnd_0bf20.c */
    host_table.slot_330 = original_empty_callback; /* EXE 0xbe30, interface_callbacks.c */
    bind_opaque_slot(&host_table.unused_338, (TitleSlot)host_0c250); /* EXE 0xc250, host_libsnd_0bf20.c */
    bind_opaque_slot(&host_table.unused_340, (TitleSlot)host_0c280); /* EXE 0xc280, host_libsnd_0bf20.c */
    bind_opaque_slot(&host_table.unused_354, (TitleSlot)host_0c2b0); /* EXE 0xc2b0, host_libsnd_0bf20.c */
    host_table.slot_35c = (TitleSlot)host_0c200; /* EXE 0xc200, host_libsnd_0bf20.c */
    bind_opaque_slot(&host_table.unused_364, (TitleSlot)host_0c2d0); /* EXE 0xc2d0, host_libsnd_0bf20.c */
    bind_opaque_slot(&host_table.unused_368, (TitleSlot)host_0c220); /* EXE 0xc220, host_libsnd_0bf20.c */
    bind_opaque_slot(&host_table.unused_36c, (TitleSlot)empty_host_callback); /* EXE 0xbe30, interface_callbacks.c */
    host_table.slot_370 = original_empty_callback; /* EXE 0xbe30, interface_callbacks.c */
    host_table.slot_374 = (TitleSlot)host_0c1c0; /* EXE 0xc1c0, host_libsnd_0bf20.c */
    bind_opaque_slot(&host_table.unused_378, (TitleSlot)host_sfx_program_attributes_be60); /* EXE 0xbe60, host_sfx.c */
    bind_opaque_slot(&host_table.unused_37c, (TitleSlot)host_sfx_tone_attributes_bec0); /* EXE 0xbec0, host_sfx.c */
    host_table.slot_384 = (TitleSlot)host_0c140; /* EXE 0xc140, host_libsnd_0bf20.c */
    host_table.slot_388 = (TitleSlot)host_0bf20; /* EXE 0xbf20, host_libsnd_0bf20.c */
    host_table.slot_390 = (TitleSlot)host_0c160; /* EXE 0xc160, host_libsnd_0bf20.c */
    bind_opaque_slot(&host_table.unused_39c, (TitleSlot)host_0bfe0); /* EXE 0xbfe0, host_libsnd_0bf20.c */
    bind_opaque_slot(&host_table.unused_3a0, (TitleSlot)host_music_bank_register_c040); /* EXE 0xc040, host_music.c */
    bind_opaque_slot(&host_table.unused_3a4, (TitleSlot)host_music_bank_preload_c090); /* EXE 0xc090, host_music.c */
    host_table.slot_3d8 = host_zero_callback; /* EXE 0xa340, host_zero_callback.c */
    host_table.slot_3e0 = (TitleSlot)host_sequence_next;
    host_table.slot_3e4 = (TitleSlot)host_set_callback_one; /* EXE 0xbdd0, host_callback_protocol.c */

    /* Selected context writes before first dispatch from EXE 1ff0/10690.
     * Pool initialization and bulk-release are real recovered providers. */
    bind_host_context(context, arena, arena_bytes);
    host_set_config_apply_guard_5750(0);
    host_registry_read_config(); /* EXE 5E10 reads and validates Config before use. */
    save_arena(arena, arena_bytes);
    initialize_pool(arena, arena_bytes, 0);
    host_enable_clear_callbacks();
    host_input_initialize_7bb0();
    host_input_packets_initialize_4180();
    initialize_headless_audio();
    memcpy(context->unknown_066 + 6, input_defaults, sizeof(input_defaults));
    reset_title_resources();
    context->unknown_000[0] = 0xff;
    context->unknown_000[3] = 0x11;
    context->unknown_048 = 0x13546547UL;
    context->unknown_04c = 0xecab9ab8UL;
    host_crt_seed(0x13546547U); /* EXE 1FF0 host-owned seed. */
    bulk_free(0);
    host_set_config_apply_guard_5750(1);
    cleanup_native_4ac0();
    host_set_config_apply_guard_5750(0);
}

static void close_host(void)
{
#ifdef HERCULES_TRACE_ENG1
    if (engine_active && (windowed || eng1_training_ticks))
        report_eng1_boundary();
    if (eng1_live_audio && engine_active)
        printf("{\"eng1_audio_stream_frames\":%lu}\n", native_audio_submitted_frames() - eng1_audio_start);
#endif
    if (startup_complete) {
        if (!g_fatal_entered) {
            g_fatal_entered = 1;
            fatal_shutdown_chain();
        }
        close_native_audio_device();
    } else {
        close_native_audio_device();
        cleanup_native_74c0();
        archive_shutdown();
    }
    native_video_cleanup();
#ifdef HERCULES_GAME_SMOKE
    smoke_loader_shutdown();
#endif
    SDL_Quit();
}

/* The canonical timer calls this at each 5EC0 edge. Input is delivered by
 * BCF0 in that dispatch after the SDL message pump. */
void __cdecl native_scheduled_dispatch(void)
{
    unsigned long step;
    unsigned int flags = g_host_engine_call_flag_7a01fc;

    window_video_events();
    if (dispatch_complete || dispatch_count == dispatch_limit || window_video_quit_requested())
        return;
    step = ++dispatch_count;
#ifdef HERCULES_SCENE_CAPTURE
    scene_capture_begin(step, engine_active ? (eng3_active ? 3 : 1) : 0,
                        context->unknown_000[0], context->tick_038);
#endif
#ifdef HERCULES_TRACE_BOOT
    unsigned long previous_frame = cpu_video_frames();
#ifdef HERCULES_TRACE_ENG1
    eng3_epoch_dispatch = false;
    begin_eng3_epoch_dispatch();
#endif
    if (timing_trace)
        fprintf(stderr, "clock dispatch=%lu ms=%lu accumulator=%ld reset=%d flags=%u\n",
                step, (unsigned long)g_exe_cell_91c474, (long)g_exe_cell_91c470, g_exe_91c46c, flags);
    if (script_walk) {
        probe_begin_slot_trace();
#ifdef HERCULES_TRACE_ENG1
        if (!engine_active && title_advance_from_forest && !title_forest_completion_staged)
            title_forest_completion_staged = probe_stage_forest_completion(context);
        if (engine_active && eng1_training_ticks) {
#ifdef HERCULES_GAME_SMOKE
            if (input_log)
                ;
            else if (game_input_tape)
                probe_game_input_tape_tick(eng1_training_tick + 1);
            else
#endif
            if (eng1_sweep_seed)
                probe_eng1_seeded_controls(eng1_training_tick + 1, eng1_sweep_seed);
            else if (!eng1_training_idle && !oracle_tape)
                probe_eng1_training_controls(eng1_training_tick + 1);
            if (windowed && !flags && training_checkpoint(eng1_training_tick + 1))
                window_video_observe_present();
        } else if (!engine_active && !oracle_tape
#ifdef HERCULES_GAME_SMOKE
                   && !input_log
#endif
                   )
#endif
        probe_walk_controls(
#ifdef HERCULES_TRACE_ENG1
            title_password_level
#else
            0
#endif
        );
    }
    if (script_exit)
        scripted_mask = probe_script_input();
    BOOT_TRACE("TITLE host calling PC_DLLEngineMain (step %lu, flags=%u)\n", step, flags);
#endif
    host_engine_dispatch_5ec0();
#ifdef HERCULES_GAME_SMOKE
    if (!engine_active && title_password_level == 12) {
        long phase = probe_title_start_phase();
        /* TITLE 0x164b0 case 0x29: password result 12 selects a TITLE
         * ending process (0xcf easy / 0xfa otherwise), never an engine. */
        if (phase == 0xcf || phase == 0xfa) {
            printf("{\"smoke_title_endpoint\":{\"password_level\":12,\"phase\":%ld,\"engine_ticks\":0}}\n", phase);
            dispatch_complete = true;
        }
    }
    if (!engine_active && title_password_level >= 100 && title_password_level <= 103) {
        long phase = probe_title_start_phase();
        /* TITLE 0x164b0 sends special password results 100-103 through its
         * non-level case to phase 0xe6; no engine module is selected. */
        if (phase == 0xe6) {
            printf("{\"smoke_title_endpoint\":{\"password_level\":%d,\"phase\":%ld,\"engine_ticks\":0,\"module\":\"title\"}}\n",
                   title_password_level, phase);
            dispatch_complete = true;
        }
    }
    if (smoke_title_pending) {
        printf("{\"smoke_title_reentry\":{\"title_entry\":%lu,\"after_engine_entry\":%lu,\"dispatch\":%lu}}\n",
               smoke_title_entries, smoke_entries, step);
        REPORT_STATE("smoke_title_reentry");
        smoke_title_pending = false;
    }
#endif
#ifdef HERCULES_SCENE_CAPTURE
    scene_capture_end(context->tick_038);
#endif
#ifdef HERCULES_TRACE_ENG1
    if (engine_active) {
        if (script_walk)
            printf("{\"eng1_dispatch_return\":%lu}\n", step);
        if (eng1_training_ticks) {
            unsigned long tick = ++eng1_training_tick;
            if (eng3_epoch_dispatch) {
                if (!probe_eng3_epoch_complete_dispatch(context))
                    stop_host("ENG3 epoch capture", probe_eng3_epoch_failure(), 1);
            } else if (
#ifdef HERCULES_GAME_SMOKE
                false &&
#endif
                !eng1_sweep_seed && !eng1_password_idle && context->tick_038 != tick)
                stop_host("ENG1 Training tick", "engine tick disagrees with completed dispatch count", 1);
            if (eng3_active)
                probe_report_eng3_tick_state(context);
            else
                probe_report_eng1_frame_state(context, true);
#ifdef HERCULES_GAME_SMOKE
            if (cpu_video_frames() > eng1_frame_watermark) {
                probe_remember_eng1_frame(tick);
            }
#else
            if ((eng1_sweep_seed || eng1_password_idle) && cpu_video_frames() > eng1_frame_watermark) {
                probe_remember_eng1_frame(tick);
#endif
#ifdef HERCULES_GAME_SMOKE
            if (!flags && training_checkpoint(tick) && cpu_video_frames()) {
                char boundary[32];
                SDL_snprintf(boundary, sizeof(boundary), "eng1_tick_%lu", tick);
                probe_report_frame(boundary);
            }
#else
            } else if (!eng1_sweep_seed && !eng1_password_idle && !oracle_tape && training_checkpoint(tick)) {
                if (flags) {
                    printf("{\"eng1_checkpoint_suppressed\":%lu}\n", tick);
                } else {
                    char boundary[32];
                    if (cpu_video_frames() <= previous_frame)
                        stop_host("ENG1 Training frame", "no ENG1 publication at the capture tick", 1);
                    SDL_snprintf(boundary, sizeof(boundary), "eng1_tick_%lu", tick);
                    probe_report_frame(boundary);
                    if (windowed)
                        probe_report_presented(boundary);
                }
            }
#endif
            if (tick == eng1_training_ticks) {
                if (eng1_capture_pcm) {
                    native_clock_advance_fixture(33);
                    advance_native_audio(33); /* The interval after the final fixture dispatch. */
                    native_audio_capture(NULL);
                }
                dispatch_complete = true;
            }
        } else if (script_walk && cpu_video_frames() > eng1_frame_watermark) {
            probe_report_eng1_frame_state(context, false);
            probe_report_frame("eng1_complete_frame");
            dispatch_complete = true;
        }
        return;
    }
#endif
    REPORT_STATE(step == 1 ? "startup_handoff" : "direct_engine_return");
#ifdef HERCULES_TRACE_BOOT
    if (!menu_reported && cpu_video_frames() > previous_frame && probe_menu_interactive()) {
        menu_reported = true;
        probe_report_frame("interactive_menu");
        if (windowed)
            probe_report_window("interactive_menu");
        REPORT_STATE("interactive_menu");
    }
    if (script_walk && !passwords_reported && cpu_video_frames() > previous_frame && probe_passwords_visible()) {
        passwords_reported = true;
        if (windowed)
            probe_report_window("passwords");
        REPORT_STATE("passwords");
    }
#else
    (void)step;
    (void)flags;
#endif
}

int main(int argc, char **argv)
{
    const char *cd_cue = NULL;
    const char *profile_directory = NULL;
    int arg;
#ifdef HERCULES_TRACE_BOOT
    setvbuf(stdout, NULL, _IONBF, 0);
    if (argc == 2 && strcmp(argv[1], "--renderer-fixture") == 0)
        return probe_renderer_fixture();
#endif
    if (argc < 4 || (strcmp(argv[1], "--headless") != 0 && strcmp(argv[1], "--windowed") != 0) ||
        strcmp(argv[2], "--assets") != 0) {
        fputs("Usage: hercules_title_host (--headless | --windowed) --assets <HERCULES directory> [--profile <directory>] [--cd-cue <disc.cue>]\n", stderr);
        return 1;
    }
    windowed = strcmp(argv[1], "--windowed") == 0;
    if (windowed)
        dispatch_limit = ULONG_MAX;
    for (arg = 4; arg < argc; ++arg) {
#ifdef HERCULES_MODERN_RENDERER
        int modern_argument = modern_option(argc, argv, &arg);
        if (modern_argument < 0) stop_host("modern arguments", "invalid option value", 1);
        if (modern_argument) continue;
#endif
#ifdef HERCULES_TRACE_BOOT
        if (strcmp(argv[arg], "--steps") == 0 && arg + 1 < argc) {
            char *end;
            dispatch_limit = strtoul(argv[++arg], &end, 10);
            if (*end || dispatch_limit == 0 || dispatch_limit > 10000)
                stop_host("probe steps", "expected 1 through 10000", 1);
        } else if (strcmp(argv[arg], "--video-trace") == 0) {
            cpu_video_enable_event_trace();
        } else if (strcmp(argv[arg], "--timing-trace") == 0) {
            timing_trace = true;
        } else if (strcmp(argv[arg], "--rng-trace") == 0) {
            native_rng_enable_trace();
        } else if (strcmp(argv[arg], "--resource-trace") == 0) {
            resource_trace = true;
        } else if (strcmp(argv[arg], "--script-exit") == 0) {
            script_exit = true;
        } else if (strcmp(argv[arg], "--script-walk") == 0) {
            script_walk = true;
#ifdef HERCULES_GAME_SMOKE
        } else if (strcmp(argv[arg], "--input-log") == 0 && arg + 1 < argc && !input_log) {
            if (!probe_input_log_load(argv[++arg]))
                stop_host("input log", "invalid or empty session log", 1);
            input_log = true;
        } else if (strcmp(argv[arg], "--game-input-tape") == 0 && arg + 1 < argc && !game_input_tape) {
            if (!probe_game_input_tape_load(argv[++arg]))
                stop_host("game input tape", "invalid tape file", 1);
            game_input_tape = true;
#endif
#ifdef HERCULES_TRACE_ENG1
        } else if (strcmp(argv[arg], "--eng1-pcm") == 0) {
            eng1_capture_pcm = true;
        } else if (strcmp(argv[arg], "--eng1-live-audio") == 0) {
            eng1_live_audio = true;
        } else if (strcmp(argv[arg], "--eng1-training-idle") == 0) {
            eng1_training_idle = true;
        } else if (strcmp(argv[arg], "--eng1-password-idle") == 0 && arg + 1 < argc) {
            char *end;
            const char *number = argv[++arg];
            long level = strtol(number, &end, 10);
            if (end == number || *end || (level != 3 && level != 5 && level != 6 && level != 7 && level != 9 && level != 11
#ifdef HERCULES_GAME_SMOKE
                && level != 1 && level != 12
#endif
                ))
                stop_host("ENG1 password idle", "expected an ENG1 password level: 3, 5, 6, 7, 9 or 11", 1);
            eng1_password_idle = true;
            eng1_training_idle = true;
            title_password_level = (int)level;
        } else if (strcmp(argv[arg], "--eng3-password-idle") == 0 && arg + 1 < argc) {
            char *end;
            const char *number = argv[++arg];
            long level = strtol(number, &end, 10);
            if (end == number || *end || (level != 2 && level != 8 && level != 10))
                stop_host("ENG3 password idle", "expected an ENG3 password level: 2, 8 or 10", 1);
            eng3_password_idle = true;
            eng1_training_idle = true;
            title_password_level = (int)level;
        } else if (strcmp(argv[arg], "--oracle-tape") == 0 && arg + 2 < argc && !oracle_tape) {
            oracle_tape = argv[++arg];
            oracle_capture = argv[++arg];
        } else if (strcmp(argv[arg], "--oracle-detail") == 0 && arg + 1 < argc) {
            char *end;
            const char *number = argv[++arg];
            oracle_detail_tick = strtoul(number, &end, 10);
            if (end == number || *end || oracle_detail_tick >= 9600)
                stop_host("oracle detail", "expected a zero-based Training tick through 9599", 1);
        } else if (strcmp(argv[arg], "--eng1-checkpoint") == 0 && arg + 1 < argc) {
            char *end;
            const char *value=argv[++arg];
            if(strcmp(value,"all")==0){unsigned long tick;for(tick=1;tick<sizeof(eng1_extra_checkpoints)/sizeof(eng1_extra_checkpoints[0]);tick++)eng1_extra_checkpoints[tick]=true;}
            else {unsigned long tick = strtoul(value, &end, 10);
                if (*end || tick == 0 || tick >= sizeof(eng1_extra_checkpoints) / sizeof(eng1_extra_checkpoints[0]))
                    stop_host("ENG1 checkpoint", "expected all or a positive tick through 9600", 1);
                eng1_extra_checkpoints[tick] = true;}
        } else if (strcmp(argv[arg], "--eng1-sweep-seed") == 0 && arg + 1 < argc) {
            char *end;
            errno = 0;
            eng1_sweep_seed = strtoul(argv[++arg], &end, 0);
            if (errno || *end || eng1_sweep_seed == 0)
                stop_host("ENG1 sweep seed", "expected a nonzero 32-bit seed", 1);
        } else if (strcmp(argv[arg], "--eng1-title-advance-from-forest") == 0) {
            title_advance_from_forest = true;
        } else if (strcmp(argv[arg], "--eng1-password-level") == 0 && arg + 1 < argc) {
            char *end;
            long level = strtol(argv[++arg], &end, 10);
            if (*end || !((level >= 2 && level <= 11 && level != 4)
#ifdef HERCULES_GAME_SMOKE
                          || (level >= 100 && level <= 103)
#endif
                          ))
                stop_host("TITLE password level", "expected a supported password result", 1);
            title_password_level = (int)level;
        } else if (strcmp(argv[arg], "--eng1-training-ticks") == 0 && arg + 1 < argc) {
            char *end;
            eng1_training_ticks = strtoul(argv[++arg], &end, 10);
            if (*end || eng1_training_ticks == 0 || eng1_training_ticks > 9600)
                stop_host("ENG1 Training ticks", "expected 1 through 9600", 1);
        } else if (strcmp(argv[arg], "--eng1-level") == 0 && arg + 1 < argc) {
            char *end;
            long level = strtol(argv[++arg], &end, 10);
            if (end == argv[arg] || *end || level < 1 || level > 11 ||
                level == 2 || level == 4 || level == 8 || level == 10)
                stop_host("ENG1 diagnostic level", "expected an ENG1 level with an installed map", 1);
            eng1_probe_level = (int)level;
#endif
        } else
#endif
        if (strcmp(argv[arg], "--profile") == 0 && arg + 1 < argc && !profile_directory) {
            profile_directory = argv[++arg];
        } else if (strcmp(argv[arg], "--cd-cue") == 0 && arg + 1 < argc && !cd_cue) {
            cd_cue = argv[++arg];
        } else {
            stop_host("arguments", argv[arg], 1);
        }
    }
#ifdef HERCULES_TRACE_BOOT
    if (script_exit && script_walk)
        stop_host("probe arguments", "choose one script", 1);
    if (script_exit || script_walk)
        window_video_use_fixture_keys();
#ifdef HERCULES_TRACE_ENG1
#ifdef HERCULES_GAME_SMOKE
    if (game_input_tape && (!script_walk || windowed || !eng1_training_ticks || eng1_sweep_seed || oracle_tape))
        stop_host("game input tape", "requires scripted headless gameplay with a finite tick target", 1);
    if (input_log && (!script_walk || windowed || !eng1_training_ticks || game_input_tape || eng1_sweep_seed ||
                      eng1_training_idle || title_password_level || title_advance_from_forest ||
                      eng1_probe_level >= 0 || oracle_tape))
        stop_host("input log", "requires --script-walk, headless, a finite ENG1 tick bound and no other input script", 1);
#endif
    if (!script_walk && (!windowed || eng1_training_ticks || eng1_probe_level >= 0))
        stop_host("ENG1 diagnostic", "scripted fixtures require --script-walk", 1);
    if ((eng1_sweep_seed && (!eng1_training_ticks || windowed)) ||
        ((title_password_level || title_advance_from_forest) && !eng1_sweep_seed && !eng3_password_idle && !eng1_password_idle &&
         !(title_password_level >= 100 && title_password_level <= 103)))
        stop_host("ENG1 sweep", "requires a headless tick target and a nonzero seed", 1);
    if (eng1_password_idle && (
#ifndef HERCULES_GAME_SMOKE
        windowed ||
#endif
        !eng1_training_ticks || eng1_sweep_seed || eng3_password_idle ||
                               eng1_probe_level >= 0 || title_advance_from_forest || oracle_tape ||
                               (title_password_level != 3 && title_password_level != 5 && title_password_level != 6 &&
                                title_password_level != 7 && title_password_level != 9 && title_password_level != 11
#ifdef HERCULES_GAME_SMOKE
                                && title_password_level != 1 && title_password_level != 12
#endif
                                )))
        stop_host("ENG1 password idle", "requires a headless finite tick target and the unmodified TITLE password route", 1);
    if (eng3_password_idle && ((windowed
#ifdef HERCULES_GAME_SMOKE
                              && false
#endif
#ifdef HERCULES_MODERN_RENDERER
                              && !modern_enabled()
#endif
                              ) || !eng1_training_ticks || eng1_sweep_seed ||
                              eng1_probe_level >= 0 || title_advance_from_forest ||
                              (title_password_level != 2 && title_password_level != 8 && title_password_level != 10)))
        stop_host("ENG3 password idle", "requires a headless finite tick target and the unmodified TITLE password route", 1);
    if (title_advance_from_forest && (title_password_level || eng1_probe_level >= 0))
        stop_host("TITLE Forest progression", "select one level fixture", 1);
    if (eng1_training_idle && (!eng1_training_ticks || eng1_sweep_seed))
        stop_host("ENG1 idle fixture", "requires scripted Training with a finite tick target", 1);
    if (eng1_capture_pcm || eng1_live_audio)
        stop_host("ENG1 PCM fixture", "whole-game PCM fixture routing is unavailable with canonical audio providers; use an explicit bounded fixture harness", 1);
    if ((eng1_capture_pcm && (windowed || eng1_training_ticks != 600 || eng1_sweep_seed)) ||
        (eng1_live_audio && (!windowed || !eng1_training_ticks)))
        stop_host("ENG1 audio probe", "select headless 600-tick PCM or a windowed Training replay", 1);
    if (eng1_training_ticks && eng1_probe_level >= 0 && !eng1_sweep_seed)
        stop_host("ENG1 Training replay", "Training uses the unmodified TITLE selection", 1);
    if (oracle_tape && (windowed || !eng1_training_ticks || eng1_training_idle || eng1_sweep_seed || eng1_capture_pcm))
        stop_host("oracle capture", "requires scripted, headless Training with a finite tick target", 1);
    if (oracle_detail_tick != ULONG_MAX && (!oracle_tape || oracle_detail_tick >= eng1_training_ticks))
        stop_host("oracle detail", "select a tick within an oracle capture", 1);
#endif
    if (cd_cue && (script_exit || script_walk))
        stop_host("probe arguments", "scripted state comparisons use the software audio clock", 1);
#endif
    if (cd_cue && !windowed)
        stop_host("CD audio", "--cd-cue requires --windowed", 1);
    SDL_SetMainReady();
    if (!SDL_Init(SDL_INIT_EVENTS | ((windowed
#ifdef HERCULES_MODERN_RENDERER
        || modern_enabled()
#endif
        ) ? SDL_INIT_VIDEO : 0)))
        stop_host("SDL init", SDL_GetError(), 1);
    if (atexit(close_host) != 0) {
        SDL_Quit();
        stop_host("startup", "cannot register SDL cleanup", 1);
    }
    asset_root = argv[3];
#ifdef HERCULES_TRACE_ENG1
    if (oracle_tape) {
        if (!probe_oracle_open(oracle_tape, oracle_capture))
            stop_host("oracle capture", SDL_GetError(), 1);
        cpu_video_set_presenter(present_oracle_frame);
    }
#endif
    if (!profile_directory && windowed
#ifdef HERCULES_TRACE_BOOT
        && !script_exit && !script_walk
#endif
    ) {
        char *preferences = SDL_GetPrefPath("Disney Interactive", "Hercules Native");
        if (!preferences || !native_profile_configure(preferences, asset_root))
            stop_host("user profile", SDL_GetError(), 1);
        SDL_free(preferences);
    } else if (profile_directory && !native_profile_configure(profile_directory, asset_root)) {
        stop_host("user profile", SDL_GetError(), 1);
    }
    if (!asset_archive_open(asset_root))
        stop_host("read-only HERCULES.FS mount", SDL_GetError(), 1);

    native_clock_initialize(windowed);
    if (!windowed)
        native_audio_without_device();
    initialize_title_host();
#ifdef HERCULES_MODERN_RENDERER
    modern_install(); /* Install before the L2 forwarding shade observer. */
    if (modern_enabled() && !windowed && !modern_open(NULL))
        stop_host("modern GPU", SDL_GetError(), 1);
    if (modern_enabled() && !windowed)
        cpu_video_set_presenter(modern_indexed);
#endif
#ifdef HERCULES_SCENE_CAPTURE
    scene_capture_install(&host_table);
#endif
    if (timeBeginPeriod(1) != TIMERR_NOERROR)
        stop_host("host timer", "cannot request the original 1 ms timer resolution", 1);
    startup_complete = true;
    g_host_engine_source_table_cell_365a0 = &host_table;
#ifdef HERCULES_GAME_SMOKE
    host_engine_select("TITLE", ".DLL");
#else
    g_host_engine_entry_91c45c = (FARPROC)title_0c1f0;
#endif
#ifdef HERCULES_TRACE_BOOT
    if (script_walk)
        probe_install_slot_trace(&host_table);
#endif
    if (!register_native_packet_regions())
        stop_host("renderer initialization", "cannot register TITLE packet storage", 1);
    if (windowed) {
        if (!window_video_open())
            stop_host("SDL window", SDL_GetError(), 1);
        cpu_video_set_presenter(window_video_present);
#ifdef HERCULES_TRACE_ENG1
        if (eng1_live_audio) {
            SDL_Log("ENG1 SDL mixer fixture selected. This output is for PCM comparison.");
            if (!open_native_audio_device())
                stop_host("SDL audio fixture", SDL_GetError(), 1);
        } else
#endif
        if (!open_original_sound_device(window_video_native_handle()))
            stop_host("DirectSound", SDL_GetError(), 1);
        if (cd_cue && !mount_native_cd(cd_cue))
            stop_host("CD audio mount", SDL_GetError(), 1);
    }
    cpu_video_initialize();
    unsigned long last_audio_time = native_clock_milliseconds();
    while (!dispatch_complete && dispatch_count < dispatch_limit) {
#ifdef HERCULES_MODERN_RENDERER
        modern_engine(engine_active ? (eng3_active ? 3 : 1) : 0);
#endif
        window_video_events();
        if (window_video_quit_requested())
            break;
        if (windowed) {
            unsigned long now = native_clock_milliseconds();
            advance_native_audio(now - last_audio_time);
            last_audio_time = now;
            if (window_video_should_tick()) {
                host_timing_dispatch_5f20();
                window_video_finish_idle();
#ifdef HERCULES_MODERN_RENDERER
                if (modern_enabled() && !modern_draw())
                    stop_host("modern presentation", SDL_GetError(), 1);
#endif
                SDL_Delay(1); /* Yield between active message polls. */
            } else if (!SDL_WaitEvent(NULL)) {
                stop_host("SDL wait for window input", SDL_GetError(), 1);
            }
        } else {
            unsigned int elapsed = dispatch_count ? 33 : 0;
#if defined(HERCULES_TRACE_ENG1) && defined(HERCULES_GAME_SMOKE)
            if (input_log) {
                if (dispatch_count == probe_input_log_steps()) {
                    probe_input_log_finish();
                    dispatch_complete = true;
                    break;
                }
                /* The recorded EXE 5F20 catch-up flag for this step. */
                g_host_engine_call_flag_7a01fc = (BYTE)probe_input_log_begin_step(dispatch_count + 1);
            }
#endif
            native_clock_advance_fixture(elapsed);
            advance_native_audio(elapsed);
            host_timing_service_409cd0();
            native_scheduled_dispatch();
        }
    }
    if (dispatch_complete) {
#ifdef HERCULES_TRACE_ENG1
        if (oracle_tape && !probe_oracle_finish())
            stop_host("oracle capture", SDL_GetError(), 1);
#endif
        return 0;
    }
#ifdef HERCULES_TRACE_BOOT
    probe_report_frame("completed_dispatch");
    if (script_exit || script_walk)
        stop_host("TITLE script", "step budget or window closed before the scripted boundary", 1);
#endif
    return 0;
}
