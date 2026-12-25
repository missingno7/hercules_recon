/* Speech descriptors: native first DWORD is a filename pointer, not a tag.
 * 118 records end exactly at the first independently referenced XA path. */
typedef struct HostSpeechRecord { const char *path; long track, bytes, ticks; } HostSpeechRecord;
extern char g_host_xa_path_35a18[];
extern char g_host_xa_path_35a24[];
extern char g_host_xa_path_35a30[];
extern char g_host_xa_path_35a3c[];
extern char g_host_xa_path_35a48[];
extern char g_host_xa_path_35a54[];
HostSpeechRecord g_exe_4352b8[118] = {
    {g_host_xa_path_35a54, 0, 1569792, 157},
    {g_host_xa_path_35a54, 1, 1121280, 112},
    {g_host_xa_path_35a54, 2, 1943552, 157},
    {g_host_xa_path_35a54, 3, 598016, 67},
    {g_host_xa_path_35a54, 4, 971776, 97},
    {g_host_xa_path_35a54, 5, 1495040, 142},
    {g_host_xa_path_35a54, 6, 2466816, 232},
    {g_host_xa_path_35a54, 7, 2541568, 232},
    {g_host_xa_path_35a54, 8, 1046528, 97},
    {g_host_xa_path_35a54, 9, 598016, 70},
    {g_host_xa_path_35a54, 10, 822272, 82},
    {g_host_xa_path_35a54, 11, 0, 0},
    {g_host_xa_path_35a54, 12, 1495040, 142},
    {g_host_xa_path_35a54, 13, 897024, 82},
    {g_host_xa_path_35a54, 14, 2616320, 247},
    {g_host_xa_path_35a54, 15, 2541568, 240},
    {g_host_xa_path_35a54, 16, 1719296, 150},
    {g_host_xa_path_35a54, 17, 2765824, 262},
    {g_host_xa_path_35a54, 18, 1569792, 157},
    {g_host_xa_path_35a54, 19, 1046528, 105},
    {g_host_xa_path_35a54, 20, 1345536, 135},
    {g_host_xa_path_35a54, 21, 523264, 67},
    {g_host_xa_path_35a48, 0, 1212416, 96},
    {g_host_xa_path_35a48, 1, 1900544, 158},
    {g_host_xa_path_35a48, 2, 1507328, 134},
    {g_host_xa_path_35a48, 3, 2850816, 237},
    {g_host_xa_path_35a48, 4, 2097152, 173},
    {g_host_xa_path_35a48, 5, 1671168, 143},
    {g_host_xa_path_35a48, 6, 2326528, 197},
    {g_host_xa_path_35a48, 7, 4292608, 368},
    {g_host_xa_path_35a48, 8, 1212416, 97},
    {g_host_xa_path_35a48, 9, 1802240, 148},
    {g_host_xa_path_35a48, 10, 2097152, 175},
    {g_host_xa_path_35a48, 11, 1277952, 103},
    {g_host_xa_path_35a48, 12, 1277952, 105},
    {g_host_xa_path_35a3c, 0, 753664, 58},
    {g_host_xa_path_35a3c, 1, 983040, 81},
    {g_host_xa_path_35a3c, 2, 983040, 81},
    {g_host_xa_path_35a3c, 3, 851968, 67},
    {g_host_xa_path_35a3c, 4, 753664, 105},
    {g_host_xa_path_35a3c, 5, 753664, 59},
    {g_host_xa_path_35a3c, 6, 1146880, 94},
    {g_host_xa_path_35a3c, 7, 983040, 78},
    {g_host_xa_path_35a3c, 8, 851968, 65},
    {g_host_xa_path_35a3c, 9, 524288, 39},
    {g_host_xa_path_35a3c, 10, 458752, 35},
    {g_host_xa_path_35a3c, 11, 393216, 27},
    {g_host_xa_path_35a3c, 12, 458752, 33},
    {g_host_xa_path_35a3c, 13, 851968, 66},
    {g_host_xa_path_35a3c, 14, 688128, 57},
    {g_host_xa_path_35a3c, 15, 753664, 62},
    {g_host_xa_path_35a3c, 16, 917504, 71},
    {g_host_xa_path_35a3c, 17, 917504, 72},
    {g_host_xa_path_35a3c, 18, 688128, 54},
    {g_host_xa_path_35a3c, 19, 688128, 53},
    {g_host_xa_path_35a3c, 20, 688128, 54},
    {g_host_xa_path_35a3c, 21, 753664, 58},
    {g_host_xa_path_35a3c, 22, 983040, 78},
    {g_host_xa_path_35a3c, 23, 622592, 45},
    {g_host_xa_path_35a3c, 24, 1048576, 85},
    {g_host_xa_path_35a3c, 25, 851968, 64},
    {g_host_xa_path_35a3c, 26, 983040, 81},
    {g_host_xa_path_35a3c, 27, 1277952, 108},
    {g_host_xa_path_35a3c, 28, 753664, 60},
    {g_host_xa_path_35a3c, 29, 753664, 60},
    {g_host_xa_path_35a3c, 30, 524288, 43},
    {g_host_xa_path_35a3c, 31, 983040, 80},
    {g_host_xa_path_35a30, 0, 1146880, 93},
    {g_host_xa_path_35a30, 1, 3276800, 268},
    {g_host_xa_path_35a30, 2, 983040, 78},
    {g_host_xa_path_35a30, 3, 1277952, 104},
    {g_host_xa_path_35a30, 4, 1835008, 151},
    {g_host_xa_path_35a30, 5, 2129920, 176},
    {g_host_xa_path_35a30, 6, 819200, 66},
    {g_host_xa_path_35a30, 7, 1671168, 139},
    {g_host_xa_path_35a30, 8, 1048576, 83},
    {g_host_xa_path_35a30, 9, 3112960, 259},
    {g_host_xa_path_35a30, 10, 5963776, 498},
    {g_host_xa_path_35a30, 11, 4489216, 375},
    {g_host_xa_path_35a30, 12, 1048576, 83},
    {g_host_xa_path_35a30, 13, 1048576, 83},
    {g_host_xa_path_35a30, 14, 1671168, 137},
    {g_host_xa_path_35a30, 15, 1277952, 107},
    {g_host_xa_path_35a30, 16, 819200, 69},
    {g_host_xa_path_35a30, 17, 2654208, 220},
    {g_host_xa_path_35a30, 18, 688128, 53},
    {g_host_xa_path_35a30, 19, 917504, 75},
    {g_host_xa_path_35a30, 20, 589824, 51},
    {g_host_xa_path_35a30, 21, 1277952, 79},
    {g_host_xa_path_35a30, 22, 2752512, 227},
    {g_host_xa_path_35a30, 23, 2129920, 177},
    {g_host_xa_path_35a30, 24, 1441792, 119},
    {g_host_xa_path_35a30, 25, 753664, 60},
    {g_host_xa_path_35a30, 26, 1048576, 87},
    {g_host_xa_path_35a30, 27, 1048576, 88},
    {g_host_xa_path_35a30, 28, 1835008, 148},
    {g_host_xa_path_35a30, 29, 1835008, 148},
    {g_host_xa_path_35a30, 30, 1835008, 148},
    {g_host_xa_path_35a30, 31, 1835008, 148},
    {g_host_xa_path_35a24, 0, 1900544, 159},
    {g_host_xa_path_35a24, 1, 2490368, 208},
    {g_host_xa_path_35a24, 2, 1507328, 122},
    {g_host_xa_path_35a24, 3, 1572864, 212},
    {g_host_xa_path_35a24, 4, 3014656, 255},
    {g_host_xa_path_35a18, 0, 1802240, 151},
    {g_host_xa_path_35a18, 1, 2195456, 181},
    {g_host_xa_path_35a18, 2, 1146880, 91},
    {g_host_xa_path_35a18, 3, 1376256, 114},
    {g_host_xa_path_35a18, 4, 1802240, 162},
    {g_host_xa_path_35a18, 5, 1048576, 99},
    {g_host_xa_path_35a18, 6, 688128, 66},
    {g_host_xa_path_35a18, 7, 1572864, 148},
    {g_host_xa_path_35a18, 8, 1212416, 113},
    {g_host_xa_path_35a18, 9, 753664, 78},
    {g_host_xa_path_35a18, 10, 1900544, 174},
    {g_host_xa_path_35a18, 11, 851968, 80},
    {g_host_xa_path_35a18, 12, 1736704, 159},
    {g_host_xa_path_35a18, 13, 1441792, 132},
};
char g_host_xa_path_35a18[] = "\\XA\\XA6.;1";
char g_host_xa_path_35a24[] = "\\XA\\XA5.;1";
char g_host_xa_path_35a30[] = "\\XA\\XA4.;1";
char g_host_xa_path_35a3c[] = "\\XA\\XA3.;1";
char g_host_xa_path_35a48[] = "\\XA\\XA2.;1";
char g_host_xa_path_35a54[] = "\\XA\\XA1.;1";
HostSpeechRecord *g_exe_43e530 = 0;
/* Read range 512..1020 is inside this 4096-byte native address interval. */
short g_exe_43e738[2048];
unsigned long g_exe_43f73c;
int g_exe_43f744;
typedef struct HostDisplayBuffer {
    unsigned char draw_000[0x16];
    unsigned char dtd_016;
    unsigned char dfe_017;
    unsigned char isbg_018;
    unsigned char draw_019[0x5c - 0x19];
    unsigned char disp_05c[0x14];
    unsigned long order_table_070[3];
} HostDisplayBuffer;

HostDisplayBuffer g_exe_ba2da0[2];
HostDisplayBuffer *g_exe_43f748;
typedef char display_buffer_stride[(sizeof(HostDisplayBuffer)==124)?1:-1];
typedef char speech_record_stride[(sizeof(HostSpeechRecord)==16)?1:-1];
