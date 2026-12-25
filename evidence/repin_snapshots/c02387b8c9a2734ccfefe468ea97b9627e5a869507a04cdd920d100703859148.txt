/* The rest of the former file belongs to u06440_graphics.cpp and u0f3d0_dsound.cpp. */
#include <windows.h>
#include <mmsystem.h>

extern void __cdecl cleanup_native_9e10(void);
extern int g_exe_96e630;

void __cdecl cleanup_native_a120(void)
{
    cleanup_native_9e10();
    if (g_exe_96e630 != 0)
        mciSendStringA("close cdaudio wait", 0, 0, 0);
}
