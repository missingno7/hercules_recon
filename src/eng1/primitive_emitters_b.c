/* Ordinary-C behavioral candidates for the ENG1 primitive helpers at
 * 2ED10, 2F120, and 2F340.  Storage and host callback bodies are provided by
 * the measured resource, mesh-storage, and host-wrapper units. */
#include "mesh_visit.h"

extern u8 *g_header_pointer_70d50;
extern long g_mesh_cached_column_6ffb8;
extern u32 g_mesh_colors_6f4e8[512];

extern void __cdecl title_0c760(const void *vector);
extern void __cdecl title_0c7b0(void);
extern void __cdecl title_0c810(void *projected_xy);
extern void __cdecl title_0c850(void *depth_word);

static long emit_b_add(long a, long b)
{ return (long)((u32)a + (u32)b); }

static long emit_b_sub(long a, long b)
{ return (long)((u32)a - (u32)b); }

static long emit_b_mul(long a, long b)
{ return (long)((u32)a * (u32)b); }

static long emit_b_s8(u32 value, int shift)
{
    long result;
    result = (long)((value >> shift) & 0xffUL);
    if (result & 0x80L) result -= 0x100L;
    return result;
}

static long emit_b_s16(u32 value, int shift)
{
    long result;
    result = (long)((value >> shift) & 0xffffUL);
    if (result & 0x8000L) result -= 0x10000L;
    return result;
}

static short emit_b_short(long value)
{ return (short)((u32)value & 0xffffUL); }

static long emit_b_mul_shift(long a, long b, int shift)
{ return emit_b_mul(a, b) >> shift; }

/* The non-winding 2ED10 path uses CDQ/AND/ADD/SAR to divide its two first
 * color products with truncation toward zero. */
static long emit_b_mul_shift_zero(long a, long b, int shift)
{
    long product;
    product = emit_b_mul(a, b);
    if (product < 0) product = emit_b_add(product, (1L << shift) - 1L);
    return product >> shift;
}

static long emit_b_color_index(u32 colors, long x, long y,
                               int winding, int zero_rounding)
{
    long c0, c1, c2, c3, top, bottom;
    long (*mul_shift)(long, long, int);

    c0 = (long)(colors & 0xffUL);
    c1 = (long)((colors >> 8) & 0xffUL);
    c2 = (long)((colors >> 16) & 0xffUL);
    c3 = (long)((colors >> 24) & 0xffUL);
    mul_shift = emit_b_mul_shift;
    if (zero_rounding) mul_shift = emit_b_mul_shift_zero;

    if (winding) {
        top = emit_b_add(c1, emit_b_mul_shift(x,
                            emit_b_sub(c0, c1), 6));
        bottom = emit_b_add(c3, emit_b_mul_shift(x,
                               emit_b_sub(c2, c3), 6));
    } else {
        top = emit_b_add(c0, mul_shift(x, emit_b_sub(c1, c0), 6));
        bottom = emit_b_add(c2, mul_shift(x, emit_b_sub(c3, c2), 6));
    }
    return emit_b_add(top, emit_b_mul_shift(
               emit_b_sub(bottom, top), 0x20L - y, 6)) >> 2;
}

static long emit_b_sine(short *sine, long angle)
{ return (long)sine[(u32)angle & 0xfffUL]; }

static void emit_b_project(const void *vector, void *projected)
{
    title_0c760(vector);
    title_0c7b0();
    title_0c810(projected);
}

/* ENG1:2ED10.  The fourth argument is the actual preparation selector from
 * the caller.  Its nonzero path adds visit-local row/column/layer origins. */

/* ENG1:2F120.  The native callback sequence projects each source point to
 * the shared staging vector, then sends the terminal depth through 2C7B0. */

/* ENG1:2F340.  Variant 1 and its alternate use opposite radial origins;
 * winding changes the angular orientation and color-corner interpolation. */
