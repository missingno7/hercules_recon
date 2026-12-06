#ifndef HERCULES_PORT_NATIVE_GRAPHICS_H
#define HERCULES_PORT_NATIVE_GRAPHICS_H

#include <windows.h>

#ifdef __cplusplus
extern "C" {
#endif
UINT WINAPI native_video_set_palette_entries(HPALETTE, UINT, UINT, const PALETTEENTRY *);
UINT WINAPI native_video_realize_palette(HDC);
int WINAPI native_video_stretch_dibits(HDC, int, int, int, int, int, int, int, int,
                                      const void *, const BITMAPINFO *, UINT, DWORD);
BOOL WINAPI native_video_gdi_flush(void);
int WINAPI native_video_release_dc(HWND, HDC);
BOOL WINAPI native_video_invalidate_rect(HWND, const RECT *, BOOL);
void __cdecl native_video_return_windowed(void);
#ifdef __cplusplus
}
#endif

#endif
