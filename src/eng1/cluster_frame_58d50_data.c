/* ENG1 0x58d50: native 0x219e0 reads signed WORDs with DWORD stride; negative duration releases actor before reading another frame.
 * Minimum native-backed typed storage; no historical TU/capacity claim. */
typedef struct ScriptWord { short value,unknown; } ScriptWord;
ScriptWord g_frame_script_58d50_prefix[9] = {
    { 0, 0 },
    { 0, 0 },
    { 1, 0 },
    { 1, 0 },
    { 2, 0 },
    { 2, 0 },
    { 3, 0 },
    { 3, 0 },
    { -1, -1 },
};
