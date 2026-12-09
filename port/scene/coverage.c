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
static uint32_t packets[SCENE_COVERAGE_OWNERS][4],unattributed[256],semi[SCENE_COVERAGE_OWNERS];
/* Drawn packets an earlier frame submit of this dispatch consumed (classic
 * presented that frame, then the dispatch's last submit replaced it). */
static uint32_t superseded[SCENE_COVERAGE_OWNERS],superseded_submits;
typedef struct ObjectKey {char key[48];uint32_t classic,admitted;} ObjectKey;
static ObjectKey objects[64];static uint32_t object_count;
typedef struct ScopeKey {char key[64];uint32_t count;} ScopeKey;
static ScopeKey scopes[64];static uint32_t scope_count;
static const char *const owner_names[SCENE_COVERAGE_OWNERS]={
    "sprite_notice","submission","hud","backdrop_item","overlay_other","unattributed","terrain","effect","object"};
/* ENG1 owner-list object faces (31540, lane e1res). 31540 writes each face
 * packet's command from 311A0 (0x2C, |0x02 semi) and its CLUT WORD from
 * col=(lvl<<22)+0x78300000, lvl=clamp(w_10>>5,1,29) (u17cb0.cpp 969,
 * render_unit_30010.cpp 1263): CLUT 0x7870..0x7F70 with low bits 0x30. Among
 * ENG1 writers only 2DF20 (terrain, attributed first) shares that CLUT form.
 * Normal faces also pass host slot118 (title_0c830, called only by 31540 in
 * ENG1) with the packet address; the 0x08|0x01 forced faces and the second
 * NCLIP of 0x40 faces store XY directly, so they are recognised by the CLUT
 * form alone. object_view: [0] slot118 and CLUT form, [1] CLUT form only,
 * [2] slot118 only (would mean the CLUT rule is wrong). */
enum { OBJECT_CAP=8192 };
static uintptr_t object_packets[OBJECT_CAP];static uint32_t object_face_count,object_view[3];
/* Terrain packets: addresses 2DF20 passed to its FT4/GT4 XY writers this tick
 * (bump-allocated, ascending). Counted when the host consumes them, split by
 * whether the packet's XY bounding box meets the 320x240 view. */
enum { TERRAIN_CAP=16384 };
static uintptr_t terrain_packets[TERRAIN_CAP];static uint32_t terrain_count,terrain_overflow,terrain_passes,terrain_view[6];
static int terrain_detail;static uint32_t terrain_face_count;static int32_t terrain_face_rows[4096][12];
/* HERCULES_SCENE_PACKET_DUMP=T1,T2,...: raw bytes of every consumed
 * non-terrain packet in host order at those ENG ticks ("all": every tick),
 * for seam measurement. Diagnostic only, never a draw input. */
enum { PACKET_DUMP_CAP=4096, PACKET_DUMP_BYTES=52 };
static int packet_detail,packet_terrain;static uint32_t packet_dump_count;static const char *packet_ticks;
static int packet_tick_selected(uint32_t tick)
{
    const char *p=packet_ticks;char *end;
    if(!strcmp(p,"all"))return 1;
    while(*p){unsigned long t=strtoul(p,&end,10);if(end==p)return 0;if(t==tick)return 1;p=*end==','?end+1:end;if(!*end)break;}
    return 0;
}
static struct {uint8_t owner,length;uint8_t bytes[PACKET_DUMP_BYTES];} packet_dump[PACKET_DUMP_CAP];
static const char *const class_names[4]={"poly","sprite","line_tile","state"};
/* Unattributed flat-textured triangles (0x24..0x27): first packets' raw
 * colour/XY/UV/CLUT/tpage, for the 027A0 effect-list path (lane paths1). */
enum { FT3_CAP=24 };
static uint8_t ft3_rows[FT3_CAP][32];static uint32_t ft3_count;

int scene_coverage_enabled(void){return active;}
void scene_coverage_begin(void)
{
    path=getenv("HERCULES_SCENE_COVERAGE");active=path&&*path;
    memset(packets,0,sizeof(packets));memset(unattributed,0,sizeof(unattributed));memset(semi,0,sizeof(semi));object_count=scope_count=0;
    memset(superseded,0,sizeof(superseded));superseded_submits=0;
    terrain_count=terrain_overflow=terrain_passes=0;memset(terrain_view,0,sizeof(terrain_view));terrain_face_count=0;ft3_count=0;
    object_face_count=0;memset(object_view,0,sizeof(object_view));
    {const char *d=getenv("HERCULES_SCENE_TERRAIN_FACES");terrain_detail=d&&*d;}
    {const char *d=getenv("HERCULES_SCENE_PACKET_DUMP");packet_detail=d&&*d;packet_ticks=d;packet_dump_count=0;}
    /* HERCULES_SCENE_PACKET_DUMP_TERRAIN=1 also keeps terrain packets in the
     * host-order dump (lane e3own: actor vs water paint order). */
    {const char *d=getenv("HERCULES_SCENE_PACKET_DUMP_TERRAIN");packet_terrain=d&&*d;}
}
void scene_coverage_terrain(const void *packet)
{
    if(!active)return;
    /* A lower address starts a new 2DA90 pass in the other primitive buffer
     * (an epoch's first tick runs two); the host consumes the last pass. */
    if(terrain_count&&terrain_packets[terrain_count-1]>=(uintptr_t)packet){
        /* The host already presented the earlier pass; keep only the last. */
        terrain_passes++;terrain_count=0;memset(terrain_view,0,sizeof(terrain_view));terrain_face_count=0;}
    if(terrain_count==TERRAIN_CAP){terrain_overflow++;return;}
    terrain_packets[terrain_count++]=(uintptr_t)packet;
}
void scene_coverage_object_face(const void *packet)
{
    if(!active)return;
    /* Bump-allocated within a pass; a lower address starts the next pass. */
    if(object_face_count&&object_packets[object_face_count-1]>=(uintptr_t)packet)object_face_count=0;
    if(object_face_count<OBJECT_CAP)object_packets[object_face_count++]=(uintptr_t)packet;
}
static int object_packet(const void *packet)
{
    uint32_t lo=0,hi=object_face_count;uintptr_t at=(uintptr_t)packet;
    while(lo<hi){uint32_t mid=(lo+hi)/2;if(object_packets[mid]<at)lo=mid+1;else hi=mid;}
    return lo<object_face_count&&object_packets[lo]==at;
}
static int object_clut(const unsigned char *p)
{uint16_t clut;memcpy(&clut,p+14,2);return (clut&0x3f)==0x30&&clut>=0x7870&&clut<=0x7f70;}
static int terrain_packet(const void *packet)
{
    uint32_t lo=0,hi=terrain_count;uintptr_t at=(uintptr_t)packet;
    while(lo<hi){uint32_t mid=(lo+hi)/2;if(terrain_packets[mid]<at)lo=mid+1;else hi=mid;}
    return lo<terrain_count&&terrain_packets[lo]==at;
}
static void terrain_classify(const unsigned char *p,uint8_t command)
{
    /* FT4 XY at +8/+10/+18/+20; GT4 at +8/+14/+20/+2C (2DF20 case0/case1). */
    static const uint8_t ft4[4]={8,0x10,0x18,0x20},gt4[4]={8,0x14,0x20,0x2c};
    const uint8_t *at=(command&0x10)?gt4:ft4;int16_t x[4],y[4],x0=32767,x1=-32768,y0=32767,y1=-32768;int i,in;
    if(!scene_mapped(p,(command&0x10)?0x34:0x28))return;
    for(i=0;i<4;i++){memcpy(&x[i],p+at[i],2);memcpy(&y[i],p+at[i]+2,2);
        if(x[i]<x0)x0=x[i];if(x[i]>x1)x1=x[i];if(y[i]<y0)y0=y[i];if(y[i]>y1)y1=y[i];}
    in=x1>=0&&x0<320&&y1>=0&&y0<240;
    terrain_view[in?0:1]++;if(command&2)terrain_view[in?2:3]++;
    if(terrain_detail&&terrain_face_count<4096){
        uint16_t tpage,clut,uv0;int32_t *r=terrain_face_rows[terrain_face_count++];
        memcpy(&clut,p+14,2);memcpy(&tpage,p+((command&0x10)?0x1a:0x16),2);memcpy(&uv0,p+12,2);
        r[0]=command|(in?256:0);r[1]=tpage;r[2]=clut;r[3]=uv0;for(i=0;i<4;i++){r[4+2*i]=x[i];r[5+2*i]=y[i];}
    }
}
void scene_coverage_packet(uint32_t owner,const void *packet)
{
    uint8_t command;uint32_t c;
    if(!active||owner>=SCENE_COVERAGE_OWNERS)return;
    if(!scene_mapped(packet,8)){packets[owner][3]++;return;}
    memcpy(&command,(const unsigned char *)packet+7,1);
    if(terrain_count&&terrain_packet(packet)){
        if(owner!=SCENE_COVERAGE_UNATTRIBUTED)terrain_view[4]++; /* claimed by another observer too */
        owner=SCENE_COVERAGE_TERRAIN;if(command>=0x20&&command<0x40)terrain_classify(packet,command);else terrain_view[5]++;
    }
    if(owner==SCENE_COVERAGE_UNATTRIBUTED&&(command&0xfc)==0x2c&&scene_mapped(packet,0x28)){
        int listed=object_face_count&&object_packet(packet),form=object_clut(packet);
        if(listed||form){owner=SCENE_COVERAGE_OBJECT;object_view[listed?(form?0:2):1]++;}
    }
    if(packet_detail&&(packet_terrain||owner!=SCENE_COVERAGE_TERRAIN)&&packet_dump_count<PACKET_DUMP_CAP){
        uint8_t n=PACKET_DUMP_BYTES;while(n>8&&!scene_mapped(packet,n))n=(uint8_t)(n-4);
        packet_dump[packet_dump_count].owner=(uint8_t)owner;packet_dump[packet_dump_count].length=n;
        memcpy(packet_dump[packet_dump_count++].bytes,packet,n);}
    c=command>=0x20&&command<0x40?0:command>=0x64&&command<0x80?1:command>=0x40&&command<0x80?2:3;
    packets[owner][c]++;if(owner==SCENE_COVERAGE_UNATTRIBUTED)unattributed[command]++;
    if(owner==SCENE_COVERAGE_UNATTRIBUTED&&(command&0xfc)==0x24&&ft3_count<FT3_CAP&&scene_mapped(packet,32))memcpy(ft3_rows[ft3_count++],packet,32);
    if(!c&&(command&2))semi[owner]++; /* semi-transparent polygon (0x22..0x3E, bit1) */
    if(owner==SCENE_COVERAGE_UNATTRIBUTED&&c<2){char key[64],scope[56];uint32_t i;
        if(!scene_notify_scope_of((uintptr_t)packet,scope,sizeof(scope)))strcpy(scope,"none");
        snprintf(key,sizeof(key),"%02x/%s",command,scope);
        for(i=0;i<scope_count;i++)if(!strcmp(scopes[i].key,key))break;
        if(i==scope_count){if(scope_count==64)return;strcpy(scopes[i].key,key);scopes[i].count=0;scope_count++;}
        scopes[i].count++;}
}
void scene_coverage_supersede(void)
{
    uint32_t i;if(!active)return;
    for(i=0;i<SCENE_COVERAGE_OWNERS;i++)superseded[i]+=packets[i][0]+packets[i][1]+packets[i][2];
    superseded_submits++;memset(packets,0,sizeof(packets));memset(unattributed,0,sizeof(unattributed));memset(semi,0,sizeof(semi));
    scope_count=0;ft3_count=0;memset(terrain_view,0,sizeof(terrain_view));terrain_face_count=0;memset(object_view,0,sizeof(object_view));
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
        {SCENE_ENG1_CELLS,sizeof(SceneEng1Cell)},{SCENE_ACTORS,sizeof(SceneActor)},{SCENE_ENG1_EFFECT_TRIANGLES,sizeof(SceneEng1EffectTriangle)}};
    static const char *const section_names[]={"sprites","sprite_parts","submissions","overlay_items","object_poses","cells","actors","effect_triangles"};
    if(!active)return;f=fopen(path,"a");if(!f)return;
    fprintf(f,"{\"source\":\"classic\",\"tick\":%u,\"epoch\":%u,\"engine\":%u,\"level\":%u,\"packets\":{",s->tick,s->epoch,s->engine,s->level);
    for(i=0;i<SCENE_COVERAGE_OWNERS;i++)for(j=0;j<4;j++)if(packets[i][j]){fprintf(f,"%s\"%s/%s\":%u",comma?",":"",owner_names[i],class_names[j],packets[i][j]);comma=1;}
    fprintf(f,"},\"terrain\":{\"emitted\":%u,\"in\":%u,\"out\":%u,\"in_semi\":%u,\"out_semi\":%u,\"shared\":%u,\"other\":%u,\"overflow\":%u,\"passes\":%u",
        terrain_count,terrain_view[0],terrain_view[1],terrain_view[2],terrain_view[3],terrain_view[4],terrain_view[5],terrain_overflow,terrain_passes+(terrain_count!=0));
    if(terrain_detail){fputs(",\"faces\":[",f);
        for(i=0;i<terrain_face_count;i++){const int32_t *r=terrain_face_rows[i];fprintf(f,"%s[%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d]",i?",":"",r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[7],r[8],r[9],r[10],r[11]);}
        fputs("]",f);}
    if(packet_detail&&packet_tick_selected(s->tick)){fputs("},\"packet_dump\":[",f);
        for(i=0;i<packet_dump_count;i++){fprintf(f,"%s[%u,\"",i?",":"",packet_dump[i].owner);
            for(j=0;j<packet_dump[i].length;j++)fprintf(f,"%02x",packet_dump[i].bytes[j]);fputs("\"]",f);}
        fputs("]",f);}else fputs("}",f);
    fputs(",\"superseded\":{",f);comma=0;
    for(i=0;i<SCENE_COVERAGE_OWNERS;i++)if(superseded[i]){fprintf(f,"%s\"%s\":%u",comma?",":"",owner_names[i],superseded[i]);comma=1;}
    fprintf(f,"},\"superseded_submits\":%u",superseded_submits);
    fprintf(f,",\"object_faces\":{\"slot118_clut\":%u,\"clut_only\":%u,\"slot118_only\":%u}",object_view[0],object_view[1],object_view[2]);
    fputs(",\"semi_packets\":{",f);comma=0;
    for(i=0;i<SCENE_COVERAGE_OWNERS;i++)if(semi[i]){fprintf(f,"%s\"%s\":%u",comma?",":"",owner_names[i],semi[i]);comma=1;}
    fputs("},\"unattributed_commands\":{",f);comma=0;
    for(i=0;i<256;i++)if(unattributed[i]){fprintf(f,"%s\"%02x\":%u",comma?",":"",i,unattributed[i]);comma=1;}
    fputs("},\"ft3\":[",f);
    for(i=0;i<ft3_count;i++){const uint8_t *r=ft3_rows[i];int16_t xy[6];uint16_t clut,tpage;memcpy(xy,r+8,4);memcpy(xy+2,r+16,4);memcpy(xy+4,r+24,4);memcpy(&clut,r+14,2);memcpy(&tpage,r+22,2);
        fprintf(f,"%s[%u,%u,%u,%u,%d,%d,%d,%d,%d,%d,%u,%u,%u,%u,%u,%u,%u,%u]",i?",":"",r[7],r[4],r[5],r[6],xy[0],xy[1],xy[2],xy[3],xy[4],xy[5],r[12],r[13],r[20],r[21],r[28],r[29],clut,tpage);}
    fputs("],\"unattributed_scopes\":{",f);
    for(i=0;i<scope_count;i++)fprintf(f,"%s\"%s\":%u",i?",":"",scopes[i].key,scopes[i].count);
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
