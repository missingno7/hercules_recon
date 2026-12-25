/* The object views of the fixtures, and the functions of action_unit.c with them. */
#ifndef ACTION_REGISTRY_VIEW_H
#define ACTION_REGISTRY_VIEW_H
typedef union PendingActionGroup PendingActionGroup;

union PendingActionGroup {
    long count;
    void *entries[1];
};

extern unsigned short g_obj_action_group_count;
extern PendingActionGroup *g_sprite_action_groups[];
extern int remove_actor_variant(void *actor);

PendingActionGroup *acquire_pending_action_group(void);

void release_pending_action(PendingActionGroup *group);
#endif
