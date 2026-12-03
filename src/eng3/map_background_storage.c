/* ENG3 background packed DWORD: native BYTE stores at+0/+1/+2 and DWORD read at+0. */
unsigned long g_eng3_40628;

/* Per-level clear colour, same native DWORD/BYTE access pattern. */
unsigned long g_eng3_431d0;

/* Native packed-colour cache, reset to -1 by1a560 and compared/written by0aaa0. */
long g_eng3_colour_40630;

/* Native BYTE writer, renderer DWORD reader masks255; independent existing dC BYTE at40635 bounds ambient to one byte. Wide machine read is not object extent. Caller byte-view adaptation remains diagnostic-only; canonical caller migration separately reviewed. */
unsigned char g_eng3_ambient_40634;

/* Native signed WORD load and16-bit sentinel comparison/subtraction; initializer stores7fff. Exactly two bytes before independent40640 cell, loader-zero. */
short g_eng3_4063e;

/* Native BYTE stores from camera bounds and zero reset; movsx BYTE reader adds to independent spread4063b. Exactly one signed byte, loader-zero; no inferred padding/capacity. */
signed char g_eng3_spread_4063c;

/* Native DWORD start-position store of z shifted7, camera follow readers/writers reload full DWORD; existing PC long declaration. Four loader-zero bytes between independent camera_y405e4 and view_column405ec. */
long g_eng3_camera_z_405e8;
