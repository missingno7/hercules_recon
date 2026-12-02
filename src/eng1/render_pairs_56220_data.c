/* Native render consumers 31990 and 31a20 read a BYTE count then exactly count pairs of BYTE indices; effect initializers install this Shadow/stream pointer. */
typedef struct Eng1RenderIndexPair { unsigned char first, second; } Eng1RenderIndexPair;
struct { unsigned char count; Eng1RenderIndexPair pairs[13]; } g_56220 = {
    13, {
        { 36, 1 },
        { 37, 2 },
        { 42, 5 },
        { 43, 6 },
        { 44, 7 },
        { 50, 14 },
        { 54, 9 },
        { 56, 8 },
        { 58, 35 },
        { 59, 16 },
        { 60, 17 },
        { 61, 27 },
        { 62, 28 },
    }
};
