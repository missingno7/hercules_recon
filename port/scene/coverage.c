/* Probe-only classic-vs-scene coverage accounting (HERCULES_SCENE_COVERAGE).
 * Classic counts come from packets the host actually consumed this tick
 * (material observation seam) and from engine-owned completed-draw status.
 * It only reads; it changes no extraction, admission, engine or host state. */
#include "coverage.h"
#include "scene_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *path;
static int active;
static uint32_t packets[SCENE_COVERAGE_OWNERS][4],unattributed[256];
typedef struct ObjectKey {char key[48];uint32_t classic,admitted;} ObjectKey;
static ObjectKey objects[64];static uint32_t object_count;
static const char *const owner_names[SCENE_COVERAGE_OWNERS]={
    "sprite_notice","submission","hud","backdrop_item","overlay_other","unattributed"};
static const char *const class_names[4]={"poly","sprite","line_tile","state"};

int scene_coverage_enabled(void){return active;}
void scene_coverage_begin(void)
{
    path=getenv("HERCULES_SCENE_COVERAGE");active=path&&*path;
    memset(packets,0,sizeof(packets));memset(unattributed,0,sizeof(unattributed));object_count=0;
}
void scene_coverage_packet(uint32_t owner,const void *packet)
{
    uint8_t command;uint32_t c;
    if(!active||owner>=SCENE_COVERAGE_OWNERS)return;
    if(!scene_mapped(packet,8)){packets[owner][3]++;return;}
    memcpy(&command,(const unsigned char *)packet+7,1);
    c=command>=0x20&&command<0x40?0:command>=0x64&&command<0x80?1:command>=0x40&&command<0x80?2:3;
    packets[owner][c]++;if(owner==SCENE_COVERAGE_UNATTRIBUTED)unattributed[command]++;
}
void scene_coverage_object(const char *key,int classic,int admitted)
{
    uint32_t i;if(!active)return;
    for(i=0;i<object_count;i++)if(!strcmp(objects[i].key,key))break;
    if(i==object_count){if(object_count==64)return;strncpy(objects[i].key,key,sizeof(objects[i].key)-1);objects[i].classic=objects[i].admitted=0;object_count++;}
    objects[i].classic+=classic!=0;objects[i].admitted+=admitted!=0;
}
void scene_coverage_report(const SceneSnapshot *s,const SceneCoverageSprites *sprites)
{
    FILE *f;uint32_t i,j,n;int comma=0;
    static const uint32_t sections[][2]={{SCENE_ENG1_SPRITES,sizeof(SceneEng1Sprite)},{SCENE_ENG1_SPRITE_PARTS,sizeof(SceneEng1SpritePart)},
        {SCENE_SUBMISSIONS,sizeof(SceneSubmission)},{SCENE_OVERLAY_ITEMS,sizeof(SceneOverlayItem)},{SCENE_ENG1_OBJECT_POSES,sizeof(SceneEng1ObjectPose)},
        {SCENE_ENG1_CELLS,sizeof(SceneEng1Cell)},{SCENE_ACTORS,sizeof(SceneActor)}};
    static const char *const section_names[]={"sprites","sprite_parts","submissions","overlay_items","object_poses","cells","actors"};
    if(!active)return;f=fopen(path,"a");if(!f)return;
    fprintf(f,"{\"source\":\"classic\",\"tick\":%u,\"epoch\":%u,\"engine\":%u,\"level\":%u,\"packets\":{",s->tick,s->epoch,s->engine,s->level);
    for(i=0;i<SCENE_COVERAGE_OWNERS;i++)for(j=0;j<4;j++)if(packets[i][j]){fprintf(f,"%s\"%s/%s\":%u",comma?",":"",owner_names[i],class_names[j],packets[i][j]);comma=1;}
    fputs("},\"unattributed_commands\":{",f);comma=0;
    for(i=0;i<256;i++)if(unattributed[i]){fprintf(f,"%s\"%02x\":%u",comma?",":"",i,unattributed[i]);comma=1;}
    fputs("},\"objects\":{",f);
    for(i=0;i<object_count;i++)fprintf(f,"%s\"%s\":[%u,%u]",i?",":"",objects[i].key,objects[i].classic,objects[i].admitted);
    fputs("},\"sections\":{",f);
    for(i=0;i<sizeof(sections)/sizeof(sections[0]);i++){scene_section(s,sections[i][0],sections[i][1],&n);fprintf(f,"%s\"%s\":%u",i?",":"",section_names[i],n);}
    fputs("}",f);
    if(sprites){
        fprintf(f,",\"sprite_scopes\":{\"begins\":%u,\"dropped\":%u,\"staged_draws\":%u,\"staged_parts\":%u,\"consumed_parts\":%u,\"modes\":{",
            sprites->begins,sprites->dropped,sprites->staged_draws,sprites->staged_parts,sprites->consumed_parts);
        comma=0;for(i=0;i<256;i++)if(sprites->mode_begins[i]){fprintf(f,"%s\"%u\":[%u,%u]",comma?",":"",i,sprites->mode_begins[i],sprites->mode_drops[i]);comma=1;}
        fputs("}}",f);
    }
    fputs("}\n",f);fclose(f);
}
