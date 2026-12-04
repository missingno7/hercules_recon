#include "cpu_video.h"
#include "render/renderer.h"
#include "render/scene_capture.h"
#include "indexed_texture.h"
#include "hercules_sprite_geometry.h"
#include "hercules_staging.h"
#include "../src/pc/host_graphics_table_storage.h"
#include "../src/pc/host_color_cache.h"

#include <SDL3/SDL.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

extern void __cdecl graphics_native_071a0(void);
extern void __cdecl host_070c0(BYTE shade);
extern _Noreturn void __cdecl archive_fatal(const char *);
extern void __cdecl host_invoke_callback_zero(void);
extern int title_vram_move(const HerculesCommand01Move *move);
extern unsigned long g_host_frame_prefix[23];
extern unsigned char g_exe_ba01f0, g_exe_43a590;
extern unsigned char *g_exe_ba0210;
extern unsigned long g_exe_ba0214;
extern int g_exe_91c46c;
extern long g_raster_clip_x0, g_raster_clip_y0, g_raster_clip_x1, g_raster_clip_y1;
extern long g_raster_x[4], g_raster_y[4], g_raster_u[4], g_raster_v[4];
extern long g_raster_count, g_raster_color, g_raster_clut;
extern short g_raster_w, g_raster_h;
extern unsigned char *g_raster_texture;
extern int g_host_graphics_reciprocal_68e918[2048];
extern void __cdecl host_0c8f0(void);
extern void __cdecl host_0cab0(void);
extern void __cdecl host_0d420(void);
extern void __cdecl host_0e680(void);

/* AC60 staging and the canonical polygon rasterizer share these cells. */
extern long g_tpage_abr;
unsigned char (*const g_host_graphics_remap)[256] = g_host_graphics_tables_52c490.remap;
unsigned char (*const g_host_graphics_blend[4])[256] = {
    g_host_graphics_tables_52c490.average, g_host_graphics_tables_52c490.add,
    g_host_graphics_tables_52c490.subtract, g_host_graphics_tables_52c490.half_add
};

enum { surface_bytes = cpu_video_width * cpu_video_height, region_limit = 16 };

static unsigned char pixels[surface_bytes];
static unsigned char palette[256 * 3];
static unsigned char next_palette[sizeof(palette)];
static unsigned long frames;
static bool (*present_frame)(const unsigned char *, const unsigned char *);
static RendererAc60StateView staging;
static FrameRaw32Region regions[region_limit];
static size_t region_count;
static char error[128];

/* Bound the walk by the minimum packet header over the measured 0x11800-byte
 * active packet half plus the largest supported ENG3 order-table entry count. */
static renderer_raw32 visited[0x11800 / 8 + ENG3_FRAME_ORDER_TABLE_COUNT];

#ifdef HERCULES_TRACE_BOOT
static bool trace_events;

void cpu_video_enable_event_trace(void) { trace_events = true; }

static unsigned long digest(const unsigned char *bytes, size_t count)
{
    unsigned long hash = 2166136261UL;
    while (count--)
        hash = (hash ^ *bytes++) * 16777619UL;
    return hash;
}

static void video_event(const char *event)
{
    if (trace_events)
        fprintf(stderr, "video %s lock=%u dirty=%u surface=%08lx palette=%08lx\n", event,
                (unsigned)g_exe_ba01f0, (unsigned)g_exe_43a590,
                digest(pixels, sizeof(pixels)), digest(palette, sizeof(palette)));
}
#else
#define video_event(event) ((void)0)
#endif

/* Windowed 6FF0/7140 expose the same DIB view even across reentry. */
static void lock_frame(void)
{
    if (g_exe_ba01f0)
        return;
    g_exe_ba0210 = pixels;
    g_exe_ba0214 = cpu_video_width;
    g_exe_ba01f0 = 1;
    video_event("lock");
}

static void unlock_frame(void)
{
    if (g_exe_ba01f0) {
        g_exe_ba01f0 = 0;
        video_event("unlock");
    }
}

/* 6620 consumes the same dirty cell written by the canonical raster. */
static bool present_surface(void)
{
    if (!g_exe_43a590)
        return false;
    g_exe_43a590 = 0;
    video_event("present");
    if (!port_renderer_present(present_frame, pixels, palette))
        archive_fatal(SDL_GetError());
    return true;
}

static void classic_clear_color(unsigned char red, unsigned char green, unsigned char blue)
{
    HostColorCache *cache = &g_host_color_cache_56e418;
    unsigned int best_distance = 3 * 256 * 256;
    unsigned int index;

    /* 6EE0 skips an already locked view. 6850 searches LOGPALETTE, which
     * 6780 updates before 69A0 realizes the window palette. */
    if (g_exe_ba01f0)
        return;
    if (cache->red != red || cache->green != green || cache->blue != blue) {
        cache->red = red;
        cache->green = green;
        cache->blue = blue;
        for (index = 0; index < 256; ++index) {
            const unsigned char *rgb = &next_palette[index * 3];
            int r = red - rgb[0];
            int g = green - rgb[1];
            int b = blue - rgb[2];
            unsigned int distance = (unsigned int)(r * r + g * g + b * b);
            if (distance < best_distance) {
                best_distance = distance;
                cache->index = (unsigned char)index;
            }
        }
    }
    g_exe_ba0210 = pixels;
    g_exe_ba0214 = cpu_video_width;
    memset(pixels, cache->index, sizeof(pixels));
    g_exe_43a590 = 1;
    video_event("clear");
}

static void clear_color(unsigned char red, unsigned char green, unsigned char blue)
{
    port_renderer_clear(classic_clear_color, red, green, blue);
}

/* EXE 0x6780, renderer_contract/hercules_cif.h. The pending palette is
 * applied after the clear/present prefix (screen_ownership.md). */
void __cdecl cpu_video_palette_entry(short index, BYTE red, BYTE green, BYTE blue)
{
    unsigned char *rgb = &next_palette[index * 3];
    if (index == 0 || index == 255)
        red = green = blue = (BYTE)index;
    rgb[0] = red;
    rgb[1] = green;
    rgb[2] = blue;
}

void __cdecl graphics_native_06780(short index, BYTE red, BYTE green, BYTE blue)
{
    port_renderer_palette_entry(index, red, green, blue);
}

/* Windowed 69A0 unlocks, clears and presents before realizing the palette
 * and presenting through 6700. The wait argument is DirectDraw-only. */
void __cdecl graphics_native_069a0(unsigned char wait)
{
    (void)wait;
    g_exe_91c46c = 1;
    unlock_frame();
    clear_color(0, 0, 0);
    present_surface();
    memcpy(palette, next_palette, sizeof(palette));
    video_event("palette");
    g_exe_43a590 = 1;
    present_surface();
}

void cpu_video_initialize(void)
{
    int i;
    staging.clip_bounds.right = cpu_video_width;
    staging.clip_bounds.bottom = cpu_video_height;
    /* EXE 0x72a0, host_graphics_startup.cpp, before the GDI startup. */
    for (i = 1; i < 2048; ++i)
        g_host_graphics_reciprocal_68e918[i] = 0x40000000 / i;
    lock_frame(); /* EXE 72A0 locks before 71A0. */
    graphics_native_071a0(); /* Canonical startup palette and tables. */
}

void cpu_video_set_presenter(bool (*present)(const unsigned char *, const unsigned char *))
{
    present_frame = present;
}

/* Windowed 9740 sets the same dirty cell before calling 6620. */
void cpu_video_repaint(void)
{
    g_exe_43a590 = 1;
    present_surface();
}

bool cpu_video_add_region(void *base, renderer_u32 length)
{
    if (region_count == region_limit || length == 0)
        return false;
    regions[region_count].base = (renderer_raw32)(uintptr_t)base;
    regions[region_count].size = length;
    regions[region_count].bytes = base;
    ++region_count;
    return true;
}

void cpu_video_remove_region(void *base)
{
    size_t i;
    for (i = 0; i < region_count; ) {
        if (regions[i].bytes == base) {
            memmove(regions + i, regions + i + 1, (--region_count - i) * sizeof(*regions));
        } else {
            ++i;
        }
    }
}

static int resolve_packet(void *ignored, renderer_raw32 address, renderer_u32 bytes,
                          const renderer_u8 **result)
{
    size_t i;
    (void)ignored;
    for (i = 0; i < region_count; ++i) {
        if (frame_raw32_region_resolve(&regions[i], address, bytes, result))
        {
#ifdef HERCULES_SCENE_CAPTURE
            scene_capture_resolved(address, bytes);
#endif
            return 1;
        }
    }
    return 0;
}

int __cdecl cpu_video_set_shade(int value)
{
    /* Native 70CB..70D3 stores a non-FF value and returns. Only FF takes
     * the remap branch, which uses the live pointer, lock and pitch. */
    host_070c0((BYTE)value);
    video_event((BYTE)value == 0xff ? "shade_request" : "shade_store");
    return 0;
}

static void paint_native(void (__cdecl *draw)(void))
{
    g_tpage_abr = staging.page.page_mode;
    draw();
}

static void draw_polygon(const RendererDecodedPacket *packet, unsigned char *texture)
{
    const RendererAc60WorkspaceView *w = &staging.workspace;

    /* D420/E680 receive staged AC60 vertices in PC slot order. Keep the
     * canonical Q30 edge/span calculations and indexed inner loops. */
    memcpy(g_raster_x, &w->native_x_slot0, sizeof(g_raster_x));
    memcpy(g_raster_y, &w->native_y_slot0, sizeof(g_raster_y));
    memcpy(g_raster_u, &w->native_u_slot0, sizeof(g_raster_u));
    memcpy(g_raster_v, &w->native_v_slot0, sizeof(g_raster_v));
    g_raster_clip_x0 = staging.clip_bounds.left;
    g_raster_clip_y0 = staging.clip_bounds.top;
    g_raster_clip_x1 = staging.clip_bounds.right;
    g_raster_clip_y1 = staging.clip_bounds.bottom;
    g_raster_count = w->vertex_count;
    g_raster_texture = texture;
    g_raster_color = w->color0_red;
    g_raster_clut = w->clut_word;
    paint_native(packet->semitransparent ? host_0e680 : host_0d420);
}

static int draw_sprite(const RendererDecodedPacket *packet, renderer_u32 offset)
{
    renderer_sprite_geometry geometry = {0};
    renderer_u32 row, row_v;
    const renderer_u8 path = packet->semitransparent ? RENDERER_SPRITE_BLEND_PATH : RENDERER_SPRITE_COPY_PATH;

    geometry.x = packet->x[0];
    geometry.y = packet->y[0];
    geometry.width_word = packet->width;
    geometry.height_word = packet->height;
    geometry.u_offset = packet->u[0];
    geometry.v_offset = packet->v[0];
    geometry.selected_page_base = staging.workspace.texture_page_address;
    geometry.destination = 1;
    geometry.stride = cpu_video_width;
    geometry.bottom_limit = staging.clip_bounds.bottom;
    if (geometry.bottom_limit < 0 || geometry.bottom_limit > cpu_video_height) {
        SDL_snprintf(error, sizeof(error), "sprite 0x%02x clip bottom %d outside indexed surface",
                     (unsigned)packet->command, (int)geometry.bottom_limit);
        return 0;
    }
    if (renderer_sprite_geometry_prepare(&geometry, 1, path, staging.page.page_mode) == RENDERER_SPRITE_NO_DRAW)
        return 1;

    /* CAB0 and C8F0 use the full first UV offset, then wrap V at 64 KiB.
     * Check the actual reads against the shared VRAM backing, including
     * sprites on AC60's alternate bank. See renderer_contract/sprite_geometry.md. */
    row_v = geometry.first_row_v_offset;
    for (row = 0; row < geometry.height_word; ++row) {
        size_t start = (size_t)offset + geometry.u_offset + row_v;
        if (start >= sizeof(g_host_vram) || geometry.width_word > sizeof(g_host_vram) - start) {
            SDL_snprintf(error, sizeof(error), "sprite 0x%02x texture read outside indexed VRAM", (unsigned)packet->command);
            return 0;
        }
        row_v = (row_v + 0x100U) & 0xffffU;
    }

    g_raster_x[0] = packet->x[0];
    g_raster_y[0] = packet->y[0];
    g_raster_u[0] = packet->u[0];
    g_raster_v[0] = packet->v[0];
    g_raster_w = (short)packet->width;
    g_raster_h = (short)packet->height;
    g_raster_clip_y1 = staging.clip_bounds.bottom;
    g_raster_texture = indexed_vram + offset;
    paint_native(packet->semitransparent ? host_0c8f0 : host_0cab0);
    return 1;
}

static int draw_packet(const RendererDecodedPacket *packet)
{
    const renderer_raw32 page = staging.workspace.texture_page_address;
    renderer_u32 offset = page - HERC_TEX_MAP_BASE;

    /* Packet page decode supports the native alternate 0x180 bank. */
    if (page < HERC_TEX_MAP_BASE || offset > sizeof(g_host_vram) - 0x10000)
        return 0;
    if (packet->kind == RENDERER_PACKET_FT3 || packet->kind == RENDERER_PACKET_FT4 ||
        packet->kind == RENDERER_PACKET_GT4) {
        draw_polygon(packet, indexed_vram + offset);
        return 1;
    }
    return draw_sprite(packet, offset);
}

#ifdef HERCULES_TRACE_ENG1
static bool trace_packets;
static FILE *trace_deltas;
static unsigned long trace_packet_number;
static unsigned char trace_previous[surface_bytes];

void cpu_video_trace_packets(bool enable)
{
    const char *path = SDL_getenv("HERCULES_PACKET_DELTAS");
    trace_packets = enable;
    trace_packet_number = 0;
    if (enable && path) {
        trace_deltas = fopen(path, "wb");
        if (!trace_deltas)
            archive_fatal("open packet pixel trace");
    } else if (trace_deltas) {
        if (fclose(trace_deltas))
            archive_fatal("close packet pixel trace");
        trace_deltas = NULL;
    }
}

static void trace_pixel_changes(void)
{
    /* Each change records the packet ordinal, pixel offset and new index. */
    uint32_t record[3] = {trace_packet_number, 0, 0};
    for (record[1] = 0; record[1] < sizeof(pixels); ++record[1]) {
        const uint32_t offset = record[1];
        if (trace_previous[offset] == pixels[offset])
            continue;
        record[2] = pixels[offset];
        trace_previous[offset] = pixels[offset];
        if (fwrite(record, sizeof(record), 1, trace_deltas) != 1)
            archive_fatal("write packet pixel trace");
    }
}

static void trace_packet(const RendererDecodedPacket *packet, RendererAc60ApplyStatus status)
{
    ++trace_packet_number;
    fprintf(stderr, "oracle packet command=%02x kind=%d status=%d page=%08x clut=%04x color=%02x"
                    " xy=%d,%d;%d,%d;%d,%d;%d,%d uv=%u,%u;%u,%u;%u,%u;%u,%u size=%u,%u\n",
            (unsigned)packet->command, packet->kind, status, (unsigned)staging.workspace.texture_page_address,
            (unsigned)staging.workspace.clut_word, (unsigned)staging.workspace.color0_red,
            packet->x[0], packet->y[0], packet->x[1], packet->y[1], packet->x[2], packet->y[2],
            packet->x[3], packet->y[3], packet->u[0], packet->v[0], packet->u[1], packet->v[1],
            packet->u[2], packet->v[2], packet->u[3], packet->v[3], packet->width, packet->height);
}
#endif

static int consume_packet(void *ignored, renderer_raw32 address)
{
    RendererDecodedPacket packet;
    RendererAc60Event event;
    RendererAc60ApplyStatus status;
    const renderer_u8 *wire;
    renderer_u16 length;
    (void)ignored;

    if (!resolve_packet(NULL, address, 8, &wire))
        return 0;
    renderer_decode_packet(wire, 8, &packet);
    length = renderer_packet_capture_size(&packet);
    if (length < 8 || !resolve_packet(NULL, address, length, &wire))
        return 0;
    renderer_decode_packet(wire, length, &packet);
    status = renderer_ac60_apply_packet(wire, length, &staging, &event);
#ifdef HERCULES_SCENE_CAPTURE
    scene_capture_packet(address, wire, length, &packet, &staging);
#endif
#ifdef HERCULES_TRACE_ENG1
    if (trace_packets)
        trace_packet(&packet, status);
#endif
    /* A570's 0x28 and its bit-one variant have no matching AC60 raster
     * dispatch (renderer_contract/consumer_coverage.md). */
    if (status == RENDERER_AC60_APPLY_UNRECOGNIZED && (packet.command & 0xfdU) == 0x28U)
        return 1;
    if (status == RENDERER_AC60_APPLY_DEFERRED) {
        const HerculesCommand01Move *move = &event.deferred_copy;
        if (title_vram_move(move))
            return 1;
        SDL_snprintf(error, sizeof(error), "unsupported VRAM move (%d,%d %dx%d) to (%d,%d)",
                     (int)move->source_x, (int)move->source_y, (int)move->width, (int)move->height,
                     (int)move->destination_x, (int)move->destination_y);
        return 0;
    }
    if (status == RENDERER_AC60_APPLY_OK) {
        switch (event.kind) {
        case RENDERER_AC60_EVENT_E1_STATE:
        case RENDERER_AC60_EVENT_F3_CLIP:
        case RENDERER_AC60_EVENT_IGNORED_RASTER:
        case RENDERER_AC60_EVENT_OT_GATE:
        case RENDERER_AC60_EVENT_RASTER_SUPPRESSED:
            return 1;
        case RENDERER_AC60_EVENT_FT3:
        case RENDERER_AC60_EVENT_FT4:
        case RENDERER_AC60_EVENT_GT4:
        case RENDERER_AC60_EVENT_VARIABLE_SPRITE:
        case RENDERER_AC60_EVENT_SPRITE_8:
        case RENDERER_AC60_EVENT_SPRITE_16:
            if (draw_packet(&packet)) {
#ifdef HERCULES_TRACE_ENG1
                if (trace_deltas)
                    trace_pixel_changes();
#endif
                return 1;
            }
            break;
        default:
            break;
        }
    }
    if (!error[0])
        SDL_snprintf(error, sizeof(error), "command 0x%02x is outside the CPU renderer's supported routes (status %d)",
                     packet.command, status);
    return 0;
}

int cpu_video_submit_slots(renderer_raw32 table, bool suppress, renderer_u32 slot_count)
{
    FrameVisitGuard guard;
    FrameWalkStatus status;
    const unsigned char *draw = (const unsigned char *)g_host_frame_prefix;
    /* EXE AC60, renderer_contract/screen_ownership.md and live_capture.md.
     * The shared walker resolves the next link after command side effects. */
    error[0] = '\0';
    staging.raster_suppression_flag = suppress;
#ifdef HERCULES_SCENE_CAPTURE
    scene_capture_submit(table, slot_count, suppress);
#endif
    if (!suppress) {
        if (draw[0x18])
            clear_color(draw[0x19], draw[0x1a], draw[0x1b]);
        lock_frame();
    }
#ifdef HERCULES_TRACE_ENG1
    if (trace_deltas) {
        memcpy(trace_previous, pixels, sizeof(pixels));
        if (fwrite(pixels, sizeof(pixels), 1, trace_deltas) != 1)
            archive_fatal("write packet pixel trace background");
    }
#endif
    frame_visit_guard_init(&guard, visited, sizeof(visited) / sizeof(visited[0]));
    status = frame_walk_ac60_order_table_visit(resolve_packet, NULL, table, slot_count,
                                                &guard, consume_packet, NULL);
    if (status != FRAME_WALK_OK) {
        if (!error[0])
            SDL_snprintf(error, sizeof(error), "order-table traversal failed (%d)", status);
        return 0;
    }
    if (!suppress) {
        port_renderer_shade(0xff);
#ifdef HERCULES_TRACE_ENG1
        if (trace_deltas) {
            trace_packet_number = UINT32_MAX;
            trace_pixel_changes();
        }
#endif
        unlock_frame();
        if (present_surface())
            ++frames;
    }
    host_invoke_callback_zero();
    return 1;
}

int cpu_video_submit(renderer_raw32 table, bool suppress)
{
    return cpu_video_submit_slots(table, suppress, TITLE_ORDER_TABLE_COUNT);
}

const unsigned char *cpu_video_pixels(void) { return pixels; }
const unsigned char *cpu_video_palette(void) { return palette; }
unsigned long cpu_video_frames(void) { return frames; }
const char *cpu_video_error(void) { return error; }
