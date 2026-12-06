/* Private ordinary-C reconstruction of ENG1.DLL RVA 0x3e220. */
#include "interpreters.h"
#include "read_guard.h"
typedef char attachment_callback_word_is_two[(sizeof(unsigned short)==2)?1:-1];
typedef char attachment_callback_dword_is_four[(sizeof(unsigned long)==4)?1:-1];

extern void *__cdecl attach_actor(void *actor, int kind);
