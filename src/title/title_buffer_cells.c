/* Display and scheduler communals. Native HIGHLOW targets 2cbe0..2cc68
   follow the card group and precede the sound group. The first defining
   C object is inferred. Layout-chosen names give the observed order
   by VC5 hash. No extent is assumed for the gaps around 2cbe0. */
#include "title_gpu.h"
#include "title_proc.h"

TitleBuffer *g_title_draw_buffer;
TitleBuffer *g_draw_buffers;

/* One three-int view (screen centre x, y, height). */
int g_2cbe0[3];
/* These each have a separate four-byte load in 18bf0 and begin outside
 * both the center prefix and the existing g_sprite_sequences pointer. */
unsigned int *g_2cbec;
char *g_sprite_sequences;
unsigned char *g_sprite_uv_coords;
signed char g_sprite_frame_limit, g_special_frame_index;
int g_previous_callback;
/* Scheduler list heads (title_proc.cpp: extern "C" TitleProc *g_2cc20[16]). */
TitleProc *g_2cc20[16];
int g_2cc60, g_2cc64, g_2cc68;
