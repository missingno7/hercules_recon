/* ENG1 cluster-startup reset cells. Native21050 writes each whole DWORD
 * through its own absolute address. These are three independent observed
 * four-byte cells; no intervening gap or aggregate capacity is claimed.
 * The fourth reset cell6fe4c remains owned by existing cluster_storage.c.
 * Loader-zero .data tail; no explicit initializer. Native source-unit
 * identity is not claimed. See evidence/F1_round10_02_medusa_reset.json. */
long g_cluster_unknown_6fe40;
long g_cluster_unknown_6fe44;
long g_cluster_unknown_6fe48;
