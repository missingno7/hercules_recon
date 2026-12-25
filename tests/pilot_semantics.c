/* Execute reconstructed source only. Byte matching is verified separately. */
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include "../src/title/pilot.c"

#define LAYOUT(name, condition) typedef char name[(condition) ? 1 : -1]
LAYOUT(pointer_is_32_bit, sizeof(void *) == 4);
LAYOUT(colour_intensity_offset, offsetof(ColourInput, intensity_04a) == 0x4a);
LAYOUT(colour_flags_offset, offsetof(ColourInput, flags_054) == 0x54);

static unsigned checks;
static unsigned failures;
#define CHECK(condition) do { \
    ++checks; \
    if (!(condition)) { \
        ++failures; \
        printf("FAIL line %d: %s\n", __LINE__, #condition); \
    } \
} while (0)

static void test_colour(void)
{
    static unsigned short inputs[] = {0, 1, 254, 255, 256, 65535};
    static unsigned long expected[] = {
        0x2c000000UL, 0x2c010101UL, 0x2cfefefeUL,
        0x2cffffffUL, 0x2cffffffUL, 0x2cffffffUL
    };
    ColourInput input;
    unsigned i;
    memset(&input, 0, sizeof(input));
    for (i = 0; i < sizeof(inputs) / sizeof(inputs[0]); ++i) {
        input.intensity_04a = inputs[i];
        input.flags_054 = 0;
        CHECK(make_colour(&input) == expected[i]);
        input.flags_054 = 4;
        CHECK(make_colour(&input) == (expected[i] | 0x02000000UL));
        input.flags_054 = 8;
        CHECK(make_colour(&input) == expected[i]);
        CHECK(input.intensity_04a == inputs[i] && input.flags_054 == 8);
    }
}

static void test_sentinel(void)
{
    short empty[] = {-1};
    short one[] = {0, -1};
    short three[] = {32767, -32768, 0, -1};
    short early[] = {4, -1, 9, 10, -1};
    CHECK(sentinel_count(empty) == -1);
    CHECK(sentinel_count(one) == 0);
    CHECK(sentinel_count(three) == 2);
    CHECK(sentinel_count(early) == 0);
    CHECK(three[0] == 32767 && three[1] == -32768 && three[3] == -1);
}

int main(void)
{
    test_colour();
    test_sentinel();
    printf("%u semantic checks; %u failures\n", checks, failures);
    return failures ? 1 : 0;
}
