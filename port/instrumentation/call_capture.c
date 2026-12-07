/* Gameplay differential call capture (diagnostic only; scripts/gameplay_differential.py).
 *
 * Starts the SOURCE-BUILT smoke host under the Win32 debugger API and observes
 * sampled calls of one source-built engine function. Hardware execute
 * breakpoints and single steps only: no instruction is patched, no game state
 * is written, and no original executable or DLL is ever started. The host's
 * own dispatch boundary (native_scheduled_dispatch / eng1_training_tick) gates
 * sampling to selected ticks.
 *
 * For each sampled call the recorder writes:
 *   sNNNN.pre.bin / sNNNN.post.bin  every writable section of the host, TITLE
 *                                   and engine modules plus the live stack,
 *                                   at entry and at return;
 *   sNNNN.json                      registers, PDB signature, region layout
 *                                   and the ordered callee transcript: target,
 *                                   symbol, signature, registers, caller stack
 *                                   slice and every byte the callee changed.
 * Body instructions are single-stepped; callees run free until their return
 * address (one hardware breakpoint), so only the function's own instructions
 * are stepped. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <dbghelp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* cvconst.h SymTagEnum values (DIA SDK header not required). */
#define SYMTAG_UDT 11
#define SYMTAG_FUNCTION_TYPE 13
#define SYMTAG_BASE_TYPE 16
#define MAX_REGIONS 24
#define MAX_TICKS 256
#define MAX_THREADS 64

typedef struct Region { char name[48]; DWORD va, size, offset; } Region;
#define MAX_ARGS 16
#define SYMTAG_POINTER_TYPE 14
typedef struct Signature { int known, argc, arg_bytes, callconv, ret_tag, ret_base, ret_len, float_args; int arg_len[MAX_ARGS], pointee_len[MAX_ARGS]; } Signature;

static HANDLE proc, main_thread;
static DWORD main_tid;
static char out_dir[MAX_PATH], target_module[64], target_name[256];
static DWORD host_base, dispatch_va, tick_va, target_base, target_va, target_size;
static DWORD module_bases[8]; static char module_names[8][64]; static int module_count;
static unsigned ticks[MAX_TICKS]; static int tick_count, armed, load_armed;
static unsigned per_tick = 2, stride = 1, max_samples = 8, step_budget = 2000000, callee_budget = 4096;
static unsigned long long delta_budget = 32ull << 20;
static DWORD stack_below = 0x4000, stack_cap = 0x40000;
static unsigned current_tick, tick_hits, tick_captured, samples, total_hits, aborted;
static Region regions[MAX_REGIONS]; static int region_count; static DWORD region_bytes;
static unsigned char *snap_pre, *snap_cur, *snap_next;
/* active sample */
static int active, waiting, tail;
static DWORD entry_esp, return_va, callee_esp, callee_ret, callee_target;
static unsigned steps, callees; static unsigned long long delta_bytes;
static FILE *meta; static char prefix[MAX_PATH];

static void die(const char *s) { fprintf(stderr, "call_capture: %s (%lu)\n", s, GetLastError()); if (proc) TerminateProcess(proc, 35); exit(35); }
static int read_mem(DWORD a, void *p, SIZE_T n) { SIZE_T got = 0; return ReadProcessMemory(proc, (void *)(uintptr_t)a, p, n, &got) && got == n; }
static DWORD word(DWORD a) { DWORD v = 0; if (!read_mem(a, &v, 4)) die("read word"); return v; }
static void hex(FILE *f, const unsigned char *p, size_t n) { static const char d[] = "0123456789abcdef"; size_t i; for (i = 0; i < n; ++i) { fputc(d[p[i] >> 4], f); fputc(d[p[i] & 15], f); } }
static void jstr(FILE *f, const char *s) { fputc('"', f); for (; *s; ++s) { if (*s == '"' || *s == '\\') fputc('\\', f); if ((unsigned char)*s >= 32) fputc(*s, f); } fputc('"', f); }

static void get_context(HANDLE t, CONTEXT *c) { memset(c, 0, sizeof(*c)); c->ContextFlags = CONTEXT_FULL | CONTEXT_DEBUG_REGISTERS | CONTEXT_FLOATING_POINT; if (!GetThreadContext(t, c)) die("get context"); }
static void set_context(HANDLE t, CONTEXT *c) { c->ContextFlags = CONTEXT_FULL | CONTEXT_DEBUG_REGISTERS; c->Dr6 = 0; if (!SetThreadContext(t, c)) die("set context"); }

static DWORD symbol(const char *module, const char *name, DWORD *size, int required)
{
    unsigned char storage[sizeof(SYMBOL_INFO) + MAX_SYM_NAME]; PSYMBOL_INFO s = (PSYMBOL_INFO)storage; char text[512]; int k;
    for (k = 0; k < 2; ++k) {
        memset(storage, 0, sizeof(storage)); s->SizeOfStruct = sizeof(SYMBOL_INFO); s->MaxNameLen = MAX_SYM_NAME;
        snprintf(text, sizeof(text), "%s!%s%s", module, k ? "_" : "", name);
        if (SymFromName(proc, text, s)) { if (size) *size = s->Size; return (DWORD)s->Address; }
    }
    if (required) { fprintf(stderr, "symbol %s!%s unavailable\n", module, name); die("symbol"); }
    return 0;
}

static void signature(DWORD64 base, ULONG type, Signature *g)
{
    DWORD count = 0, cc = 0, tag = 0, rtype = 0, bt = 0; ULONG64 len = 0; ULONG i;
    memset(g, 0, sizeof(*g)); g->ret_tag = -1;
    if (!SymGetTypeInfo(proc, base, type, TI_GET_SYMTAG, &tag) || tag != SYMTAG_FUNCTION_TYPE) return;
    g->known = 1;
    if (SymGetTypeInfo(proc, base, type, TI_GET_CHILDRENCOUNT, &count)) g->argc = (int)count;
    if (SymGetTypeInfo(proc, base, type, TI_GET_CALLING_CONVENTION, &cc)) g->callconv = (int)cc;
    if (SymGetTypeInfo(proc, base, type, TI_GET_TYPE, &rtype)) {
        if (SymGetTypeInfo(proc, base, rtype, TI_GET_SYMTAG, &tag)) g->ret_tag = (int)tag;
        if (SymGetTypeInfo(proc, base, rtype, TI_GET_BASETYPE, &bt)) g->ret_base = (int)bt;
        if (SymGetTypeInfo(proc, base, rtype, TI_GET_LENGTH, &len)) g->ret_len = (int)len;
    }
    if (count) {
        TI_FINDCHILDREN_PARAMS *p = calloc(1, sizeof(*p) + count * sizeof(ULONG));
        p->Count = count;
        if (SymGetTypeInfo(proc, base, type, TI_FINDCHILDREN, p)) {
            for (i = 0; i < count; ++i) {
                DWORD at = 0, abt = 0, atag = 0; ULONG64 alen = 4;
                SymGetTypeInfo(proc, base, p->ChildId[i], TI_GET_TYPE, &at);
                SymGetTypeInfo(proc, base, at, TI_GET_LENGTH, &alen);
                if (i < MAX_ARGS) {
                    DWORD ptag = 0, pointee = 0; ULONG64 plen = 0;
                    g->arg_len[i] = (int)alen; g->pointee_len[i] = -1;
                    if (SymGetTypeInfo(proc, base, at, TI_GET_SYMTAG, &ptag) && ptag == SYMTAG_POINTER_TYPE &&
                        SymGetTypeInfo(proc, base, at, TI_GET_TYPE, &pointee) && SymGetTypeInfo(proc, base, pointee, TI_GET_LENGTH, &plen))
                        g->pointee_len[i] = (int)plen;
                }
                if (SymGetTypeInfo(proc, base, at, TI_GET_SYMTAG, &atag) && atag == SYMTAG_BASE_TYPE &&
                    SymGetTypeInfo(proc, base, at, TI_GET_BASETYPE, &abt) && abt == 8) g->float_args = 1;
                g->arg_bytes += (int)((alen + 3) & ~3ull);
            }
        } else g->arg_bytes = 4 * (int)count;
        free(p);
    }
}

static void describe(FILE *f, DWORD va)
{
    unsigned char storage[sizeof(SYMBOL_INFO) + MAX_SYM_NAME]; PSYMBOL_INFO s = (PSYMBOL_INFO)storage; DWORD64 disp = 0;
    IMAGEHLP_MODULE64 m; Signature g; memset(storage, 0, sizeof(storage)); s->SizeOfStruct = sizeof(SYMBOL_INFO); s->MaxNameLen = MAX_SYM_NAME;
    memset(&m, 0, sizeof(m)); m.SizeOfStruct = sizeof(m);
    if (SymFromAddr(proc, va, &disp, s)) {
        fputs("\"symbol\":", f); jstr(f, s->Name); fprintf(f, ",\"displacement\":%llu,", disp);
        if (SymGetModuleInfo64(proc, va, &m)) { fputs("\"module\":", f); jstr(f, m.ModuleName); fprintf(f, ",\"module_base\":%lu,", (DWORD)m.BaseOfImage); }
        signature(s->ModBase, s->TypeIndex, &g);
    } else { fputs("\"symbol\":null,", f); memset(&g, 0, sizeof(g)); }
    fprintf(f, "\"signature\":{\"known\":%d,\"argc\":%d,\"arg_bytes\":%d,\"callconv\":%d,\"ret_tag\":%d,\"ret_base\":%d,\"ret_len\":%d,\"float_args\":%d,\"args\":[",
            g.known, g.argc, g.arg_bytes, g.callconv, g.ret_tag, g.ret_base, g.ret_len, g.float_args);
    { int i; for (i = 0; i < g.argc && i < MAX_ARGS; ++i) fprintf(f, "%s[%d,%d]", i ? "," : "", g.arg_len[i], g.pointee_len[i]); }
    fputs("]}", f);
}

static void regs(FILE *f, const CONTEXT *c)
{
    fprintf(f, "{\"eax\":%lu,\"ebx\":%lu,\"ecx\":%lu,\"edx\":%lu,\"esi\":%lu,\"edi\":%lu,\"ebp\":%lu,\"esp\":%lu,\"eip\":%lu,\"eflags\":%lu,\"fpu_control\":%lu,\"fpu_status\":%lu,\"fpu_tag\":%lu,\"st0\":\"",
            c->Eax, c->Ebx, c->Ecx, c->Edx, c->Esi, c->Edi, c->Ebp, c->Esp, c->Eip, c->EFlags, c->FloatSave.ControlWord & 0xffff,
            c->FloatSave.StatusWord & 0xffff, c->FloatSave.TagWord & 0xffff);
    hex(f, c->FloatSave.RegisterArea, 10); fputs("\"}", f);
}

static void add_region(const char *name, DWORD va, DWORD size)
{
    Region *r;
    if (region_count == MAX_REGIONS || !size) return;
    r = &regions[region_count++]; snprintf(r->name, sizeof(r->name), "%s", name); r->va = va; r->size = size; r->offset = region_bytes; region_bytes += size;
}

static void module_regions(const char *name, DWORD base)
{
    IMAGE_DOS_HEADER dos; IMAGE_NT_HEADERS nt; IMAGE_SECTION_HEADER sec; unsigned n; char label[48];
    if (!read_mem(base, &dos, sizeof(dos)) || !read_mem(base + dos.e_lfanew, &nt, sizeof(nt))) die("module headers");
    for (n = 0; n < nt.FileHeader.NumberOfSections; ++n) {
        read_mem(base + dos.e_lfanew + 4 + sizeof(IMAGE_FILE_HEADER) + nt.FileHeader.SizeOfOptionalHeader + n * sizeof(sec), &sec, sizeof(sec));
        /* Every non-code data section except loader metadata: writable state and read-only tables. */
        if (!(sec.Characteristics & IMAGE_SCN_MEM_EXECUTE) && (sec.Characteristics & IMAGE_SCN_CNT_INITIALIZED_DATA | sec.Characteristics & IMAGE_SCN_CNT_UNINITIALIZED_DATA) &&
            memcmp(sec.Name, ".tls", 4) && memcmp(sec.Name, ".00cfg", 6) && memcmp(sec.Name, ".rsrc", 5) && memcmp(sec.Name, ".reloc", 6)) {
            snprintf(label, sizeof(label), "%s:%.8s", name, (const char *)sec.Name);
            add_region(label, base + sec.VirtualAddress, (sec.Misc.VirtualSize + 0xfff) & ~0xfffu);
        }
    }
}

static void snapshot(unsigned char *p)
{
    int i;
    for (i = 0; i < region_count; ++i) {
        DWORD off = 0;
        while (off < regions[i].size) {
            DWORD n = regions[i].size - off, page; if (n > 0x10000) n = 0x10000;
            if (!read_mem(regions[i].va + off, p + regions[i].offset + off, n))
                for (page = 0; page < n; page += 0x1000)
                    if (!read_mem(regions[i].va + off + page, p + regions[i].offset + off + page, n - page < 0x1000 ? n - page : 0x1000))
                        memset(p + regions[i].offset + off + page, 0, n - page < 0x1000 ? n - page : 0x1000);
            off += n;
        }
    }
}

static void write_file(const char *suffix, const void *p, size_t n)
{
    char path[MAX_PATH]; FILE *f; snprintf(path, sizeof(path), "%s.%s", prefix, suffix);
    f = fopen(path, "wb"); if (!f || fwrite(p, 1, n, f) != n || fclose(f)) die("write snapshot");
}

static int body(DWORD va) { return va >= target_va && va < target_va + target_size; }
/* "+" after a tick arms every later tick as well. */
static int wanted_tick(unsigned t)
{
    int i;
    for (i = 0; i < tick_count; ++i)
        if (ticks[i] == t || (ticks[i] == 0xffffffffu && i > 0 && t >= ticks[i - 1])) return 1;
    return 0;
}

static void deltas(FILE *f, const char *key, const unsigned char *a, const unsigned char *b, DWORD low_stack)
{
    int i, first = 1;
    fprintf(f, "\"%s\":[", key);
    for (i = 0; i < region_count; ++i) {
        DWORD j = 0, n = regions[i].size, start; const unsigned char *x = a + regions[i].offset, *y = b + regions[i].offset;
        if (!strcmp(regions[i].name, "stack") && low_stack > regions[i].va) j = low_stack - regions[i].va;
        while (j < n) {
            if (x[j] == y[j]) { ++j; continue; }
            start = j; while (j < n && x[j] != y[j]) ++j;
            delta_bytes += j - start;
            if (delta_bytes > delta_budget) break;
            fprintf(f, "%s{\"va\":%lu,\"after\":\"", first ? "" : ",", regions[i].va + start); hex(f, y + start, j - start); fputs("\"}", f); first = 0;
        }
    }
    fputs("]", f);
}

static void arm(CONTEXT *c, int on)
{
    if (on && target_va) { c->Dr0 = target_va; c->Dr7 |= 1; } else c->Dr7 &= ~1ul;
}

static void start_sample(CONTEXT *c)
{
    MEMORY_BASIC_INFORMATION m; DWORD top, low;
    char path[MAX_PATH];
    entry_esp = c->Esp; return_va = word(c->Esp);
    if (!VirtualQueryEx(proc, (void *)(uintptr_t)c->Esp, &m, sizeof(m))) die("stack query");
    top = (DWORD)(uintptr_t)m.BaseAddress + (DWORD)m.RegionSize; if (top - c->Esp > stack_cap) top = c->Esp + stack_cap;
    low = (c->Esp - stack_below) & ~0xfffu;
    /* The stack is the last region; its extent is fixed per sample. */
    if (region_count && !strcmp(regions[region_count - 1].name, "stack")) { region_bytes -= regions[region_count - 1].size; --region_count; }
    add_region("stack", low, top - low);
    free(snap_pre); free(snap_cur); free(snap_next);
    snap_pre = malloc(region_bytes); snap_cur = malloc(region_bytes); snap_next = malloc(region_bytes);
    if (!snap_pre || !snap_cur || !snap_next) die("snapshot memory");
    snapshot(snap_pre); memcpy(snap_cur, snap_pre, region_bytes);
    snprintf(prefix, sizeof(prefix), "%s\\s%04u", out_dir, samples);
    write_file("pre.bin", snap_pre, region_bytes);
    snprintf(path, sizeof(path), "%s.json", prefix); meta = fopen(path, "wb"); if (!meta) die("metadata");
    fprintf(meta, "{\"schema\":1,\"sample\":%u,\"tick\":%u,\"tick_call\":%u,\"process_call\":%u,\"target\":", samples, current_tick, tick_hits, total_hits);
    jstr(meta, target_name);
    fprintf(meta, ",\"target_va\":%lu,\"target_size\":%lu,\"target_module_base\":%lu,\"host_base\":%lu,\"return_va\":%lu,\"entry\":{", target_va, target_size, target_base, host_base, return_va);
    describe(meta, target_va); fputs(",\"registers\":", meta); regs(meta, c); fputs("},\"modules\":[", meta);
    { int i; for (i = 0; i < module_count; ++i) { fprintf(meta, "%s{\"name\":", i ? "," : ""); jstr(meta, module_names[i]); fprintf(meta, ",\"base\":%lu}", module_bases[i]); } }
    fputs("],\"regions\":[", meta);
    { int i; for (i = 0; i < region_count; ++i) { fprintf(meta, "%s{\"name\":", i ? "," : ""); jstr(meta, regions[i].name); fprintf(meta, ",\"va\":%lu,\"size\":%lu,\"offset\":%lu}", regions[i].va, regions[i].size, regions[i].offset); } }
    fputs("],\"callees\":[", meta);
    active = 1; waiting = 0; tail = 0; steps = 0; callees = 0; delta_bytes = 0;
    arm(c, 0); c->EFlags |= 0x100 | 0x10000;
}

static void finish_sample(CONTEXT *c, const char *status)
{
    fputs("],\"exit\":{\"status\":", meta); jstr(meta, status); fprintf(meta, ",\"steps\":%u,\"callees\":%u,\"callee_delta_bytes\":%llu,\"registers\":", steps, callees, delta_bytes);
    regs(meta, c); fputs("}}\n", meta); fclose(meta); meta = NULL;
    if (!strcmp(status, "returned")) { snapshot(snap_next); write_file("post.bin", snap_next, region_bytes); }
    else ++aborted;
    fprintf(stderr, "call_capture: sample %u tick %u %s steps=%u callees=%u\n", samples, current_tick, status, steps, callees);
    ++samples; ++tick_captured; active = 0; waiting = 0;
    c->EFlags &= ~0x100ul; c->Dr7 &= ~64ul;
    arm(c, armed && samples < max_samples && tick_captured < per_tick);
    c->EFlags |= 0x10000;
}

static void begin_callee(CONTEXT *c)
{
    DWORD top = entry_esp + 0x200, n;
    unsigned char *stack;
    if (++callees > callee_budget) { finish_sample(c, "callee_budget"); return; }
    callee_esp = c->Esp; callee_ret = word(c->Esp); callee_target = c->Eip; tail = !body(callee_ret);
    snapshot(snap_next);
    fprintf(meta, "%s{\"target_va\":%lu,\"tail\":%d,", callees > 1 ? "," : "", c->Eip, tail); describe(meta, c->Eip);
    /* Function-body writes since the previous boundary, caller-visible part. */
    fputc(',', meta); deltas(meta, "body_writes", snap_cur, snap_next, entry_esp);
    { unsigned char *t = snap_cur; snap_cur = snap_next; snap_next = t; }
    fputs(",\"registers\":", meta); regs(meta, c);
    n = top > c->Esp ? top - c->Esp : 0; if (n > 0x10000) n = 0x10000;
    stack = malloc(n ? n : 1); if (n && !read_mem(c->Esp, stack, n)) memset(stack, 0, n);
    fprintf(meta, ",\"stack_va\":%lu,\"stack\":\"", c->Esp); hex(meta, stack, n); fputs("\"", meta); free(stack);
    waiting = 1; c->Dr3 = callee_ret; c->Dr7 |= 64; c->EFlags &= ~0x100ul; c->EFlags |= 0x10000;
}

static void end_callee(CONTEXT *c)
{
    snapshot(snap_next);
    fputs(",\"after\":", meta); regs(meta, c); fputc(',', meta);
    deltas(meta, "writes", snap_cur, snap_next, callee_esp + 4); fputs("}", meta);
    { unsigned char *t = snap_cur; snap_cur = snap_next; snap_next = t; }
    waiting = 0; c->Dr7 &= ~64ul;
    if (delta_bytes > delta_budget) { finish_sample(c, "delta_budget"); return; }
    if (tail) { finish_sample(c, "returned"); return; }
    c->EFlags |= 0x100 | 0x10000;
}

static void on_step(CONTEXT *c)
{
    if (!active) { c->EFlags &= ~0x100ul; return; }
    if (waiting) {
        if (c->Eip == callee_ret && c->Esp > callee_esp) end_callee(c);
        else c->EFlags |= 0x10000;
        return;
    }
    if (body(c->Eip)) {
        if (++steps > step_budget) { finish_sample(c, "step_budget"); return; }
        c->EFlags |= 0x100 | 0x10000; return;
    }
    if (c->Eip == return_va && c->Esp > entry_esp && c->Esp <= entry_esp + 4 + 256) { finish_sample(c, "returned"); return; }
    begin_callee(c);
}

static void load_symbols(const char *path, const char *name, DWORD base, HANDLE file)
{
    if (!SymLoadModuleEx(proc, file, path, name, base, 0, NULL, 0) && GetLastError() != ERROR_SUCCESS)
        fprintf(stderr, "call_capture: no symbols for %s\n", path);
    int m;
    for (m = 0; m < module_count && module_names[m][0]; ++m) {}
    if (m < 8) { snprintf(module_names[m], 64, "%s", name); module_bases[m] = base; if (m == module_count) ++module_count; }
}

static HANDLE thread_handle(DWORD tid, HANDLE fallback) { return tid == main_tid ? main_thread : fallback; }

static void rebuild_regions(void)
{
    int i; region_count = 0; region_bytes = 0;
    for (i = 0; i < module_count; ++i)
        if (!strcmp(module_names[i], "host") || !strcmp(module_names[i], "title") || !strcmp(module_names[i], target_module))
            module_regions(module_names[i], module_bases[i]);
}

int main(int argc, char **argv)
{
    STARTUPINFOA si = {sizeof(si)}; PROCESS_INFORMATION pi; DEBUG_EVENT e; char command[8192] = "", path[MAX_PATH], exe[MAX_PATH] = "";
    HANDLE out_log, err_log; SECURITY_ATTRIBUTES sa = {sizeof(sa), NULL, TRUE}; CONTEXT c; int running = 1, i, k; DWORD exit_code = 0;
    char *bang;
    for (i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--")) { ++i; break; }
        if (i + 1 >= argc) return 2;
        if (!strcmp(argv[i], "--out")) snprintf(out_dir, sizeof(out_dir), "%s", argv[++i]);
        else if (!strcmp(argv[i], "--target")) snprintf(target_name, sizeof(target_name), "%s", argv[++i]);
        else if (!strcmp(argv[i], "--ticks")) { char *s = argv[++i], *t; for (t = strtok(s, ","); t && tick_count < MAX_TICKS; t = strtok(NULL, ",")) ticks[tick_count++] = !strcmp(t, "+") ? 0xffffffffu : (unsigned)strtoul(t, NULL, 0); }
        else if (!strcmp(argv[i], "--per-tick")) per_tick = (unsigned)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--stride")) stride = (unsigned)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--max-samples")) max_samples = (unsigned)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--step-budget")) step_budget = (unsigned)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--callee-budget")) callee_budget = (unsigned)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--stack-below")) stack_below = (DWORD)strtoul(argv[++i], NULL, 0);
        else return 2;
    }
    if (!*out_dir || !*target_name || i >= argc || !(bang = strchr(target_name, '!')) || !stride) {
        fprintf(stderr, "usage: hercules_call_capture --out DIR --target MODULE!SYMBOL [--ticks a,b,+,c] [--per-tick N] [--stride K] [--max-samples N] -- EXE ARGS...\n");
        return 2;
    }
    snprintf(target_module, sizeof(target_module), "%.*s", (int)(bang - target_name), target_name);
    snprintf(exe, sizeof(exe), "%s", argv[i]);
    for (k = i; k < argc; ++k) { strcat(command, "\""); strcat(command, argv[k]); strcat(command, "\" "); }
    CreateDirectoryA(out_dir, NULL);
    snprintf(path, sizeof(path), "%s\\game_stdout.jsonl", out_dir); out_log = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, &sa, CREATE_ALWAYS, 0, NULL);
    snprintf(path, sizeof(path), "%s\\game_stderr.log", out_dir); err_log = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, &sa, CREATE_ALWAYS, 0, NULL);
    if (out_log == INVALID_HANDLE_VALUE || err_log == INVALID_HANDLE_VALUE) die("logs");
    si.dwFlags = STARTF_USESTDHANDLES; si.hStdInput = GetStdHandle(STD_INPUT_HANDLE); si.hStdOutput = out_log; si.hStdError = err_log;
    if (!CreateProcessA(exe, command, NULL, NULL, TRUE, DEBUG_ONLY_THIS_PROCESS | CREATE_NO_WINDOW, NULL, NULL, &si, &pi)) die("create source smoke host");
    proc = pi.hProcess;
    SymSetOptions(SYMOPT_UNDNAME | SYMOPT_DEFERRED_LOADS | SYMOPT_FAIL_CRITICAL_ERRORS | SYMOPT_NO_PROMPTS);
    { char search[MAX_PATH]; snprintf(search, sizeof(search), "%s", exe); if (strrchr(search, '\\')) *strrchr(search, '\\') = 0; if (!SymInitialize(proc, search, FALSE)) die("symbols"); }
    load_armed = 0; for (k = 0; k < tick_count; ++k) if (ticks[k] == 0) load_armed = 1;
    while (running) {
        DWORD disposition = DBG_CONTINUE;
        if (!WaitForDebugEvent(&e, 1000)) continue;
        switch (e.dwDebugEventCode) {
        case CREATE_PROCESS_DEBUG_EVENT:
            main_thread = e.u.CreateProcessInfo.hThread; main_tid = e.dwThreadId;
            host_base = (DWORD)(uintptr_t)e.u.CreateProcessInfo.lpBaseOfImage;
            load_symbols(exe, "host", host_base, e.u.CreateProcessInfo.hFile);
            dispatch_va = symbol("host", "native_scheduled_dispatch", NULL, 1);
            tick_va = symbol("host", "eng1_training_tick", NULL, 1);
            get_context(main_thread, &c); c.Dr1 = dispatch_va; c.Dr7 = 4; set_context(main_thread, &c);
            if (e.u.CreateProcessInfo.hFile) CloseHandle(e.u.CreateProcessInfo.hFile);
            break;
        case LOAD_DLL_DEBUG_EVENT:
            if (e.u.LoadDll.hFile) {
                DWORD n = GetFinalPathNameByHandleA(e.u.LoadDll.hFile, path, sizeof(path), FILE_NAME_NORMALIZED);
                DWORD base = (DWORD)(uintptr_t)e.u.LoadDll.lpBaseOfDll;
                if (n && n < sizeof(path)) {
                    const char *leaf = strrchr(path, '\\'); char stem[64]; leaf = leaf ? leaf + 1 : path;
                    snprintf(stem, sizeof(stem), "%s", leaf); if (strrchr(stem, '.')) *strrchr(stem, '.') = 0; _strlwr(stem);
                    if (!strcmp(stem, target_module) || !strcmp(stem, "title")) {
                        load_symbols(path + (strncmp(path, "\\\\?\\", 4) ? 0 : 4), stem, base, e.u.LoadDll.hFile);
                    } else SymLoadModuleEx(proc, e.u.LoadDll.hFile, path + (strncmp(path, "\\\\?\\", 4) ? 0 : 4), stem, base, 0, NULL, 0);
                    if (!strcmp(stem, target_module)) {
                        target_base = base; target_va = symbol(target_module, bang + 1, &target_size, 1);
                        if (!target_size) die("target symbol has no size");
                        rebuild_regions();
                        fprintf(stderr, "call_capture: %s loaded at %08lx target %08lx size %lu\n", target_module, base, target_va, target_size);
                        armed = load_armed; tick_hits = 0; tick_captured = 0; current_tick = 0;
                        get_context(main_thread, &c); arm(&c, armed && samples < max_samples); set_context(main_thread, &c);
                    } else if (!strcmp(stem, "title")) rebuild_regions();
                }
                CloseHandle(e.u.LoadDll.hFile);
            }
            break;
        case UNLOAD_DLL_DEBUG_EVENT:
            for (k = 0; k < module_count; ++k)
                if (module_names[k][0] && module_bases[k] == (DWORD)(uintptr_t)e.u.UnloadDll.lpBaseOfDll && strcmp(module_names[k], "host")) {
                    int was_target = !strcmp(module_names[k], target_module);
                    SymUnloadModule64(proc, module_bases[k]); module_names[k][0] = 0;
                    if (!was_target && !active) rebuild_regions();
                }
            if ((DWORD)(uintptr_t)e.u.UnloadDll.lpBaseOfDll == target_base && target_base) {
                if (active) { get_context(main_thread, &c); finish_sample(&c, "module_unloaded"); set_context(main_thread, &c); }
                target_base = target_va = 0; armed = 0;
                get_context(main_thread, &c); arm(&c, 0); set_context(main_thread, &c);
            }
            break;
        case EXCEPTION_DEBUG_EVENT: {
            DWORD code = e.u.Exception.ExceptionRecord.ExceptionCode;
            if (code == EXCEPTION_SINGLE_STEP && e.dwThreadId == main_tid) {
                get_context(main_thread, &c);
                if (c.Eip == dispatch_va && !active) {
                    current_tick = word(tick_va) + 1; tick_hits = 0; tick_captured = 0;
                    armed = target_va && wanted_tick(current_tick);
                    arm(&c, armed && samples < max_samples); c.EFlags |= 0x10000;
                } else if (c.Eip == target_va && !active && (c.Dr6 & 1)) {
                    ++tick_hits; ++total_hits;
                    if (armed && samples < max_samples && tick_captured < per_tick && (tick_hits - 1) % stride == 0) start_sample(&c);
                    else c.EFlags |= 0x10000;
                } else if (active) on_step(&c);
                else c.EFlags |= 0x10000;
                set_context(main_thread, &c);
            } else if (code == EXCEPTION_BREAKPOINT) {
                /* loader breakpoint */
            } else {
                disposition = DBG_EXCEPTION_NOT_HANDLED;
                if (active && e.dwThreadId == main_tid) { get_context(main_thread, &c); finish_sample(&c, "exception"); set_context(main_thread, &c); }
            }
            break; }
        case EXIT_PROCESS_DEBUG_EVENT:
            exit_code = e.u.ExitProcess.dwExitCode; running = 0;
            if (active) { CONTEXT z; memset(&z, 0, sizeof(z)); finish_sample(&z, "process_exit"); }
            break;
        }
        if (!ContinueDebugEvent(e.dwProcessId, e.dwThreadId, disposition)) die("continue");
    }
    snprintf(path, sizeof(path), "%s\\capture.json", out_dir);
    { FILE *f = fopen(path, "wb"); if (f) { fprintf(f, "{\"schema\":1,\"target\":"); jstr(f, target_name);
        fprintf(f, ",\"process_exit\":%lu,\"samples\":%u,\"aborted\":%u,\"armed_hits\":%u}\n", exit_code, samples, aborted, total_hits); fclose(f); } }
    SymCleanup(proc); CloseHandle(out_log); CloseHandle(err_log); CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
    return 0;
}
