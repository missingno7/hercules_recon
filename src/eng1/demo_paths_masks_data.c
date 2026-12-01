/* ENG1 0x4d938: native demo loader at 0x5ea0 chooses one of eight paths, then copies four DWORD masks; every symbolic string pointee is independently uniquely placed. Existing pooled literal COMDAT objects are reused by the compiler/linker.
 * Minimum native-backed typed storage; no historical TU/capacity claim. */
char *g_demo_paths[8] = {
    "M:\\DEMO\\DEMO.DAT",
    "M:\\DEMO\\DEMO1_1.DAT",
    "M:\\DEMO\\DEMO1_2.DAT",
    "M:\\DEMO\\DEMO1_3.DAT",
    "M:\\DEMO\\DEMO2_1.DAT",
    "M:\\DEMO\\DEMO3_1.DAT",
    "M:\\DEMO\\DEMO5_1.DAT",
    "M:\\DEMO\\DEMO5_2.DAT",
};
typedef struct CtxMasks { unsigned long mask[4]; } CtxMasks;
CtxMasks g_demo_masks = {{ 0x40008000UL, 0x10002000UL, 0x08000400UL, 0x02000100UL }};
