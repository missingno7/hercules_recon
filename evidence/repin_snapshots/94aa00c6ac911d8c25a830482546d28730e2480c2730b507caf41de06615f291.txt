/* Private ENG1 storage-provider candidate; no original source/TU identity claim.
 * Effect phase/speed and the frame clock are owned by cluster_storage.c
 * and cluster_aux_storage.c; consumers use those shared cells directly.
 * g_control_argument_prefix is only the observed 12-byte start prefix; total
 * capacity and host-reader bounds remain unknown. */
int g_context_sequence_phase;
int g_context_sequence_index;
unsigned short *g_context_sequence_words;

char *g_control_forwarded_value = "\\TITLE\\ENGINE\\TITLE";
unsigned char g_control_argument_prefix[12];

long g_busy;
long g_countdown;
