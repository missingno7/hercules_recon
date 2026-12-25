#ifndef HERCULES_ENG1_CONFIGURATION_CONTROL_CELLS_H
#define HERCULES_ENG1_CONFIGURATION_CONTROL_CELLS_H

/* Independent physical scalar views, not one inferred contiguous object.
 * 280f0 scatters the selected ConfigurationRow72 fields into these cells.
 * The DWORDs carry x86 address bits; Callback12/Callback8 and the other
 * typed pointees remain consumer views. A pointer's stride does not bound
 * its table. See evidence/own6_eng1_owners/ownership.json.
 */
extern unsigned long g_title_object_normal_callbacks;
extern unsigned long g_middle_dispatch;
extern unsigned long g_config_fn_34;
extern unsigned long g_actor_pool_normal_kinds;
extern unsigned long g_actor_pool_middle_types;
extern unsigned long g_actor_spatial_types;
extern unsigned long g_pool_alternate_dispatch;
extern unsigned long g_object_alternate_kinds;
extern unsigned long g_object_config_value_30;
extern unsigned long g_actor_config_44;
extern unsigned long g_sprite_pool_value_38;
extern unsigned short g_pool_high_alt_cursor;
extern unsigned short g_low_normal_start;
extern unsigned short g_obj_action_group_count;
extern unsigned short g_title_alternate_low_start;
extern unsigned short g_object_pool_value_14;
extern unsigned short g_pool_middle_high_base;
extern unsigned short g_object_normal_split;
extern unsigned short g_middle_low_base;
extern unsigned short g_actor_high_middle_cursor;
extern unsigned short g_object_normal_capacity;
extern unsigned short g_title_object_alternate_high_start;
extern unsigned short g_title_actor_middle_low_cursor;
extern unsigned short g_pool_config_alternate_capacity;
extern unsigned short g_actor_normal_low_cursor;

typedef char eng1_configuration_word_is_two[sizeof(unsigned short) == 2 ? 1 : -1];
typedef char eng1_configuration_address_is_four[sizeof(unsigned long) == 4 ? 1 : -1];
#endif
