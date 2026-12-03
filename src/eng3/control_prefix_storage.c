/* Native ENG3 B174/B2B6 pass these independently addressed NUL prefixes
 * to the string-based engine-switch service. Both starts are loader-zero.
 * Own one terminator byte each; no gap, buffer capacity or native object end
 * is inferred. ENG1 runtime_storage.c is the shared control-string twin,
 * but its12-byte view does not establish an ENG3 allocation at3fab8. */
unsigned char g_eng3_transition_prefix[1];
unsigned char g_eng3_gameover_prefix[1];
