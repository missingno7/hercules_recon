#include "tile_draw_storage.h"

typedef char eng1_tile_word_is_16[(sizeof(unsigned short) == 2) ? 1 : -1];

/* g_frame_global_state is defined once in loader_zero_cells_1.c. */
