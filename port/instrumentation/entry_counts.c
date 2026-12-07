/* Diagnostic-only per-function entry counters for the gameplay differential.
 *
 * Linked only into the diagnostic engine DLLs of a build configured with
 * HERCULES_BUILD_ENTRY_COUNTS=ON. That option compiles the engine archive
 * objects with MSVC /Gh, which makes every compiled engine function call
 * _penter as its first instruction. This file is compiled without /Gh.
 * _penter preserves every register and EFLAGS and only increments a private
 * counter indexed by its return address (function entry + 5). Game state is
 * never read or written. Release hosts and VC5 builds never contain it.
 *
 * When HERCULES_ENTRY_COUNTS names a directory, the counters are written at
 * module unload (CRT atexit of this DLL) as "<module>_<pid>_<load>.txt" with
 * the module's preferred and actual bases and one "rva count" line per
 * nonzero entry (rva of the function entry). */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

#ifndef HERCULES_ENTRY_COUNTS_MODULE
#define HERCULES_ENTRY_COUNTS_MODULE "engine"
#endif

enum { ENTRY_SPAN = 0x100000 };
extern IMAGE_DOS_HEADER __ImageBase;
static unsigned long entry_counts[ENTRY_SPAN];

__declspec(naked) void __cdecl _penter(void)
{
    __asm {
        pushfd
        push eax
        mov eax, [esp + 8]
        sub eax, offset __ImageBase
        cmp eax, ENTRY_SPAN
        jae skip
        inc dword ptr [entry_counts + eax * 4]
    skip:
        pop eax
        popfd
        ret
    }
}

static void write_entry_counts(void)
{
    char path[MAX_PATH];
    const char *directory = getenv("HERCULES_ENTRY_COUNTS");
    const IMAGE_NT_HEADERS *nt;
    FILE *out;
    unsigned long index, sequence;
    if (!directory || !*directory)
        return;
    nt = (const IMAGE_NT_HEADERS *)((const char *)&__ImageBase + __ImageBase.e_lfanew);
    for (sequence = 0; sequence < 100000; ++sequence) {
        snprintf(path, sizeof(path), "%s\\%s_%lu_%05lu.txt", directory, HERCULES_ENTRY_COUNTS_MODULE,
                 (unsigned long)GetCurrentProcessId(), sequence);
        if (GetFileAttributesA(path) == INVALID_FILE_ATTRIBUTES)
            break;
    }
    out = fopen(path, "w");
    if (!out)
        return;
    fprintf(out, "module %s preferred_base 0x%08lx actual_base 0x%08lx\n", HERCULES_ENTRY_COUNTS_MODULE,
            (unsigned long)nt->OptionalHeader.ImageBase, (unsigned long)(ULONG_PTR)&__ImageBase);
    for (index = 5; index < ENTRY_SPAN; ++index)
        if (entry_counts[index])
            fprintf(out, "0x%lx %lu\n", index - 5, entry_counts[index]);
    fclose(out);
}

static void __cdecl register_entry_counts(void)
{
    atexit(write_entry_counts);
}

#pragma section(".CRT$XCU", read)
__declspec(allocate(".CRT$XCU")) static void(__cdecl *const entry_counts_initializer)(void) = register_entry_counts;
