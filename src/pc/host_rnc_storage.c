typedef struct Slot { long a; unsigned short b; long c; unsigned short d; } Slot;
typedef char rnc_slot_size[(sizeof(Slot)==16)?1:-1];
unsigned long g_exe_ba2a64;
unsigned char * g_exe_ba2d80;
Slot g_exe_ba2a80[16];
Slot g_exe_ba2b80[16];
Slot g_exe_ba2c80[16];
