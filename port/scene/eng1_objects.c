/* Original ENG1 20670/313E0/31470/31540 and shared u17cb0 object layout. This
 * is a retained-data reader: no game calls, packet XY/UV reads or engine
 * writes. Modes2/3/5/6 and parent/child scratch/cache joins are replayed by
 * modern from these poses; it refuses any slot it cannot prove. */
#include "eng1_objects.h"
#include "coverage.h"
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
            /* Retain the directory slot, never a partial interpretation.
             * object_require refuses every push while object_bad is set, so
             * clear it first: the slot must exist, or every later shape
             * shifts down one index and modern resolves frame N to entry
             * N+1 (and frames past count-unresolved to nothing). */
            shapes.count=mark[0];points.count=mark[1];blocks.count=mark[2];faces.count=mark[3];cache.count=mark[4];
            object_bad=0;memset(&shape,0,sizeof(shape));shape.id=i;shape.first_point=points.count;object_push(&shapes,&shape,1);
        }
        if(shapes.count!=i)object_fail("shape directory slot");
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
/* 31330/31470/31540 processing order. Every owner whose 31540 face pass ran
 * this frame (status2, not hidden) and every child that 31470 draws gives one
 * pose, in that order, so modern can replay the 64-slot vertex scratch and the
 * frame 70840 export cache that modes2/5/6 and children read. Only bit0
 * admits faces; other poses carry geometry for those joins. byte_020, set by
 * 31330 before 313E0, is the native export count before a top-level owner and
 * is retained so modern can verify its replayed cache. Read-only. */
static int object_actor(const SceneEng1View *v,const SceneActor *actors,uint32_t actor_count,const unsigned char *p,uint32_t *out)
{
    uint32_t pool,slot,index;uint16_t kind;
    for(pool=0;pool<3;pool++){uintptr_t start=(uintptr_t)v->pools[pool],at=(uintptr_t)p;
        if(start&&at>=start&&at-start<(uint64_t)v->limits[pool]*v->strides[pool]&&(at-start)%v->strides[pool]==0)break;}
    if(pool==3)return -1;slot=(uint32_t)(((uintptr_t)p-(uintptr_t)v->pools[pool])/v->strides[pool]);memcpy(&kind,p+0x2e,2);
    for(index=0;index<actor_count;index++)if(actors[index].pool==pool&&actors[index].slot==slot&&actors[index].kind==kind){*out=index;return 1;}
    return 0;
}
/* 31990/31A20 read n=stream[0] (index,index) pairs; 31BC0 reads stream[1..]
 * as (index,cache) pairs until an index the block never reaches. Copy exactly
 * those bytes while readable; modern refuses any read beyond them. */
static uint32_t object_stream(const unsigned char *p,uint32_t mode,ObjectArray *streams,uint32_t *first)
{
    const unsigned char *s;uint32_t stream,bytes=0;unsigned char copy[136];
    memcpy(&stream,p+0x5c,4);s=(const unsigned char *)(uintptr_t)stream;*first=streams->count;
    if(!s||!scene_mapped(s,1))return 0;
    if(mode==2||mode==5){uint32_t n=s[0];if(!n||!scene_mapped(s,1+2*n))return 0;bytes=1+2*n;memcpy(copy,s,bytes);}
    else if(mode==6){uint32_t at=1;int previous=-1;
        while(at+1<sizeof(copy)&&scene_mapped(s,at+1)){int n=s[at];bytes=at+1;if(n>=64||n<=previous||!scene_mapped(s,at+2))break;bytes=at+2;previous=n;at+=2;}
        if(bytes)memcpy(copy,s,bytes);}
    if(bytes)object_push(streams,copy,bytes);return bytes;
}
/* Each pose carries its own owner record copy (section71 order): children
 * of a 31470 parent need not be pool members and have no SceneActor. */
static void object_pose_push(ObjectArray *poses,ObjectArray *copies,SceneEng1ObjectPose *pose,const unsigned char *p)
{
    SceneActor a;memset(&a,0,sizeof(a));
    if(p&&scene_mapped(p,0x94))scene_read_actor(p,UINT32_MAX,0,&a);else pose->flags|=SCENE_POSE_UNKNOWN;
    object_push(poses,pose,1);object_push(copies,&a,1);
}
static void object_census(const char *prefix,uint32_t mode,int admitted,const char *reason)
{
    char key[48];if(!scene_coverage_enabled())return;
    snprintf(key,sizeof(key),"%smode%u",prefix,mode);scene_coverage_object(key,1,admitted);
    if(!admitted){snprintf(key,sizeof(key),"refused/%s%s",prefix,reason?reason:"unknown");scene_coverage_object(key,1,0);}
}
static const char *object_mode_reason(uint32_t mode,uint32_t flags)
{
    if(mode==1&&(flags&0x2000000u))return "mode1_radial"; /* 32920 radial input */
    return mode>7?"mode_other":NULL;
}
SceneSnapshot *scene_eng1_object_tick(SceneSnapshot *s,const SceneEng1View *v)
{
    ObjectArray poses={0,0,sizeof(SceneEng1ObjectPose)},streams={0,0,1},copies={0,0,sizeof(SceneActor)};const SceneActor *actors;const unsigned char *p=v->object_head;
    uint32_t actor_count,order=0,sequence=0,limit=v->limits[0]+v->limits[1]+v->limits[2];
    actors=scene_section(s,SCENE_ACTORS,sizeof(*actors),&actor_count);
    while((uintptr_t)p!=UINT32_MAX){
        uint32_t index,flags,frame,mode;int found;const unsigned char *next;SceneEng1ObjectPose pose;const char *reason=NULL;
        if(!p||order++>=limit)object_fail("owner list cycle/extent");object_require(p,0x88);next=(const unsigned char *)(uintptr_t)object_dword(p+0x68);
        found=object_actor(v,actors,actor_count,p,&index);if(found<0)object_fail("owner outside active pools");
        flags=object_dword(p+0x54);frame=object_word(p+0x34);mode=p[0x23];
        memset(&pose,0,sizeof(pose));pose.parent=UINT32_MAX;pose.actor=found?index:UINT32_MAX;memcpy(pose.camera,p+0x78,12);pose.native_depth=(int16_t)object_word(p+16);
        /* Hidden: 31540 returns before its handler, faces and exports. */
        if(v->state.hidden){p=next;continue;}
        if(flags&0x20000000u){
            /* 31470: 32810 + translation only; when w_034!=0 the first-block
             * handler, then every +120 child through 31540 with the parent's
             * 311A0 colour. No 313E0 gates and no status test apply here. */
            uint32_t parent=poses.count,list=0,count=0,i,colour=0;int colour_ok=object_colour(v,p,flags,&colour);
            pose.order=++sequence;pose.flags=SCENE_POSE_PARENT;
            if(frame>v->object_count)pose.flags|=SCENE_POSE_UNKNOWN;
            if(mode==2||mode==5||mode==6)pose.stream_bytes=object_stream(p,mode,&streams,&pose.first_stream);
            object_pose_push(&poses,&copies,&pose,p);
            if(scene_coverage_enabled())scene_coverage_object("parent",frame!=0,frame!=0&&!(pose.flags&SCENE_POSE_UNKNOWN));
            /* Original 31496/31499: TEST AX,AX on w_034, JE to the epilogue.
             * A frame0 parent installs its transform only; no child is drawn. */
            if(!frame){p=next;continue;}
            if(scene_mapped(p+0x120,4))memcpy(&list,p+0x120,4);
            if(!list||!scene_mapped((const void *)(uintptr_t)list,4))count=UINT32_MAX;else memcpy(&count,(const void *)(uintptr_t)list,4);
            if(count>64||!scene_mapped((const void *)(uintptr_t)list,4+4*(size_t)(count>64?0:count))){
                /* Unreadable child list: replay cannot follow; poison the joins. */
                memset(&pose,0,sizeof(pose));pose.parent=parent;pose.actor=UINT32_MAX;pose.order=++sequence;pose.flags=SCENE_POSE_CHILD|SCENE_POSE_UNKNOWN;
                object_pose_push(&poses,&copies,&pose,NULL);object_census("child/",255,0,"child_list");p=next;continue;}
            for(i=0;i<count;i++){uint32_t child;const unsigned char *c;uint32_t cflags,cmode,cframe;
                memcpy(&child,(const void *)(uintptr_t)(list+4+4*i),4);c=(const unsigned char *)(uintptr_t)child;
                memset(&pose,0,sizeof(pose));pose.parent=parent;pose.actor=UINT32_MAX;pose.order=++sequence;pose.flags=SCENE_POSE_CHILD;reason=NULL;
                if(!c||!scene_mapped(c,0x94)){pose.flags|=SCENE_POSE_UNKNOWN;object_pose_push(&poses,&copies,&pose,NULL);object_census("child/",255,0,"child_unreadable");continue;}
                if(object_actor(v,actors,actor_count,c,&index)==1)pose.actor=index;
                memcpy(&cflags,c+0x54,4);cmode=c[0x23];{uint16_t w;memcpy(&w,c+0x34,2);cframe=w;memcpy(&w,c+16,2);pose.native_depth=(int16_t)w;}
                memcpy(pose.camera,c+0x78,12);pose.color=colour;
                if(!cframe||cframe>v->object_count){pose.flags|=SCENE_POSE_UNKNOWN;reason="frame";}
                else{if(cmode==2||cmode==5||cmode==6)pose.stream_bytes=object_stream(c,cmode,&streams,&pose.first_stream);
                    reason=object_mode_reason(cmode,cflags);if(!reason&&!colour_ok)reason="colour";if(!reason)pose.flags|=SCENE_POSE_DRAW;}
                object_pose_push(&poses,&copies,&pose,c);object_census("child/",cmode,(pose.flags&SCENE_POSE_DRAW)!=0,reason);
            }
            p=next;continue;
        }
        /* Status2 is set by 31540 after 313E0's depth/frame/19570 gates. */
        if(p[0x1f]&2){
            pose.order=++sequence;pose.flags=SCENE_POSE_CACHE_BASE;pose.cache_base=p[0x20];
            if(!frame||frame>v->object_count){pose.flags|=SCENE_POSE_UNKNOWN;reason="frame";}
            else{
                if(mode==2||mode==5||mode==6)pose.stream_bytes=object_stream(p,mode,&streams,&pose.first_stream);
                /* Unowned script gates stay refused (earlier admission rule). */
                if(!(flags&0x10000000u))reason="gate10000000";else if(p[0x22])reason="b22";
                else reason=object_mode_reason(mode,flags);
                if(!reason&&!object_colour(v,p,flags,&pose.color))reason="colour";
                if(!reason)pose.flags|=SCENE_POSE_DRAW;
            }
            object_pose_push(&poses,&copies,&pose,p);object_census("",mode,(pose.flags&SCENE_POSE_DRAW)!=0,reason);
        }
        p=next;
    }
    s=object_section(s,SCENE_ENG1_OBJECT_POSES,&poses);s=object_section(s,SCENE_ENG1_OBJECT_STREAMS,&streams);
    return object_section(s,SCENE_ENG1_OBJECT_ACTORS,&copies);
}