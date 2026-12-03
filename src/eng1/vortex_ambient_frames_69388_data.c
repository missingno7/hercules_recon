/* ENG1 69388: six sixteen-byte frame/transition records. Initializer 46230 selects row zero; 46320 selects only indices 0..5 with random_limit(6) and reads offsets 0/4/8/12. Independent palette root 693e8 begins at the exclusive end. */
#include "high_actor_initialized_data.h"

AmbientFrameRow g_eng1_animation_rows_69388[6] = {
    { 448, 456, 1, 0xeUL },
    { 400, 408, 0, 0xdUL },
    { 408, 420, 0, 0xbUL },
    { 420, 428, 1, 0x10UL },
    { 428, 436, 4, 0x10UL },
    { 436, 448, 1, 0x20UL },
};
