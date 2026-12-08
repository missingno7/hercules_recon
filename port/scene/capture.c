/* Probe wiring only. Production extraction uses scene_set_consumer and the
 * same completed-tick reader; dumps are not a renderer input requirement. */
#include "scene_internal.h"
#include "coverage.h"
#include "capture.h"
#include "producer.h"
#include "scene_timing.h"
#include "../cpu_video.h"
#include "../indexed_texture.h"
#include "../../src/pc/host_graphics_table_storage.h"
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
/* Layout independently asserted by existing L1 recorder and host storage. */
typedef struct SceneGte {
    short v[3][3]; long mac[3][3]; short xy[2][3];
    long cx,cy,focal,mac0;short rot[9];long trans[4];
} SceneGte;
extern SceneGte g_host_gte;
typedef char scene_gte_size[sizeof(SceneGte)==120?1:-1];
static SceneAssets *assets;
static SceneGetAccess get_access;
/* Bound per engine module: scene_l2_engine runs after every resolver load/unload
 * and clears it. Avoids a loader lookup in each per-projection observer call. */
static HMODULE eng1_module;static SceneGetEng1View eng1_get;
static const void *map_key;
static const void *eng1_pool_keys[3];
static unsigned long engine,level,previous_tick,epoch;
static int started;
static uint32_t completed_sequence;
static int sequence_labels;
static const char *directory;
static int (__cdecl *real_shade)(int);
static uint64_t time_total[SCENE_TIME_COUNT],time_max[SCENE_TIME_COUNT],time_count[SCENE_TIME_COUNT],tick_start;
uint64_t scene_time_now(void){LARGE_INTEGER v;QueryPerformanceCounter(&v);return (uint64_t)v.QuadPart;}
void scene_time_add(int id,uint64_t start)
{uint64_t d=scene_time_now()-start;time_total[id]+=d;time_count[id]++;if(d>time_max[id])time_max[id]=d;}
void scene_time_report(void)
{
    static const char *names[SCENE_TIME_COUNT]={"tick","producer","notify","extract","regions","receive","compose","prepare","acquire","submit","frame"};
    LARGE_INTEGER f;double ms;int i;uint64_t ticks=time_count[SCENE_TIME_TICK];QueryPerformanceFrequency(&f);ms=1000.0/(double)f.QuadPart;
    fprintf(stderr,"scene timing: ticks=%llu (ms: mean per call / max / mean per tick)\n",(unsigned long long)ticks);
    for(i=0;i<SCENE_TIME_COUNT;i++)if(time_count[i])fprintf(stderr,"scene timing: %-8s calls=%llu mean=%.3f max=%.3f per_tick=%.3f\n",names[i],(unsigned long long)time_count[i],
        time_total[i]*ms/time_count[i],time_max[i]*ms,ticks?time_total[i]*ms/ticks:0.0);
}
static int shade_level=0x80;
static int __cdecl observe_shade(int value)
{
    int result=real_shade(value);
    /* host_070c0 stores lowBYTE except FF, which only remaps the surface.
     * The only direct host call is FF; all scalar writes use this slot. */
    if((unsigned char)value!=0xff)shade_level=(unsigned char)value;
    return result;
}
static int save_tick(unsigned long tick)
{
    const char *p=getenv("HERCULES_L2_TICKS");
    if(!p || !*p)return tick==1 || tick==100 || tick==600;
    while(*p){char *end;unsigned long n=strtoul(p,&end,10);if(end==p)break;if(n==tick)return 1;p=end;if(*p==',')p++;else break;}return 0;
}
void scene_l2_install(void *table)
{
    uintptr_t *slots=table;directory=getenv("HERCULES_L2_DUMP");sequence_labels=getenv("HERCULES_L2_SEQUENCE")!=NULL;
    if((directory && *directory) || scene_has_consumer()){
        real_shade=(int (__cdecl *)(int))slots[143];slots[143]=(uintptr_t)observe_shade;
        scene_observe_install(table);
    }
}
void scene_l2_begin(unsigned long dispatch,unsigned long e,unsigned long l,unsigned long tick)
{
    (void)dispatch;tick_start=scene_time_now();scene_mapped_reset();scene_producer_tick(e,tick);engine=e;level=l;started=1;scene_observe_begin();
}
void scene_l2_engine(unsigned long e,unsigned long l)
{
    /* Diagnostic ordinal has host-session lifetime, including DLL rebinds.
     * Snapshot simulation tick/epoch retain their separate native identity. */
    scene_notify_reset();scene_mapped_reset();
    engine=e;level=l;get_access=NULL;eng1_module=NULL;eng1_get=NULL;map_key=NULL;previous_tick=0;epoch++;
    eng1_pool_keys[0]=eng1_pool_keys[1]=eng1_pool_keys[2]=NULL;
    scene_producer_tick(e,0);
    scene_free(assets);assets=NULL;scene_identity_reset();
    scene_observe_engine();
    /* The resolver loads the engine inside an observed dispatch, and the new
     * module's 1F320 init pass and first iteration run in that dispatch.
     * Resume notices for the rest of it (the reset only dropped the old
     * module's binding); otherwise its sprites fell back to submissions. */
    if(started)scene_notify_begin();
}
int scene_live_view(SceneEngineView *view)
{
    const SceneEngineAccess *a;
    if(engine!=3)return 0;
    if(!get_access){HMODULE m=GetModuleHandleA("hercules_eng3_diagnostic.dll");if(!m)m=GetModuleHandleA("eng3.dll");if(m)get_access=(SceneGetAccess)GetProcAddress(m,"hercules_scene_access_v1");}
    if(!get_access)return 0;a=get_access();
    return a->version==SCENE_ENGINE_ACCESS_VERSION && a->size==sizeof(*a) && a->engine==3 && a->view_size==sizeof(*view) && a->read(view);
}
int scene_live_engine(void){return (int)engine;}
int scene_live_eng1(SceneEng1View *view)
{
    HMODULE m;SceneGetEng1View get;if(engine!=1)return 0;
    if(!eng1_get){
        m=GetModuleHandleA("hercules_eng1_diagnostic.dll");
        if(!m)m=GetModuleHandleA("eng1.dll"); /* source-marker-checked smoke loader */
        if(!m)return 0;
        get=(SceneGetEng1View)GetProcAddress(m,"hercules_scene_eng1_v1");if(!get)return 0;
        eng1_module=m;eng1_get=get;
    }
    m=eng1_module;get=eng1_get;
    if(!get(sizeof(*view),view) || view->version!=SCENE_ENG1_ACCESS_VERSION || view->size!=sizeof(*view))return 0;
    scene_notify_attach(m);return 1;
}
static void host_textures(SceneHostView *host)
{
    host->scene_epoch=epoch;host->vram=g_host_vram;host->vram_bytes=sizeof(g_host_vram);
    host->palette=cpu_video_palette();host->remap=g_host_graphics_tables_52c490.remap;
    host->shade=g_host_graphics_shade_51c488;host->blends=g_host_graphics_tables_52c490.average;
    host->center_x=g_host_gte.cx;host->center_y=g_host_gte.cy;host->focal=g_host_gte.focal;
    host->shade_level=shade_level;host->shade_known=real_shade!=NULL;
}
static void end_eng1(unsigned long tick)
{
    SceneEng1View v;SceneHostView host;SceneSnapshot *snapshot;unsigned i;
    if(!scene_live_eng1(&v)){
        /* An early engine load may not yet have bound a decoded map. */
        return;
    }
    if(map_key!=v.root || tick<previous_tick || eng1_pool_keys[0]!=v.pools[0] || eng1_pool_keys[1]!=v.pools[1] || eng1_pool_keys[2]!=v.pools[2]){
        scene_free(assets);assets=NULL;map_key=v.root;epoch++;scene_identity_reset();for(i=0;i<3;i++)eng1_pool_keys[i]=v.pools[i];
    }
    if(tick==previous_tick && assets)return;
    if(!assets)assets=scene_eng1_assets(&v,level,epoch);
    memset(&host,0,sizeof(host));scene_observe_finish_eng1(&host);host_textures(&host);
    snapshot=scene_eng1_tick(&v,&host,assets,tick);
    completed_sequence++;scene_notify_report(snapshot,completed_sequence);
    if(scene_coverage_enabled()){SceneCoverageSprites sprites;scene_notify_coverage(&sprites);scene_coverage_report(snapshot,&sprites);}
    if(!scene_validate(assets,assets->bytes)||!scene_validate(snapshot,snapshot->bytes)){fputs("ENG1 scene: invalid snapshot\n",stderr);exit(2);}
    scene_publish(assets,snapshot);
    if(directory && *directory){uint32_t label=sequence_labels?completed_sequence:tick;scene_dump(directory,assets,snapshot,save_tick(label),label);}
    scene_free(snapshot);previous_tick=tick;
}
void scene_l2_end(unsigned long tick)
{
    SceneEngineView view;SceneHostView host;SceneSnapshot *snapshot;const SceneEngineAccess *a;
    uint64_t extract_start;
    if(!started)return;started=0;scene_mapped_reset();
    if((!directory || !*directory) && !scene_has_consumer())return;
    if(engine==1){scene_time_add(SCENE_TIME_TICK,tick_start);extract_start=scene_time_now();end_eng1(tick);scene_time_add(SCENE_TIME_EXTRACT,extract_start);return;}
    if(engine!=3)return; /* TITLE has no scene reader. */
    if(!get_access){
        /* Module is already loaded by eng1_probe_driver.c. Never load a game DLL. */
        HMODULE m=GetModuleHandleA("hercules_eng3_diagnostic.dll");
        if(!m)m=GetModuleHandleA("eng3.dll"); /* source-marker-checked smoke loader */
        if(m)get_access=(SceneGetAccess)GetProcAddress(m,"hercules_scene_access_v1");
        if(!get_access){fprintf(stderr,"L2 scene: source-built ENG3 accessor missing\n");exit(2);}
    }
    a=get_access();if(a->version!=SCENE_ENGINE_ACCESS_VERSION || a->size!=sizeof(*a) || a->engine!=3 || a->view_size!=sizeof(view) || !a->read(&view)){
        fprintf(stderr,"L2 scene: ENG3 view unavailable\n");exit(2);
    }
    memset(&host,0,sizeof(host));scene_observe_finish(&host);
    if(tick==previous_tick && !host.epoch.reasons)return;
    if(map_key!=view.map->shapes_5c || tick<previous_tick ||
       (host.epoch.reasons&(SCENE_EPOCH_HEADER|SCENE_EPOCH_RESTART))){
        scene_free(assets);assets=NULL;map_key=view.map->shapes_5c;epoch++;scene_identity_reset();
    }
    if(!assets)assets=scene_extract_assets(&view,level,epoch);
    if(host.epoch.reasons)epoch++;
    host_textures(&host);
    snapshot=scene_extract_tick(&view,&host,assets,tick);
    if(!scene_validate(assets,assets->bytes) || !scene_validate(snapshot,snapshot->bytes)){
        fprintf(stderr,"L2 scene: invalid snapshot\n");exit(2);
    }
    scene_publish(assets,snapshot);completed_sequence++;
    /* Probe-only classic packet accounting, as end_eng1 (no ENG1 sprite scopes). */
    if(scene_coverage_enabled())scene_coverage_report(snapshot,NULL);
    if(directory && *directory){uint32_t label=sequence_labels?completed_sequence:tick;scene_dump(directory,assets,snapshot,save_tick(label),label);}
    scene_free(snapshot);previous_tick=tick;
}
