#include <stdio.h>
#include <string.h>
#include "actor_pool_view.h"

ActorNormal *g_title_frame_main_pool;
ActorCore *g_2dfa0;
ActorMiddle *g_2df4c;
unsigned short g_sprite_next_high_normal, g_object_normal_capacity, g_object_normal_split;
unsigned short g_actor_normal_low_cursor, g_low_normal_start;
unsigned short g_pool_high_alt_cursor, g_pool_config_alternate_capacity, g_title_object_alternate_high_start;
unsigned short g_pool_alternate_low_cursor, g_title_alternate_low_start;
unsigned short g_actor_high_middle_cursor, g_actor_middle_capacity;
unsigned short g_pool_middle_high_base, g_title_actor_middle_low_cursor;
unsigned short g_middle_low_base;

static unsigned int normal_calls, middle_calls, alternate_calls, clear_calls;
static int normal_result[8], middle_result[8], alternate_result[8];
static void *normal_seen[8], *middle_seen[8], *alternate_seen[8], *clear_seen[24];

int remove_actor(void *actor)
{
    unsigned int n = normal_calls++;
    normal_seen[n] = actor;
    return normal_result[n];
}
int remove_actor_variant(void *actor)
{
    unsigned int n = middle_calls++;
    middle_seen[n] = actor;
    return middle_result[n];
}
int release_actor(void *actor)
{
    unsigned int n = alternate_calls++;
    alternate_seen[n] = actor;
    return alternate_result[n];
}
void clear_actor(void *actor)
{
    clear_seen[clear_calls++] = actor;
    ((unsigned char *)actor)[0] = 0xc1;
}

static unsigned long checks;
#define CHECK(x) do { ++checks; if (!(x)) return __LINE__; } while (0)

int main(void)
{
    ActorMiddle middle[6];
    ActorNormal normal[3];
    ActorCore alternate[3];
    unsigned int i;

    memset(middle, 0, sizeof(middle));
    g_2df4c = middle;
    middle[3].base.kind = 1;
    middle[4].base.kind = 1;
    g_actor_high_middle_cursor = 3;
    g_actor_middle_capacity = 5;
    g_pool_middle_high_base = 0;
    CHECK(allocate_middle_actor(0x8000) == &middle[0]);
    CHECK(g_actor_high_middle_cursor == 0);
    CHECK(middle[0].base.kind == 0);
    CHECK(allocate_middle_actor(0x8000) == &middle[0]);
    CHECK(g_actor_high_middle_cursor == 0);

    memset(middle, 0, sizeof(middle));
    middle[2].base.kind = 1;
    middle[3].base.kind = 1;
    g_title_actor_middle_low_cursor = 2;
    g_pool_middle_high_base = 4;
    g_middle_low_base = 1;
    CHECK(allocate_middle_actor(1) == &middle[1]);
    CHECK(g_title_actor_middle_low_cursor == 1);

    memset(middle, 0, sizeof(middle));
    for (i = 0; i < 5; ++i) middle[i].base.kind = 1;
    g_actor_high_middle_cursor = 1;
    g_actor_middle_capacity = 5;
    g_pool_middle_high_base = 0;
    CHECK(allocate_middle_actor(0x8000) == 0);
    CHECK(g_actor_high_middle_cursor == 1);

    memset(normal, 0x66, sizeof(normal));
    g_title_frame_main_pool = normal;
    g_object_normal_capacity = 2;
    normal_result[0] = 1;
    normal_result[1] = 0;
    normal_calls = clear_calls = 0;
    reset_normal_actor_pool();
    CHECK(normal_calls == 2 && clear_calls == 1);
    CHECK(normal_seen[0] == &normal[0] && normal_seen[1] == &normal[1]);
    CHECK(clear_seen[0] == &normal[1]);
    CHECK(normal[0].base.base.kind == 0 && normal[0].field_0ee == 1);
    CHECK(((unsigned char *)&normal[1])[0] == 0xc1);
    CHECK(normal[1].base.base.kind == 0x6666);

    memset(middle, 0x55, sizeof(middle));
    g_2df4c = middle;
    g_actor_middle_capacity = 2;
    middle_result[0] = 0;
    middle_result[1] = 1;
    middle_calls = clear_calls = 0;
    reset_middle_actor_pool();
    CHECK(middle_calls == 2 && clear_calls == 1);
    CHECK(middle_seen[0] == &middle[0] && middle_seen[1] == &middle[1]);
    CHECK(clear_seen[0] == &middle[0]);
    CHECK(((unsigned char *)&middle[0])[0] == 0xc1);
    CHECK(middle[1].base.kind == 0);

    memset(alternate, 0x44, sizeof(alternate));
    g_2dfa0 = alternate;
    g_pool_config_alternate_capacity = 2;
    alternate_result[0] = 0;
    alternate_result[1] = 1;
    alternate_calls = clear_calls = 0;
    reset_alternate_actor_pool();
    CHECK(alternate_calls == 2 && clear_calls == 1);
    CHECK(alternate_seen[0] == &alternate[0] && alternate_seen[1] == &alternate[1]);
    CHECK(clear_seen[0] == &alternate[0]);
    CHECK(((unsigned char *)&alternate[0])[0] == 0xc1);
    CHECK(alternate[1].kind == 0);

    g_object_normal_capacity = 0;
    g_actor_middle_capacity = 0;
    g_pool_config_alternate_capacity = 0;
    normal_calls = middle_calls = alternate_calls = clear_calls = 0;
    reset_normal_actor_pool();
    reset_middle_actor_pool();
    reset_alternate_actor_pool();
    CHECK(normal_calls == 0 && middle_calls == 0 && alternate_calls == 0 && clear_calls == 0);
    printf("checks=%lu failures=0\n", checks);
    return 0;
}
