/* Native render consumers 31990 and 31a20 read a BYTE count then exactly count pairs of BYTE indices; effect initializers install this Shadow/stream pointer. */
typedef struct Eng1RenderIndexPair { unsigned char first, second; } Eng1RenderIndexPair;
struct { unsigned char count; Eng1RenderIndexPair pairs[9]; } g_56240 = {
    9, {
        { 0, 3 },
        { 1, 2 },
        { 4, 7 },
        { 5, 6 },
        { 8, 11 },
        { 9, 10 },
        { 12, 15 },
        { 13, 14 },
        { 17, 16 },
    }
};
