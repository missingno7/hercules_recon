/* Native render consumers 31990 and 31a20 read a BYTE count then exactly count pairs of BYTE indices; effect initializers install this Shadow/stream pointer. */
typedef struct Eng1RenderIndexPair { unsigned char first, second; } Eng1RenderIndexPair;
struct { unsigned char count; Eng1RenderIndexPair pairs[9]; } g_56288 = {
    9, {
        { 0, 63 },
        { 1, 57 },
        { 4, 37 },
        { 5, 39 },
        { 8, 47 },
        { 9, 62 },
        { 12, 54 },
        { 13, 43 },
        { 17, 38 },
    }
};
