/* Native-evidenced reconstruction for ENG1 RVA 0x3910 (same source shape as
 * TITLE 0x4f40). Descriptor streams are byte sets terminated by 0xff; every
 * byte is tested against the current row index. The shared row table,
 * cancellation, destruction, and cleanup providers keep their existing
 * owners. */
#include "../shared/resource_record.h"
#include "../shared/port_diagnostics.h"
#if HERC_PORT_DIAGNOSTICS
#include "initial_read_guards.h"
#endif

extern ActorResource g_actor_resources[81];
extern void __cdecl resource_cancel(int resource_id);
extern void __cdecl dispatch_local_034d0(void);

/* Two pointer-shaped cdecl arguments; the native caller ignores EAX. */
void __cdecl eng1_target_03910(const unsigned char *first_list,
                               const unsigned char *second_list)
{
    int i;
    unsigned char c;
    const unsigned char *p;

    for (i = 0; i < 81; i++) {
        if (g_actor_resources[i].residency_state != 0) {
            if (first_list != 0) {
                HERC_PORT_ONLY(eng1_guard_initial_read(first_list, 0, 1UL, 1UL,
                    "ENG1 0x3910 first BYTE-FF descriptor list"));
                c = *first_list;
                p = first_list + 1;
                while (c != 0xff) {
                    if (i == c)
                        goto next;
                    HERC_PORT_ONLY(eng1_guard_initial_read(first_list,
                        (unsigned long)(p - first_list), 1UL, 1UL,
                        "ENG1 0x3910 first BYTE-FF descriptor list"));
                    c = *p;
                    p++;
                }
            }
            if (second_list != 0) {
                HERC_PORT_ONLY(eng1_guard_initial_read(second_list, 0, 1UL, 1UL,
                    "ENG1 0x3910 second BYTE-FF descriptor list"));
                c = *second_list;
                p = second_list + 1;
                while (c != 0xff) {
                    if (i == c)
                        goto next;
                    HERC_PORT_ONLY(eng1_guard_initial_read(second_list,
                        (unsigned long)(p - second_list), 1UL, 1UL,
                        "ENG1 0x3910 second BYTE-FF descriptor list"));
                    c = *p;
                    p++;
                }
            }
            resource_cancel(i);
        }
    next:
        ;
    }
    dispatch_local_034d0();
}
