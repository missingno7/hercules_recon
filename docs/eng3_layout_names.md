# Names of the storage and functions that ENG3 shares

2026-12-25. ENG3, ENG1 and TITLE compile the same source units, and one cell or function had several names in them.
Each has one name now. No instruction, constant, type or extent changed.

LINK orders zero storage by owner and by a hash of the identifier. Under the owner ruling of 2026-10-09 a name may be
chosen so that this order gives the original addresses. Such a name says nothing about the name the developers used,
and its suffix (`_now`, `_var`, `_cur`, a number) has no meaning. The search was made in a diagnostic link of ENG3; that
link is no acceptance. The former names keep the address of most cells.

## Chosen for the storage order (85)

| former name | name |
|---|---|
| `g_actor_vector_primary` | `g_actor_vector_primary_now_now` |
| `g_actor_vector_secondary` | `g_game_actor_vector_secondary_word` |
| `g_e3g_4052c` | `g_e3g_value` |
| `g_eng3_405fc` | `g_engine_eng3_word` |
| `g_eng3_40610` | `g_game_eng3_cur` |
| `g_eng3_40628` | `g_engine_eng3` |
| `g_eng3_40629` | `g_engine_eng3_value` |
| `g_eng3_4062a` | `g_cur_eng3_now` |
| `g_eng3_4062c` | `g_level_eng3_state` |
| `g_eng3_40648` | `g_game_eng3_value` |
| `g_eng3_40b92` | `g_engine_eng3_var` |
| `g_eng3_40bc6` | `g_engine_engine_eng3_word` |
| `g_eng3_40cc0` | `g_engine_engine_eng3_value_now` |
| `g_eng3_40dc4` | `g_eng3_word_40dc4` |
| `g_eng3_40de0` | `g_eng3_word_40de0` |
| `g_eng3_40e40` | `g_game_actor_vector_secondary_word` |
| `g_eng3_40ee4` | `g_level_cur_eng3_value` |
| `g_eng3_40f00` | `g_eng3_table_40f00` |
| `g_eng3_40f40` | `g_engine_game_eng3_value_value` |
| `g_eng3_40fa0` | `g_actor_vector_primary_now_now` |
| `g_eng3_41044` | `g_cur_eng3_now_0` |
| `g_eng3_41048` | `g_engine_level_eng3_state_cur` |
| `g_eng3_41100` | `g_eng3_global_41100` |
| `g_eng3_411c0` | `g_eng3_cells_411c0` |
| `g_eng3_412a4` | `g_engine_eng3_cur` |
| `g_eng3_412a6` | `g_eng3_var` |
| `g_eng3_412c0` | `g_eng3_value` |
| `g_eng3_41380` | `g_eng3_word` |
| `g_eng3_413a0` | `g_level_eng3_var` |
| `g_eng3_41c64` | `g_cur_eng3_var` |
| `g_eng3_41c68` | `g_level3_41c68` |
| `g_eng3_41c6c` | `g_eng3_word_41c6c` |
| `g_eng3_41c72` | `g_cur_eng3_state` |
| `g_eng3_41c74` | `g_cur_eng3_cur` |
| `g_eng3_41cb0` | `g_cur_eng3` |
| `g_eng3_41cb8` | `g_eng3_value_41cb8` |
| `g_eng3_41cfc` | `g_engine_eng3_cell` |
| `g_eng3_41cfe` | `g_engine_eng3_state` |
| `g_eng3_41d20` | `g_eng3_unknown_41d20` |
| `g_eng3_41d4c` | `g_level_eng3_word` |
| `g_eng3_41d50` | `g_the_eng3_cell` |
| `g_eng3_4254c` | `g_level_eng3_data` |
| `g_eng3_431d0` | `g_level_eng3_value` |
| `g_eng3_431dc` | `g_level_eng3_now` |
| `g_eng3_adjust_y_40642` | `g_adjust_y_word` |
| `g_eng3_camera_flags_4063a` | `g_engine_camera_flags_value` |
| `g_eng3_camera_z_405e8` | `g_engine_camera_z_0` |
| `g_eng3_cells_40540` | `g_cells_0` |
| `g_eng3_cells_40584` | `g_cur_cells_var` |
| `g_eng3_center_x_4061c` | `g_center_x_now` |
| `g_eng3_center_y_40620` | `g_game_center_y_value` |
| `g_eng3_colour_40630` | `g_colour_now` |
| `g_eng3_hud_40110` | `g_hud_state` |
| `g_eng3_iterations_x_40635` | `iterations_x_state` |
| `g_eng3_iterations_y_40636` | `g_the_iterations_y_cur` |
| `g_eng3_map_40790` | `g_map_cur` |
| `g_eng3_mode_41cb4` | `g_mode` |
| `g_eng3_mode_handlers_41c80` | `g_mode_handlers_var` |
| `g_eng3_offset_x_405f8` | `g_eng3_k_405f8` |
| `g_eng3_offset_z_40600` | `g_eng3_index_40600` |
| `g_eng3_offsets_40c40` | `g_offsets_var` |
| `g_eng3_prims_405c4` | `g_prims_word` |
| `g_eng3_prior_x_40604` | `g_eng3_index_40604` |
| `g_eng3_prior_y_40608` | `g_eng3_index_40608` |
| `g_eng3_ranges_4078c` | `g_level_game_ranges_word_now` |
| `g_eng3_spread_4063b` | `g_spread_now` |
| `g_eng3_spread_4063c` | `g_engine_spread_value` |
| `g_eng3_step_tolerance_431e0` | `g_step_tolerance_word` |
| `g_eng3_track_40794` | `g_engine_track_now` |
| `g_eng3_trail_41d60` | `g_trail_value` |
| `g_eng3_unknown_40580` | `g_eng3_object_40580` |
| `g_eng3_view_angle_40614` | `g_view_angle_cur` |
| `g_eng3_view_column_405ec` | `g_level_view_column_state` |
| `g_eng3_vsync_gate_41444` | `g_game_vsync_gate_word` |
| `g_eng3_water_level_410e0` | `g_game_water_level` |
| `g_engine_fx_records` | `g_engine_fx_records_cur` |
| `g_frame_global_73480` | `g_frame_global_state` |
| `g_frame_owner_list_73490` | `g_frame_owner_list_state` |
| `g_frame_upload_coordinates_734a0` | `g_game_frame_upload_coordinates_var` |
| `g_fx_square_right_721d0` | `g_fx_square_right_now` |
| `g_fx_target_left_721bc` | `g_level_fx_target_left_value` |
| `g_fx_target_right_721c0` | `g_fx_target_right_state` |
| `g_fx_y_721c4` | `g_cur_fx_y_2` |
| `g_header_pointer_70d38` | `g_engine_header_pointer_cell` |
| `g_special_frame_index` | `g_special_frame_index_value` |

## Cells that take the name another engine already used (14)

| former name | name |
|---|---|
| `g_26110` | `g_actor_resources` |
| `g_29590` | `g_frame_decode_scratch_6e660` |
| `g_control_forwarded_value` | `g_engine_paths` |
| `g_eng3_35168` | `g_dispatch_setting_4d858` |
| `g_eng3_3fa44` | `g_frame_word_6ee84` |
| `g_eng3_3fb34` | `g_resource_transition_ticks_6efb0` |
| `g_eng3_41cbc` | `g_eng1_setup_dword_72114` |
| `g_eng3_camera_x_405e0` | `g_camera_x_70ca0` |
| `g_eng3_cell_slot_order_39ad0` | `g_actor_group_sequence_5e138` |
| `g_eng3_color_43168` | `g_73488` |
| `g_eng3_files_38528` | `eng1_descriptor_rows_5a690` |
| `g_eng3_frame_4144c` | `g_dispatch_frame_base_71ec8` |
| `g_frame_callbacks_4d6f8` | `g_220d0` |
| `g_frame_global_73488` | `g_73488` |

## Functions (15)

| former name | name |
|---|---|
| `dispatch_local_05660` | `title_046b0` |
| `dispatch_local_056c0` | `title_04710` |
| `dispatch_local_05780` | `title_047d0` |
| `dispatch_local_058b0` | `title_04870` |
| `eng1_03f60` | `title_03050` |
| `eng1_04010` | `title_03100` |
| `eng1_04330` | `title_03420` |
| `eng1_04650` | `title_03740` |
| `eng1_048b0` | `title_039b0` |
| `eng1_04c10` | `title_03d10` |
| `eng3_078f0` | `eng1_02500` |
| `eng3_1abb0` | `title_05fb0` |
| `eng3_25620` | `dispatch_local_33620` |
| `eng3_9da0` | `title_03da0` |
| `title_047a0` | `release_actor_token` |
