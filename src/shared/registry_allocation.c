/* PC-derived registry allocation and generic host-interface forwarding. */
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

/* Duplicate retained for proof; canonical providers: src/eng1/engine_file_bridge.c, src/title/u0c1f0.c. */
void *title_0c450(void **slot, unsigned int bytes,
                              unsigned int flags)
{
    return host_allocation_callback(slot, bytes, flags);
}

int initialize_pending_action_groups(void)
{
    int index = 0;

    while (index < g_obj_action_group_count) {
        if (!title_0c450(
                (void **)&g_sprite_action_groups[index],
                (unsigned int)g_object_pool_value_14 << 2,
                0))
            return 0;

        g_sprite_action_groups[index]->count = -1;
        ++index;
    }

    return 1;
}
