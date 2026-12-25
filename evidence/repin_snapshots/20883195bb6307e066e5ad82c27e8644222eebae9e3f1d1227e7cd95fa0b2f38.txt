/* The rest of the former file belongs to u0f3d0_dsound.cpp. */
#include <windows.h>
#include <mmsystem.h>

extern DWORD g_exe_96e62c;
extern DWORD g_exe_96e620;
extern DWORD g_exe_96e61c;
extern DWORD g_exe_96e628;
extern DWORD g_exe_96e624;
extern char audio_stop_command[];

extern int __cdecl cleanup_native_9c30(void);

void __cdecl cleanup_native_9e10(void)
{
    if (g_exe_96e62c != 0 && cleanup_native_9c30() != 0)
        mciSendStringA(audio_stop_command, 0, 0, 0);

    g_exe_96e62c = 0;
    g_exe_96e620 = 0;
    g_exe_96e61c = 0;
    g_exe_96e628 = 0;
    g_exe_96e624 = 0;
}
