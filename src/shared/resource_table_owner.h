#ifndef HERCULES_RESOURCE_TABLE_OWNER_H
#define HERCULES_RESOURCE_TABLE_OWNER_H
#include "resource_record.h"

/* Native 3402 bounds the reset at81; 391e/398b/398f scan WORD+16 at
 * stride20 for exactly81 records; 259b1/259c2 snapshot the same states.
 * This is the operational table prefix, not an original COFF allocation
 * endpoint. The original 35a0 DWORD read at+16 must remain a DWORD read.
 * See evidence/own6_eng1_owners/ownership.json.
 */
enum { ENG1_RESOURCE_RECORD_COUNT = 81 };
extern ActorResource g_actor_resources[ENG1_RESOURCE_RECORD_COUNT];
#endif
