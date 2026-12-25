#include "../src/title/title_slots.h"
#include <stdio.h>

TitleRecord g_actor_resources[18];
void resource_destroy(int index);

static unsigned long watched_index;
static unsigned long callback_count;
static void *callback_argument;
static unsigned char *callback_reference_before;
static unsigned short callback_state_before;
static unsigned short callback_unknown_before;
static unsigned char replacement[1];
static int checks;
static int failures;

static void expect(int condition)
{
    ++checks;
    if (!condition) ++failures;
}

void title_0c330(int encoded_buffer)
{
    TitleRecord *resource = &g_actor_resources[watched_index];
    ++callback_count;
    callback_argument = (void *)(unsigned long)(unsigned int)encoded_buffer;
    callback_reference_before = resource->table_0c;
    callback_state_before = resource->state_10;
    callback_unknown_before = resource->state_12;

    /* Force observable writes that the destroy routine must perform afterward. */
    resource->table_0c = &replacement[0];
    resource->state_10 = 0x7171U;
    resource->state_12 = 0x8181U;
}

static void set_record(unsigned long index, unsigned char *buffer,
                       unsigned short state, unsigned short unknown)
{
    static char path[] = "DUMMY_RESOURCE_PATH";
    TitleRecord *resource = &g_actor_resources[index];
    resource->path_00 = path;
    resource->count_04 = 0x1234U;
    resource->unknown_06 = 0x5678U;
    resource->unknown_08 = (void *)0x89abcdefUL;
    resource->table_0c = buffer;
    resource->state_10 = state;
    resource->state_12 = unknown;
}

static void expect_preserved(unsigned long index)
{
    TitleRecord *resource = &g_actor_resources[index];
    expect(resource->path_00 != 0);
    expect(resource->count_04 == 0x1234U);
    expect(resource->unknown_06 == 0x5678U);
    expect((unsigned long)resource->unknown_08 == 0x89abcdefUL);
}

int main(void)
{
    unsigned char buffers[4][16];
    unsigned long calls_before;

    watched_index = 4;
    set_record(watched_index, &buffers[1], 4U, 0xa4a4U);
    resource_destroy(watched_index);
    expect(callback_count == 1);
    expect(callback_argument == &buffers[1]);
    expect(callback_reference_before == &buffers[1]);
    expect(callback_state_before == 4U);
    expect(callback_unknown_before == 0xa4a4U);
    expect(g_actor_resources[watched_index].table_0c == 0);
    expect(g_actor_resources[watched_index].state_10 == 0);
    expect(g_actor_resources[watched_index].state_12 == 0);
    expect_preserved(watched_index);

    watched_index = 7;
    set_record(watched_index, &buffers[2], 7U, 0xb7b7U);
    resource_destroy(watched_index);
    expect(callback_count == 2);
    expect(callback_argument == &buffers[2]);
    expect(callback_reference_before == &buffers[2]);
    expect(callback_state_before == 7U);
    expect(callback_unknown_before == 0xb7b7U);
    expect(g_actor_resources[watched_index].table_0c == 0);
    expect(g_actor_resources[watched_index].state_10 == 0);
    expect(g_actor_resources[watched_index].state_12 == 0);
    expect_preserved(watched_index);

    watched_index = 9;
    set_record(watched_index, 0, 4U, 0xc9c9U);
    calls_before = callback_count;
    resource_destroy(watched_index);
    expect(callback_count == calls_before);
    expect(g_actor_resources[watched_index].table_0c == 0);
    expect(g_actor_resources[watched_index].state_10 == 0);
    expect(g_actor_resources[watched_index].state_12 == 0);
    expect_preserved(watched_index);

    printf("checks=%d failures=%d\n", checks, failures);
    return failures != 0;
}
