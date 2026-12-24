/* ENG1 1a280/1a2b0/1a390. Numeric fields are evidence-backed views;
 * WORD-map roots use the existing complete owner, not duplicate storage.
 * Preserve live root reloads, low-WORD arithmetic and post-service flag reads.
 */
#include <stddef.h>
#include <stdlib.h>
#include "setup_shared_state.h"

typedef struct PairActor {
    long x,y;
    unsigned long z;
    unsigned char unknown0c[4];
    unsigned short w10;
    unsigned char unknown12[0x10];
    unsigned char b22,b23;
    unsigned char unknown24[10];
    unsigned short w2e,w30,w32,w34,w36,w38,w3a,w3c,w3e;
    unsigned char unknown40[10];
    unsigned short w4a;
    long d4c;
    unsigned long d50,d54,d58,d5c,d60;
    unsigned short *d64;
    unsigned char unknown68[8];
    unsigned short w70,w72;
    short w74;
    unsigned char unknown76[0x1e];
    unsigned char b94,b95,b96,b97;
    unsigned short w98,w9a;
    long old_x,old_y,old_z;
    long a8,ac,b0,b4,b8,bc,c0,c4,c8,cc,d0,d4;
} PairActor;

extern unsigned char *g_eng1_setup_pointer_72018,*g_eng1_setup_pointer_72164;
extern unsigned char *g_collision_context;
extern void *g_normal_actor_pool;
extern unsigned short g_eng1_config_word_pool_55478[96];
void reset_frame_state(void *);
int eng1_interpret_word_stream(void *);
void remove_middle_actor(void *);

#define COLLISION ((PairActor *)g_collision_context)
#define NORMAL ((PairActor *)g_normal_actor_pool)
typedef char pair_view[(offsetof(PairActor,w2e)==0x2e &&
    offsetof(PairActor,w3e)==0x3e && offsetof(PairActor,d64)==0x64 &&
    offsetof(PairActor,b94)==0x94)?1:-1];

void eng1_native_code_target_001a280(void)
{
    if (((PairActor *)g_eng1_setup_pointer_72018)->w2e != 0) {
        remove_middle_actor(g_eng1_setup_pointer_72018);
        remove_middle_actor(g_eng1_setup_pointer_72164);
    }
}

void eng1_native_code_target_01a2b0(PairActor *p)
{
    if (p == (PairActor *)g_eng1_setup_pointer_72018) {
        p->d64=g_eng1_config_word_pool_55478+24;
        p->w3e=(unsigned short)(COLLISION->w10+0x20);
    } else {
        p->d64=g_eng1_config_word_pool_55478+36;
        p->w3e=(unsigned short)(COLLISION->w10-0x20);
    }
    p->x=(long)((unsigned long)COLLISION->x-0x80000UL);
    p->y=(long)((unsigned long)COLLISION->y-0x300000UL);
    p->z=NORMAL->z;
    p->w3a=0x100;
    p->w70=0xa0;
    p->w72=0;
    p->w74=0;
    p->b22=2;
    reset_frame_state(p);
    eng1_interpret_word_stream(p);
    p->d50|=0x20000;
    p->d54|=0x2005;
    p->b23=5;
    p->w4a=0xa0;
    p->b94=COLLISION->b94;
    p->b95=0xff;
}

void eng1_native_code_target_01a390(PairActor *p)
{
    int index=NORMAL->w34;
    index-=0x15f;
    if(index<0)index=0;
    if(index>9)index=9;
    p->w72=g_eng1_config_word_pool_55478[48+index];
    if(eng1_interpret_word_stream(p)==1)eng1_native_code_target_001a280();
}

/* Native ENG1 0x1a3e0: initialize the setup actor when its state is zero. */
/* Header-backed non-volatile state pointer; PairActor is a field view. */
extern void __cdecl initialize_middle_actor(void *);
extern void __cdecl eng1_native_code_target_01a440(PairActor *);

void __cdecl eng1_native_code_target_001a3e0(void)
{
    PairActor *actor = (PairActor *)g_eng1_setup_pointer_72020;

    if (actor->w2e == 0) {
        initialize_middle_actor(actor);
        actor = (PairActor *)g_eng1_setup_pointer_72020;
        actor->w2e = 0x4001;
        actor = (PairActor *)g_eng1_setup_pointer_72020;
    }

    eng1_native_code_target_01a440(actor);
}

/* Native ENG1 0x1a410: conditionally unlink the setup actor and its sound id. */
extern PairActor *g_native_pointer_7217c;
extern int remove_actor_variant(PairActor *actor);
extern void RemoveFxIdLinks_7f8e(unsigned short id, void *owner);

void eng1_native_code_target_001a410(void)
{
    PairActor *actor = (PairActor *)g_eng1_setup_pointer_72020;

    if (actor->w2e != 0) {
        remove_actor_variant(actor);
        RemoveFxIdLinks_7f8e(0x26, g_native_pointer_7217c);
    }
}


/* Native weapon callbacks 19f50..1a950. Physical views use PSX member widths
 * only where the PC accesses independently agree. Extern arrays below are
 * unresolved dependencies; no capacity or storage is invented. */
#include "../shared/engine_interface.h"
typedef struct WeaponAim { short angle, sprite, x, y, z_angle; } WeaponAim;
typedef struct WeaponEntry { long x, y, angle; unsigned short sprite, flags; } WeaponEntry;
typedef struct WeaponBounds { short lo[3], hi[3]; } WeaponBounds;
extern WeaponAim g_eng1_rows_54c98[], g_eng1_rows_54d60[];
extern long g_eng1_weapon_velocity_55448[];
extern long g_damage_table_55348[][8];
extern unsigned char g_eng1_weapon_entries_55548[];
extern WeaponEntry *g_eng1_weapon_trails_55c18[];
extern unsigned char g_71ee0[];
extern unsigned short g_eng1_weapon_angle_71fd0, g_eng1_weapon_trail_71fd2;
extern unsigned short g_eng1_weapon_angles_71fe0[];
extern long g_camera_z_offset_70d18;
extern short g_sine_table_5a848[];
extern unsigned short *g_configuration_dword_713bc;
extern void *eng1_native_code_target_002aea0(void *, int, int);
extern unsigned char eng1_native_code_target_002b5e0(void *, void *, unsigned char);
extern int eng1_29f50(void *);
extern unsigned long dispatch_local_30010(long, long, long, unsigned short);
extern int eng1_native_code_target_002aa30(void *, int, int);
extern void eng1_30290(void *, unsigned short);
extern void release_actor(void *);
extern void attach_entries(void *, void *);
extern void *spawn_kind(long, long, long, unsigned short);
extern unsigned long dispatch_local_2a170(unsigned long, unsigned long, unsigned long, unsigned long);
extern void *eng1_129e0(long, long, long, int, long);
extern void LinkedSoundFxAt_75e3(unsigned short, void *, void *);
typedef char weapon_entry_16[(sizeof(WeaponEntry)==16 &&
    offsetof(PairActor,w98)==0x98 && offsetof(PairActor,a8)==0xa8 &&
    offsetof(PairActor,d4)==0xd4 && sizeof(WeaponBounds)==12)?1:-1];

void eng1_native_code_target_019f50(PairActor *p)
{
    int direction;
    unsigned char *context;
    int category;
    short *health;
    reset_frame_state(p);
    p->d50 |= 0x20000UL;
    p->d54 |= 0x2005UL;
    p->w3e = (unsigned short)(COLLISION->w10 - 0x10);
    p->b23 = 5;
    p->w4a = 0xe0;
    p->b94 = COLLISION->b94;
    p->b95 = 0xff;
    p->x = (long)((unsigned long)p->x + ((unsigned long)(long)g_eng1_rows_54d60[g_eng1_setup_word_6ef78].x << 16));
    p->y = (long)((unsigned long)p->y + ((unsigned long)(long)g_eng1_rows_54d60[g_eng1_setup_word_6ef78].y << 16));
    p->z = NORMAL->z;
    /* Native reads the LOW BYTE of the signed angle record, then shifts it. */
    direction = (g_eng1_rows_54d60[g_eng1_setup_word_6ef78].angle & 0xff) >> 2 & 0x3e;
    p->a8 = g_eng1_weapon_velocity_55448[direction];
    p->ac = 0xf0000; p->b0 = 0xa000; p->b4 = 0xf000;
    p->b8 = g_eng1_weapon_velocity_55448[direction + 1];
    p->bc = 0xa0000; p->c0 = 0x8000; p->c4 = 0xa000;
    p->c8 = 0; p->cc = 0xa0000; p->d0 = 0x8000; p->d4 = 0xa000;
    p->d5c = (unsigned long)eng1_native_code_target_002aea0(p, 0x30, 0x140);
    LinkedSoundFxAt_75e3(0x4811, p, g_collision_context);
    category = (signed char)g_eng1_setup_byte_6efb4;
    if (!g_eng1_setup_clear_72140[category]) {
        context = (unsigned char *)g_engine_interface.context_004;
        ((short *)(context + 0x24))[category] -= 12;
        context = (unsigned char *)g_engine_interface.context_004;
        category = (signed char)g_eng1_setup_byte_6efb4;
        health = (short *)(context + 0x24) + category;
        if (*health <= 0) {
            *health = 0;
            g_eng1_setup_byte_6efb4 = 0;
        }
    }
}

void eng1_native_code_target_01a0f0(PairActor *p)
{
    PairActor *target = (PairActor *)p->d5c;
    eng1_interpret_word_stream(p);
    p->w74 -= 0x80;
    if (!target)
        target = (PairActor *)eng1_native_code_target_002aea0(p, 0x30, 0x140);
    else if (!(target->d50 & 0x200UL) || target->w2e == 0)
        target = 0;
    if (target)
        eng1_native_code_target_002b5e0(p, target, 3);
    else
        eng1_native_code_target_002b5e0(p, 0, 0x40);
    p->d5c = (unsigned long)target;
    if (eng1_29f50(p))
        eng1_30290(p, 1);
    if (dispatch_local_30010(p->x, p->y, (long)p->z, 1))
        eng1_30290(p, 1);
    if (target) {
        if (eng1_native_code_target_002aa30(p, 0x100, 0x100))
            remove_actor_variant(p);
    } else if (eng1_native_code_target_002aa30(p, 0x40, 0x40))
        remove_actor_variant(p);
}

void eng1_native_code_target_01a1d0(PairActor *p)
{
    reset_frame_state(p);
    p->d54 |= 0x2005UL;
    p->w3e = (unsigned short)(COLLISION->w10 - 0x10);
    p->b23 = 5;
    p->w4a = 0xa0;
    p->w74 = (unsigned short)((g_engine_interface.context_004->tick_038 & 7) << 7);
}

void eng1_native_code_target_001a220(void)
{
    if (((PairActor *)g_eng1_setup_pointer_72018)->w2e == 0) {
        initialize_middle_actor(g_eng1_setup_pointer_72018);
        initialize_middle_actor(g_eng1_setup_pointer_72164);
        ((PairActor *)g_eng1_setup_pointer_72018)->w2e = 0x4006;
        ((PairActor *)g_eng1_setup_pointer_72164)->w2e = 0x4006;
    }
    eng1_native_code_target_01a2b0((PairActor *)g_eng1_setup_pointer_72018);
    eng1_native_code_target_01a2b0((PairActor *)g_eng1_setup_pointer_72164);
}

void eng1_native_code_target_01a440(PairActor *p)
{
    unsigned short angle;
    int i;
    p->d50 |= 0x20800UL;
    p->d54 |= 0x20700000UL;
    p->b23 = 4;
    p->z = NORMAL->z;
    p->x = (long)((unsigned long)COLLISION->x + ((unsigned long)(long)g_eng1_rows_54c98[g_eng1_setup_word_6ef78].x << 16));
    p->y = (long)((unsigned long)COLLISION->y + ((unsigned long)(long)g_eng1_rows_54c98[g_eng1_setup_word_6ef78].y << 16));
    p->w74 = g_eng1_rows_54c98[g_eng1_setup_word_6ef78].z_angle;
    p->w38 = COLLISION->w38;
    p->w4a = 0xe0;
    p->d64 = g_eng1_config_word_pool_55478 + 60;
    p->b22 = 2;
    reset_frame_state(p);
    eng1_interpret_word_stream(p);
    attach_entries(p, g_eng1_weapon_entries_55548);
    angle = g_eng1_rows_54c98[g_eng1_setup_word_6ef78].z_angle;
    g_eng1_weapon_trail_71fd2 = 0;
    p->w74 = angle;
    g_eng1_weapon_angle_71fd0 = angle;
    for (i = 0; i < 20; ++i) {
        g_eng1_weapon_angles_71fe0[i] = angle;
        ((WeaponBounds *)(void *)g_71ee0)[i].lo[0] = 0; ((WeaponBounds *)(void *)g_71ee0)[i].hi[0] = 0;
        ((WeaponBounds *)(void *)g_71ee0)[i].lo[1] = 0; ((WeaponBounds *)(void *)g_71ee0)[i].hi[1] = 0;
        ((WeaponBounds *)(void *)g_71ee0)[i].lo[2] = 0; ((WeaponBounds *)(void *)g_71ee0)[i].hi[2] = 0;
    }
    if (((unsigned char *)g_engine_interface.context_004)[0] != 9 &&
            g_camera_z_offset_70d18 > -0x50)
        ((PairActor *)g_eng1_setup_pointer_72020)->w36 -= 3;
    p->w98 = p->w36;
}

/* Native 1a7fe..1a825: retain the indexed global view and paired axis stores.
 * VC5 chooses a different induction base when these stores are in the caller. */
static __inline void set_weapon_bounds(int i, unsigned long x, unsigned long y, unsigned long z)
{
    ((WeaponBounds *)(void *)g_71ee0)[i].lo[0] = (short)(x - 8);
    ((WeaponBounds *)(void *)g_71ee0)[i].hi[0] = (short)(x + 8);
    ((WeaponBounds *)(void *)g_71ee0)[i].lo[1] = (short)(y - 8);
    ((WeaponBounds *)(void *)g_71ee0)[i].hi[1] = (short)(y + 0x18);
    ((WeaponBounds *)(void *)g_71ee0)[i].lo[2] = (short)(z - 0x10);
    ((WeaponBounds *)(void *)g_71ee0)[i].hi[2] = (short)(z + 0x10);
}

void eng1_native_code_target_01a5a0(PairActor *p)
{
    WeaponEntry *entries, *read_entry, *write_entry;
    WeaponBounds *bounds = (WeaponBounds *)(void *)g_71ee0;
    PairActor *trail;
    int sprite;
    int i;
    unsigned long x, y, z, phase;
    unsigned short old;
    long angle, increment, delta, rate, distance;
    eng1_interpret_word_stream(p);
    entries = (WeaponEntry *)p->d5c;
    /* Native 1a5b1..1a5bd saves this pointer before the trail's callbacks. */
    read_entry = entries;
    angle = (short)p->w74;
    if (!entries)
        return;
    if ((unsigned int)g_eng1_weapon_angle_71fd0 != angle) {
        trail = (PairActor *)spawn_kind(p->x, p->y, (long)p->z, 0x2004);
        if (trail) {
            trail->d50 |= 0x20800UL;
            trail->d54 |= 0x20700000UL;
            trail->b23 = 4;
            trail->w4a = p->w4a;
            trail->w74 = g_eng1_weapon_angle_71fd0;
            reset_frame_state(trail);
            eng1_interpret_word_stream(trail);
            sprite = trail->w34;
            write_entry = g_eng1_weapon_trails_55c18[g_eng1_weapon_trail_71fd2];
            trail->d5c = (unsigned long)write_entry;
            ++g_eng1_weapon_trail_71fd2;
            trail->w36 = p->w36;
            g_eng1_weapon_trail_71fd2 &= 3;
            for (i = 0; i < p->w36; ++i) {
                write_entry->angle = read_entry->angle;
                write_entry->x = read_entry->x;
                write_entry->sprite = (unsigned short)(sprite + (i & 1));
                ++read_entry; ++write_entry;
            }
        }
        g_eng1_weapon_angle_71fd0 = (unsigned short)angle;
    }
    p->w36 = p->w98;
    sprite = p->w34;
    x = (unsigned long)p->x >> 16;
    y = (unsigned long)p->y >> 16;
    z = p->z >> 16;
    phase = g_engine_interface.context_004->tick_038 << 7;
    increment = ((g_sine_table_5a848[(g_engine_interface.context_004->tick_038 & 0x3f) << 4] * 126L) >> 16) + 0xbc;
    for (i = 0; i < p->w36; ++i) {
        old = g_eng1_weapon_angles_71fe0[i];
        delta = g_eng1_weapon_angle_71fd0 - old;
        if (delta) {
            /* 553a8 is the WORD view beginning 96 bytes into the already named
             * damage region. Its historical boundary is unresolved. */
            rate = ((unsigned short *)(void *)g_damage_table_55348)[48 + i];
            distance = abs(delta);
            if (distance <= rate)
                delta = 0;
            else if (delta < 0)
                delta += rate;
            else
                delta -= rate;
        }
        g_eng1_weapon_angles_71fe0[i] = (unsigned short)(old + delta);
        entries[i].sprite = (unsigned short)sprite;
        if (++sprite > 20)
            sprite = 5;
        entries[i].angle = delta / 2 + ((g_sine_table_5a848[phase & 0x3ff] * 36L) >> 16);
        phase += increment;
        set_weapon_bounds(i, x, y, z);
        angle = (long)((unsigned long)angle - (unsigned long)entries[i].angle);
        y -= (g_sine_table_5a848[(angle - 0x100) & 0x3ff] * 2L) >> 12;
        x += (g_sine_table_5a848[(angle - 0x200) & 0x3ff] * 2L) >> 12;
    }
    for (i = 0; i < ((PairActor *)g_eng1_setup_pointer_72020)->w36; ++i) {
        PairActor *normal = NORMAL;
        unsigned short hit = g_configuration_dword_713bc[dispatch_local_2a170(
            ((normal->b94 ? -0x20 : 0x10) + bounds[i].hi[0]) << 16,
            bounds[i].hi[1] << 16,
            bounds[i].hi[2] << 16, 0)];
        if ((hit & 0x201) == 1) {
            ((PairActor *)g_eng1_setup_pointer_72020)->w36 = (unsigned short)(i + 1);
            normal = NORMAL;
            eng1_129e0(((normal->b94 ? 0 : 0x10) + bounds[i].lo[0]) << 16,
                bounds[i].lo[1] << 16,
                bounds[i].lo[2] << 16, 0x2010, 5);
        }
    }
}

void eng1_native_code_target_01a950(PairActor *p)
{
    WeaponEntry *entries;
    unsigned int sprite;
    int i;
    eng1_interpret_word_stream(p);
    entries = (WeaponEntry *)p->d5c;
    if (entries && (sprite = p->w34) != 0) {
        for (i = 0; i < p->w36; ++i)
            entries[i].sprite = (unsigned short)(sprite + (i & 1));
    } else
        release_actor(p);
}
