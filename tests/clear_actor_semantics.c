#include "../src/shared/clear_actor.c"
#include <stdio.h>
#include <string.h>

typedef struct CallRecord { int operation; Actor *actor; } CallRecord;
static CallRecord calls[16];
static int call_count;
static int clear_parent_render_flags;
static int check_count;

static unsigned long *render_flags(Actor *p)
{
    return (unsigned long *)((unsigned char *)p + 0x54);
}

static Actor **child_pointer(Actor *p)
{
    return (Actor **)((unsigned char *)p + 0x60);
}

static long *first_word(Actor *p)
{
    return (long *)p;
}

static void record_call(int operation, Actor *p)
{
    if (call_count < 16) {
        calls[call_count].operation = operation;
        calls[call_count].actor = p;
    }
    ++call_count;
    if (operation == 1 && clear_parent_render_flags) *render_flags(p) = 0;
}

void release_actor_resource_state(Actor *p) { record_call(1, p); }
void release_actor_token(Actor *p) { record_call(2, p); }

static int expect(int condition)
{
    ++check_count;
    return condition ? 0 : 1;
}

static void reset_calls(void)
{
    int i;
    call_count = 0;
    clear_parent_render_flags = 0;
    for (i = 0; i < 16; ++i) {
        calls[i].operation = 0;
        calls[i].actor = 0;
    }
}

int main(void)
{
    unsigned char parent_bytes[0x68] = {0};
    unsigned char child_bytes[0x68] = {0};
    Actor *parent = (Actor *)parent_bytes;
    Actor *child = (Actor *)child_bytes;
    int failures = 0;

    *first_word(parent) = 0x12345678L;
    *(unsigned char *)(parent_bytes + 0x1e) = 7;
    *child_pointer(parent) = child;
    *render_flags(parent) = 0x10000800UL;
    reset_calls();
    clear_actor(parent);
    failures += expect(call_count == 0);
    failures += expect(*first_word(parent) == 0x12345678L);
    failures += expect(*child_pointer(parent) == child && parent_bytes[0x1e] == 7);

    *render_flags(parent) = 0;
    reset_calls();
    clear_actor(parent);
    failures += expect(call_count == 2);
    failures += expect(calls[0].operation == 1 && calls[0].actor == parent);
    failures += expect(calls[1].operation == 2 && calls[1].actor == parent);
    failures += expect(*child_pointer(parent) == child && *first_word(parent) == 0x12345678L);

    *render_flags(parent) = 0x00800000UL;
    *render_flags(child) = 0;
    *first_word(child) = 0x4321;
    clear_parent_render_flags = 1;
    reset_calls();
    clear_parent_render_flags = 1;
    clear_actor(parent);
    failures += expect(call_count == 5);
    failures += expect(calls[0].operation == 1 && calls[0].actor == parent);
    failures += expect(calls[1].operation == 2 && calls[1].actor == parent);
    failures += expect(calls[2].operation == 1 && calls[2].actor == child);
    failures += expect(calls[3].operation == 2 && calls[3].actor == child);
    failures += expect(calls[4].operation == 2 && calls[4].actor == child);
    failures += expect(*render_flags(parent) == 0 && *child_pointer(parent) == child);
    failures += expect(*first_word(child) == 0x4321);

    *render_flags(parent) = 0x00800000UL;
    *child_pointer(parent) = 0;
    reset_calls();
    clear_actor(parent);
    failures += expect(call_count == 2);
    failures += expect(calls[0].actor == parent && calls[1].actor == parent);

    *render_flags(parent) = 0x10800000UL;
    *child_pointer(parent) = child;
    reset_calls();
    clear_actor(parent);
    failures += expect(call_count == 0);
    failures += expect(*child_pointer(parent) == child);

    if (failures) return 1;
    printf("checks=%d failures=0\n", check_count);
    return 0;
}
