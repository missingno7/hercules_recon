#ifndef HERCULES_PORT_TITLE_CONTEXT_H
#define HERCULES_PORT_TITLE_CONTEXT_H

#include <limits.h>

#if !defined(_M_IX86) && !defined(__i386__)
#error TITLE requires the Windows x86 live ABI.
#endif

typedef char hercules_title_byte_is_8_bits[CHAR_BIT == 8 ? 1 : -1];
typedef char hercules_title_word_is_16_bits[sizeof(short) == 2 ? 1 : -1];
typedef char hercules_title_dword_is_32_bits[
    sizeof(int) == 4 && sizeof(long) == 4 && sizeof(void *) == 4 ? 1 : -1];
typedef char hercules_title_char_is_signed[CHAR_MIN < 0 ? 1 : -1];

#endif
