#include "eng1_probe_driver.h"
#ifndef HERCULES_ENG3_DIAGNOSTIC
#include "../../src/eng1/actor_region.h"
#endif
#include <dbghelp.h>

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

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
static Eng1StopObserver stop_observer;
static bool reported_slots[250];
static unsigned int last_slot;
static uintptr_t last_return_address;

#ifndef HERCULES_ENG3_DIAGNOSTIC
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
#endif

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

static uintptr_t guard_caller(void)
{
    void *frames[32];
    unsigned short count = CaptureStackBackTrace(0, 32, frames, NULL);
    unsigned short i;
    union {
        SYMBOL_INFO symbol;
        unsigned char bytes[sizeof(SYMBOL_INFO) + MAX_SYM_NAME];
    } buffer = {0};
    DWORD64 displacement;
    if (!symbols_ready)
        return 0;
    buffer.symbol.SizeOfStruct = sizeof(buffer.symbol);
    buffer.symbol.MaxNameLen = MAX_SYM_NAME;
    for (i = 0; i + 1 < count; ++i) {
        if (SymFromAddr(process, (uintptr_t)frames[i] - 1, &displacement, &buffer.symbol) &&
            strcmp(buffer.symbol.Name, "eng1_incomplete_behavior") == 0)
            return (uintptr_t)frames[i + 1] - 1;
    }
    return 0;
}

static _Noreturn void stop_at_gap(const struct Gap *gap, uintptr_t caller, bool data,
                                  const char *access, long offset)
{
    DWORD status = GAP_STATUS_BASE + gap->id;
    printf("{\"eng1_missing\":{\"name\":\"%s\",\"kind\":\"%s\",\"first_reach_order\":1,\"status\":%lu,",
           gap->name, data ? "data" : "function", status);
#ifdef HERCULES_ENG3_DIAGNOSTIC
    fputs("\"module\":\"eng3\",", stdout);
#endif
    print_caller(caller);
    if (access)
        printf(",\"access\":\"%s\",\"symbol_offset\":%ld", access, offset);
    puts("}}");
    if (stop_observer)
        stop_observer();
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

    /* src/eng1/incomplete.c deliberately raises this application exception
     * on a measured source guard. Keep its failure status and avoid WER. */
    if (stop_observer && record->ExceptionCode == 0xe0484731UL && record->NumberParameters == 2) {
        printf("{\"eng1_source_guard\":{\"original_rva\":\"0x%lx\",",
               (unsigned long)record->ExceptionInformation[0]);
        print_caller(guard_caller());
        puts("}}");
        stop_observer();
        fflush(stdout);
        ExitProcess(record->ExceptionCode);
    }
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

static LONG WINAPI report_unhandled(EXCEPTION_POINTERS *exception)
{
    const EXCEPTION_RECORD *record = exception->ExceptionRecord;
    printf("{\"eng1_process_exception\":{\"code\":%lu,", record->ExceptionCode);
    print_caller((uintptr_t)record->ExceptionAddress);
    if (record->ExceptionCode == EXCEPTION_ACCESS_VIOLATION && record->NumberParameters >= 2 &&
        record->ExceptionInformation[1] < 65536)
        printf(",\"address\":\"0x%lx\"", (unsigned long)record->ExceptionInformation[1]);
    puts("}}");
    stop_observer();
    fflush(stdout);
    return EXCEPTION_EXECUTE_HANDLER;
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

static void report_slot(const char *event, unsigned int slot, uintptr_t return_address)
{
    printf("{\"%s\":{\"slot\":%u,\"offset\":\"0x%03x\",", event, slot, slot * 4);
    print_caller(return_address - 1);
    puts("}}");
}

__declspec(dllexport) void __cdecl eng1_diag_set_stop_observer(Eng1StopObserver observer)
{
    stop_observer = observer;
    if (observer) {
        SetErrorMode(SEM_NOGPFAULTERRORBOX | SEM_FAILCRITICALERRORS);
        SetUnhandledExceptionFilter(report_unhandled);
    }
}

__declspec(dllexport) void __cdecl eng1_diag_log_slot(unsigned int slot, const void *return_address)
{
    last_slot = slot;
    last_return_address = (uintptr_t)return_address;
    if (!stop_observer || !reported_slots[slot]) {
        reported_slots[slot] = true;
        report_slot("eng1_host_call", slot, last_return_address);
    }
}

__declspec(dllexport) void __cdecl eng1_diag_report_terminal_slot(void)
{
    if (last_return_address)
        report_slot("eng1_terminal_host_call", last_slot, last_return_address);
}
