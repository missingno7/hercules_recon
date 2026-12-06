/* Optional one-way source scene notices. No declarations or dependencies are
 * visible to historical VC5 or ordinary builds. Call arguments are evaluated
 * once, only in enhanced builds. Receivers must copy before returning. */
#ifndef HERCULES_SCENE_NOTIFY_H
#define HERCULES_SCENE_NOTIFY_H
#if defined(HERCULES_SCENE_NOTIFICATIONS) && (!defined(_MSC_VER) || _MSC_VER > 1100)
typedef struct HercSceneSpriteNotice {
    const void *actor;
    const unsigned char *stream;
    unsigned long flags;
    unsigned int count, path, entering; /* path1 selected emitter, path2 floor */
} HercSceneSpriteNotice;
typedef struct HercSceneGroupNotice {
    const void *parent, *span;
    unsigned long flags;
    int count, id, accumulation, phase; /* 1 begin,2 child,0 end */
} HercSceneGroupNotice;
typedef void (__cdecl *HercSceneSpriteSink)(const HercSceneSpriteNotice *);
typedef void (__cdecl *HercSceneGroupSink)(const HercSceneGroupNotice *);
#ifdef __cplusplus
extern "C" {
#endif
void __cdecl herc_scene_sprite_notice(const HercSceneSpriteNotice *);
void __cdecl herc_scene_group_notice(const HercSceneGroupNotice *);
#ifdef __cplusplus
}
#endif
static __inline void herc_scene_sprite_scope(const void *actor,const unsigned char *stream,
    unsigned int count,unsigned long flags,unsigned int path,unsigned int entering)
{
    HercSceneSpriteNotice n;n.actor=actor;n.stream=stream;n.count=count;
    n.flags=flags;n.path=path;n.entering=entering;herc_scene_sprite_notice(&n);
}
static __inline void herc_scene_group_scope(const void *parent,const void *span,
    unsigned long flags,int count,int id,int accumulation,int phase)
{
    HercSceneGroupNotice n;n.parent=parent;n.span=span;n.flags=flags;
    n.count=count;n.id=id;n.accumulation=accumulation;n.phase=phase;herc_scene_group_notice(&n);
}
#define HERC_SCENE_SPRITE(p,s,n,f,path,enter) herc_scene_sprite_scope(p,s,n,f,path,enter);
#define HERC_SCENE_GROUP(p,s,f,n,id,acc,phase) herc_scene_group_scope(p,s,f,n,id,acc,phase);
#else
#define HERC_SCENE_SPRITE(p,s,n,f,path,enter)
#define HERC_SCENE_GROUP(p,s,f,n,id,acc,phase)
#endif
#endif
