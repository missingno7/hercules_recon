/* Original ENG1 20670/313E0/31540 and shared u17cb0 object layout. This is a
 * retained-data reader: no game calls, packet XY/UV reads or engine writes.
 * Modes2/3/5/6 use morph/projected-cache dependencies and are not admitted. */
#include "eng1_objects.h"
#include <windows.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>

typedef struct ObjectArray {void *p;uint32_t count,stride;} ObjectArray;
/* While one directory entry is catalogued, a structural failure marks only
 * that entry unresolved instead of stopping (object_soft). Engine allocation
 * failures and every tick-time read stay fatal. */
static int object_soft,object_bad;
static void object_fail(const char *s){if(object_soft){object_bad=1;return;}fprintf(stderr,"ENG1 objects: %s\n",s);exit(2);}
static int object_require(const void *p,size_t bytes)
{
    uintptr_t at=(uintptr_t)p,end=at+bytes;
    if(!bytes)return 1;if(object_bad)return 0;if(!at||end<at){object_fail("address overflow");return 0;}
    if(!scene_mapped(p,bytes)){object_fail("unreadable retained data");return 0;}
    return 1;
}
static uint16_t object_word(const void *p){uint16_t v=0;if(object_require(p,2))memcpy(&v,p,2);return v;}
static uint32_t object_dword(const void *p){uint32_t v=0;if(object_require(p,4))memcpy(&v,p,4);return v;}
static const unsigned char *object_add(const void *p,int64_t offset)
{
    int64_t at=(int64_t)(uintptr_t)p+offset;if(at<=0||(uint64_t)at>UINTPTR_MAX){object_fail("relative pointer overflow");return (const unsigned char *)p;}
    return (const unsigned char *)(uintptr_t)at;
}
static void object_push(ObjectArray *a,const void *p,uint32_t count)
{
    size_t bytes=(size_t)count*a->stride;if(count>1048576||a->count>1048576-count){object_fail("array extent");return;}
    if(!object_require(p,bytes))return;
    a->p=realloc(a->p,(size_t)(a->count+count)*a->stride);if(bytes&&!a->p){object_soft=0;object_fail("allocation");}
    if(bytes)memcpy((unsigned char *)a->p+(size_t)a->count*a->stride,p,bytes);a->count+=count;
}
static SceneSnapshot *object_section(SceneSnapshot *s,uint32_t kind,ObjectArray *a)
{
    uint32_t i,at=(s->bytes+3)&~3u;uint64_t end=at+(uint64_t)a->count*a->stride;SceneSection *d;
    for(i=0;i<s->section_count;i++)if(s->sections[i].kind==kind)object_fail("duplicate section");
    if(s->section_count==SCENE_MAX_SECTIONS||end>64*1024*1024)object_fail("blob extent");
    s=realloc(s,(size_t)end);if(!s)object_fail("allocation");memset((unsigned char *)s+s->bytes,0,at-s->bytes);
    if(a->count)memcpy((unsigned char *)s+at,a->p,(size_t)a->count*a->stride);s->bytes=(uint32_t)end;
    d=&s->sections[s->section_count++];d->kind=kind;d->offset=at;d->count=a->count;d->stride=a->stride;d->bytes=a->count*a->stride;
    free(a->p);return s;
}
SceneAssets *scene_eng1_object_assets(SceneAssets *s,const SceneEng1View *v)
{
    ObjectArray shapes={0,0,sizeof(SceneObjectShape)},points={0,0,4},blocks={0,0,sizeof(SceneObjectBlock)};
    ObjectArray faces={0,0,sizeof(SceneObjectFace)},cache={0,0,1};uint32_t i;
    if(v->object_count>255)object_fail("shape count");
    for(i=1;i<=v->object_count;i++){
        const unsigned char *entry,*p,*vp,*topology;SceneObjectShape shape;uint32_t block_index=0;
        uint32_t mark[5]={shapes.count,points.count,blocks.count,faces.count,cache.count};
        /* 20670 publishes this count, but directory entries are only consumed
         * when an owner's frame selects them (313E0/31470). Some profiles
         * (Training) retain entries that cannot satisfy 31540's own 64-slot
         * vertex scratch. Such an entry is catalogued as an unresolved shape:
         * point_count0 with no blocks. Admitted owners must select a resolved one. */
        object_soft=1;object_bad=0;
        entry=object_add(v->object_shapes,4*(int64_t)i);p=object_add(entry,(int32_t)object_dword(entry));
        memset(&shape,0,sizeof(shape));shape.id=i;
        if(object_require(p,10)){shape.topology_word=(int16_t)object_word(p);shape.boxes=p[2];shape.cull_radius=p[3];shape.origin_packed=object_dword(p+4);}
        vp=p+10+shape.boxes*8;shape.first_point=points.count;shape.point_count=object_word(vp);
        /* title_18f80 and the other handlers decrement before testing: a
         * zero-point first block is not a drawable native shape either. */
        if(!shape.point_count||shape.point_count>64)object_fail("first vertex block");
        object_push(&points,vp+2,shape.point_count);object_push(&shapes,&shape,1);
        /* 31598: LEA EDI,[EDX+ECX*4]. The signed topology WORD indexes
         * DWORDs, unlike the byte-relative shape-directory entries. */
        topology=object_add(v->object_topology,4*(int64_t)(int16_t)shape.topology_word);
        while(!object_bad){
            SceneObjectBlock block;uint32_t k,more,n;memset(&block,0,sizeof(block));block.shape=i;block.index=block_index++;
            if(block_index>256){object_fail("continuation extent");break;}n=object_word(vp);if(n>64){object_fail("vertex block");break;}block.point_count=n;
            if(!block.index)block.first_point=shape.first_point;else{block.first_point=points.count;object_push(&points,vp+2,n);}
            block.first_face=faces.count;block.face_count=object_word(topology);more=object_word(topology+2);block.continuation=more;topology+=4;
            if(block.face_count>4096)object_fail("face block");
            for(k=0;k<block.face_count&&!object_bad;k++){
                SceneObjectFace face;uint32_t word=object_dword(topology),material=object_dword(topology+4);memset(&face,0,sizeof(face));
                face.topology=word;face.material_word=material;face.vertex[0]=word&63;face.vertex[1]=(word>>6)&63;face.vertex[2]=(word>>18)&63;face.vertex[3]=(word>>12)&63;
                if(material&0xff000000u){uint32_t j;for(j=0;j<4;j++)face.material.uv[j]=(uint16_t)(material|0xff00u);face.material.tpage=0x9c;face.material.flags=2;}
                else{const unsigned char *uv=object_add(v->object_uvs,material);uint32_t x=object_dword(uv),y=object_dword(uv+4),z=object_dword(uv+8);
                    face.material.uv[0]=(uint16_t)x;face.material.uv[1]=(uint16_t)y;face.material.uv[2]=(uint16_t)z;face.material.uv[3]=(uint16_t)(z>>16);
                    face.material.clut=(uint16_t)(x>>16);face.material.tpage=(uint16_t)(y>>16);}
                object_push(&faces,&face,1);topology+=8;
            }
            block.first_cache=cache.count;block.cache_count=more>>8;object_push(&cache,topology,block.cache_count);object_push(&blocks,&block,1);
            if(!(more&255))break;
            topology=(const unsigned char *)(((uintptr_t)topology+block.cache_count+3)&~(uintptr_t)3);vp+=2+n*4+2;
        }
        object_soft=0;
        if(object_bad){
            /* Retain the directory slot, never a partial interpretation. */
            shapes.count=mark[0];points.count=mark[1];blocks.count=mark[2];faces.count=mark[3];cache.count=mark[4];
            memset(&shape,0,sizeof(shape));shape.id=i;shape.first_point=points.count;object_push(&shapes,&shape,1);
        }
    }
    object_bad=0;
    s=object_section(s,SCENE_OBJECT_SHAPES,&shapes);s=object_section(s,SCENE_OBJECT_POINTS,&points);s=object_section(s,SCENE_OBJECT_BLOCKS,&blocks);
    s=object_section(s,SCENE_OBJECT_FACES,&faces);s=object_section(s,SCENE_OBJECT_CACHE,&cache);s->coverage|=SCENE_HAS_OBJECT_BLOCKS;return s;
}
static int object_colour(const SceneEng1View *v,const unsigned char *p,uint32_t flags,uint32_t *out)
{
    uint32_t color,w=object_word(p+0x2c),shade=object_word(p+0x4a),index;
    if(flags&0x600){
        if(w&8)index=(w&7)*64+((w>>6)&255);
        else{
            int32_t value=(int32_t)object_dword(object_add(v->corners,4*(int64_t)(w>>4))),ambient=(int32_t)(v->object_ambient&255);
            if((flags&0x600)==0x600){int32_t x=((int32_t)object_dword(p)>>16)&63,y=63-(((int32_t)object_dword(p+4)>>16)&63);
                int32_t lo=(value>>8)&255,hi=((uint32_t)value>>24)&255,t0=((((value&255)-lo)*x)>>6)+lo,t1=(((((value>>16)&255)-hi)*x)>>6)+hi;
                value=(((t1-t0)*y)>>6)+t0;}
            value=(int32_t)(((uint32_t)value-(uint32_t)ambient)*(uint32_t)p[0x24]);value=(value>>10)+ambient;
            if(value<0)value=0;else if(value>63)value=63;index=(w&7)*64+(uint32_t)value;
        }
        if(index>=512)return 0;color=v->mesh_colors[index];
    }else color=v->object_colour;
    if(shade!=128){uint32_t r=(((color>>16)&255)*shade>>7)&255,g=(((color>>8)&255)*shade>>7)&255,b=((color&255)*shade>>7)&255;color=(r<<16)|(g<<8)|b;}
    *out=color|0x2c000000u|((flags&4)?0x02000000u:0);return 1;
}
SceneSnapshot *scene_eng1_object_tick(SceneSnapshot *s,const SceneEng1View *v)
{
    ObjectArray poses={0,0,sizeof(SceneEng1ObjectPose)};const SceneActor *actors;const unsigned char *p=v->object_head;
    uint32_t actor_count,order=0,limit=v->limits[0]+v->limits[1]+v->limits[2];actors=scene_section(s,SCENE_ACTORS,sizeof(*actors),&actor_count);
    while((uintptr_t)p!=UINT32_MAX){
        uint32_t pool,slot,index,flags,frame,mode;int16_t depth;const unsigned char *next;SceneEng1ObjectPose pose;
        if(!p||order++>=limit)object_fail("owner list cycle/extent");object_require(p,0x88);next=(const unsigned char *)(uintptr_t)object_dword(p+0x68);
        for(pool=0;pool<3;pool++){uintptr_t start=(uintptr_t)v->pools[pool],at=(uintptr_t)p;
            if(start&&at>=start&&at-start<(uint64_t)v->limits[pool]*v->strides[pool]&&(at-start)%v->strides[pool]==0)break;}
        if(pool==3)object_fail("owner outside active pools");slot=(uint32_t)(((uintptr_t)p-(uintptr_t)v->pools[pool])/v->strides[pool]);
        flags=object_dword(p+0x54);frame=object_word(p+0x34);mode=p[0x23];depth=(int16_t)object_word(p+16);
        /* 31330's owner-list order is retained at+68. Status2 is set only
         * after31540's model/cull admission; hidden returns before faces. */
        if(!v->state.hidden&&(flags&0x10000000u)&&!(flags&0x20000000u)&&!p[0x22]&&(mode==0||mode==4||mode==7)&&
           (p[0x1f]&2)&&frame&&frame<=v->object_count&&(uint32_t)((int32_t)depth-1)<=0x43f){
            for(index=0;index<actor_count;index++)if(actors[index].pool==pool&&actors[index].slot==slot&&actors[index].kind==object_word(p+0x2e))break;
            if(index<actor_count){memset(&pose,0,sizeof(pose));pose.actor=index;pose.order=order;pose.flags=1;
                memcpy(pose.camera,p+0x78,12);pose.native_depth=depth;
                if(object_colour(v,p,flags,&pose.color))object_push(&poses,&pose,1);}
        }
        p=next;
    }
    return object_section(s,SCENE_ENG1_OBJECT_POSES,&poses);
}
