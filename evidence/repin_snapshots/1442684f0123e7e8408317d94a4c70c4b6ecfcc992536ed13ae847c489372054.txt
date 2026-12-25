/* ENG1 background tile layer (RVA 0x2fa0..0x3270). */
#include "tile_draw_storage.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned long u32;

typedef char tile_draw_32bit_ulong[(sizeof(u32) == 4) ? 1 : -1];
typedef char tile_draw_16bit_word[(sizeof(u16) == 2) ? 1 : -1];

/* One screen of background tiles: runs of consecutive tile numbers become one primitive. */
typedef struct TileSprite {
    u32 tag;                    /* 0x00 */
    u32 color;                  /* 0x04: r, g, b, code */
    short x, y;                 /* 0x08 */
    u8 u, v;                    /* 0x0c */
    u16 clut;                   /* 0x0e */
    short w, h;                 /* 0x10 */
} TileSprite;

typedef struct TileQuad {
    u32 tag;                    /* 0x00 */
    u32 color;                  /* 0x04 */
    short x0, y0;               /* 0x08 */
    u8 u0, v0;                  /* 0x0c */
    u16 clut;                   /* 0x0e */
    short x1, y1;               /* 0x10 */
    u8 u1, v1;                  /* 0x14 */
    u16 tpage;                  /* 0x16 */
    short x2, y2;               /* 0x18 */
    u8 u2, v2;                  /* 0x1c */
    u16 pad_1e;
    short x3, y3;               /* 0x20 */
    u8 u3, v3;                  /* 0x24 */
    u16 pad_26;
} TileQuad;

typedef struct TileModePrim {
    u32 tag;
    u32 code[2];
} TileModePrim;

typedef struct TileFrame {
    u8 unknown_00[0x70];
    TileModePrim mode[2];       /* 0x70 */
    u32 list[2];                /* 0x88 */
} TileFrame;

typedef char tile_quad_size[(sizeof(TileQuad) == 0x28) ? 1 : -1];
typedef char tile_sprite_size[(sizeof(TileSprite) == 0x14) ? 1 : -1];
typedef char tile_frame_size[(sizeof(TileFrame) == 0x90) ? 1 : -1];

extern short *g_header_pointer_70d44;
extern u32 g_frame_global_70cf8;
extern TileQuad *g_frame_global_73484;
extern TileFrame *g_dispatch_frame_current_71ec4;

/* RVA 0x2ff0 */
void __cdecl eng1_tile_draw_2ff0(const long *position)
{
    int column, first_column, row;
    int width, height;
    TileQuad *p;
    short *map;
    u32 color;
    int x, y;
    int fraction_x, fraction_y;
    int screen_x, screen_y;
    int count, run;
    short tile, next;
    int bits, kind, page;
    int u, v;
    u16 tpage[2] = { 0x9c, 0x9e };

    color = (g_frame_global_70cf8 & 0xffffff) | 0x2c000000;
    map = g_header_pointer_70d44;
    p = g_frame_global_73484;
    width = *map++;
    height = *map++;
    x = position[0];
    y = position[1];
    fraction_x = x & 0xf;
    fraction_y = y & 0xf;
    first_column = (x >> 4) % width;
    row = y >> 4;
    for (screen_y = -fraction_y; screen_y < 0x110 - fraction_y; screen_y += 0x10) {
        if (row >= 0 && row < height) {
            column = first_column;
            count = 0;
            do {
                tile = map[row * width + column];
                run = 0;
                screen_x = count * 0x10 - fraction_x;
                do {
                    column++;
                    if (column >= width)
                        column = 0;
                    next = map[row * width + column];
                    run += 0x10;
                    count++;
                } while (count <= 20 && tile + run == next);
                p->color = color;
                p->clut = g_frame_global_73480;
                bits = tile;
                page = (bits >> 8) & 1;
                u = bits & 0xf8;
                v = (bits >> 8) & 0xf8;
                kind = bits & 3;
                p->tag = g_dispatch_frame_current_71ec4->list[page];
                g_dispatch_frame_current_71ec4->list[page] = (u32)p;
                if (kind) {
                    p->tpage = tpage[page];
                    p->x0 = screen_x;
                    p->y0 = screen_y;
                    p->x1 = screen_x + run;
                    p->y1 = screen_y;
                    p->x2 = screen_x;
                    p->y2 = screen_y + 0x10;
                    p->x3 = screen_x + run;
                    p->y3 = screen_y + 0x10;
                    p->u0 = u;
                    p->v0 = v;
                    p->u1 = u + (run >> (kind & 1)) - 1;
                    p->v1 = v;
                    p->u2 = u;
                    p->v2 = v - ((kind & 2) << 2) + 0xf;
                    p->u3 = u + (run >> (kind & 1)) - 1;
                    p->v3 = v - ((kind & 2) << 2) + 0xf;
                    p++;
                } else {
                    TileSprite *s = (TileSprite *)p;

                    ((u8 *)&s->color)[3] = 0x64;
                    s->x = screen_x;
                    s->y = screen_y;
                    s->w = run;
                    s->h = 0x10;
                    s->u = u;
                    s->v = v;
                    p = (TileQuad *)(s + 1);
                }
            } while (count <= 20);
        }
        row++;
    }
    g_dispatch_frame_current_71ec4->mode[0].tag = g_dispatch_frame_current_71ec4->list[0];
    g_dispatch_frame_current_71ec4->list[0] = (u32)&g_dispatch_frame_current_71ec4->mode[0];
    g_dispatch_frame_current_71ec4->mode[1].tag = g_dispatch_frame_current_71ec4->list[1];
    g_dispatch_frame_current_71ec4->list[1] = (u32)&g_dispatch_frame_current_71ec4->mode[1];
    g_frame_global_73484 = p;
}

extern long g_camera_x_70ca0;
extern long g_camera_y_70ca4;
typedef struct TileEngineInterfaceHead {
    unsigned long signature;
    unsigned char *context_004;
} TileEngineInterfaceHead;
extern TileEngineInterfaceHead g_engine_interface;

/* ENG1 0x2fa0: signed division truncates toward zero on both axes. */
void eng1_frame_target_002fa0(void)
{
    long coordinates[3];
    coordinates[0] = g_camera_x_70ca0 / 8;
    coordinates[1] = g_camera_y_70ca4 / 4;
    if (g_engine_interface.context_004[0] == 11)
        coordinates[1] -= 0x40;
    eng1_tile_draw_2ff0(coordinates);
}
