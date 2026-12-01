/* ENG1 0x5ce28: PSX MATRIX layout: nine signed WORD coefficients, aligned three DWORD translations; existing control/render users and host matrix reader access this shape.
 * Minimum native-backed typed storage; no historical TU/capacity claim. */
typedef struct TitleMatrix { short m[3][3]; long t[3]; } TitleMatrix;
typedef char matrix_size32[sizeof(TitleMatrix)==32?1:-1];
TitleMatrix g_render_identity_5ce28 = {
    { { 8192, 0, 0 }, { 0, 8192, 0 }, { 0, 0, 8192 } },
    { 0, 0, 0 }
};
