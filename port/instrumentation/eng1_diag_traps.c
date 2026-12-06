#include "eng1_probe_driver.h"
#ifndef HERCULES_ENG3_DIAGNOSTIC
#include "../../src/eng1/actor_region.h"
#endif
#include <dbghelp.h>

#include <stdbool.h>
#include <inttypes.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { data_prefix = 4096, data_stride = 4096 + 65536 };
#define GAP_STATUS_BASE 0xe1010000UL

static const struct Gap {
    const char *name;
    unsigned int id;
    bool data;
} gaps[] = {
#ifdef HERCULES_NO_LINK_GAPS
    {NULL, 0, false} /* C requires a nonempty array; GAP_COUNT excludes this row. */
#else
#include "eng1_gaps.inc"
#endif
};

#ifdef HERCULES_NO_LINK_GAPS
#define GAP_COUNT 0U
#define eng1_gap_data_begin ((unsigned char *)0)
#define eng1_gap_data_end ((unsigned char *)0)
#elif defined(HERCULES_ENG1_GAPS_EMPTY)
/* The audited link resolved every symbol; eng1_gaps.inc holds only the sentinel row. */
#define GAP_COUNT 0U
extern unsigned char eng1_gap_data_begin[], eng1_gap_data_end[];
#else
#define GAP_COUNT (sizeof(gaps) / sizeof(*gaps))
extern unsigned char eng1_gap_data_begin[], eng1_gap_data_end[];
#endif
static HANDLE process;
static bool symbols_ready;
static PVOID trap_handler;
static LPTOP_LEVEL_EXCEPTION_FILTER previous_filter;
static Eng1StopObserver stop_observer;
static bool reported_slots[250];
static unsigned long slot_counts[250];
static uint64_t slot_sequence = UINT64_C(14695981039346656037);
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

static void trace_actor(const char *pool, unsigned int id, const void *object,
                        unsigned int kind, long x, long y, long z, unsigned long flags)
{
    const unsigned char *prefix = (const unsigned char *)object;
    unsigned short sprite, state, cell;
    short screen[3];
    unsigned long render_flags;
    if (!kind || (x >> 16) < g_camera_x_70ca0 - 400 || (x >> 16) > g_camera_x_70ca0 + 500)
        return;
    /* Common sprite prefix read by ENG1 03CD0. It fits in all three pools. */
    memcpy(screen, prefix + 0x0c, sizeof(screen));
    memcpy(&sprite, prefix + offsetof(Actor, sprite), sizeof(sprite));
    memcpy(&state, prefix + offsetof(Actor, state), sizeof(state));
    memcpy(&render_flags, prefix + offsetof(Actor, render_flags), sizeof(render_flags));
    memcpy(&cell, prefix + 0x46, sizeof(cell));
    fprintf(stderr, "oracle actor %s %u kind=%04x xyz=%ld,%ld,%ld flags=%08lx sprite=%u"
                    " screen=%hd,%hd,%hd state=%u resource=%u mode=%u cell=%04x render=%08lx\n",
            pool, id, kind, x, y, z, flags, (unsigned)sprite, screen[0], screen[1], screen[2],
            (unsigned)state, (unsigned)prefix[0x22], (unsigned)prefix[0x23], (unsigned)cell, render_flags);
}

__declspec(dllexport) void __cdecl eng1_diag_trace_actors(unsigned long tick)
{
    fprintf(stderr, "oracle actors tick=%lu camera_x=%ld\n", tick, g_camera_x_70ca0);
    for (unsigned int i = g_configuration_word_71378; i < g_configuration_word_713a8; ++i) {
        const Actor *actor = &g_normal_actor_pool[i];
        trace_actor("normal", i, actor, actor->kind, actor->x, actor->y, actor->z, actor->flags);
    }
    for (unsigned int i = g_configuration_word_713aa; i < g_configuration_word_713a0; ++i) {
        const MiddleActor *actor = &g_middle_actor_pool[i];
        trace_actor("middle", i, actor, actor->kind, actor->x, actor->y, actor->z, actor->flags);
    }
    for (unsigned int i = g_configuration_word_7138c; i < g_configuration_word_713b6; ++i) {
        const AltActor *actor = &g_alternate_actor_pool[i];
        trace_actor("alternate", i, actor, actor->kind, actor->x, actor->y, actor->z, actor->flags);
    }
    if (g_kind_info[0].owner) {
        const ForestRecord *rows = (const ForestRecord *)g_kind_info[0].owner + 1;
        for (long i = 0; i < g_kind_info[0].count; ++i) {
            const ForestRecord *r = &rows[i];
            if ((r->kind & 0x7000) == 0x2000 && (r->x >> 16) >= g_camera_x_70ca0 - 400 &&
                (r->x >> 16) <= g_camera_x_70ca0 + 500)
                fprintf(stderr, "oracle placement %ld kind=%04x xyz=%ld,%ld,%ld flags=%04x state=%04x\n",
                        i, (unsigned)r->kind, r->x, r->y, r->z, (unsigned)r->flags, (unsigned)r->state);
        }
    }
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

#ifndef HERCULES_ENG3_DIAGNOSTIC
#include "../../src/eng1/read_policy.h"
#ifdef HERCULES_ENG1_IMAGE_READ_POLICY
/* Generated by scripts/eng1_section_image.py from the checked section image:
 * the valid original .rdata/.data/attested-span intervals. */
extern unsigned char eng1_section_image_begin[];
int eng1_section_readable(const void *, long long, unsigned long, unsigned long);

static int __cdecl section_image_range(unsigned long rva, unsigned long width)
{
    return eng1_section_readable(eng1_section_image_begin, (long long)rva, 1UL, width);
}
#endif

/* Owner ruling 2026-12-06: strict verification by default; the smoke runner
 * selects the playable diagnostic read policy explicitly. */
static void configure_read_policy(void)
{
    const char *requested = getenv("HERCULES_ENG1_READ_POLICY");
    bool playable = requested && strcmp(requested, "playable") == 0;
    bool image = false;
#ifdef HERCULES_ENG1_IMAGE_READ_POLICY
    image = true;
    eng1_set_read_policy(eng1_section_image_begin, section_image_range, playable);
#else
    eng1_set_read_policy(NULL, NULL, 0);
#endif
    fputs("{\"eng1_read_policy\":{\"requested\":", stdout);
    json_string(requested ? requested : "");
    printf(",\"mode\":\"%s\",\"image_bridge\":%s}}\n",
           playable && image ? "playable" : "strict", image ? "true" : "false");
}
#endif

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
            (strcmp(buffer.symbol.Name, "eng1_incomplete_behavior") == 0 ||
             strcmp(buffer.symbol.Name, "eng3_incomplete_behavior") == 0)) {
            /* A strict read-policy stop reports the guard site, not the
             * shared eng1_unproven_read helper. */
            if (i + 2 < count &&
                SymFromAddr(process, (uintptr_t)frames[i + 1] - 1, &displacement, &buffer.symbol) &&
                strcmp(buffer.symbol.Name, "eng1_unproven_read") == 0)
                return (uintptr_t)frames[i + 2] - 1;
            return (uintptr_t)frames[i + 1] - 1;
        }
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
    for (i = 0; i < GAP_COUNT; ++i) {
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

    /* The engine incomplete.c deliberately raises its application exception
     * on a measured source guard. Keep its failure status and avoid WER. */
    if (stop_observer && (record->ExceptionCode == 0xe0484731UL || record->ExceptionCode == 0xe0484733UL) &&
        record->NumberParameters == 2) {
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
    for (i = 0; i < GAP_COUNT; ++i) {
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
    /* MinGW host and MSVC/PDB DLL have separate CRT streams. Prevent buffered
     * fragments from interleaving their JSON; no gameplay state is changed. */
    setvbuf(stdout, NULL, _IONBF, 0);
    uintptr_t begin = (uintptr_t)eng1_gap_data_begin;
    uintptr_t end = (uintptr_t)eng1_gap_data_end;
    SYSTEM_INFO system;
    DWORD previous;
    size_t data_count = 0, i;

    GetSystemInfo(&system);
    for (i = 0; i < GAP_COUNT; ++i)
        data_count += gaps[i].data;
    if (system.dwPageSize != data_prefix || (data_count && begin % data_prefix) || end < begin ||
        end - begin != data_count * data_stride)
        return false;
    process = GetCurrentProcess();
    SymSetOptions(SYMOPT_UNDNAME | SYMOPT_LOAD_LINES | SYMOPT_DEFERRED_LOADS | SYMOPT_FAIL_CRITICAL_ERRORS);
    symbols_ready = SymInitialize(process, ".", TRUE) != 0;
    trap_handler = AddVectoredExceptionHandler(1, on_data_access);
    if (!trap_handler)
        return false;
    /* With zero data gaps the two assembly boundary labels alias. MSVC may
     * assume distinct C array declarations compare unequal, so use the actual
     * inventory count to decide whether there is a range to protect. */
    if (data_count && !VirtualProtect((void *)begin, end - begin, PAGE_NOACCESS, &previous)) {
        RemoveVectoredExceptionHandler(trap_handler);
        trap_handler = NULL;
        return false;
    }
    printf("{\"eng1_traps_armed\":{\"functions\":%u,\"data\":%u}}\n",
           (unsigned int)(GAP_COUNT - data_count), (unsigned int)data_count);
#ifndef HERCULES_ENG3_DIAGNOSTIC
    configure_read_policy();
#endif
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
        previous_filter = SetUnhandledExceptionFilter(report_unhandled);
    }
}

/* Called by the smoke loader before FreeLibrary, never from DllMain. */
__declspec(dllexport) void __cdecl eng1_diag_disarm(void)
{
#ifndef HERCULES_ENG3_DIAGNOSTIC
    eng1_report_read_records();
#endif
    if (stop_observer)
        SetUnhandledExceptionFilter(previous_filter);
    stop_observer = NULL;
    if (trap_handler)
        RemoveVectoredExceptionHandler(trap_handler);
    trap_handler = NULL;
    if (symbols_ready)
        SymCleanup(process);
    symbols_ready = false;
}

__declspec(dllexport) void __cdecl eng1_diag_log_slot(unsigned int slot, const void *return_address)
{
    last_slot = slot;
    last_return_address = (uintptr_t)return_address;
    ++slot_counts[slot];
    slot_sequence = (slot_sequence ^ slot) * UINT64_C(1099511628211);
    if (!stop_observer || !reported_slots[slot]) {
        reported_slots[slot] = true;
        report_slot("eng1_host_call", slot, last_return_address);
    }
}

__declspec(dllexport) void __cdecl eng1_diag_report_terminal_slot(void)
{
#ifndef HERCULES_ENG3_DIAGNOSTIC
    eng1_report_read_records();
#endif
    if (last_return_address) {
        report_slot("eng1_terminal_host_call", last_slot, last_return_address);
        if (stop_observer) {
            bool comma = false;
            printf("{\"eng1_host_call_summary\":{\"ordered_slot_fnv1a64\":\"%016" PRIx64 "\",\"counts\":[", slot_sequence);
            for (unsigned int slot = 0; slot < 250; ++slot) {
                if (!slot_counts[slot])
                    continue;
                printf("%s[%u,%lu]", comma ? "," : "", slot, slot_counts[slot]);
                comma = true;
            }
            puts("]}}");
        }
    }
}
