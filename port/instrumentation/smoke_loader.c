/* Compile the canonical resolver with platform leaves restricted to source DLLs.
 * Its FreeLibrary-before-LoadLibrary order and entry lookup remain unchanged. */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "smoke_loader.h"
#include "eng1_probe_driver.h"
#include "../cpu_video.h"
#include "../../src/pc/host_engine_cells.h"

extern bool register_packet_image(void *module);
static HMODULE title_image;

static void fail(const char *message)
{
    fprintf(stderr, "SMOKE loader: %s (Win32 %lu)\n", message, GetLastError());
    exit(1);
}

static void image_regions(HMODULE module, bool add)
{
    unsigned char *image = (unsigned char *)module;
    IMAGE_NT_HEADERS *pe = (IMAGE_NT_HEADERS *)(image + ((IMAGE_DOS_HEADER *)image)->e_lfanew);
    IMAGE_SECTION_HEADER *section = IMAGE_FIRST_SECTION(pe);
    unsigned int i;
    if (add) {
        if (!register_packet_image(module)) fail("packet region registration failed");
        return;
    }
    for (i = 0; i < pe->FileHeader.NumberOfSections; ++i)
        if (section[i].Characteristics & IMAGE_SCN_MEM_WRITE)
            cpu_video_remove_region(image + section[i].VirtualAddress);
}

static void preflight_source_file(const char *path)
{
    /* A data/resource mapping runs no entrypoint or TLS callbacks. Reject a
     * misplaced original DLL before any executable LoadLibrary operation. */
    HMODULE mapping = LoadLibraryExA(path, NULL, LOAD_LIBRARY_AS_DATAFILE_EXCLUSIVE | LOAD_LIBRARY_AS_IMAGE_RESOURCE);
    unsigned char *image = (unsigned char *)((ULONG_PTR)mapping & ~(ULONG_PTR)3);
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)image;
    IMAGE_NT_HEADERS *pe;
    IMAGE_EXPORT_DIRECTORY *exports;
    DWORD *names, *functions;
    WORD *ordinals;
    DWORD i;
    bool found = false;
    if (!mapping) fail("cannot map source DLL for non-executing preflight");
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) fail("invalid source DLL header");
    pe = (IMAGE_NT_HEADERS *)(image + dos->e_lfanew);
    if (pe->Signature != IMAGE_NT_SIGNATURE || pe->OptionalHeader.Magic != IMAGE_NT_OPTIONAL_HDR32_MAGIC ||
        !pe->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXPORT].VirtualAddress)
        fail("source DLL has no i386 export directory");
    exports = (IMAGE_EXPORT_DIRECTORY *)(image + pe->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXPORT].VirtualAddress);
    names = (DWORD *)(image + exports->AddressOfNames);
    functions = (DWORD *)(image + exports->AddressOfFunctions);
    ordinals = (WORD *)(image + exports->AddressOfNameOrdinals);
    for (i = 0; i < exports->NumberOfNames; ++i) {
        if (!strcmp((const char *)image + names[i], "hercules_source_build_marker") &&
            ordinals[i] < exports->NumberOfFunctions &&
            !strcmp((const char *)image + functions[ordinals[i]], "hercules-source-smoke-v1"))
            found = true;
    }
    FreeLibrary(mapping);
    if (!found) fail("source-build marker absent in non-executing file preflight");
}

static BOOL WINAPI smoke_free_library(HMODULE module)
{
    char name[MAX_PATH];
    if (!GetModuleFileNameA(module, name, sizeof(name))) fail("cannot name unloading image");
    eng1_probe_detach();
    title_image = NULL;
    image_regions(module, false);
    if (!FreeLibrary(module)) fail("FreeLibrary failed");
    /* No observer, exception handler or loader reference may retain the DLL. */
    if (GetModuleHandleA(name)) fail("source DLL still resident after FreeLibrary");
    puts("{\"smoke_unloaded\":true}");
    return TRUE;
}

static HMODULE WINAPI smoke_load_library(LPCSTR basename)
{
    char executable[MAX_PATH], expected[MAX_PATH], actual[MAX_PATH];
    char *slash;
    HMODULE module;
    const char *marker;
    DWORD length;
    if (_stricmp(basename, "title.dll") && _stricmp(basename, "eng1.dll") && _stricmp(basename, "eng3.dll"))
        fail("refusing a module outside the source smoke allowlist");
    length = GetModuleFileNameA(NULL, executable, sizeof(executable));
    if (!length || length >= sizeof(executable)) fail("host filename is too long");
    slash = strrchr(executable, '\\');
    if (!slash) fail("host filename has no directory");
    slash[1] = 0;
    if (strlen(executable) + strlen(basename) >= sizeof(expected)) fail("module path is too long");
    strcpy(expected, executable);
    strcat(expected, basename);
    preflight_source_file(expected);
    /* Absolute path prevents any asset/current-directory fallback, including on failure. */
    module = LoadLibraryExA(expected, NULL, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!module) fail("cannot load source DLL beside smoke host");
    length = GetModuleFileNameA(module, actual, sizeof(actual));
    marker = (const char *)GetProcAddress(module, "hercules_source_build_marker");
    if (!length || length >= sizeof(actual) || _stricmp(actual, expected) ||
        !marker || strcmp(marker, "hercules-source-smoke-v1"))
        fail("loaded module path or source-build marker disagrees");
    title_image = _stricmp(basename, "title.dll") == 0 ? module : NULL;
    image_regions(module, true);
    printf("{\"smoke_loaded\":\"%s\",\"source_marker_verified\":true,\"host_directory_verified\":true}\n", basename);
    return module;
}

void *smoke_title_symbol(const char *name)
{
    FARPROC symbol = title_image ? GetProcAddress(title_image, name) : NULL;
    if (!symbol) fail("TITLE observation export unavailable");
    return (void *)symbol;
}

int smoke_title_loaded(void) { return title_image != NULL; }
void smoke_loader_shutdown(void)
{
    if (g_host_engine_module_91c468) {
        smoke_free_library(g_host_engine_module_91c468);
        g_host_engine_module_91c468 = NULL;
        g_host_engine_entry_91c45c = NULL;
    }
}

#define FreeLibrary smoke_free_library
#define LoadLibraryA smoke_load_library
#define host_engine_resolve smoke_canonical_resolve
#include "../../src/pc/host_engine_loader.c"
