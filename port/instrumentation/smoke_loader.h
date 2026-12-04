#ifndef HERCULES_SMOKE_LOADER_H
#define HERCULES_SMOKE_LOADER_H
#include <windows.h>
void *smoke_title_symbol(const char *name);
int smoke_title_loaded(void);
void smoke_loader_shutdown(void);
#endif
