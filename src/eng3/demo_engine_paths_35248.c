/* ENG3 demo/engine path and input-mask owner. Existing caller views give
 * eight demo path slots, four engine slots and a 16-byte context-mask copy.
 * Strings are ordinary literals; every compiler contribution and HIGHLOW cell
 * is compared against the immutable native image. No runtime capacity claim. */
typedef struct CtxMasks { unsigned long mask[4]; } CtxMasks;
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
CtxMasks g_demo_masks = { { 0x40008000UL, 0x10002000UL, 0x08000400UL, 0x02000100UL } };
char *g_engine_paths[4] = { "\\TITLE\\ENGINE\\TITLE", "\\ENGINE1\\ENGINE\\ENGINE1", "\\ENGINE3\\ENGINE\\ENGINE3", 0 };
