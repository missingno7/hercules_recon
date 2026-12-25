#include "hydra_effect_data.h"
#include "incomplete.h"
/*
 * Private behavioral source for six ENG1 startup/update callees.
 *
 * Address-backed names are local aliases, not historical source names.  The
 * PC calls and field accesses are described in
 * work/eng1_behavioral/level_loading/handoff.md.  No storage or callback
 * provider is defined here; unresolved externs remain explicit dependencies.
 */
#include "../shared/engine_dispatch_externs.h"
#include "../shared/resource_record.h"

extern EngineInterface g_engine_interface;
extern ActorResource g_actor_resources[81];

/* Existing providers in the ENG1 source graph. */
extern void *__cdecl title_0c450(void **, unsigned long,
                                          unsigned long);
extern void __cdecl title_0c330(void *);
extern void __cdecl title_0c6f0(void);
extern void __cdecl title_0c700(void);
extern void __cdecl resource_destroy(int);
extern int __cdecl title_04b70(int, int);

/* Resource/dispatch cells whose existing providers own their storage. */
extern unsigned char g_root_count_70ed2;
extern unsigned char g_header_byte_70ecd;
extern int g_29d94;
extern int g_29d90;
extern unsigned short g_configuration_word_713b6;
extern unsigned short g_configuration_word_713a0;
extern unsigned short g_configuration_word_713a8;
extern void *g_normal_actor_pool;
extern void *g_middle_actor_pool;
extern void *g_alternate_actor_pool;
extern u8 *g_dispatch_frame_current_71ec4;
extern u8 *g_dispatch_frame_base_71ec8;

/* Unprovided data cells observed by this family.  These are declarations only.
 * The comments bind each alias to its native ENG1 address for the integrator. */
extern void *g_resource_leaf_buffer_70c58;               /* 0x70c58, pointer cell */
extern unsigned long g_resource_scan_cursor_6ee74;       /* 0x6ee74 */
extern unsigned long g_resource_transition_ticks_6efb0;  /* 0x6efb0 */
extern unsigned long g_frame_owner_list_73490;           /* 0x73490 */
extern unsigned long g_frame_resource_list_734e4;        /* 0x734e4 */
extern unsigned long g_frame_actor_list_734f8;           /* 0x734f8 */
extern unsigned long g_frame_setup_gate_72868;           /* 0x72868 */
extern unsigned long g_frame_state_70c48;                /* 0x70c48 */
extern unsigned long g_frame_state_70c4c;                /* 0x70c4c */
extern unsigned short g_frame_setup_word_4d802;          /* 0x4d802 */
extern unsigned short g_frame_setup_word_4d806;          /* 0x4d806 */
extern void (__cdecl *g_frame_callbacks_4d6f8[])(void *); /* 0x4d6f8 */

/* Missing target callables, named only by their reviewed RVAs. */
extern int __cdecl eng1_target_02290(void);              /* 0x2290 */
extern void __cdecl eng1_target_02400(unsigned long);    /* 0x2400 */
extern void __cdecl eng1_target_02430(void);             /* 0x2430 */
extern void __cdecl eng1_target_03910(void *, void *);   /* 0x3910 */
extern void __cdecl eng1_target_039b0(void);             /* 0x39b0 */
extern void __cdecl eng1_target_033e0(void *, void *);   /* 0x33e0 */
extern unsigned short __cdecl title_03da0(
    const unsigned char *, unsigned long,
    unsigned long);                                       /* 0x4ca0 */
extern unsigned long __cdecl eng1_target_05370(
    void *, unsigned long, unsigned long);               /* 0x5370 */
extern void __cdecl eng1_target_31330(unsigned long);            /* 0x31330 */
extern void __cdecl eng1_target_027a0(void *);            /* 0x27a0 */
extern void __cdecl eng1_target_03cd0(void *);            /* 0x3cd0 */
extern int __cdecl eng1_target_320d0(void *);             /* 0x320d0 */
extern void __cdecl eng1_target_03bd0(void *);            /* 0x3bd0 */
extern unsigned long __cdecl title_0c310(int);    /* 0x2c290 */

/* Duplicate retained for proof; canonical provider: src/eng1/level_frame_01e50.c. */
void __cdecl dispatch_local_02180(void)
{
    ResourceCallbackContext *context;
    unsigned char flags;
    unsigned long ticks;

    context = g_engine_interface.context_004;
    if (context->unknown_000[4] == 0x80) {
        if (context->mode_09c != 0)
            return;
        eng1_target_02430();
        context = g_engine_interface.context_004;
    }

    if (context->transfer_status_0dc != 0) {
        eng1_target_02400(0x10UL);
        context = g_engine_interface.context_004;
        goto update_gate;
    }

    if (context->unknown_060 != 0) {
        if (context->unknown_000[5] == 0) {
            eng1_target_02400(8UL);
            context = g_engine_interface.context_004;
        }
        goto update_gate;
    }

    if (context->unknown_000[4] != 8) {
        flags = ((unsigned char *)context)[0x5c] & 9;
        ticks = g_resource_transition_ticks_6efb0;
        if (ticks == 0) {
            if (flags == 1)
                g_resource_transition_ticks_6efb0 = 1;
        } else if (flags == 9) {
            ++ticks;
            g_resource_transition_ticks_6efb0 = ticks;
            if ((long)ticks > 0x3cL) {
                if (context->unknown_000[6] == 3)
                    context->unknown_000[3] = 0x13;
                else
                    context->unknown_000[3] = 0x12;
                return;
            }
        } else if (flags == 1) {
            g_resource_transition_ticks_6efb0 = 1;
        } else {
            g_resource_transition_ticks_6efb0 = 0;
        }
    }

update_gate:
    if (context->unknown_000[4] != 0) {
        if (eng1_target_02290() == 0)
            return;
        context = g_engine_interface.context_004;
        if ((context->unknown_05e & 0x4008U) != 0) {
            eng1_target_02430();
            title_0c470();
            return;
        }
    }

    if ((context->unknown_05e & 8U) != 0 &&
        context->unknown_000[5] == 0 &&
        context->unknown_000[6] != 3)
        eng1_target_02400(0x40UL);
}

void __cdecl dispatch_local_02f30(void)
{
    unsigned char *buffer;
    signed char count;
    unsigned long bytes;
    long i;

    buffer = (unsigned char *)g_resource_leaf_buffer_70c58;
    if (buffer != 0)
        title_0c330(buffer);

    count = (signed char)g_root_count_70ed2;
    if (count != 0) {
        bytes = (unsigned long)((long)count * 2L);
        title_0c450(&g_resource_leaf_buffer_70c58,
                             bytes, 0UL);
        count = (signed char)g_root_count_70ed2;
    }

    i = 0;
    if (count <= 0)
        return;
    do {
        ((unsigned char *)g_resource_leaf_buffer_70c58)[i * 2] = 0;
        ((unsigned char *)g_resource_leaf_buffer_70c58)[i * 2 + 1] = 0;
        ++i;
        count = (signed char)g_root_count_70ed2;
    } while (i < (long)count);
}

void __cdecl dispatch_local_03270(void *descriptor_item,
                                 void *descriptor_child)
{
    int resource_index;
    unsigned short *reference;
    long *metadata;
    unsigned char *payload;
    unsigned char *callback_data;
    unsigned short *slot;
    long *callback_values;
    unsigned char payload_count;
    int reference_index;

    g_29d94 = 0;
    g_29d90 = 0;
    eng1_target_03910(descriptor_item, descriptor_child);
    title_0c310(0);
    eng1_target_039b0();
    eng1_target_033e0(descriptor_item, descriptor_child);

    if (g_header_byte_70ecd != 0)
        g_actor_resources[0].residency_state = 3;

    for (resource_index = 1; resource_index < 81; ++resource_index) {
        reference = (unsigned short *)g_actor_resources[resource_index].references;
        if (reference != 0 && g_actor_resources[resource_index].residency_state == 3) {
            for (reference_index = 0;
                 reference_index <= g_actor_resources[resource_index].entry_count;
                 ++reference_index) {
                reference[0] = 0;
                reference[1] = 0;
                reference += 2;
            }
            for (reference_index = 1;
                 reference_index <= g_actor_resources[resource_index].entry_count;
                 ++reference_index) {
                metadata = (long *)g_actor_resources[resource_index].references +
                    g_actor_resources[resource_index].entry_count + 2;
                if (metadata[reference_index] & 0x40) {
                    payload = (unsigned char *)metadata + (metadata[reference_index] >> 8);
                    payload_count = *payload++;
                    if (payload_count != 0) {
                        slot = (unsigned short *)g_actor_resources[resource_index].references +
                            reference_index * 2;
                        slot[0] = 0x40;
                        callback_data = payload + (signed char)*payload * 6 + 5;
                        callback_values = metadata + *(unsigned short *)metadata + 1;
                        ((long *)g_engine_interface.opaque_010[0])[0] = callback_values[0];
                        ((long *)g_engine_interface.opaque_010[0])[1] = callback_values[1];
                        slot[1] = title_03da0(callback_data + 2, payload_count, 0x40);
                    }
                }
            }
        }
    }

    title_0c6f0();
    title_041d0();
    title_0c6d0(0UL);
    title_0c700();
}

void __cdecl dispatch_local_03470(void)
{
    int attempts;

    if (g_engine_interface.context_004->mode_09c != 0 ||
        g_engine_interface.context_004->blocked_0df != 0)
        return;

    for (attempts = 1; attempts < 81; ++attempts) {
        ++g_resource_scan_cursor_6ee74;
        if ((long)g_resource_scan_cursor_6ee74 >= 81)
            g_resource_scan_cursor_6ee74 = 1;
        if (g_actor_resources[g_resource_scan_cursor_6ee74].residency_state == 1) {
            title_04b70((int)g_resource_scan_cursor_6ee74, 1);
            return;
        }
    }
}

void __cdecl dispatch_local_034d0(void)
{
    int resource_index;

    for (resource_index = 1; resource_index < 81; ++resource_index) {
        int old_state = g_actor_resources[resource_index].residency_state;
        if (old_state == 4)
            resource_destroy(resource_index);
        if (old_state == 7) {
            resource_destroy(resource_index);
            g_actor_resources[resource_index].residency_state = 6;
        }
    }
}

void __cdecl dispatch_local_03a50(void)
{
    unsigned long result;
    unsigned char *node;
    unsigned long flags;
    unsigned long callback_index;

    g_frame_state_70c48 = 0;
    g_frame_state_70c4c = 0;
    g_frame_setup_gate_72868 = 1;
    g_frame_resource_list_734e4 = 0xffffffffUL;
    g_frame_owner_list_73490 = 0xffffffffUL;
    g_frame_actor_list_734f8 = 0xffffffffUL;

    result = eng1_target_05370(g_alternate_actor_pool,
                               g_configuration_word_713b6, 0x94UL);
    result = eng1_target_05370(g_middle_actor_pool,
                               g_configuration_word_713a0, 0xecUL);
    result = eng1_target_05370(g_normal_actor_pool,
                               g_configuration_word_713a8, 0x134UL);

    g_frame_setup_word_4d802 = (g_dispatch_frame_current_71ec4 != g_dispatch_frame_base_71ec8) * 0x100;
    g_frame_setup_word_4d806 = 0xf0;

    g_29d94 = 0;
    g_29d90 = 0;
    eng1_target_31330(g_frame_owner_list_73490);

    node = (unsigned char *)(unsigned long)g_frame_actor_list_734f8;
    while ((unsigned long)node != 0xffffffffUL) {
        if (g_engine_interface.context_004->unknown_040 == 0)
            eng1_target_027a0(node);
        node = (unsigned char *)*(unsigned long *)(node + 0x68);
    }

    node = (unsigned char *)(unsigned long)g_frame_resource_list_734e4;
    while ((unsigned long)node != 0xffffffffUL) {
        flags = *(unsigned long *)(node + 0x54);
        if ((flags & 0x40000000UL) == 0x40000000UL) {
            *(unsigned short *)(node + 0x0c) =
                (unsigned short)((long)*(unsigned long *)node >> 16);
            *(unsigned short *)(node + 0x0e) =
                (unsigned short)((long)*(unsigned long *)(node + 4) >> 16);
            *(unsigned short *)(node + 0x10) = 4;
            eng1_target_03cd0(node);
        } else if ((flags & 0x20000000UL) != 0) {
            callback_index = node[0x23];
            g_frame_callbacks_4d6f8[callback_index](node);
        } else if (eng1_target_320d0(node) == -1) {
            node[0x1f] |= 8;
        } else {
            eng1_target_03bd0(node);
        }
        node = (unsigned char *)*(unsigned long *)(node + 0x68);
    }

    (void)result;
}
