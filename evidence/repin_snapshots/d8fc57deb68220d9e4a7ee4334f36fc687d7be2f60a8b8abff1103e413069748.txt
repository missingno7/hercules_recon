/* ENG3 background colour: three byte variables, as ENG1 70cf0/70cf1/70cf2. Native BYTE stores at
   40628/40629/4062a (0x1af10); 0xaaa0 reads red through a masked DWORD load, green and blue as bytes. */
unsigned char g_eng3_40628;
unsigned char g_eng3_40629;
unsigned char g_eng3_4062a;

/* Per-level clear colour, same native DWORD/BYTE access pattern. */
unsigned long g_eng3_431d0;

/* Native packed-colour cache, reset to -1 by1a560 and compared/written by0aaa0. */
long g_eng3_colour_40630;

/* Native BYTE writer, renderer DWORD reader masks255; independent existing dC BYTE at40635 bounds ambient to one byte. Wide machine read is not object extent. Caller byte-view adaptation remains diagnostic-only; canonical caller migration separately reviewed. */
unsigned char g_eng3_ambient_40634;

/* Native signed WORD load and16-bit sentinel comparison/subtraction; initializer stores7fff. Exactly two bytes before independent40640 cell, loader-zero. */
short g_eng3_4063e;

/* Native BYTE stores from camera bounds and zero reset; movsx BYTE reader adds to independent spread4063b. Exactly one signed byte, loader-zero; no inferred padding/capacity. */
signed char g_eng3_spread_4063c;

/* Native DWORD start-position store of z shifted7, camera follow readers/writers reload full DWORD; existing PC long declaration. Four loader-zero bytes between independent camera_y405e4 and view_column405ec. */
long g_eng3_camera_z_405e8;

/* Native WORD store-40 during1c720 and signed WORD reload for camera follow. Two-byte scalar between independent40640/40644 WORDs, existing PC short declaration, loader-zero. */
short g_eng3_adjust_y_40642;

/* Native BYTE stores1/2, sign-extended BYTE iteration-loop reader; one byte between independent40635/40637 byte fields. Loader-zero; no wider cell or capacity. */
signed char g_eng3_iterations_y_40636;

/* Native BYTE store1 and sign-extended BYTE camera-loop reader. One byte immediately before independent layer40638. Loader-zero, original byte width and integer loop behavior retained. */
signed char g_eng3_iterations_z_40637;

/* Native22093 DWORD store-138, with DWORD readers at71c8 and16c57. Exactly four signed loader-zero bytes before independently owned leaf-buffer pointer40584. Existing PC long view, no new pointee/capacity. */
long g_eng3_unknown_40580;

/* Native camera transform reads signed DWORD then arithmetic-shifts10. Four loader-zero bytes before independently owned offset_y405fc and after view_depth405f4. Existing PC long view; no speculative vector or capacity. */
long g_eng3_offset_x_405f8;

/* Native camera transform reads signed DWORD then arithmetic-shifts10. Four loader-zero bytes between independent offset_y405fc and prior_x40604 cells. Existing PC long view, no guessed aggregate/capacity. */
long g_eng3_offset_z_40600;

/* Native camera transform stores full DWORD current angle, then future frames reload/sign-extract low12 for angle delta. Existing PC signed long declaration, exactly four loader-zero bytes; original wrap arithmetic unchanged. */
long g_eng3_angle_3fc78;

/* Native222c0 DWORD copy of camera_x before follow update. Existing signed long declaration; exactly four loader-zero bytes before independent prior_y40608. */
long g_eng3_prior_x_40604;

/* Native222c0 DWORD copy of camera_y before follow update. Existing signed long declaration; four loader-zero bytes, independent of prior_x40604 and following4060c cell. */
long g_eng3_prior_y_40608;

/* Native signed WORD camera-Z adjustment load used in signed follow arithmetic. Existing short declaration, two loader-zero bytes; adjacent40642 is separate Y WORD and following cells independently addressed. */
short g_eng3_adjust_z_40644;

/* Native222c0 stores camera_x arithmetic-shifted7 as DWORD. Existing signed long view, exactly four loader-zero bytes before independently addressed view_row405f0. */
long g_eng3_view_column_405ec;

/* Native222c0 stores camera_z arithmetic-shifted7 as DWORD. Existing signed long view, exactly four loader-zero bytes before independently addressed offset_x405f8. Actual probe reaches depth before row due native-build scheduling. */
long g_eng3_view_depth_405f4;

/* Native222c0 stores camera_y arithmetic-shifted7 as DWORD. Existing signed long view, exactly four loader-zero bytes between independent column405ec and depth405f4. Actual probe reaches row after depth. */
long g_eng3_view_row_405f0;
