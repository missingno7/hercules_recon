/* ENG3 initialized pointer 0x37b60: write cursor of the follower trail. Its one
 * HIGHLOW cell holds the first record at 0x41d60; 0x146d0 and 0x14760 write
 * through it, advance it by 16 bytes and reset it to the same record. */
typedef struct TrailPoint {
    long x, y, z;
    unsigned short profile;
    short unknown_0e;
} TrailPoint;
extern TrailPoint g_eng3_trail_41d60[];
TrailPoint *g_eng3_trail_cursor_37b60 = g_eng3_trail_41d60;
