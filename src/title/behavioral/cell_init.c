/* 0x4fe0 initializes the 256 observed 12-byte sprite-cell records. */
typedef struct TitleCellInit {
    unsigned short mask_00;
    unsigned short w_02;
    unsigned short next_04[4];
} TitleCellInit;
extern TitleCellInit g_render_cells[256];

#define TITLE_GET_TPAGE(tp, abr, x, y) \
    ((((tp) & 0x3) << 7) | (((abr) & 0x3) << 5) | \
     (((y) & 0x100) >> 4) | (((x) & 0x3ff) >> 6) | (((y) & 0x200) << 2))
