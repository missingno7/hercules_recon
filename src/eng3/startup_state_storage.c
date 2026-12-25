/* ENG3 dispatcher state, native RVA 0x3fb84.
 * The PE loader supplies zero; title_05fb0 stores 1 after startup.
 * One native DWORD scalar, separate from the adjacent byte flag. */
int g_eng3_3fb84;

/* Native byte flag: zero before setup, one after the first restart path. */
unsigned char g_eng3_3fb80;
