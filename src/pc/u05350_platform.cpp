/* HERCULES.EXE original object 0x5350..0x5fd0: drives, movie start, engine loader, timing
 * One unit from host_movie_05350.cpp, host_startup_guard.c, host_platform_sync.cpp, host_engine_loader.c,
 * host_engine_select.c, host_startup.c, fatal_cleanup_chain.c, host_engine_dispatch.c, host_timing_dispatch_5f20.c
 * and the storage files of its cells. The order of functions, initialized data and zero storage is the original's;
 * names are working names. */
/* C++: the function-local static of 0x5350 uses the C++ dynamic-initialization guard. */
#include "display_mode_contract.h"
#include <windows.h>
#include <dsound.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <io.h>
#include <mmsystem.h>
#include "host_startup_storage.h"
extern "C" {
#include "host_engine_cells.h"

extern HWND g_fatal_owner_window;
extern signed char g_exe_ba0238;
extern BYTE g_exe_ba0228;
extern DWORD g_exe_ba0230;
extern BYTE g_registry_config[72];
extern IDirectSound *g_exe_79e440;
extern int g_exe_91c44c;
extern unsigned char g_exe_ba01f0;
extern BYTE *g_exe_ba0210;
extern DWORD g_exe_ba0214;
extern BYTE g_exe_43a590;

extern void __cdecl cleanup_native_9e10(void);
extern void __cdecl cleanup_native_ff40(int value);
extern void __cdecl host_service_1ff0(void);
extern int __cdecl archive_open(const char *path, const char *ignored_mode);
extern char g_open_mode_rb[];             /* "rb" at 35fe4, a variable of the file unit */
extern int __cdecl archive_seek(int handle, long offset, int origin);
extern size_t __cdecl archive_read(void *destination, size_t item_size, size_t item_count, int handle);
extern int __cdecl archive_close(int handle);
extern DWORD __cdecl host_03140(const char *path, IDirectSound *sound, BYTE **screen, DWORD *width, DWORD *height);
extern DWORD __cdecl host_03680(void);
extern void __cdecl graphics_native_03770(void);
extern long __cdecl host_037a0(BYTE **palette, int volume);
extern void __cdecl graphics_native_05a50(void);
extern void __cdecl graphics_native_06620(void);
extern void __cdecl graphics_native_06780(short index, BYTE red, BYTE green, BYTE blue);
extern void __cdecl host_palette_get_rgb_6810(short index, BYTE *red, BYTE *green, BYTE *blue);
extern void __cdecl host_068c0(const char *name);
extern void __cdecl graphics_native_069a0(unsigned char wait);
extern void __cdecl cleanup_native_6bb0(void);
extern void __cdecl graphics_native_06ff0(void);
extern void __cdecl graphics_native_07140(void);
extern void __cdecl host_warm_delivery_bcf0(void);
extern int __cdecl host_0fb10(int left, int right);
extern unsigned int __cdecl host_01f60(unsigned long trigger);

static char host_cd_drive_names[26];
static int host_cd_drive_count;
static char g_cd_drive;
static BYTE s_cd_scan = 1;

BYTE __cdecl host_05350(char *path)
{
    static DWORD logical_drive_bits = GetLogicalDrives();
    int i;

    if (s_cd_scan) {
        s_cd_scan = 0;
        memset(host_cd_drive_names, 0, sizeof(host_cd_drive_names));
        for (i = 0; i < 26; i++) {
            char root[] = "A:\\";
            root[0] += i;
            if ((logical_drive_bits >> i) & 1) {
                if (GetDriveTypeA(root) == DRIVE_CDROM)
                    host_cd_drive_names[host_cd_drive_count++] = root[0];
            }
        }
    }
    if (g_cd_drive) {
        *path = g_cd_drive;
        if (_access(path, 0) == 0)
            return 1;
    }
    for (i = 0; i < host_cd_drive_count; i++) {
        g_cd_drive = host_cd_drive_names[i];
        *path = g_cd_drive;
        if (_access(path, 0) == 0)
            return 1;
    }
    return 0;
}

unsigned int __cdecl host_05450(int movie, unsigned long trigger)
{
    DWORD height;
    BYTE *screen;
    DWORD width;
    BYTE *palette;
    MSG message;
    char path[256];
    BYTE saved[768];
    unsigned int result = 0;
    long status;
    DWORD row;
    int i;

    cleanup_native_9e10();
    sprintf(path, "e:\\data\\%d.etv", movie);
    if (!host_05350(path))
        return 0;
    for (i = 0; i < 256; i++)
        host_palette_get_rgb_6810(i, &saved[i * 3], &saved[i * 3 + 1], &saved[i * 3 + 2]);
    host_03140(path, g_exe_79e440, &screen, &width, &height);
    g_exe_91c44c = 1;
    for (;;) {
        while (PeekMessageA(&message, g_fatal_owner_window, 0, 0, PM_REMOVE)) {
            TranslateMessage(&message);
            DispatchMessageA(&message);
        }
        if (g_exe_91c44c == -1) {
            g_exe_91c44c = 0;
            PostMessageA(g_fatal_owner_window, WM_CLOSE, 0, 0);
            break;
        }
        g_exe_ba0230 = 0;
        graphics_native_05a50();
        cleanup_native_6bb0();
        if (g_exe_ba0238 && !g_exe_ba0228) {
            status = host_037a0(&palette, host_0fb10(g_registry_config[14] ? 0x32c8 : 0,
                                                    g_registry_config[14] ? 0x32c8 : 0) << 16 >> 16);
            if (status == 0)
                break;
            if (palette) {
                for (i = 0; i < 256; i++)
                    graphics_native_06780(i, palette[i * 3], palette[i * 3 + 1], palette[i * 3 + 2]);
                graphics_native_069a0(0);
            }
            if (status > 0) {
                graphics_native_06ff0();
                if (g_exe_ba01f0 && g_exe_ba0210) {
                    if (g_exe_ba0214 == width) {
                        memcpy(g_exe_ba0210, screen, height * width);
                    } else {
                        for (row = 0; row < height; row++)
                            memcpy(g_exe_ba0210 + row * g_exe_ba0214, screen + width * row, width);
                    }
                    g_exe_43a590 = 1;
                }
                graphics_native_07140();
                graphics_native_06620();
            }
            if (g_exe_ba0238 == 1)
                g_exe_ba0238 = 0;
            cleanup_native_6bb0();
            graphics_native_05a50();
            host_warm_delivery_bcf0();
            result = host_01f60(trigger);
            if (result)
                break;
        } else {
            graphics_native_03770();
            WaitMessage();
        }
    }
    g_exe_91c44c = 0;
    if (host_03680())
        cleanup_native_6ec0(0);
    for (i = 0; i < 256; i++)
        graphics_native_06780(i, saved[i * 3], saved[i * 3 + 1], saved[i * 3 + 2]);
    graphics_native_069a0(1);
    return result;
}

void __cdecl host_05740(void)
{
    cleanup_native_ff40(1);
    host_service_1ff0();
}

/* Measured DWORD setter; original source name and parameter signedness unknown. */
extern DWORD g_startup_apply_guard_rva_51c450;

void __cdecl host_set_config_apply_guard_5750(DWORD value)
{
    g_startup_apply_guard_rva_51c450 = value;
}

void __cdecl host_05760(int level, const char *archive_name)
{
    char path[128];
    char name[128];
    char directory[128];
    char extension[128];
    BYTE palette[768];
    int handle;
    int i;

    if (archive_name != NULL) {
        handle = archive_open(archive_name, g_open_mode_rb);
        archive_seek(handle, 0x12, 0);
        archive_read(palette, 0x300, 1, handle);
        archive_close(handle);
        for (i = 0; i < 128; i++)
            graphics_native_06780(i, palette[i * 3 + 2], palette[i * 3 + 1], palette[i * 3]);
        graphics_native_069a0(1);
        return;
    }
    switch (level) {
    case -1: strcpy(path, "o:\\title\\cheat\\map_psx.pal"); break;
    case -2: strcpy(path, "o:\\title\\credits\\map_psx.pal"); break;
    case -3: strcpy(path, "o:\\title\\loadlev\\map_psx.pal"); break;
    case -4: strcpy(path, "o:\\title\\mainmenu\\map_psx.pal"); break;
    case -5: strcpy(path, "o:\\title\\pswd\\map_psx.pal"); break;
    case -6: strcpy(path, "o:\\title\\tally\\map_psx.pal"); break;
    case 1: strcpy(path, "o:\\training\\map_psx.bin"); break;
    case 3: strcpy(path, "o:\\forest\\map_psx.bin"); break;
    case 5: strcpy(path, "o:\\thebes\\map_psx.bin"); break;
    case 6: strcpy(path, "o:\\hydra\\map_psx.bin"); break;
    case 7: strcpy(path, "o:\\medusa\\map_psx.bin"); break;
    case 9: strcpy(path, "o:\\titans\\map_psx.bin"); break;
    case 11: strcpy(path, "o:\\vortex\\map_psx.bin"); break;
    case 10: strcpy(path, "o:\\torment\\map_psx.bin"); break;
    case 2: strcpy(path, "o:\\gauntlet\\map_psx.bin"); break;
    case 8: strcpy(path, "o:\\cyclops\\map_psx.bin"); break;
    default: return;
    }
    _splitpath(path, NULL, directory, name, extension);
    strcat(name, extension);
    if (directory[strlen(directory) - 1] == '\\')
        directory[strlen(directory) - 1] = 0;
    strcpy(name, path);
    name[strlen(name) - 3] = 0;
    strcat(name, "cif");
    host_068c0(name);
    graphics_native_069a0(1);
}

extern BYTE g_exe_91c454;
extern BYTE g_exe_91c458;
extern int g_exe_91c46c;

BYTE g_exe_436638 = 0xff;
BYTE g_exe_43663c = 0xff;
DWORD g_exe_436640 = 0xff;
BYTE g_exe_436644 = 0xff;
BYTE g_exe_436648 = 0xff;
BYTE g_exe_43664c = 0xff;
DWORD g_exe_436650 = 0xff;
extern void __cdecl cleanup_native_9d60(void);
extern void __cdecl host_cd_unpause_9db0(void);
extern void __cdecl host_cd_resume_9f60(void);
extern void __cdecl host_sound_pause_ffb0(void);
extern void __cdecl audio_native_10010(void);
extern void __cdecl host_sound_resume_10030(void);

void __cdecl graphics_native_05a50(void)
{
    HWND window = g_fatal_owner_window;
    if (window == 0)
        return;

    if ((DWORD)g_exe_436638 == (DWORD)g_exe_ba0238 &&
        (DWORD)g_exe_43663c == (DWORD)(signed char)g_exe_ba0228 &&
        g_exe_436640 == g_exe_ba0230 &&
        g_exe_436644 == g_host_input_gate_rva_03a594 &&
        g_exe_436648 == g_registry_config[14] &&
        g_exe_43664c == g_registry_config[13] &&
        g_exe_436650 == (*(DWORD *)(g_registry_config + 16)))
        return;

    if (g_exe_ba0230 != 0) {
        g_host_input_pending_rva_7a0234 = 1;
        g_exe_91c46c = 1;
    }

    if (g_exe_ba0238 >= 2 && (signed char)g_exe_ba0228 == 0 && g_exe_ba0230 == 0) {
        SetWindowTextA(window, g_host_input_gate_rva_03a594 != 0 ?
                       "Disney\222s Hercules" : "Disney\222s Hercules - Demo Mode");

        if (g_exe_91c458 != 0 || g_registry_config[14] != g_exe_436648) {
            g_exe_91c458 = 0;
            if (g_registry_config[14] != 0)
                host_sound_resume_10030();
            else
                audio_native_10010();
        }

        if (g_exe_91c454 != 0 || g_registry_config[13] != g_exe_43664c) {
            g_exe_91c454 = 0;
            if (g_registry_config[13] != 0)
                host_cd_resume_9f60();
            else
                host_cd_unpause_9db0();
        }
    } else {
        SetWindowTextA(window, "Disney\222s Hercules - Waiting");
        cleanup_native_6ec0(0);
        graphics_native_03770();

        if (g_exe_ba0230 != 0) {
            g_exe_91c458 = 1;
            host_sound_pause_ffb0();
        }

        if (g_exe_ba0238 < 2 || g_exe_ba0228 != 0) {
            g_exe_91c454 = 1;
            cleanup_native_9d60();
        }
    }

    g_exe_436638 = (BYTE)g_exe_ba0238;
    g_exe_43663c = (BYTE)g_exe_ba0228;
    g_exe_436640 = g_exe_ba0230;
    g_exe_436644 = g_host_input_gate_rva_03a594;
    g_exe_436648 = g_registry_config[14];
    g_exe_43664c = g_registry_config[13];
    g_exe_436650 = (*(DWORD *)(g_registry_config + 16));
}

/* Uninitialized: VC5 orders these three, the CD statics and the local static of 0x5350 by identifier hash. */
char g_dll_name[1024];
jmp_buf host_jmp_buf;
char engine_error[1028];

extern void __cdecl archive_fatal(const char *message);

/* Each read below re-reads the handle from memory in the original (0x405c20, 0x405c34,
 * 0x405c80, 0x405c89), including straight after the LoadLibraryA store.  The qualifier is
 * per access (owner ruling 2026-10-31): the global itself stays non-volatile, and no other
 * function reads it. */
#define HOST_ENGINE_MODULE_RELOAD() (*(volatile HMODULE *)&g_host_engine_module_91c468)

void __cdecl host_engine_resolve(void)
{
    unsigned int index;

    g_host_engine_gate_91c460 = 0;
    if (HOST_ENGINE_MODULE_RELOAD() != 0) {
        FreeLibrary(HOST_ENGINE_MODULE_RELOAD());
        g_host_engine_module_91c468 = 0;
    }

    index = strlen(g_dll_name);
    while (g_dll_name[index] != '\\')
        --index;

    g_host_engine_module_91c468 = LoadLibraryA(g_dll_name + index + 1);
    if (HOST_ENGINE_MODULE_RELOAD() != 0) {
        g_host_engine_entry_91c45c = GetProcAddress(
            HOST_ENGINE_MODULE_RELOAD(), "PC_DLLEngineMain");
        if (g_host_engine_entry_91c45c != 0)
            return;
    }

    sprintf(engine_error, "\"%s\"", g_dll_name);
    archive_fatal(engine_error);
}

void __cdecl host_engine_select(const char *prefix, const char *suffix)
{
    char filename[256];
    const char *replacement;

    if (prefix != 0 && suffix != 0) {
        sprintf(g_dll_name, "%s%s", prefix, suffix);
        _splitpath(g_dll_name, 0, 0, filename, 0);

        if (stricmp(filename, "TITLE") == 0) {
            replacement = "m:\\pc\\title\\release\\title.dll";
            strcpy(g_dll_name, replacement);
        }
        if (stricmp(filename, "ENGINE1") == 0) {
            replacement = "m:\\pc\\eng1\\release\\eng1.dll";
            strcpy(g_dll_name, replacement);
        }
        if (stricmp(filename, "ENGINE3") == 0) {
            replacement = "m:\\pc\\eng3\\release\\eng3.dll";
            strcpy(g_dll_name, replacement);
        }
    } else {
        g_dll_name[0] = '\0';
    }

    if (g_host_engine_selector_91c464 != 0) {
        g_host_engine_gate_91c460 = 1;
        longjmp(host_jmp_buf, 0);
    } else {
        host_engine_resolve();
    }
}

/* Measured direct callees; unresolved service bodies retain address labels. */
extern void __cdecl host_set_config_apply_guard_5750(DWORD);
extern void __cdecl host_registry_read_config(void);
extern void __cdecl archive_initialize(void);
extern void __cdecl host_service_72a0(void);
extern void __cdecl host_input_initialize_7bb0(void);
extern void __cdecl host_service_a0b0(void);
extern void __cdecl host_service_fdf0(void);
extern void __cdecl cleanup_native_4ac0(void);
extern void __cdecl host_normal_exit_104d0(void);
extern BYTE g_host_input_gate_rva_03a594;

void __cdecl host_startup_5e10(void)
{
    BYTE gate;
    timeBeginPeriod(1);
    host_set_config_apply_guard_5750(0);
    host_registry_read_config();
    archive_initialize();
    host_service_72a0();
    host_input_initialize_7bb0();
    host_service_a0b0();
    host_service_fdf0();
    host_service_1ff0();
    g_startup_apply_guard_rva_51c450 = 1;
    cleanup_native_4ac0();
    gate = g_host_input_gate_rva_03a594;
    g_startup_apply_guard_rva_51c450 = 0;
    if (gate == 0) {
        MessageBoxA(g_fatal_owner_window,
            "You cannot play Hercules without the CD in the drive.\n"
            "The game will now exit.", "Hercules Notice", MB_ICONERROR);
        host_normal_exit_104d0();
    }
    cleanup_native_6ec0(1);
}

/* Offset labels identify observed direct callees; their original names and
   translation-unit ownership remain unproved. */
extern void __cdecl cleanup_native_4da0(void);
extern void __cdecl cleanup_native_ff70(void);
extern void __cdecl cleanup_native_a120(void);
extern void __cdecl empty_host_callback(void);
extern void __cdecl cleanup_native_74c0(void);
extern void __cdecl archive_shutdown(void);

void __cdecl fatal_shutdown_chain(void)
{
    timeEndPeriod(1);
    cleanup_native_4da0();
    cleanup_native_ff70();
    cleanup_native_a120();
    empty_host_callback();
    cleanup_native_74c0();
    archive_shutdown();
}

/* Address-labelled external views: source-table cell at RVA 0x365a0 and
 * status byte at RVA 0x7a01fc. Their original aggregate/source declarations
 * and semantic names remain unproved. */
extern void *g_host_engine_source_table_cell_365a0;
extern BYTE g_host_engine_call_flag_7a01fc;

typedef void (__cdecl *HostEngineMainCandidate)(void *, int);

void __cdecl host_engine_dispatch_5ec0(void)
{
    HostEngineMainCandidate entry;

    g_host_engine_selector_91c464 = 1;
    (void)setjmp(host_jmp_buf);

    if (g_host_engine_gate_91c460 != 0)
        host_engine_resolve();

    entry = (HostEngineMainCandidate)g_host_engine_entry_91c45c;
    if (entry != 0)
        entry(g_host_engine_source_table_cell_365a0,
              g_host_engine_call_flag_7a01fc);

    g_host_engine_selector_91c464 = 0;
}
extern LONG g_exe_cell_91c470;
extern DWORD g_exe_cell_91c474;
extern void __cdecl host_timing_service_409cd0(void);

void __cdecl host_timing_dispatch_5f20(void)
{
    DWORD now;
    DWORD previous;
    int iteration;

    host_timing_service_409cd0();
    now = timeGetTime();
    previous = g_exe_cell_91c474;

    if (previous == 0 || g_exe_91c46c != 0) {
        g_exe_91c46c = 0;
        previous = now;
        g_exe_cell_91c470 = 0;
    }

    g_exe_cell_91c470 += (LONG)(now - previous);
    g_exe_cell_91c474 = now;
    if (g_exe_cell_91c470 > 0x42)
        g_exe_cell_91c470 = 0x42;
    if (g_exe_cell_91c470 < -0x42)
        g_exe_cell_91c470 = -0x42;

    for (iteration = 0; iteration < 2; ++iteration) {
        if (g_exe_cell_91c470 < 0x21)
            break;
        g_host_engine_call_flag_7a01fc = 1;
        host_engine_dispatch_5ec0();
        g_exe_cell_91c470 -= 0x21;
    }

    g_host_engine_call_flag_7a01fc = 0;
    if (g_exe_cell_91c470 >= 0) {
        g_exe_cell_91c470 -= 0x21;
        host_engine_dispatch_5ec0();
    }
}
}
/* @zero-storage begin: this object's zero storage in original address order.
 * Explicit zero initializers keep definition order in VC5's .bss; names are provisional. */
extern "C" {
int g_exe_91c44c = 0;                                                    /* 51c44c */
DWORD g_startup_apply_guard_rva_51c450 = 0;                              /* 51c450 */
BYTE g_exe_91c454 = 0;                                                   /* 51c454 */
BYTE g_exe_91c458 = 0;                                                   /* 51c458 */
FARPROC g_host_engine_entry_91c45c = 0;                                  /* 51c45c */
DWORD g_host_engine_gate_91c460 = 0;                                     /* 51c460 */
DWORD g_host_engine_selector_91c464 = 0;                                 /* 51c464 */
HMODULE g_host_engine_module_91c468 = 0;                                 /* 51c468 */
int g_exe_91c46c = 0;                                                    /* 51c46c */
LONG g_exe_cell_91c470 = 0;                                              /* 51c470 */
DWORD g_exe_cell_91c474 = 0;                                             /* 51c474 */
/* Placeholder of unknown meaning, not a recovered variable: no instruction and no data of HERCULES.EXE refers to these
 * bytes. Alignment does not explain them: the next object starts with a dword at 51c480, which would follow at 51c478.
 * Without them every later cell lies too low. */
DWORD g_unreferenced_51c478[2] = {0};                                    /* 51c478, 8 bytes, see above */
}
/* @zero-storage end */
