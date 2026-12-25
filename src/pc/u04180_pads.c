/* HERCULES.EXE original object 0x4180..0x4450: input packets and small shims
 * One unit from host_setup.c, host_psx_shim_041a0.c, host_callback_42e0.c, host_frame_adapters.c, pool_reverse_copy.c
 * and the storage files of its cells. The order of functions, initialized data and zero storage is the original's;
 * names are working names. */
#include <string.h>
#include "host_setup_storage.h"

extern int __cdecl identity_value(int);
/* Callsite-only, non-prototype views: accepted leaf definitions unchanged. */
extern int __cdecl host_zero_callback();
extern void __cdecl empty_host_callback();
extern int __cdecl host_return_one(void);
extern unsigned char pad_buffer0[];
extern unsigned char pad_buffer1[];
/* Native4180 supplies four arguments; existing packet owner consumes only the
 * first. Original common source prototype and buffer capacities are open. */
extern unsigned long __cdecl host_register_input_packet_bd30();
extern int __cdecl virtual_file_close(int);

void __cdecl host_input_packets_initialize_4180(void)
{
    (void)host_register_input_packet_bd30(pad_buffer1,
        0x22UL, pad_buffer0, 0x22UL);
}
/* PSX shims: pad read, display-buffer put, bounded random and its generator. */
#include <windows.h>
#include "../shared/engine_interface.h"

extern EngineInterface g_host_engine_interface;
extern int __cdecl host_frame_header_copy(const unsigned long *source);

/* PSX double-buffer view: DRAWENV (0x5c) + DISPENV (0x14) + order-table words. */
typedef struct HostDisplayBuffer {
    unsigned char draw_000[0x16];
    unsigned char dtd_016;
    unsigned char dfe_017;
    unsigned char isbg_018;
    unsigned char draw_019[0x5c - 0x19];
    unsigned char disp_05c[0x14];
    unsigned long order_table_070[3];
} HostDisplayBuffer;

#define CTX (g_host_engine_interface.context_004)
#define CTX_BYTES ((unsigned char *)g_host_engine_interface.context_004)
#define CTX_WORD(off) (*(unsigned short *)(CTX_BYTES + (off)))

/* Pad words of the context. Both are read again at every use, as in TITLE
 * (ScreenContext), ENG1 and ENG3; volatile per the owner ruling for +0x5c/+0x5e. */
typedef struct HostPadWords {
    unsigned char unknown_000[0x5c];
    volatile unsigned short held_05c;
    volatile unsigned short pressed_05e;
} HostPadWords;
#define PAD ((HostPadWords *)g_host_engine_interface.context_004)

unsigned long __cdecl host_04280(void);

void __cdecl host_041a0(void)
{
    unsigned int pad;
    unsigned int previous;

    pad = (unsigned short)~*(unsigned short *)(pad_buffer1 + 2);
    CTX->unknown_060 = 0;
    if (pad_buffer1[0] == 0xff)
        CTX->unknown_060 |= 1;
    else if ((pad_buffer1[1] & 0xf0) != 0x40)
        CTX->unknown_060 |= 2;
    if (CTX->unknown_060 != 0)
        pad = 0;
    previous = PAD->held_05c;
    PAD->held_05c = (unsigned short)pad;
    PAD->pressed_05e = (previous ^ PAD->held_05c) & PAD->held_05c;
    CTX_WORD(0x64) = 0;
    CTX->unknown_062 = 0;
    CTX_WORD(0x66) = 0;
}

void __cdecl host_04240(HostDisplayBuffer *buffer)
{
    host_frame_header_copy((const unsigned long *)buffer->draw_000);
    host_zero_callback(buffer->disp_05c);
}

unsigned long __cdecl host_04260(unsigned long range)
{
    if (range == 0)
        return 0;
    return host_04280() % range;
}

unsigned long __cdecl host_04280(void)
{
    CTX->unknown_048 += CTX->unknown_04c;
    if (CTX->unknown_048 > 0xffff) {
        CTX->unknown_048 &= 0xffff;
        CTX->unknown_04c = (CTX->unknown_048 + CTX->unknown_04c + 1) & 0xffff;
    } else {
        CTX->unknown_04c = (CTX->unknown_04c + CTX->unknown_048) & 0xffff;
    }
    return CTX->unknown_04c;
}
extern unsigned long __cdecl host_sequence_next(int ignored);

void __cdecl host_callback_42e0(unsigned long value)
{
    host_sequence_next(0);
    empty_host_callback(value);
}
extern unsigned long g_host_frame_prefix[];

void __cdecl host_pair_frame_initialize(void *first, void *second)
{
    unsigned char *first_bytes = (unsigned char *)first;
    unsigned char *second_bytes = (unsigned char *)second;

    host_zero_callback(first, 0, 0, 320, 240);
    host_zero_callback(second, 0, 256, 320, 240);
    host_zero_callback(first_bytes + 0x5c, 0, 256, 320, 240);
    host_zero_callback(second_bytes + 0x5c, 0, 0, 320, 240);

    *(unsigned short *)(second_bytes + 0x64) = 0;
    *(unsigned short *)(first_bytes + 0x64) = 0;
    *(unsigned short *)(second_bytes + 0x66) = 0;
    *(unsigned short *)(first_bytes + 0x66) = 0;
    *(unsigned short *)(second_bytes + 0x6a) = 240;
    *(unsigned short *)(first_bytes + 0x6a) = 240;
    *(unsigned short *)(second_bytes + 0x68) = 0;
    *(unsigned short *)(first_bytes + 0x68) = 0;
}
/* The count parameter becomes a signed rounded DWORD count in its original
 * caller home. Source and destination are the live backward cursors; all eight
 * source words are read before any destination store, including overlap cases.
 * The existing void-pointer API is retained. Original declarations are unproved.
 * Receipt: evidence/m3_reverse_copy_frame_2026_12_01.json. */
typedef unsigned long U32;
typedef signed long S32;
typedef char dword_is_32_bits[(sizeof(U32) == 4) ? 1 : -1];
typedef char long_is_32_bits[(sizeof(S32) == 4) ? 1 : -1];

void __cdecl reverse_dword_copy(void *destination,
                                const void *source,
                                U32 byte_count)
{
    S32 group_count;
    byte_count = (U32)((S32)(byte_count + 3UL) >> 2);
    source = (const U32 *)source + (S32)byte_count;
    destination = (U32 *)destination + (S32)byte_count;

    if (((S32)byte_count) > 7) {
        group_count = (unsigned int)((S32)byte_count) >> 3;
        do {
            U32 value0;
            U32 value1;
            U32 value2;
            U32 value3;
            U32 value4;
            U32 value5;
            U32 value6;
            U32 value7;

            destination = (U32 *)destination - 8;
            source = (const U32 *)source - 8;
            value0 = ((const U32 *)source)[0];
            value1 = ((const U32 *)source)[1];
            value2 = ((const U32 *)source)[2];
            value3 = ((const U32 *)source)[3];
            value4 = ((const U32 *)source)[4];
            value5 = ((const U32 *)source)[5];
            value6 = ((const U32 *)source)[6];
            value7 = ((const U32 *)source)[7];
            ((U32 *)destination)[0] = value0;
            ((U32 *)destination)[1] = value1;
            ((U32 *)destination)[2] = value2;
            ((U32 *)destination)[3] = value3;
            ((U32 *)destination)[4] = value4;
            ((U32 *)destination)[5] = value5;
            ((U32 *)destination)[6] = value6;
            ((U32 *)destination)[7] = value7;
            byte_count -= 8;
        } while (--group_count != 0);
    }

    while (((S32)byte_count) > 0) {
        destination = (U32 *)destination - 1;
        source = (const U32 *)source - 1;
        *(U32 *)destination = *(const U32 *)source;
        --byte_count;
    }
}
/* @zero-storage begin: this object's zero storage in original address order. All of it is C
 * communal storage (tentative definitions), which LINK places after every .bss. Names are provisional. */
unsigned char pad_buffer0[64];                                           /* 7a2a00 */
unsigned char pad_buffer1[36];                                           /* 7a2a40 */
/* @zero-storage end */
