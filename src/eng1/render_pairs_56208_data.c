/* Native render consumers 31990 and 31a20 read a BYTE count then exactly count pairs of BYTE indices; effect initializers install this Shadow/stream pointer. */
typedef struct Eng1RenderIndexPair { unsigned char first, second; } Eng1RenderIndexPair;
struct { unsigned char count; Eng1RenderIndexPair pairs[8]; } g_56208 = {
    8, {
        { 2, 34 },
        { 3, 30 },
        { 6, 12 },
        { 7, 11 },
        { 10, 31 },
        { 11, 19 },
        { 14, 25 },
        { 15, 26 },
    }
};
