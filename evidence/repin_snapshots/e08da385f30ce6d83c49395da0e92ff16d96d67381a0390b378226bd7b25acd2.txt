#include "hydra_effect_data.h"
#include "data_layouts.h"
#include <string.h>
#include "../shared/engine_dispatch_externs.h"

/* Address-backed views used by the reviewed bootstrap/setup callers.  These
 * names describe observed cells and table bases only; they do not claim the
 * original global names, declarations, or full table extents. */
extern u16 g_configuration_word_713b4;
extern u16 g_configuration_word_71432;
extern u16 g_configuration_word_713ba;
extern void *g_frame_owner_72860;
extern void *g_middle_actor_pool;
extern void *g_alternate_actor_pool;
extern void *g_frame_owner_70c80;
extern void *g_frame_owner_7348c;
extern void *g_frame_owner_72870;
extern void *g_frame_owner_734e8;
extern u32 g_frame_global_70c54;
extern u16 g_frame_word_6ee84;
extern short g_selected_width_70d12;
extern s8 g_active_row_70d01;
extern u32 g_frame_global_70d24;
extern u32 g_frame_global_70ce8;
extern u32 g_frame_global_70cec;
extern u32 g_frame_global_70cf4;
extern u32 g_frame_global_73484;
extern u32 g_frame_global_734f4;
extern u8 g_frame_global_734f0;
extern u8 g_frame_global_734f1;
extern u8 g_frame_global_734f2;
extern u8 g_frame_global_73498;
extern u8 g_frame_config_5df08[];

/* Recovered providers share these PC addresses; names remain diagnostic. */
extern void __cdecl frame_configuration_280f0(void);
extern void *__cdecl title_0c450(void **, u32, u32);
extern void __cdecl title_0c880(void);
extern void __cdecl title_04760(void);
extern void __cdecl eng1_context_defaults(void);
extern EngineNoArgCallback __cdecl title_0c6e0(EngineNoArgCallback);
extern int __cdecl title_0c2d0(void);
extern void __cdecl title_0c300(void);
extern void __cdecl title_0c330(void *);
extern void __cdecl title_0c340(u32);
extern void __cdecl title_0c670(const void *, u32, u32, u32);
extern void __cdecl title_0c520(void *, void *);
extern void __cdecl dispatch_engine_2c980(void *, u32, u32, u32, u32);
extern void __cdecl title_0ca20(void *);
extern void __cdecl title_0ca10(void *);
extern void __cdecl dispatch_local_02f30(void);
extern void __cdecl dispatch_local_03270(void *, void *);
extern void __cdecl dispatch_local_15090(void);
extern void __cdecl eng1_color_profile_5dc0(u32);
extern void __cdecl dispatch_local_25620(void);
extern void __cdecl dispatch_local_058b0(void);
extern void __cdecl dispatch_local_2f840(void);
extern void __cdecl dispatch_local_2fb70(void);
extern void __cdecl dispatch_local_2da90(void);
extern void __cdecl dispatch_local_262a0(void);
extern void __cdecl title_041d0(void);
extern void __cdecl resource_rebuild_blob(void);
extern void __cdecl resource_rebuild_group_rows(void);
extern int __cdecl title_0c690(void *, unsigned long);

void __cdecl dispatch_local_1f0f0(void)
{
    int level;
    unsigned long bytes;

    frame_configuration_280f0();

    bytes = 0x134UL * (unsigned long)g_configuration_word_713b4;
    title_0c450(&g_frame_owner_72860, bytes, 16UL);

    bytes = 0xecUL * (unsigned long)g_configuration_word_71432 + 0x134UL;
    title_0c450(&g_middle_actor_pool, bytes, 16UL);

    bytes = 0x94UL * (unsigned long)g_configuration_word_713ba + 0x134UL;
    title_0c450(&g_alternate_actor_pool, bytes, 16UL);

    title_0c880();
    title_0c450((void **)&g_dispatch_frame_base_71ec8,
                          0x2910UL, 16UL);

    level = (int)(s8)g_engine_interface.context_004->unknown_000[0];
    bytes = 80UL * (unsigned long)*(u16 *)(g_frame_config_5df08 +
                                           level * 28 + 6);
    title_0c450(&g_frame_owner_70c80, bytes, 16UL);

    title_0c450(&g_frame_owner_7348c, 0x4000UL, 0UL);
    title_0c450(&g_frame_owner_72870, 0x8000UL, 0UL);
    title_0c450(&g_frame_owner_734e8, 0x300UL, 0UL);

    memset(g_frame_owner_72870, 0, 0x8000UL);
    memset(g_frame_owner_734e8, 0, 0x300UL);

    title_04760();
    eng1_context_defaults();
}

void __cdecl dispatch_local_1f220(void)
{
    g_dispatch_callback_flag_71ec0 = 0;
    title_0c6e0((EngineNoArgCallback)0);
    dispatch_engine_2cc40((EngineNoArgCallback)0);

    if (g_engine_interface.context_004->mode_09c == 1) {
        title_0c2d0();
        if (g_engine_interface.context_004->load_failed != 0)
            g_engine_interface.context_004->load_failed(0);
    } else if (g_engine_interface.context_004->mode_09c != 0) {
        title_0c300();
    }

    title_0c6d0(0);
    dispatch_engine_2cc30(0);

    if (g_frame_owner_72860 != 0)
        title_0c330(g_frame_owner_72860);
    if (g_middle_actor_pool != 0)
        title_0c330(g_middle_actor_pool);
    if (g_alternate_actor_pool != 0)
        title_0c330(g_alternate_actor_pool);
    if (g_frame_owner_70c80 != 0)
        title_0c330(g_frame_owner_70c80);
    if (g_dispatch_frame_base_71ec8 != 0)
        title_0c330(g_dispatch_frame_base_71ec8);

    title_0c340(0);

    memcpy((u8 *)g_engine_interface.context_004 + 0x6c,
           (u8 *)g_engine_interface.context_004 + 0x7c, 16);
    ((u8 *)g_engine_interface.context_004)[0x0e] =
        ((u8 *)g_engine_interface.context_004)[0x0f];
}

void __cdecl dispatch_local_1f320(void)
{
    u32 link_flag;

    g_frame_global_70c54 = 0;
    *(u16 *)((u8 *)g_engine_interface.context_004 + 0x60) = 0;
    *(u16 *)((u8 *)g_engine_interface.context_004 + 0x5e) = 0;
    *(u16 *)((u8 *)g_engine_interface.context_004 + 0x5c) = 0;
    *(u16 *)((u8 *)g_engine_interface.context_004 + 0x66) = 0;
    *(u16 *)((u8 *)g_engine_interface.context_004 + 0x64) = 0;
    *(u16 *)((u8 *)g_engine_interface.context_004 + 0x62) = 0;
    g_dispatch_key_7286c = 0;
    g_frame_word_6ee84 = 0;
    g_engine_interface.context_004->unknown_000[3] = 0;
    g_engine_interface.context_004->tick_038 = 0;
    g_active_row_70d01 = -1;
    g_dispatch_frame_current_71ec4 = g_dispatch_frame_base_71ec8;
    title_0c670(&g_eng1_hydra_static_data_588a8.fields.clear_rect, 0, 0, 0);

    g_frame_global_70d24 = *(u32 *)(g_frame_config_5df08 +
        (int)(s8)g_engine_interface.context_004->unknown_000[0] * 28 + 12);
    g_frame_global_734f4 = (u32)g_frame_owner_72860;
    resource_rebuild_blob();

    g_frame_global_70ce8 = 0xa0;
    g_frame_global_70cec = (short)g_selected_width_70d12 * 64 - 0xa0;
    dispatch_local_02f30();

    dispatch_local_03270(
        eng1_descriptor_rows_5a690[(int)(s8)g_engine_interface.context_004->unknown_000[0]].pointer_010,
        *(void **)((u8 *)eng1_descriptor_rows_5a690[(int)(s8)g_engine_interface.context_004->unknown_000[0]].pointer_00c +
                   (int)(s8)g_engine_interface.context_004->unknown_000[1] * 24 + 8));
    dispatch_local_15090();
    dispatch_local_1f870(0);
    resource_rebuild_group_rows();

    g_engine_interface.context_004->unknown_128 |= 4;
    g_frame_global_734f0 = g_frame_config_5df08[((int)(s8)g_engine_interface.context_004->unknown_000[0]) * 28];
    g_frame_global_734f1 = g_frame_config_5df08[((int)(s8)g_engine_interface.context_004->unknown_000[0]) * 28 + 1];
    g_frame_global_734f2 = g_frame_config_5df08[((int)(s8)g_engine_interface.context_004->unknown_000[0]) * 28 + 2];
    g_frame_global_70cf4 = -1;
    eng1_color_profile_5dc0(0);
    dispatch_local_25620();

    title_0c690(g_dispatch_frame_base_71ec8 + 0x88, 0x500UL);
    title_0c690(g_dispatch_frame_base_71ec8 + 0x1510, 0x500UL);

    if (g_dispatch_frame_current_71ec4 == g_dispatch_frame_base_71ec8)
        g_frame_global_73484 = (u32)g_frame_owner_70c80 +
            *(u16 *)(g_frame_config_5df08 + ((int)(s8)g_engine_interface.context_004->unknown_000[0]) * 28 + 6) * 40;
    else
        g_frame_global_73484 = (u32)g_frame_owner_70c80;

    title_0c520(g_dispatch_frame_base_71ec8, g_dispatch_frame_base_71ec8 + 0x1488);

    link_flag = g_frame_config_5df08[((int)(s8)g_engine_interface.context_004->unknown_000[0]) * 28 + 4] & 1;
    g_dispatch_frame_base_71ec8[0x149e] = (u8)link_flag;
    g_dispatch_frame_base_71ec8[0x16] = (u8)link_flag;
    g_dispatch_frame_base_71ec8[0x149f] = 0;
    g_dispatch_frame_base_71ec8[0x17] = 0;
    g_dispatch_frame_base_71ec8[0x14a0] = g_frame_config_5df08[((int)(s8)g_engine_interface.context_004->unknown_000[0]) * 28 + 4] & 2;
    g_dispatch_frame_base_71ec8[0x18] = g_dispatch_frame_base_71ec8[0x14a0];

    dispatch_engine_2c980(g_dispatch_frame_base_71ec8 + 0x70, 0, link_flag, 0x9c, 0);
    dispatch_engine_2c980(g_dispatch_frame_base_71ec8 + 0x14f8, 0, link_flag, 0x9c, 0);
    dispatch_engine_2c980(g_dispatch_frame_base_71ec8 + 0x7c, 0, link_flag, 0x9e, 0);
    dispatch_engine_2c980(g_dispatch_frame_base_71ec8 + 0x1504, 0, link_flag, 0x9e, 0);

    g_frame_global_73498 = 1;
    dispatch_local_058b0();

    title_0c5b0(g_dispatch_frame_current_71ec4);
    title_0c5b0(g_dispatch_frame_current_71ec4);
    dispatch_local_2f840();
    dispatch_local_2fb70();
    dispatch_local_2da90();
    dispatch_local_262a0();
    title_041d0();
    title_0ca20(g_dispatch_frame_current_71ec4);
    title_0ca10(g_dispatch_frame_current_71ec4 + 0x5c);

    if (g_dispatch_frame_current_71ec4 == g_dispatch_frame_base_71ec8)
        g_dispatch_frame_current_71ec4 = g_dispatch_frame_base_71ec8 + 0x1488;
    else
        g_dispatch_frame_current_71ec4 = g_dispatch_frame_base_71ec8;
}
