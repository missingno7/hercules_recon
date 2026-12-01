#ifndef HERCULES_TRACED_SLOTS_H
#define HERCULES_TRACED_SLOTS_H

#include "../../src/title/title_engine.h"

void probe_install_slot_trace(TitleEngineInterface *table);
void probe_begin_slot_trace(void);
void probe_report_slot_trace(void);

#endif
