#include "scene_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void write_blob(const char *p,const SceneSnapshot *s)
{
    FILE *f=fopen(p,"wb");if(!f || fwrite(s,1,s->bytes,f)!=s->bytes || fclose(f)){
        fprintf(stderr,"L2 scene: cannot write %s\n",p);exit(2);
    }
}
void scene_dump(const char *dir,const SceneAssets *a,const SceneSnapshot *s,int tick,uint32_t label)
{
    static uint32_t previous_lo,previous_hi;static int wrote_assets;
    char path[2048];uint32_t actors,parts;
    if(!wrote_assets || previous_lo!=a->assets_id_lo || previous_hi!=a->assets_id_hi){
        if(snprintf(path,sizeof(path),"%s/assets_%08x%08x.hsc",dir,a->assets_id_hi,a->assets_id_lo)>=(int)sizeof(path))exit(2);
        write_blob(path,a);wrote_assets=1;previous_lo=a->assets_id_lo;previous_hi=a->assets_id_hi;
    }
    if(tick){
        if(snprintf(path,sizeof(path),"%s/tick_%08u.hsc",dir,label)>=(int)sizeof(path))exit(2);
        write_blob(path,s);
    }
    scene_section(s,SCENE_ACTORS,sizeof(SceneActor),&actors);scene_section(s,SCENE_SPRITE_PARTS,sizeof(SceneSpritePart),&parts);
    fprintf(stderr,"scene_l2 engine=%u level=%u tick=%u actors=%u parts=%u bytes=%u coverage=%u\n",
            s->engine,s->level,s->tick,actors,parts,s->bytes,s->coverage);
}
