/* Native render consumers 31990 and 31a20 read a BYTE count then exactly count pairs of BYTE indices; effect initializers install this Shadow/stream pointer. */
typedef struct Eng1RenderIndexPair { unsigned char first, second; } Eng1RenderIndexPair;
struct { unsigned char count; Eng1RenderIndexPair pairs[9]; } g_562a0 = {
    9, {
        { 0, 64 },
        { 1, 61 },
        { 4, 42 },
        { 5, 46 },
        { 8, 55 },
        { 9, 58 },
        { 12, 48 },
        { 13, 44 },
        { 17, 41 },
    }
};
