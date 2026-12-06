/* Private ordinary-C reconstruction of ENG1.DLL RVA 0xefa0. */
#include "interpreters.h"

typedef unsigned char Eng1Efa0Byte;
typedef unsigned short Eng1Efa0Word;
typedef unsigned long Eng1Efa0Dword;

typedef char eng1_efa0_pointer_is_32[(sizeof(void *) == 4) ? 1 : -1];
typedef char eng1_efa0_dword_is_32[(sizeof(Eng1Efa0Dword) == 4) ? 1 : -1];

extern void __cdecl reset_frame_state(Actor *actor);
