#include "../src/eng1/resource_runtime_data.h"
#include <stdio.h>

typedef char pointer_is_32[(sizeof(void *) == 4) ? 1 : -1];
typedef char long_is_32[(sizeof(long) == 4) ? 1 : -1];

extern void __cdecl initialize_normal_actor_pool(void);
extern void __cdecl initialize_middle_actor_pool(void);
extern void __cdecl initialize_alternate_actor_pool(void);

void *g_title_frame_main_pool;
void *g_2df4c;
void *g_2dfa0;
unsigned short g_object_normal_capacity;
unsigned short g_actor_middle_capacity;
unsigned short g_pool_config_alternate_capacity;
unsigned short g_obj_action_group_count;
PendingActionGroup *g_sprite_action_groups[20];

static unsigned char normal_storage[4 * 0x134];
static unsigned char middle_storage[4 * 0xec];
static unsigned char alternate_storage[4 * 0x94];
static long group_counts[4];
static void *spy_addresses[16];
static unsigned long spy_tags[16];
static unsigned long spy_count;
static unsigned long fail_count;

static void record_spy(unsigned long tag, void *actor)
{
    if (spy_count >= 16) {
        ++fail_count;
        return;
    }
    spy_tags[spy_count] = tag;
    spy_addresses[spy_count] = actor;
    ++spy_count;
}

void __cdecl initialize_normal_actor(void *actor)
{
    record_spy(0x27520UL, actor);
    if (spy_count == 1) {
        g_title_frame_main_pool = normal_storage + 0x134;
        g_object_normal_capacity = 2;
    }
}

void __cdecl initialize_middle_actor(void *actor)
{
    record_spy(0x27a50UL, actor);
    if (spy_count == 3)
        g_2df4c = middle_storage + 0xec;
    if (spy_count == 4)
        g_actor_middle_capacity = 2;
}

void __cdecl initialize_alternate_actor(void *actor)
{
    record_spy(0x27fe0UL, actor);
    if (spy_count == 5)
        g_pool_config_alternate_capacity = 1;
}

static int expect_spy(unsigned long position, unsigned long tag,
                      const void *address)
{
    if (position >= spy_count || spy_tags[position] != tag ||
        spy_addresses[position] != address) {
        ++fail_count;
        return 0;
    }
    return 1;
}

int main(void)
{
    unsigned long before;
    unsigned long i;

    g_title_frame_main_pool = normal_storage;
    g_2df4c = middle_storage;
    g_2dfa0 = alternate_storage;

    /* No configured entries means no initializer and no table write. */
    g_object_normal_capacity = 0;
    g_actor_middle_capacity = 0;
    g_pool_config_alternate_capacity = 0;
    g_obj_action_group_count = 0;
    group_counts[0] = 0x13579bdfL;
    g_sprite_action_groups[0] = (PendingActionGroup *)&group_counts[0];
    before = spy_count;
    initialize_normal_actor_pool();
    initialize_middle_actor_pool();
    initialize_alternate_actor_pool();
    if (spy_count != before || group_counts[0] != 0x13579bdfL)
        ++fail_count;

    /* Each pool sweep sees a WORD-count change made by its initializer before
     * the next comparison, and reloads the same pool base plus its native
     * cumulative byte stride. */
    g_object_normal_capacity = 4;
    initialize_normal_actor_pool();
    if (spy_count != 2 ||
        !expect_spy(0, 0x27520UL, normal_storage) ||
        !expect_spy(1, 0x27520UL, normal_storage + 0x268))
        ++fail_count;

    g_actor_middle_capacity = 4;
    g_obj_action_group_count = 3;
    group_counts[0] = 0x12345678L;
    group_counts[1] = 0x23456789L;
    group_counts[2] = 0x3456789aL;
    g_sprite_action_groups[0] = (PendingActionGroup *)&group_counts[0];
    g_sprite_action_groups[1] = (PendingActionGroup *)&group_counts[1];
    g_sprite_action_groups[2] = (PendingActionGroup *)&group_counts[2];
    initialize_middle_actor_pool();
    if (spy_count != 4 ||
        !expect_spy(2, 0x27a50UL, middle_storage) ||
        !expect_spy(3, 0x27a50UL, middle_storage + 0x1d8) ||
        group_counts[0] != -1 || group_counts[1] != -1 ||
        group_counts[2] != -1)
        ++fail_count;

    g_pool_config_alternate_capacity = 4;
    initialize_alternate_actor_pool();
    if (spy_count != 5 ||
        !expect_spy(4, 0x27fe0UL, alternate_storage))
        ++fail_count;

    /* 0x279f0 writes through each table entry; it leaves the pointer cells
     * intact. The fixture's pointer prefix is the existing owner shape. */
    for (i = 0; i < 3; ++i) {
        if (g_sprite_action_groups[i] !=
            (PendingActionGroup *)&group_counts[i])
            ++fail_count;
    }

    if (fail_count != 0)
        return 1;
    printf("eng1_pool_startup_spy_cases=4 calls=%lu failures=0\n", spy_count);
    return 0;
}
