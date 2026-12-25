/* HERCULES.EXE original object 0x2410..0x2530: sound decoder
 * One unit from host_sound_decoder.c and the storage files of its cells. The order of functions, initialized data and
 * zero storage is the original's; names are working names. */
/* Preserve low-WORD zero extension on entry and signed-predictor OR on exit. */
#include "host_sound_decoder_tables.h"

void __cdecl host_sound_decode_2410(const signed char *packed, short *samples,
    int byte_count, int *state)
{
    const signed char *in;
    short *out;
    int delta;
    int sign;
    int step;
    int predictor;
    int difference;
    int index;
    int cached;
    int half;
    int count;

    out = samples;
    in = packed;
    predictor = *state & 0xffff;
    index = *state >> 16;
    step = g_host_sound_steps_35e48[index];
    half = 0;

    for (count = byte_count >> 1; count > 0; count--) {
        if (half) {
            delta = cached & 15;
        } else {
            cached = *in++;
            delta = (cached >> 4) & 15;
        }
        half = !half;
        index += g_host_sound_index_deltas_35e08[delta];
        if (index < 0)
            index = 0;
        else if (index > 88)
            index = 88;
        sign = delta & 8;
        delta = delta & 7;
        difference = step >> 3;
        if (delta & 4)
            difference += step;
        if (delta & 2)
            difference += step >> 1;
        if (delta & 1)
            difference += step >> 2;
        if (sign)
            predictor -= difference;
        else
            predictor += difference;
        if (predictor > 32767)
            predictor = 32767;
        else if (predictor < -32768)
            predictor = -32768;
        step = g_host_sound_steps_35e48[index];
        *out++ = (short)predictor;
    }
    *state = (index << 16) | predictor;
}
/* @data begin: initialized variables of this object in original address order. */
int g_host_sound_index_deltas_35e08[16] = {
    -1, -1, -1, -1, 2, 4, 6, 8,
    -1, -1, -1, -1, 2, 4, 6, 8
};
int g_host_sound_steps_35e48[89] = {
    7, 8, 9, 10, 11, 12, 13, 14,
    16, 17, 19, 21, 23, 25, 28, 31,
    34, 37, 41, 45, 50, 55, 60, 66,
    73, 80, 88, 97, 107, 118, 130, 143,
    157, 173, 190, 209, 230, 253, 279, 307,
    337, 371, 408, 449, 494, 544, 598, 658,
    724, 796, 876, 963, 1060, 1166, 1282, 1411,
    1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024,
    3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484,
    7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899,
    15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794,
    32767
};
/* @data end */
