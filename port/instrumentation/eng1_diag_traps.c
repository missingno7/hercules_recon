#include "eng1_probe_driver.h"
#include "../../src/eng1/actor_region.h"
#include <dbghelp.h>

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

enum { data_prefix = 4096, data_stride = 4096 + 65536 };
#define GAP_STATUS_BASE 0xe1010000UL

static const struct Gap {
    const char *name;
    unsigned int id;
    bool data;
} gaps[] = {
#include "eng1_gaps.inc"
};

extern unsigned char eng1_gap_data_begin[], eng1_gap_data_end[];
static HANDLE process;
static bool symbols_ready;

extern Actor *g_normal_actor_pool;
extern long g_player_cruise_707e8;
extern long g_camera_x_70ca0;

__declspec(dllexport) bool __cdecl eng1_diag_training_state(Eng1TrainingState *state)
{
    /* ENG1 0x374c0 selects the pool's first actor as the player. Read the
     * integral actor view and camera cell used by camera.c (0x2fb70). */
    const Actor *actor = g_normal_actor_pool;
    if (!actor)
        return false;
    *state = (Eng1TrainingState){
        actor->x, actor->y, actor->z, actor->mode, actor->state, actor->sprite,
        actor->hits, g_player_cruise_707e8, g_camera_x_70ca0
    };
    return true;
}

static void json_string(const char *text)
{
    const unsigned char *p = (const unsigned char *)text;
    putchar('"');
    for (; *p; ++p) {
        if (*p == '\\' || *p == '"')
            putchar('\\');
        if (*p < 32 || *p > 126)
            printf("\\u%04x", (unsigned int)*p);
        else
            putchar(*p);
    }
    putchar('"');
}

static void print_caller(uintptr_t address)
{
    union {
        SYMBOL_INFO symbol;
        unsigned char bytes[sizeof(SYMBOL_INFO) + MAX_SYM_NAME];
    } buffer = {0};
    IMAGEHLP_LINE64 line = {sizeof(line)};
    MEMORY_BASIC_INFORMATION memory;
    DWORD line_displacement;
    DWORD64 displacement;
    SYMBOL_INFO *symbol = &buffer.symbol;

    /* Return addresses point just after calls. A data fault uses the actual
     * instruction address and has no return-PC adjustment. */
    fputs("\"caller\":{", stdout);
    symbol->SizeOfStruct = sizeof(*symbol);
    symbol->MaxNameLen = MAX_SYM_NAME;
    if (symbols_ready && SymFromAddr(process, address, &displacement, symbol)) {
        fputs("\"name\":", stdout);
        json_string(symbol->Name);
    } else {
        fputs("\"name\":null", stdout);
    }
    if (VirtualQuery((void *)address, &memory, sizeof(memory)))
        printf(",\"probe_image_rva\":\"0x%08lx\"", (unsigned long)(address - (uintptr_t)memory.AllocationBase));
    if (symbols_ready && SymGetLineFromAddr64(process, address, &line_displacement, &line)) {
        fputs(",\"source\":", stdout);
        json_string(line.FileName);
        printf(",\"line\":%lu", line.LineNumber);
    }
    putchar('}');
}

static _Noreturn void stop_at_gap(const struct Gap *gap, uintptr_t caller, bool data,
                                  const char *access, long offset)
{
    DWORD status = GAP_STATUS_BASE + gap->id;
    printf("{\"eng1_missing\":{\"name\":\"%s\",\"kind\":\"%s\",\"first_reach_order\":1,\"status\":%lu,",
           gap->name, data ? "data" : "function", status);
    print_caller(caller);
    if (access)
        printf(",\"access\":\"%s\",\"symbol_offset\":%ld", access, offset);
    puts("}}");
    fflush(stdout);
    ExitProcess(status);
}

_Noreturn void __cdecl eng1_gap_abort_function(unsigned int id, const void *return_address)
{
    size_t i;
    for (i = 0; i < sizeof(gaps) / sizeof(*gaps); ++i) {
        if (gaps[i].id == id)
            stop_at_gap(&gaps[i], (uintptr_t)return_address - 1, false, NULL, 0);
    }
    fputs("ENG1 diagnostic trap has an invalid symbol ID\n", stderr);
    ExitProcess(1);
}

static LONG WINAPI on_data_access(EXCEPTION_POINTERS *exception)
{
    const EXCEPTION_RECORD *record = exception->ExceptionRecord;
    uintptr_t begin = (uintptr_t)eng1_gap_data_begin;
    uintptr_t end = (uintptr_t)eng1_gap_data_end;
    uintptr_t address = record->ExceptionInformation[1];
    size_t index, i;
    ULONG_PTR mode;
    uintptr_t caller;

    if (record->ExceptionCode != EXCEPTION_ACCESS_VIOLATION || record->NumberParameters < 2 ||
        address < begin || address >= end)
        return EXCEPTION_CONTINUE_SEARCH;
    index = (address - begin) / data_stride;
    mode = record->ExceptionInformation[0];
    caller = (uintptr_t)record->ExceptionAddress;
    if (mode == 8) {
        uintptr_t return_address;
        /* A code address stored in a table looks like data to the linker.
         * On attempted execution, the x86 call has pushed its return PC. */
        if (ReadProcessMemory(process, (void *)(uintptr_t)exception->ContextRecord->Esp,
                              &return_address, sizeof(return_address), NULL) && return_address)
            caller = return_address - 1;
    }
    for (i = 0; i < sizeof(gaps) / sizeof(*gaps); ++i) {
        if (gaps[i].data && index-- == 0)
            stop_at_gap(&gaps[i], caller, mode != 8,
                        mode == 0 ? "read" : mode == 1 ? "write" : "execute",
                        (long)((address - begin) % data_stride) - data_prefix);
    }
    return EXCEPTION_CONTINUE_SEARCH;
}

__declspec(dllexport) bool __cdecl eng1_diag_arm(void)
{
    uintptr_t begin = (uintptr_t)eng1_gap_data_begin;
    uintptr_t end = (uintptr_t)eng1_gap_data_end;
    SYSTEM_INFO system;
    DWORD previous;
    PVOID handler;
    size_t data_count = 0, i;

    GetSystemInfo(&system);
    for (i = 0; i < sizeof(gaps) / sizeof(*gaps); ++i)
        data_count += gaps[i].data;
    if (system.dwPageSize != data_prefix || begin % data_prefix || end < begin ||
        end - begin != data_count * data_stride)
        return false;
    process = GetCurrentProcess();
    SymSetOptions(SYMOPT_UNDNAME | SYMOPT_LOAD_LINES | SYMOPT_DEFERRED_LOADS | SYMOPT_FAIL_CRITICAL_ERRORS);
    symbols_ready = SymInitialize(process, ".", TRUE) != 0;
    handler = AddVectoredExceptionHandler(1, on_data_access);
    if (!handler)
        return false;
    if (end != begin && !VirtualProtect((void *)begin, end - begin, PAGE_NOACCESS, &previous)) {
        RemoveVectoredExceptionHandler(handler);
        return false;
    }
    printf("{\"eng1_traps_armed\":{\"functions\":%u,\"data\":%u}}\n",
           (unsigned int)(sizeof(gaps) / sizeof(*gaps) - data_count), (unsigned int)data_count);
    return true;
}

__declspec(dllexport) void __cdecl eng1_diag_log_slot(unsigned int slot, const void *return_address)
{
    printf("{\"eng1_host_call\":{\"slot\":%u,\"offset\":\"0x%03x\",", slot, slot * 4);
    print_caller((uintptr_t)return_address - 1);
    puts("}}");
}
