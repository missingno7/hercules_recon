/* Intentionally re-includable: the storage proof wrapper includes this first,
 * while each source activates the rename only at its setup-cell accesses. */
#if defined(ENG1_SETUP_HIT_RESULT_ALIAS_ACTIVE)
#define g_eng1_setup_dword_72008 g_hit_result_72008
#endif
