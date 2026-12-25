/* The count parameter becomes a signed rounded DWORD count in its original
 * caller home. Source and destination are the live backward cursors; all eight
 * source words are read before any destination store, including overlap cases.
 * The existing void-pointer API is retained. Original declarations are unproved.
 * Receipt: evidence/m3_reverse_copy_frame_2026_12_01.json. */
typedef unsigned long U32;
typedef signed long S32;
typedef char dword_is_32_bits[(sizeof(U32) == 4) ? 1 : -1];
typedef char long_is_32_bits[(sizeof(S32) == 4) ? 1 : -1];

void __cdecl reverse_dword_copy(void *destination,
                                const void *source,
                                U32 byte_count)
{
    S32 group_count;
    byte_count = (U32)((S32)(byte_count + 3UL) >> 2);
    source = (const U32 *)source + (S32)byte_count;
    destination = (U32 *)destination + (S32)byte_count;

    if (((S32)byte_count) > 7) {
        group_count = (unsigned int)((S32)byte_count) >> 3;
        do {
            U32 value0;
            U32 value1;
            U32 value2;
            U32 value3;
            U32 value4;
            U32 value5;
            U32 value6;
            U32 value7;

            destination = (U32 *)destination - 8;
            source = (const U32 *)source - 8;
            value0 = ((const U32 *)source)[0];
            value1 = ((const U32 *)source)[1];
            value2 = ((const U32 *)source)[2];
            value3 = ((const U32 *)source)[3];
            value4 = ((const U32 *)source)[4];
            value5 = ((const U32 *)source)[5];
            value6 = ((const U32 *)source)[6];
            value7 = ((const U32 *)source)[7];
            ((U32 *)destination)[0] = value0;
            ((U32 *)destination)[1] = value1;
            ((U32 *)destination)[2] = value2;
            ((U32 *)destination)[3] = value3;
            ((U32 *)destination)[4] = value4;
            ((U32 *)destination)[5] = value5;
            ((U32 *)destination)[6] = value6;
            ((U32 *)destination)[7] = value7;
            byte_count -= 8;
        } while (--group_count != 0);
    }

    while (((S32)byte_count) > 0) {
        destination = (U32 *)destination - 1;
        source = (const U32 *)source - 1;
        *(U32 *)destination = *(const U32 *)source;
        --byte_count;
    }
}
