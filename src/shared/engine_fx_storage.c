/* Minimum observed FX storage; separate copy in each engine image. */
#include "engine_fx_record.h"

FxSoundRecordView g_engine_fx_records[24] = {0};

/* Native6da0 pending record at6eea0 uses the same64-byte FX layout.
 * Neighbour channel6eee0 bounds the physical interval; loader-zero.
 * Native writer/reader offsets extend through38; no adjacent storage owned. */
FxSoundRecordView g_fx_pending;
