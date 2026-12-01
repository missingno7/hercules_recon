#ifndef HERCULES_PORT_STARTUP_PROBE_H
#define HERCULES_PORT_STARTUP_PROBE_H

#include <stdbool.h>
#include "../../src/shared/resource_context.h"

/* The observation is synchronous and owns its copied scalars. No pointers
 * or allocation addresses are included in n4's state projection. */
void probe_report_state(const ResourceCallbackContext *context,
                        const unsigned char pad[4], const char *boundary);
void probe_report_frame(const char *boundary);
void probe_report_input(unsigned long mask);
void probe_report_sync(const char *prefix, const char *suffix, unsigned long requested, int result);
unsigned long probe_script_input(void);
bool probe_menu_interactive(void);
int probe_renderer_fixture(void);

#endif
