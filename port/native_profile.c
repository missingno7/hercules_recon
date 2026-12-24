#include "native_profile.h"
#include <SDL3/SDL.h>
#include <wchar.h>

enum { config_bytes = 0x48 };
static wchar_t profile_directory[MAX_PATH];
static wchar_t config_path[MAX_PATH];
/* The key and value name of cleanup_registry.c and host_config_readers.c. */
static const char registry_key[] = "Software\\Disney Interactive\\Hercules\\1.00";
static const char registry_value_name[] = "Config";
extern _Noreturn void __cdecl archive_fatal(const char *message);

static bool resolve_directory(const char *path, wchar_t output[MAX_PATH])
{
    wchar_t wide[MAX_PATH];
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, -1, wide, MAX_PATH))
        return false;
    HANDLE directory = CreateFileW(wide, 0, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                                   NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, NULL);
    if (directory == INVALID_HANDLE_VALUE)
        return false;
    BY_HANDLE_FILE_INFORMATION info;
    DWORD length = GetFinalPathNameByHandleW(directory, output, MAX_PATH, FILE_NAME_NORMALIZED);
    bool valid = GetFileInformationByHandle(directory, &info) && (info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY);
    CloseHandle(directory);
    return valid && length && length < MAX_PATH;
}

static bool path_within(const wchar_t *path, const wchar_t *root)
{
    size_t length = wcslen(root);
    return _wcsnicmp(root, path, length) == 0 &&
           (root[length - 1] == L'\\' || path[length] == L'\\' || !path[length]);
}

bool native_profile_configure(const char *directory, const char *assets)
{
    wchar_t asset_directory[MAX_PATH];
    wchar_t checkout_assets[MAX_PATH];
    wchar_t resolved_profile[MAX_PATH];
    const wchar_t suffix[] = L"\\Config";
    if (!resolve_directory(assets, asset_directory) || !resolve_directory(directory, resolved_profile))
        return SDL_SetError("Cannot resolve the asset and profile directories");
    if (path_within(resolved_profile, asset_directory) ||
        (resolve_directory(HERCULES_CHECKOUT_ASSETS, checkout_assets) &&
         path_within(resolved_profile, checkout_assets)))
        return SDL_SetError("The profile directory is inside the read-only asset tree");
    size_t profile_length = wcslen(resolved_profile);
    if (profile_length + SDL_arraysize(suffix) > SDL_arraysize(config_path))
        return SDL_SetError("Profile path is too long");
    memcpy(profile_directory, resolved_profile, (profile_length + 1) * sizeof(wchar_t));
    memcpy(config_path, resolved_profile, profile_length * sizeof(wchar_t));
    memcpy(config_path + profile_length, suffix, sizeof(suffix));
    return true;
}

/* Only the canonical Hercules Config value is backed by this adapter. Each
 * operation opens and closes its file, so a key ticket holds no OS handle. */
static HKEY profile_key(void) { return (HKEY)config_path; }

LONG native_profile_open_key(HKEY root, LPCSTR path, DWORD options, REGSAM access, PHKEY result)
{
    (void)options;
    (void)access;
    if (root != HKEY_LOCAL_MACHINE || strcmp(path, registry_key) || !config_path[0]) {
        *result = NULL;
        return ERROR_FILE_NOT_FOUND;
    }
    *result = profile_key();
    return ERROR_SUCCESS;
}

LONG native_profile_create_key(HKEY root, LPCSTR path, DWORD reserved, LPSTR class_name,
                               DWORD options, REGSAM access, LPSECURITY_ATTRIBUTES attributes,
                               PHKEY result, LPDWORD disposition)
{
    (void)reserved;
    (void)class_name;
    (void)attributes;
    (void)disposition;
    return native_profile_open_key(root, path, options, access, result);
}

LONG native_profile_query_value(HKEY key, LPCSTR name, LPDWORD reserved, LPDWORD type,
                                LPBYTE data, LPDWORD size)
{
    (void)reserved;
    (void)type;
    if (key != profile_key() || strcmp(name, registry_value_name) || *size != config_bytes)
        return ERROR_INVALID_PARAMETER;
    HANDLE file = CreateFileW(config_path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_DELETE,
                              NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE)
        return (LONG)GetLastError();
    LARGE_INTEGER extent;
    DWORD read_bytes;
    bool loaded = GetFileSizeEx(file, &extent) && extent.QuadPart == config_bytes &&
                  ReadFile(file, data, config_bytes, &read_bytes, NULL) && read_bytes == config_bytes;
    CloseHandle(file);
    return loaded ? ERROR_SUCCESS : ERROR_INVALID_DATA;
}

LONG native_profile_set_value(HKEY key, LPCSTR name, DWORD reserved, DWORD type,
                              const BYTE *data, DWORD size)
{
    wchar_t temporary[MAX_PATH];
    (void)reserved;
    if (key != profile_key() || strcmp(name, registry_value_name) || type != REG_BINARY || size != config_bytes)
        return ERROR_INVALID_PARAMETER;
    if (!GetTempFileNameW(profile_directory, L"cfg", 0, temporary))
        archive_fatal("could not create the temporary profile Config file");
    HANDLE file = CreateFileW(temporary, GENERIC_WRITE, 0, NULL, TRUNCATE_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    DWORD written;
    bool saved = file != INVALID_HANDLE_VALUE && WriteFile(file, data, size, &written, NULL) &&
                 written == size && FlushFileBuffers(file);
    if (file != INVALID_HANDLE_VALUE)
        CloseHandle(file);
    if (!saved || !MoveFileExW(temporary, config_path, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
        DeleteFileW(temporary);
        archive_fatal("could not replace the profile Config file");
    }
    return ERROR_SUCCESS;
}

LONG native_profile_close_key(HKEY key)
{
    return key == profile_key() ? ERROR_SUCCESS : ERROR_INVALID_HANDLE;
}
