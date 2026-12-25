/* HERCULES.EXE original object 0x6440..0x75d0: DirectDraw graphics
 * One unit from host_graphics_06440.cpp, host_bitmap_copy.cpp, graphics_update.cpp, graphics_palette_helpers.cpp,
 * host_palette_entries.cpp, host_color_fill.cpp, graphics_palette.cpp, graphics_surface_setup.cpp,
 * display_mode_transition.cpp, display_mode_setter.c, graphics_lock.cpp, graphics_unlock.cpp,
 * host_graphics_startup.cpp, host_graphics_tables.cpp, cleanup_services.c and the storage files of its cells. The
 * order of functions, initialized data and zero storage is the original's; names are working names. */
/* Measured compiler steering (owner ruling 2026-12-24 on headers): with math.h in front the scaled copy at 0x6530
 * keeps its operand order; time.h, io.h and others do the same. Not a claim about the original includes. */
#include <math.h>
#include <windows.h>
#include <ddraw.h>
#include <stdio.h>
#include <string.h>
#include <stddef.h>
#include <stdlib.h>
#include "display_mode_contract.h"
#include "host_graphics_table_storage.h"
#include "host_color_cache.h"
extern "C" {

extern HWND g_fatal_owner_window;
extern BYTE g_fatal_suppress_dialog;
extern unsigned char g_exe_ba01f0;
extern BYTE *g_exe_ba0210;
extern DWORD g_exe_ba0214;

extern int __cdecl archive_open(const char *path, const char *ignored_mode);
extern char g_open_mode_rb[];             /* "rb" at 35fe4, a variable of the file unit */
extern size_t __cdecl archive_read(void *destination, size_t item_size, size_t item_count, int handle);
extern int __cdecl archive_close(int handle);
extern void __cdecl graphics_native_06780(short index, BYTE red, BYTE green, BYTE blue);

/* @zero-storage begin: this object's zero storage in original address order; it stands here because a private cell is among it.
 * Explicit zero initializers keep definition order in VC5's .bss; names are provisional. */
LONG g_exe_91c480 = 0;                                                   /* 51c480 */
unsigned char g_host_graphics_shade_51c488[256][256] = {0};              /* 51c488 */
BYTE g_exe_92c488 = 0;                                                   /* 52c488 */
LONG g_exe_92c48c = 0;                                                   /* 52c48c */
HostGraphicsTableBlock g_host_graphics_tables_52c490 = {0};              /* 52c490 */
unsigned char g_exe_96e3d0 = 0;                                          /* 56e3d0 */
DWORD g_exe_96e3d4 = 0;                                                  /* 56e3d4 */
unsigned char *g_exe_96e3d8 = 0;                                         /* 56e3d8 */
HPALETTE g_exe_96e3dc = 0;                                               /* 56e3dc */
int g_exe_96e3e0 = 0;                                                    /* 56e3e0 */
IDirectDraw *g_exe_96e3e4 = 0;                                           /* 56e3e4 */
IDirectDrawSurface *g_exe_96e3e8 = 0;                                    /* 56e3e8 */
IDirectDrawSurface *g_exe_96e3ec = 0;                                    /* 56e3ec */
IDirectDrawPalette *g_exe_96e3f0 = 0;                                    /* 56e3f0 */
BITMAPINFO *g_exe_96e3f4 = 0;                                            /* 56e3f4 */
LOGPALETTE *g_exe_96e3f8 = 0;                                            /* 56e3f8 */
HPALETTE g_exe_96e3fc = 0;                                               /* 56e3fc */
HDC g_exe_96e400 = 0;                                                    /* 56e400 */
HBITMAP g_exe_96e404 = 0;                                                /* 56e404 */
static BYTE s_text_sequence = 0;                                         /* 56e408 */
/* @zero-storage end; the last four cells follow the functions */
static BYTE s_shade_level = 0x80;

void __cdecl host_06440(int x, int y, const char *text)
{
    HDC dc;
    char line[256];

    sprintf(line, "(%c) %s ", (++s_text_sequence & 7) + '0', text);
    if (g_fatal_suppress_dialog) {
        if (g_exe_96e3ec)
            g_exe_96e3ec->GetDC(&dc);
        TextOutA(dc, x, y, line, strlen(line));
        if (g_exe_96e3ec)
            g_exe_96e3ec->ReleaseDC(dc);
    } else {
        dc = GetDC(NULL);
        TextOutA(dc, x, y, line, strlen(line));
        ReleaseDC(g_fatal_owner_window, dc);
    }
}
// Bitmap resampling. Float ratios and x87 accumulation preserve the observed sampling boundaries.
void __cdecl graphics_native_06530(unsigned char *source,
    int source_width,int source_height,int source_pitch,unsigned char *target,
    int target_width,int target_height,int target_pitch)
{
    float step_x,step_y,x,y;
    int row,column,offset;
    if (!source || source_width<1 || source_height<1 || source_pitch<source_width ||
        !target || target_width<1 || target_height<1 || target_pitch<target_width)
        return;
    step_x=(float)source_width/target_width;
    step_y=(float)source_height/target_height;
    y=0.0f;
    for (row=target_height;row>0;--row) {
        x=0.0f;
        column=0;
        offset=(int)y*source_pitch;
        for (;column<target_width;++column) {
            target[column]=source[offset+(int)x];
            x+=step_x;
        }
        target+=target_pitch;
        y+=step_y;
    }
}

extern unsigned char g_exe_43a590;
extern int g_exe_ba0220;
extern int g_exe_ba0224;

void __cdecl graphics_native_06620(void)
{
    RECT client_rect;
    HDC dc;

    if (g_exe_43a590 == 0)
        return;
    g_exe_43a590 = 0;
    if (g_exe_96e400 != 0 && g_exe_96e3d8 != 0) {
        if (g_fatal_suppress_dialog != 0) {
            if (g_exe_96e3e8 != 0)
                g_exe_96e3e8->Flip(0, DDFLIP_WAIT);
        } else {
            StretchDIBits(g_exe_96e400, 0, 0, g_exe_ba0220, g_exe_ba0224,
                0, 0, 320, 240, g_exe_96e3d8, g_exe_96e3f4,
                DIB_RGB_COLORS, SRCCOPY);
            GdiFlush();
        }
    } else if (g_fatal_owner_window != 0) {
        dc = GetDC(g_fatal_owner_window);
        GetClientRect(g_fatal_owner_window, &client_rect);
        FillRect(dc, &client_rect, (HBRUSH)(COLOR_WINDOW + 1));
        ReleaseDC(g_fatal_owner_window, dc);
    }
}

typedef char palette_fill_fx_size_is_100[(sizeof(DDBLTFX) == 0x64) ? 1 : -1];
typedef char palette_fill_fx_offset_is_50[(offsetof(DDBLTFX, dwFillColor) == 0x50) ? 1 : -1];

extern unsigned char __cdecl graphics_native_06850(int red, int green, int blue);
extern void __cdecl graphics_native_06620(void);

UINT __cdecl graphics_native_06700(int palette_mode)
{
    UINT realized;

    if (g_exe_96e400 == 0 || g_exe_96e3fc == 0 ||
        g_fatal_suppress_dialog != 0)
        return 0;

    if (palette_mode == 0x311)
        UnrealizeObject(g_exe_96e3fc);

    SelectPalette(g_exe_96e400, g_exe_96e3fc, palette_mode == 0x311);
    realized = RealizePalette(g_exe_96e400);
    g_exe_43a590 = 1;
    graphics_native_06620();
    return realized;
}

typedef char palette_offsets[(offsetof(LOGPALETTE,palPalEntry)==4 && sizeof(PALETTEENTRY)==4 && offsetof(BITMAPINFO,bmiColors)==40 && sizeof(RGBQUAD)==4)?1:-1];
void __cdecl graphics_native_06780(short index,BYTE red,BYTE green,BYTE blue)
{
    if (index==0 || index==255)
        red=green=blue=(BYTE)index;
    g_exe_96e3f4->bmiColors[index].rgbRed=red;
    g_exe_96e3f8->palPalEntry[index].peRed=red;
    g_exe_96e3f4->bmiColors[index].rgbGreen=green;
    g_exe_96e3f8->palPalEntry[index].peGreen=green;
    g_exe_96e3f4->bmiColors[index].rgbBlue=blue;
    g_exe_96e3f8->palPalEntry[index].peBlue=blue;
    g_exe_96e3f8->palPalEntry[index].peFlags=4;
    g_exe_96e3f4->bmiColors[index].rgbReserved=0;
}
void __cdecl host_palette_get_rgb_6810(short index,BYTE *red,BYTE *green,BYTE *blue)
{
    *red=g_exe_96e3f8->palPalEntry[index].peRed;
    *green=g_exe_96e3f8->palPalEntry[index].peGreen;
    *blue=g_exe_96e3f8->palPalEntry[index].peBlue;
}

typedef char fill_fx_layout[(sizeof(DDBLTFX)==100 && offsetof(DDBLTFX,dwFillColor)==80)?1:-1];
BYTE __cdecl graphics_native_06850(int red,int green,int blue)
{
    unsigned int distance,best,index;
    int difference;
    BYTE result;
    BYTE *entry=(BYTE *)g_exe_96e3f8->palPalEntry;
    for (index=0;index<256;++index) {
        difference=red-*entry++;
        distance=(green-*entry)*(green-*entry);
        ++entry;
        distance+=difference*difference;
        difference=blue-*entry;
        entry+=2;
        distance+=difference*difference;
        if (index==0 || distance<best) {
            best=distance;
            result=(BYTE)index;
            if (distance==0)
                break;
        }
    }
    return result;
}

void __cdecl host_068c0(const char *name)
{
    int handle;
    int i;
    long color;
    int row;

    handle = archive_open(name, g_open_mode_rb);
    for (i = 0; i < 256; i++) {
        archive_read(&color, 3, 1, handle);
        graphics_native_06780(i, (BYTE)color, (BYTE)(color >> 8), (BYTE)(color >> 16));
    }
    archive_read(g_host_graphics_tables_52c490.average, 0x40000, 1, handle);
    archive_read(g_host_graphics_shade_51c488, 0x10000, 1, handle);
    archive_read(g_host_graphics_tables_52c490.remap, 0x1f00, 1, handle);
    archive_close(handle);
    g_exe_96e3e0 = 0;
    for (row = 1; row < 32; row++) {
        for (i = 0; i < 256; i++) {
            if (g_host_graphics_tables_52c490.remap[row][i] != g_host_graphics_tables_52c490.remap[row - 1][i]) {
                g_exe_96e3e0 = 1;
                break;
            }
        }
    }
}

typedef char palette_entry_offset_4[(offsetof(LOGPALETTE,palPalEntry)==4)?1:-1];
typedef char palette_entry_size_4[(sizeof(PALETTEENTRY)==4)?1:-1];
extern int g_exe_91c46c;
extern void __cdecl graphics_native_07140(void);
extern void __cdecl graphics_native_06ee0(int, int, int);
extern UINT __cdecl graphics_native_06700(int);

void __cdecl graphics_native_069a0(unsigned char wait)
{
    g_exe_91c46c = 1;
    graphics_native_07140();
    graphics_native_06ee0(0, 0, 0);
    graphics_native_06620();
    if (g_fatal_suppress_dialog != 0) {
        g_exe_96e3e4->WaitForVerticalBlank(DDWAITVB_BLOCKBEGIN, 0);
        if (g_exe_96e3f0 != 0)
            g_exe_96e3f0->SetEntries(0, 0, 256, g_exe_96e3f8->palPalEntry);
        if (wait != 0)
            g_exe_96e3e4->WaitForVerticalBlank(DDWAITVB_BLOCKEND, 0);
        if (wait != 0)
            g_exe_96e3e4->WaitForVerticalBlank(DDWAITVB_BLOCKBEGIN, 0);
    } else {
        SetPaletteEntries(g_exe_96e3fc, 0, 256, g_exe_96e3f8->palPalEntry);
        graphics_native_06700(0);
    }
}

typedef char ddraw_desc_is_108[(sizeof(DDSURFACEDESC) == 0x6c) ? 1 : -1];
typedef char ddraw_caps_is_4[(sizeof(DDSCAPS) == 4) ? 1 : -1];
typedef char palette_entry_is_4[(sizeof(PALETTEENTRY) == 4) ? 1 : -1];

void __cdecl graphics_native_06a60(DWORD width, DWORD height)
{
    DDSCAPS surface_caps;
    PALETTEENTRY palette_entries[256];
    DWORD index;

    g_exe_96e3e4->SetDisplayMode(width, height, 8);

    if (g_exe_96e3ec != 0) {
        g_exe_96e3ec->Release();
        g_exe_96e3ec = 0;
    }
    if (g_exe_96e3e8 != 0) {
        g_exe_96e3e8->Release();
        g_exe_96e3e8 = 0;
    }
    if (g_exe_96e3f0 != 0) {
        g_exe_96e3f0->Release();
        g_exe_96e3f0 = 0;
    }

    {
        DDSURFACEDESC surface_desc;
        memset(&surface_desc, 0, sizeof surface_desc);
        surface_desc.dwSize = sizeof(surface_desc);
        surface_desc.dwFlags = DDSD_CAPS | DDSD_BACKBUFFERCOUNT;
        surface_desc.dwBackBufferCount = 2;
        surface_desc.ddsCaps.dwCaps = DDSCAPS_SYSTEMMEMORY |
            DDSCAPS_PRIMARYSURFACE | DDSCAPS_FLIP | DDSCAPS_COMPLEX;
        g_exe_96e3d4 = 2;
        if (g_exe_96e3e4->CreateSurface(&surface_desc, &g_exe_96e3e8, 0) != 0) {
            surface_desc.dwBackBufferCount = 1;
            g_exe_96e3d4 = 1;
            g_exe_96e3e4->CreateSurface(&surface_desc, &g_exe_96e3e8, 0);
        }
    }

    surface_caps.dwCaps = DDSCAPS_BACKBUFFER;
    if (g_exe_96e3e8 != 0) {
        g_exe_96e3e8->GetAttachedSurface(&surface_caps, &g_exe_96e3ec);
    }

    for (index = 0; index < 256; ++index) {
        palette_entries[index].peBlue = 0;
        palette_entries[index].peGreen = 0;
        palette_entries[index].peRed = 0;
        palette_entries[index].peFlags = 4;
    }
    g_exe_96e3e4->CreatePalette(DDPCAPS_8BIT, palette_entries,
                                &g_exe_96e3f0, 0);
    if (g_exe_96e3e8 != 0)
        g_exe_96e3e8->SetPalette(g_exe_96e3f0);
}

typedef char sdk_dword_4[(sizeof(DWORD)==4)?1:-1];
typedef char sdk_long_4[(sizeof(LONG)==4)?1:-1];
typedef char sdk_hwnd_4[(sizeof(HWND)==4)?1:-1];
typedef char sdk_menu_4[(sizeof(HMENU)==4)?1:-1];
typedef char sdk_rect_16[(sizeof(RECT)==16)?1:-1];
typedef char sdk_placement_44[(sizeof(WINDOWPLACEMENT)==44)?1:-1];
typedef char sdk_showcmd_offset_8[(offsetof(WINDOWPLACEMENT,showCmd)==8)?1:-1];
extern int g_exe_96e40c;
extern int g_exe_91c44c;
extern HMENU g_exe_96e414;
extern unsigned char g_exe_96e410;

extern void __cdecl graphics_native_03770(void);
extern void __cdecl graphics_native_05a50(void);
extern void __cdecl graphics_native_06530(unsigned char *, int,
                                          int, int,
                                          unsigned char *, int,
                                          int, int);
extern void __cdecl graphics_native_069a0(unsigned char value);
extern void __cdecl graphics_native_06a60(DWORD width,
                                          DWORD height);
extern void __cdecl graphics_native_06ff0(void);

void __cdecl cleanup_native_6bb0(void)
{
    int index;
    DWORD previous_width;
    IDirectDraw *device;

    if (g_exe_96e40c != 0)
        return;
    if (g_exe_96e3d0 == g_fatal_suppress_dialog)
        return;

    g_exe_96e40c = 1;
    if (g_exe_91c44c != 0)
        graphics_native_03770();

    if (g_exe_96e3d0 != 0) {
        graphics_native_07140();
        g_exe_92e390.length = 0x2c;
        GetWindowPlacement(g_fatal_owner_window, &g_exe_92e390);
        if (g_exe_92e390.showCmd == 3)
            ShowWindow(g_fatal_owner_window, 9);
        GetWindowRect(g_fatal_owner_window, &g_exe_92e3c0);
        if (g_exe_96e414 == 0) {
            g_exe_96e414 = GetMenu(g_fatal_owner_window);
            SetMenu(g_fatal_owner_window, 0);
        }

        g_exe_92c48c = SetWindowLongA(g_fatal_owner_window, -20, 8);
        g_exe_91c480 = SetWindowLongA(g_fatal_owner_window, -16, (LONG)0x80000000);
        SetWindowPos(g_fatal_owner_window, 0, 0, 0, GetSystemMetrics(0),
                     GetSystemMetrics(1), 0x44);

        if (g_exe_96e410 == 0) {
            g_exe_96e410 = 1;
            ShowCursor(0);
        }

        g_fatal_suppress_dialog = g_exe_96e3d0;
        g_exe_96e3e4->SetCooperativeLevel(g_fatal_owner_window, 0x55);
        previous_width = g_exe_ba0214;
        graphics_native_06a60(0x140, 0xf0);
        graphics_native_05a50();
        graphics_native_06ff0();
        graphics_native_06530(g_exe_96e3d8, 0x140, 0xf0,
                              previous_width, g_exe_ba0210,
                              0x140, 0xf0, g_exe_ba0214);
        graphics_native_07140();
    } else {
        for (index = 0; index < (int)g_exe_96e3d4; ++index) {
            graphics_native_06ff0();
            graphics_native_07140();
            g_exe_43a590 = 1;
            graphics_native_06620();
        }

        graphics_native_06ff0();
        previous_width = g_exe_ba0214;
        g_exe_ba0214 = 0x140;
        graphics_native_06530(g_exe_ba0210, 0x140, 0xf0,
                              previous_width, g_exe_96e3d8,
                              0x140, 0xf0, 0x140);
        g_exe_ba0210 = g_exe_96e3d8;
        graphics_native_07140();

        device = g_exe_96e3e4;
        g_fatal_suppress_dialog = g_exe_96e3d0;
        device->RestoreDisplayMode();
        g_exe_96e3e4->SetCooperativeLevel(g_fatal_owner_window, 0x0c);

        if (g_exe_96e414 != 0) {
            SetMenu(g_fatal_owner_window, g_exe_96e414);
            g_exe_96e414 = 0;
        }

        SetWindowLongA(g_fatal_owner_window, -20, g_exe_92c48c);
        SetWindowLongA(g_fatal_owner_window, -16, g_exe_91c480);
        SetWindowPos(g_fatal_owner_window, 0,
                     g_exe_92e3c0.left, g_exe_92e3c0.top,
                     g_exe_92e3c0.right - g_exe_92e3c0.left,
                     g_exe_92e3c0.bottom - g_exe_92e3c0.top, 0x14);
        graphics_native_05a50();

        if (g_exe_96e410 != 0) {
            g_exe_96e410 = 0;
            ShowCursor(1);
        }
        InvalidateRect(0, 0, 1);
    }

    g_exe_43a590 = 1;
    graphics_native_06620();
    graphics_native_069a0(1);
    g_exe_96e40c = 0;
}

unsigned short __cdecl cleanup_native_6ec0(unsigned short value)
{
    g_exe_96e3d0 = (unsigned char)value;
    return g_fatal_suppress_dialog;
}
void __cdecl graphics_native_06ee0(int red,int green,int blue)
{
    if (g_exe_ba01f0!=0)
        return;
    if (g_host_color_cache_56e418.red!=(BYTE)red ||
        g_host_color_cache_56e418.green!=(BYTE)green ||
        g_host_color_cache_56e418.blue!=(BYTE)blue) {
        g_host_color_cache_56e418.blue=(BYTE)blue;
        g_host_color_cache_56e418.green=(BYTE)green;
        g_host_color_cache_56e418.red=(BYTE)red;
        g_host_color_cache_56e418.index=graphics_native_06850((BYTE)red,(BYTE)green,(BYTE)blue);
    }
    if (g_fatal_suppress_dialog!=0) {
        DDBLTFX fx;
        memset(&fx,0,sizeof(fx));
        fx.dwSize=sizeof(fx);
        fx.dwFillColor=g_host_color_cache_56e418.index;
        if (g_exe_96e3ec!=0)
            g_exe_96e3ec->Blt(0,0,0,DDBLT_COLORFILL|DDBLT_WAIT,&fx);
    } else {
        g_exe_ba0210=g_exe_96e3d8;
        g_exe_ba0214=320;
        if (g_exe_96e3d8!=0)
            memset(g_exe_96e3d8,g_host_color_cache_56e418.index,320*240);
    }
    g_exe_43a590=1;
}

typedef char graphics_tail_ddsurfacedesc_is_108[(sizeof(DDSURFACEDESC)==0x6c)?1:-1];
extern void __cdecl cleanup_native_6bb0(void);
void __cdecl graphics_native_06ff0(void)
{
    if (g_exe_ba01f0 != 0)
        return;
    if (g_fatal_suppress_dialog != 0) {
        if (g_exe_96e3e8 != 0 &&
            g_exe_96e3e8->IsLost() == DDERR_SURFACELOST)
            g_exe_96e3e8->Restore();
        {
            DDSURFACEDESC surface_desc;
            memset(&surface_desc, 0, sizeof surface_desc);
            IDirectDrawSurface *surface = g_exe_96e3ec;
            surface_desc.dwSize = sizeof(surface_desc);
            if (surface != 0 &&
                surface->Lock(0, &surface_desc, DDLOCK_WAIT, 0) != DD_OK) {
                cleanup_native_6ec0(0);
                cleanup_native_6bb0();
                return;
            }
            g_exe_ba0214 = surface_desc.lPitch;
            g_exe_ba0210 = (BYTE *)surface_desc.lpSurface;
            g_exe_ba01f0 = 1;
        }
    } else {
        g_exe_ba0214 = 0x140;
        g_exe_ba0210 = g_exe_96e3d8;
        g_exe_ba01f0 = 1;
    }
}

void __cdecl host_070c0(BYTE shade)
{
    DWORD offset;
    int y;
    unsigned int x;
    BYTE *pixel;

    if (shade != 0xff) {
        s_shade_level = shade;
        return;
    }
    if (s_shade_level != 0x80 && g_exe_ba0210 && g_exe_ba01f0) {
        offset = 0;
        for (y = 0; y < 240; y++) {
            for (x = 0; x < 320; x++) {
                pixel = &g_exe_ba0210[offset + x];
                *pixel = g_host_graphics_shade_51c488[s_shade_level][*pixel];
            }
            offset += g_exe_ba0214;
        }
    }
}

void __cdecl graphics_native_07140(void)
{
    if (g_exe_ba01f0 == 0)
        return;
    if (g_fatal_suppress_dialog != 0 && g_exe_96e3ec != 0)
        g_exe_96e3ec->Unlock(0);
    g_exe_ba01f0 = 0;
}

typedef char startup_log_palette_size[(sizeof(LOGPALETTE) == 8) ? 1 : -1];
typedef char startup_bitmap_info_size[(sizeof(BITMAPINFO) == 44) ? 1 : -1];
typedef char startup_mode_desc_size[(sizeof(DDSURFACEDESC) == 108) ? 1 : -1];
typedef char startup_mode_bits_offset[(offsetof(DDSURFACEDESC, ddpfPixelFormat) +
    offsetof(DDPIXELFORMAT, dwRGBBitCount) == 0x54) ? 1 : -1];
extern int g_host_graphics_reciprocal_68e918[2048];
extern void __cdecl graphics_native_071a0(void);
extern void __cdecl archive_fatal(const char *);

HRESULT WINAPI host_graphics_mode_callback_7170(LPDDSURFACEDESC mode, LPVOID ignored)
{
    if (mode->ddpfPixelFormat.dwRGBBitCount == 8 && mode->dwWidth == 320 &&
        mode->dwHeight == 240) {
        g_exe_92c488 = 1;
        return DDENUMRET_CANCEL;
    }
    return DDENUMRET_OK;
}

/* Shared working SDK-width view; original source/prototype remains unproved. */
void __cdecl graphics_native_071a0(void)
{
    int column,row,value;
    unsigned char *clear = (unsigned char *)&g_host_graphics_tables_52c490;
    for (row=0;row<256;++row)
        graphics_native_06780(row,row,row,row);
    for (row=0;row<256;++row)
        for (column=0;column<256;++column) {
            value=row*column;
            g_host_graphics_shade_51c488[row][column]=(unsigned char)((value>>7)>255?255:(value>>7));
        }
    for (row=0;row<256;++row)
        for (column=0;column<256;++column) {
            g_host_graphics_tables_52c490.average[row][column]=(unsigned char)((row+column)>>1);
            g_host_graphics_tables_52c490.add[row][column]=(unsigned char)((row+column)>255?255:(row+column));
            g_host_graphics_tables_52c490.subtract[row][column]=(unsigned char)((column-row)<0?0:(column-row));
            g_host_graphics_tables_52c490.half_add[row][column]=(unsigned char)(((row>>1)+column)>255?255:((row>>1)+column));
        }
    /* Native32-row identity ramp extends beyond logical31-row remap. */
    for (row=0;row<32;++row)
        for (column=0;column<256;++column)
            clear[row*256+column]=(unsigned char)column;
    graphics_native_069a0(1);
}

void __cdecl host_service_72a0(void)
{
    int index;
    HRESULT status;
    g_host_graphics_reciprocal_68e918[0] = 0;
    for (index = 1; index < 2048; ++index)
        g_host_graphics_reciprocal_68e918[index] = 0x40000000 / index;
    g_exe_96e400 = GetDC(g_fatal_owner_window);
    if (g_exe_96e400 == 0)
        archive_fatal("PC_Mainhdc");
    g_exe_96e3f8 = (LOGPALETTE *)malloc(sizeof(LOGPALETTE) + 256 * sizeof(PALETTEENTRY));
    if (g_exe_96e3f8 == 0)
        archive_fatal("PC_LogPal");
    memset(g_exe_96e3f8, 0, sizeof(LOGPALETTE) + 256 * sizeof(PALETTEENTRY));
    g_exe_96e3f8->palNumEntries = 256;
    g_exe_96e3f8->palVersion = 0x300;
    g_exe_96e3f4 = (BITMAPINFO *)malloc(sizeof(BITMAPINFO) + 256 * sizeof(RGBQUAD));
    if (g_exe_96e3f4 == 0)
        archive_fatal("PC_BitmapInfo");
    memset(g_exe_96e3f4, 0, sizeof(BITMAPINFO) + 256 * sizeof(RGBQUAD));
    g_exe_96e3f4->bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    g_exe_96e3f4->bmiHeader.biPlanes = 1;
    g_exe_96e3f4->bmiHeader.biBitCount = 8;
    g_exe_96e3f4->bmiHeader.biCompression = BI_RGB;
    g_exe_96e3f4->bmiHeader.biWidth = 320;
    g_exe_96e3f4->bmiHeader.biHeight = -240;
    g_exe_96e3d8 = 0;
    g_exe_96e404 = CreateDIBSection(g_exe_96e400, g_exe_96e3f4, DIB_RGB_COLORS,
                                   (void **)&g_exe_96e3d8, 0, 0);
    g_exe_96e3fc = CreatePalette(g_exe_96e3f8);
    if (g_exe_96e3fc == 0)
        archive_fatal("CreatePalette()");
    g_exe_96e3dc = SelectPalette(g_exe_96e400, g_exe_96e3fc, FALSE);
    graphics_native_06ff0();
    graphics_native_071a0();
    status = DirectDrawCreate(0, &g_exe_96e3e4, 0);
    if (status != DD_OK)
        archive_fatal("DirectDrawCreate()");
    status = g_exe_96e3e4->SetCooperativeLevel(g_fatal_owner_window, 0x55);
    if (status != DD_OK)
        archive_fatal("SetCooperativeLevel()");
    g_exe_92c488 = 0;
    status = g_exe_96e3e4->EnumDisplayModes(0, 0, 0, host_graphics_mode_callback_7170);
    if (status != DD_OK)
        archive_fatal("EnumDisplayModes()");
    status = g_exe_96e3e4->SetCooperativeLevel(g_fatal_owner_window, 0x0c);
    if (status != DD_OK)
        archive_fatal("SetCooperativeLevel()");
}

#define RELEASE_COM(slot) \
    do { \
        if ((slot) != 0) { \
            (slot)->Release(); \
            (slot) = 0; \
        } \
    } while (0)

void __cdecl cleanup_native_74c0(void)
{
    cleanup_native_6ec0(0);
    cleanup_native_6bb0();

    RELEASE_COM(g_exe_96e3ec);
    RELEASE_COM(g_exe_96e3e8);
    RELEASE_COM(g_exe_96e3f0);
    RELEASE_COM(g_exe_96e3e4);

    if (g_exe_96e3fc != 0 && g_exe_96e400 != 0) {
        SelectPalette(g_exe_96e400, g_exe_96e3dc, 0);
        DeleteObject(g_exe_96e3fc);
        g_exe_96e3fc = 0;
    }

    if (g_exe_96e3f8 != 0) {
        free(g_exe_96e3f8);
        g_exe_96e3f8 = 0;
    }
    if (g_exe_96e3f4 != 0) {
        free(g_exe_96e3f4);
        g_exe_96e3f4 = 0;
    }
    if (g_exe_96e400 != 0) {
        ReleaseDC(g_fatal_owner_window, g_exe_96e400);
        g_exe_96e400 = 0;
    }
    if (g_exe_96e404 != 0) {
        DeleteObject(g_exe_96e404);
        g_exe_96e404 = 0;
    }

    InvalidateRect(0, 0, 1);
}
}
/* @zero-storage begin: this object's zero storage in original address order.
 * Explicit zero initializers keep definition order in VC5's .bss; names are provisional. */
extern "C" {
int g_exe_96e40c = 0;                                                    /* 56e40c */
unsigned char g_exe_96e410 = 0;                                          /* 56e410 */
HMENU g_exe_96e414 = 0;                                                  /* 56e414 */
HostColorCache g_host_color_cache_56e418 = {0};                          /* 56e418 */
}
/* @zero-storage end */
