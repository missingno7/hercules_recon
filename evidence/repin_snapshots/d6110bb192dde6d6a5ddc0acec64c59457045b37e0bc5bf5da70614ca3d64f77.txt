/* ENG3 0x9da0: original cell/quadrant selection, chained links and RLE.
 * Existing TITLE logic is reused after checking every branch against ENG3.
 * Extents below are native static intervals, not dynamic payload capacities. */
#include <string.h>

typedef struct Eng3SpriteCell {
    unsigned short mask_00;
    unsigned short w_02;
    unsigned short next_04[4];
} Eng3SpriteCell;
typedef char eng3_cell_size_is_12[sizeof(Eng3SpriteCell)==12 ? 1 : -1];
extern Eng3SpriteCell g_eng3_sprite_cells_42560[256];
extern int g_29d90, g_29d94;
extern signed char g_264f0[4];
extern signed char g_264f8[];
extern unsigned char g_26508[0x70];
extern unsigned char g_29590[0x400];
extern unsigned short g_cell_uploads[0x20];
extern int g_sprite_upload_staging;
extern void title_0c6d0(int);
extern void title_041d0(void);

unsigned short title_03da0(const unsigned char *q, unsigned int n, int m)
{
    unsigned char *buf;
    const unsigned char *src;
    unsigned short *link;
    int first;
    int cur;
    int cnt;
    int quad;
    int i;
    int k;
    int pos;
    int bits;
    int slot;
    int rows;
    int w;
    int t;
    unsigned short mask;
    unsigned short *dst;
    unsigned short *p;
    signed char b;
    unsigned int off;
    const unsigned char *s;

    src = q + n * 4;
    link = 0;
    first = -1;
    cur = g_29d90;
    cnt = g_29d94;
    slot = 0;
    do {
        int c;

        c = (char)*q;
        if (!(c & 0x80)) {
            quad = ((c >> 2) & 2) + ((c >> 1) & 1);
            if (quad != 3) {
                i = 0;
                if (i < cnt) {
                next:
                    pos = i;
                    k = g_cell_uploads[i];
                    mask = g_eng3_sprite_cells_42560[k].mask_00;
                    if (mask != 15) {
                        if (quad == 0)
                            goto hit0;
                        if (quad == 1) {
                            if (!(mask & 3))
                                goto hit3;
                            if (!(mask & 12))
                                goto hit12;
                        }
                        if (quad == 2) {
                            if (!(mask & 5))
                                goto hit5;
                            if (mask == 0)
                                goto hit9;
                        }
                    }
                    if (++i < cnt)
                        goto next;
                }
                goto miss;
            hit0:
                slot = 0;
                bits = 1;
                if (mask & bits) {
                    bits = 2;
                    slot = 1;
                    if (mask & bits) {
                        bits = 4;
                        slot = 2;
                        if (mask & bits) {
                            bits = 8;
                            slot = 3;
                        }
                    }
                }
                g_eng3_sprite_cells_42560[k].mask_00 |= bits;
                goto found;
            hit3:
                bits = 3;
                slot = 0;
                g_eng3_sprite_cells_42560[k].mask_00 |= bits;
                goto found;
            hit12:
                bits = 12;
                slot = 2;
                g_eng3_sprite_cells_42560[k].mask_00 |= bits;
                goto found;
            hit5:
                bits = 5;
                slot = 0;
                g_eng3_sprite_cells_42560[k].mask_00 |= bits;
                goto found;
            hit9:
                bits = 9;
                slot = 1;
                g_eng3_sprite_cells_42560[k].mask_00 |= bits;
                goto found;
            miss:
                slot = 0;
            }
            bits = g_264f0[quad];
            if (m & 0x40) {
                for (i = 0x6f; i > 0x54; i--) {
                    if (g_eng3_sprite_cells_42560[g_26508[i]].mask_00 == 0) {
                        cur = i;
                        goto got;
                    }
                }
            }
            for (t = 0; t < 0x54; t++) {
                if (++cur > 0x53)
                    cur = 0;
                if (g_eng3_sprite_cells_42560[g_26508[cur]].mask_00 == 0)
                    goto got;
            }
            g_29d90 = cur;
            g_29d94 = cnt;
            k = first;
            while ((unsigned short)k != 0xffff) {
                off = (k >> 4) * sizeof(Eng3SpriteCell);
                ((Eng3SpriteCell *)((char *)g_eng3_sprite_cells_42560 + off))->mask_00 &= 15 - (k & 15);
                k = ((Eng3SpriteCell *)((char *)g_eng3_sprite_cells_42560 + off))->next_04[g_264f8[k & 15]];
            }
            return 0xffff;
        got:
            if (cnt >= 0x20) {
                title_0c6d0(0);
                g_29d94 = cnt;
                title_041d0();
                title_0c6d0(0);
                cnt = 0;
            }
            k = g_26508[cur];
            g_cell_uploads[cnt] = g_26508[cur];
            pos = cnt++;
            g_eng3_sprite_cells_42560[k].mask_00 = bits;
        found:
            if (link)
                *link = (k << 4) + bits;
            else
                first = (k << 4) + bits;
            link = &g_eng3_sprite_cells_42560[k].next_04[slot];
            *link = 0xffff;
            c = (char)*q;
            w = (c & 3) * 2 + 2;
            rows = (c & 12) * 2 + 8;
            dst = (unsigned short *)(g_sprite_upload_staging + ((((slot & 2) + pos * 4) << 4) + (slot & 1) << 4));
            buf = g_29590;
            s = src;
            for (;;) {
                b = *s++;
                if (b <= 0) {
                    *buf++ = b;
                    continue;
                }
                if (b == 2)
                    break;
                if (buf + (unsigned char)b > g_29590 + sizeof(g_29590)) {
                    if (cur > 0x53)
                        cur = 0;
                    g_29d90 = cur;
                    g_29d94 = cnt;
                    return first;
                }
                memset(buf, *s++, (unsigned char)b);
                buf += (unsigned char)b;
            }
            p = (unsigned short *)g_29590;
            do {
                for (i = 0; i < w * 2; i++)
                    *dst++ = *p++;
                dst += (8 - w) * 2;
            } while (--rows != 0);
            src = s;
        }
        slot = 0;
        q += 4;
    } while (--n != 0);
    if (cur > 0x53)
        cur = 0;
    g_29d94 = cnt;
    g_29d90 = cur;
    return first;
}
