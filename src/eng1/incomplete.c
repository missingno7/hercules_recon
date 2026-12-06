#include <windows.h>
#include <stdio.h>
#include "incomplete.h"

ENG1_NORETURN void __cdecl eng1_incomplete_behavior(
    unsigned long original_rva, const char *reason)
{
    char message[384];
    DWORD arguments[2];
    /* Reasons are compile-time diagnostics; bound their display explicitly. */
    sprintf(message, "ENG1 incomplete behavior at RVA 0x%lx: %.280s\n",
            original_rva, reason);
    OutputDebugStringA(message);
    fputs(message, stderr);
    fflush(stderr);
    arguments[0] = original_rva;
    arguments[1] = (DWORD)reason;
    RaiseException(0xe0484731UL, EXCEPTION_NONCONTINUABLE, 2, arguments);
    ExitProcess(0xe0484731UL);
}

/* Diagnostic read policy, see read_policy.h. Each distinct access is printed
 * once per loaded module as one JSON line; eng1_report_read_records prints
 * the occurrence counts accumulated since its previous call. The host's
 * per-tick records on the same stream give the first observed tick. */
#include "read_policy.h"

#define ENG1_READ_RECORD_LIMIT 256U

typedef struct Eng1ReadRecord {
    unsigned long caller_rva, object_rva, effective_rva;
    unsigned long stride, width, count, reported;
    long index;
    const char *note;
} Eng1ReadRecord;

static const unsigned char *g_eng1_read_image;
static Eng1ImageRange g_eng1_read_in_image;
static int g_eng1_read_permit;
static Eng1ReadRecord g_eng1_read_records[ENG1_READ_RECORD_LIMIT];
static unsigned int g_eng1_read_record_count;
static unsigned long g_eng1_read_untracked, g_eng1_read_untracked_reported;

void __cdecl eng1_set_read_policy(const unsigned char *image_begin,
                                  Eng1ImageRange in_image,
                                  int permit_unproven_reads)
{
    g_eng1_read_image = in_image ? image_begin : 0;
    g_eng1_read_in_image = image_begin ? in_image : 0;
    g_eng1_read_permit = g_eng1_read_in_image != 0 && permit_unproven_reads;
}

/* Image RVA of base + index * stride, or 0 when the base is not inside the
 * image, the arithmetic overflows or the byte range leaves the valid
 * section-image intervals. */
static int eng1_read_image_rva(const void *base, long index,
                               unsigned long stride, unsigned long width,
                               unsigned long *rva)
{
    unsigned long begin, address, offset, magnitude;

    if (!g_eng1_read_in_image || !base || !stride || !width)
        return 0;
    begin = (unsigned long)g_eng1_read_image;
    address = (unsigned long)base;
    if (address < begin)
        return 0;
    offset = address - begin;
    magnitude = index < 0 ? 0UL - (unsigned long)index : (unsigned long)index;
    if (magnitude > 0xffffffffUL / stride)
        return 0;
    magnitude *= stride;
    if (index < 0) {
        if (magnitude > offset)
            return 0;
        offset -= magnitude;
    } else {
        if (magnitude > 0xffffffffUL - offset)
            return 0;
        offset += magnitude;
    }
    if (width > 0xffffffffUL - offset)
        return 0;
    *rva = offset;
    return g_eng1_read_in_image(offset, width) != 0;
}

static void eng1_record_read(unsigned long caller_rva,
                             unsigned long object_rva, long index,
                             unsigned long stride, unsigned long width,
                             unsigned long effective_rva, const char *note)
{
    Eng1ReadRecord *record;
    unsigned int i;

    for (i = 0; i < g_eng1_read_record_count; ++i) {
        record = &g_eng1_read_records[i];
        if (record->caller_rva == caller_rva &&
            record->object_rva == object_rva && record->index == index &&
            record->effective_rva == effective_rva && record->width == width) {
            ++record->count;
            return;
        }
    }
    if (g_eng1_read_record_count >= ENG1_READ_RECORD_LIMIT) {
        ++g_eng1_read_untracked;
        return;
    }
    record = &g_eng1_read_records[g_eng1_read_record_count++];
    record->caller_rva = caller_rva;
    record->object_rva = object_rva;
    record->index = index;
    record->stride = stride;
    record->width = width;
    record->effective_rva = effective_rva;
    record->count = 1;
    record->reported = 0;
    record->note = note;
    /* Notes are compile-time ASCII diagnostics without quotes. */
    printf("{\"eng1_read_record\":{\"class\":\"%s\",\"caller_rva\":\"0x%lx\","
           "\"object_rva\":\"0x%lx\",\"index\":%ld,\"stride\":%lu,"
           "\"width\":%lu,\"effective_rva\":\"0x%lx\",\"note\":\"%.200s\"}}\n",
           "unproven", caller_rva, object_rva, index,
           stride, width, effective_rva, note);
    fflush(stdout);
}

void __cdecl eng1_unproven_read(unsigned long guard_rva,
                                unsigned long caller_rva,
                                unsigned long object_rva,
                                const void *base, long index,
                                unsigned long stride, unsigned long width,
                                const char *reason)
{
    unsigned long rva = 0;

    if (!g_eng1_read_permit ||
        !eng1_read_image_rva(base, index, stride, width, &rva))
        eng1_incomplete_behavior(guard_rva, reason);
    eng1_record_read(caller_rva, object_rva, index, stride, width, rva,
                     reason);
}

void __cdecl eng1_report_read_records(void)
{
    const Eng1ReadRecord *record;
    unsigned int i;
    int first = 1;

    if (!g_eng1_read_in_image)
        return;
    for (i = 0; i < g_eng1_read_record_count; ++i) {
        record = &g_eng1_read_records[i];
        if (record->count == record->reported)
            continue;
        printf("%s[\"%s\",\"0x%lx\",\"0x%lx\",%ld,\"0x%lx\",%lu,%lu]",
               first ? "{\"eng1_read_counts\":{\"records\":[" : ",",
               "unproven", record->caller_rva,
               record->object_rva, record->index, record->effective_rva,
               record->width, record->count - record->reported);
        first = 0;
        g_eng1_read_records[i].reported = record->count;
    }
    if (!first || g_eng1_read_untracked != g_eng1_read_untracked_reported) {
        printf("%s],\"untracked\":%lu}}\n",
               first ? "{\"eng1_read_counts\":{\"records\":[" : "",
               g_eng1_read_untracked - g_eng1_read_untracked_reported);
        g_eng1_read_untracked_reported = g_eng1_read_untracked;
    }
    fflush(stdout);
}
