/* ENG1.DLL RVA0x27d40: source child creation/link wrapper.
 * Existing factory, allocator, initializer and detach providers are reused. */
#include "action_spawn_27d40.h"

typedef unsigned char eng1_u8;
typedef unsigned short eng1_u16;
typedef unsigned long eng1_u32;
typedef struct ActorDetachView ActorDetachView;

extern void __cdecl detach_child(ActorDetachView *actor);
extern Actor *__cdecl spawn_kind(long x, long y, long z, eng1_u16 kind);
