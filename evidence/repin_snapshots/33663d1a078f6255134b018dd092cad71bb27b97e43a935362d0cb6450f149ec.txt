#include <string.h>
typedef unsigned long U32;
typedef union PoolWord PoolWord;
union PoolWord { U32 descriptor; void **owner_slot; };
#define POOL_FREE 0x80000000UL
#define POOL_PINNED 0x40000000UL
#define POOL_SIZE 0x3fffffffUL
extern void __cdecl coalesce_pool(U32);
extern void __cdecl host_diagnostic(const char *, ...);
extern const char g_fmt_remalloc[];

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
            host_diagnostic(g_fmt_remalloc, pool_id, new_payload, (new_words << 2) - 8);
            return payload;
        }
    }
    return payload;
}
