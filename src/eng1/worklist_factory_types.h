#ifndef ENG1_WORKLIST_FACTORY_TYPES_H
#define ENG1_WORKLIST_FACTORY_TYPES_H

#include "forest_actor_init.h"

typedef unsigned short ActorKind;
typedef struct ActorCore ActorCore;
typedef struct ActorMiddle ActorMiddle;
typedef struct ActorNormal ActorNormal;
typedef void (__cdecl *Eng1ActorActionCallback)(void *actor);

typedef char eng1_factory_pointer_is_32[(sizeof(void *) == 4) ? 1 : -1];
typedef char eng1_factory_long_is_32[(sizeof(unsigned long) == 4) ? 1 : -1];

ActorNormal *__cdecl place_normal_actor(Eng1ForestRecord20 *record,
                                    unsigned long group_index);
ActorMiddle *__cdecl place_middle_actor(Eng1ForestRecord20 *record,
                                    unsigned long group_index);
ActorCore *__cdecl place_alternate_actor(Eng1ForestRecord20 *record,
                                  unsigned long group_index);

#endif
