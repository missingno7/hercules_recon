/* HERCULES.EXE original object 0x4450..0x4a30: memory pool
 * One unit from host_pool_repaired.c, host_arena_reset.c, host_pool_shrink.c, host_pool_lifecycle_repaired.c,
 * host_pool_counts.c and the storage files of its cells. The order of functions, initialized data and zero storage is
 * the original's; names are working names. */
typedef unsigned long U32;
typedef unsigned char U8;

#define POOL_FREE   0x80000000UL
#define POOL_PINNED 0x40000000UL
#define POOL_SIZE   0x3fffffffUL

typedef union PoolWord PoolWord;
union PoolWord {
    U32 descriptor;
    void **owner_slot;
};

typedef struct HostPoolState HostPoolState;
struct HostPoolState {
    PoolWord *starts[4];
    PoolWord *ends[4];
    U8 *saved_arena;
    U32 saved_bytes;
    PoolWord *bulk_first_header;
    U32 bulk_first_words;
};

extern HostPoolState g_host_pool;
extern void __cdecl host_diagnostic(const char *format, ...);

void __cdecl save_arena(U8 *arena, U32 bytes)
{
    g_host_pool.saved_arena = arena;
    g_host_pool.saved_bytes = bytes;
}
extern void __cdecl coalesce_pool(U32 pool_id);

void __cdecl reinitialize_pool0(U8 *new_arena)
{
    U32 old_bytes;
    long old_words;
    U32 new_words;
    U32 first_words;

    if (new_arena) {
        old_bytes = (U32)new_arena - (U32)g_host_pool.saved_arena;
        g_host_pool.saved_arena += old_bytes;
        g_host_pool.saved_bytes -= old_bytes;
    }

    old_words = ((U8 *)g_host_pool.ends[0] -
                 (U8 *)g_host_pool.starts[0]) >> 2;
    new_words = (g_host_pool.saved_bytes - 8) >> 2;
    first_words = new_words - old_words + g_host_pool.bulk_first_words;
    ((PoolWord *)g_host_pool.saved_arena)->descriptor = POOL_FREE | first_words;
    g_host_pool.starts[0] = (PoolWord *)g_host_pool.saved_arena;
    g_host_pool.ends[0] =
        (PoolWord *)(g_host_pool.saved_arena + g_host_pool.saved_bytes - 8);

    coalesce_pool(0);
    host_diagnostic("ReInitheap Heap%d @ 0x%x,size %d\n", 0,
                    g_host_pool.saved_arena, g_host_pool.saved_bytes);
}

void __cdecl initialize_pool(PoolWord *arena, U32 bytes, U32 pool_id)
{
    U32 words;

    host_diagnostic("Initheap Heap%d @ 0x%x,size %d\n", pool_id, arena, bytes);
    words = (bytes >> 2) - 2;
    g_host_pool.starts[pool_id] = arena;
    g_host_pool.ends[pool_id] = arena + words;
    arena->descriptor = words | POOL_FREE;

    arena += 2;
    --words;
    do {
        arena->descriptor = 1;
        ++arena;
        --words;
    } while (words != 0);
}
void __cdecl coalesce_pool(U32 pool_id);

void *__cdecl host_allocate(void **output_slot, U32 requested_bytes,
                            U32 flags)
{
    U32 preserve_output = 0;
    U32 selected_words;
    U32 need_words;
    U32 pinned;
    U32 words;
    PoolWord *selected;
    PoolWord *cursor;
    PoolWord *end;

    if (*output_slot)
        host_diagnostic("Malloc FAILED , Address %x,data %x\n", output_slot, *output_slot);

    pinned = 0;
    if (flags & 0x10)
        pinned = POOL_PINNED;
    if (flags & 0x20)
        preserve_output = 1;

    flags &= 3;
    selected = 0;
    selected_words = 0;
    cursor = g_host_pool.starts[flags];
    end = g_host_pool.ends[flags];
    need_words = ((requested_bytes + 3) >> 2) + 2;

    while (cursor < end) {
        words = cursor->descriptor;
        if ((words & POOL_FREE) == POOL_FREE) {
            words &= POOL_SIZE;
            if (words >= need_words) {
                selected = cursor;
                selected_words = words;
            }
        }
        cursor += words & POOL_SIZE;
    }

    if (selected != 0) {
        U32 remaining;
        PoolWord *header;

        remaining = selected_words - need_words;
        header = selected;
        selected += remaining;

        if (selected_words == need_words) {
            header[0].descriptor = pinned | need_words;
            header[1].owner_slot = output_slot;
        } else {
            header[0].descriptor = POOL_FREE | remaining;
            selected[0].descriptor = pinned | need_words;
            selected[1].owner_slot = output_slot;
        }

        host_diagnostic("Malloc Heap%d @ 0x%x,Size %d\n", flags, selected + 2,
                        (need_words << 2) - 8);
        *output_slot = selected + 2;
        return selected + 2;
    }

    if (preserve_output == 0)
        *output_slot = 0;
    return 0;
}
#include <string.h>
extern void __cdecl coalesce_pool(U32);

/* Payload bytes of a block: its size word counts dwords, the two header dwords included. */
static __inline U32 pool_payload_bytes(void *payload)
{
    PoolWord *header = (PoolWord *)payload - 2;
    return (header->descriptor << 2) - 8;
}

void *__cdecl shrink_relocate(void *payload, U32 requested_bytes, U32 pool_id, U32 owner_only)
{
    PoolWord *block = (PoolWord *)payload;
    PoolWord *cursor;
    PoolWord *new_payload;
    U32 old_bytes;
    U32 descriptor;
    U32 new_words;
    U32 free_words;
    void **owner_slot;

    if (payload != 0) {
        old_bytes = pool_payload_bytes(payload);
        requested_bytes = (requested_bytes + 3) / 4 * 4;
        if (requested_bytes == old_bytes)
            return 0;
        if (requested_bytes < old_bytes) {
            descriptor = block[-2].descriptor;
            owner_slot = block[-1].owner_slot;
            new_words = (requested_bytes >> 2) + 2;
            free_words = (descriptor & POOL_SIZE) - new_words;
            cursor = block - 2 + free_words;
            block[-2].descriptor = free_words | POOL_FREE;
            cursor->descriptor = (descriptor & POOL_PINNED) | new_words;
            ++cursor;
            if (owner_only == 0)
                memmove(cursor, &block[-1], (new_words << 2) - 4);
            else
                cursor->owner_slot = block[-1].owner_slot;
            new_payload = cursor + 1;
            *owner_slot = new_payload;
            coalesce_pool(pool_id);
            host_diagnostic("ReMalloc Heap%d @ 0x%x,Size %d\n", pool_id, new_payload, (new_words << 2) - 8);
            return payload;
        }
    }
    return payload;
}

void __cdecl host_free(void *payload)
{
    int pool_id;
    PoolWord *header;
    void **owner_slot;

    if (payload == 0)
        return;

    for (pool_id = 0; pool_id < 4; ++pool_id) {
        if ((PoolWord *)payload > g_host_pool.starts[pool_id] &&
            (PoolWord *)payload < g_host_pool.ends[pool_id]) {
            header = (PoolWord *)payload - 2;
            header->descriptor |= POOL_FREE;
            host_diagnostic("Free id=%d @ 0x%x,Size = %d\n", pool_id, payload,
                            (header->descriptor << 2) - 8);
            coalesce_pool(pool_id);
            owner_slot = ((PoolWord *)payload)[-1].owner_slot;
            if (owner_slot)
                *owner_slot = 0;
            return;
        }
    }
}
typedef signed long S32;
extern void __cdecl host_free(void *payload);
extern U32 __cdecl count_used(U32 pool_id);
extern void __cdecl reverse_dword_copy(void *destination,
                                       const void *source, U32 bytes);
extern U32 __cdecl compact_pool(U32 pool_id, U32 byte_limit);
U32 __cdecl compact_all_wrapper(U32 pool_id);

void __cdecl bulk_free(U32 pool_id)
{
    PoolWord *cursor = g_host_pool.starts[pool_id];
    PoolWord *end = g_host_pool.ends[pool_id];
    U32 descriptor;

    g_host_pool.bulk_first_header = cursor;
    descriptor = cursor->descriptor;
    g_host_pool.bulk_first_words = descriptor & POOL_SIZE;

    while (cursor < end) {
        descriptor = cursor->descriptor;
        if ((descriptor & (POOL_FREE | POOL_PINNED)) == 0) {
            void **owner = cursor[1].owner_slot;
            if (*owner != 0)
                host_free(*owner);
        }
        cursor += descriptor & POOL_SIZE;
    }

    compact_all_wrapper(pool_id);
}

void __cdecl coalesce_pool(U32 pool_id)
{
    PoolWord *cursor = g_host_pool.starts[pool_id];
    PoolWord *end = g_host_pool.ends[pool_id];

    while (cursor < end) {
        U32 descriptor = cursor->descriptor;
        if ((descriptor & POOL_FREE) == POOL_FREE) {
            U32 next_descriptor =
                cursor[descriptor & POOL_SIZE].descriptor;
            if ((next_descriptor & POOL_FREE) == POOL_FREE) {
                cursor->descriptor =
                    descriptor + (next_descriptor & POOL_SIZE);
                continue;
            }
        }
        cursor += descriptor;
    }
}

U32 __cdecl compact_all_wrapper(U32 pool_id)
{
    return compact_pool(pool_id, 0);
}

U32 __cdecl compact_pool(U32 pool_id, U32 byte_limit)
{
    U32 moved_words = 0;
    int remaining;
    int used;
    int ordinal;
    PoolWord *cursor;
    PoolWord *end;
    PoolWord *destination;
    U32 descriptor;
    U32 words;
    U32 bytes;
    U32 next_words;
    void **owner_slot;

    used = count_used(pool_id);
    for (remaining = used - 1; remaining >= 0; --remaining) {
        cursor = g_host_pool.starts[pool_id];
        end = g_host_pool.ends[pool_id];
        ordinal = 0;

        while (cursor < end) {
            descriptor = cursor->descriptor;
            if ((descriptor & POOL_FREE) != POOL_FREE) {
                if (remaining == ordinal) {
                    words = cursor->descriptor;
                    if ((words & POOL_PINNED) == 0) {
                        words &= POOL_SIZE;
                        bytes = words << 2;
                        next_words = cursor[words].descriptor;
                        if ((next_words & POOL_FREE) == POOL_FREE) {
                            next_words &= POOL_SIZE;
                            owner_slot = cursor[1].owner_slot;
                            destination = cursor + next_words;
                            if (byte_limit != 0 && moved_words + bytes > byte_limit)
                                return 0;

                            reverse_dword_copy(destination, cursor, bytes);
                            moved_words += words;
                            cursor->descriptor = POOL_FREE | next_words;
                            destination->descriptor = words;
                            destination[1].owner_slot = owner_slot;
                            destination += 2;
                            *owner_slot = destination;

                            coalesce_pool(pool_id);
                            host_diagnostic("CompactMalloc Heap%d @ 0x%x,Size %d\n", pool_id, destination, (words << 2) - 8);
                            if (moved_words > 0x8000)
                                return 0;
                        }
                    }
                    break;
                }
                ++ordinal;
            }
            cursor += descriptor & POOL_SIZE;
        }
    }

    return 1;
}

U32 __cdecl count_used(U32 pool_id)
{
    U32 count = 0;
    PoolWord *cursor = g_host_pool.starts[pool_id];
    PoolWord *end = g_host_pool.ends[pool_id];

    while (cursor < end) {
        U32 descriptor = cursor->descriptor;
        if ((descriptor & POOL_FREE) != POOL_FREE)
            ++count;
        cursor += descriptor & POOL_SIZE;
    }

    return count;
}
/* @zero-storage begin: this object's zero storage in original address order. All of it is C
 * communal storage (tentative definitions), which LINK places after every .bss. Names are provisional. */
HostPoolState g_host_pool;                                               /* 7a29c0 */
/* @zero-storage end */
