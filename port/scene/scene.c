#include "scene_internal.h"
#include <stdlib.h>
#include <string.h>
const void *scene_section(const SceneSnapshot *s,uint32_t kind,uint32_t stride,uint32_t *count)
{
    uint32_t i;
    if(count)*count=0;
    if(!s || !scene_validate(s,s->bytes))return NULL;
    for(i=0;i<s->section_count;i++)if(s->sections[i].kind==kind){
        const SceneSection *p=&s->sections[i];
        if(stride && stride!=p->stride)return NULL;
        if(count)*count=p->count;
        return (const unsigned char *)s+p->offset;
    }
    return NULL;
}
int scene_validate(const void *p,size_t n)
{
    const SceneSnapshot *s=p;uint32_t i,j;
    if(!s || n<sizeof(*s) || memcmp(s->magic,"HSC2",4) || s->version!=SCENE_VERSION ||
       s->bytes!=n || s->section_count>SCENE_MAX_SECTIONS ||
       (s->kind!=SCENE_ASSETS && s->kind!=SCENE_TICK))return 0;
    for(i=0;i<s->section_count;i++){
        const SceneSection *a=&s->sections[i];
        if(!a->stride || (uint64_t)a->stride*a->count!=a->bytes ||
           a->offset<sizeof(*s) || a->offset>n || a->bytes>n-a->offset || (a->offset&3))return 0;
        for(j=0;j<i;j++){
            const SceneSection *b=&s->sections[j];
            if(a->kind==b->kind || (a->bytes && b->bytes && a->offset<b->offset+b->bytes && b->offset<a->offset+a->bytes))return 0;
        }
    }
    return 1;
}
SceneSnapshot *scene_copy(const SceneSnapshot *s)
{
    SceneSnapshot *p;
    if(!s || !scene_validate(s,s->bytes))return NULL;
    p=malloc(s->bytes);if(p)memcpy(p,s,s->bytes);return p;
}
void scene_free(SceneSnapshot *s){free(s);}
int scene_texture_ready(const SceneSnapshot *s,uint32_t offset,uint32_t bytes)
{
    uint32_t n,i,at=offset,end;const SceneTextureValidity *r;
    if(offset>18*65536u || bytes>18*65536u-offset)return 0;
    end=offset+bytes;r=scene_section(s,SCENE_TEXTURE_VALIDITY,sizeof(*r),&n);
    if(!r)return 0;
    /* Kind3 records form an ordered, exhaustive partition of raw VRAM.
     * A page-summary state never grants permission to an unknown subrange. */
    for(i=0;i<n && at<end;i++)if(r[i].kind==3 && r[i].offset[0]<=at && r[i].bytes[0]>at-r[i].offset[0]){
        if(r[i].generation!=s->epoch || r[i].state!=SCENE_INITIALISED ||
           r[i].covered!=r[i].total || r[i].first_unknown!=UINT32_MAX)return 0;
        at=r[i].offset[0]+r[i].bytes[0];
    }
    return at>=end;
}
static SceneConsumer consumer;
static void *consumer_context;
void scene_set_consumer(SceneConsumer c,void *v){consumer=c;consumer_context=v;}
int scene_has_consumer(void){return consumer!=NULL;}
void scene_publish(const SceneAssets *a,const SceneSnapshot *s){if(consumer)consumer(a,s,consumer_context);}
