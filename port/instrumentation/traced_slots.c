#include "traced_slots.h"

#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef HERCULES_TRACE_ENG1
#include "eng1_probe_driver.h"
#endif

typedef void (__cdecl *TraceTarget)(void);
TraceTarget probe_slot_targets[250];
static unsigned short calls[2048];
static size_t count;
static bool overflow;

void __cdecl probe_record_slot(unsigned int slot, const void *return_address)
{
#ifdef HERCULES_TRACE_ENG1
    eng1_probe_log_slot(slot, return_address);
#else
    (void)return_address;
#endif
    if (count < sizeof(calls) / sizeof(calls[0]))
        calls[count++] = (unsigned short)slot;
    else
        overflow = true;
}

/* Probe only. Leave the caller's cdecl argument frame and the target's
 * return address intact. The recorder observes only the table index. */
#ifdef _MSC_VER
#define TITLE_HOST_SLOT(slot) \
    static __declspec(naked) void __cdecl trace_##slot(void) { \
        __asm pushfd \
        __asm pushad \
        __asm push dword ptr [esp + 36] \
        __asm push slot \
        __asm call probe_record_slot \
        __asm add esp, 8 \
        __asm popad \
        __asm popfd \
        __asm jmp dword ptr [probe_slot_targets + slot * 4] \
    }
#else
#define TITLE_HOST_SLOT(slot) \
    static __attribute__((naked)) void __cdecl trace_##slot(void) { \
        __asm__ volatile ("pushfl\n\tpushal\n\tpushl 36(%esp)\n\tpushl $" #slot "\n\t" \
                          "call _probe_record_slot\n\taddl $8, %esp\n\tpopal\n\tpopfl\n\t" \
                          "jmp *_probe_slot_targets+" #slot "*4"); \
    }
#endif
#include "title_host_slots.inc"
#undef TITLE_HOST_SLOT

void probe_install_slot_trace(TitleEngineInterface *table)
{
#define TITLE_HOST_SLOT(slot) do { \
        unsigned char *word = (unsigned char *)table + (slot) * sizeof(TraceTarget); \
        TraceTarget trace = trace_##slot; \
        memcpy(&probe_slot_targets[slot], word, sizeof(trace)); \
        memcpy(word, &trace, sizeof(trace)); \
    } while (0);
#include "title_host_slots.inc"
#undef TITLE_HOST_SLOT
}

void probe_begin_slot_trace(void)
{
    count = 0;
    overflow = false;
}

void probe_report_slot_trace(void)
{
    size_t i;
    if (overflow) {
        fputs("TITLE probe: dispatch slot trace overflow\n", stderr);
        exit(1);
    }
    fputs("{\"event\":{\"kind\":\"call\",\"site\":\"engine.title_host_slots\",\"depth\":0,\"args\":[", stdout);
    for (i = 0; i < count; ++i)
        printf("%s[\"u16\",%u]", i ? "," : "", (unsigned int)calls[i]);
    puts("],\"results\":[]}}");
}
