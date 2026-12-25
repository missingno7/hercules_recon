/* Matched effect initialization and wrapped-coordinate helpers.
 * Provisional shared offsets; not a recovered original translation unit. */
typedef struct Effect {
    long x,y,z;
    unsigned char unknown_c[0x22-0xc];
    unsigned char category, mode;
    unsigned char unknown_24[6];
    short state;
    unsigned char unknown_2c[4];
    short ticks, phase;
    unsigned short sprite;
    unsigned char unknown_36[4];
    short scale;
    unsigned char unknown_3c[0x50-0x3c];
    unsigned long flags, render_flags;
    unsigned char unknown_58[0x70-0x58];
    short speed, step;
} Effect;
void initialize_backdrop(Effect *p)
{
    p->render_flags=0x90000000; p->flags|=0x20000;
    p->step=0x200; p->scale=0x3ff; p->sprite=14;
    p->x=0x4000000; p->z+=0x100000; p->mode=4;
}
void initialize_particle(Effect *p)
{ p->flags=2; p->category=1; p->ticks=0; }
int wrapped_delta(long a,long b)
{
    int delta;
    a>>=16; b>>=16;
    if(b>=a) delta=b-a; else delta=b-a+4096;
    if(delta>=2048) delta-=4096;
    return delta;
}
void initialize_burst(Effect *p)
{ p->render_flags|=5; p->scale*=3; p->ticks=0; p->sprite=0; }

/* Missing ENG1 callbacks interleaved with this unit's accepted effect
 * initializers. Reuses the older refinery_blind source after original-entry
 * review; all shared objects and callees use their current owner names. */
extern Effect *g_title_frame_main_pool;
extern unsigned long eng1_sim_state_72110;
extern long g_cluster_tick_6fe30;
extern long g_busy, g_cluster_unknown_6fe28;
extern long *g_cluster_script_cursor_6fcf0, *g_cluster_script_start_6fe0c;
extern void release_actor(Effect *);
extern int remove_actor(Effect *);
extern unsigned int random_limit(int);
extern void select_frame(Effect *, int);
extern void LinkedSoundFx_6da0(int, void *);

void tick_particle(Effect *p)
{
    p->y -= 0x10000;
    p->ticks ^= 1;
    if (p->ticks)
        release_actor(p);
}

void initialize_flicker(Effect *p)
{
    p->flags |= 0x20000;
    p->render_flags |= 0x80000005;
    p->sprite = 93;
    p->phase = (short)random_limit(2);
}

void tick_flicker(Effect *p)
{
    int delta = wrapped_delta(p->x, g_title_frame_main_pool->x);
    if (delta < 1024 && delta >= -1024)
        p->render_flags &= 0x7fffffff;
    else
        p->render_flags |= 0x80000000;
    if ((unsigned short)(g_cluster_tick_6fe30 & 1) == p->phase) {
        ++p->sprite;
        if (p->sprite >= 101)
            p->sprite = 93;
    }
}

void eng1_native_code_target_021810(Effect *p)
{
    if (!g_cluster_unknown_6fe28) {
        if (!g_busy && random_limit(4) < 3 && !eng1_sim_state_72110) {
            g_busy = 1;
            select_frame(p, 3);
            if (!random_limit(4))
                LinkedSoundFx_6da0(450, 0);
        }
    } else
        --g_cluster_unknown_6fe28;
}

void eng1_native_code_target_021880(Effect *p)
{
    long opcode = *g_cluster_script_cursor_6fcf0++;
    /* Native retry reloads the same start on every negative opcode. A
     * negative start loops forever; it does not skip to the next element. */
    while (opcode < 0) {
        g_cluster_script_cursor_6fcf0 = g_cluster_script_start_6fe0c;
        opcode = *g_cluster_script_cursor_6fcf0++;
    }
    switch (opcode) {
    case 0: select_frame(p, 2); break;
    case 1: select_frame(p, 6); break;
    case 2: select_frame(p, 5); break;
    }
}

void tick_burst(Effect *p)
{
    if (--p->ticks <= 0) {
        p->ticks = 2;
        if (!p->sprite)
            p->sprite = 134;
        else
            ++p->sprite;
        if (p->sprite >= 148)
            remove_actor(p);
    }
}

void initialize_sound_effect(Effect *p)
{
    p->mode = 5;
    p->render_flags |= 5;
    p->ticks = p->phase = 0;
    p->scale *= 3;
    p->y = 0x2e00000;
    p->x = 0x4000000;
    p->z = 0x2900000;
    p->speed = 128;
    LinkedSoundFx_6da0(467, 0);
}
