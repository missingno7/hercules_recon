#ifndef HERCULES_PORT_RENDERER_H
#define HERCULES_PORT_RENDERER_H

#include <stdbool.h>
#include "hercules_types.h"

/* Port-owned endpoint. The classic implementation delegates to the existing
 * providers; simulation and the copied 250-word host ABI do not change. */
typedef bool (*PortPresent)(const unsigned char *, const unsigned char *);
typedef void (*PortClear)(unsigned char, unsigned char, unsigned char);
typedef struct PortRendererBackend {
    int (*submit)(renderer_raw32, bool, renderer_u32);
    void (*upload_rect)(void *, unsigned long *);
    unsigned short (*upload_page)(unsigned char *, int, int, int, int, int, int);
    int (*move_rect)(void *, int, int);
    int (*shade)(int);
    void (*palette)(int, const char *);
    void (*palette_entry)(short, unsigned char, unsigned char, unsigned char);
    void (*flush)(void);
    void (*clear)(PortClear, unsigned char, unsigned char, unsigned char);
    bool (*present)(PortPresent, const unsigned char *, const unsigned char *);
} PortRendererBackend;

/* Installation is a port startup operation, never an engine callback. All
 * entries are mandatory; the backend must outlive its installation. NULL
 * restores the classic endpoint. */
bool port_renderer_set_backend(const PortRendererBackend *backend);
int port_renderer_submit(renderer_raw32 table, bool suppress, renderer_u32 slots);
void port_renderer_upload_rect(void *rect, unsigned long *pixels);
unsigned short port_renderer_upload_page(unsigned char *, int, int, int, int, int, int);
int port_renderer_move_rect(void *rect, int x, int y);
int __cdecl port_renderer_shade(int shade);
void port_renderer_palette(int level, const char *path);
void port_renderer_palette_entry(short, unsigned char, unsigned char, unsigned char);
void __cdecl port_renderer_flush(void);
void port_renderer_clear(PortClear classic, unsigned char r, unsigned char g, unsigned char b);
bool port_renderer_present(PortPresent classic, const unsigned char *, const unsigned char *);

#endif
