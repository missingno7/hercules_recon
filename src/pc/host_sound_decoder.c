/* Original PC decoder hypothesis; source/TU identity is unproved.
 * Preserve low-WORD zero extension on entry and signed-predictor OR on exit. */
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
