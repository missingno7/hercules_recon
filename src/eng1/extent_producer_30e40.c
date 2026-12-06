/* Ordinary-C reconstruction of ENG1.DLL RVAs 0x30e40 and 0x31ec0.
 * The typed 0x31080 metadata reader is reused from calibration/resource_metadata.c.
 * Dynamic profile-data extent behind g_header_pointer_70d2c remains unbounded. */
#include "extent_producer_30e40.h"
#include "resource_runtime_data.h"
#include "incomplete.h"

typedef unsigned char extent_u8;
typedef unsigned short extent_u16;
typedef unsigned long extent_u32;
typedef signed char extent_s8;
typedef signed short extent_s16;
typedef signed long extent_s32;
typedef char extent_requires_32bit_pointer[(sizeof(void *) == 4) ? 1 : -1];
typedef char extent_requires_32bit_ulong[(sizeof(extent_u32) == 4) ? 1 : -1];

extern ActorResource g_actor_resources[81];
extern void *__cdecl resource_metadata_pointer(
    unsigned long resource_id, int metadata_index);

static extent_s16 extent_word_signed(extent_u32 value)
{
    return (extent_s16)(extent_u16)value;
}

static extent_s32 extent_scale_signed(extent_s32 value, extent_u16 scale)
{
    extent_u32 product = (extent_u32)value * (extent_u32)scale;
    return (extent_s32)product >> 8;
}

static extent_u16 extent_scale_unsigned(extent_u16 value, extent_u16 scale)
{
    extent_u32 product = (extent_u32)value * (extent_u32)scale;
    return (extent_u16)(product >> 8);
}

static extent_s16 extent_subtract_bytes(extent_s8 left, extent_s8 right)
{
    return extent_word_signed((extent_u32)((extent_s32)left -
                                            (extent_s32)right));
}

static extent_s16 extent_half_byte(extent_s8 value)
{
    return (extent_s16)((extent_s32)value >> 1);
}
