#ifndef HERCULES_PORT_NATIVE_PROFILE_H
#define HERCULES_PORT_NATIVE_PROFILE_H

#include <stdbool.h>
#include <windows.h>

bool native_profile_configure(const char *directory, const char *assets);
LONG native_profile_open_key(HKEY root, LPCSTR path, DWORD options, REGSAM access, PHKEY result);
LONG native_profile_create_key(HKEY root, LPCSTR path, DWORD reserved, LPSTR class_name,
                               DWORD options, REGSAM access, LPSECURITY_ATTRIBUTES attributes,
                               PHKEY result, LPDWORD disposition);
LONG native_profile_query_value(HKEY key, LPCSTR name, LPDWORD reserved, LPDWORD type,
                                LPBYTE data, LPDWORD size);
LONG native_profile_set_value(HKEY key, LPCSTR name, DWORD reserved, DWORD type,
                              const BYTE *data, DWORD size);
LONG native_profile_close_key(HKEY key);

#endif
