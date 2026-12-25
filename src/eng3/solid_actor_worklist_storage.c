/* ENG3 native DWORD view of the loader-zero interval40d20..40dc4.
 * Slot0 is the signed count; following DWORDs hold32-bit Actor pointers.
 * The independent scalar40dc4 terminates this view. This is not a claim
 * about original C declaration identity or a checked append capacity. */
long g_actor_worklist_714c0[(0x40dc4 - 0x40d20) / 4];
