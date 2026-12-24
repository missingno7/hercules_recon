/* PC-derived host pool frame; names and translation-unit ownership are inferred. */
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
extern const char g_fmt_init_pool[];
extern const char g_fmt_alloc_failed[];
extern const char g_fmt_alloc[];
extern const char g_fmt_free[];
extern void __cdecl host_diagnostic(const char *format, ...);

void __cdecl save_arena(U8 *arena, U32 bytes)
{
    g_host_pool.saved_arena = arena;
    g_host_pool.saved_bytes = bytes;
}

void __cdecl initialize_pool(PoolWord *arena, U32 bytes, U32 pool_id)
{
    U32 words;

    host_diagnostic(g_fmt_init_pool, pool_id, arena, bytes);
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

void *__cdecl host_allocate(void **output_slot, U32 requested_bytes,
                            U32 flags)
{
    U32 preserve_output = 0;
    U32 selected_words = 0;
    U32 pinned;
    U32 need_words;
    PoolWord *selected = 0;
    PoolWord *cursor;
    PoolWord *end;

    if (*output_slot)
        host_diagnostic(g_fmt_alloc_failed, output_slot, *output_slot);

    pinned = 0;
    if (flags & 0x10)
        pinned = POOL_PINNED;
    if (flags & 0x20)
        preserve_output = 1;

    flags &= 3;
    cursor = g_host_pool.starts[flags];
    end = g_host_pool.ends[flags];
    need_words = ((requested_bytes + 3) >> 2) + 2;

    while (cursor < end) {
        if ((cursor->descriptor & POOL_FREE) == POOL_FREE &&
            (cursor->descriptor & POOL_SIZE) >= need_words) {
            selected = cursor;
            selected_words = cursor->descriptor & POOL_SIZE;
        }
        cursor += cursor->descriptor & POOL_SIZE;
    }

    if (selected != 0) {
        U32 remaining = selected_words - need_words;
        U8 *payload;

        if (selected_words == need_words) {
            selected[0].descriptor = pinned | need_words;
            selected[1].owner_slot = output_slot;
        } else {
            selected[0].descriptor = POOL_FREE | remaining;
            selected[remaining].descriptor = pinned | need_words;
            selected[remaining + 1].owner_slot = output_slot;
        }
        payload = (U8 *)&selected[remaining + 2];

        host_diagnostic(g_fmt_alloc, flags, payload,
                        (need_words << 2) - 8);
        *output_slot = payload;
        return payload;
    }

    if (preserve_output == 0)
        *output_slot = 0;
    return 0;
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
            host_diagnostic(g_fmt_free, pool_id, payload,
                            (header->descriptor << 2) - 8);
            coalesce_pool(pool_id);
            owner_slot = ((PoolWord *)payload)[-1].owner_slot;
            if (owner_slot)
                *owner_slot = 0;
            return;
        }
    }
}
