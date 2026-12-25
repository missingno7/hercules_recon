/* The object views of the fixtures, and the functions of action_unit.c with them. */
#ifndef REGISTRY_ALLOCATION_VIEW_H
#define REGISTRY_ALLOCATION_VIEW_H
typedef union PendingActionGroup PendingActionGroup;

union PendingActionGroup {
    long count;
    void *entries[1];
};

typedef void *(__cdecl *HostAllocationCallback)(void **, unsigned int,
                                                 unsigned int);

extern unsigned short g_obj_action_group_count;
extern PendingActionGroup *g_sprite_action_groups[];
extern unsigned short g_object_pool_value_14;
extern HostAllocationCallback host_allocation_callback;

void *title_0c450(void **slot, unsigned int bytes,
                              unsigned int flags);

int initialize_pending_action_groups(void);
#endif
