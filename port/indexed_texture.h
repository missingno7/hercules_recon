#ifndef HERCULES_PORT_INDEXED_TEXTURE_H
#define HERCULES_PORT_INDEXED_TEXTURE_H

#include "hercules_textures.h"

/* Ordinary upload address space. The native backing has a wider extent. */
enum { indexed_texture_bytes = 2 * HERC_TEX_UPLOAD_X_WORDS * HERC_TEX_UPLOAD_Y_ROWS };

extern unsigned char g_host_vram[18][0x10000]; /* src/pc/host_gpu_storage.c */
#define indexed_vram ((unsigned char *)(void *)g_host_vram)

#endif
