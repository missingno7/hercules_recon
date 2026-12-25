/* HERCULES.EXE original object 0x4a30..0x4e10: registry configuration
 * One unit from host_config_readers.c, host_config_helpers.c, cleanup_registry.c, host_registry_04b10.c,
 * host_restart_selector.c, host_packed_code.c and the storage files of its cells. The order of functions, initialized
 * data and zero storage is the original's; names are working names. */
#include <windows.h>
#include <winreg.h>
#include "../shared/engine_interface.h"

extern BYTE g_registry_config[72];             /* accessed prefix of the registry record */
extern BYTE g_exe_b9e458[];
extern EngineInterface g_host_engine_interface;
extern DWORD g_config_default_values_rva_36158[9];
extern DWORD g_startup_apply_guard_rva_51c450;
extern int g_restart_level_rva_215c90;
extern DWORD __cdecl cleanup_native_4cc0(void);
extern void __cdecl cleanup_native_4be0(void);
extern void __cdecl cleanup_native_7aa0(void);
extern void __cdecl cleanup_native_4ac0(void);
extern void __cdecl audio_native_fdd0(unsigned short first,
                                      unsigned short second);
extern void __cdecl cleanup_native_1fb0(int value);
extern void __cdecl cleanup_native_1fd0(int value);
extern int __cdecl cleanup_native_1fe0(void);

int __cdecl host_registry_read_path(void)
{
    HKEY key = (HKEY)0;
    DWORD bytes = 0x400;

    if (RegOpenKeyExA((HKEY)0x80000002, "Software\\Disney Interactive\\Hercules\\1.00", 0, 0x20019, &key) != 0)
        return 0;
    if (RegQueryValueExA(key, "Path", 0, 0,
                         g_exe_b9e458, &bytes) != 0)
        return 0;
    RegCloseKey(key);
    return SetCurrentDirectoryA((LPCSTR)g_exe_b9e458) != 0;
}

void __cdecl cleanup_native_4ac0(void)
{
    audio_native_fdd0((unsigned short)*(DWORD *)(g_registry_config + 0x10),
                      (unsigned short)*(DWORD *)(g_registry_config + 0x10));
    if (g_startup_apply_guard_rva_51c450 != 0) {
        cleanup_native_1fb0(*(DWORD *)(g_registry_config + 0x18));
        cleanup_native_1fd0(g_registry_config[0x0c]);
    }
}

void __cdecl cleanup_native_4b00(void)
{
    g_registry_config[12] = (BYTE)cleanup_native_1fe0();
}

void __cdecl host_04b10(int level, int index)
{
    for (; index >= 0; --index) {
        if (level > g_registry_config[4 + index])
            g_registry_config[4 + index] = (BYTE)level;
    }
    if (g_registry_config[4] > 9)
        g_registry_config[4] = 9;
}

int cleanup_native_4b50(int level)
{
    if (level != -1) {
        if (level == -2) {
            DWORD packed = g_restart_level_rva_215c90;
            packed = (packed << 8) | (BYTE)*(DWORD*)(g_registry_config+12);
            packed = (packed << 8) | *(DWORD*)(g_registry_config+24);
            return packed;
        }
        if (level == 0) {
            g_restart_level_rva_215c90 = 0;
            return 0;
        }
        g_restart_level_rva_215c90 = level > g_registry_config[4+(BYTE)*(DWORD*)(g_registry_config+12)] ? 0 : level;
    }
    return g_restart_level_rva_215c90;
}

long __cdecl host_packed_code_04bc0(long value)
{
    if (value != -1) {
        *(long *)(g_registry_config + 8) = value;
        return value;
    }

    value = *(long *)(g_registry_config + 8);
    g_registry_config[12] = (unsigned char)(value >> 8);
    return value;
}

void __cdecl cleanup_native_4be0(void)
{
    DWORD i;

    for (i = 0; i < 18; ++i)
        ((DWORD *)g_registry_config)[i] = 0;

    *(unsigned short *)(g_registry_config + 0x1c) = (unsigned short)g_config_default_values_rva_36158[0];
    *(unsigned short *)(g_registry_config + 0x1e) = (unsigned short)g_config_default_values_rva_36158[1];
    *(unsigned short *)(g_registry_config + 0x20) = (unsigned short)g_config_default_values_rva_36158[2];
    *(unsigned short *)(g_registry_config + 0x22) = (unsigned short)g_config_default_values_rva_36158[3];
    *(unsigned short *)(g_registry_config + 0x24) = (unsigned short)g_config_default_values_rva_36158[4];
    *(unsigned short *)(g_registry_config + 0x26) = (unsigned short)g_config_default_values_rva_36158[5];
    *(unsigned short *)(g_registry_config + 0x28) = (unsigned short)g_config_default_values_rva_36158[6];
    *(unsigned short *)(g_registry_config + 0x2a) = (unsigned short)g_config_default_values_rva_36158[7];
    *(unsigned short *)(g_registry_config + 0x2c) = (unsigned short)g_config_default_values_rva_36158[8];
    g_registry_config[0x0d] = 1;
    g_registry_config[0x0e] = 1;
    *(DWORD *)(g_registry_config + 0x10) = 0x00003fff;
    g_registry_config[0x14] = 1;
    *(unsigned short *)(g_registry_config + 0x16) = 0xffff;
    *(DWORD *)(g_registry_config + 0x18) = 3;
    g_registry_config[0x0c] = 1;
    g_registry_config[0x06] = 1;
    g_registry_config[0x05] = 1;
    g_registry_config[0x04] = 1;
    *(DWORD *)(g_registry_config + 0x08) = 0x00010103;

    cleanup_native_4ac0();
}

DWORD __cdecl cleanup_native_4cc0(void)
{
    DWORD sum = 0x94375494;
    DWORD offset;
    for (offset = 4; offset < 0x44; ++offset)
        sum += *(DWORD *)(g_registry_config + offset);
    return sum;
}

void __cdecl host_registry_read_config(void)
{
    HKEY key = (HKEY)0;
    DWORD bytes;
    DWORD checksum;

    RegOpenKeyExA((HKEY)0x80000002, "Software\\Disney Interactive\\Hercules\\1.00", 0, 0x20019, &key);
    if (key != (HKEY)0) {
        bytes = 0x48;
        if (RegQueryValueExA(key, "Config", 0, 0,
                             g_registry_config, &bytes) == 0 && bytes == 0x48) {
            RegCloseKey(key);
            checksum = cleanup_native_4cc0();
            if ((*(DWORD *)g_registry_config == checksum ||
                 *(DWORD *)g_registry_config == (DWORD)-1) &&
                *(LONG *)(g_registry_config + 0x18) >= 2 &&
                *(LONG *)(g_registry_config + 0x18) <= 4 &&
                g_registry_config[0x0c] <= 2) {
                cleanup_native_7aa0();
                cleanup_native_4ac0();
                return;
            }
        }
    }
    if (key != (HKEY)0)
        RegCloseKey(key);
    cleanup_native_4be0();
    cleanup_native_7aa0();
    cleanup_native_4ac0();
}

void __cdecl cleanup_native_4da0(void)
{
    HKEY key = 0;
    DWORD disposition;

    cleanup_native_4b00();
    *(DWORD *)g_registry_config = cleanup_native_4cc0();
    RegCreateKeyExA((HKEY)0x80000002, "Software\\Disney Interactive\\Hercules\\1.00", 0, 0, 0, 0x20006, 0,
                    &key, &disposition);
    if (key != 0) {
        RegSetValueExA(key, "Config", 0, 3, g_registry_config, 0x48);
        RegCloseKey(key);
    }
}
/* @data begin: initialized variables of this object in original address order. */
DWORD g_config_default_values_rva_36158[9] = {
    0x26, 0x28, 0x25, 0x27, 0x58, 0x5a, 0x43, 0x44, 0x53
};
/* @data end */
/* @zero-storage begin: this object's zero storage in original address order.
 * Explicit zero initializers keep definition order in VC5's .bss; names are provisional. */
int g_restart_level_rva_215c90 = 0;                                      /* 215c90 */
/* @zero-storage end */
