/* Completed-state ENG1 reader. It copies decoded meshes and retained cells;
 * it does not traverse the renderer, project, interpret animation or read files. */
#include "scene_internal.h"
#include "producer.h"
#include "eng1_backdrop.h"
#include "eng1_objects.h"
#include <windows.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
typedef struct EArray {void *p;uint32_t n,stride;} EArray;
typedef struct EIdentity {uint32_t generation;uint16_t kind;uint8_t resource,live;} EIdentity;
static EIdentity identities[3][4096];static unsigned char partners[4096];
static uint32_t identity_epoch;
static void fail(const char *s){fprintf(stderr,"ENG1 scene: %s\n",s);exit(2);}
static void require(const void *p,size_t n)
{
    uintptr_t at=(uintptr_t)p,end=at+n;
    if(!n)return;if(!at||end<at)fail("decoded address overflow");
    if(!scene_mapped(p,n))fail("unreadable decoded state");
}
static uint16_t u16(const void *p){uint16_t v;require(p,2);memcpy(&v,p,2);return v;}
static uint32_t u32(const void *p){uint32_t v;require(p,4);memcpy(&v,p,4);return v;}
static void push(EArray *a,const void *p,uint32_t n)
{
    size_t bytes=(size_t)n*a->stride;if(n>1048576||a->n>1048576-n)fail("decoded array extent");require(p,bytes);
    a->p=realloc(a->p,(size_t)(a->n+n)*a->stride);if(bytes&&!a->p)fail("allocation");
    if(bytes)memcpy((unsigned char *)a->p+(size_t)a->n*a->stride,p,bytes);a->n+=n;
}
static SceneSnapshot *begin(uint32_t kind,uint32_t level,uint32_t epoch)
{
    SceneSnapshot *s=calloc(1,sizeof(*s));if(!s)fail("allocation");memcpy(s->magic,"HSC2",4);s->version=SCENE_VERSION;s->bytes=sizeof(*s);
    s->kind=kind;s->engine=1;s->level=level;s->epoch=epoch;return s;
}
static void section(SceneSnapshot **out,uint32_t kind,const void *p,uint32_t n,uint32_t stride)
{
    SceneSnapshot *s=*out;uint32_t at=(s->bytes+3)&~3u;uint64_t end=at+(uint64_t)n*stride;SceneSection *d;
    if(s->section_count==SCENE_MAX_SECTIONS||end>64*1024*1024)fail("blob extent");require(p,(size_t)n*stride);
    s=realloc(s,(size_t)end);if(!s)fail("allocation");memset((unsigned char *)s+s->bytes,0,at-s->bytes);
    if(n)memcpy((unsigned char *)s+at,p,(size_t)n*stride);s->bytes=(uint32_t)end;d=&s->sections[s->section_count++];
    d->kind=kind;d->offset=at;d->count=n;d->stride=stride;d->bytes=n*stride;*out=s;
}
static void array(SceneSnapshot **s,uint32_t kind,EArray *a){section(s,kind,a->p,a->n,a->stride);free(a->p);}
SceneAssets *scene_eng1_assets(const SceneEng1View *v,uint32_t level,uint32_t epoch)
{
    SceneAssets *s=begin(SCENE_ASSETS,level,epoch);uint32_t i,k;uint64_t h=UINT64_C(14695981039346656037);
    EArray meshes={0,0,sizeof(SceneMesh)},points={0,0,4},faces={0,0,sizeof(SceneMeshFace)},mats={0,0,sizeof(SceneMaterial)};
    EArray selectors={0,0,2};
    if(v->mesh_count>1024)fail("mesh directory count");
    for(i=1;i<=v->mesh_count;i++){
        const unsigned char *entry=v->meshes+(i-1)*4,*p=entry+4*(int16_t)u16(entry);SceneMesh m;
        require(p,4);memset(&m,0,sizeof(m));m.id=i;m.first_point=points.n;m.point_count=p[2];m.first_face=faces.n;m.face_count=p[2]?p[3]:0;
        push(&selectors,p,1);
        if(m.point_count>64)fail("mesh vertex index extent");push(&points,p+4,m.point_count);
        for(k=0;k<m.face_count;k++){
            const unsigned char *f=p+8+m.point_count*4+k*8;SceneMeshFace face;SceneMaterial mat;uint32_t j;
            memset(&mat,0,sizeof(mat));face.topology=u32(f);face.material_word=u32(f+4);face.material=mats.n;
            for(j=0;j<4;j++){face.vertex[j]=(uint8_t)((face.topology>>(j*6))&63);if(face.vertex[j]>=m.point_count)fail("face index");}
            mat.flags=((face.topology>>29)&1)|((face.topology>>30)&2);
            if(mat.flags&2){for(j=0;j<4;j++)mat.uv[j]=(uint16_t)(face.material_word|0xff00u);mat.tpage=0x9c;}
            else{const unsigned char *uv=v->uvs+(face.material_word&65535);uint32_t a=u32(uv),b=u32(uv+4),c=u32(uv+8);
                mat.uv[0]=(uint16_t)a;mat.uv[1]=(uint16_t)b;mat.uv[2]=(uint16_t)c;mat.uv[3]=(uint16_t)(c>>16);mat.clut=(uint16_t)(a>>16);mat.tpage=(uint16_t)(b>>16);}
            push(&faces,&face,1);push(&mats,&mat,1);
        }push(&meshes,&m,1);
    }
    array(&s,SCENE_MESHES,&meshes);array(&s,SCENE_PACKED_POINTS,&points);array(&s,SCENE_FACES,&faces);array(&s,SCENE_MATERIALS,&mats);
    array(&s,SCENE_ENG1_MESH_SELECTORS,&selectors);
    section(&s,SCENE_SINE,v->trig,4096,2);
    /* Every profile's 31540 consumes the same 70D28/70D2C/70D30 owners.
     * Unused entries that cannot satisfy 31540's own structure are kept as
     * unresolved shapes (eng1_objects.c), never interpreted further. */
    s=scene_eng1_object_assets(s,v);
    /* Content ID excludes header epoch and pointers. */
    for(i=sizeof(*s);i<s->bytes;i++){h^=((const unsigned char *)s)[i];h*=UINT64_C(1099511628211);}
    s->assets_id_lo=(uint32_t)h;s->assets_id_hi=(uint32_t)(h>>32);s->coverage=SCENE_HAS_STATIC;return s;
}
SceneSnapshot *scene_eng1_tick(const SceneEng1View *v,const SceneHostView *host,const SceneAssets *assets,uint32_t tick)
{
    SceneSnapshot *s=begin(SCENE_TICK,assets->level,host->scene_epoch);int layer,row,col;uint32_t pool,slot,nparts=0;int visit_rows[16][2];
    EArray cells={0,0,sizeof(SceneEng1Cell)},actors={0,0,sizeof(SceneActor)},info={0,0,sizeof(SceneActorRenderInfo)};
    EArray resident={0,0,sizeof(SceneEng1Cell)},windows={0,0,sizeof(SceneEng1RetainedRow)};
    EArray basis={0,0,sizeof(SceneEng1CellBasis)};
    EArray visits={0,0,sizeof(SceneEng1CellVisit)};
    EArray draws={0,0,sizeof(SceneSubmission)},draw_parts={0,0,sizeof(SceneSpritePart)};
    EArray notices={0,0,sizeof(SceneEng1Sprite)};
    SceneSpritePart *parts=NULL;SceneEffects fx;SceneCamera camera;
    s->tick=tick;s->assets_id_lo=assets->assets_id_lo;s->assets_id_hi=assets->assets_id_hi;
    if(identity_epoch!=s->epoch){memset(identities,0,sizeof(identities));identity_epoch=s->epoch;}
    s->coverage=SCENE_HAS_STATIC|SCENE_HAS_CAMERA|SCENE_HAS_ACTORS|SCENE_HAS_HOST_TEXTURES|SCENE_IDENTITY_SAMPLED|
        SCENE_OVERLAYS_UNEXTRACTED|SCENE_SKY_UNEXTRACTED|SCENE_EFFECTS_PARTIAL;
    if(v->state.group_count<0||v->state.group_count>16||v->state.width<=0||v->state.width>256)fail("retained row domain");
    /* Mode0: 2DA90 visits rows transform[6]+n (side0, n from0) and
     * transform[6]-n (side1, n from1) but publishes camera_x/64+-n (2DE9B..
     * 2DECF, truncating) with n its final loop index. When camera_x&63<32
     * the two centres differ by one row. n is the last visited row unless the
     * side ran to its end (n==end, end=ends[side]+side, ends=24 then n+2 of
     * the previous visited layer, 2DE94); a range break leaves only a row
     * outside the retained layer. Recover the visited interval from that. */
    {int ends[2]={24,24},q=v->camera_x/64,side;
        int exact=v->state.mode==0&&(int32_t)((uint32_t)v->camera_x-0x20u)>>6==v->state.transform[6];
        for(layer=15;layer>=0;layer--){
            visit_rows[layer][0]=v->bounds[layer][0];visit_rows[layer][1]=v->bounds[layer][1];
            if(!exact||layer>=v->state.group_count||v->bounds[layer][0]==-127)continue;
            for(side=0;side<2;side++){
                int n=side?q-v->bounds[layer][0]:v->bounds[layer][1]-q,last=n==ends[side]+side?n-1:n;
                visit_rows[layer][side?0:1]=side?v->state.transform[6]-(last<1?0:last):v->state.transform[6]+last;
                ends[side]=n+2;
            }
        }
    }
    for(layer=0;layer<v->state.group_count;layer++){
        int rows=v->row_counts[layer],start=v->row_starts[layer];
        if(rows<0||rows>16384)fail("retained row count");require(v->rows[layer],(size_t)rows*v->state.width*4);
        /* 2DA90 publishes the eligible row interval; -127 marks an unvisited
         * layer. Retain its selection rather than admitting other layers. */
        if(v->bounds[layer][0]==-127)continue;
        {SceneEng1RetainedRow w={layer,start,rows,v->state.width,v->bounds[layer][0],v->bounds[layer][1],v->heights[layer]};push(&windows,&w,1);}
        for(row=start;row<start+rows;row++){
            /* Respect authored empty-cell stop markers when privately widening
             * columns beyond the classic screen/depth approximation. */
            int left=0,right=v->state.width-1;
            if(v->state.mode==0){
                left=right=v->state.transform[7];
                if(left<0||left>=v->state.width)continue;
                for(col=left;col>=0;col--){uint32_t p=v->rows[layer][(row-start)*v->state.width+col];if(!(p&0x7fe)&&(p&0x80000000u))break;left=col;}
                for(col=right+1;col<v->state.width;col++){uint32_t p=v->rows[layer][(row-start)*v->state.width+col];if(!(p&0x7fe)&&(p&1))break;right=col;}
            }
            for(col=left;col<=right;col++){
                SceneEng1Cell c;const unsigned char *child,*entry;uint32_t packed=v->rows[layer][(row-start)*v->state.width+col],id=(packed>>1)&1023;
                if(!id)continue;if(id>v->mesh_count)fail("cell mesh id");memset(&c,0,sizeof(c));c.row=row;c.column=col;c.layer=layer;c.height=v->heights[layer];c.packed=packed;
                entry=v->cell_info+((packed>>11)&8191)*4;c.section_index=u16(entry);c.flags=u16(entry+2);child=v->sections+c.section_index*16;
                c.section_x=(int32_t)u32(child);c.section_z=(int32_t)u32(child+4);c.angles=u32(child+8);c.reference=u16(child+12);c.row_variant=u16(child+14);
                {SceneEng1CellBasis b;const unsigned char *ref=v->sections+c.reference*16;
                    b.row=row;b.column=col;b.layer=layer;b.reference_x=(int32_t)u32(ref);b.reference_z=(int32_t)u32(ref+4);b.corners=b.flags=0;
                    if(v->corners&&!(c.flags&8)){b.corners=u32(v->corners+(c.flags>>4)*4);b.flags=1;}push(&basis,&b,1);}
                push(&resident,&c,1);
                if(v->state.mode?row>=2&&row<=65:row>=visit_rows[layer][0]&&row<=visit_rows[layer][1])push(&cells,&c,1);
            }
        }
    }
    if(v->state.mode==1||v->state.mode==2){
        /* Original 2DA90 wraps the geometry row before lookup, but publishes
         * unwrapped bounds. Enumerate its static row/column selection from
         * retained owners, including the selector1 extra column increment.
         * Native projection stops are deliberately not replayed: the modern
         * frustum decides visibility. No emitter or engine service is called. */
        int ends[2]={32,32},side,n,rank=0;uint32_t nm=0,ns=0;
        const SceneMesh *meshes=scene_section(assets,SCENE_MESHES,sizeof(SceneMesh),&nm);
        const int16_t *selectors=scene_section(assets,SCENE_ENG1_MESH_SELECTORS,2,&ns);
        for(layer=1;layer>=0;layer--){
            if(layer>=v->state.group_count||v->bounds[layer][0]==-127)continue;
            for(side=0;side<2;side++){
                int begin=(v->state.mode==1?(side?17-2*layer:2*(8-layer)):0)+side;
                int end=ends[side]+side;
                for(n=begin;n<end;n++,rank++){
                    int32_t pre=(int32_t)((uint32_t)v->state.transform[6]+(side?0u-(uint32_t)n:(uint32_t)n));
                    int geometry_row=(pre&63)+2,cs,counter;
                    for(cs=0;cs<2;cs++)for(counter=cs;counter<16;counter++){
                        int column=v->state.transform[7]+(cs?counter:-counter),step=v->state.mode==1?-2:2;
                        int64_t at=(int64_t)(geometry_row-v->row_starts[layer])*v->state.width+column;
                        uint32_t packed,id,j;
                        if((uint32_t)(column+step)>=(uint32_t)v->state.width)break;
                        if(at<0||at>=(int64_t)v->row_counts[layer]*v->state.width)continue;
                        packed=v->rows[layer][at];id=(packed>>1)&1023;
                        if(!id){if(packed&(cs?1u:0x80000000u))break;continue;}
                        for(j=0;j<resident.n;j++){
                            const SceneEng1Cell *c=(SceneEng1Cell *)resident.p+j;
                            if(c->layer==layer&&(int64_t)(c->row-v->row_starts[layer])*v->state.width+c->column==at){
                                SceneEng1CellVisit visit={j,pre,geometry_row,column,(uint32_t)(rank*32+(cs?15+counter:counter))};
                                push(&visits,&visit,1);
                                if((c->row_variant>>14)&&id<=nm&&id<=ns&&meshes[id-1].point_count&&selectors[id-1]==1)counter++;
                                break;
                            }
                        }
                    }
                }
                ends[side]=n+2;
            }
        }
    }
    /* 05370 links an active-prefix owner's +60 partner (render flag
     * 0x800000) into the draw list. Partners of 0x8000 kinds live past the
     * alternate active prefix; give exactly those referenced slots identity. */
    if(v->partner_limit<v->limits[2]||v->partner_limit>4096)fail("alternate partner capacity");
    memset(partners,0,sizeof(partners));
    for(pool=0;pool<3;pool++)if(v->pools[pool]){
        require(v->pools[pool],v->limits[pool]*v->strides[pool]);
        for(slot=0;slot<v->limits[pool];slot++){
            const unsigned char *p=v->pools[pool]+slot*v->strides[pool];uintptr_t q,base=(uintptr_t)v->pools[2];
            if(!u16(p+0x2e)||!(u32(p+0x54)&0x800000u)||!base)continue;q=u32(p+0x60);
            if(q>=base+(uintptr_t)v->limits[2]*0x94&&q<base+(uintptr_t)v->partner_limit*0x94&&(q-base)%0x94==0)partners[(q-base)/0x94]=1;
        }
    }
    for(pool=0;pool<3;pool++){
        uint32_t limit=pool==2?v->partner_limit:v->limits[pool];
        if(v->limits[pool]>4096)fail("actor pool count");require(v->pools[pool],limit*v->strides[pool]);
        for(slot=limit;slot<4096;slot++)identities[pool][slot].live=0;
        for(slot=0;slot<limit;slot++){
            const unsigned char *p=v->pools[pool]+slot*v->strides[pool];SceneActor a;SceneActorRenderInfo r;EIdentity *id=&identities[pool][slot];uint16_t kind=u16(p+0x2e);
            if(!kind||(slot>=v->limits[pool]&&!partners[slot])){id->live=0;continue;}
            if(!id->live||id->kind!=kind||id->resource!=p[0x22]){if(id->generation==UINT32_MAX)fail("sampled identity exhausted");id->generation++;}
            id->kind=kind;id->resource=p[0x22];id->live=1;
            scene_read_actor(p,pool,slot,&a);a.generation=id->generation;a.first_part=nparts;a.part_count=0;
            scene_eng1_parts(v,&a,actors.n,&parts,&nparts);memset(&r,0,sizeof(r));r.actor=actors.n;
            r.screen[0]=(int16_t)u16(p+12);r.screen[1]=(int16_t)u16(p+14);r.native_depth=(int16_t)u16(p+16);
            r.simulation_flags=u32(p+0x50);r.status=p[0x1f];r.shade_scale=u16(p+0x4a);r.shade_weight=p[0x24];push(&info,&r,1);push(&actors,&a,1);
        }
    }
    for(slot=0;slot<host->submission_count;slot++){
        SceneSubmission d=host->submissions[slot];SceneActor a=d.state;uint32_t k,first=draw_parts.n;
        SceneActor *all=actors.p;
        if((d.flags&5)!=5 || d.native_depth<=0)continue;
        for(k=0;k<actors.n;k++)if(all[k].pool==a.pool && all[k].slot==a.slot && all[k].kind==a.kind){d.owner_actor=k;break;}
        if(k==actors.n)continue;
        a.generation=all[k].generation;a.first_part=0;a.part_count=0;
        scene_eng1_draw_parts(v,&a,k,(SceneSpritePart **)&draw_parts.p,&draw_parts.n,(int16_t)d.model_y_offset,d.draw_path);
        if(!a.part_count || a.part_count!=d.observed_parts){draw_parts.n=first;continue;}
        d.state=a;d.first_part=first;d.part_count=a.part_count;push(&draws,&d,1);
    }
    array(&s,SCENE_SUBMISSIONS,&draws);array(&s,SCENE_SUBMISSION_PARTS,&draw_parts);
    if(host->eng1_notified){
        for(slot=0;slot<host->eng1_sprite_count;slot++){
            SceneEng1Sprite n=host->eng1_sprites[slot];SceneActor *all=actors.p;uint32_t k;
            if((n.draw.flags&5)!=5)continue;
            if(n.group_parent!=UINT32_MAX){uint32_t p=n.group_parent>>16,index=n.group_parent&65535;
                for(k=0;k<actors.n;k++)if(all[k].pool==p&&all[k].slot==index)break;
                if(k==actors.n)continue;n.group_parent=k;n.draw.owner_actor=k;n.draw.state.generation=all[k].generation;
            }else{
                for(k=0;k<actors.n;k++)if(all[k].pool==n.draw.state.pool&&all[k].slot==n.draw.state.slot&&all[k].kind==n.draw.state.kind)break;
                if(k==actors.n)continue;n.draw.owner_actor=k;n.draw.state.generation=all[k].generation;
            }
            push(&notices,&n,1);
        }
        array(&s,SCENE_ENG1_SPRITES,&notices);
        section(&s,SCENE_ENG1_SPRITE_PARTS,host->eng1_sprite_parts,host->eng1_sprite_part_count,sizeof(SceneEng1SpritePart));
    }
    section(&s,SCENE_ENG1_EFFECT_TRIANGLES,host->eng1_effects,host->eng1_effect_count,sizeof(SceneEng1EffectTriangle));
    memset(&camera,0,sizeof(camera));camera.center_x=v->state.center_x;camera.center_y=v->state.center_y;camera.focal=v->state.focal;camera.width=320;camera.height_pixels=240;
    section(&s,SCENE_CAMERA,&camera,1,sizeof(camera));section(&s,SCENE_ENG1_STATE,&v->state,1,sizeof(v->state));array(&s,SCENE_ENG1_CELLS,&cells);
    array(&s,SCENE_ENG1_RESIDENT_CELLS,&resident);array(&s,SCENE_ENG1_RETAINED_ROWS,&windows);
    array(&s,SCENE_ENG1_CELL_BASIS,&basis);section(&s,SCENE_ENG1_COLORS,v->mesh_colors,512,4);
    if(v->state.mode==1||v->state.mode==2)array(&s,SCENE_ENG1_CELL_VISITS,&visits);
    array(&s,SCENE_ACTORS,&actors);array(&s,SCENE_ACTOR_RENDER_INFO,&info);section(&s,SCENE_SPRITE_PARTS,parts,nparts,sizeof(*parts));free(parts);
    if(nparts)s->coverage|=SCENE_HAS_SPRITE_PARTS;
    {uint32_t clear[2]={host->clear_observed,host->clear_index};section(&s,SCENE_ENG1_CLEAR,clear,1,sizeof(clear));}
    if(v->backdrop.kind==5){
        SceneOverlayItem strips[SCENE_ENG1_PARALLAX_CAPACITY];
        uint32_t n=scene_eng1_parallax_items(v->parallax_x,v->parallax_color,v->backdrop.clut,strips);
        section(&s,SCENE_ENG1_PARALLAX_ITEMS,strips,n,sizeof(*strips));s->coverage&=~SCENE_SKY_UNEXTRACTED;
    }else if(v->backdrop.kind && v->backdrop.kind<5 && v->tilemap){
        SceneEng1Backdrop back=v->backdrop;back.width=(int16_t)u16(v->tilemap);back.height=(int16_t)u16(v->tilemap+2);
        if(back.width<=0||back.height<=0||(uint64_t)back.width*back.height>1048576)fail("backdrop grid extent");
        section(&s,SCENE_ENG1_BACKDROP,&back,1,sizeof(back));section(&s,SCENE_ENG1_TILE_WORDS,v->tilemap+4,back.width*back.height,2);
        s->coverage&=~SCENE_SKY_UNEXTRACTED;
    }
    section(&s,SCENE_OVERLAY_ITEMS,host->overlays,host->overlay_count,sizeof(SceneOverlayItem));
    if(v->backdrop.kind==6){
        section(&s,SCENE_ENG1_BACKDROP_ANCHORS,host->eng1_backdrop_anchors,host->eng1_backdrop_anchor_count,sizeof(SceneEng1BackdropAnchor));
        if(host->eng1_backdrop_anchor_count)s->coverage&=~SCENE_SKY_UNEXTRACTED;
    }
    if(host->overlay_count){s->coverage|=SCENE_HAS_OVERLAYS;s->coverage&=~SCENE_OVERLAYS_UNEXTRACTED;}
    section(&s,SCENE_VRAM,host->vram,host->vram_bytes,1);
    {uint32_t n;const SceneTextureValidity *r=scene_producer_regions(host->scene_epoch,&n);section(&s,SCENE_TEXTURE_VALIDITY,r,n,sizeof(*r));}
    section(&s,SCENE_PALETTE_RGB,host->palette,768,1);section(&s,SCENE_CLUT_REMAP,host->remap,31*256,1);
    section(&s,SCENE_SHADE_LUT,host->shade,65536,1);section(&s,SCENE_BLEND_LUTS,host->blends,4*65536,1);
    memset(&fx,0,sizeof(fx));fx.hidden=v->state.hidden;fx.shade_level=host->shade_level;fx.flags=(host->shade_known?1u:0u)|4u|(v->face_gate?2u:0u);section(&s,SCENE_EFFECTS,&fx,1,sizeof(fx));
    return scene_eng1_object_tick(s,v);
}
