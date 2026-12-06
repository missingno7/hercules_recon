/* Ordinary-C behavioral reconstruction of ENG1 RVA 0x2b130.
 * The actor list at +0x118 and the acquired count-prefixed group at +0x120
 * are pointer views only; their dynamic capacities are not established here. */
#include "interpreters.h"
#include "secondary_records.h"

/* PendingActionGroup is the existing resource_runtime_data.h shared view. */
typedef PendingActionGroup Eng1PendingActionGroup;

typedef void (__cdecl *Eng1ActionCallback)(void *actor);

extern Eng1PendingActionGroup *__cdecl acquire_pending_action_group(void);
extern void __cdecl release_pending_action(Eng1PendingActionGroup *group);
extern void *__cdecl spawn_normal(long x, long y, long z,
                                  unsigned short kind);
extern void *__cdecl spawn_middle_277e0(long x, long y, long z,
                                         unsigned short kind);
extern void *__cdecl spawn_kind(long x, long y, long z,
                                unsigned short kind);
extern void eng1_guard_worklist_table_read(const void *base,
                                           unsigned long index,
                                           unsigned long stride,
                                           unsigned long width,
                                           const char *site);
extern unsigned short g_configuration_word_71394;
extern unsigned long g_configuration_dword_71370;
extern unsigned long g_configuration_dword_7137c;
extern unsigned long g_configuration_dword_7139c;

static volatile Eng1SpawnRecord *load_spawn_records(void *actor)
{
    unsigned long address = *(volatile unsigned long *)
        (void *)((unsigned char *)actor + 0x118);
    return (volatile Eng1SpawnRecord *)(void *)address;
}

static unsigned long coordinate_with_record_word(long coordinate,
                                                  short record_word)
{
    return (unsigned long)coordinate +
           ((unsigned long)(long)record_word << 16);
}

static long read_group_count(Eng1PendingActionGroup *group)
{
    return *(volatile long *)(void *)&group->count;
}

static void write_group_count(Eng1PendingActionGroup *group, long count)
{
    *(volatile long *)(void *)&group->count = count;
}

static void call_record_action(unsigned long table_cell,
                               unsigned short kind,
                               unsigned long stride,
                               const char *site,
                               void *child)
{
    unsigned char *table = (unsigned char *)(void *)table_cell;
    unsigned long index = (unsigned long)(kind & 0x01ffU);
    Eng1ActionCallback callback;

    eng1_guard_worklist_table_read(table, index, stride, 4UL, site);
    callback = *(Eng1ActionCallback *)(void *)(table + index * stride);
    callback(child);
}
