#include <stdio.h>

/* PC .data virtual-zero cells; original TU/declarations are unproved. */
FILE *g_archive_stream;
unsigned long g_archive_directory_count;
int g_public_file_count;
/* PC file-backed initialized cell at RVA 0x365a4. */
int g_archive_last_stream_handle = -1;
