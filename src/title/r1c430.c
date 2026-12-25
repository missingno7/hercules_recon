/* TITLE region from 0x1d380 (0x1d380, 0x1d4e0, 0x1d590, 0x1d770, 0x1d790): display and pool setup. */
#include "title_engine.h"
#include "title_gpu.h"
#include "title_sprite_view.h"

typedef struct TitleObject TitleObject;

extern unsigned short g_object_normal_capacity;
extern unsigned short g_actor_middle_capacity;
extern unsigned short g_pool_config_alternate_capacity;
extern void *g_title_frame_main_pool;
extern void *g_2df4c;
extern void *g_2dfa0;
extern void *g_2df44;
extern void *g_sprite_upload_staging;
extern void *g_sprite_buffer_2dfa8;
extern char *g_2bb24;
extern char *g_normal_pool_start;
extern char *g_2df40;
extern unsigned char g_title_palette_dirty;
/* Actual loading allocation cell. Explicit zero gives ordinary object .bss;
   full native placement and historical ownership remain unproved. */
int g_2b370 = 0;
/* Loading-screen data file; the first initialized data of this unit (.data 0x2674c, literal after it). */
char *g_2674c = "M:\\LANGUAGE\\SRCLANG\\LOADING.DAT";
extern char g_29128[];

void release_actor(void *block);
void title_19820(void);
void title_0c2d0(void);
void title_0c300(void);
void title_0c330(void *p);
int title_0c340(int a);
int title_0c6e0(int a);
void title_0c6d0(int a);
int title_0c310(int a);
int title_0c450(void *out, int size, int flags);
int title_0c3f0(char *a, char *name, int c, int d);
int title_0c880(void);
void title_0c890(unsigned short *rect, int value);
void title_0c3c0(void);
void title_02a20(void);
void title_04760(void);
int title_048a0(int a, int b);
void title_01dd0(void);
void title_0c690(void *p, int n);
void title_0c520(void *a, void *b);
void title_04870(void);
void title_0cb10(int a, int b);
void title_0cb30(int a);
void title_0c5b0(void *p);
void title_041d0(void);
void title_0ca20(void *p);
void title_0ca10(void *p);
void title_1d770(void);

void title_1d380(void)
{
    unsigned short rect[4];

    title_0c450(&g_title_frame_main_pool, 0x134 * g_object_normal_capacity, 0x10);
    title_0c450(&g_2df4c, 0x134 + 0xec * g_actor_middle_capacity, 0x10);
    title_0c450(&g_2dfa0, 0x134 + 0x94 * g_pool_config_alternate_capacity, 0x10);
    title_0c880();
    title_0c450(&g_draw_buffers, 0x28f0, 0);
    title_0c450(&g_2df44, 0x4000, 0);
    title_0c450(&g_sprite_upload_staging, 0x8000, 0);
    title_0c450(&g_sprite_buffer_2dfa8, 0x300, 0);
    title_0c450(&g_2bb24, 0x23000, 0);
    rect[0] = 0x390;
    rect[1] = 0;
    rect[2] = 0x50;
    rect[3] = 0xc8;
    title_0c450(&g_2b370, 0x8800, 0x10);
    title_0c3f0(g_29128, g_2674c, g_2b370, 0x8800);
    title_1d770();
    title_0c890(rect, g_2b370);
    title_0c3c0();
    title_02a20();
    title_04760();
}

void title_1d4e0(void)
{
    void (__cdecl *handler)();

    title_0c6e0(0);
    title_0c6d0(0);
    if (g_engine_interface.context_004->mode_09c == 1) {
        title_0c2d0();
        handler = g_engine_interface.context_004->load_failed;
        if (handler) {
            handler(0);
        }
    } else if (g_engine_interface.context_004->mode_09c) {
        title_0c300();
    }
    if (g_title_frame_main_pool) {
        title_0c330(g_title_frame_main_pool);
    }
    if (g_2df4c) {
        title_0c330(g_2df4c);
    }
    if (g_2dfa0) {
        title_0c330(g_2dfa0);
    }
    if (g_2b370) {
        title_0c330((void *)g_2b370);
    }
    title_0c340(0);
}

void title_1d590(void)
{
    g_engine_interface.context_004->unknown_05e = 0;
    g_engine_interface.context_004->unknown_05c = 0;
    g_engine_interface.context_004->unknown_064 = 0;
    g_engine_interface.context_004->unknown_062 = 0;
    g_engine_interface.context_004->tick_038 = 0;
    g_sprite_view.center_x_00 = 0xa0;
    g_sprite_view.center_y_04 = 0x78;
    g_sprite_view.focal_08 = 0x100;
    g_title_draw_buffer = g_draw_buffers;
    g_normal_pool_start = g_title_frame_main_pool;
    title_048a0(0, 0);
    title_01dd0();
    title_0c690(g_draw_buffers[0].ot, 0x500);
    title_0c690(g_draw_buffers[1].ot, 0x500);
    if (g_title_draw_buffer == g_draw_buffers) {
        g_2df40 = g_2bb24 + 0x11800;
    } else {
        g_2df40 = g_2bb24;
    }
    title_0c520(&g_draw_buffers[0], &g_draw_buffers[1]);
    g_draw_buffers[0].draw.r0 = 0;
    g_draw_buffers[0].draw.g0 = 0;
    g_draw_buffers[0].draw.b0 = 0;
    g_draw_buffers[1].draw.r0 = 0;
    g_draw_buffers[1].draw.g0 = 0;
    g_draw_buffers[1].draw.b0 = 0;
    g_draw_buffers[0].draw.dtd = 1;
    g_draw_buffers[1].draw.dtd = 1;
    g_draw_buffers[0].draw.isbg = 0;
    g_draw_buffers[1].draw.isbg = 0;
    g_title_palette_dirty = 1;
    title_04870();
    title_0cb10(g_sprite_view.center_x_00, g_sprite_view.center_y_04);
    title_0cb30(g_sprite_view.focal_08);
    title_0c5b0(g_title_draw_buffer);
    title_0c5b0(g_title_draw_buffer);
    title_041d0();
    title_0ca20(&g_title_draw_buffer->draw);
    title_0ca10(&g_title_draw_buffer->disp);
    if (g_title_draw_buffer == g_draw_buffers) {
        g_title_draw_buffer = &g_draw_buffers[1];
    } else {
        g_title_draw_buffer = g_draw_buffers;
    }
}

void title_1d770(void)
{
    if (title_0c310(0) == 0) {
        do {
        } while (title_0c310(0) == 0);
    }
}

void title_1d790(int value)
{
    g_draw_buffers[0].draw.isbg = value;
    g_draw_buffers[1].draw.isbg = value;
}
