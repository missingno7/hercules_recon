/* Fixture-only projection of eng1_02500's allocation-failure path.
 * Fields and statements through the allocator call are copied from
 * src/eng1/level_frame_01e50.c. The bounded contract returns EAX=0, so
 * the omitted allocation-success loop is unreachable in this fixture. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned long u32;
typedef struct SVector { short vx, vy, vz, pad; } SVector;
typedef struct PolyFT3 {
    void *tag; u8 r0, g0, b0, code; short x0, y0; u8 u0, v0; u16 clut;
    short x1, y1; u8 u1, v1; u16 tpage; short x2, y2; u8 u2, v2; u16 pad;
} PolyFT3;
typedef struct Effect Effect;
typedef struct EffectDescriptor {
    u16 prims, count; u8 scroll, divisor, density, blend; short x, y, z;
    u8 r, g, b, unknown_11[3];
    void (*place)(Effect *, int); void (*update)(Effect *, int);
    long *pattern; void *palette;
} EffectDescriptor;
struct Effect {
    long x, y, z; short sx, sy; u8 unknown_10[0x0e]; u8 clut_row, flags;
    u8 unknown_20, scroll, unknown_22[0x0e]; short ticks, r; u16 rows, step;
    u8 unknown_38[2]; u16 range; u8 unknown_3c[4]; u16 count, blend, prims, g, b;
    u8 unknown_4a[2]; long offset; u8 unknown_50[8]; PolyFT3 *polys;
    SVector *verts; u8 unknown_60[4]; long *image; u8 unknown_68[4];
    long *pattern; u8 unknown_70[0x8c]; void *palette; u32 clut;
    u8 unknown_104[0x0c]; void (*place)(Effect *, int); u8 unknown_114[4];
    void (*update)(Effect *, int); u8 unknown_11c[4]; EffectDescriptor *descriptor;
};
extern void *title_0c450(void **slot, unsigned long bytes, unsigned long flags);
int eng1_02500(Effect *e, EffectDescriptor *d)
{
    int n, q, verts_size;
    e->x = d->x << 16;
    e->y = d->y << 16;
    e->z = d->z << 16;
    e->r = d->r;
    e->g = d->g;
    e->b = d->b;
    e->prims = d->prims;
    e->count = d->count;
    e->scroll = d->scroll;
    n = e->prims;
    e->blend = d->blend;
    e->range = 0x240;
    e->offset = 0;
    e->rows = 0;
    e->ticks = 0;
    e->place = d->place;
    e->update = d->update;
    e->pattern = d->pattern;
    e->palette = d->palette;
    e->descriptor = d;
    q = 0x100 / d->divisor;
    e->step = q;
    verts_size = n * (int)sizeof(SVector);
    if (!title_0c450((void **)&e->polys,
                     (unsigned long)(verts_size + n * 2 * (int)sizeof(PolyFT3) + 0x400), 0))
        return 0;
    return 0;
}
