/* Private ordinary-C model for ENG1 entry 0x32b10.
 * Address labels are observed cells, not original names, aggregates, TU or
 * native placement claims. The byte view is only the 0x1c span touched here. */
#include "../shared/engine_interface.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned long u32;

/* Native writes cover [0x70820, 0x7083c). No full owner/extent is known. */
extern u8 g_cold_start_state_bytes_70820[0x1c];

/* The first four target words at RVA 0x5df00, kept as values rather than an
 * address/placement alias into the separately represented profile rows. */
extern u16 g_stpanel1_upload_rectangle_words[4];

extern void *__cdecl title_0c450(void **output_slot, u32 bytes,
                                          u32 flags);
extern u32 __cdecl title_0c3f0(const char *prefix,
                                          const char *suffix,
                                          void *destination, u32 bytes);
extern void __cdecl title_0c890(void *rectangle,
                                           const void *texels);
extern void __cdecl title_0c6d0(u32 value);
extern void __cdecl title_0c330(void *allocation);
