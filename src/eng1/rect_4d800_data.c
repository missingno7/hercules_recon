/* ENG1 0x4d800: PSX RECT shape from title_gpu.h; native 0x5970..0x59f5 accesses both clipping rectangles.
 * Minimum native-backed typed storage; no historical TU/capacity claim. */
#include "../title/title_gpu.h"
TitleRect g_4d800[2] = { { 0, 0, 320, 240 }, { 0, 0, 320, 240 } };
