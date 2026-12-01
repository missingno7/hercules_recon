#include "../shared/resource_context.h"
#include <stddef.h>

/* Address-only callback declarations. Per-slot calling contracts are supplied
 * by the existing EngineInterface consumer views; no callback is invoked here. */
extern void __cdecl empty_host_callback(void);
extern void __cdecl host_zero_callback(void);
extern void __cdecl host_file_async(void);
extern void __cdecl host_cancel_load(void);
extern void __cdecl host_music_apply_1000(void);
extern void __cdecl host_file_progress(void);
extern void __cdecl host_frame_close_state(void);
extern void __cdecl compact_all_wrapper(void);
extern void __cdecl compact_pool(void);
extern void __cdecl host_01d30(void);
extern void __cdecl host_free(void);
extern void __cdecl bulk_free(void);
extern void __cdecl resource_file_length(void);
extern void __cdecl host_01bd0(void);
extern void __cdecl save_arena(void);
extern void __cdecl initialize_pool(void);
extern void __cdecl host_service_10690(void);
extern void __cdecl host_resource_reset_10760(void);
extern void __cdecl host_01d00(void);
extern void __cdecl host_service_4040(void);
extern void __cdecl host_file_sync(void);
extern void __cdecl host_016b0(void);
extern void __cdecl host_music_load_1110(void);
extern void __cdecl host_sfx_load_1330(void);
extern void __cdecl host_allocate(void);
extern void __cdecl reverse_dword_copy(void);
extern void __cdecl host_file_open_only(void);
extern void __cdecl host_041a0(void);
extern void __cdecl host_01d80(void);
extern void __cdecl host_music_signal_1090(void);
extern void __cdecl host_04260(void);
extern void __cdecl host_04280(void);
extern void __cdecl host_sector_read(void);
extern void __cdecl shrink_relocate(void);
extern void __cdecl reinitialize_pool0(void);
extern void __cdecl coalesce_pool(void);
extern void __cdecl host_01ee0(void);
extern void __cdecl host_01dd0(void);
extern void __cdecl host_01e90(void);
extern void __cdecl host_01b90(void);
extern void __cdecl host_01b40(void);
extern void __cdecl host_sector_seek(void);
extern void __cdecl host_music_set_bases_10b0(void);
extern void __cdecl host_pair_frame_initialize(void);
extern void __cdecl host_callback_42e0(void);
extern void __cdecl host_01a00(void);
extern void __cdecl host_017d0(void);
extern void __cdecl host_018f0(void);
extern void __cdecl host_015d0(void);
extern void __cdecl host_04240(void);
extern void __cdecl host_01610(void);
extern void __cdecl host_01f50(void);
extern void __cdecl host_return_one(void);
extern void __cdecl host_callback_ac50(void);
extern void __cdecl host_0a150(void);
extern void __cdecl host_callback_a140(void);
extern void __cdecl host_0a190(void);
extern void __cdecl host_frame_notify_zero(void);
extern void __cdecl frame_chain_write(void);
extern void __cdecl host_0be10(void);
extern void __cdecl host_0ac60(void);
extern void __cdecl host_0ac40(void);
extern void __cdecl host_set_callback_zero(void);
extern void __cdecl host_0bcd0(void);
extern void __cdecl host_0b6b0(void);
extern void __cdecl host_0b6f0(void);
extern void __cdecl host_0b430(void);
extern void __cdecl host_0b840(void);
extern void __cdecl host_0b4b0(void);
extern void __cdecl host_0b740(void);
extern void __cdecl host_0b920(void);
extern void __cdecl host_0b320(void);
extern void __cdecl host_0b880(void);
extern void __cdecl host_0b8f0(void);
extern void __cdecl host_0b8c0(void);
extern void __cdecl host_0b2f0(void);
extern void __cdecl host_0b4a0(void);
extern void __cdecl host_0b810(void);
extern void __cdecl host_0b720(void);
extern void __cdecl host_0b610(void);
extern void __cdecl host_0b520(void);
extern void __cdecl host_0b5c0(void);
extern void __cdecl host_0b570(void);
extern void __cdecl host_0b660(void);
extern void __cdecl host_0b310(void);
extern void __cdecl host_0b870(void);
extern void __cdecl host_0a3a0(void);
extern void __cdecl host_0a3f0(void);
extern void __cdecl host_register_input_packet_bd30(void);
extern void __cdecl host_0a3c0(void);
extern void __cdecl host_0a710(void);
extern void __cdecl host_0a640(void);
extern void __cdecl host_0a8f0(void);
extern void __cdecl identity_value(void);
extern void __cdecl host_0bd60(void);
extern void __cdecl host_poll_input_alias_bd50(void);
extern void __cdecl host_0bd70(void);
extern void __cdecl cleanup_native_4b50(void);
extern void __cdecl archive_fatal(void);
extern void __cdecl host_sound_bank_initialize_f3d0(void);
extern void __cdecl cleanup_native_f710(void);
extern void __cdecl host_set_config_apply_guard_5750(void);
extern void __cdecl host_normal_exit_104d0(void);
extern void __cdecl host_070c0(void);
extern void __cdecl host_04b10(void);
extern void __cdecl host_05760(void);
extern void __cdecl host_packed_code_04bc0(void);
extern void __cdecl host_input_set_last_state_7f10(void);
extern void __cdecl host_05450(void);
extern void __cdecl host_06440(void);
extern void __cdecl host_warm_delivery_bcf0(void);
extern void __cdecl host_05740(void);
extern void __cdecl virtual_file_close(void);
extern void __cdecl host_setup_slots_reset_a1a0(void);
extern void __cdecl virtual_file_seek(void);
extern void __cdecl virtual_file_open(void);
extern void __cdecl virtual_file_read(void);
extern void __cdecl host_frame_header_copy(void);
extern void __cdecl host_enable_clear_callbacks(void);
extern void __cdecl host_0b9e0(void);
extern void __cdecl host_0bb00(void);
extern void __cdecl host_0bc30(void);
extern void __cdecl host_packet_fields_0a5f0(void);
extern void __cdecl host_mode_packet_adapter(void);
extern void __cdecl host_packet_fields_0a610(void);
extern void __cdecl host_0a4c0(void);
extern void __cdecl host_0b970(void);
extern void __cdecl host_0b990(void);
extern void __cdecl host_packet_command_0a560(void);
extern void __cdecl host_packet_command_0a570(void);
extern void __cdecl host_packet_command_0a580(void);
extern void __cdecl host_packet_command_0a590(void);
extern void __cdecl host_packet_command_0a5a0(void);
extern void __cdecl host_packet_command_0a5b0(void);
extern void __cdecl host_packet_command_0a5c0(void);
extern void __cdecl host_packet_command_0a5d0(void);
extern void __cdecl host_0b9a0(void);
extern void __cdecl host_0a480(void);
extern void __cdecl host_packet_command_0a5e0(void);
extern void __cdecl host_0a3e0(void);
extern void __cdecl host_0b9b0(void);
extern void __cdecl host_0c0f0(void);
extern void __cdecl host_0c0e0(void);
extern void __cdecl host_0c100(void);
extern void __cdecl host_0c250(void);
extern void __cdecl host_0c280(void);
extern void __cdecl host_0c2b0(void);
extern void __cdecl host_0c200(void);
extern void __cdecl host_0c2d0(void);
extern void __cdecl host_0c220(void);
extern void __cdecl host_0c1c0(void);
extern void __cdecl host_sfx_program_attributes_be60(void);
extern void __cdecl host_sfx_tone_attributes_bec0(void);
extern void __cdecl host_0c140(void);
extern void __cdecl host_0bf20(void);
extern void __cdecl host_0c160(void);
extern void __cdecl return_false(void);
extern void __cdecl host_0bfe0(void);
extern void __cdecl host_music_bank_register_c040(void);
extern void __cdecl host_music_bank_preload_c090(void);
extern void __cdecl return_true(void);
extern void __cdecl host_disable_callback_gate(void);
extern void __cdecl host_0b9c0(void);
extern void __cdecl host_sequence_next(void);
extern void __cdecl host_set_callback_one(void);

extern ResourceCallbackContext g_resource_context_storage;
extern unsigned char g_host_source_arena[0x300000];
extern unsigned char g_host_source_auxiliary[1024];
extern short g_host_cosine_table[4096];

typedef struct HostSourceInterface {
    unsigned long signature;
    ResourceCallbackContext * context;
    unsigned char * arena;
    unsigned long arena_bytes;
    unsigned char * auxiliary;
    short * cosine;
    void (__cdecl *callback_018)(void);
    void (__cdecl *callback_01c)(void);
    void (__cdecl *callback_020)(void);
    void (__cdecl *callback_024)(void);
    void (__cdecl *callback_028)(void);
    void (__cdecl *callback_02c)(void);
    void (__cdecl *callback_030)(void);
    void (__cdecl *callback_034)(void);
    void (__cdecl *callback_038)(void);
    void (__cdecl *callback_03c)(void);
    void (__cdecl *callback_040)(void);
    void (__cdecl *callback_044)(void);
    void (__cdecl *callback_048)(void);
    void (__cdecl *callback_04c)(void);
    void (__cdecl *callback_050)(void);
    void (__cdecl *callback_054)(void);
    void (__cdecl *callback_058)(void);
    void (__cdecl *callback_05c)(void);
    void (__cdecl *callback_060)(void);
    void (__cdecl *callback_064)(void);
    void (__cdecl *callback_068)(void);
    void (__cdecl *callback_06c)(void);
    void (__cdecl *callback_070)(void);
    void (__cdecl *callback_074)(void);
    void (__cdecl *callback_078)(void);
    void (__cdecl *callback_07c)(void);
    void (__cdecl *callback_080)(void);
    void (__cdecl *callback_084)(void);
    void (__cdecl *callback_088)(void);
    void (__cdecl *callback_08c)(void);
    void (__cdecl *callback_090)(void);
    void (__cdecl *callback_094)(void);
    void (__cdecl *callback_098)(void);
    void (__cdecl *callback_09c)(void);
    void (__cdecl *callback_0a0)(void);
    void (__cdecl *callback_0a4)(void);
    void (__cdecl *callback_0a8)(void);
    void (__cdecl *callback_0ac)(void);
    void (__cdecl *callback_0b0)(void);
    void (__cdecl *callback_0b4)(void);
    void (__cdecl *callback_0b8)(void);
    void (__cdecl *callback_0bc)(void);
    void (__cdecl *callback_0c0)(void);
    void (__cdecl *callback_0c4)(void);
    void (__cdecl *callback_0c8)(void);
    void (__cdecl *callback_0cc)(void);
    void (__cdecl *callback_0d0)(void);
    void (__cdecl *callback_0d4)(void);
    void (__cdecl *callback_0d8)(void);
    void (__cdecl *callback_0dc)(void);
    void (__cdecl *callback_0e0)(void);
    void (__cdecl *callback_0e4)(void);
    void (__cdecl *callback_0e8)(void);
    void (__cdecl *callback_0ec)(void);
    void (__cdecl *callback_0f0)(void);
    void (__cdecl *callback_0f4)(void);
    void (__cdecl *callback_0f8)(void);
    void (__cdecl *callback_0fc)(void);
    void (__cdecl *callback_100)(void);
    void (__cdecl *callback_104)(void);
    void (__cdecl *callback_108)(void);
    void (__cdecl *callback_10c)(void);
    void (__cdecl *callback_110)(void);
    void (__cdecl *callback_114)(void);
    void (__cdecl *callback_118)(void);
    void (__cdecl *callback_11c)(void);
    void (__cdecl *callback_120)(void);
    void (__cdecl *callback_124)(void);
    void (__cdecl *callback_128)(void);
    void (__cdecl *callback_12c)(void);
    void (__cdecl *callback_130)(void);
    void (__cdecl *callback_134)(void);
    void (__cdecl *callback_138)(void);
    void (__cdecl *callback_13c)(void);
    void (__cdecl *callback_140)(void);
    void (__cdecl *callback_144)(void);
    void (__cdecl *callback_148)(void);
    void (__cdecl *callback_14c)(void);
    void (__cdecl *callback_150)(void);
    void (__cdecl *callback_154)(void);
    void (__cdecl *callback_158)(void);
    void (__cdecl *callback_15c)(void);
    void (__cdecl *callback_160)(void);
    void (__cdecl *callback_164)(void);
    void (__cdecl *callback_168)(void);
    void (__cdecl *callback_16c)(void);
    void (__cdecl *callback_170)(void);
    void (__cdecl *callback_174)(void);
    void (__cdecl *callback_178)(void);
    void (__cdecl *callback_17c)(void);
    void (__cdecl *callback_180)(void);
    void (__cdecl *callback_184)(void);
    void (__cdecl *callback_188)(void);
    void (__cdecl *callback_18c)(void);
    void (__cdecl *callback_190)(void);
    void (__cdecl *callback_194)(void);
    void (__cdecl *callback_198)(void);
    void (__cdecl *callback_19c)(void);
    void (__cdecl *callback_1a0)(void);
    void (__cdecl *callback_1a4)(void);
    void (__cdecl *callback_1a8)(void);
    void (__cdecl *callback_1ac)(void);
    void (__cdecl *callback_1b0)(void);
    void (__cdecl *callback_1b4)(void);
    void (__cdecl *callback_1b8)(void);
    void (__cdecl *callback_1bc)(void);
    void (__cdecl *callback_1c0)(void);
    void (__cdecl *callback_1c4)(void);
    void (__cdecl *callback_1c8)(void);
    void (__cdecl *callback_1cc)(void);
    void (__cdecl *callback_1d0)(void);
    void (__cdecl *callback_1d4)(void);
    void (__cdecl *callback_1d8)(void);
    void (__cdecl *callback_1dc)(void);
    void (__cdecl *callback_1e0)(void);
    void (__cdecl *callback_1e4)(void);
    void (__cdecl *callback_1e8)(void);
    void (__cdecl *callback_1ec)(void);
    void (__cdecl *callback_1f0)(void);
    void (__cdecl *callback_1f4)(void);
    void (__cdecl *callback_1f8)(void);
    void (__cdecl *callback_1fc)(void);
    void (__cdecl *callback_200)(void);
    void (__cdecl *callback_204)(void);
    void (__cdecl *callback_208)(void);
    void (__cdecl *callback_20c)(void);
    void (__cdecl *callback_210)(void);
    void (__cdecl *callback_214)(void);
    void (__cdecl *callback_218)(void);
    void (__cdecl *callback_21c)(void);
    void (__cdecl *callback_220)(void);
    void (__cdecl *callback_224)(void);
    void (__cdecl *callback_228)(void);
    void (__cdecl *callback_22c)(void);
    void (__cdecl *callback_230)(void);
    void (__cdecl *callback_234)(void);
    void (__cdecl *callback_238)(void);
    void (__cdecl *callback_23c)(void);
    void (__cdecl *callback_240)(void);
    void (__cdecl *callback_244)(void);
    void (__cdecl *callback_248)(void);
    void (__cdecl *callback_24c)(void);
    void (__cdecl *callback_250)(void);
    void (__cdecl *callback_254)(void);
    void (__cdecl *callback_258)(void);
    void (__cdecl *callback_25c)(void);
    void (__cdecl *callback_260)(void);
    void (__cdecl *callback_264)(void);
    void (__cdecl *callback_268)(void);
    void (__cdecl *callback_26c)(void);
    void (__cdecl *callback_270)(void);
    void (__cdecl *callback_274)(void);
    void (__cdecl *callback_278)(void);
    void (__cdecl *callback_27c)(void);
    void (__cdecl *callback_280)(void);
    void (__cdecl *callback_284)(void);
    void (__cdecl *callback_288)(void);
    void (__cdecl *callback_28c)(void);
    void (__cdecl *callback_290)(void);
    void (__cdecl *callback_294)(void);
    void (__cdecl *callback_298)(void);
    void (__cdecl *callback_29c)(void);
    void (__cdecl *callback_2a0)(void);
    void (__cdecl *callback_2a4)(void);
    void (__cdecl *callback_2a8)(void);
    void (__cdecl *callback_2ac)(void);
    void (__cdecl *callback_2b0)(void);
    void (__cdecl *callback_2b4)(void);
    void (__cdecl *callback_2b8)(void);
    void (__cdecl *callback_2bc)(void);
    void (__cdecl *callback_2c0)(void);
    void (__cdecl *callback_2c4)(void);
    void (__cdecl *callback_2c8)(void);
    void (__cdecl *callback_2cc)(void);
    void (__cdecl *callback_2d0)(void);
    void (__cdecl *callback_2d4)(void);
    void (__cdecl *callback_2d8)(void);
    void (__cdecl *callback_2dc)(void);
    void (__cdecl *callback_2e0)(void);
    void (__cdecl *callback_2e4)(void);
    void (__cdecl *callback_2e8)(void);
    void (__cdecl *callback_2ec)(void);
    void (__cdecl *callback_2f0)(void);
    void (__cdecl *callback_2f4)(void);
    void (__cdecl *callback_2f8)(void);
    void (__cdecl *callback_2fc)(void);
    void (__cdecl *callback_300)(void);
    void (__cdecl *callback_304)(void);
    void (__cdecl *callback_308)(void);
    void (__cdecl *callback_30c)(void);
    void (__cdecl *callback_310)(void);
    void (__cdecl *callback_314)(void);
    void (__cdecl *callback_318)(void);
    void (__cdecl *callback_31c)(void);
    void (__cdecl *callback_320)(void);
    void (__cdecl *callback_324)(void);
    void (__cdecl *callback_328)(void);
    void (__cdecl *callback_32c)(void);
    void (__cdecl *callback_330)(void);
    void (__cdecl *callback_334)(void);
    void (__cdecl *callback_338)(void);
    void (__cdecl *callback_33c)(void);
    void (__cdecl *callback_340)(void);
    void (__cdecl *callback_344)(void);
    void (__cdecl *callback_348)(void);
    void (__cdecl *callback_34c)(void);
    void (__cdecl *callback_350)(void);
    void (__cdecl *callback_354)(void);
    void (__cdecl *callback_358)(void);
    void (__cdecl *callback_35c)(void);
    void (__cdecl *callback_360)(void);
    void (__cdecl *callback_364)(void);
    void (__cdecl *callback_368)(void);
    void (__cdecl *callback_36c)(void);
    void (__cdecl *callback_370)(void);
    void (__cdecl *callback_374)(void);
    void (__cdecl *callback_378)(void);
    void (__cdecl *callback_37c)(void);
    void (__cdecl *callback_380)(void);
    void (__cdecl *callback_384)(void);
    void (__cdecl *callback_388)(void);
    void (__cdecl *callback_38c)(void);
    void (__cdecl *callback_390)(void);
    void (__cdecl *callback_394)(void);
    void (__cdecl *callback_398)(void);
    void (__cdecl *callback_39c)(void);
    void (__cdecl *callback_3a0)(void);
    void (__cdecl *callback_3a4)(void);
    void (__cdecl *callback_3a8)(void);
    void (__cdecl *callback_3ac)(void);
    void (__cdecl *callback_3b0)(void);
    void (__cdecl *callback_3b4)(void);
    void (__cdecl *callback_3b8)(void);
    void (__cdecl *callback_3bc)(void);
    void (__cdecl *callback_3c0)(void);
    void (__cdecl *callback_3c4)(void);
    void (__cdecl *callback_3c8)(void);
    void (__cdecl *callback_3cc)(void);
    void (__cdecl *callback_3d0)(void);
    void (__cdecl *callback_3d4)(void);
    void (__cdecl *callback_3d8)(void);
    void (__cdecl *callback_3dc)(void);
    void (__cdecl *callback_3e0)(void);
    void (__cdecl *callback_3e4)(void);
} HostSourceInterface;
typedef char host_source_interface_size[(sizeof(HostSourceInterface)==1000)?1:-1];
typedef char host_source_callback_offsets[(offsetof(HostSourceInterface,callback_018)==0x18 && offsetof(HostSourceInterface,callback_3e4)==0x3e4)?1:-1];

HostSourceInterface g_host_engine_interface = {
    0x5ac00cacUL,
    &g_resource_context_storage,
    g_host_source_arena,
    0x300000UL,
    g_host_source_auxiliary,
    g_host_cosine_table,
    empty_host_callback, /* +0x018, native RVA 0xbe30 */
    host_zero_callback, /* +0x01c, native RVA 0xa340 */
    host_file_async, /* +0x020, native RVA 0x3d90 */
    host_cancel_load, /* +0x024, native RVA 0x3ea0 */
    host_music_apply_1000, /* +0x028, native RVA 0x1000 */
    host_file_progress, /* +0x02c, native RVA 0x3f00 */
    host_frame_close_state, /* +0x030, native RVA 0x3d30 */
    compact_all_wrapper, /* +0x034, native RVA 0x4890 */
    compact_pool, /* +0x038, native RVA 0x48a0 */
    host_01d30, /* +0x03c, native RVA 0x1d30 */
    host_free, /* +0x040, native RVA 0x4750 */
    bulk_free, /* +0x044, native RVA 0x47c0 */
    resource_file_length, /* +0x048, native RVA 0x40d0 */
    host_01bd0, /* +0x04c, native RVA 0x1bd0 */
    save_arena, /* +0x050, native RVA 0x4450 */
    initialize_pool, /* +0x054, native RVA 0x4510 */
    host_service_10690, /* +0x058, native RVA 0x10690 */
    host_resource_reset_10760, /* +0x05c, native RVA 0x10760 */
    host_01d00, /* +0x060, native RVA 0x1d00 */
    host_service_4040, /* +0x064, native RVA 0x4040 */
    host_file_sync, /* +0x068, native RVA 0x3b50 */
    host_016b0, /* +0x06c, native RVA 0x16b0 */
    host_music_load_1110, /* +0x070, native RVA 0x1110 */
    host_sfx_load_1330, /* +0x074, native RVA 0x1330 */
    host_allocate, /* +0x078, native RVA 0x4570 */
    reverse_dword_copy, /* +0x07c, native RVA 0x43a0 */
    host_file_open_only, /* +0x080, native RVA 0x3c50 */
    host_041a0, /* +0x084, native RVA 0x41a0 */
    empty_host_callback, /* +0x088, native RVA 0xbe30 */
    host_01d80, /* +0x08c, native RVA 0x1d80 */
    host_music_signal_1090, /* +0x090, native RVA 0x1090 */
    host_04260, /* +0x094, native RVA 0x4260 */
    host_04280, /* +0x098, native RVA 0x4280 */
    host_sector_read, /* +0x09c, native RVA 0x3d00 */
    shrink_relocate, /* +0x0a0, native RVA 0x4690 */
    reinitialize_pool0, /* +0x0a4, native RVA 0x4470 */
    coalesce_pool, /* +0x0a8, native RVA 0x4830 */
    host_01ee0, /* +0x0ac, native RVA 0x1ee0 */
    host_01dd0, /* +0x0b0, native RVA 0x1dd0 */
    host_01e90, /* +0x0b4, native RVA 0x1e90 */
    host_01b90, /* +0x0b8, native RVA 0x1b90 */
    host_01b40, /* +0x0bc, native RVA 0x1b40 */
    host_sector_seek, /* +0x0c0, native RVA 0x3ce0 */
    host_music_set_bases_10b0, /* +0x0c4, native RVA 0x10b0 */
    host_pair_frame_initialize, /* +0x0c8, native RVA 0x4300 */
    host_callback_42e0, /* +0x0cc, native RVA 0x42e0 */
    host_01a00, /* +0x0d0, native RVA 0x1a00 */
    host_017d0, /* +0x0d4, native RVA 0x17d0 */
    host_018f0, /* +0x0d8, native RVA 0x18f0 */
    host_015d0, /* +0x0dc, native RVA 0x15d0 */
    host_04240, /* +0x0e0, native RVA 0x4240 */
    host_01610, /* +0x0e4, native RVA 0x1610 */
    host_music_signal_1090, /* +0x0e8, native RVA 0x1090 */
    empty_host_callback, /* +0x0ec, native RVA 0xbe30 */
    host_01f50, /* +0x0f0, native RVA 0x1f50 */
    empty_host_callback, /* +0x0f4, native RVA 0xbe30 */
    host_return_one, /* +0x0f8, native RVA 0xbd40 */
    host_return_one, /* +0x0fc, native RVA 0xbd40 */
    host_return_one, /* +0x100, native RVA 0xbd40 */
    host_zero_callback, /* +0x104, native RVA 0xa340 */
    host_callback_ac50, /* +0x108, native RVA 0xac50 */
    host_0a150, /* +0x10c, native RVA 0xa150 */
    host_zero_callback, /* +0x110, native RVA 0xa340 */
    host_zero_callback, /* +0x114, native RVA 0xa340 */
    host_zero_callback, /* +0x118, native RVA 0xa340 */
    host_zero_callback, /* +0x11c, native RVA 0xa340 */
    host_zero_callback, /* +0x120, native RVA 0xa340 */
    host_zero_callback, /* +0x124, native RVA 0xa340 */
    host_zero_callback, /* +0x128, native RVA 0xa340 */
    host_zero_callback, /* +0x12c, native RVA 0xa340 */
    host_zero_callback, /* +0x130, native RVA 0xa340 */
    host_zero_callback, /* +0x134, native RVA 0xa340 */
    host_callback_a140, /* +0x138, native RVA 0xa140 */
    host_0a190, /* +0x13c, native RVA 0xa190 */
    host_frame_notify_zero, /* +0x140, native RVA 0xac00 */
    frame_chain_write, /* +0x144, native RVA 0xac20 */
    host_zero_callback, /* +0x148, native RVA 0xa340 */
    host_0be10, /* +0x14c, native RVA 0xbe10 */
    empty_host_callback, /* +0x150, native RVA 0xbe30 */
    empty_host_callback, /* +0x154, native RVA 0xbe30 */
    host_zero_callback, /* +0x158, native RVA 0xa340 */
    empty_host_callback, /* +0x15c, native RVA 0xbe30 */
    host_zero_callback, /* +0x160, native RVA 0xa340 */
    host_0ac60, /* +0x164, native RVA 0xac60 */
    host_0ac40, /* +0x168, native RVA 0xac40 */
    host_zero_callback, /* +0x16c, native RVA 0xa340 */
    host_set_callback_zero, /* +0x170, native RVA 0xbda0 */
    host_return_one, /* +0x174, native RVA 0xbd40 */
    empty_host_callback, /* +0x178, native RVA 0xbe30 */
    host_zero_callback, /* +0x17c, native RVA 0xa340 */
    empty_host_callback, /* +0x180, native RVA 0xbe30 */
    host_0bcd0, /* +0x184, native RVA 0xbcd0 */
    empty_host_callback, /* +0x188, native RVA 0xbe30 */
    host_return_one, /* +0x18c, native RVA 0xbd40 */
    host_0b6b0, /* +0x190, native RVA 0xb6b0 */
    host_0b6f0, /* +0x194, native RVA 0xb6f0 */
    host_0b430, /* +0x198, native RVA 0xb430 */
    host_0b840, /* +0x19c, native RVA 0xb840 */
    host_0b4b0, /* +0x1a0, native RVA 0xb4b0 */
    host_0b740, /* +0x1a4, native RVA 0xb740 */
    host_0b920, /* +0x1a8, native RVA 0xb920 */
    host_0b320, /* +0x1ac, native RVA 0xb320 */
    host_0b880, /* +0x1b0, native RVA 0xb880 */
    host_0b8f0, /* +0x1b4, native RVA 0xb8f0 */
    host_0b8c0, /* +0x1b8, native RVA 0xb8c0 */
    host_0b2f0, /* +0x1bc, native RVA 0xb2f0 */
    host_0b4a0, /* +0x1c0, native RVA 0xb4a0 */
    host_0b810, /* +0x1c4, native RVA 0xb810 */
    host_0b720, /* +0x1c8, native RVA 0xb720 */
    host_0b610, /* +0x1cc, native RVA 0xb610 */
    host_0b520, /* +0x1d0, native RVA 0xb520 */
    host_0b5c0, /* +0x1d4, native RVA 0xb5c0 */
    host_0b570, /* +0x1d8, native RVA 0xb570 */
    host_0b660, /* +0x1dc, native RVA 0xb660 */
    host_0b310, /* +0x1e0, native RVA 0xb310 */
    host_0b870, /* +0x1e4, native RVA 0xb870 */
    host_0a3a0, /* +0x1e8, native RVA 0xa3a0 */
    host_zero_callback, /* +0x1ec, native RVA 0xa340 */
    host_zero_callback, /* +0x1f0, native RVA 0xa340 */
    host_0a3f0, /* +0x1f4, native RVA 0xa3f0 */
    empty_host_callback, /* +0x1f8, native RVA 0xbe30 */
    host_register_input_packet_bd30, /* +0x1fc, native RVA 0xbd30 */
    host_0a3c0, /* +0x200, native RVA 0xa3c0 */
    host_0a710, /* +0x204, native RVA 0xa710 */
    host_0a640, /* +0x208, native RVA 0xa640 */
    host_0a8f0, /* +0x20c, native RVA 0xa8f0 */
    identity_value, /* +0x210, native RVA 0xbce0 */
    empty_host_callback, /* +0x214, native RVA 0xbe30 */
    host_0bd60, /* +0x218, native RVA 0xbd60 */
    host_poll_input_alias_bd50, /* +0x21c, native RVA 0xbd50 */
    host_0bd70, /* +0x220, native RVA 0xbd70 */
    cleanup_native_4b50, /* +0x224, native RVA 0x4b50 */
    archive_fatal, /* +0x228, native RVA 0x10460 */
    host_sound_bank_initialize_f3d0, /* +0x22c, native RVA 0xf3d0 */
    cleanup_native_f710, /* +0x230, native RVA 0xf710 */
    host_set_config_apply_guard_5750, /* +0x234, native RVA 0x5750 */
    host_normal_exit_104d0, /* +0x238, native RVA 0x104d0 */
    host_070c0, /* +0x23c, native RVA 0x70c0 */
    host_04b10, /* +0x240, native RVA 0x4b10 */
    host_05760, /* +0x244, native RVA 0x5760 */
    host_packed_code_04bc0, /* +0x248, native RVA 0x4bc0 */
    host_input_set_last_state_7f10, /* +0x24c, native RVA 0x7f10 */
    host_05450, /* +0x250, native RVA 0x5450 */
    host_06440, /* +0x254, native RVA 0x6440 */
    host_warm_delivery_bcf0, /* +0x258, native RVA 0xbcf0 */
    host_05740, /* +0x25c, native RVA 0x5740 */
    virtual_file_close, /* +0x260, native RVA 0xa350 */
    host_zero_callback, /* +0x264, native RVA 0xa340 */
    host_setup_slots_reset_a1a0, /* +0x268, native RVA 0xa1a0 */
    virtual_file_seek, /* +0x26c, native RVA 0xa280 */
    virtual_file_open, /* +0x270, native RVA 0xa210 */
    virtual_file_read, /* +0x274, native RVA 0xa2f0 */
    host_zero_callback, /* +0x278, native RVA 0xa340 */
    host_zero_callback, /* +0x27c, native RVA 0xa340 */
    host_frame_header_copy, /* +0x280, native RVA 0xa4a0 */
    host_enable_clear_callbacks, /* +0x284, native RVA 0xbdf0 */
    host_zero_callback, /* +0x288, native RVA 0xa340 */
    host_0b9e0, /* +0x28c, native RVA 0xb9e0 */
    host_0bb00, /* +0x290, native RVA 0xbb00 */
    host_0bc30, /* +0x294, native RVA 0xbc30 */
    host_zero_callback, /* +0x298, native RVA 0xa340 */
    host_zero_callback, /* +0x29c, native RVA 0xa340 */
    empty_host_callback, /* +0x2a0, native RVA 0xbe30 */
    host_packet_fields_0a5f0, /* +0x2a4, native RVA 0xa5f0 */
    empty_host_callback, /* +0x2a8, native RVA 0xbe30 */
    host_mode_packet_adapter, /* +0x2ac, native RVA 0xa540 */
    host_packet_fields_0a610, /* +0x2b0, native RVA 0xa610 */
    host_0a4c0, /* +0x2b4, native RVA 0xa4c0 */
    host_0b970, /* +0x2b8, native RVA 0xb970 */
    host_0b990, /* +0x2bc, native RVA 0xb990 */
    host_zero_callback, /* +0x2c0, native RVA 0xa340 */
    host_packet_command_0a560, /* +0x2c4, native RVA 0xa560 */
    host_packet_command_0a570, /* +0x2c8, native RVA 0xa570 */
    host_packet_command_0a580, /* +0x2cc, native RVA 0xa580 */
    host_packet_command_0a590, /* +0x2d0, native RVA 0xa590 */
    host_packet_command_0a5a0, /* +0x2d4, native RVA 0xa5a0 */
    host_packet_command_0a5b0, /* +0x2d8, native RVA 0xa5b0 */
    host_packet_command_0a5c0, /* +0x2dc, native RVA 0xa5c0 */
    host_packet_command_0a5d0, /* +0x2e0, native RVA 0xa5d0 */
    host_0b9a0, /* +0x2e4, native RVA 0xb9a0 */
    host_0a480, /* +0x2e8, native RVA 0xa480 */
    host_zero_callback, /* +0x2ec, native RVA 0xa340 */
    host_packet_command_0a5e0, /* +0x2f0, native RVA 0xa5e0 */
    host_0a3e0, /* +0x2f4, native RVA 0xa3e0 */
    host_0b9b0, /* +0x2f8, native RVA 0xb9b0 */
    identity_value, /* +0x2fc, native RVA 0xbce0 */
    host_0c0f0, /* +0x300, native RVA 0xc0f0 */
    empty_host_callback, /* +0x304, native RVA 0xbe30 */
    host_zero_callback, /* +0x308, native RVA 0xa340 */
    empty_host_callback, /* +0x30c, native RVA 0xbe30 */
    host_0c0e0, /* +0x310, native RVA 0xc0e0 */
    host_zero_callback, /* +0x314, native RVA 0xa340 */
    host_zero_callback, /* +0x318, native RVA 0xa340 */
    empty_host_callback, /* +0x31c, native RVA 0xbe30 */
    empty_host_callback, /* +0x320, native RVA 0xbe30 */
    empty_host_callback, /* +0x324, native RVA 0xbe30 */
    host_0c100, /* +0x328, native RVA 0xc100 */
    empty_host_callback, /* +0x32c, native RVA 0xbe30 */
    empty_host_callback, /* +0x330, native RVA 0xbe30 */
    empty_host_callback, /* +0x334, native RVA 0xbe30 */
    host_0c250, /* +0x338, native RVA 0xc250 */
    empty_host_callback, /* +0x33c, native RVA 0xbe30 */
    host_0c280, /* +0x340, native RVA 0xc280 */
    empty_host_callback, /* +0x344, native RVA 0xbe30 */
    empty_host_callback, /* +0x348, native RVA 0xbe30 */
    empty_host_callback, /* +0x34c, native RVA 0xbe30 */
    empty_host_callback, /* +0x350, native RVA 0xbe30 */
    host_0c2b0, /* +0x354, native RVA 0xc2b0 */
    empty_host_callback, /* +0x358, native RVA 0xbe30 */
    host_0c200, /* +0x35c, native RVA 0xc200 */
    empty_host_callback, /* +0x360, native RVA 0xbe30 */
    host_0c2d0, /* +0x364, native RVA 0xc2d0 */
    host_0c220, /* +0x368, native RVA 0xc220 */
    empty_host_callback, /* +0x36c, native RVA 0xbe30 */
    empty_host_callback, /* +0x370, native RVA 0xbe30 */
    host_0c1c0, /* +0x374, native RVA 0xc1c0 */
    host_sfx_program_attributes_be60, /* +0x378, native RVA 0xbe60 */
    host_sfx_tone_attributes_bec0, /* +0x37c, native RVA 0xbec0 */
    host_zero_callback, /* +0x380, native RVA 0xa340 */
    host_0c140, /* +0x384, native RVA 0xc140 */
    host_0bf20, /* +0x388, native RVA 0xbf20 */
    empty_host_callback, /* +0x38c, native RVA 0xbe30 */
    host_0c160, /* +0x390, native RVA 0xc160 */
    empty_host_callback, /* +0x394, native RVA 0xbe30 */
    return_false, /* +0x398, native RVA 0xc2c0 */
    host_0bfe0, /* +0x39c, native RVA 0xbfe0 */
    host_music_bank_register_c040, /* +0x3a0, native RVA 0xc040 */
    host_music_bank_preload_c090, /* +0x3a4, native RVA 0xc090 */
    return_true, /* +0x3a8, native RVA 0xc240 */
    host_return_one, /* +0x3ac, native RVA 0xbd40 */
    empty_host_callback, /* +0x3b0, native RVA 0xbe30 */
    host_zero_callback, /* +0x3b4, native RVA 0xa340 */
    host_zero_callback, /* +0x3b8, native RVA 0xa340 */
    host_zero_callback, /* +0x3bc, native RVA 0xa340 */
    host_disable_callback_gate, /* +0x3c0, native RVA 0xbde0 */
    empty_host_callback, /* +0x3c4, native RVA 0xbe30 */
    empty_host_callback, /* +0x3c8, native RVA 0xbe30 */
    empty_host_callback, /* +0x3cc, native RVA 0xbe30 */
    empty_host_callback, /* +0x3d0, native RVA 0xbe30 */
    empty_host_callback, /* +0x3d4, native RVA 0xbe30 */
    host_zero_callback, /* +0x3d8, native RVA 0xa340 */
    host_0b9c0, /* +0x3dc, native RVA 0xb9c0 */
    host_sequence_next, /* +0x3e0, native RVA 0xac10 */
    host_set_callback_one, /* +0x3e4, native RVA 0xbdd0 */
};
