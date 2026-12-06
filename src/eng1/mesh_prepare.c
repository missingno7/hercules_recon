/* Actual PC transform/projection prep family2E3B0/2E7A0/2EF60. */
#include "mesh_visit.h"
extern long g_camera_angle_x_70cd0;
extern long g_mesh_scale_5ceb0[3];
extern long g_mesh_cached_column_6ffb8;
extern void __cdecl title_0ca40(const void *,void *);
extern void __cdecl title_0ca60(void *,const void *);
extern void __cdecl title_0c7d0(const void *);
extern void __cdecl dispatch_engine_2c710(const void *);
extern void __cdecl title_0c760(const void *);
extern void __cdecl title_0c7b0(void);
extern void __cdecl title_0c790(void);
extern void __cdecl dispatch_engine_2c750(void *);
extern void __cdecl title_0c810(void *);
extern void __cdecl title_0c850(void *);

static long prep_add(long a,long b){return (long)((u32)a+(u32)b);}
static long prep_sub(long a,long b){return (long)((u32)a-(u32)b);}
static long prep_mul(long a,long b){return (long)((u32)a*(u32)b);}
static long prep_shift(long a,int n){return (long)((u32)a<<n);}
static long prep_neg(long a){return (long)(0UL-(u32)a);}


/* Shared actual cylindrical setup.2EF60 leaves cached translation untouched
 * on a hit;2E7A0 updates only its Y translation and calls the real setter. */
static long prepare_cylinder(Eng1MeshVisit *visit,int update_cached_y)
{
    u8 *matrix,*child,*reference;
    short *trig,angles[3];
    long theta,orbit,key,x,z,sine,cosine,tx,tz,curve;
    matrix=(u8 *)g_engine_interface.opaque_010[0]+0x20;
    child=visit->child_008;
    theta=visit->transform_054[4];
    orbit=prep_add((*(u32 *)(child+8)>>12)&0xfff,theta);
    key=orbit|0x4000;
    if(key==visit->cached_044) {
        if(update_cached_y) {
            *(long *)(matrix+0x18)=prep_shift(prep_sub(prep_shift(visit->column_01c,6),visit->transform_054[1]),1);
            dispatch_engine_2c710(matrix);
            orbit=visit->cached_044;
        }
        return orbit;
    }
    reference=visit->header_004+((u32)*(u16 *)(child+0xc)<<4);
    x=prep_sub(*(long *)reference,visit->transform_054[0])>>6;
    z=prep_sub(*(long *)(reference+4),visit->transform_054[2])>>6;
    trig=(short *)g_engine_interface.opaque_010[1];
    cosine=(long)trig[prep_sub(theta,0x400)&0xfff];
    sine=(long)trig[theta&0xfff];
    tx=prep_sub(prep_mul(x,sine),prep_mul(z,cosine))>>6;
    tz=prep_add(prep_mul(x,cosine),prep_mul(z,sine))>>6;
    trig=(short *)g_engine_interface.opaque_010[1];
    if(visit->variant_025==1) {
        tx=prep_add(tx,prep_mul((long)trig[prep_add(orbit,0x400)&0xfff],652));
        curve=orbit;
    } else {
        tx=prep_add(tx,prep_mul((long)trig[prep_sub(orbit,0x400)&0xfff],652));
        curve=prep_sub(orbit,0x800);
    }
    tz=prep_add(tz,prep_mul((long)trig[curve&0xfff],652));
    *(long *)(matrix+0x14)=(tx>>11)&~1L;
    *(long *)(matrix+0x1c)=prep_shift(prep_add(visit->layer_z_03c,tz>>12),1);
    *(long *)(matrix+0x18)=prep_shift(prep_sub(prep_shift(visit->column_01c,6),visit->transform_054[1]),1);
    angles[0]=(short)visit->transform_054[3];angles[1]=angles[2]=0;
    title_0ca40(angles,matrix);
    title_0ca60(matrix,g_mesh_scale_5ceb0);
    dispatch_engine_2c710(matrix);
    title_0c7d0(matrix);
    visit->cached_044=key;
    visit->cached_040=(long)visit->cell_02a;
    visit->anchor_row_050=*(u16 *)(child+0xe)&0x3fff;
    g_mesh_cached_column_6ffb8=visit->column_01c;
    return orbit;
}
