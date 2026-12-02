/* Independent cells measured by the native level/input/frame consumers.
 * All DWORDs/pointers are loader-zero; the two WORD defaults are file-backed.
 * No larger aggregate, pointee capacity or original source identity is claimed. */
unsigned long g_frame_setup_gate_72868;
unsigned long g_frame_state_70c48, g_frame_state_70c4c;
unsigned long g_frame_upload_cursor_6ee78;
void *g_resource_leaf_buffer_70c58;
unsigned long g_resource_scan_cursor_6ee74;
unsigned long g_resource_transition_ticks_6efb0;
unsigned short g_frame_setup_word_4d802 = 0;
unsigned short g_frame_setup_word_4d806 = 0xf0;

/* ENG1 0x70c40: Native renderer initializes this cursor from70840 and advances by eight after writing two DWORDs through it. The pointee buffer extent is not inferred.
 * Exact 4-byte loader-zero cell; no adjacent capacity claimed. */
struct TitlePair8;
struct TitlePair8 *g_70c40;
