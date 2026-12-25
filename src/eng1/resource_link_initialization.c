/* Behavioral reconstruction of ENG1 RVA 0x39b0.
 * The row storage remains owned by calibration/resource_data.c. */
/* Measured VC5 compiler steering: these standard headers give the original
 * operand order; the statements are those of the TITLE twin 0x4fe0. The
 * original includes are unknown. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdlib.h>
#include <stdio.h>

typedef struct ActorResourceLinkRow {
    unsigned short live_mask;
    unsigned short unknown_002;
    unsigned short next[4];
} ActorResourceLinkRow;

typedef char actor_resource_link_row_size_is_12[
    sizeof(ActorResourceLinkRow) == 12 ? 1 : -1];

extern ActorResourceLinkRow g_actor_link_rows[256];

#define getTPage(tp, abr, x, y) \
    ((((tp) & 0x3) << 7) | (((abr) & 0x3) << 5) | (((y) & 0x100) >> 4) | (((x) & 0x3ff) >> 6) | (((y) & 0x200) << 2))

void __cdecl eng1_target_039b0(void)
{
    int i;
    int c;
    ActorResourceLinkRow *row;

    row = g_actor_link_rows;
    for (i = 0; i < 256; i++) {
        row->live_mask = 0;
        c = ((i / 64) & 2) + ((i / 8) & 1);
        row->unknown_002 = getTPage(1, 0, (c / 2) * 128 + 768, (c & 1) * 256);
        row++;
    }
    g_actor_link_rows[0].live_mask = 15;
    g_actor_link_rows[16].live_mask = 15;
    g_actor_link_rows[4].live_mask = 15;
    g_actor_link_rows[1].live_mask = 15;
}
