/* Engine-independent dispatch leaf. Only enhanced source probes link this TU.
 * A notice is borrowed for this call; the sink owns all retained copies. */
#include "../../src/shared/scene_notify.h"
static HercSceneSpriteSink sprite_sink;
static HercSceneGroupSink group_sink;
void __cdecl herc_scene_sprite_notice(const HercSceneSpriteNotice *n){if(sprite_sink)sprite_sink(n);}
void __cdecl herc_scene_group_notice(const HercSceneGroupNotice *n){if(group_sink)group_sink(n);}
__declspec(dllexport) unsigned int __cdecl hercules_scene_notify_bind_v1(
    unsigned int sprite_size,unsigned int group_size,HercSceneSpriteSink sprite,HercSceneGroupSink group)
{
    if(sprite_size!=sizeof(HercSceneSpriteNotice)||group_size!=sizeof(HercSceneGroupNotice))return 0;
    sprite_sink=sprite;group_sink=group;return 1;
}
