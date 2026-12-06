/* Private ordinary-C model of ENG1:0x5ea0.
 * Names are semantic/address views; they do not claim original source or TU. */
#include "../shared/engine_interface.h"

extern int g_context_sequence_phase;
extern int g_context_sequence_index;
extern unsigned short *g_context_sequence_words;

extern void *__cdecl title_0c450(void **output_slot,
                                          unsigned long bytes,
                                          unsigned long flags);
extern unsigned long __cdecl title_0c3f0(const char *prefix,
                                                    const char *suffix,
                                                    void *destination,
                                                    unsigned long bytes);

/* The observed call passes this zero-filled byte as the file prefix. Its
 * containing object and full extent are not recovered. */
extern char g_cold_file_prefix_byte_6eef4;

static const char *const g_cold_sequence_paths[8] = {
    "M:\\DEMO\\DEMO.DAT",
    "M:\\DEMO\\DEMO1_1.DAT",
    "M:\\DEMO\\DEMO1_2.DAT",
    "M:\\DEMO\\DEMO1_3.DAT",
    "M:\\DEMO\\DEMO2_1.DAT",
    "M:\\DEMO\\DEMO3_1.DAT",
    "M:\\DEMO\\DEMO5_1.DAT",
    "M:\\DEMO\\DEMO5_2.DAT"
};

/* These are four DWORD masks copied into context +0x6c, not function pointers. */
static const unsigned long g_cold_context_masks[4] = {
    0x40008000UL, 0x10002000UL, 0x08000400UL, 0x02000100UL
};

#define CONTEXT_FLAGS(context) \
    (*(unsigned long *)(void *)((unsigned char *)(context) + 0x30))
