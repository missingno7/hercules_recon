/* ENG1 26730, bounded camera and level-6 color update.
 * The level-6 callback tail supplies the original residual-stack change flag. */
#include "../shared/engine_interface.h"
#include "actor_pipeline_storage.h"
#include "initial_spatial_roots.h"
#include "incomplete.h"
extern EngineInterface g_engine_interface;
extern long g_camera_z_offset_70d18, g_camera_angle_x_70cd0;
extern long g_camera_angle_y_70cd4, g_camera_offset_y_70cbc;
extern short g_camera_adjust_y_70d04;
#define W(r) (g_actor_pipeline_storage_71440.word_cells[(0x##r-0x71440)/2])
#define D(r) (g_actor_pipeline_storage_71440.dword_cells[(0x##r-0x71440)/4])

extern unsigned char g_level6_color_target_5a7b0[6];
extern unsigned char g_level6_color_current_5a7b8[6];
extern void __cdecl eng1_color_grid_update_5a60(int,int,int,int,int,int);
static const unsigned char color_order[6]={0,2,1,3,5,4};

/* Original 25f16's final deferred callbacks are f180 then 1e810 on this
 * measured level-6 tail. f180's CALL 20b50 at f217 leaves return address
 * f21c at P-28. With an empty 714c0 list, 299d0 never overwrites that slot.
 * The final 1e810 leaf leaves 25f16's return address 25f1a at P-8.
 * In 26730's eighth lane these are WORD f21c and 5f1a, so 26b5a sets
 * EDX=1 even when all six real colors agree. This is independent of the
 * prior stack and actor values. Keep other stack histories explicit.
 * P is 25d00's ESP after its four saved registers. See the bounded replay
 * and actual password-6 callback trace in evidence/eng1_level6_stack.json. */
struct SpatialEffectView;
struct Effect;
extern void __cdecl eng1_native_code_target_00f180(struct SpatialEffectView *);
extern void __cdecl eng1_native_code_target_00f0a0(struct SpatialEffectView *);
extern void __cdecl follow_attachment_scale(struct Effect *);
extern unsigned long g_configuration_dword_7139c;
extern unsigned char *g_pipeline_actor_7200c;
typedef void (__cdecl *Level6Callback)(void *);
typedef struct Level6CallbackPair { Level6Callback first, update; } Level6CallbackPair;
static int level6_tail_changed(void)
{
    unsigned char *first, *last, *parent;
    unsigned long deferred=D(71ce0),index,j;
    unsigned last_kind;
    unsigned long before_y;
    Level6CallbackPair *callbacks=(Level6CallbackPair *)g_configuration_dword_7139c;
    if(D(714c0)!=0 || deferred<1 || deferred>7 || !g_pipeline_actor_7200c ||
       *(unsigned short *)(g_pipeline_actor_7200c+0x2e)!=0 || !callbacks)
        return 0;
    first=(unsigned char *)D(71ce4);
    if(!first || (*(unsigned short *)(first+0x2e)&0x1ffU)!=36U ||
       callbacks[36].update!=(Level6Callback)eng1_native_code_target_00f180)
        return 0;
    index=deferred;
    while(index!=0) {
        --index;
        last=(unsigned char *)g_actor_pipeline_storage_71440.dword_cells[0x8a4/4+index];
        if(!last)return 0;
        last_kind=*(unsigned short *)(last+0x2e)&0x1ffU;
        if(last_kind==48U) {
            if(callbacks[48].update!=(Level6Callback)follow_attachment_scale)return 0;
            continue;
        }
        if(last_kind==36U)
            return callbacks[36].update==(Level6Callback)eng1_native_code_target_00f180;
        if(last_kind!=35U ||
           callbacks[35].update!=(Level6Callback)eng1_native_code_target_00f0a0)
            return 0;
        /* F0a0's f12a CALL20b50 saves pre-query integer Y at P-28
         * (20b50 PUSH ECX). At20c13 an in-bounds query replaces it with
         * a weight in0..63; early exits retain integer Y. Following
         * 1e810 leaves never write P-28. Their actor buffers must not
         * alias this parent, whose post-call Y proves the copied input.
         * Current lane P-8 remains25f16's return WORD5f1a. See
         * evidence/gp6b_level6_stack_tail.json and native grid replay. */
        parent=*(unsigned char **)(void *)(last+0x5c);
        if(!parent || parent==last || (*(unsigned long *)(parent+0x50)&8UL))
            return 0;
        for(j=index+1;j<deferred;++j)
            if((unsigned char *)g_actor_pipeline_storage_71440.dword_cells[0x8a4/4+j]==parent)
                return 0;
        before_y=(unsigned long)*(long *)(parent+4)-0x20000UL;
        return ((before_y>>16)&0xffffUL)!=0x5f1aUL;
    }
    return 0;
}

static void validate_level6(void)
{
    long count=(long)D(71ae0);
    unsigned i,changed=0;
    unsigned char *target=g_level6_color_pending_6fea0;
    if(count<0 || count>135)
        eng1_incomplete_behavior(0x26730UL,"level-6 color list exceeds measured storage prefix");
    if(target && target!=g_level6_color_target_5a7b0 &&
       (unsigned long)target < (unsigned long)g_level6_color_target_5a7b0+6UL &&
       (unsigned long)target+6UL > (unsigned long)g_level6_color_target_5a7b0)
        eng1_incomplete_behavior(0x26730UL,"level-6 pending target partially overlaps target storage");
    if(!target)target=g_level6_color_target_5a7b0;
    for(i=0;i<6;++i)changed|=target[i]!=g_level6_color_current_5a7b8[i];
    if(count==0 && !changed && !level6_tail_changed())
        eng1_incomplete_behavior(0x26730UL,"level-6 equal colors have an unproved callback stack history");
}
static void update_level6(void)
{
    int values[6];unsigned i,j;long count=(long)D(71ae0);
    unsigned char *pending=g_level6_color_pending_6fea0;
    if(pending) {
        for(i=0;i<6;++i)g_level6_color_target_5a7b0[color_order[i]]=pending[color_order[i]];
        g_level6_color_pending_6fea0=0;
    }
    if(count!=0) {
        for(i=0;i<6;++i)values[i]=0;
        for(j=0;j<(unsigned)count;++j) {
            unsigned char *color=(unsigned char *)g_actor_pipeline_storage_71440.dword_cells[0x6a4/4+j];
            for(i=0;i<6;++i)values[i]+=color[color_order[i]];
        }
        for(i=0;i<6;++i)values[i]/=count;
    } else {
        for(i=0;i<6;++i) {
            int delta=(int)g_level6_color_current_5a7b8[i]-g_level6_color_target_5a7b0[i];
            int step=delta>>1;
            if(delta<0)step=(delta&1)-step;else step= -step-(delta&1);
            values[i]=(int)g_level6_color_current_5a7b8[i]+step;
        }
        /* Preserve the observed output order; all values were read first. */
        g_level6_color_current_5a7b8[0]=(unsigned char)values[0];
        g_level6_color_current_5a7b8[2]=(unsigned char)values[2];
        g_level6_color_current_5a7b8[4]=(unsigned char)values[4];
        g_level6_color_current_5a7b8[5]=(unsigned char)values[5];
        g_level6_color_current_5a7b8[1]=(unsigned char)values[1];
        g_level6_color_current_5a7b8[3]=(unsigned char)values[3];
        /* Native physical B/G order differs from the six cdecl arguments. */
        {int tmp;tmp=values[1];values[1]=values[2];values[2]=tmp;
         tmp=values[4];values[4]=values[5];values[5]=tmp;}
    }
    eng1_color_grid_update_5a60(values[0],values[1],values[2],values[3],values[4],values[5]);
}

static long average_words(unsigned count_offset,unsigned seed_offset,int first)
{
    short sum=(short)g_actor_pipeline_storage_71440.word_cells[seed_offset/2];
    short count=(short)g_actor_pipeline_storage_71440.word_cells[count_offset/2];
    int index=first;
    while(index<count) {
        sum=(short)(sum+g_actor_pipeline_storage_71440.word_cells[count_offset/2+index+1]);
        ++index;
    }
    return (long)sum/(index+1);
}
static long approach(long current,long target,int shift,int angular)
{
    short delta=(short)((unsigned long)current-(unsigned long)target);
    long step;
    if(delta==0)return current;
    if(angular) {
        if(delta>0x7ff)delta=(short)(0x1000-delta);
        if(delta< -0x7ff)delta=(short)(delta+0x1000);
    }
    if(delta>= -16 && delta<=16) {
        step=((long)delta>>1);
        if(delta<0)step=(delta&1)-step;
        else step= -step-(delta&1);
    } else step= -((long)delta>>shift);
    return (long)((unsigned long)current+(unsigned long)step);
}
void __cdecl eng1_call_26730(void)
{
    int level,index,count;
    unsigned long sum,magnitude;
    long delta,step;
    unsigned char *context=(unsigned char *)g_engine_interface.context_004;
    level=context[0];
    if(level==6)validate_level6();
    if((level!=6 && ((short)W(71ca0)>47 || (short)W(71740)>735 || (short)W(71720)>751)) || (long)D(71680)>415)
        eng1_incomplete_behavior(0x26730UL,"camera lists exceed measured pipeline storage prefix");
    if(level!=6) {
        g_camera_z_offset_70d18=approach(g_camera_z_offset_70d18,
            average_words(0x860,0x408,0),3,0);
        g_camera_angle_x_70cd0=approach(g_camera_angle_x_70cd0,
            average_words(0x300,0x5d4,0),4,1);
        /* Native yaw skips list element one and still divides by two for count<=1. */
        g_camera_angle_y_70cd4=approach(g_camera_angle_y_70cd4,
            average_words(0x2e0,0x5d2,1),4,1);
        if(context[0]==1) {
            short dy=(short)(g_camera_adjust_y_70d04-(short)W(7183c));
            if(dy<0)g_camera_adjust_y_70d04=(short)W(7183c);
            else if(dy>0)g_camera_adjust_y_70d04=(short)(g_camera_adjust_y_70d04-(dy<=8?1:4));
        }
    }
    sum=D(717b4);count=(long)D(71680);index=0;
    while(index<count)sum+=g_actor_pipeline_storage_71440.dword_cells[0x240/4+(++index)];
    delta=(long)((unsigned long)g_camera_offset_y_70cbc-(unsigned long)((long)sum/(index+1)));
    magnitude=delta<0?0UL-(unsigned long)delta:(unsigned long)delta;
    /* The original signed comparison leaves abs(INT_MIN) unchanged. */
    if((long)magnitude>0x4000) {
        if(delta>= -0x560000L && delta<=0x80000L) {
            step=delta>>1;
            if(delta<0)step=(long)((unsigned long)delta&0x8000UL)-step;
            else step= -step-(long)((unsigned long)delta&0x8000UL);
        } else step= -(delta>>3);
        g_camera_offset_y_70cbc=(long)((unsigned long)g_camera_offset_y_70cbc+(unsigned long)step);
    }
    if(context[0]==6)update_level6();
}
