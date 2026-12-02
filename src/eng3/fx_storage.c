/* ENG3 native loader-zero storage, grouped by the consuming subsystem.
 * Uninitialized C definitions; no file payload or linker placement claim. */
#include "fx_storage.h"
unsigned long g_fx_index;
unsigned long g_fx_restore;
unsigned long g_fx_bank;
unsigned long g_fx_sample;
unsigned long g_fx_muted;
FxRow g_fx_pending;
long g_fx_channel;
long g_fx_x;
long g_fx_l;
long g_fx_r;
long g_fx_y;
long g_fx_focus;
long g_fx_sql;
long g_fx_sqr;
FxRow g_fx_rows[24];
