#ifndef ENG1_ACTOR_CONTROL_CELLS_FIXTURE_H
#define ENG1_ACTOR_CONTROL_CELLS_FIXTURE_H

/* The separate actor control cells of ENG1 0x70ed8..0x70f10 as one 56-byte image of the
 * original storage, for comparisons with the loaded DLL. 0x70ef6 has no variable: the original
 * never references it. A load leaves it out and a store keeps the byte pair given by the caller. */
#include <string.h>
#include "../src/eng1/actor_control_state.h"

#define ENG1_CONTROL_CELLS(X) \
    X(0x00, g_eng1_control_70ed8) X(0x02, g_eng1_control_70eda) X(0x04, g_eng1_control_70edc) \
    X(0x06, g_eng1_control_70ede) X(0x08, g_eng1_control_70ee0) X(0x0a, g_eng1_control_70ee2) \
    X(0x0c, g_eng1_control_70ee4) X(0x0e, g_eng1_control_70ee6) X(0x10, g_eng1_control_70ee8) \
    X(0x12, g_eng1_control_70eea) X(0x14, g_eng1_control_actor_70eec) X(0x18, g_eng1_control_70ef0) \
    X(0x1a, g_eng1_control_70ef2) X(0x1c, g_eng1_control_70ef4) X(0x20, g_eng1_control_actor_70ef8) \
    X(0x24, g_eng1_control_70efc) X(0x26, g_eng1_control_70efe) X(0x28, g_eng1_control_70f00) \
    X(0x2a, g_eng1_control_70f02) X(0x2c, g_eng1_control_70f04) X(0x2e, g_eng1_control_70f06) \
    X(0x30, g_eng1_control_70f08) X(0x32, g_eng1_control_70f0a) X(0x34, g_eng1_control_70f0c) \
    X(0x36, g_eng1_control_70f0e)

static void set_control_cells(const unsigned char image[0x38])
{
#define X(offset, cell) memcpy(&cell, image + offset, sizeof(cell));
    ENG1_CONTROL_CELLS(X)
#undef X
}

static void get_control_cells(unsigned char image[0x38])
{
#define X(offset, cell) memcpy(image + offset, &cell, sizeof(cell));
    ENG1_CONTROL_CELLS(X)
#undef X
}

#endif
