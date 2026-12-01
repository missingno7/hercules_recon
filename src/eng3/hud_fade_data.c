/* ENG3 HUD countdown and fade data. Native 0x19130 calls 0x19100 on the zero sentinel;
 * that callee resets the cursor, so the second load reads element zero.
 * Emit 29 observed entries; ordinary array/rectangle alignment supplies four zero bytes.
 * Rect16 is the consumer's existing four-short rectangle view.
 * 0x38144 has no observed direct consumer; no original name/type is claimed. */
typedef struct Rect16 { short x, y, w, h; } Rect16;
int g_eng3_38140 = 100;
static long unknown_38144 = 1;
long g_eng3_fade_38148[29] = {
    252, 248, 244, 240, 236, 232, 228, 224, 220, 216, 212, 208, 204, 200, 196, 192, 188, 184, 180, 176, 172, 168, 164, 160, 254, 224, 254, 224, 0
};
Rect16 g_eng3_clear_rect_381c0 = { 0, 0, 320, 512 };
