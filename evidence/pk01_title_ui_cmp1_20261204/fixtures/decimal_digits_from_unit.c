/* Extracted verbatim from src/title/u197f0.c for the behavioral fixture. */
struct DigitSprite {
    char unknown_00[0x34];
    short frame;
    char unknown_36[0x54-0x36];
    unsigned long flags;
};

void set_decimal_digits(struct DigitSprite *thousands, struct DigitSprite *hundreds,
                        struct DigitSprite *tens, struct DigitSprite *units, int value)
{
    int r1, r2, r3, digit;
    digit = value / 1000;
    thousands->frame = digit;
    r1 = value - digit * 1000;
    digit = r1 / 100;
    r2 = r1 - digit * 100;
    hundreds->frame = digit;
    digit = r2 / 10;
    tens->frame = digit;
    r3 = r2 - digit * 10;
    units->frame = r3;
    thousands->frame += 90;
    hundreds->frame += 90;
    tens->frame += 90;
    units->frame += 90;
    if (value < 1000) thousands->flags &= 0x7fffffff;
    else thousands->flags |= 0x80000000;
    if (value < 100) hundreds->flags &= 0x7fffffff;
    else hundreds->flags |= 0x80000000;
    if (value < 10) tens->flags &= 0x7fffffff;
    else tens->flags |= 0x80000000;
}
