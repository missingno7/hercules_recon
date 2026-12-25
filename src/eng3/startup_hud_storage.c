/* Native HUD target WORD, written and compared as signed16-bit by171a0/17320. */
short g_eng3_41c70;

/* Native171b6 sets ecx6,171bb edi41d20,171c5 rep stosd: exactly six DWORD writes24 bytes. Existing PC long-array declaration. Loader-zero accessed extent, no extra capacity/padding. */
long g_eng3_unknown_41d20[6];

/* Native171d4 WORD store7d and17210 WORD target reload/update; independent adjacent WORDs41c6c and41c70 bound two-byte scalar. Existing signed short PC declaration, loader-zero. */
short g_eng3_41c6e;

/* Native171db WORD reset and17210 WORD stores1/test; independent adjacent WORD41cfe. Existing PC signed short declaration, exactly two loader-zero bytes. */
short g_engine_eng3_cell;

/* Native171e1 WORD reset and17210 WORD stores0/1/test; next independent WORD41d00. Exactly two bytes, existing signed short declaration, loader-zero. */
short g_engine_eng3_state;

/* Native171e7 WORD reset; next independent WORD41c6e and preceding unrelated pointer41c68 bound two-byte scalar. Existing signed short PC declaration, loader-zero. */
short g_eng3_word_41c6c;

/* Native171ed WORD store64;17210 signed WORD comparisons, decrement, reloads and reset7f. Exactly two-byte signed countdown, existing PC short declaration, loader-zero. */
short g_eng3_41d00;

/* Native178a0 copies middle-pool pointer bits with a DWORD store; existing PC long declaration, exactly four loader-zero bytes. Independent mode-dispatch table begins41c80. No static pointee buffer/capacity introduced. */
long g_cur_eng3_cur;
