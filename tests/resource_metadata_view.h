/* The object views of the fixtures, and the functions of render_unit.cpp with them. */
#ifndef RESOURCE_METADATA_VIEW_H
#define RESOURCE_METADATA_VIEW_H
#include "../src/shared/resource_record.h"

extern ActorResource g_actor_resources[];
extern int title_04d80(unsigned long resource_id, int metadata_index);

void *resource_metadata_pointer(unsigned long resource_id, int metadata_index);
#endif
