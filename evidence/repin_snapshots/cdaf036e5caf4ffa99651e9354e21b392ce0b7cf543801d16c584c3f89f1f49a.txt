/* Actor unit: frame and path steps, actor links, support search, box queries and distances.
 *
 * One unit of all three modules, in original order (TITLE 0x97b0..0x991f, ENG1 0x29160..0x2af7f, ENG3 0x1e280..0x1f35f). ENG1
 * compiles it with /DHERCULES_ENGINE1, ENG3 with /DHERCULES_ENGINE3, TITLE with neither. A module's link keeps the functions it
 * calls; a function is limited to the modules that have what it refers to. The functions before it are at the end of
 * actor_pools.cpp, those behind it in action_unit.c.
 *
 * ENG3's levels run along Z: its variants of the box functions exchange the X and Z extents of an actor.
 *
 * VC5 orders the operands of many functions here by the number of names declared before them. The headers, the parameter names in
 * the prototypes and the places of the later groups of declarations are chosen so that every function has the original order in
 * both engines at once (measured compiler steering): they are not a claim about the original headers.
 */

#include <stdlib.h>
#ifdef HERCULES_ENGINE3
#include <string.h>
#include <math.h>
#endif

#include "engine_interface.h"
#include "actor_types.h"

#if defined(HERCULES_ENGINE1) || defined(HERCULES_ENGINE3)
#define ENGINE_MODULE
#endif

/* ---- other units ---- */

int release_actor(NStype *);

/* Worklists of the frame: entry 0 counts the actors that follow. */
extern long g_actor_worklist_714c0[];                           /* actors that carry others */
#ifdef HERCULES_ENGINE1
extern long g_actor_pipeline_storage_71440[];                   /* the owner of ENG1's lists: actor_pipeline_storage.h */
#define TAGGED_ACTORS (g_actor_pipeline_storage_71440 + 0x280 / 4)
#else
extern long g_actor_worklist_716c0[];
#endif

void RemoveFxLinksKeep_7cde(NStype *);

#ifdef HERCULES_ENGINE3
extern long g_eng3_step_tolerance_431e0;
#define STEP_TOLERANCE g_eng3_step_tolerance_431e0
#else
#define STEP_TOLERANCE 8
#endif

/* ---- this unit ---- */

/* The actor that the last support search found. */
extern NStype *g_scene_anchor;

#ifdef HERCULES_ENGINE1
unsigned short **allocate_command(unsigned int);
#endif
int interpret_word_stream(NStype *);

#define WORD(p) (((short *)(p)->Atable)[(p)->Aindex])
#define FRAMES(p) ((void **)(p)->Aux1Ptr)
#define LEVEL (*(signed char *)g_engine_interface.context_004)

void apply_frame_motion_2d(NStype *p);
void apply_frame_motion_3d(NStype *p);
void reset_frame_state(NStype *p);
void advance_frame(NStype *p);
void restart_steps(NStype *p);
void select_frame(NStype *p, int index);
#ifdef ENGINE_MODULE
void change_kind(NStype *p, unsigned short kind);
#endif
#ifdef HERCULES_ENGINE1
int create_command(NStype *p);
#endif
int count_chain(NStype *p);
void append_chain(NStype *p, NStype *next);
void unlink_12c(NStype *p);
void detach_attachment(NStype *p);
void detach_child(NStype *p);
void detach_buffer(NStype *p);
NStype *insert_scene(NStype *p, NStype *after);
void unlink_0e4(NStype *p);
#ifdef HERCULES_ENGINE1
NStype *find_tag(int tag);
#endif
void hide_and_unlink(NStype *);
#ifdef ENGINE_MODULE
unsigned long measure_support(NStype *);
unsigned long measure_support_above(NStype *);
unsigned long eng1_299d0(NStype *);
unsigned long dispatch_local_2a170(long, long, long, int);
#ifdef HERCULES_ENGINE3
int actor_extent_1eda0(NStype *, CollisionBox *);
#endif
int actor_extent_2a220(NStype *, CollisionBox *);
void snap_to_ground(NStype *);
long surface_height_at(NStype *, long, long);
#endif
int point_in_box_2a810(unsigned long, unsigned long, unsigned long, CollisionBox *);
#ifdef ENGINE_MODULE
int actor_bounds_2a880(NStype *, CollisionBox *, unsigned short);
int eng1_native_code_target_002a950(NStype *, unsigned short);
#endif
#ifdef HERCULES_ENGINE1
int eng1_native_code_target_002a9e0(NStype *p, unsigned short margin);
int eng1_native_code_target_002aa30(NStype *p, unsigned short x_margin, unsigned short y_margin);
int eng1_native_code_target_002aab0(NStype *p, unsigned short x_margin, unsigned short y_margin);
#endif
#ifdef HERCULES_ENGINE1
void eng1_native_code_target_002ae50(NStype *);
void *eng1_native_code_target_002aea0(NStype *, int, int);
#endif

/* The kinds of the actor pools and their callbacks (actor_pools.cpp). They stand behind the prototypes because change_kind gets
 * the original operand order only with enough names before them. */
extern TypeFill *g_actor_pool_normal_kinds;
extern NASjump *g_title_object_normal_callbacks;
extern TypeSFill *g_actor_pool_middle_types;
extern SPASjump *g_middle_dispatch;
extern TypeSFill *g_object_alternate_kinds;
extern SPASjump *g_pool_alternate_dispatch;

/* ---- path and frame steps ---- */

void apply_frame_motion_2d(NStype *p)
{
    PathT1 *step;
    short x;
    if (p->Aux2Count >= 0) {
        step = (PathT1 *)p->Ptable + p->Pindex;
        x = step->x;
        if (p->Xdir) p->Xpos -= x << 16;
        else p->Xpos += x << 16;
        p->Ypos += step->y << 16;
        p->Zpos += p->Zmove << 16;
    }
}

void apply_frame_motion_3d(NStype *p)
{
    Path3D1 *step;
    short x, z;
    if (p->Aux2Count >= 0) {
        step = (Path3D1 *)p->Ptable + p->Pindex;
        x = step->x;
        z = step->z;
        if (p->Xdir) p->Xpos -= x << 16;
        else p->Xpos += x << 16;
        p->Ypos += step->y << 16;
        if (p->Zdir) p->Zpos += z << 16;
        else p->Zpos -= z << 16;
    }
}

void reset_frame_state(NStype *p)
{
    p->Aspeed = p->Aindex = 0;
}

void advance_frame(NStype *p)
{
    void *image;
    ++p->Aux1Index;
    do {
        image = FRAMES(p)[p->Aux1Index];
        if (!image) {
            ++p->Aux1Index;
            p->Aux1Index = (short)(long)FRAMES(p)[p->Aux1Index];
        }
    } while (!image);
    p->Atable = image;
}

void restart_steps(NStype *p)
{
    p->Ptable = (long)p->Aux2Ptr;
    p->Pindex = 0;
    p->Aux2Count = 1;
}

void select_frame(NStype *p, int index)
{
    p->Aux1Index = index;
    p->Atable = FRAMES(p)[index];
    p->Aindex = -1;
    p->Aspeed = 0;
}

#ifdef ENGINE_MODULE
void change_kind(NStype *p, unsigned short kind)
{
    if (p->Type & 0x6000) {
        if (p->Type & 0x4000) {
            p->Type = kind;
            p->Dbase = (unsigned char)g_actor_pool_middle_types[kind & 0xfff].Dbase;
            p->Atable = g_actor_pool_middle_types[kind & 0xfff].Atable;
            g_middle_dispatch[kind & 0xfff].init(p);
        } else {
            p->Type = kind;
            p->Dbase = (unsigned char)g_object_alternate_kinds[kind & 0xfff].Dbase;
            p->Atable = g_object_alternate_kinds[kind & 0xfff].Atable;
            g_pool_alternate_dispatch[kind & 0xfff].init(p);
        }
    } else {
        p->Type = kind;
        p->Dbase = (unsigned char)g_actor_pool_normal_kinds[kind].Dbase;
        p->Atable = g_actor_pool_normal_kinds[kind].Atable;
        g_title_object_normal_callbacks[kind].init(p);
    }
    reset_frame_state(p);
    interpret_word_stream(p);
}
#endif

#ifdef HERCULES_ENGINE1
int create_command(NStype *p)
{
    unsigned short **handle = allocate_command(0x3781);
    unsigned short *command;
    if (handle) {
        command = *handle;
        p->Class |= 0x20000000;
        p->Extension = handle;
        command[0] |= 0x8000;
        command[1] = command[2] = command[3] = 0;
        command[4] = command[5] = 0;
        command[6] = command[7] = 0;
        command[8] = command[9] = 0;
        return 1;
    }
    return 0;
}
#endif

/* ---- actor links ---- */

int count_chain(NStype *p)
{
    int count = 0;
    p = p->Child;
    while (p) { ++count; p = p->Child; }
    return count;
}

void append_chain(NStype *p, NStype *next)
{
    if (!((p->Type | next->Type) & 0x6000)) {
        while (p->Child) p = p->Child;
        p->Child = next;
        next->Parent = p;
    }
}

void unlink_12c(NStype *p)
{
    if (p->Parent) p->Parent->Child = p->Child;
    if (p->Child) p->Child->Parent = p->Parent;
}

void detach_attachment(NStype *p)
{
    NStype *attachment = (NStype *)p->Shadow;

    if (attachment && !(p->Class & 0x00020000)) {
        if (p->Class & 0x00010000)
            p = attachment;
        p->Shadow = 0;
        if (attachment->Class & 0x00010000)
            release_actor(attachment);
    }
}

void detach_child(NStype *p)
{
    NStype *child = (NStype *)p->Extra;

    if (child && !(p->Class & 0x40000000)) {
        p->Extra = 0;
        p->pCtrl &= ~0x00800000;
        release_actor(child);
    }
}

void detach_buffer(NStype *p)
{
    if (!(p->Class & 0x10000000) && p->SFX) {
        p->SFX = 0;
        RemoveFxLinksKeep_7cde(p);
    }
}

#ifdef ENGINE_MODULE
NStype *insert_scene(NStype *p, NStype *after)
{
    NStype *anchor;
    if (p->Class & 0x80000) return 0;
    if (!after) after = g_scene_anchor;
    anchor = after;
    if (after) {
        if (p->Class & 0x40000) {
            while (after->PlChild && !(after->PlChild->Class & 0x40000))
                after = after->PlChild;
        }
        p->PlChild = after->PlChild;
        if (p->PlChild) p->PlChild->PlParent = p;
        after->PlChild = p;
        p->PlParent = after;
    }
    return anchor;
}
#endif

void unlink_0e4(NStype *p)
{
    if (!(p->Class & 0x80000)) {
        if (p->PlParent) p->PlParent->PlChild = p->PlChild;
        if (p->PlChild) p->PlChild->PlParent = p->PlParent;
        p->PlParent = 0;
        p->PlChild = 0;
    }
}

#ifdef HERCULES_ENGINE1
NStype *find_tag(int tag)
{
    int i, count = TAGGED_ACTORS[0];
    NStype *p;
    for (i = 0; i < count; ) {
        p = (NStype *)TAGGED_ACTORS[++i];
        if (p->Boomshanka == tag)
            return p;
    }
    return 0;
}
#endif

void hide_and_unlink(NStype *p)
{
    p->pCtrl &= 0x7fffffff;
    unlink_12c(p);
    p->Parent = 0;
    p->Child = 0;
}

/* ---- support: the actor or map below and above a point ---- */

#ifdef ENGINE_MODULE
#ifdef HERCULES_ENGINE3
#define SUPPORT_EXTENT actor_extent_1eda0
#else
#define SUPPORT_EXTENT actor_extent_2a220
#endif

unsigned long measure_support(NStype *p)
{
    CollisionBox b;
    long x = p->Xpos;
    NStype *q;
    long y = p->Ypos;
    int i;
    unsigned long above = 0x7fff;
    long d;
    unsigned long below = 0x7fff;
    NStype *above_actor = 0;
    long z;
    long lo;

    z = p->Zpos;
    g_scene_anchor = 0;
    for (i = 0; i < g_actor_worklist_714c0[0]; ) {
        q = (NStype *)g_actor_worklist_714c0[++i];
        if (q == p)
            continue;
        if (q->Class & 0x200000) {
            if (!(q->Class & 0x40000) &&
                (q->Xpos > x || q->Old_Xpos <= x || q->Zpos <= z || q->Old_Zpos >= z))
                continue;
            d = surface_height_at(q, x, z) - y;
            if (d < 0) {
                d = ~d + 1;
                if ((unsigned short)(d >> 16) < (unsigned short)above) {
                    above = d >> 16;
                    above_actor = q;
                }
            } else {
                if ((unsigned short)(d >> 16) < (unsigned short)below) {
                    below = d >> 16;
                    g_scene_anchor = q;
                }
            }
        } else {
            if (!SUPPORT_EXTENT(q, &b))
                continue;
            if ((lo = q->Zpos + (b.min_z << 16)) > z || (b.max_z << 16) + lo < z)
                continue;
            if ((lo = (b.min_x << 16) + q->Xpos) > x || (b.max_x << 16) + lo < x)
                continue;
            /* 0x297f6: scale the signed WORD with defined low-32 arithmetic. */
            d = b.min_y * 0x10000UL + q->Ypos - y;
            if (d < 0) {
                d = ~d + 1;
                if ((unsigned short)(d >> 16) < (unsigned short)above) {
                    above = d >> 16;
                    above_actor = q;
                }
            } else {
                if ((unsigned short)(d >> 16) < (unsigned short)below) {
                    below = d >> 16;
                    g_scene_anchor = q;
                }
            }
        }
    }
    if ((unsigned short)above < (unsigned short)below)
        g_scene_anchor = above_actor;
    return ((unsigned long)(unsigned short)above << 16) | (unsigned short)below;
}

unsigned long measure_support_above(NStype *p)
{
    long x, y, z;
    unsigned short above;
    NStype *q;
    /* Measured VC5 declaration steering: this placement preserves the
     * native Z operands and orders the unsigned Y-offset addition. */
    CollisionBox b;
    long d;
    long lo;
    int i;

    g_scene_anchor = 0;
    x = p->Xpos;
    y = p->Ypos;
    z = p->Zpos;
    above = 0x7fff;
    for (i = 0; i < g_actor_worklist_714c0[0]; ) {
        q = (NStype *)g_actor_worklist_714c0[++i];
        if (p == q)
            continue;
        if (q->Class & 0x200000) {
            if (!(q->Class & 0x40000) &&
                (q->Xpos > x || q->Old_Xpos <= x || q->Zpos <= z || q->Old_Zpos >= z))
                continue;
            d = surface_height_at(q, x, z) - y;
            if (d < 0) {
                d = ~d + 1 >> 16;
                if ((unsigned short)d < above) {
                    above = (unsigned short)d;
                    g_scene_anchor = q;
                }
            }
        } else {
            if (!SUPPORT_EXTENT(q, &b))
                continue;
            if ((lo = q->Zpos + (b.min_z << 16)) > z || (b.max_z << 16) + lo < z)
                continue;
            if ((lo = q->Xpos + (b.min_x << 16)) > x || (b.max_x << 16) + lo < x)
                continue;
            /* 0x29975: scale the signed WORD with defined low-32 arithmetic. */
            d = b.min_y * 0x10000UL + q->Ypos - y;
            if (d < 0) {
                d = ~(d >> 16) + 1;
                if ((unsigned short)d < above) {
                    above = (unsigned short)d;
                    g_scene_anchor = q;
                }
            }
        }
    }
    return ((unsigned long)above << 16) | 0x7fff;
}

/* The search for ground. */
long grid_scan_20b50(long x, long y, long z, int map);
long grid_query_20d30(long x, long y, long z, int step);
int extent_producer_30e40(NStype *p, CollisionBox *box, int mode);
extern long g_actor_worklist_71b20[];                           /* actors that act as map tiles */
extern NStype *g_eng1_spatial_match_actor_6fedc;
long support_height_at(NStype *q, long x, long z);
int settle_on_support(NStype *p);
int settle_on_ground(NStype *p);
int land_on_support(NStype *p);
int land_on_ground(NStype *p);
long eng1_2a010(long x, long y, long z, int group);

unsigned long eng1_299d0(NStype *p)
{
    long x = p->Xpos, y = p->Ypos, z;
    unsigned long above = 0x7fff;
    unsigned long below = 0x7fff;
    NStype *above_actor = 0;
    NStype *q;
    long d;
    long lo;
    int i;
    CollisionBox b;

    z = p->Zpos;
    g_scene_anchor = 0;
    for (i = 0; i < g_actor_worklist_714c0[0]; ) {
        q = (NStype *)g_actor_worklist_714c0[++i];
        if (q == p || (q->Class & 0x80000000))
            continue;
        if (q->Class & 0x200000) {
            if (!(q->Class & 0x40000) &&
                (q->Xpos > x || q->Old_Xpos <= x || q->Zpos <= z || q->Old_Zpos >= z))
                continue;
            d = surface_height_at(q, x, z) - y;
            if (d < 0) {
                d = ~d + 1;
                if ((unsigned short)(d >> 16) < (unsigned short)above) {
                    above = d >> 16;
                    above_actor = q;
                }
            } else {
                if ((unsigned short)(d >> 16) < (unsigned short)below) {
                    below = d >> 16;
                    g_scene_anchor = q;
                }
            }
        } else {
            if (!SUPPORT_EXTENT(q, &b))
                continue;
            if ((lo = q->Zpos + (b.min_z << 16)) > z || (b.max_z << 16) + lo < z)
                continue;
            if ((lo = q->Xpos + (b.min_x << 16)) > x || (b.max_x << 16) + lo < x)
                continue;
            /* Native 0x29af1: signed WORD scaled to a low-32 fixed-point
             * offset. Unsigned multiplication also defines negative inputs. */
            d = b.min_y * 0x10000UL + q->Ypos - y;
            if (d < 0) {
                d = ~d + 1;
                if ((unsigned short)(d >> 16) < (unsigned short)above) {
                    above = d >> 16;
                    above_actor = q;
                }
            } else {
                if ((unsigned short)(d >> 16) < (unsigned short)below) {
                    below = d >> 16;
                    g_scene_anchor = q;
                }
            }
        }
    }
    if ((unsigned short)above < (unsigned short)below)
        g_scene_anchor = above_actor;
    return ((unsigned long)(unsigned short)above << 16) | (unsigned short)below;
}

long support_height_at(NStype *q, long x, long z)
{
    CollisionBox b;
    long y = 0x7fff;
    long left;

    if (q->Class & 0x200000) {
        if ((q->Class & 0x40000) ||
            (q->Xpos <= x && q->Old_Xpos > x && q->Zpos >= z && q->Old_Zpos < x) || x == -1)
            y = surface_height_at(q, x, z);
    } else if (extent_producer_30e40(q, &b, 0)) {
        if (x == -1 || ((left = q->Xpos + (b.min_x << 16)) <= x && (b.max_x << 16) + left >= x))
            y = q->Ypos + ((unsigned long)b.min_y << 16);
    }
    return y;
}

int settle_on_support(NStype *p)
{
    long x = p->Xpos;
    long z;
    int limit;
    NStype *s;
    long y;
    long r;

    limit = abs((short)((x - p->Old_Xpos) >> 16));
    if (limit < 4)
        limit += 4;
    else
        limit += 2;
    z = p->Zpos;
    limit += abs((short)((z - p->Old_Zpos) >> 16));
    if (!(p->Class & 0x80000)) {
        s = p->PlParent;
        if (s) {
            while (s->PlParent && !(s->Class & 0x40000))
                s = s->PlParent;
            y = support_height_at(s, x, z);
            if (y != 0x7fff) {
                p->Ypos = y;
                return 1;
            }
            unlink_0e4(p);
        }
        r = measure_support(p);
        if (r != 0x7fff7fff) {
            if ((short)(r >> 16) <= limit) {
                p->Ypos -= r & 0xffff0000;
            } else if ((short)r <= limit) {
                p->Ypos = (p->Ypos & 0xffff0000) + (r << 16);
                insert_scene(p, 0);
                return 1;
            }
        }
    }
    r = grid_scan_20b50(p->Xpos >> 16, p->Ypos >> 16, p->Zpos >> 16, p->CurMap);
    if (r != 0x7fff7fff) {
        if ((short)(r >> 16) <= limit) {
            p->Ypos = (p->Ypos & 0xffff0000) - (r & 0xffff0000);
            return 1;
        }
        if ((short)r <= limit) {
            p->Ypos += r << 16;
            return 1;
        }
    }
    return 0;
}

int settle_on_ground(NStype *p)
{
    int limit;
    long r;

    limit = abs((short)((p->Xpos - p->Old_Xpos) >> 16));
    if (limit < 4)
        limit = 4;
    limit += STEP_TOLERANCE;
    r = grid_scan_20b50(p->Xpos >> 16, p->Ypos >> 16, p->Zpos >> 16, p->CurMap);
    if (r != 0x7fff7fff && (short)(r >> 16) <= limit) {
        p->Ypos = (p->Ypos & 0xffff0000) - (r & 0xffff0000);
        return 1;
    }
    return 0;
}

int land_on_support(NStype *p)
{
    /* Measured VC5 declaration order preserves native promoted-sum order
     * with the real pipeline owner header in this unit. */
    short dy, dx, dz;
    long r;

    dy = abs((short)((p->Ypos - p->Old_Ypos) >> 16));
    dx = abs((short)((p->Xpos - p->Old_Xpos) >> 16));
    dz = abs((short)((p->Zpos - p->Old_Zpos) >> 16));
    if (!(p->Class & 0x80000)) {
        if (p->PlParent)
            unlink_0e4(p);
        r = measure_support_above(p);
        if (r != 0x7fff7fff && (short)(r >> 16) <= dy + dx + 2) {
            p->Ypos -= r & 0xffff0000;
            insert_scene(p, 0);
            return 1;
        }
    }
    r = grid_scan_20b50(p->Xpos >> 16, p->Ypos >> 16, p->Zpos >> 16, p->CurMap);
    if (r != 0x7fff7fff) {
        if (!(short)r)
            return 1;
        if ((short)(r >> 16) <= (dy + dx + dz + STEP_TOLERANCE) * 2) {
            p->Ypos -= r & 0xffff0000;
            return 1;
        }
    }
    return 0;
}

int land_on_ground(NStype *p)
{
    long r;
    short dz;
    short dy;
    short dx;

    dy = (short)((p->Ypos - p->Old_Ypos) >> 16);
    if (dy < 0)
        dy = ~dy + 1;
    dx = (short)((p->Xpos - p->Old_Xpos) >> 16);
    if (dx < 0)
        dx = ~dx + 1;
    dz = (short)((p->Zpos - p->Old_Zpos) >> 16);
    if (dz < 0)
        dz = ~dz + 1;
    r = grid_scan_20b50(p->Xpos >> 16, p->Ypos >> 16, p->Zpos >> 16, p->CurMap);
    if (r != 0x7fff7fff) {
        if (!(short)r)
            return 1;
        if ((short)(r >> 16) <= dz + dy + dx + STEP_TOLERANCE) {
            p->Ypos -= r & 0xffff0000;
            return 1;
        }
    }
    return 0;
}

long eng1_2a010(long x, long y, long z, int group)
{
    unsigned short above = 0x7fff, below = 0x7fff;
    NStype *q;
    long d;
    long lo;
    int i;
    CollisionBox b;
    long low, g, a;

    for (i = 0; i < g_actor_worklist_714c0[0]; ) {
        q = (NStype *)g_actor_worklist_714c0[++i];
        if (!SUPPORT_EXTENT(q, &b))
            continue;
        if ((lo = q->Zpos + (b.min_z << 16)) > z || (b.max_z << 16) + lo < z)
            continue;
        if ((lo = q->Xpos + (b.min_x << 16)) > x || (b.max_x << 16) + lo < x)
            continue;
        d = (b.min_y << 16) + q->Ypos - y;
        if (d < 0) {
            d = ~d + 1 >> 16;
            if ((unsigned short)d < above)
                above = (unsigned short)d;
        } else {
            d >>= 16;
            if ((unsigned short)d < below)
                below = (unsigned short)d;
        }
    }
    a = ((unsigned long)above << 16) | below;
    g = grid_scan_20b50(x >> 16, y >> 16, z >> 16, group);
    low = a & 0xffff;
    if (low >= (g & 0xffff))
        low = g & 0xffff;
    if ((a & 0xffff0000) < (g & 0xffff0000))
        a &= 0xffff0000;
    else
        a = g & 0xffff0000;
    return low | a;
}

unsigned long dispatch_local_2a170(long x, long y, long z, int step)
{
    NStype *q;
    int i;
    CollisionBox b;

    g_eng1_spatial_match_actor_6fedc = 0;
    for (i = 0; i < g_actor_worklist_71b20[0]; ) {
        q = (NStype *)g_actor_worklist_71b20[++i];
        if (actor_bounds_2a880(q, &b, 0) && point_in_box_2a810(x, y, z, &b)) {
            g_eng1_spatial_match_actor_6fedc = q;
            return q->Xaim;
        }
    }
    return grid_query_20d30(x >> 16, y >> 16, z >> 16, step) & 0xffff;
}
#endif

/* ---- boxes ---- */

#ifdef ENGINE_MODULE

#ifdef HERCULES_ENGINE3
int actor_extent_1eda0(NStype *p, CollisionBox *b)
{
    int t;

    if (!(p->DefCol.min_x | p->DefCol.max_x)) {
        if (extent_producer_30e40(p, b, 1)) {
            t = b->min_x;
            b->min_x = b->min_z;
            b->min_z = t;
            t = b->max_x;
            b->max_x = b->max_z;
            b->max_z = t;
            return 1;
        }
        return 0;
    }
    b->min_x = p->DefCol.min_x;
    b->max_x = p->DefCol.max_x;
    b->min_y = p->DefCol.min_y;
    b->max_y = p->DefCol.max_y;
    b->min_z = p->DefCol.min_z;
    b->max_z = p->DefCol.max_z;
    return 1;
}
#endif

int actor_extent_2a220(NStype *p, CollisionBox *b)
{
    if (!(p->DefCol.min_x | p->DefCol.max_x))
        return extent_producer_30e40(p, b, 1);
    b->min_x = p->DefCol.min_x;
    b->max_x = p->DefCol.max_x;
    b->min_y = p->DefCol.min_y;
    b->max_y = p->DefCol.max_y;
    b->min_z = p->DefCol.min_z;
    b->max_z = p->DefCol.max_z;
    return 1;
}

#ifdef HERCULES_ENGINE3
#define NEAR_GROUND 0x200
#else
#define NEAR_GROUND 0x140
#endif

void snap_to_ground(NStype *p)
{
    long r = grid_scan_20b50(p->Xpos >> 16, p->Ypos >> 16, p->Zpos >> 16, p->CurMap);
    p->Failure |= 1;
    if ((unsigned short)r < NEAR_GROUND) {
        if ((LEVEL == 2 || LEVEL == 8 ||
             LEVEL == 10) && (p->pCtrl & 0x10000000)) {
            p->Ypos += (r - 0x20) << 16;
            return;
        }
        p->Ypos += r << 16;
        p->Failure &= ~1;
    } else if ((r & 0xffff0000) < 0x1000000) {
        p->Ypos -= r & 0xffff0000;
        p->Failure &= ~1;
    }
}

/* Box queries. */
int eng1_2a3d0(NStype *q, NStype *p);
int eng1_2a460(CollisionBox *box, NStype *q);
int planar_bounds_overlap(CollisionBox *a, CollisionBox *b);
int point_in_planar_bounds(unsigned int x, unsigned int y, CollisionBox *b);
int eng1_2a570(CollisionBox *box, NStype *p);
int eng1_2a660(NStype *q, NStype *p);
int box_overlaps_actor(CollisionBox *box, NStype *q);
int bounds_overlap(CollisionBox *a, CollisionBox *b);
int title_195f0(NStype *p);

long surface_height_at(NStype *p, long x, long z)
{
    CollisionBox b;
    long y = 0x7fff;
    long lo;
    unsigned long h;

    if (actor_extent_2a220(p, &b) &&
        (lo = p->Zpos + (b.min_z << 16)) <= z && (b.max_z << 16) + lo >= z &&
        (lo = p->Xpos + (b.min_x << 16)) <= x && (b.max_x << 16) + lo >= x) {
        h = ((signed char *)p->Aux3Ptr)[((x - lo) >> 16) / p->Aux3Index] << 16;
        if (h != 0x7f0000)
            y = (b.min_y << 16) + p->Ypos + h;
    }
    return y;
}

int eng1_2a3d0(NStype *q, NStype *p)
{
    CollisionBox a, b;

    if (!actor_bounds_2a880(p, &a, 0) || !actor_bounds_2a880(q, &b, 0))
        return 0;
    return !((b.max_x < a.min_x) | (a.max_x < b.min_x) |
             (b.max_y < a.min_y) | (a.max_y < b.min_y));
}

int eng1_2a460(CollisionBox *box, NStype *q)
{
    CollisionBox a;

    if (actor_bounds_2a880(q, &a, 0))
        return !((a.max_y < box->min_y) | (box->max_x < a.min_x) |
                 (box->max_y < a.min_y) | (a.max_x < box->min_x));
    return 0;
}
#endif

int planar_bounds_overlap(CollisionBox *a, CollisionBox *b)
{
    return !((a->max_y < b->min_y) | (b->max_y < a->min_y) |
             (a->max_x < b->min_x) | (b->max_x < a->min_x));
}

int point_in_planar_bounds(unsigned int x, unsigned int y, CollisionBox *b)
{
    int out;
    out = (b->min_y > (short)(y >> 16));
    out |= (b->max_x < (short)(x >> 16));
    out |= (b->min_x > (short)(x >> 16));
    out |= (b->max_y < (short)(y >> 16));
    return !out;
}

int eng1_2a570(CollisionBox *box, NStype *p)
{
    unsigned short x = (unsigned long)p->Xpos >> 16;
    unsigned short y = (unsigned long)p->Ypos >> 16;
    unsigned short z = (unsigned long)p->Zpos >> 16;
    CollisionBox r;

    if (p->pCtrl & 0x10) {
        r.max_x = x - p->DefCol.min_x;
        r.min_x = x - p->DefCol.max_x;
    } else {
        r.min_x = x + p->DefCol.min_x;
        r.max_x = x + p->DefCol.max_x;
    }
    if (p->pCtrl & 0x20) {
        r.max_y = y - p->DefCol.min_x;
        r.min_y = y - p->DefCol.max_x;
    } else {
        r.min_y = y + p->DefCol.min_x;
        r.max_y = y + p->DefCol.max_x;
    }
    return !(((short)(p->DefCol.max_z + z) < box->min_z) | (box->max_z < (short)(p->DefCol.min_z + z)) |
             (r.max_y < box->min_y) | (box->max_y < r.min_y) |
             (box->max_x < r.min_x) | (r.max_x < box->min_x));
}

#ifdef ENGINE_MODULE
int eng1_2a660(NStype *q, NStype *p)
{
    CollisionBox a, b;

    if (!actor_bounds_2a880(p, &a, 0) || !actor_bounds_2a880(q, &b, 0))
        return 0;
    return !((b.max_z < a.min_z) | (a.max_z < b.min_z) |
             (b.max_x < a.min_x) | (a.max_x < b.min_x) |
             (b.max_y < a.min_y) | (a.max_y < b.min_y));
}

void measure_relative_vector(NStype *a, NStype *b, REL *out);

int box_overlaps_actor(CollisionBox *box, NStype *q)
{
    CollisionBox a;
    int valid;

    valid = actor_bounds_2a880(q, &a, 0);
    if (valid)
        return !((a.max_y < box->min_y) | (a.max_z < box->min_z) |
                 (box->max_x < a.min_x) | (box->max_z < a.min_z) |
                 (box->max_y < a.min_y) | (a.max_x < box->min_x));
    return 0;
}
#endif

extern unsigned short g_pipeline_word_71376;
extern long g_actor_worklist_71580[];

int bounds_overlap(CollisionBox *a, CollisionBox *b)
{
    return !((a->max_y < b->min_y) | (b->max_y < a->min_y) |
             (a->max_z < b->min_z) | (b->max_z < a->min_z) |
             (a->max_x < b->min_x) | (b->max_x < a->min_x));
}

void measure_xz_vector(NStype *a, NStype *b, REL *out);
void measure_absolute_vector(NStype *, NStype *, REL *);
void eng1_native_code_target_002ad70(NStype *, NStype *, REL *);

int point_in_box_2a810(unsigned long x, unsigned long y, unsigned long z,
                       CollisionBox *box)
{
    int inside;
    short hx;
    short hz;
    short hy;

    hx = (short)(x >> 16);
    hy = (short)(y >> 16);
    hz = (short)(z >> 16);

    inside = (hx <= box->max_x) &
        (hx >= box->min_x) &
        (hz <= box->max_z) &
        (hy <= box->max_y) &
        (hz >= box->min_z) &
        (hy >= box->min_y);
    return inside;
}

#ifdef ENGINE_MODULE

#ifdef HERCULES_ENGINE3
int actor_bounds_2a880(NStype *p, CollisionBox *b, unsigned short mode)
{
    CollisionBox e;
    unsigned short x, y, z;

    if (extent_producer_30e40(p, &e, mode) && (e.max_x | e.max_y)) {
        x = (unsigned short)((unsigned long)p->Xpos >> 16);
        y = (unsigned short)((unsigned long)p->Ypos >> 16);
        z = (unsigned short)((unsigned long)p->Zpos >> 16);
        if (p->pCtrl & 0x10) {
            b->max_z = x - e.min_z;
            b->min_z = x - e.min_z - e.max_z;
        } else {
            b->min_z = x + e.min_z;
            b->max_z = x + e.min_z + e.max_z;
        }
        if (p->pCtrl & 0x20) {
            b->max_y = y - e.min_y;
            b->min_y = y - e.min_y - e.max_y;
        } else {
            b->min_y = y + e.min_y;
            b->max_y = y + e.min_y + e.max_y;
        }
        b->min_x = z + e.min_x;
        b->max_x = z + e.min_x + e.max_x;
        return 1;
    }
    return 0;
}
#else
int actor_bounds_2a880(NStype *p, CollisionBox *b, unsigned short mode)
{
    CollisionBox e;
    unsigned short x, y, z;

    if (extent_producer_30e40(p, &e, mode) && (e.max_x | e.max_y)) {
        x = (unsigned short)((unsigned long)p->Xpos >> 16);
        y = (unsigned short)((unsigned long)p->Ypos >> 16);
        z = (unsigned short)((unsigned long)p->Zpos >> 16);
        if (p->pCtrl & 0x10) {
            b->max_x = x - e.min_x;
            b->min_x = x - e.min_x - e.max_x;
        } else {
            b->min_x = x + e.min_x;
            b->max_x = x + e.min_x + e.max_x;
        }
        if (p->pCtrl & 0x20) {
            b->max_y = y - e.min_y;
            b->min_y = y - e.min_y - e.max_y;
        } else {
            b->min_y = y + e.min_y;
            b->max_y = y + e.min_y + e.max_y;
        }
        b->min_z = z + e.min_z;
        b->max_z = z + e.min_z + e.max_z;
        return 1;
    }
    return 0;
}
#endif

int eng1_native_code_target_002a950(NStype *p, unsigned short mode)
{
    CollisionBox b;

    if (extent_producer_30e40(p, &b, mode) && (b.max_x | b.max_y)) {
        p->DefCol.min_x = b.min_x;
        p->DefCol.max_x = b.max_x;
        p->DefCol.min_y = b.min_y;
        p->DefCol.max_y = b.max_y;
        p->DefCol.min_z = b.min_z;
        p->DefCol.max_z = b.max_z;
        return 1;
    }
    return 0;
}
#endif

#ifdef HERCULES_ENGINE1
/* Screen tests of the margins around an actor's screen position (Vec): 1 when outside. Every comparison is evaluated. */
int eng1_native_code_target_002a9e0(NStype *p, unsigned short margin)
{
    if (g_pipeline_word_71376 == 0 && (p->pFlag & 3) == 1)
        return ((p->Vec.vx + margin) < 0) | ((p->Vec.vx - margin) > 319);
    return 0;
}

int eng1_native_code_target_002aa30(NStype *p, unsigned short x_margin, unsigned short y_margin)
{
    if (g_pipeline_word_71376 == 0 && (p->pFlag & 3) == 1) {
        return ((p->Vec.vy - y_margin) > 239) |
               ((p->Vec.vy + y_margin) < 0) |
               ((p->Vec.vx + x_margin) < 0) |
               ((p->Vec.vx - x_margin) > 319);
    }
    return 0;
}

int eng1_native_code_target_002aab0(NStype *p, unsigned short x_margin, unsigned short y_margin)
{
    if (g_pipeline_word_71376 == 0 && (p->pFlag & 8))
        return ((p->Vec.vy - y_margin) > 239) | ((p->Vec.vy + y_margin) < 0) |
               ((p->Vec.vx + x_margin) < 0) | ((p->Vec.vx - x_margin) > 319);
    return 0;
}
#endif

/* ---- distances ---- */

void measure_relative_vector(NStype *a, NStype *b, REL *out)
{
    /* ENG3 orders the commutative planar shifts opposite ENG1's native order. */
    short x, y, z;

    int temp;
    unsigned short direction = 4;
    x = out->Dx = (a->Xpos - b->Xpos) >> 16;
    y = out->Dy = (a->Ypos - b->Ypos) >> 16;
    z = out->Dz = (a->Zpos - b->Zpos) >> 16;
    if (x < 0) { x = ~x + 1; direction = 6; }
    if (y < 0) { y = ~y + 1; direction -= 4; }
    if (z < 0) { z = ~z + 1; direction |= 8; }
    if (x < y) { temp = x; x = y; y = temp; ++direction; }
    out->hypo = x + (y >> 3) + (y >> 2);
    if (x < z) { temp = x; x = z; z = temp; }
    out->hypo3 = x + 11 * (y >> 5) + (z >> 2);
    out->dir = direction;
}

void measure_absolute_vector(NStype *a, NStype *b, REL *out)
{
    short z;
    unsigned short direction = 4;
    short y;
    int temp;
    short x;
    x = (a->Xpos - b->Xpos) >> 16;
    y = (a->Ypos - b->Ypos) >> 16;
    z = (a->Zpos - b->Zpos) >> 16;
    if (x < 0) { x = ~x + 1; direction = 6; }
    if (y < 0) { y = ~y + 1; direction -= 4; }
    if (z < 0) { z = ~z + 1; direction |= 8; }
    out->Dx = x; out->Dy = y; out->Dz = z;
    if (x < y) { temp = x; x = y; y = temp; ++direction; }
    out->hypo = x + (y >> 3) + (y >> 2);
    if (x < z) { temp = x; x = z; z = temp; }
    out->hypo3 = x + 11 * (y >> 5) + (z >> 2);
    out->dir = direction;
}

void measure_xz_vector(NStype *a, NStype *b, REL *out)
{
    short x, z;
    int temp;
    unsigned short direction = 4;
    x = (a->Xpos - b->Xpos) >> 16;
    z = (a->Zpos - b->Zpos) >> 16;
    if (x < 0) { x = ~x + 1; direction = 6; }
    if (z < 0) { z = ~z + 1; direction |= 8; }
    out->Dx = x; out->Dy = 0; out->Dz = z;
    if (x < z) { temp = x; x = z; z = temp; }
    out->hypo = x + (z >> 3) + (z >> 2);
    out->hypo3 = 0;
    out->dir = direction;
}

/* The distance to the point that `b` moves to. */
void eng1_native_code_target_002ad70(NStype *a, NStype *b, REL *out)
{
    short x, y, z;
    int temp;
    unsigned short direction = 4;
    x = (a->Xpos - b->Xaim) >> 16;
    y = (a->Ypos - b->Yaim) >> 16;
    z = (a->Zpos - b->Zaim) >> 16;
    if (x < 0) { x = ~x + 1; direction = 6; }
    if (y < 0) { y = ~y + 1; direction -= 4; }
    if (z < 0) { z = ~z + 1; direction |= 8; }
    out->Dx = x; out->Dy = y; out->Dz = z;
    if (x < y) { temp = x; x = y; y = temp; ++direction; }
    out->hypo = x + (y >> 3) + (y >> 2);
    if (x < z) { temp = x; x = z; z = temp; }
    out->hypo3 = x + 11 * (y >> 5) + (z >> 2);
    out->dir = direction;
}

#ifdef HERCULES_ENGINE1
void eng1_native_code_target_002ae50(NStype *p)
{
    int x, y;

    if (title_195f0(p) == -1) {
        p->pFlag |= 8;
        return;
    }
    if (g_pipeline_word_71376) {
        y = 0;
        x = 0;
    } else {
        x = p->Vec.vx;
        y = p->Vec.vy;
    }
    if (x >= -32 && y >= -32 && x <= 352 && y <= 272)
        p->pFlag |= 2;
}

void *eng1_native_code_target_002aea0(NStype *point,int depth_limit,
    int planar_limit)
{
    void *best=0;
    long x=point->Xpos>>16;
    long y=point->Ypos>>16;
    long z=point->Zpos>>16;
    long count=(long)g_actor_worklist_71580[0];
    if(count>0) {
        int best_distance=planar_limit;
        long *cursor=g_actor_worklist_71580;
        do {
            NStype *actor=(NStype *)cursor[1];
            short dx,dy,dz;
            int temp,estimate;
            ++cursor;
            dz=z-(actor->Zpos>>16);
            if(dz<0)dz=~dz+1;
            if(dz<depth_limit) {
                dx=x-(actor->Xpos>>16);
                dy=y-(actor->Ypos>>16);
                if(dx<0)dx=~dx+1;
                if(dy<0)dy=~dy+1;
                if(dx<dy){temp=dx;dx=dy;dy=temp;}
                estimate=dx+(dy>>3)+(dy>>2);
                if(estimate<best_distance) {
                    best_distance=estimate;
                    best=actor;
                }
            }
        } while(--count);
    }
    return best;
}
#endif
