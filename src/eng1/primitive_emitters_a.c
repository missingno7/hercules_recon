/* PC ENG1 primitive-to-host-vector emitters, private behavioral candidates.
 * The native caller ABI is (packed stream, measured visit prefix, count).
 * This file owns no storage and supplies no host callback replacements. */
#include "mesh_visit.h"

extern void __cdecl title_0c760(const void *vector);
extern void __cdecl title_0c7b0(void);
extern void __cdecl title_0c810(void *projected_xy);

static long emit_add32(long a, long b)
{ return (long)((u32)a + (u32)b); }

static long emit_sub32(long a, long b)
{ return (long)((u32)a - (u32)b); }

static long emit_shl32(long a, int n)
{ return (long)((u32)a << n); }

static long emit_byte_signed(u32 value, int shift)
{
    long result;
    result = (long)((value >> shift) & 0xffUL);
    if (result & 0x80L) result -= 0x100L;
    return result;
}

static long emit_word_signed(u32 value, int shift)
{
    long result;
    result = (long)((value >> shift) & 0xffffUL);
    if (result & 0x8000L) result -= 0x10000L;
    return result;
}

static short emit_short(long value)
{ return (short)((u32)value & 0xffffUL); }

static long emit_sine(short *table, long angle)
{ return (long)table[(u32)angle & 0xfffUL]; }

/* ENG1:2e600. Coordinates are signed X byte, signed Y word, signed Z byte.
 * The native routine prefetches the next stream DWORD before the XY callback;
 * this ordering is observable when a host callback aliases or edits the stream. */

/* ENG1:2e6c0. Add the caller-supplied local origin, with the native alternate
 * winding mapping X to 64-X. The output scratch records advance by eight. */

/* ENG1:2ea50. Rotate the packed X/Z vertex around the sine-table Y axis using
 * visit-relative fixed-point origins. All angle and Z terms pass through the
 * native signed-WORD truncation before the 12-bit table index/multiply. */
