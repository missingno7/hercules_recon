/* Private ordinary-C reconstruction of ENG1.DLL RVA 0x3ca80.
 * Actor layout and touched offsets reuse the measured Actor view. The list at
 * actor+0x120 is runtime-produced by the separate 0x2b130 dependency; this
 * view does not claim an original declaration or a fixed allocation extent. */
#include <stdio.h>
#include "interpreters.h"
#include "actor_control_tables.h"
#include "actor_control_update.h"
#include "read_guard.h"
#include "incomplete.h"

typedef unsigned char call3ca80_u8;
typedef unsigned short call3ca80_u16;
typedef unsigned long call3ca80_u32;

typedef struct Eng1Call3ca80ActorListView Eng1Call3ca80ActorListView;
struct Eng1Call3ca80ActorListView {
    volatile long count;
    Actor *items[1];
};

typedef char call3ca80_pointer_is_32[(sizeof(void *) == 4) ? 1 : -1];
typedef char call3ca80_long_is_32[(sizeof(long) == 4) ? 1 : -1];
typedef char call3ca80_actor_is_0x134[(sizeof(Actor) == 0x134) ? 1 : -1];
typedef void (__cdecl *Eng1Call3ca80Target)(Actor *);
typedef char call3ca80_callback_pointer_is_32[
    sizeof(Eng1Call3ca80Target) == 4 ? 1 : -1];

/* Both routines are real native dependencies, not successful local stubs.
 * 0x2b130 owns and writes actor+0x120 before returning nonzero. */
extern int __cdecl eng1_native_code_target_002b130(Actor *actor);
extern void __cdecl eng1_native_code_target_0041000(
    Actor *actor, call3ca80_u32 category);

static volatile call3ca80_u8 *eng1_call_3ca80_actor_byte(
    Actor *actor, unsigned int byte_offset)
{
    return (volatile call3ca80_u8 *)actor + byte_offset;
}

static volatile call3ca80_u32 *eng1_call_3ca80_actor_dword(
    Actor *actor, unsigned int byte_offset)
{
    return (volatile call3ca80_u32 *)(void *)
        ((volatile call3ca80_u8 *)actor + byte_offset);
}

static call3ca80_u16 eng1_call_3ca80_classifier_word(
    call3ca80_u8 category)
{
    call3ca80_u32 requested_rva;
    char reason[160];
    volatile call3ca80_u16 *row;

    requested_rva = 0x6567aUL + (call3ca80_u32)category * 12UL;
    if (category >= 18U) {
        sprintf(reason,
                "3ca80 classifier row at RVA 0x6567a: class byte %u requests RVA 0x%08lx outside the measured 18-row 0x65678 owner",
                (unsigned int)category, requested_rva);
        eng1_incomplete_behavior(0x6567aUL, reason);
        return 0;
    }

    row = (volatile call3ca80_u16 *)(void *)
        &g_eng1_classifier_rows_65678[0][1];
    return row[(unsigned int)category * 6U];
}

static Eng1Call3ca80ActorListView *eng1_call_3ca80_actor_list(
    Actor *actor)
{
    Eng1Call3ca80ActorListView *list;

    list = *(Eng1Call3ca80ActorListView * volatile *)(void *)
        ((volatile call3ca80_u8 *)actor + 0x120U);
    if (list == 0) {
        eng1_incomplete_behavior(0x120UL,
            "3ca80 2b130 returned nonzero without an actor list at actor+0x120");
        return 0;
    }
    return list;
}

/* RVA 0x3ca80. The function-pointer record is called with one Actor*.
 * Fixed-point subtraction is performed through unsigned bits to preserve the
 * x86 low-DWORD wrap behavior without signed-overflow expressions in C. */
