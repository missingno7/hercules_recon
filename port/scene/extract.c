/* Data readers only. No engine function is invoked. Geometry stays in the
 * engine's decoded track/model coordinate system; do not rebuild tracks here. */
#include "scene_internal.h"
#include <windows.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
typedef struct Array { void *p; uint32_t n, stride; } Array;
static void fail(const char *s){fprintf(stderr,"L2 scene: %s\n",s);exit(2);}
static int readable(const void *p,size_t n)
{
    uintptr_t at=(uintptr_t)p,end=at+n;MEMORY_BASIC_INFORMATION m;
    if(!at || end<at)return 0;
    while(at<end){
        uintptr_t next;
        if(!VirtualQuery((void *)at,&m,sizeof(m)) || m.State!=MEM_COMMIT ||
           (m.Protect&(PAGE_NOACCESS|PAGE_GUARD)))return 0;
        next=(uintptr_t)m.BaseAddress+m.RegionSize;if(next<=at)return 0;at=next;
    }return 1;
}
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
    }
    array_section(&b,SCENE_MESHES,&meshes);array_section(&b,SCENE_PACKED_POINTS,&points);
    array_section(&b,SCENE_FACES,&faces);array_section(&b,SCENE_MATERIALS,&materials);
    array_section(&b,SCENE_LANES,&lanes);array_section(&b,SCENE_LANE_WORDS,&words);
    array_section(&b,SCENE_LAYERS,&layers);array_section(&b,SCENE_LAYER_STREAMS,&streams);
    array_section(&b,SCENE_TRACK_CELLS,&tracks);array_section(&b,SCENE_OBJECT_SHAPES,&objects);
    array_section(&b,SCENE_OBJECT_POINTS,&opoints);section(&b,SCENE_SINE,v->sine,4096,2);
    section(&b,SCENE_CELL_ATTRIBUTES,m->cell_flags_7c,maxattr+1,4);
    for(i=0;i<=maxattr;i++){uint32_t shade=u16(m->cell_flags_7c+2*i+1)>>4;if(shade>maxshade)maxshade=shade;}
    section(&b,SCENE_CELL_SHADES,m->shades_78,maxshade+1,4);
    b.s->coverage=SCENE_HAS_STATIC|SCENE_OBJECT_FIRST_BLOCK_ONLY;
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
static void sprite_parts(const SceneEngineView *v,SceneActor *a,uint32_t actor,Array *parts,int16_t y_offset)
{
    const ActorResource *r;const unsigned char *file,*base,*s,*end;uint32_t descriptor,count,k,cell,code;int originx,originy;
    if(a->resource>=10 || a->render_mode==4 || a->render_mode==7)return;
    r=&v->resources[a->resource];if(!r->references || a->frame>r->entry_count || !a->frame)return;
    file=(const unsigned char *)r->references+4*(r->entry_count+1);base=file+4;end=file+r->file_length;
    require(file,r->file_length);if(r->file_length<8+4*a->frame)return;
    descriptor=u32(base+4*a->frame);if(!descriptor || (descriptor>>8)>r->file_length-4)return;
    s=base+(descriptor>>8);if(s+2>end)return;count=*s++;
    s+=1+(int8_t)*s*6; /* existing sprite driver skips bound records */
    if(s<file || s+7>end)return;s+=4;
    originx=(int8_t)*s++;originy=(int8_t)*s++;code=*s++;cell=a->cache_cell;
    if(cell==65535)return;a->first_part=parts->n;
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
SceneSnapshot *scene_extract_tick(const SceneEngineView *v,const SceneHostView *host,const SceneAssets *assets,uint32_t tick)
{
    Build b=begin(SCENE_TICK,assets->level,assets->epoch);SceneCamera c;SceneEffects fx;uint32_t pool,slot;
    Array actors={0,0,sizeof(SceneActor)},parts={0,0,sizeof(SceneSpritePart)};SceneResource resources[10];
    memset(&c,0,sizeof(c));memcpy(c.view,v->view,36);memcpy(c.follow,v->follow,12);
    c.height=v->height;c.active_layer=v->layer;c.center_x=host->center_x;c.center_y=host->center_y;c.focal=host->focal;c.width=320;c.height_pixels=240;
    b.s->tick=tick;b.s->assets_id_lo=assets->assets_id_lo;b.s->assets_id_hi=assets->assets_id_hi;
    b.s->coverage=SCENE_HAS_STATIC|SCENE_HAS_CAMERA|SCENE_HAS_ACTORS|SCENE_HAS_HOST_TEXTURES|SCENE_IDENTITY_SAMPLED|
        SCENE_OBJECT_FIRST_BLOCK_ONLY|SCENE_OVERLAYS_UNEXTRACTED|SCENE_SKY_UNEXTRACTED|SCENE_EFFECTS_PARTIAL;
    section(&b,SCENE_CAMERA,&c,1,sizeof(c));
    section(&b,SCENE_RANGES,v->ranges,(uint8_t)v->map->layer_count_186,sizeof(SceneRange));
    for(pool=0;pool<3;pool++){
        require(v->pools[pool],v->limits[pool]*v->strides[pool]);
        for(slot=0;slot<v->limits[pool];slot++){
            const unsigned char *p=v->pools[pool]+slot*v->strides[pool];Identity *id=&identities[pool][slot];
            SceneActor a;uint32_t kind=u16(p+0x2e);if(!kind){id->live=0;continue;}
            if(!id->live || id->kind!=kind || id->resource!=p[0x22])id->generation++;
            id->kind=(uint16_t)kind;id->resource=p[0x22];id->live=1;memset(&a,0,sizeof(a));
            a.pool=pool;a.slot=slot;a.generation=id->generation;a.flags=SCENE_IDENTITY_SAMPLED;
            a.kind=kind;a.resource=p[0x22];a.frame=u16(p+0x34);a.next_frame=u16(p+0x36);a.layer=u16(p+0x38);
            a.render_mode=p[0x23];a.render_flags=u32(p+0x54);memcpy(a.position,p,12);memcpy(a.rotation,p+0x70,8);
            /* +0x78 is translation in renderer scratch g_2dfa0, but stores
             * self-position pointers in ordinary pooled actors. Do not copy
             * this union as a numeric pose or leak process addresses. */
            memcpy(a.scale,p+0x3a,6);a.cache_cell=u16(p+0x46);
            a.palette_override=p[0x1c];a.palette_loaded=p[0x1d];a.clut_slot=p[0x1e];
            a.animation_fraction=u32(p+0x4c);
            if(!a.resource && a.frame<=(uint8_t)v->map->shape_count_188)a.shape_id=a.frame;
            sprite_parts(v,&a,actors.n,&parts,(int16_t)u16(p+0x26));push(&actors,&a,1);
        }
    }
    if(parts.n)b.s->coverage|=SCENE_HAS_SPRITE_PARTS;
    array_section(&b,SCENE_ACTORS,&actors);array_section(&b,SCENE_SPRITE_PARTS,&parts);
    for(slot=0;slot<10;slot++){
        const ActorResource *r=&v->resources[slot];SceneResource *s=&resources[slot];
        s->id=slot;s->entry_count=r->entry_count;s->file_length=r->file_length;s->residency=r->residency_state;s->loaded=r->references!=NULL;
    }
    section(&b,SCENE_RESOURCES,resources,10,sizeof(SceneResource));section(&b,SCENE_COLORS,v->colors,512,4);
    section(&b,SCENE_VRAM,host->vram,host->vram_bytes,1);section(&b,SCENE_PALETTE_RGB,host->palette,768,1);
    section(&b,SCENE_CLUT_REMAP,host->remap,31*256,1);section(&b,SCENE_SHADE_LUT,host->shade,65536,1);
    section(&b,SCENE_BLEND_LUTS,host->blends,4*65536,1);
    fx.engine_colour=v->colour;fx.hidden=v->hidden;fx.shade_level=host->shade_level;fx.flags=host->shade_known?1:0;
    section(&b,SCENE_EFFECTS,&fx,1,sizeof(fx));section(&b,SCENE_OVERLAYS,NULL,0,sizeof(SceneOverlay));
    section(&b,SCENE_HUD_STATE,v->hud,1,sizeof(HudCells));return b.s;
}
