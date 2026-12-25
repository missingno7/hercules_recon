#include "worklist_factory_types.h"
/* Semantic ordinary-C recovery of PC26040/26480. The actual shipped-map
 * producer has one root group; unknown table indices fail explicitly rather
 * than extending the measured g_kind_info[1] owner with fabricated rows. */
#include "forest_actor_init.h"
#include "resource_runtime_data.h"
#include "initial_spatial_roots.h"
#include "spatial_read_guard.h"
#include "incomplete.h"
#include "../shared/engine_interface.h"

extern unsigned long g_configuration_dword_71398;
extern unsigned short g_pipeline_word_713ae;
extern long g_camera_x_70ca0, g_camera_center_x_70cdc;
extern unsigned long g_frame_global_734f4;
extern void *g_pipeline_actor_7200c;
extern void *__cdecl title_0c450(void **,unsigned long,unsigned long);
extern void __cdecl eng1_native_code_target_028290(unsigned long);

static ResourceKindInfo *kind_row(unsigned int index)
{
    if(index>=1) {
        eng1_incomplete_behavior(0x6fee8UL,"26040/26480 kind-info index exceeds the one shipped-map root-group prefix");
        return 0;
    }
    return &g_kind_info[index];
}
static const Eng1ForestPlacement8 *placements(const unsigned char *block)
{
    return (const Eng1ForestPlacement8 *)(block+10+*(const short *)(block+10));
}
static const Eng1SpatialType10 *spatial_row(const Eng1SpatialType10 *base,unsigned int index)
{
    eng1_guard_spatial_read(base,index,10,10,"26040/spatial-row");
    return base+index;
}
static void populate(Eng1ForestRecord20 *out,const Eng1ForestPlacement8 *p,
                     const Eng1SpatialType10 *type)
{
    /* Native zero-extends placement coordinates and sign-extends offsets.
     * Unsigned shift preserves x86 low32-bit wrapping without signed UB. */
    out->x=(long)((unsigned long)((long)p->x+type->x)<<16);
    out->y=(long)((unsigned long)((long)p->y+type->y)<<16);
    out->z=(long)((unsigned long)((long)p->z+type->z)<<16);
    out->flags=type->flags;
    out->state=0;
    out->kind=type->kind;
    /* Native leaves the20-byte header and final WORD+0x12 unchanged. */
}


static long add32(long a,long b){return (long)((unsigned long)a+(unsigned long)b);}
static long sub32(long a,long b){return (long)((unsigned long)a-(unsigned long)b);}
static void submit(Eng1ForestRecord20 *record)
{
    unsigned short type=record->kind&0x7000U;
    /* Type is captured before a callback can mutate the record. */
    if(type==0)eng1_call_270c0(record,0);
    else if(type==0x4000U)eng1_call_27720(record,0);
    else if(type==0x2000U)eng1_call_27c40(record,0);
}
