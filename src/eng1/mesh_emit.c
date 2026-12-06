/* PC ENG12DF20: native pointer-linked FT4/GT4 emission from decoded mesh.
 * Genuine prep/emitter helpers remain external, supplied by disjoint workers. */
#include "mesh_visit.h"
extern u8 *g_header_pointer_70d30,*g_header_pointer_70d34,*g_header_pointer_70d54;
extern u32 g_frame_global_73484;
extern u32 g_mesh_colors_6f4e8[];
extern int __cdecl dispatch_local_2e3b0(Eng1MeshVisit *);
extern int __cdecl dispatch_local_2e7a0(Eng1MeshVisit *);
extern void __cdecl dispatch_local_2ef60(Eng1MeshVisit *);
extern void __cdecl dispatch_local_2e600(const u32 *,Eng1MeshVisit *,int);
extern void __cdecl dispatch_local_2e6c0(const u32 *,Eng1MeshVisit *,int);
extern void __cdecl dispatch_local_2ea50(const u32 *,Eng1MeshVisit *,int);
extern void __cdecl dispatch_local_2ed10(const u32 *,Eng1MeshVisit *,int,int);
extern void __cdecl dispatch_local_2f120(const u32 *,Eng1MeshVisit *,int);
extern void __cdecl dispatch_local_2f340(const u32 *,Eng1MeshVisit *,int);
extern void __cdecl title_0c740(u32,u32,u32);
extern void __cdecl title_0c7a0(void);
extern void __cdecl title_0c800(void *);
extern void __cdecl title_0c820(void *);
extern void __cdecl dispatch_engine_2c790(void *);
