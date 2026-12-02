/* ENG1 Vortex actor-x cache. Native44120 stores the first normal actor x;
 *447c0 reads it with signed SAR16 and rearms it from the same x field.
 * The44705 immediate is the exclusive end of the preceding64-byte palette,
 * not a read/write of this cell. Next independent DWORD starts7028c.
 * Loader-zero .data tail; no explicit initializer. Native source-unit
 * identity is not claimed. See evidence/F1_round10_04_vortex_x.json. */
long g_eng1_native_dword_70288;
