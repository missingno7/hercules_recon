#include "../../src/title/title_engine.h"
#include <stdio.h>
#include <stdlib.h>

/* Same port adapter as the static TITLE host, using this DLL's copied table. */
void hercules_title_display_environment(int x, int y, int h, int v, int mode)
{
    g_engine_interface.slot_04c(x, y, h, v, mode);
}

int __cdecl hercules_port_card_open(const char *path, int flags, ...)
{
    (void)flags;
    fprintf(stderr, "TITLE host: unimplemented memory-card file service: %s\n", path);
    exit(120);
}
