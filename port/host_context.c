/* Host-side owner for the canonical providers' typed interface view. Both
 * views address the same mutable context before the TITLE table is copied. */
#include "../src/shared/engine_interface.h"
#include <stdint.h>
#include <windows.h>
#include "cpu_video.h"

/* Table word 5 is the address of the signed Q12 cosines at EXE 0x37480; the rotation matrices 0xb9e0 and 0xbb00 read it here. */
extern short g_host_cosine_table[4096];
EngineInterface g_host_engine_interface = { .opaque_010 = { 0, (unsigned long)g_host_cosine_table } };

void bind_host_context(ResourceCallbackContext *context, void *arena, unsigned long bytes)
{
    g_host_engine_interface.context_004 = context;
    g_host_engine_interface.arena_008 = arena;
    g_host_engine_interface.arena_bytes_00c = bytes;
}

bool register_packet_image(void *module)
{
    /* Modules emit packets from both the arena and static producer storage.
     * Register writable PE sections as checked token ranges. */
    unsigned char *image = module;
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)image;
    IMAGE_NT_HEADERS *pe;
    IMAGE_SECTION_HEADER *section;
    unsigned int i;

    if (!image || dos->e_magic != IMAGE_DOS_SIGNATURE)
        return false;
    pe = (IMAGE_NT_HEADERS *)(image + dos->e_lfanew);
    if (pe->Signature != IMAGE_NT_SIGNATURE || pe->OptionalHeader.Magic != IMAGE_NT_OPTIONAL_HDR32_MAGIC)
        return false;
    section = IMAGE_FIRST_SECTION(pe);
    for (i = 0; i < pe->FileHeader.NumberOfSections; ++i) {
        if ((section[i].Characteristics & IMAGE_SCN_MEM_WRITE) &&
            !cpu_video_add_region(image + section[i].VirtualAddress, section[i].Misc.VirtualSize))
            return false;
    }
    return true;
}

bool register_native_packet_regions(void)
{
    return register_packet_image(GetModuleHandleW(NULL));
}

bool host_stack_contains(const void *destination, size_t bytes)
{
    const NT_TIB *thread = (const NT_TIB *)NtCurrentTeb();
    ULONG_PTR low = (ULONG_PTR)thread->StackLimit;
    ULONG_PTR high = (ULONG_PTR)thread->StackBase;
    ULONG_PTR address = (ULONG_PTR)destination;
    MEMORY_BASIC_INFORMATION memory;
    size_t offset;

    if (address < low || address >= high || bytes > high - address ||
        !VirtualQuery(destination, &memory, sizeof(memory)) || memory.State != MEM_COMMIT ||
        memory.Protect != PAGE_READWRITE)
        return false;
    offset = address - (ULONG_PTR)memory.BaseAddress;
    return bytes <= memory.RegionSize - offset;
}
