/* HERCULES.EXE original object 0x10460..0x10690: fatal exit, normal exit, CD check; shared globals
 * One unit from archive_fatal.c, host_normal_exit.c, host_cd_startup.c and the storage files of its cells.
 * The order of functions, initialized data and zero storage is the original's; names are working names. */
#include <stdlib.h>
#include <windows.h>
#include <mmsystem.h>
#include <stdio.h>
#include <string.h>

extern unsigned char g_fatal_entered;          /* re-entrancy guard of both process exits */
extern unsigned char g_fatal_suppress_dialog;  /* current full-screen state */
extern HWND g_fatal_owner_window;
extern BYTE g_host_input_gate_rva_03a594;
extern void __cdecl fatal_shutdown_chain(void);
extern int __cdecl cleanup_native_9c30(void);

void __cdecl archive_fatal(const char *message)
{
    if (g_fatal_entered)
        exit(-321);
    g_fatal_entered = 1;
    fatal_shutdown_chain();
    if (!g_fatal_suppress_dialog)
        MessageBoxA(g_fatal_owner_window, message, "Hercules Error", 0x10);
    if (g_fatal_owner_window != 0)
        SendNotifyMessageA(g_fatal_owner_window, 0x10, 0, 0);
    exit(-123);
}

void __cdecl host_normal_exit_104d0(void)
{
    if (g_fatal_entered)
        exit(-321);
    g_fatal_entered = 1;
    fatal_shutdown_chain();
    if (g_fatal_owner_window != 0)
        SendNotifyMessageA(g_fatal_owner_window, WM_CLOSE, 0, 0);
    exit(0);
}

void __cdecl host_cd_validate_10520(void)
{
    char command[256];
    unsigned int expected_minutes[2] = {0, 34};
    unsigned int value, seconds, frames;
    int track;

    g_host_input_gate_rva_03a594 = 0;
    if (cleanup_native_9c30() == 0)
        return;
    if (mciSendStringA("status cdaudio number of tracks wait", command,
                       sizeof(command), 0) != 0)
        return;
    if (sscanf(command, "%u", &value) != 1 || value != 2)
        return;
    for (track = 1; track <= 2; ++track) {
        if (mciSendStringA("set cdaudio time format tmsf", 0, 0, 0) != 0)
            return;
        sprintf(command, "status cdaudio type track %u wait", track);
        if (mciSendStringA(command, command, sizeof(command), 0) != 0)
            return;
        value = stricmp(command, "audio") == 0;
        if (value != (track != 1))
            return;
        if (track != 1) {
            sprintf(command, "status cdaudio length track %u wait", track);
            if (mciSendStringA(command, command, sizeof(command), 0) != 0)
                return;
            if (sscanf(command, "%u:%u:%u", &value, &seconds, &frames) != 3 ||
                value != expected_minutes[track - 1])
                return;
        }
    }
    g_host_input_gate_rva_03a594 = 1;
}
/* @data begin: initialized variables of this object in original address order. */
unsigned char g_exe_43a590 = 1;
BYTE g_host_input_gate_rva_03a594 = 1;
/* @data end */
/* @zero-storage begin: this object's zero storage in original address order.
 * Explicit zero initializers keep definition order in VC5's .bss; names are provisional.
 * g_unreferenced_* are placeholders of unknown meaning, not recovered variables: no instruction and no data of
 * HERCULES.EXE refers to those four bytes. Each begins where a dword ends, so alignment does not explain it: VC5
 * would put the next variable there, and the later cells of this object would lie four bytes too low (7a0208: 16
 * cells, 7a021c: 12). */
BYTE g_exe_b9e458[1024] = {0};                                           /* 79e458 */
unsigned char g_registry_config[72] = {0};                               /* 79e858 */
BYTE g_host_input_joy_available_rva_79e8a0[16] = {0};                    /* 79e8a0 */
JOYCAPSA g_host_input_joy_caps_rva_79e8b0[16] = {0};                     /* 79e8b0 */
unsigned char g_exe_ba01f0 = 0;                                          /* 7a01f0 */
HINSTANCE g_exe_ba01f4 = 0;                                              /* 7a01f4 */
LPCTSTR g_exe_ba01f8 = 0;                                                /* 7a01f8 */
BYTE g_host_engine_call_flag_7a01fc = 0;                                 /* 7a01fc */
HWND g_fatal_owner_window = 0;                                           /* 7a0200 */
HMENU g_exe_ba0204 = 0;                                                  /* 7a0204 */
long g_unreferenced_7a0208 = 0;                                          /* 7a0208, 4 bytes, see above */
unsigned char g_fatal_suppress_dialog = 0;                               /* 7a020c */
BYTE *g_exe_ba0210 = 0;                                                  /* 7a0210 */
DWORD g_exe_ba0214 = 0;                                                  /* 7a0214 */
DWORD g_host_input_joy_count_rva_7a0218 = 0;                             /* 7a0218 */
long g_unreferenced_7a021c = 0;                                          /* 7a021c, 4 bytes, see above */
int g_exe_ba0220 = 0;                                                    /* 7a0220 */
int g_exe_ba0224 = 0;                                                    /* 7a0224 */
BYTE g_exe_ba0228 = 0;                                                   /* 7a0228 */
BYTE g_host_frame_maximized_7a022c = 0;                                  /* 7a022c */
DWORD g_exe_ba0230 = 0;                                                  /* 7a0230 */
DWORD g_host_input_pending_rva_7a0234 = 0;                               /* 7a0234 */
signed char g_exe_ba0238 = 0;                                            /* 7a0238 */
unsigned char g_fatal_entered = 0;                                       /* 7a023c */
unsigned char g_exe_ba0240 = 0;                                          /* 7a0240 */
unsigned char g_exe_ba0244 = 0;                                          /* 7a0244 */
unsigned char * g_exe_ba0248 = 0;                                        /* 7a0248 */
unsigned char * g_exe_ba024c = 0;                                        /* 7a024c */
/* @zero-storage end */
