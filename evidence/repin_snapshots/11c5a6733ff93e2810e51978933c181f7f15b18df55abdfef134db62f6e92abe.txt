#include <windows.h>
#include <dsound.h>

unsigned char g_movie_unpacked[0x40000] = {0};
unsigned char g_exe_47f810[256][256] = {0};
DWORD g_exe_4a3820[2] = {0};
BYTE g_exe_601b88[0x14000] = {0};
DWORD g_exe_4a3828 = 0;
DWORD g_exe_4a382c = 0;
DWORD g_exe_4a3830 = 0;
DWORD g_exe_601b80 = 0;
DWORD g_exe_615b88 = 0;
DWORD g_exe_615b8c = 0;
IDirectSound * g_exe_615b98 = 0;
DWORD g_exe_615ba0 = 0;
HANDLE g_exe_615ba4 = 0;
DWORD g_exe_615bac = 0;
short g_exe_615bb0 = 0;
BYTE g_exe_615bb4 = 0;
DWORD g_exe_615bb8 = 0;
DWORD g_exe_615bc0 = 0;
DWORD g_exe_615bc4 = 0;
BYTE * g_exe_615bc8 = 0;
DWORD g_exe_615bcc = 0;
