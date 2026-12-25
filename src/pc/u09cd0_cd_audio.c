/* HERCULES.EXE original object 0x9cd0..0xa1a0: CD audio through MCI
 * One unit from host_cd_timer.c, mci_pause.c, host_cd_resume.c, audio_cleanup_dependencies.c, host_cd_play.c,
 * host_cd_startup.c, cleanup_services.c, host_callback_leaves.c, mci_storage.c and one cell of host_gpu_storage.c. The order of functions and zero storage is the original's; names are working names. */
#include <windows.h>
#include <mmsystem.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ddraw.h>
#include <dsound.h>

/* PSX CdControl-style location; working names */
typedef struct HostCdLoc {
    unsigned char minute, second, sector, track;
} HostCdLoc;

extern int g_exe_96e61c;
extern int g_exe_96e620;
extern DWORD g_exe_96e624;
extern DWORD g_exe_96e628;
extern DWORD g_exe_96e62c;
extern BOOL g_exe_96e630;
extern int g_exe_91c46c;
extern unsigned char g_registry_config[72];
extern BYTE g_host_input_gate_rva_03a594;
extern HWND g_fatal_owner_window;

extern int __cdecl cleanup_native_9c30(void);
extern void __cdecl host_cd_validate_10520(void);
extern void __cdecl host_cd_play_9e60(DWORD start, DWORD end);

void __cdecl host_timing_service_409cd0(void)
{
    DWORD start, end;
    if (g_exe_96e61c != 0 && g_exe_96e620 != 0) {
        start = (((DWORD)g_exe_96e61c & 255) +
                 (((DWORD)g_exe_96e61c >> 8) & 255) * 60) * 1000;
        end = (((DWORD)g_exe_96e620 & 255) +
               (((DWORD)g_exe_96e620 >> 8) & 255) * 60) * 1000;
        if (timeGetTime() - g_exe_96e624 >= end - start) {
            g_exe_96e62c = 0;
            host_cd_play_9e60(g_exe_96e61c, g_exe_96e620);
        }
    }
}

void __cdecl cleanup_native_9d60(void)
{
    if (g_exe_96e62c != 0 && cleanup_native_9c30() != 0)
        mciSendStringA("stop cdaudio wait", 0, 0, 0);

    if (g_exe_96e628 == 0)
        g_exe_96e628 = timeGetTime();

    g_exe_96e62c = 0;
}

void __cdecl host_cd_unpause_9db0(void)
{
    if (g_exe_96e62c != 0 && cleanup_native_9c30() != 0)
        mciSendStringA("stop cdaudio wait", 0, 0, 0);
    if (g_exe_96e628 != 0) {
        DWORD now = timeGetTime();
        g_exe_96e624 += now - g_exe_96e628;
        g_exe_96e628 = 0;
    }
    g_exe_96e62c = 0;
}

void __cdecl cleanup_native_9e10(void)
{
    if (g_exe_96e62c != 0 && cleanup_native_9c30() != 0)
        mciSendStringA("stop cdaudio wait", 0, 0, 0);

    g_exe_96e62c = 0;
    g_exe_96e620 = 0;
    g_exe_96e61c = 0;
    g_exe_96e628 = 0;
    g_exe_96e624 = 0;
}

void __cdecl host_cd_play_9e60(DWORD start, DWORD end)
{
    char command[256];
    DWORD from, to;
    int attempt;

    cleanup_native_9e10();
    g_exe_96e61c = start;
    g_exe_96e620 = end;
    for (attempt = 0; attempt < 2; ++attempt) {
        if (g_registry_config[13] != 1 || cleanup_native_9c30() == 0 ||
            g_exe_96e62c != 0)
            break;
        mciSendStringA("set cdaudio time format tmsf", 0, 0, 0);
        from = MCI_MAKE_TMSF(g_exe_96e61c >> 16, (g_exe_96e61c >> 8) & 0xff, g_exe_96e61c, 0);
        to = MCI_MAKE_TMSF(g_exe_96e61c >> 16, (g_exe_96e620 >> 8) & 0xff, g_exe_96e620, 0);
        sprintf(command, "play cdaudio from %d to %d", from, to);
        g_exe_96e62c = mciSendStringA(command, 0, 0, 0) == 0;
        if (g_exe_96e62c == 0)
            Sleep(100);
    }
    g_exe_96e624 = timeGetTime();
    g_exe_91c46c = 1;
}

void __cdecl host_cd_resume_9f60(void)
{
    char command[256];
    DWORD tick, from, to;
    int elapsed;
    /* Keep the SDK WORD minute and BYTE second packing, including overlap. */
    if (g_exe_96e62c == 0 && g_exe_96e61c != 0) {
        if (g_registry_config[13] == 1 && cleanup_native_9c30() != 0) {
            mciSendStringA("set cdaudio time format tmsf", 0, 0, 0);
            tick = g_exe_96e628;
            if (tick == 0)
                tick = timeGetTime();
            elapsed = abs((int)(tick - g_exe_96e624)) / 1000;
            from = MCI_MAKE_TMSF((BYTE)(g_exe_96e61c >> 16),
                ((g_exe_96e61c >> 8) & 0xff) + elapsed / 60,
                (BYTE)g_exe_96e61c + elapsed % 60, 0);
            to = MCI_MAKE_TMSF((BYTE)(g_exe_96e61c >> 16),
                (g_exe_96e620 >> 8) & 0xff, g_exe_96e620, 0);
            sprintf(command, "play cdaudio from %d to %d", from, to);
            g_exe_96e62c = mciSendStringA(command, 0, 0, 0) == 0;
        }
        if (g_exe_96e628 != 0) {
            tick = timeGetTime();
            g_exe_96e624 += tick - g_exe_96e628;
            g_exe_96e628 = 0;
        }
    }
}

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

void __cdecl cleanup_native_a120(void)
{
    cleanup_native_9e10();
    if (g_exe_96e630 != 0)
        mciSendStringA("close cdaudio wait", 0, 0, 0);
}

int __cdecl host_callback_a140(void)
{
    return 0x22;
}

/* 0xa150 and 0xa190, the last two functions of this object, are still in host_cd_shim_0a150.c: the accepted proof of 0xa190
 * covers that complete file. */

/* @zero-storage begin: this object's zero storage in original address order. Explicit zero initializers keep the
 * definition order in VC5's .bss. */
int g_exe_96e61c = 0;                                                    /* 56e61c */
int g_exe_96e620 = 0;                                                    /* 56e620 */
DWORD g_exe_96e624 = 0;                                                  /* 56e624 */
DWORD g_exe_96e628 = 0;                                                  /* 56e628 */
DWORD g_exe_96e62c = 0;                                                  /* 56e62c */
BOOL g_exe_96e630 = 0;                                                   /* 56e630 */
HostCdLoc g_exe_96e634 = {0};                                            /* 56e634 */
/* @zero-storage end */
