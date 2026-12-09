/* Data readers only. No engine function is invoked. Geometry stays in the
 * engine's decoded track/model coordinate system; do not rebuild tracks here. */
#include "scene_internal.h"
#include "producer.h"
#include <windows.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
typedef struct Array { void *p; uint32_t n, stride; } Array;
static void fail(const char *s){fprintf(stderr,"L2 scene: %s\n",s);exit(2);}
/* Image regions cannot be unmapped while their module is bound, and only
 * load-time trap arming changes their protection; both lie outside a dispatch.
 * Other private/heap regions are queried every time. */
enum { MAPPED_CACHE=32 };
static uintptr_t mapped_base[MAPPED_CACHE],mapped_end[MAPPED_CACHE];static unsigned mapped_count,mapped_next;
static uintptr_t stack_high;
void scene_mapped_reset(void)
{
    ULONG_PTR low,high;mapped_count=mapped_next=0;
    GetCurrentThreadStackLimits(&low,&high);stack_high=(uintptr_t)high;
}
int scene_mapped(const void *p,size_t n)
{
    /* The caller frames between this frame and the stack base are committed. */
    uintptr_t at=(uintptr_t)p,end=at+n,stack_low=(uintptr_t)&at;MEMORY_BASIC_INFORMATION m;
    if(!at || end<at)return 0;
    while(at<end){
        uintptr_t next;unsigned i;
        if(at>=stack_low && at<stack_high){at=stack_high;continue;}
        for(i=0;i<mapped_count;i++)if(at>=mapped_base[i] && at<mapped_end[i])break;
        if(i<mapped_count){at=mapped_end[i];continue;}
        if(!VirtualQuery((void *)at,&m,sizeof(m)) || m.State!=MEM_COMMIT ||
           (m.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return 0;
        next=(uintptr_t)m.BaseAddress+m.RegionSize;if(next<=at)return 0;
        if(m.Type==MEM_IMAGE){i=mapped_count<MAPPED_CACHE?mapped_count++:(mapped_next++%MAPPED_CACHE);mapped_base[i]=(uintptr_t)m.BaseAddress;mapped_end[i]=next;}
        at=next;
    }return 1;
}
static int readable(const void *p,size_t n){return scene_mapped(p,n);}
static void require(const void *p,size_t n){if(n && !readable(p,n))fail("unreadable decoded state");}
static uint16_t u16(const void *p){uint16_t x;require(p,2);memcpy(&x,p,2);return x;}
static uint32_t u32(const void *p){uint32_t x;require(p,4);memcpy(&x,p,4);return x;}
static void push(Array *a,const void *p,uint32_t n)
{
    uint64_t bytes=(uint64_t)(a->n+n)*a->stride;void *q;
    if(!n)return;
    if(bytes>64*1024*1024 || a->n+n<a->n)fail("decoded array extent");
    require(p,(size_t)n*a->stride);q=realloc(a->p,(size_t)bytes);if(!q)fail("allocation");
    a->p=q;memcpy((unsigned char *)q+a->n*a->stride,p,(size_t)n*a->stride);a->n+=n;
}
typedef struct Build {SceneSnapshot *s;} Build;
static Build begin(uint32_t kind,uint32_t level,uint32_t epoch)
{
    Build b;b.s=calloc(1,sizeof(*b.s));if(!b.s)fail("allocation");
    memcpy(b.s->magic,"HSC2",4);b.s->version=SCENE_VERSION;b.s->bytes=sizeof(*b.s);
    b.s->kind=kind;b.s->engine=3;b.s->level=level;b.s->epoch=epoch;return b;
}
static void section(Build *b,uint32_t kind,const void *p,uint32_t n,uint32_t stride)
{
    uint32_t at=(b->s->bytes+3)&~3u;uint64_t bytes=(uint64_t)n*stride,end=at+bytes;SceneSection *s;
    if(b->s->section_count==SCENE_MAX_SECTIONS || end>64*1024*1024)fail("blob extent");
    b->s=realloc(b->s,(size_t)end);if(!b->s)fail("allocation");
    memset((unsigned char *)b->s+b->s->bytes,0,at-b->s->bytes);
    if(bytes){require(p,(size_t)bytes);memcpy((unsigned char *)b->s+at,p,(size_t)bytes);}
    b->s->bytes=(uint32_t)end;s=&b->s->sections[b->s->section_count++];
    s->kind=kind;s->offset=at;s->count=n;s->stride=stride;s->bytes=(uint32_t)bytes;
}
static void array_section(Build *b,uint32_t kind,Array *a){section(b,kind,a->p,a->n,a->stride);free(a->p);a->p=NULL;}
static SceneMaterial material(const Eng3Map *m,uint32_t topo,uint32_t word)
{
    SceneMaterial r;uint32_t x,y,z;memset(&r,0,sizeof(r));
    r.flags=((topo>>29)&1)|((topo>>30)&2);
    if(topo&0x80000000u){r.uv[0]=r.uv[1]=r.uv[2]=r.uv[3]=(uint16_t)(word|0xff00u);r.tpage=0x9c;}
    else {
        const unsigned char *p=m->uvs_58+(word&65535);require(p,12);
        x=u32(p);y=u32(p+4);z=u32(p+8);
        r.uv[0]=(uint16_t)x;r.uv[1]=(uint16_t)y;r.uv[2]=(uint16_t)z;r.uv[3]=(uint16_t)(z>>16);
        r.clut=(uint16_t)(x>>16);r.tpage=(uint16_t)(y>>16);
    }return r;
}
SceneAssets *scene_extract_assets(const SceneEngineView *v,uint32_t level,uint32_t epoch)
{
    const Eng3Map *m=v->map;uint32_t i,j,nlanes=(uint8_t)m->lane_count_187,nlayers=(uint8_t)m->layer_count_186,maxattr=0,maxshade=0;
    Build b=begin(SCENE_ASSETS,level,epoch);
    Array meshes={0,0,sizeof(SceneMesh)},points={0,0,4},faces={0,0,sizeof(SceneMeshFace)},materials={0,0,sizeof(SceneMaterial)};
    Array lanes={0,0,sizeof(SceneLane)},words={0,0,4},layers={0,0,sizeof(SceneLayer)},streams={0,0,sizeof(SceneLayerStream)};
    Array tracks={0,0,sizeof(SceneTrackCell)},objects={0,0,sizeof(SceneObjectShape)},opoints={0,0,4};
    Array blocks={0,0,sizeof(SceneObjectBlock)},ofaces={0,0,sizeof(SceneObjectFace)},cache={0,0,1};
    if(nlanes>32 || nlayers>32 || v->mesh_count>1024)fail("map limits");
    for(i=1;i<=v->mesh_count;i++){
        const unsigned char *entry=(const unsigned char *)m->shapes_5c+(i-1)*4;
        const unsigned char *p=entry+2+4*(int16_t)u16(entry);SceneMesh mesh;
        require(p,2);memset(&mesh,0,sizeof(mesh));mesh.id=i;mesh.first_point=points.n;
        mesh.point_count=p[0];mesh.first_face=faces.n;mesh.face_count=p[0]?p[1]:0;
        if(mesh.point_count>64)fail("mesh index width");
        push(&points,p+2,mesh.point_count);
        for(j=0;j<mesh.face_count;j++){
            const unsigned char *f=p+6+mesh.point_count*4+j*8;SceneMeshFace face;SceneMaterial mat;uint32_t k;
            face.topology=u32(f);face.material_word=u32(f+4);face.material=materials.n;
            for(k=0;k<4;k++){face.vertex[k]=(uint8_t)((face.topology>>(6*k))&63);if(face.vertex[k]>=mesh.point_count)fail("mesh face index");}
            mat=material(m,face.topology,face.material_word);push(&faces,&face,1);push(&materials,&mat,1);
        }push(&meshes,&mesh,1);
    }
    for(i=0;i<nlanes;i++){
        SceneLane l;l.id=i;l.columns=m->lane_columns_144[i];l.rows=m->lane_rows_104[i];l.first_word=words.n;
        if(!l.columns || !l.rows || (uint64_t)l.columns*l.rows>1048576)fail("lane extent");
        push(&words,m->lanes_84[i],l.columns*l.rows);push(&lanes,&l,1);
        for(j=0;j<l.columns*l.rows;j++){uint32_t x=m->lanes_84[i][j];if(!(x&1) && ((x>>11)&8191)>maxattr)maxattr=(x>>11)&8191;}
    }
    for(i=0;i<nlayers;i++){
        const unsigned char *p=(const unsigned char *)m->layers_74+i*16,*e=p+6+(int16_t)u16(p+6);SceneLayer l;
        require(p,16);require(e,1);memset(&l,0,sizeof(l));l.id=i;l.first_stream=streams.n;l.stream_count=*e++;
        l.first_track=tracks.n;l.link=p[0];l.width=p[1];l.extent=p[2];l.depth=p[3];l.rotation=u16(p+4);l.placement_count=u16(p+12);
        require(e,l.stream_count*2);
        for(j=0;j<l.stream_count;j++){
            SceneLayerStream s;s.lane=e[j*2];s.lateral=(int8_t)e[j*2+1];if(s.lane>=nlanes)fail("layer lane");
            if(!j)l.track_count=m->lane_rows_104[s.lane];push(&streams,&s,1);
        }
        if(l.track_count)push(&tracks,v->tracks[i],l.track_count);push(&layers,&l,1);
    }
    for(i=1;i<=(uint8_t)m->shape_count_188;i++){
        const unsigned char *entry=(const unsigned char *)(m->shape_table_54+i),*p=entry+u32(entry),*vp;
        SceneObjectShape o;require(p,10);memset(&o,0,sizeof(o));o.id=i;o.origin_packed=u32(p+4);
        o.boxes=p[2];o.cull_radius=p[3];o.topology_word=(int16_t)u16(p);o.first_point=opoints.n;
        vp=p+10+o.boxes*8;o.point_count=(int16_t)u16(vp);if(o.point_count>64)fail("object first block extent");
        push(&opoints,vp+2,o.point_count);push(&objects,&o,1);
        {
            const unsigned char *topology=(const unsigned char *)(m->table_50+(int16_t)o.topology_word);
            uint32_t block_index=0;
            for(;;){
                SceneObjectBlock block;uint32_t k,more,n;
                memset(&block,0,sizeof(block));block.shape=i;block.index=block_index++;
                if(block_index>256)fail("object continuation cycle/extent");
                n=u16(vp);if(n>64)fail("object block vertices");block.point_count=n;
                if(block.index==0)block.first_point=o.first_point;
                else{block.first_point=opoints.n;push(&opoints,vp+2,n);}
                block.first_face=ofaces.n;block.face_count=u16(topology);more=u16(topology+2);block.continuation=more;
                if(block.face_count>4096)fail("object faces extent");topology+=4;
                for(k=0;k<block.face_count;k++){
                    SceneObjectFace f;uint32_t word=u32(topology),mat=u32(topology+4);uint32_t x,y,z;
                    memset(&f,0,sizeof(f));f.topology=word;f.material_word=mat;
                    f.vertex[0]=word&63;f.vertex[1]=(word>>6)&63;f.vertex[2]=(word>>18)&63;f.vertex[3]=(word>>12)&63;
                    if(mat&0xff000000u){f.material.uv[0]=f.material.uv[1]=f.material.uv[2]=f.material.uv[3]=(uint16_t)(mat|0xff00u);f.material.tpage=0x9c;f.material.flags=2;}
                    else{
                        const unsigned char *uv=m->uvs_58+mat;x=u32(uv);y=u32(uv+4);z=u32(uv+8);
                        f.material.uv[0]=(uint16_t)x;f.material.uv[1]=(uint16_t)y;f.material.uv[2]=(uint16_t)z;f.material.uv[3]=(uint16_t)(z>>16);
                        f.material.clut=(uint16_t)(x>>16);f.material.tpage=(uint16_t)(y>>16);
                    }
                    push(&ofaces,&f,1);topology+=8;
                }
                block.first_cache=cache.n;block.cache_count=more>>8;
                push(&cache,topology,block.cache_count);
                push(&blocks,&block,1);
                if(!more || !(more&255))break;
                topology=(const unsigned char *)(((uintptr_t)topology+block.cache_count+3)&~(uintptr_t)3);
                vp+=2+n*4+2;
            }
        }
    }
    array_section(&b,SCENE_MESHES,&meshes);array_section(&b,SCENE_PACKED_POINTS,&points);
    array_section(&b,SCENE_FACES,&faces);array_section(&b,SCENE_MATERIALS,&materials);
    array_section(&b,SCENE_LANES,&lanes);array_section(&b,SCENE_LANE_WORDS,&words);
    array_section(&b,SCENE_LAYERS,&layers);array_section(&b,SCENE_LAYER_STREAMS,&streams);
    array_section(&b,SCENE_TRACK_CELLS,&tracks);array_section(&b,SCENE_OBJECT_SHAPES,&objects);
    array_section(&b,SCENE_OBJECT_POINTS,&opoints);section(&b,SCENE_SINE,v->sine,4096,2);
    array_section(&b,SCENE_OBJECT_BLOCKS,&blocks);array_section(&b,SCENE_OBJECT_FACES,&ofaces);array_section(&b,SCENE_OBJECT_CACHE,&cache);
    section(&b,SCENE_CELL_ATTRIBUTES,m->cell_flags_7c,maxattr+1,4);
    for(i=0;i<=maxattr;i++){uint32_t shade=u16(m->cell_flags_7c+2*i+1)>>4;if(shade>maxshade)maxshade=shade;}
    section(&b,SCENE_CELL_SHADES,m->shades_78,maxshade+1,4);
    {SceneEng3Fog fog;fog.limit=(int32_t)v->fog_limit;fog.shift=(int32_t)v->fog_shift;section(&b,SCENE_ENG3_FOG,&fog,1,sizeof(fog));}
    b.s->coverage=SCENE_HAS_STATIC|SCENE_HAS_OBJECT_BLOCKS;
    { /* Content ID excludes header/epoch; no process pointer appears in it. */
        const unsigned char *p=(const unsigned char *)b.s+sizeof(*b.s);uint64_t h=UINT64_C(14695981039346656037);
        const unsigned char *directory=(const unsigned char *)b.s->sections;
        for(i=0;i<b.s->section_count*sizeof(SceneSection);i++){h^=directory[i];h*=UINT64_C(1099511628211);}
        for(i=sizeof(*b.s);i<b.s->bytes;i++){h^=*p++;h*=UINT64_C(1099511628211);}
        b.s->assets_id_lo=(uint32_t)h;b.s->assets_id_hi=(uint32_t)(h>>32);
    }return b.s;
}
typedef struct Identity {uint16_t kind;uint8_t resource,live;uint32_t generation;} Identity;
static Identity identities[3][65536];
void scene_identity_reset(void){memset(identities,0,sizeof(identities));}
void scene_identity_poll(const SceneEngineView *v)
{
    uint32_t pool,slot;
    for(pool=0;pool<3;pool++)if(v->pools[pool]){
        require(v->pools[pool],v->limits[pool]*v->strides[pool]);
        for(slot=0;slot<v->limits[pool];slot++){
            const unsigned char *p=v->pools[pool]+slot*v->strides[pool];Identity *id=&identities[pool][slot];
            uint16_t kind=u16(p+0x2e);if(!kind){id->live=0;continue;}
            if(!id->live || id->kind!=kind || id->resource!=p[0x22])id->generation++;
            id->kind=kind;id->resource=p[0x22];id->live=1;
        }
    }
}
void scene_read_actor(const unsigned char *p,uint32_t pool,uint32_t slot,SceneActor *a)
{
    memset(a,0,sizeof(*a));require(p,0x94);a->pool=pool;a->slot=slot;
    a->generation=pool<3?identities[pool][slot].generation:0;a->flags=SCENE_IDENTITY_SAMPLED;
    a->kind=u16(p+0x2e);a->resource=p[0x22];a->frame=u16(p+0x34);a->next_frame=u16(p+0x36);a->layer=u16(p+0x38);
    a->render_mode=p[0x23];a->render_flags=u32(p+0x54);memcpy(a->position,p,12);memcpy(a->rotation,p+0x70,8);
    memcpy(a->scale,p+0x3a,6);a->cache_cell=u16(p+0x46);a->palette_override=p[0x1c];a->palette_loaded=p[0x1d];a->clut_slot=p[0x1e];
    a->y_offset=(int16_t)u16(p+0x26);a->animation_fraction=u32(p+0x4c);
}
static double cosine(const SceneEngineView *v,int angle){return v->sine[angle&4095]/4096.0;}
static double sine(const SceneEngineView *v,int angle){return v->sine[(angle-1024)&4095]/4096.0;}
void scene_world_pose(const SceneEngineView *v,const SceneActor *a,SceneActorPose *pose)
{
    const unsigned char *layer,*entries;const SceneTrackCell *track,*cell,*pivot;
    int rows,col,angle;double x,z,local_x,local_z,c,s,phi,radius;
    memset(pose,0,sizeof(*pose));
    if(a->render_flags&0x40000000u){pose->flags=2;return;}
    if(a->layer>=(uint8_t)v->map->layer_count_186 || !v->tracks[a->layer])return;
    layer=(const unsigned char *)v->map->layers_74+a->layer*16;entries=layer+6+(int16_t)u16(layer+6);
    require(entries,2);if(!entries[0] || entries[1]>=32)return;rows=v->map->lane_rows_104[entries[1]];
    col=(int16_t)(a->position[0]>>16)>>7;if(col<0)col=0;if(col>=rows)return;
    track=v->tracks[a->layer];cell=track+col;require(cell,sizeof(*cell));
    local_x=a->position[2]/65536.0;local_z=a->position[0]/65536.0-cell->pivot*128;
    angle=-cell->angle08;c=cosine(v,angle);s=sine(v,angle);
    pose->track_basis_q12[0]=(int32_t)(c*4096);pose->track_basis_q12[2]=(int32_t)(s*4096);
    pose->track_basis_q12[4]=4096;pose->track_basis_q12[6]=(int32_t)(-s*4096);pose->track_basis_q12[8]=(int32_t)(c*4096);
    if(!cell->curve){x=cell->x/4096.0+c*local_x+s*local_z;z=cell->z/4096.0-s*local_x+c*local_z;}
    else {
        if(cell->pivot>=rows)return;pivot=track+cell->pivot;angle=-cell->angle0a;c=cosine(v,angle);s=sine(v,angle);
        /* World factoring of 24BB0, with native authored track cells and
         * native trigonometry. Fractional native coordinates are retained;
         * classic instead narrows them to integer WORD inputs first. */
        if(cell->curve==1){
            phi=angle+local_z/2-1024;radius=1304-local_x;
            x=pivot->x/4096.0+c*1304+sine(v,(int)phi)*radius;
            z=pivot->z/4096.0-s*1304+cosine(v,(int)phi)*radius;
        }else{
            phi=angle-local_z/2+1024;radius=local_x+1304;
            x=pivot->x/4096.0-c*1304+sine(v,(int)phi)*radius;
            z=pivot->z/4096.0+s*1304+cosine(v,(int)phi)*radius;
        }
    }
    pose->world[0]=(float)x;pose->world[1]=a->position[1]/65536.0f;pose->world[2]=(float)z;pose->flags=1;
}
static void sprite_parts(const SceneEngineView *v,SceneActor *a,uint32_t actor,Array *parts,int16_t y_offset,Array *origins,uint32_t owner_kind,uint32_t resource_limit)
{
    const ActorResource *r;const unsigned char *file,*base,*s,*end;uint32_t descriptor,count,k,cell,code;int originx,originy;
    if(a->resource>=resource_limit || a->render_mode==4 || a->render_mode==7)return;
    r=&v->resources[a->resource];if(!r->references || a->frame>r->entry_count || !a->frame)return;
    file=(const unsigned char *)r->references+4*(r->entry_count+1);base=file+4;end=file+r->file_length;
    require(file,r->file_length);if(r->file_length<8+4*a->frame)return;
    descriptor=u32(base+4*a->frame);if(!descriptor || (descriptor>>8)>r->file_length-4)return;
    s=base+(descriptor>>8);if(s+2>end)return;count=*s++;
    s+=1+(int8_t)*s*6; /* existing sprite driver skips bound records */
    if(s<file || s+7>end)return;s+=4;
    originx=(int8_t)*s++;originy=(int8_t)*s++;code=*s++;cell=a->cache_cell;
    if(origins){SceneSpriteOrigin origin;origin.owner_kind=owner_kind;origin.owner=actor;origin.resource=a->resource;origin.frame=a->frame;
        origin.origin[0]=originx;origin.origin[1]=originy;origin.part_count=count;push(origins,&origin,1);}
    if(cell==65535 || a->clut_slot>=32 || !(v->palette_cache.assigned_mask&(1u<<a->clut_slot)))return;a->first_part=parts->n;
    for(k=0;k<count;k++){
        SceneSpritePart p;uint32_t row=cell>>4,t,more=code&128;int size,w,h,u,vv,x,y;
        if(row>=256 || s+4>end)break;t=v->cell_order[cell&15];
        vv=((t>>1)+row*2)<<4;u=((t&1)+(cell>>8)*2)<<4;
        if(more){u+=(code&15)*8;vv+=(code>>1)&56;}
        size=(int8_t)*s++;w=(size&15)*8;h=(size>>1)&~7;
        x=(a->render_flags&16)?-originx-(int8_t)*s*2:originx+(int8_t)*s*2;s++;
        y=originy+(int8_t)*s++*2;
        if(a->render_mode==5 && (a->render_flags&0x40000))y+=y_offset;
        memset(&p,0,sizeof(p));p.actor=actor;p.index=k;
        p.left=x;p.right=x+((a->render_flags&16)?-w:w);p.top=y;p.bottom=y+h;
        p.material.uv[0]=(uint8_t)u|((uint16_t)(uint8_t)vv<<8);
        p.material.uv[1]=(uint8_t)(u+w-1)|((uint16_t)(uint8_t)vv<<8);
        p.material.uv[2]=(uint8_t)u|((uint16_t)(uint8_t)(vv+h-1)<<8);
        p.material.uv[3]=(uint8_t)(u+w-1)|((uint16_t)(uint8_t)(vv+h-1)<<8);
        p.material.tpage=v->sprite_cells[row*6+1]|((a->render_flags&3)<<5);
        p.material.clut=(uint16_t)(((a->clut_slot+0xe0)<<6)|0x30);p.material.flags=(a->render_flags&4)?1:0;
        p.draw_paths=1;
        if(a->render_flags&8){
            p.draw_paths|=2;p.secondary_material=p.material;
            p.secondary_material.tpage=v->sprite_cells[row*6+1];p.secondary_material.flags=1;
            if(a->render_mode==5 && (a->render_flags&0x40000))p.secondary_y_offset=-y_offset;
        }
        p.cache_cell=cell;p.header=code;push(parts,&p,1);a->part_count++;
        code=*s++;if(!(code&128))cell=v->sprite_cells[row*6+2+t];
    }
}
/* Ordinary ENG1 assemblies share the retained ANIMPSX layout, not ENG3's
 * track/pose semantics. The extra ENG1 ground-plane pass is not resolved here. */
void scene_eng1_parts(const SceneEng1View *e,SceneActor *a,uint32_t actor,SceneSpritePart **out,uint32_t *count)
{
    SceneEngineView v;Array parts={*out,*count,sizeof(SceneSpritePart)};uint32_t i;
    if(a->render_mode!=0)return;
    memset(&v,0,sizeof(v));v.resources=e->resources;v.sprite_cells=e->sprite_cells;v.cell_order=e->cell_order;v.palette_cache=e->palette_cache;
    sprite_parts(&v,a,actor,&parts,0,NULL,0,81);
    for(i=*count;i<parts.n;i++){SceneSpritePart *p=(SceneSpritePart *)parts.p+i;p->draw_paths=1;memset(&p->secondary_material,0,sizeof(p->secondary_material));p->secondary_y_offset=0;}
    *out=parts.p;*count=parts.n;
}
void scene_eng1_draw_parts(const SceneEng1View *e,SceneActor *a,uint32_t actor,SceneSpritePart **out,uint32_t *count,int16_t y_offset,uint32_t path)
{
    SceneEngineView v;Array parts={*out,*count,sizeof(SceneSpritePart)};uint32_t i;
    if(path!=2 && a->render_mode!=5)return;
    memset(&v,0,sizeof(v));v.resources=e->resources;v.sprite_cells=e->sprite_cells;v.cell_order=e->cell_order;v.palette_cache=e->palette_cache;
    sprite_parts(&v,a,actor,&parts,path==2?0:y_offset,NULL,0,81);
    for(i=*count;i<parts.n;i++){
        SceneSpritePart *p=(SceneSpritePart *)parts.p+i;p->draw_paths=path==2?2:1;
        /* Original ENG1 30985/30C49 read row+2 (72882), independently
         * verified against the oracle. Source30790/30A20's +0 is a separate
         * canonical bug, reported to sh1; never copy its wrong page here. */
        p->material.tpage=e->sprite_cells[(p->cache_cell>>4)*6+1]|(path==2?0:(a->render_flags&3)<<5);
        if(path==2)p->material.flags=1;
        memset(&p->secondary_material,0,sizeof(p->secondary_material));p->secondary_y_offset=0;
    }
    *out=parts.p;*count=parts.n;
}
static int32_t morph_component(int32_t a,int32_t b,uint32_t t)
{
    int32_t product=(int32_t)((uint32_t)(b-a)*t);
    return (int32_t)((uint32_t)a+(uint32_t)(product>>8));
}
static void object_instances(const Array *actors,const SceneAssets *assets,Array *instances,Array *morph,uint32_t owner_flags)
{
    uint32_t nb,np,i,j,k;const SceneObjectBlock *blocks=scene_section(assets,SCENE_OBJECT_BLOCKS,sizeof(SceneObjectBlock),&nb);
    const uint32_t *points=scene_section(assets,SCENE_OBJECT_POINTS,4,&np);const SceneActor *all=actors->p;
    for(i=0;i<actors->n;i++){
        const SceneActor *a=&all[i];SceneObjectInstance in;
        if(a->resource || !a->shape_id)continue;memset(&in,0,sizeof(in));in.actor=i;in.shape=a->frame;in.next_shape=a->next_frame;
        in.fraction=a->animation_fraction;in.first_point=morph->n;in.flags=1;
        if(a->render_mode==3 && in.fraction)in.flags|=2;
        if(a->render_mode==2 || a->render_mode==5 || a->render_mode==6)in.flags=4;
        in.flags|=owner_flags;
        for(j=0;j<nb;j++)if(blocks[j].shape==in.shape){
            const SceneObjectBlock *b=&blocks[j],*next=NULL;
            for(k=0;k<nb;k++)if(blocks[k].shape==in.next_shape && blocks[k].index==b->index){next=&blocks[k];break;}
            for(k=0;k<b->point_count;k++){
                uint32_t va=points[b->first_point+k],vb=va;SceneMorphPoint p;int32_t x,y,z,packed;
                if(in.flags&2){if(!next || next->point_count!=b->point_count){in.flags&=~1u;continue;}vb=points[next->first_point+k];}
                x=morph_component((int16_t)(va>>8),(int16_t)(vb>>8),(in.flags&2)?in.fraction:0);
                y=morph_component((int8_t)(va>>24),(int8_t)(vb>>24),(in.flags&2)?in.fraction:0);
                z=morph_component((int8_t)va,(int8_t)vb,(in.flags&2)?in.fraction:0);
                /* 24420 packs X+Y<<16 before WORD extraction; retain carry. 24280
                 * (mode 0, or 24420 with fraction 0) reads WORDs of v>>8: no carry
                 * (lane e3obj: host GTE trace, L10 t311 V=(-28,-28,0) not -29). */
                packed=(in.flags&2)?(int32_t)((uint32_t)x+((uint32_t)y<<16)):(int32_t)(((uint32_t)x&0xffffu)|((uint32_t)y<<16));
                p.block=b->index;p.index=k;p.xyz[0]=(int16_t)packed;p.xyz[1]=(int16_t)(packed>>16);p.xyz[2]=(int16_t)z;push(morph,&p,1);
            }
        }
        in.point_count=morph->n-in.first_point;push(instances,&in,1);
    }
}
SceneSnapshot *scene_extract_tick(const SceneEngineView *v,const SceneHostView *host,const SceneAssets *assets,uint32_t tick)
{
    Build b=begin(SCENE_TICK,assets->level,assets->epoch);SceneCamera c;SceneEffects fx;uint32_t pool,slot;
    Array actors={0,0,sizeof(SceneActor)},parts={0,0,sizeof(SceneSpritePart)},poses={0,0,sizeof(SceneActorPose)};
    Array submissions={0,0,sizeof(SceneSubmission)},submission_parts={0,0,sizeof(SceneSpritePart)};SceneResource resources[10];
    Array morph={0,0,sizeof(SceneMorphPoint)},instances={0,0,sizeof(SceneObjectInstance)},preposes={0,0,sizeof(SceneActorPose)};
    Array render_info={0,0,sizeof(SceneActorRenderInfo)};
    Array origins={0,0,sizeof(SceneSpriteOrigin)},preactors={0,0,sizeof(SceneActor)},preparts={0,0,sizeof(SceneSpritePart)};
    memset(&c,0,sizeof(c));memcpy(c.view,v->view,36);memcpy(c.follow,v->follow,12);
    c.height=v->height;c.active_layer=v->layer;c.center_x=host->center_x;c.center_y=host->center_y;c.focal=host->focal;c.width=320;c.height_pixels=240;
    b.s->tick=tick;b.s->assets_id_lo=assets->assets_id_lo;b.s->assets_id_hi=assets->assets_id_hi;
    b.s->epoch=host->scene_epoch;
    b.s->coverage=SCENE_HAS_STATIC|SCENE_HAS_CAMERA|SCENE_HAS_ACTORS|SCENE_HAS_HOST_TEXTURES|SCENE_IDENTITY_SAMPLED|
        SCENE_OBJECT_FIRST_BLOCK_ONLY|SCENE_OVERLAYS_UNEXTRACTED|SCENE_SKY_UNEXTRACTED|SCENE_EFFECTS_PARTIAL;
    section(&b,SCENE_CAMERA,&c,1,sizeof(c));
    section(&b,SCENE_RANGES,v->ranges,(uint8_t)v->map->layer_count_186,sizeof(SceneRange));
    for(pool=0;pool<3;pool++){
        require(v->pools[pool],v->limits[pool]*v->strides[pool]);
        for(slot=0;slot<v->limits[pool];slot++){
            const unsigned char *p=v->pools[pool]+slot*v->strides[pool];SceneActorPose pose;
            SceneActor a;if(!u16(p+0x2e))continue;scene_read_actor(p,pool,slot,&a);
            {SceneActorRenderInfo info;info.actor=actors.n;info.screen[0]=(int16_t)u16(p+12);info.screen[1]=(int16_t)u16(p+14);info.native_depth=(int16_t)u16(p+16);
                info.simulation_flags=u32(p+0x50);info.status=p[0x1f];info.shade_scale=u16(p+0x4a);info.shade_weight=p[0x24];push(&render_info,&info,1);}
            scene_world_pose(v,&a,&pose);pose.actor=actors.n;push(&poses,&pose,1);
            if(!a.resource && a.frame<=(uint8_t)v->map->shape_count_188)a.shape_id=a.frame;
            sprite_parts(v,&a,actors.n,&parts,(int16_t)u16(p+0x26),&origins,0,10);push(&actors,&a,1);
        }
    }
    if(parts.n)b.s->coverage|=SCENE_HAS_SPRITE_PARTS;
    object_instances(&actors,assets,&instances,&morph,0);
    for(slot=0;slot<host->pre_actor_count;slot++){
        SceneActorPose pose;SceneActor a=host->pre_actors[slot];uint32_t k;
        scene_world_pose(v,&a,&pose);pose.actor=slot;push(&preposes,&pose,1);
        if(!a.resource && a.frame<=(uint8_t)v->map->shape_count_188)a.shape_id=a.frame;
        /* Retain submitted frame/pose, resolving its cache from current
         * engine-owned frame references, never the final animation frame. */
        if(a.resource<10 && v->resources[a.resource].references && a.frame<=v->resources[a.resource].entry_count){
            const short *ref=v->resources[a.resource].references[a.frame];uint16_t own=host->pre_actors[slot].cache_cell;
            /* An owner released after its draw (e.g. retired this tick) leaves
             * the use count at 0 while b_02 still names the cell it drew:
             * 02DC0 reuses a loaded 0x46 cell, so a matching pre-movement
             * cell is the drawn one (lane e3geo). */
            a.cache_cell=ref[0] || (own!=65535 && (uint16_t)ref[1]==own)?(uint16_t)ref[1]:65535;
            /* The frame changed before the draw (0x46 still names the previous
             * frame's cell), 03CD0 decoded it in this dispatch's 08B20 and the
             * owner was released afterwards:
             * 03CD0 stores b_02 only after the decode returns, so a b_02 that
             * differs from the pre-movement copy is this decode's head (L2
             * dummy breaking, tick 1759). The texture producer still decides
             * whether those cells hold the frame (lane e3own). */
            if(!ref[0] && host->pre_links && host->pre_links[slot]!=(uint16_t)ref[1] && (uint16_t)ref[1]!=65535)a.cache_cell=(uint16_t)ref[1];
        }
        for(k=0;k<host->submission_count;k++){
            const SceneActor *draw=&host->submissions[k].state;
            if(draw->pool==a.pool && draw->slot==a.slot && draw->resource==a.resource && draw->frame==a.frame){
                a.cache_cell=draw->cache_cell;a.clut_slot=draw->clut_slot;a.palette_loaded=draw->palette_loaded;break;
            }
        }
        if(a.clut_slot==255){const SceneActor *final=actors.p;for(k=0;k<actors.n;k++)if(final[k].pool==a.pool && final[k].slot==a.slot && final[k].resource==a.resource){a.clut_slot=final[k].clut_slot;break;}}
        a.first_part=preparts.n;a.part_count=0;sprite_parts(v,&a,slot,&preparts,0,&origins,1,10);push(&preactors,&a,1);
    }
    object_instances(&preactors,assets,&instances,&morph,8);
    for(slot=0;slot<host->submission_count;slot++){
        SceneSubmission s=host->submissions[slot];SceneActor a=s.state;uint32_t k;
        const SceneActor *all=actors.p;
        for(k=0;k<actors.n;k++)if(all[k].pool==a.pool && all[k].slot==a.slot){s.owner_actor=k;break;}
        a.first_part=0;a.part_count=0;s.first_part=submission_parts.n;
        sprite_parts(v,&a,slot,&submission_parts,(int16_t)s.model_y_offset,&origins,2,10);s.part_count=a.part_count;
        {SceneSpritePart *all_parts=submission_parts.p;for(k=s.first_part;k<submission_parts.n;k++){
            SceneSpritePart *part=&all_parts[k];
            if(s.draw_path==2){
                part->material.tpage=v->sprite_cells[(part->cache_cell>>4)*6+1];part->material.flags=1;
                if(a.render_mode==5 && (a.render_flags&0x40000)){part->top-=s.model_y_offset;part->bottom-=s.model_y_offset;}
                part->secondary_y_offset=0;part->draw_paths=2;
            }
            else part->draw_paths=1;
        }}
        s.state=a;push(&submissions,&s,1);
    }
    array_section(&b,SCENE_ACTORS,&actors);array_section(&b,SCENE_SPRITE_PARTS,&parts);
    array_section(&b,SCENE_ACTOR_POSES,&poses);array_section(&b,SCENE_SUBMISSIONS,&submissions);
    array_section(&b,SCENE_SUBMISSION_PARTS,&submission_parts);
    array_section(&b,SCENE_OBJECT_INSTANCES,&instances);array_section(&b,SCENE_MORPH_POINTS,&morph);
    array_section(&b,SCENE_PREMOVE_ACTORS,&preactors);array_section(&b,SCENE_PREMOVE_POSES,&preposes);
    array_section(&b,SCENE_PREMOVE_PARTS,&preparts);array_section(&b,SCENE_SPRITE_ORIGINS,&origins);
    section(&b,SCENE_PREMOVE_RENDER_INFO,host->pre_render_info,host->pre_actor_count,sizeof(SceneActorRenderInfo));
    array_section(&b,SCENE_ACTOR_RENDER_INFO,&render_info);
    if(host->effective){section(&b,SCENE_EFFECTIVE_CAMERA,host->effective,1,sizeof(SceneEffectiveCamera));b.s->coverage|=SCENE_HAS_EFFECTIVE_CAMERA;}
    b.s->coverage|=SCENE_HAS_WORLD_POSES;if(host->submission_count)b.s->coverage|=SCENE_HAS_SUBMISSIONS;
    b.s->coverage|=SCENE_HAS_OBJECT_BLOCKS;b.s->coverage&=~SCENE_OBJECT_FIRST_BLOCK_ONLY;
    section(&b,SCENE_OVERLAY_ITEMS,host->overlays,host->overlay_count,sizeof(SceneOverlayItem));
    if(host->backdrop)section(&b,SCENE_BACKDROP_STATE,host->backdrop,1,sizeof(SceneBackdropState));
    section(&b,SCENE_SPRITE_PROJECTION,&host->sprite_projection,1,sizeof(SceneSpriteProjection));
    section(&b,SCENE_EPOCH,&host->epoch,1,sizeof(SceneEpoch));
    if(host->overlay_count){b.s->coverage|=SCENE_HAS_OVERLAYS;b.s->coverage&=~(SCENE_OVERLAYS_UNEXTRACTED|SCENE_SKY_UNEXTRACTED);}
    for(slot=0;slot<10;slot++){
        const ActorResource *r=&v->resources[slot];SceneResource *s=&resources[slot];
        s->id=slot;s->entry_count=r->entry_count;s->file_length=r->file_length;s->residency=r->residency_state;s->loaded=r->references!=NULL;
    }
    section(&b,SCENE_RESOURCES,resources,10,sizeof(SceneResource));section(&b,SCENE_COLORS,v->colors,512,4);
    section(&b,SCENE_VRAM,host->vram,host->vram_bytes,1);
    {
        uint32_t count;const SceneTextureValidity *validity=scene_producer_regions(host->scene_epoch,&count);
        section(&b,SCENE_TEXTURE_VALIDITY,validity,count,sizeof(*validity));
    }
    section(&b,SCENE_PALETTE_CACHE,&v->palette_cache,1,sizeof(ScenePaletteCache));section(&b,SCENE_PALETTE_RGB,host->palette,768,1);
    section(&b,SCENE_CLUT_REMAP,host->remap,31*256,1);section(&b,SCENE_SHADE_LUT,host->shade,65536,1);
    section(&b,SCENE_BLEND_LUTS,host->blends,4*65536,1);
    fx.engine_colour=v->colour;fx.hidden=v->hidden;fx.shade_level=host->shade_level;fx.flags=(host->shade_known?1:0)|v->effect_flags;
    section(&b,SCENE_EFFECTS,&fx,1,sizeof(fx));section(&b,SCENE_OVERLAYS,NULL,0,sizeof(SceneOverlay));
    section(&b,SCENE_HUD_STATE,v->hud,1,sizeof(HudCells));return b.s;
}
