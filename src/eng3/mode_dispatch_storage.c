/* Data companion of handlers_16240.cpp. Native loader-zero root 0x41c80.
 * 0x178a0 writes exactly slots 0..10 before the first mode call. This is the
 * observed eleven-slot extent, not a bound for arbitrary corrupted selectors.
 * Keep it zero initialized; initialization order belongs to eng3_178a0.
 */
typedef void (__cdecl *Eng3ModeDispatch)(void);
typedef char eng3_mode_dispatch_pointer32[sizeof(Eng3ModeDispatch)==4?1:-1];
Eng3ModeDispatch g_eng3_mode_handlers_41c80[11];
