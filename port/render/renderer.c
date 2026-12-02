#include "renderer.h"
#include "../cpu_video.h"

extern void __cdecl host_0a710(void *, unsigned long *);
extern unsigned short __cdecl host_0a640(unsigned char *, int, int, int, int, int, int);
extern int __cdecl host_0a8f0(void *, int, int);
extern void __cdecl host_05760(int, const char *);
extern void __cdecl host_0ac40(void);

static void classic_clear(PortClear clear, unsigned char r, unsigned char g, unsigned char b)
{ clear(r, g, b); }
static bool classic_present(PortPresent present, const unsigned char *pixels, const unsigned char *palette)
{ return !present || present(pixels, palette); }
static const PortRendererBackend classic = {
    cpu_video_submit_slots, host_0a710, host_0a640, host_0a8f0,
    cpu_video_set_shade, host_05760, cpu_video_palette_entry, host_0ac40, classic_clear, classic_present
};
static const PortRendererBackend *active = &classic;

bool port_renderer_set_backend(const PortRendererBackend *b)
{
    if (b && (!b->submit || !b->upload_rect || !b->upload_page || !b->move_rect ||
              !b->shade || !b->palette || !b->palette_entry || !b->flush || !b->clear || !b->present))
        return false;
    active = b ? b : &classic;
    return true;
}
int port_renderer_submit(renderer_raw32 table, bool suppress, renderer_u32 slots)
{ return active->submit(table, suppress, slots); }
void port_renderer_upload_rect(void *r, unsigned long *p) { active->upload_rect(r, p); }
unsigned short port_renderer_upload_page(unsigned char *p, int tp, int abr, int x, int y, int w, int h)
{ return active->upload_page(p, tp, abr, x, y, w, h); }
int port_renderer_move_rect(void *r, int x, int y) { return active->move_rect(r, x, y); }
int __cdecl port_renderer_shade(int shade) { return active->shade(shade); }
void port_renderer_palette(int level, const char *path) { active->palette(level, path); }
void port_renderer_palette_entry(short i, unsigned char r, unsigned char g, unsigned char b)
{ active->palette_entry(i, r, g, b); }
void __cdecl port_renderer_flush(void) { active->flush(); }
void port_renderer_clear(PortClear clear, unsigned char r, unsigned char g, unsigned char b)
{ active->clear(clear, r, g, b); }
bool port_renderer_present(PortPresent present, const unsigned char *p, const unsigned char *pal)
{ return active->present(present, p, pal); }
