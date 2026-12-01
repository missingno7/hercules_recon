/* ENG1 0x562d8: native frame/subframe interpolation reads three DWORDs at stride 12; 0x56618 emits frames 34..41, rebased by 34. Three separate arrays retain observed definition order; the last two have identical contents.
 * Minimum native-backed typed storage; no historical TU/capacity claim. */
long g_562d8[8][3] = {
    { 0, 0, 0 },
    { 32, -4, 4 },
    { 32, -4, 4 },
    { 32, -4, 4 },
    { 0, 0, 0 },
    { -32, -4, 4 },
    { -32, -4, 4 },
    { -32, -4, 4 },
};
long g_56338[8][3] = {
    { 32, 0, 0 },
    { -4, -12, -4 },
    { -4, -12, -4 },
    { -4, -12, -4 },
    { 32, 0, 0 },
    { 64, -12, -4 },
    { 64, -12, -4 },
    { 64, -12, -4 },
};
long g_56398[8][3] = {
    { 32, 0, 0 },
    { -4, -12, -4 },
    { -4, -12, -4 },
    { -4, -12, -4 },
    { 32, 0, 0 },
    { 64, -12, -4 },
    { 64, -12, -4 },
    { 64, -12, -4 },
};
