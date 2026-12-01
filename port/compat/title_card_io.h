#ifndef HERCULES_PORT_TITLE_CARD_IO_H
#define HERCULES_PORT_TITLE_CARD_IO_H

#include <io.h>

int __cdecl hercules_port_card_open(const char *path, int flags, ...);
#define open hercules_port_card_open

#endif
