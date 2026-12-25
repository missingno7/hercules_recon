/* HERCULES.EXE original object 0x2530..0x3140: RNC unpacker
 * One unit from host_rnc_02530.c and the storage files of its cells. The order of functions, initialized data and
 * zero storage is the original's; names are working names. */
/* RNC ProPack depacker. Methods 0 (stored), 1 (Huffman/LZ, LSB-first 16-bit bit stream) and 2 (LZ, MSB-first byte bit stream). */
#include <string.h>

typedef struct Slot { long a; unsigned short b; long c; unsigned short d; } Slot;

void reset_slots(Slot *slot, unsigned char count);
unsigned int reverse_low_bits(unsigned int value, unsigned char count);

extern unsigned char g_exe_ba0240;          /* method-2 bit byte */
extern unsigned char g_exe_ba0244;          /* bits left */
extern unsigned char *g_exe_ba0248;         /* packed input cursor */
extern unsigned char *g_exe_ba024c;         /* output cursor */
extern unsigned long g_rnc_bit_buffer;          /* method-1 bit buffer */
extern Slot g_rnc_raw_table[16];               /* raw-length table */
extern Slot g_rnc_pos_table[16];               /* distance table */
extern Slot g_rnc_len_table[16];               /* match-length table */
extern unsigned char *g_rnc_dest_end;         /* output end */

#define RNC_SWAP(v) ((((((((v) << 8) + (((v) >> 8) & 0xff)) << 8) + (((v) >> 16) & 0xff))) << 8) + ((v) >> 24))

static __inline unsigned short rnc_bits1(unsigned char count)
{
    unsigned short value = 0;
    unsigned long mask = 1;
    while (count--) {
        if (g_exe_ba0244 == 0) {
            g_rnc_bit_buffer = *(unsigned long *)g_exe_ba0248;
            g_exe_ba0248 += 2;
            g_exe_ba0244 = 16;
        }
        if (g_rnc_bit_buffer & 1)
            value |= mask;
        mask <<= 1;
        g_rnc_bit_buffer >>= 1;
        g_exe_ba0244--;
    }
    return value;
}

static __inline unsigned short rnc_bits2(unsigned char count)
{
    unsigned short value = 0;
    while (count--) {
        if (g_exe_ba0244 == 0) {
            g_exe_ba0240 = *g_exe_ba0248++;
            g_exe_ba0244 = 8;
        }
        value <<= 1;
        if (g_exe_ba0240 & 0x80)
            value++;
        g_exe_ba0240 <<= 1;
        g_exe_ba0244--;
    }
    return value;
}

short __cdecl host_025f0(unsigned char *packed, unsigned char *out);
short __cdecl host_027f0(unsigned char *packed, unsigned char *out);
void __cdecl host_02b50(unsigned char *packed, unsigned char *out);
void __cdecl host_02ba0(Slot *table, unsigned char count);
unsigned short __cdecl host_02cb0(Slot *table);
unsigned short __cdecl host_02dd0(void);
unsigned short __cdecl host_02ea0(void);
void __cdecl host_030a0(Slot *table, unsigned char count);

unsigned long __cdecl host_02530(unsigned char *packed, unsigned char *out)
{
    unsigned long length;
    if (strncmp((char *)packed, "RNC", 3) != 0)
        return 0;
    switch (packed[3]) {
    case 0:
        length = *(unsigned long *)(packed + 4);
        memcpy(out, packed + 0x12, RNC_SWAP(length));
        break;
    case 1:
        host_025f0(packed, out);
        break;
    case 2:
        host_027f0(packed, out);
        break;
    default:
        return 0;
    }
    length = *(unsigned long *)(packed + 4);
    return RNC_SWAP(length);
}

short __cdecl host_025f0(unsigned char *packed, unsigned char *out)
{
    unsigned short count, length;
    unsigned char *source;
    unsigned char *next;
    host_02b50(packed, out);
    rnc_bits1(2);
    while (g_exe_ba024c < g_rnc_dest_end) {
        host_02ba0(g_rnc_raw_table, 16);
        host_02ba0(g_rnc_pos_table, 16);
        host_02ba0(g_rnc_len_table, 16);
        count = rnc_bits1(16);
        for (;;) {
            length = host_02cb0(g_rnc_raw_table);
            while (length--)
                *g_exe_ba024c++ = *g_exe_ba0248++;
            next = g_exe_ba0248;
            g_rnc_bit_buffer = (((((next[2] << 8) + next[1]) << 8) + next[0]) << g_exe_ba0244)
                + (((1 << g_exe_ba0244) - 1) & g_rnc_bit_buffer);
            if (--count == 0)
                break;
            source = g_exe_ba024c - host_02cb0(g_rnc_pos_table) - 1;
            length = host_02cb0(g_rnc_len_table) + 2;
            while (length--)
                *g_exe_ba024c++ = *source++;
        }
    }
    return 0;
}

short __cdecl host_027f0(unsigned char *packed, unsigned char *out)
{
    unsigned short length, offset;
    unsigned char *source;
    host_02b50(packed, out);
    rnc_bits2(2);
    while (g_exe_ba024c < g_rnc_dest_end) {
        for (;;) {
            if (rnc_bits2(1) == 0) {
                *g_exe_ba024c++ = *g_exe_ba0248++;
                continue;
            }
            if (rnc_bits2(1)) {
                if (rnc_bits2(1) == 0) {
                    length = 2;
                    offset = *g_exe_ba0248++ + 1;
                } else {
                    if (rnc_bits2(1) == 0) {
                        length = 3;
                    } else {
                        length = *g_exe_ba0248++ + 8;
                        if (length == 8) {
                            rnc_bits2(1);
                            break;
                        }
                    }
                    offset = host_02ea0();
                }
                source = g_exe_ba024c - offset;
                while (length--)
                    *g_exe_ba024c++ = *source++;
            } else {
                length = host_02dd0();
                if (length == 9) {
                    length = (rnc_bits2(4) << 2) + 12;
                    while (length--)
                        *g_exe_ba024c++ = *g_exe_ba0248++;
                } else {
                    source = g_exe_ba024c - host_02ea0();
                    while (length--)
                        *g_exe_ba024c++ = *source++;
                }
            }
        }
    }
    return 0;
}

void __cdecl host_02b50(unsigned char *packed, unsigned char *out)
{
    g_exe_ba0248 = packed + 0x12;
    g_exe_ba024c = out;
    g_rnc_dest_end = out + RNC_SWAP(*(unsigned long *)(packed + 4));
    g_exe_ba0244 = 0;
}

void __cdecl host_02ba0(Slot *table, unsigned char count)
{
    unsigned char i;
    reset_slots(table, count);
    count = (unsigned char)rnc_bits1(5);
    if (count) {
        if (count > 16)
            count = 16;
        for (i = 0; i < count; i++)
            table[i].d = rnc_bits1(4);
        host_030a0(table, count);
    }
}

unsigned short __cdecl host_02cb0(Slot *table)
{
    unsigned char index = 0;
    Slot *entry = table;
    while (!(entry->d && (g_rnc_bit_buffer & ((1 << entry->d) - 1)) == (unsigned long)entry->c)) {
        entry++;
        index++;
    }
    rnc_bits1((unsigned char)entry->d);
    if (index < 2)
        return index;
    return (1 << (index - 1)) | rnc_bits1((unsigned char)(index - 1));
}

unsigned short __cdecl host_02dd0(void)
{
    unsigned short value = rnc_bits2(1) + 4;
    if (rnc_bits2(1) == 0)
        return value;
    return (value << 1) + rnc_bits2(1) - 2;
}

unsigned short __cdecl host_02ea0(void)
{
    unsigned short offset = 0;
    if (rnc_bits2(1)) {
        offset = rnc_bits2(1);
        if (rnc_bits2(1)) {
            offset = ((offset << 1) + rnc_bits2(1)) | 4;
            if (rnc_bits2(1) == 0)
                offset = (offset << 1) + rnc_bits2(1);
        } else if (offset == 0) {
            offset = rnc_bits2(1) + 2;
        }
    }
    return (offset << 8) + *g_exe_ba0248++ + 1;
}

void reset_slots(Slot *slot, unsigned char count)
{
    while (count--) {
        slot->a = 0; slot->b = 0xffff; slot->c = 0; slot->d = 0;
        slot++;
    }
}

void __cdecl host_030a0(Slot *table, unsigned char count)
{
    unsigned short bits = 1, i;
    unsigned long code = 0;
    unsigned long step = 0x80000000UL;
    while (bits <= 16) {
        for (i = 0; i < count; i++) {
            if (table[i].d == bits) {
                table[i].c = reverse_low_bits(code / step, (unsigned char)bits);
                code += step;
            }
        }
        bits++;
        step >>= 1;
    }
}

unsigned int reverse_low_bits(unsigned int value, unsigned char count)
{
    unsigned int result = 0;
    while (count--) {
        result <<= 1;
        if (value & 1) result |= 1;
        value >>= 1;
    }
    return result;
}
/* @data begin: initialized variables of this object. */
/* Placeholder of unknown meaning, not a recovered variable: no instruction and no data of HERCULES.EXE refers to these 48
 * bytes at RVA 35fb0. Alignment does not explain them, because they are not zero. They look like code and bit-length tables
 * of RNC method 2, and they stand between the decoder's step table and the text "RNC"; which unit held them is not proved. */
unsigned char g_unreferenced_35fb0[48] = {
    0x00, 0x0e, 0x08, 0x0a, 0x12, 0x13, 0x16, 0x00, 0x00, 0x04, 0x04, 0x04, 0x05, 0x05, 0x05, 0x00,
    0x00, 0x06, 0x08, 0x09, 0x15, 0x17, 0x1d, 0x1f, 0x28, 0x29, 0x2c, 0x2d, 0x38, 0x39, 0x3c, 0x3d,
    0x01, 0x03, 0x04, 0x04, 0x05, 0x05, 0x05, 0x05, 0x06, 0x06, 0x06, 0x06, 0x06, 0x06, 0x06, 0x06
};
/* @data end */
/* @zero-storage begin: this object's zero storage in original address order. All of it is C
 * communal storage (tentative definitions), which LINK places after every .bss. Names are provisional. */
unsigned long g_rnc_bit_buffer;                                          /* 7a2a64 */
Slot g_rnc_raw_table[16];                                                /* 7a2a80 */
Slot g_rnc_pos_table[16];                                                /* 7a2b80 */
Slot g_rnc_len_table[16];                                                /* 7a2c80 */
unsigned char *g_rnc_dest_end;                                           /* 7a2d80 */
/* @zero-storage end */
