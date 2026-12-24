/* Measured VC5 compiler steering: one period CRT header preserves every equal
 * peer and selects native operand order in 20030; original includes unknown. */
#include <string.h>
/* Native1fdf0 reads a signed level byte and tail-dispatches four cases.
 * Jump table1fe1c..1fe40 is native instruction-section data, not a second
 * function or an initialized source data owner. */
#include "../shared/engine_interface.h"
extern void __cdecl eng1_empty_c720(void);
extern void __cdecl eng1_337b0(void);
extern void __cdecl eng1_native_code_target_01abf0(void);
extern void __cdecl eng1_3c130(void);
void __cdecl eng1_call_1fdf0(void)
{
    switch ((signed char)g_engine_interface.context_004->unknown_000[0]) {
    case 1: eng1_empty_c720();return;
    case 5: eng1_337b0();return;
    case 6: eng1_native_code_target_01abf0();return;
    case 9: eng1_3c130();return;
    default:return;
    }
}


extern void __cdecl eng1_25190(void *actor);
extern void __cdecl eng1_3fc60(void *actor);

void __cdecl eng1_20000(void *actor)
{
    switch ((signed char)g_engine_interface.context_004->unknown_000[0]) {
    case 1:
        eng1_3fc60(actor);
        break;
    case 5:
        eng1_25190(actor);
        break;
    }
}

/* ENG1 1fe40..200df: the native entries lie between the level setup
 * dispatchers in this unit and actor_handlers_mid's bounds helpers.
 * This is a field view, not an assertion of an original C declaration. */
#include "actor_bounds_2a880.h"
typedef struct SetupParticle {
    long x, y, z;
    unsigned char unknown_00c[0x30 - 0x0c];
    short ticks, phase;
    unsigned short frame, subframe, profile, scale;
    unsigned char unknown_03c[0x50 - 0x3c];
    unsigned long flags, render_flags;
    unsigned char unknown_058[0x64 - 0x58];
    long drift;
    unsigned char unknown_068[0x70 - 0x68];
    short angle_x, angle_y, angle_z;
} SetupParticle;
extern long __cdecl grid_scan_20b50(long, long, long, int);
extern unsigned int __cdecl random_limit(int);
extern void __cdecl release_actor(SetupParticle *);
extern int __cdecl eng1_native_code_target_002aa30(SetupParticle *, int, int);

int __cdecl eng1_1fe40(SetupParticle *p)
{
    long sample = grid_scan_20b50(p->x >> 16, p->y >> 16,
                                 p->z >> 16, p->profile);
    if (sample != 0x7fff7fffL) {
        if ((short)sample == 0)
            return 1;
        if ((short)(sample >> 16) <= 28) {
            p->y = (long)((unsigned long)p->y -
                          ((unsigned long)sample & 0xffff0000UL));
            return 1;
        }
    }
    return 0;
}

void __cdecl eng1_1fea0(SetupParticle *p)
{
    p->render_flags = 0x90000000UL;
    p->flags |= 0x20000UL;
    p->x += (long)((random_limit(32) - 16U) << 16);
    p->y += (long)((random_limit(32) - 16U) << 16);
    p->phase = (short)(random_limit(20) - 10U);
    p->ticks = (short)-random_limit(10);
    p->drift = (long)(random_limit(20) - 10U);
    p->angle_x = (short)random_limit(200);
    p->angle_y = (short)random_limit(200);
    p->angle_z = (short)random_limit(200);
}

void __cdecl eng1_1ff50(SetupParticle *p)
{
    p->x += (long)((unsigned long)(long)p->phase << 15);
    p->y += (long)((unsigned long)(long)p->ticks << 15);
    p->z += (long)((unsigned long)p->drift << 15);
    ++p->ticks;
    p->angle_x += p->ticks;
    p->angle_y += p->ticks * 4;
    p->angle_z += p->ticks * 6;
    if (eng1_1fe40(p)) {
        p->ticks = (short)-(p->ticks >> 1);
        if (p->ticks > -2) {
            release_actor(p);
            return;
        }
        p->phase >>= 1;
        p->drift >>= 1;
        p->scale >>= 1;
    }
    /* The native code can release twice: the helper call precedes the live
     * y reload and the independent final plane test. */
    if (eng1_native_code_target_002aa30(p, 64, 64))
        release_actor(p);
    if (p->y > 0x3000000L)
        release_actor(p);
}

int __cdecl eng1_20030(Query2a170Bounds *area, void *actor)
{
    Query2a170Bounds bounds;
    int delta, separated;
    if (actor_bounds_2a880(actor, &bounds, 0)) {
        delta = area->mn[0] - bounds.mn[0];
        if (delta > 2048) {
            area->mn[0] -= 4096;
            area->mx[0] -= 4096;
        }
        if (delta < -2048) {
            bounds.mn[0] -= 4096;
            bounds.mx[0] -= 4096;
        }
        separated = bounds.mx[1] < area->mn[1];
        separated |= area->mx[1] < bounds.mn[1];
        separated |= bounds.mx[0] < area->mn[0];
        separated |= area->mx[0] < bounds.mn[0];
        return !separated;
    }
    return 0;
}
