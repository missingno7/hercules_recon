/* Existing eight-byte palette upload rectangle followed by 32 palette WORDs.
 * Count/type come from native palette-copy code and the caller's existing declaration. */
typedef struct Rect16 { short x, y, w, h; } Rect16;
Rect16 g_22100 = { 768, 224, 256, 32 };
unsigned short g_22108[32] = {
0, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535, 65535
};
