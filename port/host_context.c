/* Host-side owner for the canonical providers' typed interface view. Both
 * views address the same mutable context before the TITLE table is copied. */
#include "../src/shared/engine_interface.h"
#include <stdint.h>
#include <windows.h>
#include "cpu_video.h"

EngineInterface g_host_engine_interface;

/* Table word 5 aliases the canonical signed Q12 owner at EXE 0x37480. */
extern short g_host_cosine_table[4096];
short *g_exe_4361cc = g_host_cosine_table;

void bind_host_context(ResourceCallbackContext *context, void *arena, unsigned long bytes)
{
    g_host_engine_interface.context_004 = context;
    g_host_engine_interface.arena_008 = arena;
    g_host_engine_interface.arena_bytes_00c = bytes;
}

bool register_native_packet_regions(void)
{
    /* Canonical TITLE emits packets from the arena and from static producer
     * objects in its own linked image. Resolve tokens against that image's
     * writable sections, without treating any input address as a pointer. */
    unsigned char *image = (unsigned char *)GetModuleHandleW(NULL);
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
