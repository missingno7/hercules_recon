/* HERCULES.EXE original object 0xa3a0..0xb2f0: PSX libgpu-style packets, VRAM upload and move, order-table renderer
 * One unit from host_gpu_0a3a0.c, host_frame_adapters.c, host_mode_packet.c, packet_command_setters.c,
 * packet_field_neighbors.c, host_setup.c, host_sequence.c, frame_chain_write.c, host_callback_leaves.c, host_gpu_storage.c
 * and host_sequence_storage.c. The order of functions and zero storage is the original's; names are working names. */
/* Measured compiler steering (owner ruling 2026-12-24): one whole-unit header
 * context controls operand/register order in 0xa3f0, 0xa640 and 0xa8f0 while
 * preserving equal peers. This measurement does not identify the original includes. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <mmsystem.h>
#include <math.h>
#include <time.h>
#include <string.h>

typedef struct HostRect { short x, y, w, h; } HostRect;

extern unsigned long g_host_frame_prefix[];
extern unsigned char g_host_vram[];
extern unsigned long g_host_sequence;
extern int __cdecl host_zero_callback();
extern void __cdecl host_invoke_callback_zero(void);

#define TPAGE_HI(tp, abr, x, y)     ((((tp) & 0x3) << 9) | (((abr) & 0x3) << 7) | (((y) & 0x300) >> 3) | (((x) & 0x3ff) >> 6))
#define TPAGE_LO(tp, abr, x, y)     ((((tp) & 0x3) << 7) | (((abr) & 0x3) << 5) | (((y) & 0x100) >> 4) | (((x) & 0x3ff) >> 6) | (((y) & 0x200) << 2))
#define VRAM_PAGE(n) (((unsigned char (*)[0x10000])g_host_vram)[n])
#define VRAM_HIGH_ROW(y) ((((y) & 0x1ff) + 0x1000) << 8)
#define VRAM_LOW_ROW(y) ((((y) >= 0x100 ? 0x800 : 0) + ((y) & 0xff)) << 8)
#define VRAM_COLUMN(xb) ((((xb) & 0x700) << 8) + ((xb) & 0xff))

unsigned short __cdecl host_0a3a0(int x, int y)
{
    return (unsigned short)((y << 6) | ((x >> 4) & 0x3f));
}

unsigned short __cdecl host_0a3c0(void *ignored, int x, int y)
{
    return (unsigned short)((y << 6) | ((x >> 4) & 0x3f));
}

void __cdecl host_0a3e0(unsigned char *p)
{
    p[7] = 0x7c;
}

unsigned short __cdecl host_0a3f0(int tp, int abr, int x, int y)
{
    if (host_zero_callback() == 1 || host_zero_callback() == 2)
        return (unsigned short)TPAGE_HI(tp, abr, x, y);
    return (unsigned short)TPAGE_LO(tp, abr, x, y);
}

void __cdecl host_0a480(unsigned char *p, int abe)
{
    if (abe)
        p[7] |= 2;
    else
        p[7] &= ~2;
}

int __cdecl host_frame_header_copy(const unsigned long *source)
{
    memcpy(g_host_frame_prefix, source, 23 * sizeof(unsigned long));
    return 0;
}

void __cdecl host_0a4c0(unsigned char *p, int dfe, int dtd, int tpage)
{
    unsigned long mode;
    if (host_zero_callback() == 1 || host_zero_callback() == 2)
        mode = (dfe ? 0x1000 : 0) | (dtd ? 0x800 : 0) | (tpage & 0x27ff);
    else
        mode = (dfe ? 0x400 : 0) | (dtd ? 0x200 : 0) | (tpage & 0x9ff);
    *(unsigned long *)(p + 4) = 0xe1000000 | mode;
}

void __cdecl host_mode_packet_adapter(void *packet, unsigned long ignored2,
                                     unsigned long ignored3,
                                     unsigned long value4,
                                     unsigned long value5)
{
    unsigned char *bytes = (unsigned char *)packet;

    *(unsigned long *)(bytes + 4) = value4;
    *(unsigned long *)(bytes + 8) = value5;
    bytes[7] = 0xe1;
}

/* Packet command bytes; each view models the one consumed stack argument. */
void __cdecl host_packet_command_0a560(void *packet)
{
    ((unsigned char *)packet)[7] = 0x20;
}

void __cdecl host_packet_command_0a570(void *packet)
{
    ((unsigned char *)packet)[7] = 0x28;
}

void __cdecl host_packet_command_0a580(void *packet)
{
    ((unsigned char *)packet)[7] = 0x24;
}

void __cdecl host_packet_command_0a590(void *packet)
{
    ((unsigned char *)packet)[7] = 0x2c;
}

void __cdecl host_packet_command_0a5a0(void *packet)
{
    ((unsigned char *)packet)[7] = 0x30;
}

void __cdecl host_packet_command_0a5b0(void *packet)
{
    ((unsigned char *)packet)[7] = 0x38;
}

void __cdecl host_packet_command_0a5c0(void *packet)
{
    ((unsigned char *)packet)[7] = 0x34;
}

void __cdecl host_packet_command_0a5d0(void *packet)
{
    ((unsigned char *)packet)[7] = 0x3c;
}

void __cdecl host_packet_command_0a5e0(void *packet)
{
    ((unsigned char *)packet)[7] = 0x64;
}

void __cdecl host_packet_fields_0a5f0(void *packet,
                                     const unsigned long *source)
{
    unsigned char *bytes = (unsigned char *)packet;
    *(unsigned long *)(bytes + 4) = source[0];
    *(unsigned long *)(bytes + 8) = source[1];
    bytes[7] = 0xf3;
}

void __cdecl host_packet_fields_0a610(void *packet,
                                     const unsigned long *source,
                                     unsigned short value3,
                                     unsigned short value4)
{
    unsigned char *bytes = (unsigned char *)packet;
    *(unsigned short *)(bytes + 12) = value3;
    *(unsigned short *)(bytes + 14) = value4;
    *(unsigned long *)(bytes + 16) = source[0];
    *(unsigned long *)(bytes + 20) = source[1];
    bytes[7] = 1;
}

void __cdecl host_0a710(HostRect *r, unsigned long *p);

unsigned short __cdecl host_0a640(unsigned char *pix, int tp, int abr, int x, int y, int w, int h)
{
    HostRect rect;
    rect.x = (short)x;
    rect.y = (short)y;
    rect.w = (short)w;
    rect.h = (short)h;
    host_0a710(&rect, (unsigned long *)pix);
    return (unsigned short)(host_zero_callback() == 1 || host_zero_callback() == 2
        ? TPAGE_HI(tp, abr, x, y) : TPAGE_LO(tp, abr, x, y));
}

void __cdecl host_0a710(HostRect *r, unsigned long *p)
{
    unsigned char *src = (unsigned char *)p;
    int y, xb, row;
    if (r->y >= 0x200) {
        for (y = r->y; y < r->y + r->h; y++) {
            row = VRAM_HIGH_ROW(y);
            if ((((r->x + r->w - 1) ^ r->x) & ~0x7f) == 0) {
                xb = r->x * 2;
                memcpy(&g_host_vram[VRAM_COLUMN(xb) + row], src, r->w * 2);
                src += r->w * 2;
            } else {
                for (xb = r->x * 2; xb < (r->x + r->w) * 2; xb++)
                    g_host_vram[VRAM_COLUMN(xb) + row] = *src++;
            }
        }
    } else {
        for (y = r->y; y < r->y + r->h; y++) {
            row = VRAM_LOW_ROW(y);
            if ((((r->x + r->w - 1) ^ r->x) & ~0x7f) == 0) {
                xb = r->x * 2;
                memcpy(&g_host_vram[VRAM_COLUMN(xb) + row], src, r->w * 2);
                src += r->w * 2;
            } else {
                for (xb = r->x * 2; xb < (r->x + r->w) * 2; xb++)
                    g_host_vram[VRAM_COLUMN(xb) + row] = *src++;
            }
        }
    }
    host_invoke_callback_zero();
}

int __cdecl host_0a8f0(HostRect *r, int x, int y)
{
    int sy, sxb, dxb, srow, drow;
    if (r->y >= 0x200) {
        for (sy = r->y; sy < r->y + r->h; sy++, y++) {
            srow = VRAM_HIGH_ROW(sy);
            drow = VRAM_HIGH_ROW(y);
            if ((((r->x + r->w - 1) ^ r->x) & ~0x7f) == 0 && (((x + r->w - 1) ^ x) & ~0x7f) == 0) {
                dxb = x * 2;
                sxb = r->x * 2;
                memcpy(&g_host_vram[VRAM_COLUMN(dxb) + drow], &g_host_vram[VRAM_COLUMN(sxb) + srow], r->w * 2);
            } else {
                for (dxb = x * 2, sxb = r->x * 2; sxb < (r->x + r->w) * 2; sxb++, dxb++)
                    g_host_vram[VRAM_COLUMN(dxb) + drow] = g_host_vram[VRAM_COLUMN(sxb) + srow];
            }
        }
    } else {
        for (sy = r->y; sy < r->y + r->h; sy++, y++) {
            srow = VRAM_LOW_ROW(sy);
            drow = VRAM_LOW_ROW(y);
            if ((((r->x + r->w - 1) ^ r->x) & ~0x7f) == 0 && (((x + r->w - 1) ^ x) & ~0x7f) == 0) {
                dxb = x * 2;
                sxb = r->x * 2;
                memcpy(&g_host_vram[VRAM_COLUMN(dxb) + drow], &g_host_vram[VRAM_COLUMN(sxb) + srow], r->w * 2);
            } else {
                for (dxb = x * 2, sxb = r->x * 2; sxb < (r->x + r->w) * 2; sxb++, dxb++)
                    g_host_vram[VRAM_COLUMN(dxb) + drow] = g_host_vram[VRAM_COLUMN(sxb) + srow];
            }
        }
    }
    host_invoke_callback_zero();
    return 0;
}

int __cdecl host_frame_notify_zero(const void *ignored0, unsigned long ignored1,
                                 unsigned long ignored2, unsigned long ignored3)
{
    host_invoke_callback_zero();
    return 0;
}

unsigned long __cdecl host_sequence_next(int ignored)
{
    return g_host_sequence++;
}

int __cdecl frame_chain_write(void *first, unsigned long raw_count)
{
    void **cursor;

    cursor = first;
    --raw_count;
    if ((int)raw_count > 0) {
        do {
            void **next;
            next = cursor + 1;
            --raw_count;
            *cursor = next;
            cursor = next;
        } while (raw_count != 0);
    }
    *cursor = 0;
    return 0;
}

void __cdecl host_0ac40(void)
{
    host_invoke_callback_zero();
}

typedef struct HostLinkNode HostLinkNode;
struct HostLinkNode { HostLinkNode *next; };

void __cdecl host_callback_ac50(HostLinkNode **head, HostLinkNode *node)
{
    node->next = *head;
    *head = node;
}

/* Software rasterizer state (0xa909b0..0xa90a10) and texture-page state (0xa8e6f4..0xa8e6fc). */
extern long g_raster_clip_x0;
extern long g_raster_clip_y0;
extern long g_raster_x[4];
extern long g_raster_y[4];
extern long g_raster_u[4];
extern long g_raster_v[4];
extern long g_raster_count;
extern unsigned char *g_raster_texture;
extern long g_raster_color;
extern long g_raster_clut;
extern short g_raster_w;
extern short g_raster_h;
extern long g_raster_clip_x1;
extern long g_raster_clip_y1;
extern unsigned long g_tpage_page;
extern long g_tpage_abr;
extern long g_tpage_direct;
/* Original 0x5f91/0x5fb3 writes and 0xac60 reads share RVA 0x7a01fc.
 * The timing owner supplies this same byte to GPU dispatch. */
extern unsigned char g_host_engine_call_flag_7a01fc;

extern void __cdecl graphics_native_06ee0(unsigned char, unsigned char, unsigned char);
extern int __cdecl graphics_native_06ff0(void);
extern void __cdecl host_070c0(unsigned char);
extern int __cdecl graphics_native_07140(void);
extern void __cdecl graphics_native_06620(void);
extern void __cdecl host_0d420(void);
extern void __cdecl host_0e680(void);
extern void __cdecl host_0c8f0(void);
extern void __cdecl host_0cab0(void);

#define PB(o) (((unsigned char *)p)[o])
#define PS(o) (*(short *)((unsigned char *)p + (o)))
#define PW(o) (*(unsigned short *)((unsigned char *)p + (o)))

void __cdecl host_0ac60(unsigned long *ot)
{
    unsigned long *p;
    unsigned int code;

    if (!g_host_engine_call_flag_7a01fc) {
        if (((unsigned char *)g_host_frame_prefix)[0x18])
            graphics_native_06ee0(((unsigned char *)g_host_frame_prefix)[0x19],
                                  ((unsigned char *)g_host_frame_prefix)[0x1a],
                                  ((unsigned char *)g_host_frame_prefix)[0x1b]);
        graphics_native_06ff0();
    }
    p = ot++;
    for (;;) {
        p = (unsigned long *)*p;
        while (p == ot) {
            p = (unsigned long *)*p;
            ot++;
        }
        if (p == 0)
            break;
        code = PB(7);
        if ((code & 0xe0) == 0x20) {
            if (g_host_engine_call_flag_7a01fc)
                continue;
            code &= ~2;
            if (code == 0x2c) {
                g_raster_x[0] = PS(0x08);
                g_raster_y[0] = PS(0x0a);
                g_raster_x[1] = PS(0x10);
                g_raster_y[1] = PS(0x12);
                g_raster_x[3] = PS(0x18);
                g_raster_y[3] = PS(0x1a);
                g_raster_x[2] = PS(0x20);
                g_raster_y[2] = PS(0x22);
                g_raster_v[0] = PB(0x0d) << 16;
                g_raster_u[0] = PB(0x0c) << 16;
                g_raster_v[1] = PB(0x15) << 16;
                g_raster_u[1] = PB(0x14) << 16;
                g_raster_v[3] = PB(0x1d) << 16;
                g_raster_u[3] = PB(0x1c) << 16;
                g_raster_v[2] = PB(0x25) << 16;
                g_raster_u[2] = PB(0x24) << 16;
                g_tpage_direct = (PW(0x16) & 0x180) == 0x180;
                g_tpage_page = PB(0x16) & 0x1f;
                g_raster_texture = VRAM_PAGE(g_tpage_page >> 1);
                if (g_tpage_direct)
                    g_raster_texture = VRAM_PAGE(16);
                g_tpage_abr = (PB(0x16) >> 5) & 3;
                g_raster_color = PB(4);
                g_raster_count = 4;
                g_raster_clut = PW(0x0e);
                if (PB(7) & 2)
                    host_0e680();
                else
                    host_0d420();
            } else if (code == 0x3c) {
                g_raster_x[0] = PS(0x08);
                g_raster_y[0] = PS(0x0a);
                g_raster_x[1] = PS(0x14);
                g_raster_y[1] = PS(0x16);
                g_raster_x[3] = PS(0x20);
                g_raster_y[3] = PS(0x22);
                g_raster_x[2] = PS(0x2c);
                g_raster_y[2] = PS(0x2e);
                g_raster_v[0] = PB(0x0d) << 16;
                g_raster_u[0] = PB(0x0c) << 16;
                g_raster_v[1] = PB(0x19) << 16;
                g_raster_u[1] = PB(0x18) << 16;
                g_raster_v[3] = PB(0x25) << 16;
                g_raster_u[3] = PB(0x24) << 16;
                g_raster_v[2] = PB(0x31) << 16;
                g_raster_u[2] = PB(0x30) << 16;
                g_tpage_direct = (PW(0x1a) & 0x180) == 0x180;
                g_tpage_page = PB(0x1a) & 0x1f;
                g_raster_texture = VRAM_PAGE(g_tpage_page >> 1);
                if (g_tpage_direct)
                    g_raster_texture = VRAM_PAGE(16);
                g_tpage_abr = (PB(0x1a) >> 5) & 3;
                g_raster_color = PB(4);
                g_raster_count = 4;
                g_raster_clut = PW(0x0e);
                if (PB(7) & 2)
                    host_0e680();
                else
                    host_0d420();
            } else if (code == 0x24) {
                g_raster_x[0] = PS(0x08);
                g_raster_y[0] = PS(0x0a);
                g_raster_x[1] = PS(0x10);
                g_raster_y[1] = PS(0x12);
                g_raster_x[3] = g_raster_x[2] = PS(0x18);
                g_raster_y[3] = g_raster_y[2] = PS(0x1a);
                g_raster_v[0] = PB(0x0d) << 16;
                g_raster_u[0] = PB(0x0c) << 16;
                g_raster_v[1] = PB(0x15) << 16;
                g_raster_u[1] = PB(0x14) << 16;
                g_raster_v[3] = g_raster_v[2] = PB(0x1d) << 16;
                g_raster_v[3] = g_raster_u[2] = PB(0x1c) << 16;
                g_tpage_direct = (PW(0x16) & 0x180) == 0x180;
                g_tpage_page = PB(0x16) & 0x1f;
                g_raster_texture = VRAM_PAGE(g_tpage_page >> 1);
                if (g_tpage_direct)
                    g_raster_texture = VRAM_PAGE(16);
                g_tpage_abr = (PB(0x16) >> 5) & 3;
                g_raster_color = PB(4);
                g_raster_count = 3;
                g_raster_clut = PW(0x0e);
                if (PB(7) & 2)
                    host_0e680();
                else
                    host_0d420();
            }
        } else if ((code & 0xe0) == 0x60) {
            if (g_host_engine_call_flag_7a01fc)
                continue;
            g_raster_texture = VRAM_PAGE(g_tpage_page >> 1);
            if (g_tpage_direct)
                g_raster_texture = VRAM_PAGE(16);
            code &= ~2;
            if (code == 0x7c) {
                g_raster_x[0] = PS(0x08);
                g_raster_y[0] = PS(0x0a);
                g_raster_u[0] = PB(0x0c);
                g_raster_v[0] = PB(0x0d);
                g_raster_w = g_raster_h = 16;
                if (PB(7) & 2)
                    host_0c8f0();
                else
                    host_0cab0();
            } else if (code == 0x74) {
                g_raster_x[0] = PS(0x08);
                g_raster_y[0] = PS(0x0a);
                g_raster_u[0] = PB(0x0c);
                g_raster_v[0] = PB(0x0d);
                g_raster_w = g_raster_h = 8;
                if (PB(7) & 2)
                    host_0c8f0();
                else
                    host_0cab0();
            } else if (code == 0x64) {
                g_raster_x[0] = PS(0x08);
                g_raster_y[0] = PS(0x0a);
                g_raster_u[0] = PB(0x0c);
                g_raster_v[0] = PB(0x0d);
                g_raster_w = PW(0x10);
                g_raster_h = PW(0x12);
                if (PB(7) & 2)
                    host_0c8f0();
                else
                    host_0cab0();
            }
        } else if ((code & 0xe0) == 0x40) {
            if (g_host_engine_call_flag_7a01fc)
                continue;
        } else if ((code & 0xe0) == 0xe0 || (code & 0xe0) == 0) {
            if (code == 0xe1) {
                g_tpage_direct = (p[1] & 0x180) == 0x180;
                g_tpage_page = p[1] & 0x1f;
                g_tpage_abr = (p[1] >> 5) & 3;
            } else if (code == 1) {
                host_0a8f0((HostRect *)((unsigned char *)p + 0x10), PS(0x0c), PS(0x0e));
            } else if (code == 0xf3) {
                g_raster_clip_x0 = PS(4);
                g_raster_clip_y0 = PS(6) & 0xff;
                if (g_raster_clip_y0 >= 0xf0)
                    g_raster_clip_y0 -= 0xf0;
                g_raster_clip_x1 = PS(8) + g_raster_clip_x0;
                g_raster_clip_y1 = PS(0x0a) + g_raster_clip_y0;
                if (g_raster_clip_x0 < 0)
                    g_raster_clip_x0 = 0;
                if (g_raster_clip_x0 > 0x140)
                    g_raster_clip_x0 = 0x140;
                if (g_raster_clip_x1 < 0)
                    g_raster_clip_x1 = 0;
                if (g_raster_clip_x1 > 0x140)
                    g_raster_clip_x1 = 0x140;
                if (g_raster_clip_y0 < 0)
                    g_raster_clip_y0 = 0;
                if (g_raster_clip_y0 > 0xf0)
                    g_raster_clip_y0 = 0xf0;
                if (g_raster_clip_y1 < 0)
                    g_raster_clip_y1 = 0;
                if (g_raster_clip_y1 > 0xf0)
                    g_raster_clip_y1 = 0xf0;
            }
        }
    }
    if (!g_host_engine_call_flag_7a01fc) {
        host_070c0(0xff);
        graphics_native_07140();
        graphics_native_06620();
    }
    host_invoke_callback_zero();
}

/* @zero-storage begin: this object's zero storage in original address order. Explicit zero initializers keep the
 * definition order in VC5's .bss. */
unsigned long g_host_frame_prefix[23] = {0};                             /* 56e680 */
unsigned char g_host_vram[18 * 0x10000] = {0};                           /* 56e6e0 */
/* Placeholder of unknown meaning, not a recovered variable: no instruction and no data of HERCULES.EXE refers to these
 * bytes. Alignment does not explain them: the next cell is a dword at 68e6f4, which would follow at 68e6e0. Without them
 * every later cell lies 20 bytes too low. */
unsigned long g_unreferenced_68e6e0[5] = {0};                            /* 68e6e0, 20 bytes, see above */
unsigned long g_tpage_page = 0;                                          /* 68e6f4 */
long g_tpage_abr = 0;                                                    /* 68e6f8 */
long g_tpage_direct = 0;                                                 /* 68e6fc */
unsigned long g_host_sequence = 0;                                       /* 68e700 */
/* @zero-storage end */
