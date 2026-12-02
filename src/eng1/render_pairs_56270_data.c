/* Native render consumers 31990 and 31a20 read a BYTE count then exactly count pairs of BYTE indices; effect initializers install this Shadow/stream pointer. */
typedef struct Eng1RenderIndexPair { unsigned char first, second; } Eng1RenderIndexPair;
struct { unsigned char count; Eng1RenderIndexPair pairs[9]; } g_56270 = {
    9, {
        { 0, 65 },
        { 1, 60 },
        { 4, 50 },
        { 5, 49 },
        { 8, 56 },
        { 9, 59 },
        { 12, 52 },
        { 13, 51 },
        { 17, 53 },
    }
};
