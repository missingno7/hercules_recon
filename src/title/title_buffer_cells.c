/* Display and scheduler communals. Native HIGHLOW targets 2cbe0..2cc68
   follow the card group and precede the sound group. The first defining
   C object is inferred. Layout-chosen names give the observed order
   by VC5 hash. */
#include "title_gpu.h"
#include "title_proc.h"
#include "title_sprite_view.h"

TitleBuffer *g_title_draw_buffer;
TitleBuffer *g_draw_buffers;

struct TitleSpriteView g_sprite_view;
int g_previous_callback;
/* Scheduler list heads (title_proc.cpp: extern "C" TitleProc *g_2cc20[16]). */
TitleProc *g_2cc20[16];
int g_2cc60, g_2cc64, g_2cc68;
