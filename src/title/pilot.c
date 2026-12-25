/* Provisional offset evidence, not recovered historical declarations/names. */
typedef struct ColourInput {
    unsigned char unknown_000[0x4a];
    unsigned short intensity_04a;
    unsigned char unknown_04c[8];
    unsigned long flags_054;
} ColourInput;

/* Copy for the behaviour tests; canonical provider: src/title/u17cb0.cpp. */
unsigned long make_colour(ColourInput *p)
{
    int intensity = p->intensity_04a;
    unsigned long result;
    if (intensity < 0) intensity = 0;
    else if (intensity > 255) intensity = 255;
    result = (((intensity | 0x2c00) << 8) | intensity) << 8 | intensity;
    if (p->flags_054 & 4) result |= 0x02000000;
    return result;
}

/* Copy for the behaviour tests; canonical provider: src/title/u0cc90.c. */
int sentinel_count(short *p)
{
    int count = 0;
    while (*p != -1) { ++p; ++count; }
    return count - 1;
}
