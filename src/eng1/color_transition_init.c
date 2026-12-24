#include "color_transition_views.h"

/* ENG1 callback pair44 initializer, RVA0x1eba0. */
void __cdecl eng1_native_code_target_01eba0(void *object)
{
    color_u8 *bytes;
    color_u32 current;
    color_u32 target;

    bytes = (color_u8 *)object;
    *(color_u32 *)(void *)(bytes + 0x54) = 0UL;
    *(color_u16 *)(void *)(bytes + 0x34) = 0U;
    *(color_u16 *)(void *)(bytes + 0x32) = 0xffbbU;

    g_eng1_color_transition_timer_71ecc = 0xffffffffUL;
    g_eng1_color_transition_state_6f4a8.selection = 0xffffffffUL;
    g_eng1_color_transition_state_6f4a8.previous_selection = 0xffffffffUL;

    target = g_eng1_color_transition_pairs_589b8[0].target;
    g_eng1_color_transition_state_6f4a8.previous_current = target;
    g_eng1_color_transition_state_6f4a8.target_value = target;
    g_eng1_color_transition_state_6f4a8.previous_target = target;
    current = g_eng1_color_transition_pairs_589b8[0].current;
    g_eng1_color_transition_state_6f4a8.interpolation = 0UL;
    g_eng1_color_transition_state_6f4a8.current_target = current;
    g_eng1_color_transition_state_6f4a8.current_value = current;
}

/* The next measured family after the effect handlers, around the existing
 * 1eba0 initializer. Descriptor/palette extents remain external obligations. */
#include "initial_spatial_roots.h"
#include "../shared/engine_interface.h"

typedef struct ColorEffect ColorEffect;
typedef struct ColorEffectDescriptor36 {
    color_u16 prims, count;
    color_u8 scroll, divisor, density, blend;
    short x, y, z;
    color_u8 r, g, b, unknown_11[3];
    void (__cdecl *place)(ColorEffect *, int);
    void (__cdecl *update)(ColorEffect *, int);
    long *pattern;
    void *palette;
} ColorEffectDescriptor36;
struct ColorEffect {
    long x, y, z;
    color_u8 unknown_00c[0x21 - 0x0c];
    color_u8 scroll;
    color_u8 unknown_022[0x40 - 0x22];
    color_u16 count, blend, prims;
};
typedef char color_descriptor_is_36[(sizeof(ColorEffectDescriptor36) == 36) ? 1 : -1];
extern ColorEffectDescriptor36 g_level6_effect_descriptors_588e0[];
extern unsigned char g_level6_color_presets_589f8[][6];
extern unsigned int random_limit(int);
extern void play_sound(int, void *);
extern void eng1_02920(ColorEffect *, int);
extern int eng1_02500(ColorEffect *, ColorEffectDescriptor36 *);
extern void set_scale_2c20(ColorEffect *, int);
extern void eng1_02b30(ColorEffect *, int);
extern short g_sine_table_5a848[];

void eng1_native_code_target_001eb60(ColorEffect *p, long phase)
{
    long width;
    width = (long)((unsigned long)g_sine_table_5a848[((phase >> 2) + 256) & 1023] << 1);
    width *= (long)g_eng1_color_transition_state_6f4a8.previous_target;
    eng1_02920(p, width >> 16);
}

void eng1_native_code_target_01ed00(ColorEffect *p)
{
    unsigned char *bytes = (unsigned char *)p;
    *(unsigned long *)(void *)(bytes + 0x54) = 0x800;
    *(unsigned long *)(void *)(bytes + 0x50) |= 0x10000000;
    eng1_02500(p, g_level6_effect_descriptors_588e0);
}

void eng1_native_code_target_01ed30(ColorEffect *p)
{
    long selection, value, from;
    if ((long)g_eng1_color_transition_timer_71ecc > 0 &&
        --g_eng1_color_transition_timer_71ecc == 0) {
        selection = (long)g_eng1_color_transition_state_6f4a8.selection;
        if (selection < 5) ++g_eng1_color_transition_state_6f4a8.selection;
    }
    selection = (long)g_eng1_color_transition_state_6f4a8.selection;
    if (g_eng1_color_transition_state_6f4a8.previous_selection == (color_u32)selection) return;
    g_eng1_color_transition_state_6f4a8.previous_selection = (color_u32)selection;
    if (selection == 0) {
        *(color_u32 *)(void *)((color_u8 *)p + 0x54) |= 0x80000000;
        play_sound(0x192, 0);
        g_level6_color_pending_6fea0 =
            g_level6_color_presets_589f8[g_eng1_color_transition_state_6f4a8.selection];
        return;
    }
    if (!g_eng1_color_transition_state_6f4a8.interpolation)
        g_level6_color_pending_6fea0 = g_level6_color_presets_589f8[selection];
    g_eng1_color_transition_state_6f4a8.interpolation += 2;
    if ((long)g_eng1_color_transition_state_6f4a8.interpolation > 255) {
        g_eng1_color_transition_state_6f4a8.interpolation = 0;
        value = g_level6_effect_descriptors_588e0[selection].count;
        if (value < 0) value = 0;
        else if (value > p->prims) value = p->prims;
        p->count = (color_u16)value;
        value = g_level6_effect_descriptors_588e0[g_eng1_color_transition_state_6f4a8.selection].scroll;
        if (value < 0) value = 0;
        else if (value > 8) value = 8;
        p->scroll = (color_u8)value;
        set_scale_2c20(p, g_level6_effect_descriptors_588e0[g_eng1_color_transition_state_6f4a8.selection].divisor);
        eng1_02b30(p, g_level6_effect_descriptors_588e0[g_eng1_color_transition_state_6f4a8.selection].density);
        g_eng1_color_transition_state_6f4a8.current_value =
            g_eng1_color_transition_state_6f4a8.current_target;
        g_eng1_color_transition_state_6f4a8.previous_current =
            g_eng1_color_transition_state_6f4a8.target_value;
        return;
    }
    g_eng1_color_transition_state_6f4a8.current_target =
        g_eng1_color_transition_pairs_589b8[selection].current;
    g_eng1_color_transition_state_6f4a8.target_value =
        g_eng1_color_transition_pairs_589b8[selection].target;
    value = g_level6_effect_descriptors_588e0[selection].count;
    if (value < 0) value = 0;
    else if (value > p->prims) value = p->prims;
    p->count = (color_u16)value;
    from = g_level6_effect_descriptors_588e0[g_eng1_color_transition_state_6f4a8.previous_selection].scroll;
    value = g_level6_effect_descriptors_588e0[g_eng1_color_transition_state_6f4a8.selection].scroll;
    value = (((value - from) * (long)g_eng1_color_transition_state_6f4a8.interpolation) >> 8) + from;
    if (value < 0) value = 0;
    else if (value > 8) value = 8;
    p->scroll = (color_u8)value;
    from = g_level6_effect_descriptors_588e0[g_eng1_color_transition_state_6f4a8.previous_selection].divisor;
    value = g_level6_effect_descriptors_588e0[g_eng1_color_transition_state_6f4a8.selection].divisor;
    set_scale_2c20(p, (((value - from) * (long)g_eng1_color_transition_state_6f4a8.interpolation) >> 8) + from);
    from = g_level6_effect_descriptors_588e0[g_eng1_color_transition_state_6f4a8.previous_selection].density;
    value = g_level6_effect_descriptors_588e0[g_eng1_color_transition_state_6f4a8.selection].density;
    eng1_02b30(p, (((value - from) * (long)g_eng1_color_transition_state_6f4a8.interpolation) >> 8) + from);
    from = (long)g_eng1_color_transition_state_6f4a8.previous_current;
    value = (long)g_eng1_color_transition_state_6f4a8.target_value;
    g_eng1_color_transition_state_6f4a8.previous_target =
        (((value - from) * (long)g_eng1_color_transition_state_6f4a8.interpolation) >> 8) + from;
}

/* Native 1efa0..1f0e0: the two visible backdrop sprites feed the same frame
 * cursor and ordering-table owner used by the existing renderer clients. */
extern long g_camera_x_70ca0;
extern unsigned long g_frame_global_70cf4;
extern unsigned short g_frame_global_73480;
extern unsigned char *g_frame_global_73484;
extern unsigned char *g_dispatch_frame_current_71ec4;
extern ColorEffect *g_alternate_actor_pool;
extern int eng1_32300(ColorEffect *);
extern void title_0c810(short *);
void eng1_native_code_target_001efe0(long);

void eng1_frame_target_01efa0(void)
{
    unsigned char *frame;
    eng1_native_code_target_001efe0(0xb80);
    eng1_native_code_target_001efe0(0x580);
    frame = g_dispatch_frame_current_71ec4;
    *(unsigned long *)(void *)(frame + 0x70) = *(unsigned long *)(void *)(frame + 0x8c);
    frame = g_dispatch_frame_current_71ec4;
    *(unsigned long *)(void *)(frame + 0x8c) = (unsigned long)(frame + 0x70);
}

void eng1_native_code_target_001efe0(long x)
{
    unsigned char *packet;
    long delta;
    short xy[4];
    delta = (long)(((unsigned long)x - g_camera_x_70ca0 + 64) & 4095);
    if (delta < 1024 || delta > 3072) return;
    g_alternate_actor_pool->x = (long)((unsigned long)x << 16);
    g_alternate_actor_pool->y = 0x3000000;
    g_alternate_actor_pool->z = 0;
    eng1_32300(g_alternate_actor_pool);
    title_0c810(xy);
    packet = g_frame_global_73484;
    *(short *)(void *)(packet + 8) = xy[0] - 56;
    *(short *)(void *)(packet + 10) = 0;
    *(short *)(void *)(packet + 16) = 80;
    *(short *)(void *)(packet + 18) = 204;
    packet[12] = (unsigned char)(100 - (g_camera_x_70ca0 - x) / 8);
    packet[13] = 0;
    *(unsigned short *)(void *)(packet + 14) = g_frame_global_73480;
    *(unsigned long *)(void *)(packet + 4) = g_frame_global_70cf4;
    packet[7] = 100;
    *(unsigned long *)(void *)packet = *(unsigned long *)(void *)(g_dispatch_frame_current_71ec4 + 0x8c);
    *(unsigned long *)(void *)(g_dispatch_frame_current_71ec4 + 0x8c) = (unsigned long)packet;
    packet[7] = 100;
    g_frame_global_73484 = packet + 20;
}
