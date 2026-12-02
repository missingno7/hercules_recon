#ifndef HERCULES_PORT_ORACLE_PROBE_H
#define HERCULES_PORT_ORACLE_PROBE_H

#include <stdbool.h>
#include <stdint.h>

enum OraclePhase { oracle_title, oracle_eng1_setup, oracle_eng1_live };

bool probe_oracle_open(const char *tape_path, const char *capture_path);
bool probe_oracle_present(const unsigned char *pixels, const unsigned char *palette,
                         enum OraclePhase phase, uint32_t tick, uint32_t dispatch);
bool probe_oracle_finish(void);

#endif
