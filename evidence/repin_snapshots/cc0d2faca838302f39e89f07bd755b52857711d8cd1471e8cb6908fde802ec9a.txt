#include <string.h>

extern unsigned long g_host_frame_prefix[];

int __cdecl host_frame_header_copy(const unsigned long *source)
{
    memcpy(g_host_frame_prefix, source, 23 * sizeof(unsigned long));
    return 0;
}
