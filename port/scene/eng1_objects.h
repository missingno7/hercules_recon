#ifndef HERCULES_SCENE_ENG1_OBJECTS_H
#define HERCULES_SCENE_ENG1_OBJECTS_H
#include "eng1_view.h"

/* Read-only retained object assets and ordinary owner-list poses. The caller
 * hashes assets only after this append, and must retain the returned blob. */
SceneAssets *scene_eng1_object_assets(SceneAssets *,const SceneEng1View *);
SceneSnapshot *scene_eng1_object_tick(SceneSnapshot *,const SceneEng1View *);
#endif
