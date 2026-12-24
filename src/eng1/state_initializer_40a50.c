/* Ordinary-C reconstruction of ENG1.DLL RVA 0x40a50. */
#include "interpreters.h"

typedef unsigned char Eng1A50Byte;
typedef unsigned short Eng1A50Word;
typedef unsigned long Eng1A50Dword;

typedef char eng1_a50_pointer_is_32[(sizeof(void *) == 4) ? 1 : -1];
typedef char eng1_a50_dword_is_32[(sizeof(Eng1A50Dword) == 4) ? 1 : -1];
typedef char eng1_a50_word_is_16[(sizeof(Eng1A50Word) == 2) ? 1 : -1];

void __cdecl eng1_native_code_target_040a50(Actor *actor)
{
    Eng1A50Word step = 0x100;
    unsigned int control;
    unsigned long magnitude;

    *(Eng1A50Dword *)((Eng1A50Byte *)actor + 0x54) |= 0x10004000UL;
    control = *(Eng1A50Word *)((Eng1A50Byte *)actor + 0x2a);
    magnitude = control & 0x1f;
    if (control & 0x800)
        step = 0x300;
    if (control & 0x100) {
        *(Eng1A50Word *)((Eng1A50Byte *)actor + 0x74) = step;
        *(Eng1A50Dword *)((Eng1A50Byte *)actor + 0xd8) = magnitude;
    }
    if (control & 0x200)
        *(Eng1A50Dword *)((Eng1A50Byte *)actor + 0xdc) = magnitude;
    if (control & 0x400) {
        *(Eng1A50Word *)((Eng1A50Byte *)actor + 0x70) = step;
        *(Eng1A50Dword *)((Eng1A50Byte *)actor + 0xdc) = magnitude;
    }
}
