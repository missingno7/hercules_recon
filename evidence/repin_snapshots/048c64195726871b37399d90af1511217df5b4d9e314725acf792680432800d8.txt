#include <windows.h>

extern DWORD g_exe_96e61c;
extern DWORD g_exe_96e620;
extern DWORD g_exe_96e624;
extern DWORD g_exe_96e628;
extern DWORD g_exe_96e62c;
extern BOOL g_exe_96e630;
extern BYTE g_host_input_gate_rva_03a594;
extern HWND g_fatal_owner_window;
extern int __cdecl cleanup_native_9c30(void);
extern void __cdecl host_cd_validate_10520(void); /* u10460_system.c */

void __cdecl host_service_a0b0(void)
{
    int ready;
    g_exe_96e62c = 0;
    g_exe_96e628 = 0;
    g_exe_96e624 = 0;
    g_exe_96e620 = 0;
    g_exe_96e61c = 0;
    g_exe_96e630 = 0;
    do {
        ready = cleanup_native_9c30();
        host_cd_validate_10520();
        if (ready != 0 && g_host_input_gate_rva_03a594 != 0)
            break;
    } while (MessageBoxA(g_fatal_owner_window,
        "To play Hercules you must close all other CD applications and insert the game CD.",
        "Hercules Notice", MB_RETRYCANCEL | MB_ICONEXCLAMATION) != IDCANCEL);
}
