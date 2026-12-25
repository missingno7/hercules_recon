/* Private gameplay-oriented ENG1 audio source unit.
 * Function/data views are address-backed; this file makes no historical TU/layout claim. */
#include "../shared/engine_interface.h"
#include "../shared/engine_fx_record.h"
#include "../shared/resource_record.h"

extern ActorResource g_actor_resources[81];

typedef struct FxActorView FxActorView;
struct FxActorView {
    unsigned char unknown_000[0x0c];
    short spatial_x_00c;
    short unknown_00e;
    short spatial_y_010;
    short unknown_012;
    unsigned char unknown_014[0x0e];
    unsigned char category_022;
    unsigned char mode_023;
    unsigned char unknown_024[0x44];
    unsigned long guard_068;
    unsigned long linked_06c;
};

typedef struct FxRowView FxRowView;
struct FxRowView {
    unsigned long unknown_000;
    unsigned long unknown_004;
    unsigned short id_008;
    unsigned short zero_00a;
    unsigned short bank_00c;
    unsigned short sample_00e;
    long pan_left_010;
    long pan_right_014;
    long volume_left_018;
    long volume_right_01c;
    long target_left_020;
    long target_right_024;
    unsigned char unknown_028[8];
    FxActorView *owner_030;
    unsigned long flags_034;
    unsigned long scale_038;
    long active_03c;
};

typedef char fx_actor_view_is_112[(sizeof(FxActorView) == 0x70) ? 1 : -1];
typedef char fx_row_view_is_64[(sizeof(FxRowView) == 0x40) ? 1 : -1];
typedef char fx_ulong_is_4[(sizeof(unsigned long) == 4) ? 1 : -1];
typedef char fx_pointer_is_4[(sizeof(void *) == 4) ? 1 : -1];

#define g_fx_rows_view ((FxRowView *)(void *)g_engine_fx_records_cur)
extern void __cdecl title_0c6f0(void);
extern void __cdecl title_0c700(void);

extern short __cdecl dispatch_engine_2cb80(unsigned short bank, unsigned short sample,
                                            int zero_a, int frequency, int zero_b,
                                            short left, short right);

/* Native ENG1 zero-fill scratch cells, with minimum widths from reviewed loads/stores. */
long g_fx_x_721b8;
long g_level_fx_target_left_value;
long g_fx_target_right_state;
long g_cur_fx_y_2;
long g_fx_focus_721c8;
long g_fx_square_left_721cc;
long g_fx_square_right_now;
unsigned long g_fx_effect_index_6ee88;
unsigned long g_fx_bank_value_6ee90;
unsigned long g_fx_sample_value_6ee94;
unsigned long g_fx_row_value_6eea0;
unsigned long g_fx_row_value_6eea4;
unsigned short g_fx_bank_word_6eeac;
unsigned short g_fx_sample_word_6eeae;
long g_fx_smooth_left_6eeb0;
long g_fx_smooth_right_6eeb4;
long g_fx_volume_left_6eeb8;
long g_fx_volume_right_6eebc;
FxActorView *g_fx_owner_6eed0;
unsigned long g_fx_full_effect_id_6eed4;
unsigned long g_fx_volume_scale_6eed8;
long g_fx_channel_6eee0;
unsigned long g_setup_restore_latch_6ee8c;
unsigned long g_setup_previous_mute_6ee98;

#define FX_CLAMP_640(value) do { \
    if ((value) < -640) (value) = -640; \
    else if ((value) > 640) (value) = 640; \
} while (0)

#define FX_CLAMP_127(value) do { \
    if ((value) < 0) (value) = 0; \
    if ((value) > 127) (value) = 127; \
} while (0)

/* Carry the native captured owner, flags, and distinct intermediate/output cells. */
#define FX_UPDATE_SPATIAL_STATE() do { \
    g_fx_x_721b8 = (long)g_fx_owner_6eed0->spatial_x_00c - 160; \
    if (g_fx_x_721b8 > -20 && g_fx_x_721b8 < 20) { \
        g_level_fx_target_left_value = 0; \
        g_fx_target_right_state = 0; \
    } else { \
        if (g_fx_x_721b8 > -20) g_level_fx_target_left_value = g_fx_x_721b8 * 2 - 40; \
        else g_level_fx_target_left_value = -20 - g_fx_x_721b8; \
        if (g_fx_x_721b8 > 20) g_fx_target_right_state = g_fx_x_721b8 - 20; \
        else g_fx_target_right_state = (-20 - g_fx_x_721b8) * 2; \
    } \
    FX_CLAMP_640(g_level_fx_target_left_value); \
    FX_CLAMP_640(g_fx_target_right_state); \
    g_level_fx_target_left_value = 127 - g_level_fx_target_left_value / 5; \
    g_fx_target_right_state = 127 - g_fx_target_right_state / 5; \
    FX_CLAMP_127(g_level_fx_target_left_value); \
    FX_CLAMP_127(g_fx_target_right_state); \
    g_cur_fx_y_2 = (long)g_fx_owner_6eed0->spatial_y_010 * 2 - 320; \
    if ((g_fx_full_effect_id_6eed4 & 0x1000) != 0) g_cur_fx_y_2 <<= 1; \
    if ((g_fx_full_effect_id_6eed4 & 0x2000) != 0) g_cur_fx_y_2 >>= 1; \
    g_fx_focus_721c8 = 0x800 - g_cur_fx_y_2; \
    if (g_fx_focus_721c8 < 0) g_fx_focus_721c8 = 0; \
    if (g_fx_focus_721c8 > 0x800) g_fx_focus_721c8 = 0x800; \
    g_level_fx_target_left_value = (g_level_fx_target_left_value * g_fx_focus_721c8) >> 11; \
    g_fx_target_right_state = (g_fx_target_right_state * g_fx_focus_721c8) >> 11; \
    if ((g_fx_full_effect_id_6eed4 & 0x4000) != 0) { \
        g_fx_smooth_left_6eeb0 = g_level_fx_target_left_value; \
        g_fx_smooth_right_6eeb4 = g_fx_target_right_state; \
    } else { \
        g_fx_smooth_left_6eeb0 += (g_level_fx_target_left_value - g_fx_smooth_left_6eeb0) >> 1; \
        g_fx_smooth_right_6eeb4 += (g_fx_target_right_state - g_fx_smooth_right_6eeb4) >> 1; \
    } \
    if (g_engine_interface.context_004->unknown_000[4] != 0) { \
        g_fx_smooth_left_6eeb0 = 0; \
        g_fx_smooth_right_6eeb4 = 0; \
    } \
    g_fx_square_left_721cc = g_fx_volume_scale_6eed8 * g_fx_smooth_left_6eeb0; \
    g_fx_square_right_now = g_fx_volume_scale_6eed8 * g_fx_smooth_right_6eeb4; \
    g_fx_square_left_721cc *= g_fx_square_left_721cc; \
    g_fx_square_right_now *= g_fx_square_right_now; \
    g_fx_volume_left_6eeb8 = g_fx_square_left_721cc / 0x4000 * 129 / 128; \
    g_fx_volume_right_6eebc = g_fx_square_right_now / 0x4000 * 129 / 128; \
} while (0)

#define FX_SPECIAL_SOURCE_GUARD(source_value, done_label) do { \
    if (*(volatile unsigned short *)&g_actor_resources[(source_value)->category_022].residency_state == 3) goto done_label; \
    else goto done_label; \
} while (0)


#define FX_CALCULATE_PAN(source, effect_flags, left_state, right_state, scale_value, volume_left_state, volume_right_state, context_value) do { \
    g_fx_x_721b8 = (long)(source)->spatial_x_00c - 160; \
    if (g_fx_x_721b8 > -20 && g_fx_x_721b8 < 20) { \
        g_level_fx_target_left_value = 0; \
        g_fx_target_right_state = 0; \
    } else { \
        if (g_fx_x_721b8 > -20) g_level_fx_target_left_value = g_fx_x_721b8 * 2 - 40; \
        else g_level_fx_target_left_value = -20 - g_fx_x_721b8; \
        if (g_fx_x_721b8 > 20) g_fx_target_right_state = g_fx_x_721b8 - 20; \
        else g_fx_target_right_state = (-20 - g_fx_x_721b8) * 2; \
    } \
    FX_CLAMP_640(g_level_fx_target_left_value); \
    FX_CLAMP_640(g_fx_target_right_state); \
    g_level_fx_target_left_value = 127 - g_level_fx_target_left_value / 5; \
    g_fx_target_right_state = 127 - g_fx_target_right_state / 5; \
    FX_CLAMP_127(g_level_fx_target_left_value); \
    FX_CLAMP_127(g_fx_target_right_state); \
    g_cur_fx_y_2 = (long)(source)->spatial_y_010 * 2 - 320; \
    if ((effect_flags) & 0x1000) g_cur_fx_y_2 <<= 1; \
    if ((effect_flags) & 0x2000) g_cur_fx_y_2 >>= 1; \
    g_fx_focus_721c8 = 0x800 - g_cur_fx_y_2; \
    if (g_fx_focus_721c8 < 0) g_fx_focus_721c8 = 0; \
    if (g_fx_focus_721c8 > 0x800) g_fx_focus_721c8 = 0x800; \
    g_level_fx_target_left_value = (g_level_fx_target_left_value * g_fx_focus_721c8) >> 11; \
    g_fx_target_right_state = (g_fx_target_right_state * g_fx_focus_721c8) >> 11; \
    if ((effect_flags) & 0x4000) { \
        (left_state) = g_level_fx_target_left_value; \
        (right_state) = g_fx_target_right_state; \
    } else { \
        (left_state) += (g_level_fx_target_left_value - (left_state)) >> 1; \
        (right_state) += (g_fx_target_right_state - (right_state)) >> 1; \
    } \
    if ((context_value)->unknown_000[4] != 0) { \
        (left_state) = 0; \
        (right_state) = 0; \
    } \
    g_fx_square_left_721cc = (long)(scale_value) * (left_state); \
    g_fx_square_left_721cc *= g_fx_square_left_721cc; \
    g_fx_square_right_now = (long)(scale_value) * (right_state); \
    g_fx_square_right_now *= g_fx_square_right_now; \
    (volume_left_state) = g_fx_square_left_721cc / 0x4000 * 129 / 128; \
    (volume_right_state) = g_fx_square_right_now / 0x4000 * 129 / 128; \
} while (0)

/* The sole75e3 implementation is sound_od.c:LinkedSoundFxAt_75e3.
 * config/eng1/sources.json binds this legacy spelling to that provider. */
void __cdecl play_actor_sound(unsigned short effect_id,FxActorView *owner,FxActorView *source);

/* 0x6613: count matching effect IDs among the active 24-row prefix. */

/* Private ordinary-C hypothesis for the shared PC tick.  Address-based field
 * names and working ABI views below are not original source/TU claims. */
#include "../shared/engine_dispatch_externs.h"
#include "../shared/engine_interface.h"

typedef struct FxTickActorView FxTickActorView;
struct FxTickActorView {
    unsigned char unknown_000[0x0c];
    short spatial_x_00c;
    short unknown_00e;
    short spatial_y_010;
    unsigned char unknown_012[0x56];
    unsigned long guard_068;
    unsigned long linked_06c;
};

typedef struct FxTickRowView FxTickRowView;
struct FxTickRowView {
    unsigned long unknown_000;
    unsigned long unknown_004;
    unsigned short effect_id_008;
    short delay_word_00a;
    unsigned short unknown_00c;
    unsigned short unknown_00e;
    long pan_left_010;
    long pan_right_014;
    long volume_left_018;
    long volume_right_01c;
    unsigned long unknown_020[4];
    FxTickActorView *owner_030;
    unsigned long flags_034;
    unsigned long scale_038;
    long active_03c;
};

typedef char fx_tick_actor_view_is_112[(sizeof(FxTickActorView) == 0x70) ? 1 : -1];
typedef char fx_tick_row_view_is_64[(sizeof(FxTickRowView) == 0x40) ? 1 : -1];
typedef char fx_tick_ulong_is_4[(sizeof(unsigned long) == 4) ? 1 : -1];
typedef char fx_tick_pointer_is_4[(sizeof(void *) == 4) ? 1 : -1];

#define g_engine_fx_records_tick ((FxTickRowView *)(void *)g_engine_fx_records_cur)
extern void __cdecl dispatch_engine_2caf0(void);
extern void __cdecl dispatch_engine_2ca60(signed char *status);
extern void __cdecl dispatch_engine_2ca70(int channel, unsigned long *info);
extern void __cdecl dispatch_engine_2cbb0(short channel, short left, short right);
extern void __cdecl dispatch_engine_2cb00(short channel, short *left, short *right);
extern void __cdecl dispatch_engine_2cab0(short left, short right);
extern void __cdecl dispatch_engine_2caa0(void);

extern long g_fx_x_721b8;
extern long g_level_fx_target_left_value;
extern long g_fx_target_right_state;
extern long g_cur_fx_y_2;
extern long g_fx_focus_721c8;
extern long g_fx_square_left_721cc;
extern long g_fx_square_right_now;
extern unsigned long g_setup_restore_latch_6ee8c;
extern unsigned long g_setup_previous_mute_6ee98;


/* The native 0x83d3 startup entry has no state effects. */
