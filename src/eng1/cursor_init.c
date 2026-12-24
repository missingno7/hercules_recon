typedef struct Entry16 {
    long x, y, z;
    int steps;
} Entry16;

typedef struct Cursor {
    Entry16 *base;
    int index;
    int count;
    int remaining;
    int last;
    int extra;
    long step,step2,step3;
    long ax,bx,cx,dx,ay,by,cy,dy,az,bz,cz,dz;
    long x,vx,ddx,dddx,y,vy,ddy,dddy,z,vz,ddz,dddz;
} Cursor;

/* Products of a 16.16 and of a 2.30 fixed-point number. */
#define FMUL16(a, b) (((__int64)(a) * (b)) >> 16)
#define FMUL30(a, b) (((__int64)(a) * (b)) >> 30)

extern Entry16 g_eng1_path_696e8[];
extern Cursor g_eng1_cursor_701b8;

void eng1_44720(void);
void init_cursor_44740(Entry16 *base, int index, Cursor *c, int extra);
int eng1_45010(Cursor *c);

/* Fixed 20-point path. */
void eng1_44720(void)
{
    init_cursor_44740(g_eng1_path_696e8, 20, &g_eng1_cursor_701b8, 0);
}

void init_cursor_44740(Entry16 *base, int index, Cursor *c, int extra)
{
    c->base = base;
    c->index = index;
    c->remaining = 0;
    c->last = 0;
    c->extra = extra;
    c->count = 2;
    base[1] = base[2];
    c->base[c->index + 2] = c->base[c->index + 1];
}

/*
 * One step along a Catmull-Rom path. At each path point the cubic
 * a*t^3 + b*t^2 + c*t + d of the segment is prepared once and turned into
 * forward differences; every other call only adds the differences.
 */
int eng1_45010(Cursor *c)
{
    if (!c->remaining) {
        if (c->count > c->index)
            return 0;
        c->remaining = c->base[c->count].steps;
        if (c->remaining != c->last) {
            c->last = c->remaining;
            c->step = 0x40000000 / (c->remaining + 1);
            c->step2 = FMUL30(c->step, c->step);
            c->step3 = FMUL30(c->step2, c->step);
        }

        c->ax = FMUL16(c->base[c->count - 1].x, -0x8000) + FMUL16(c->base[c->count].x, 0x18000)
              + FMUL16(c->base[c->count + 1].x, -0x18000) + FMUL16(c->base[c->count + 2].x, 0x8000);
        c->bx = c->base[c->count - 1].x + FMUL16(c->base[c->count].x, -0x28000)
              + FMUL16(c->base[c->count + 1].x, 0x20000) + FMUL16(c->base[c->count + 2].x, -0x8000);
        c->cx = FMUL16(c->base[c->count - 1].x, -0x8000) + FMUL16(c->base[c->count + 1].x, 0x8000);
        c->x = c->dx = c->base[c->count].x;
        c->vx = FMUL30(c->ax, c->step3) + FMUL30(c->bx, c->step2) + FMUL30(c->cx, c->step);
        c->ddx = FMUL30(FMUL16(c->ax, 0x60000), c->step3) + FMUL30(FMUL16(c->bx, 0x20000), c->step2);
        c->dddx = FMUL30(FMUL16(c->ax, 0x60000), c->step3);

        c->ay = FMUL16(c->base[c->count - 1].y, -0x8000) + FMUL16(c->base[c->count].y, 0x18000)
              + FMUL16(c->base[c->count + 1].y, -0x18000) + FMUL16(c->base[c->count + 2].y, 0x8000);
        c->by = c->base[c->count - 1].y + FMUL16(c->base[c->count].y, -0x28000)
              + FMUL16(c->base[c->count + 1].y, 0x20000) + FMUL16(c->base[c->count + 2].y, -0x8000);
        c->cy = FMUL16(c->base[c->count - 1].y, -0x8000) + FMUL16(c->base[c->count + 1].y, 0x8000);
        c->y = c->dy = c->base[c->count].y;
        c->vy = FMUL30(c->ay, c->step3) + FMUL30(c->by, c->step2) + FMUL30(c->cy, c->step);
        c->ddy = FMUL30(FMUL16(c->ay, 0x60000), c->step3) + FMUL30(FMUL16(c->by, 0x20000), c->step2);
        c->dddy = FMUL30(FMUL16(c->ay, 0x60000), c->step3);

        if (c->extra) {
            c->az = FMUL16(c->base[c->count - 1].z, -0x8000) + FMUL16(c->base[c->count].z, 0x18000)
                  + FMUL16(c->base[c->count + 1].z, -0x18000) + FMUL16(c->base[c->count + 2].z, 0x8000);
            c->bz = c->base[c->count - 1].z + FMUL16(c->base[c->count].z, -0x28000)
                  + FMUL16(c->base[c->count + 1].z, 0x20000) + FMUL16(c->base[c->count + 2].z, -0x8000);
            c->cz = FMUL16(c->base[c->count - 1].z, -0x8000) + FMUL16(c->base[c->count + 1].z, 0x8000);
            c->z = c->dz = c->base[c->count].z;
            c->vz = FMUL30(c->az, c->step3) + FMUL30(c->bz, c->step2) + FMUL30(c->cz, c->step);
            c->ddz = FMUL30(FMUL16(c->az, 0x60000), c->step3) + FMUL30(FMUL16(c->bz, 0x20000), c->step2);
            c->dddz = FMUL30(FMUL16(c->az, 0x60000), c->step3);
        }
        c->count = c->count + 1;
        return 1;
    }

    --c->remaining;
    c->x += c->vx; c->vx += c->ddx; c->ddx += c->dddx;
    c->y += c->vy; c->vy += c->ddy; c->ddy += c->dddy;
    c->z += c->vz; c->vz += c->ddz; c->ddz += c->dddz;
    return 1;
}
