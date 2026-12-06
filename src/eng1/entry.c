/* ENG1 native entry at RVA 0x2c180. Ordinary-C behavioral reconstruction.
 * The return value is not part of the observed host contract. */
#include "../shared/engine_interface.h"

extern void __cdecl title_0c390(void *, unsigned long);
extern void __cdecl title_0ca00(void);
extern void __cdecl engine_dispatch(void);

/* Native initialized DWORD at RVA 0x5b648; ENG1-local ownership. */
unsigned long g_eng1_entry_first_use_5b648 = 1;
