/* Native render consumers 31990 and 31a20 read a BYTE count then exactly count pairs of BYTE indices; effect initializers install this Shadow/stream pointer. */
typedef struct Eng1RenderIndexPair { unsigned char first, second; } Eng1RenderIndexPair;
struct { unsigned char count; Eng1RenderIndexPair pairs[8]; } g_561f0 = {
    8, {
        { 2, 1 },
        { 3, 0 },
        { 6, 5 },
        { 7, 4 },
        { 10, 9 },
        { 11, 8 },
        { 14, 13 },
        { 15, 12 },
    }
};
