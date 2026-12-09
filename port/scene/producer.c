/* Release-safe, read-only producer certificates. No instruction observer,
 * page protection, guessed heap contents, file parser or gameplay call. */
#include "producer.h"
#include "producer_engine.h"
#include "scene_timing.h"
#include "../../src/pc/host_setup_storage.h"
#include "hercules_textures.h"
#include "scene_internal.h"
#include <windows.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
enum { VRAM=18*65536, LIVES=4096, RANGES=16384, ARCHIVE=1, CLUT=2, RLE=4, MOVE=8, EFFECT=32 };
typedef struct Life {uintptr_t owner,base;uint32_t bytes,id,seen,observed,dirty_window;} Life;
typedef struct Range {uint32_t life,offset,bytes;} Range;
static Life lives[LIVES];static Range ranges[RANGES];static uint32_t nr,next_life,scan,window_serial=1;
static unsigned char known[VRAM],input[VRAM],writer_engine[VRAM];
static uint32_t writer[VRAM],writer_tick[VRAM];
static uint32_t ne,engine,tick;static uintptr_t arena;static size_t arena_bytes;
static SceneTextureValidity *regions;static uint32_t capacity;
/* Per-page validity records are recomputed only after an upload, move or
 * assignment boundary changed that page; the emitted partition is unchanged. */
static unsigned char page_dirty[18]={1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1};
static SceneTextureValidity page_summary[18],clut_rows[32],*page_runs[18];
static uint32_t page_run_count[18],page_run_capacity[18];
static uint32_t row_life[32];static uint16_t row_key[32];static uint8_t row_proof[32];
static int enabled;
static uint32_t reads_total,deferred_count,deferred_certified; /* see deferred staging quadrants */
extern FILE *g_archive_stream;
size_t __cdecl scene_archive_fread(void *destination,size_t size,size_t count,FILE *stream)
{
    size_t read=fread(destination,size,count,stream);
    /* A sync service can return its requested size after a short member.
     * Only the actual CRT count is an input certificate. */
    if(stream==g_archive_stream && read && size && read<=((size_t)-1)/size)scene_producer_read(destination,read*size);
    return read;
}
static void fail(const char *s){fprintf(stderr,"Scene producer: %s\n",s);exit(2);}
static uint32_t life_id(void){if(next_life==UINT32_MAX)fail("source lifetime version exhausted");return ++next_life;}
static uint16_t u16(const void *p){uint16_t v;memcpy(&v,p,2);return v;}
static uint32_t u32(const void *p){uint32_t v;memcpy(&v,p,4);return v;}
/* Bound per engine binding; scene_producer_tick(engine,0) at every resolver
 * load clears it, so no lookup outlives its module. */
static SceneGetProducerView bound_view;static unsigned bound_engine;
static int view(SceneProducerView *v)
{
    HMODULE m;SceneGetProducerView get;if(engine!=3 && engine!=1)return 0;
    if(!bound_view || bound_engine!=engine){
        m=GetModuleHandleA(engine==1?"hercules_eng1_diagnostic.dll":"hercules_eng3_diagnostic.dll");
        if(!m)m=GetModuleHandleA(engine==1?"eng1.dll":"eng3.dll"); /* verified source-module smoke loader */
        if(!m)return 0;
        bound_view=(SceneGetProducerView)GetProcAddress(m,"hercules_scene_producers_v1");bound_engine=engine;
    }
    get=bound_view;
    return get && get(sizeof(*v),v) && v->version==3 && v->size==sizeof(*v);
}
static int within(uintptr_t p,size_t n){return p>=arena && p-arena<=arena_bytes && n<=arena_bytes-(p-arena);}
static Life *by_owner(uintptr_t owner)
{uint32_t i;for(i=0;i<LIVES;i++)if(lives[i].id && lives[i].owner==owner)return &lives[i];return NULL;}
static void refresh(void)
{
    unsigned j;uint32_t i;if(!enabled)return;++scan;
    for(j=0;j<4;j++){
        PoolWord *p=g_host_pool.starts[j],*end=g_host_pool.ends[j];
        if(!p)continue;
        if(!within((uintptr_t)p,0) || !within((uintptr_t)end,0))fail("pool owner outside arena");
        while(p<end){
            uint32_t words=p[0].descriptor&0x3fffffffu;Life *l;uintptr_t owner;
            if(!words || words>(uint32_t)(end-p))fail("pool descriptor extent");
            if(!(p[0].descriptor&0x80000000u)){
                if(words<2)fail("live pool header extent");owner=(uintptr_t)p[1].owner_slot;l=by_owner(owner);
                if(!l){for(i=0;i<LIVES;i++)if(!lives[i].id){l=&lives[i];break;}if(!l)fail("allocation certificate capacity");
                    memset(l,0,sizeof(*l));l->owner=owner;l->id=life_id();}
                l->base=(uintptr_t)(p+2);l->bytes=(words-2)*4;l->seen=scan;
            }p+=words;
        }
    }
    for(i=0;i<LIVES;i++)if(lives[i].id && lives[i].seen!=scan)lives[i].id=0;
    /* Drop certificates from ended lifetimes; IDs are never recycled. */
    for(i=0;i<nr;){uint32_t j;for(j=0;j<LIVES;j++)if(lives[j].id==ranges[i].life)break;
        if(j==LIVES)ranges[i]=ranges[--nr];else ++i;}
}
static Life *span(const void *p,size_t bytes)
{
    uintptr_t at=(uintptr_t)p;uint32_t i;if(!within(at,bytes))return NULL;
    for(i=0;i<LIVES;i++){Life *l=&lives[i];if(l->id && at>=l->base && at-l->base<=l->bytes && bytes<=l->bytes-(at-l->base))return l;}
    return NULL;
}
static int produced(const void *p,size_t bytes)
{
    Life *l=span(p,bytes);uint32_t at,end,i;if(!l || !l->observed)return 0;
    at=(uint32_t)((uintptr_t)p-l->base);end=at+(uint32_t)bytes;
    while(at<end){uint32_t next=at;for(i=0;i<nr;i++)if(ranges[i].life==l->id && ranges[i].offset<=at && ranges[i].offset+ranges[i].bytes>next)next=ranges[i].offset+ranges[i].bytes;
        if(next==at)return 0;at=next;}
    return 1;
}
void scene_producer_start(void *base,size_t bytes)
{arena=(uintptr_t)base;arena_bytes=bytes;enabled=1;}
void scene_producer_tick(unsigned e,uint32_t t){if(e!=engine||!t){bound_view=NULL;deferred_count=0;}engine=e;tick=t;}
void scene_producer_forget(void)
{memset(lives,0,sizeof(lives));nr=0;deferred_count=0;}
void scene_producer_allocate(void *owner,void *payload,size_t bytes)
{
    Life *l;uint64_t start;if(!enabled)return;start=scene_time_now();refresh();l=by_owner((uintptr_t)owner);
    if(l && l->base==(uintptr_t)payload && bytes<=l->bytes){l->id=life_id();l->observed=1;}
    scene_time_add(SCENE_TIME_PRODUCER,start);
}
void scene_producer_free(void *p)
{Life *l;uint64_t start;if(!enabled)return;start=scene_time_now();refresh();l=span(p,1);if(l && l->base==(uintptr_t)p)l->id=0;scene_time_add(SCENE_TIME_PRODUCER,start);}
void scene_producer_shrink(void *p,int discard)
{if(discard)scene_producer_free(p);}
static FILE *diagnostic_log(void)
{static FILE *log;static int opened;if(!opened){const char *p=getenv("HERCULES_PRODUCER_LOG");opened=1;if(p&&*p)log=fopen(p,"wb");}return log;}
void scene_producer_read(void *p,size_t bytes)
{
    Life *l;Range *r;uint32_t pending=0;if(!enabled || !bytes)return;refresh();l=span(p,bytes);
    /* A read after this window's first staging write may postdate a decode
     * from this lifetime: its claims stay UNKNOWN until the window ends. */
    if(engine==1 || engine==3){SceneProducerView w;pending=1;
        if(view(&w) && w.window_pending)memcpy(&pending,w.window_pending,4);}
    if(diagnostic_log())fprintf(diagnostic_log(),"{\"read\":%u,\"tick\":%u,\"engine\":%u,\"arena\":%d,\"life\":%u,\"observed\":%d,\"offset\":%u,\"life_bytes\":%u,\"pending\":%u}\n",
        (unsigned)bytes,tick,engine,within((uintptr_t)p,bytes),l?l->id:0,l?l->observed:0,l?(uint32_t)((uintptr_t)p-l->base):0,l?l->bytes:0,pending);
    if(!l || !l->observed)return;
    if(nr==RANGES)fail("archive certificate capacity");r=&ranges[nr++];r->life=l->id;
    r->offset=(uint32_t)((uintptr_t)p-l->base);r->bytes=(uint32_t)bytes;
    if(pending)l->dirty_window=window_serial;
    ++reads_total;
}
/* A bounded input certificate for the existing RLE producer, not a decoder:
 * no output is generated, no cache/animation/placement interpretation is run.
 * 03DA0/04CA0 write w*4 bytes on each of rows rows from a 0x400-byte scratch.
 * Require frame f's token stream to produce at least that much from fully read
 * input, and never overrun the scratch (the literal path has no bound check).
 * Parts with bit7 are not decoded and take no link. Fills part headers. */
static int frame_rle(const ActorResource *r,uint32_t f,const unsigned char **parts,uint32_t *count)
{
    const unsigned char *file,*base,*end,*s,*q;uint32_t d,n,k;
    *count=0;file=(const unsigned char *)r->references+4*(r->entry_count+1);base=file+4;end=file+r->file_length;
    if(!r->file_length || r->file_length<4*(uint32_t)(r->entry_count+2) || f>r->entry_count || !produced(file,r->file_length))return 0;
    d=u32(base+f*4);if(!d || (d>>8)>r->file_length-4)return 0;s=base+(d>>8);if(s+2>end)return 0;
    n=*s++;if(!n || (int8_t)*s<0)return 0;s+=1+*s*6;
    if(s+6>end)return 0;q=s+6;if(q+n*4>end)return 0;s=q+n*4;*parts=q;*count=n;
    for(k=0;k<n;k++,q+=4)if(!(q[0]&128)){
        uint32_t output=0,need=((q[0]&3)*2+2)*4*((q[0]&12)*2+8);
        for(;;){int8_t c;if(s>=end)return 0;c=(int8_t)*s++;if(c==2)break;
            if(c<=0)output++;else {if(s>=end)return 0;s++;output+=(uint8_t)c;}
            if(output>1024)return 0;
        }if(output<need)return 0;
    }
    return 1;
}
/* Staging window certificates. 03DA0/04CA0 decode parts into the 0x8000-byte
 * staging owner at window position pos (1024 bytes, 32 rows of 32 bytes),
 * quadrant slot=cell_order[bits]; 041D0/050D0 upload positions in list order.
 * A cell enters a window only when wholly free, so every quadrant bit a live
 * use-table chain holds in an uploaded cell was decoded in this window. A part
 * rectangle is certified only when its chain is the unique holder of its
 * quadrants, the cell mask holds them, its resource file is fully read before
 * the window's first staging write, and the frame's checked RLE stream fills
 * the rectangle. All other uploaded staging bytes are UNKNOWN. This replaces
 * a global gate that required every resource to be fully read. */
enum { HOLD_NONE=0,HOLD_UNPROVEN=0xfffffffeu,HOLD_CONFLICT=0xffffffffu };
static int staging_why,staging_claims,staging_parts; /* probe diagnostic */
/* Walk one use-table chain against the uploaded cells. Returns 1 when some
 * link names an uploaded cell. holder!=NULL records quadrant holders. */
static int chain_touches(const SceneProducerView *v,uint16_t link,const int *pos_of,uint32_t (*holder)[4],uint32_t who)
{
    int touches=0,steps=0;
    /* 03DA0 links hold bits 1,2,4,8,3,12,5,9 or 15; zero is no chain
     * (048A0 marks a frame's use count before its decode returns). */
    while(link!=0xffff && steps++<256){uint16_t k=link>>4,bits=link&15;int s;
        if(k>255 || !bits)break;
        if(pos_of[k]>=0){touches=1;if(holder)for(s=0;s<4;s++)if(bits&(1u<<s)){uint32_t *h=&holder[pos_of[k]][s];*h=*h==HOLD_NONE?who:HOLD_CONFLICT;}}
        link=v->cells[k*6+2+(v->cell_order[bits]&3)];
    }
    return touches;
}
static int claim_proven(const ActorResource *r,const Life *life,uint32_t f,const unsigned char **parts,uint32_t *count)
{return life->observed && life->dirty_window!=window_serial && frame_rle(r,f,parts,count);}
/* A frame's parts against its use-table chain: each non-bit7 part takes the
 * next link, lies inside the quadrants its link bits name, and the cell mask
 * holds them; the chain must end at 0xFFFF. Returns the part count or -1.
 * retired: the chain was released instead, so the mask holds none of them
 * (03CD0 release 05310/04410 clears live_mask along the same links). */
typedef struct ChainPart {uint16_t cell;uint8_t slot,width,height,bits;} ChainPart;
static int chain_walk(const SceneProducerView *v,uint16_t link,const unsigned char *parts,uint32_t count,ChainPart *out,int retired)
{
    uint32_t p,m=0;
    for(p=0;p<count;p++){unsigned c=parts[p*4];uint16_t k,bits;int x0,y0,w,rows,touched=0,s,q;
        if(c&128)continue;if(link==0xffff)return -1;
        k=link>>4;bits=link&15;if(k>255 || !bits)return -1;s=v->cell_order[bits]&3;
        w=((c&3)*2+2)*4;rows=(c&12)*2+8;x0=(s&1)*16;y0=(s>>1)*16;
        if(x0+w>32 || y0+rows>32)return -1;
        for(q=0;q<4;q++)if(((q&1)?x0+w>16:x0<16) && ((q>>1)?y0+rows>16:y0<16))touched|=1<<q;
        if((touched&~bits) || (v->cells[k*6]&bits)!=(retired?0:bits))return -1;
        /* 04CA0 picks the link bits from the part's size class (quad): a free
         * quadrant (1/2/4/8), 3 or 12, 5 or 9, else a new cell with ENG3
         * 0x39AB8 {1,3,5,15}[quad]. A retired walk must reproduce exactly that
         * class, not merely fit inside the quadrants. */
        if(retired){int quad=((c>>1)&1)+((c>>2)&2);
            if(quad==0?(bits!=1&&bits!=2&&bits!=4&&bits!=8):quad==1?(bits!=3&&bits!=12):quad==2?(bits!=5&&bits!=9):bits!=15)return -1;}
        out[m].cell=k;out[m].slot=(uint8_t)s;out[m].width=(uint8_t)w;out[m].height=(uint8_t)rows;out[m].bits=(uint8_t)bits;m++;
        link=v->cells[k*6+2+s];
    }
    return link==0xffff?(int)m:-1;
}
static int chain_parts(const SceneProducerView *v,uint16_t link,const unsigned char *parts,uint32_t count,ChainPart *out)
{return chain_walk(v,link,parts,count,out,0);}
/* Use-table links (b_02) as they were at the last window end, per resource
 * table. 03CD0 writes b_02 only after a decode (04CA0) returns and release
 * keeps it, so a link that differs from this copy was decoded since. */
static uint16_t *window_links[10];static const void *window_links_owner[10];static uint32_t window_links_count[10],retired_certified;
static void remember_links(const SceneProducerView *v)
{
    uint32_t i,f;
    for(i=0;i<10;i++){const ActorResource *r=i<v->resource_count?&v->resources[i]:NULL;const uint16_t *use;
        window_links_owner[i]=NULL;if(!r || !r->references)continue;use=(const uint16_t *)r->references;
        if(!span(use,4*((size_t)r->entry_count+1)))continue;
        if(window_links_count[i]<(uint32_t)r->entry_count+1){uint16_t *n=realloc(window_links[i],((size_t)r->entry_count+1)*2);if(!n)fail("link copy allocation");
            window_links[i]=n;window_links_count[i]=(uint32_t)r->entry_count+1;}
        for(f=0;f<=r->entry_count;f++)window_links[i][f]=use[f*2+1];
        window_links_owner[i]=r->references;
    }
}
static int decoded_since_window(const ActorResource *r,uint32_t i,uint32_t f)
{return i<10 && window_links_owner[i]==r->references && f<window_links_count[i] && window_links[i][f]!=((const uint16_t *)r->references)[f*2+1];}
/* Retired chains (lane e3own). 03CD0 decodes an actor's frame during the
 * 08B20 draw and the actor can be removed later in the same dispatch: its
 * release (05310/04410) clears live_mask along the chain but keeps b_02 and
 * the cell links, and the frame-end 041D0 flushes the window after that. The
 * host still rasterizes the frame's packets from those uploaded bytes (L2
 * target dummy: frame 431 at tick 701, when the dummy breaks), so they are
 * that frame's decode. A released chain is certified only when
 * - its b_02 changed since the last window end (03CD0 stores b_02 only after
 *   a decode returns, so the head was decoded in this window),
 * - its use count is 0 and every walked quadrant is mask-free,
 * - every walked cell is in this window's cell list,
 * - the walk reproduces the frame's checked RLE parts with 04CA0's exact
 *   quadrant classes and ends at 0xFFFF, the resource file read before the
 *   window (claim_proven), and
 * - no live chain and no other released chain decoded in this window walks
 *   any of its quadrants (a released b_02 unchanged since the last window end
 *   names an older decode whose cells were reallocated; it holds nothing).
 * out receives RLE only for this upload's final positions of its cells.
 * Residual limit: a frame re-decoded in this window into its previous head
 * keeps an unchanged b_02 and is not seen as a holder. */
static void retired_window(const SceneProducerView *v,uint32_t first,uint32_t total,const int *pos_of,unsigned char *out)
{
    int in_window[256];uint32_t holder[32][4],i,f,t;
    for(i=0;i<256;i++)in_window[i]=-1;
    for(t=0;t<total;t++)if(v->window_cells[t]<256)in_window[v->window_cells[t]]=(int)t;
    for(t=0;t<32;t++)holder[t][0]=holder[t][1]=holder[t][2]=holder[t][3]=HOLD_NONE;
    for(i=0;i<v->resource_count;i++){const ActorResource *r=&v->resources[i];const uint16_t *use;
        if(!r->references)continue;use=(const uint16_t *)r->references;if(!span(use,4*((size_t)r->entry_count+1)))return;
        for(f=0;f<=r->entry_count;f++){uint16_t link=use[f*2+1];
            if(link==0xffff || !(link&15) || (!use[f*2] && !decoded_since_window(r,i,f)))continue;
            chain_touches(v,link,in_window,holder,use[f*2]?HOLD_UNPROVEN:(i<<16|f)+1);
        }
    }
    for(i=0;i<v->resource_count;i++){const ActorResource *r=&v->resources[i];const uint16_t *use;Life *life;
        if(!r->references)continue;use=(const uint16_t *)r->references;life=span(use,4*((size_t)r->entry_count+1));
        for(f=0;f<=r->entry_count;f++){uint16_t link=use[f*2+1];const unsigned char *parts;uint32_t count,p,who=(i<<16|f)+1;ChainPart cp[256];int m,ok=1,q;
            if(use[f*2] || link==0xffff || !(link&15) || !decoded_since_window(r,i,f) || !chain_touches(v,link,in_window,NULL,0))continue;
            if(!claim_proven(r,life,f,&parts,&count) || (m=chain_walk(v,link,parts,count,cp,1))<0)continue;
            for(p=0;p<(uint32_t)m && ok;p++){if(in_window[cp[p].cell]<0){ok=0;break;}
                for(q=0;q<4;q++)if((cp[p].bits&(1u<<q)) && holder[in_window[cp[p].cell]][q]!=who)ok=0;}
            if(!ok)continue;
            for(p=0;p<(uint32_t)m;p++)if(pos_of[cp[p].cell]>=0 && in_window[cp[p].cell]==(int)first+pos_of[cp[p].cell]){
                int y,x0=(cp[p].slot&1)*16,y0=(cp[p].slot>>1)*16;
                for(y=0;y<cp[p].height;y++)memset(out+pos_of[cp[p].cell]*1024+(y0+y)*32+x0,RLE,cp[p].width);
                retired_certified++;}
        }
    }
}
/* Mid-decode window overflow. 04CA0's allocation path ('got', cnt>=0x20)
 * flushes the full window through 050D0 while the decoding frame's chain head
 * is still its local 'first'; 03CD0 stores it (use->b_02, use->a_00++) only
 * after 04CA0 returns. So at that flush the in-progress frame's quadrants are
 * mask-held but no use-table chain holds them, and they stay UNKNOWN. Record
 * exactly those quadrants (mask-held, no live holder, final position of the
 * cell in this window) with the upload event, window serial and read count.
 * They are certified later only when, before any further archive read and
 * with the VRAM bytes still from that event, one proven live chain is their
 * unique holder and its whole chain matches its frame's RLE parts:
 * - after this flush the cell is in no window list, so no decode can link a
 *   quadrant of it unless the whole cell is freed and re-enters a window
 *   (excluded: current window cells are refused; a later flush rewrites it);
 * - a chain that held the quadrant at this flush would not have left it open,
 *   and a use entry becomes live from zero only through a decode;
 * - the decode ran after this window's first staging write; a read during
 *   the window marks the life dirty for this serial, a later read changes
 *   reads_total. Unresolved records are discarded at the tick's partition. */
enum { DEFER=128 };
typedef struct Deferred {uint32_t event,serial,reads;uint16_t cell,bits;int16_t x_words,y,entry_y;} Deferred;
static Deferred deferred[DEFER];
static uint32_t address(HERC_TEX_ROW_MAPPING mapping,int xb,int y);
static void defer_open(const SceneProducerView *v,const int16_t *rect,uint32_t first,uint32_t runs,const int *pos_of,uint32_t (*holder)[4],uint32_t id)
{
    uint32_t j;int s;
    for(j=0;j<runs;j++){uint16_t k=v->window_cells[first+j],open=0;
        if(pos_of[k]!=(int)j)continue;
        for(s=0;s<4;s++)if(holder[j][s]==HOLD_NONE && (v->cells[k*6]&(1u<<s)))open|=(uint16_t)(1u<<s);
        if(open && deferred_count<DEFER){Deferred *d=&deferred[deferred_count++];
            d->event=id;d->serial=window_serial;d->reads=reads_total;d->cell=k;d->bits=open;
            d->x_words=rect[0];d->y=(int16_t)(rect[1]+j*32);d->entry_y=rect[1];}
    }
}
/* window: the cells of the window now being built or flushed, [0,window). */
static void resolve_deferred(const SceneProducerView *v,uint32_t window)
{
    uint32_t holder[DEFER][4],i,d,f;int of[256];
    if(!deferred_count || !v->cells || !v->cell_order || !v->window_cells || window>32)return;
    for(i=0;i<256;i++)of[i]=-1;
    for(d=0;d<deferred_count;d++){of[deferred[d].cell]=(int)d;holder[d][0]=holder[d][1]=holder[d][2]=holder[d][3]=HOLD_NONE;}
    for(i=0;i<window;i++)if(v->window_cells[i]<256)of[v->window_cells[i]]=-1;
    for(i=0;i<v->resource_count;i++){const ActorResource *r=&v->resources[i];const uint16_t *use;
        if(!r->references)continue;use=(const uint16_t *)r->references;
        if(!span(use,4*((size_t)r->entry_count+1)))return;
        for(f=0;f<=r->entry_count;f++)if(use[f*2] && use[f*2+1]!=0xffff)chain_touches(v,use[f*2+1],of,holder,(i<<16|f)+1);
    }
    for(i=0;i<v->resource_count;i++){const ActorResource *r=&v->resources[i];const uint16_t *use;Life *life;
        if(!r->references)continue;use=(const uint16_t *)r->references;life=span(use,4*((size_t)r->entry_count+1));
        for(f=0;f<=r->entry_count;f++){uint16_t link=use[f*2+1];ChainPart cp[256];const unsigned char *parts;uint32_t count,p,who=(i<<16|f)+1;int m,ok=1,q;
            if(!use[f*2] || link==0xffff || !chain_touches(v,link,of,NULL,0) || !life->observed || !frame_rle(r,f,&parts,&count))continue;
            if((m=chain_parts(v,link,parts,count,cp))<0)continue;
            for(p=0;p<(uint32_t)m;p++)if(of[cp[p].cell]>=0)for(q=0;q<4;q++)if((cp[p].bits&(1u<<q)) && holder[of[cp[p].cell]][q]!=who)ok=0;
            if(!ok)continue;
            for(p=0;p<(uint32_t)m;p++){Deferred *e;HERC_TEX_ROW_MAPPING mapping;int x,y,x0=(cp[p].slot&1)*16,y0=(cp[p].slot>>1)*16;
                if(of[cp[p].cell]<0)continue;e=&deferred[of[cp[p].cell]];
                if((cp[p].bits&~e->bits) || e->reads!=reads_total || life->dirty_window==e->serial)continue;
                mapping=herc_tex_row_mapping_for_entry_y(e->entry_y);
                for(y=0;y<cp[p].height;y++)for(x=0;x<cp[p].width;x++){uint32_t at=address(mapping,e->x_words*2+x0+x,e->y+y0+y);
                    if(writer[at]==e->event){known[at]=RLE;page_dirty[at>>16]=1;}}
                e->bits&=(uint16_t)~cp[p].bits;deferred_certified++; /* once per part */
            }
        }
    }
}
static uint32_t staging_window(const SceneProducerView *v,const int16_t *rect,uint32_t offset,uint32_t n,unsigned char *out,uint32_t id)
{
    uint32_t first,runs,pending,total,j,i,proven=0,claim=0;uint32_t holder[32][4];int pos_of[256];
    staging_claims=staging_parts=0;
    if(!v->cells || !v->cell_order || !v->window_cells || !v->window_pending){staging_why=11;return 0;}
    if(offset%1024 || rect[2]!=16 || rect[3]%32 || n!=(uint32_t)rect[3]*32){staging_why=12;return 0;}
    memcpy(&pending,v->window_pending,4);first=offset/1024;runs=(uint32_t)rect[3]/32;
    if(pending>32 || first+runs+pending>32){staging_why=13;return 0;}total=first+runs+pending;
    for(i=0;i<256;i++)pos_of[i]=-1;
    for(j=0;j<runs;j++){uint16_t k=v->window_cells[first+j];uint32_t t;
        if(k>255 || ((k>>4)+0x30)<<4!=(uint16_t)rect[0] || (uint32_t)(k&15)<<5!=(uint32_t)(uint16_t)rect[1]+j*32){staging_why=14;return 0;}
        for(t=first+j+1;t<total;t++)if(v->window_cells[t]==k)break;
        if(t==total)pos_of[k]=(int)j; /* a later position of the same cell is the final writer */
        holder[j][0]=holder[j][1]=holder[j][2]=holder[j][3]=HOLD_NONE;
    }
    /* Every live chain, proven or not, holds its quadrants; two holders of
     * one quadrant leave it UNKNOWN. Holder id is (resource<<16|frame)+1. */
    for(i=0;i<v->resource_count;i++){const ActorResource *r=&v->resources[i];const uint16_t *use;uint32_t f;Life *life;
        if(!r->references)continue;use=(const uint16_t *)r->references;
        life=span(use,4*((size_t)r->entry_count+1));if(!life){staging_why=15;return 0;}
        for(f=0;f<=r->entry_count;f++){const unsigned char *parts;uint32_t count;
            if(!use[f*2] || use[f*2+1]==0xffff || !chain_touches(v,use[f*2+1],pos_of,NULL,0))continue;
            chain_touches(v,use[f*2+1],pos_of,holder,claim_proven(r,life,f,&parts,&count)?(i<<16|f)+1:HOLD_UNPROVEN);
        }
    }
    defer_open(v,rect,first,runs,pos_of,holder,id);
    retired_window(v,first,total,pos_of,out);
    /* Certify each proven chain's part rectangles in uploaded positions, only
     * after its whole chain matched the frame's parts and ended at 0xFFFF. */
    for(i=0;i<v->resource_count;i++){const ActorResource *r=&v->resources[i];const uint16_t *use;uint32_t f;Life *life;
        if(!r->references)continue;use=(const uint16_t *)r->references;life=span(use,4*((size_t)r->entry_count+1));
        for(f=0;f<=r->entry_count;f++){uint16_t link=use[f*2+1];ChainPart cp[256];
            const unsigned char *parts;uint32_t count,p,who=(i<<16|f)+1;int m,ok=1,q;
            if(!use[f*2] || link==0xffff || !chain_touches(v,link,pos_of,NULL,0) || !claim_proven(r,life,f,&parts,&count))continue;
            claim++;
            if((m=chain_parts(v,link,parts,count,cp))<0)continue;
            for(p=0;p<(uint32_t)m;p++)if(pos_of[cp[p].cell]>=0)for(q=0;q<4;q++)if((cp[p].bits&(1u<<q)) && holder[pos_of[cp[p].cell]][q]!=who)ok=0;
            if(!ok)continue;
            for(p=0;p<(uint32_t)m;p++)if(pos_of[cp[p].cell]>=0){int y,x0=(cp[p].slot&1)*16,y0=(cp[p].slot>>1)*16;
                for(y=0;y<cp[p].height;y++)memset(out+pos_of[cp[p].cell]*1024+(y0+y)*32+x0,RLE,cp[p].width);
                proven+=cp[p].width*cp[p].height;staging_parts++;}
        }
    }
    staging_claims=(int)claim;staging_why=0;return proven;
}
static unsigned palette_proof(const SceneProducerView *v,unsigned row,uint32_t life)
{
    uint16_t key=v->keys[row];const ActorResource *r;const unsigned char *file,*base,*end,*pals,*q;uint32_t count,index=key>>8;
    if(key==65535){row_proof[row]=0;return 0;}
    if(row_life[row]==life && row_key[row]==key && row_proof[row])return row_proof[row];
    row_proof[row]=0;
    if(key==v->seed_key && v->seed && v->seed_count==32)goto good;
    if(index>=v->resource_count)return 0;r=&v->resources[index];if(!r->references)return 0;
    file=(const unsigned char *)r->references+4*(r->entry_count+1);base=file+4;end=file+r->file_length;
    if(r->file_length<8 || !produced(file,r->file_length))return 0;
    pals=base+4+u16(base)*4+8;if(pals<file || pals+2*(key&255)+2>end)return 0;
    q=base+u16(pals+2*(key&255));if(q<file || q+4>end)return 0;count=u16(q);
    if(!count || count>256 || q+4+2*count>end)return 0;
good:
    row_life[row]=life;row_key[row]=key;row_proof[row]=CLUT;return CLUT;
}
/* 027A0 uploads e->image (+0x64, 0x400 bytes) from its 0x800 owner. The
 * only image writer is 02B30 (FUNCTION_MATCH) on a 02500 zero-filled image:
 * it clears the previous rows and writes rows (+0x34, 0..16) of width
 * pattern[0] dwords at row*(0x80/rows*4), each 0xFF00FFFF if the pattern
 * dword is nonzero else 0. Certify the uploaded span only when the whole live
 * image equals that output for the current pattern (+0x6C, static data in the
 * bound engine module image) and rows. Anything else stays UNKNOWN. */
static int effect_image(const SceneProducerView *v,uintptr_t s,uint32_t n)
{
    uint32_t node,guard=0;HMODULE m=GetModuleHandleA("hercules_eng1_diagnostic.dll");
    if(!m)m=GetModuleHandleA("eng1.dll");
    if(!v->effect_head||!m)return 0;node=*v->effect_head;
    while(node && node!=0xffffffffu && ++guard<=4096){
        const unsigned char *a=(const unsigned char *)(uintptr_t)node;uint32_t image;
        if(!scene_mapped(a,0x70))return 0;image=u32(a+0x64);
        if((u32(a+0x54)&0x800u) && image && s>=image && s-image<0x400 && n<=0x400-(s-image)){
            unsigned char expected[0x400];const int32_t *pattern=(const int32_t *)(uintptr_t)u32(a+0x6c);uint32_t rows=u16(a+0x34),r,c,step;int32_t width;
            MEMORY_BASIC_INFORMATION info;
            if(rows>16||!pattern||!scene_mapped(pattern,4)||!VirtualQuery(pattern,&info,sizeof(info))||info.AllocationBase!=(void *)m)return 0;
            memcpy(&width,pattern,4);memset(expected,0,sizeof(expected));
            if(rows){step=0x80/rows*4;if(width<0||(width&&(uint64_t)(rows-1)*step+(uint64_t)width*4>0x400)||!scene_mapped(pattern,4+(size_t)rows*width*4))return 0;
                for(r=0;r<rows;r++)for(c=0;c<(uint32_t)width;c++){uint32_t value=pattern[1+r*width+c]?0xff00ffffu:0;memcpy(expected+r*step+c*4,&value,4);}}
            if(!scene_mapped((const void *)(uintptr_t)image,0x400)||memcmp((const void *)(uintptr_t)image,expected,0x400))return 0;
            return 1;
        }
        node=u32(a+0x68);
    }
    return 0;
}
static uint32_t event(void)
{
    if(ne==UINT32_MAX)fail("upload version exhausted");return ++ne;
}
static uint32_t address(HERC_TEX_ROW_MAPPING mapping,int xb,int y)
{
    uint32_t a;if(!herc_tex_row_byte_address(mapping,xb>>1,y,xb&1,&a) || a<HERC_TEX_MAP_BASE || a-HERC_TEX_MAP_BASE>=VRAM)fail("VRAM address extent");
    return a-HERC_TEX_MAP_BASE;
}
static void upload_certificates(const void *rectangle,const void *source);
void scene_producer_upload(const void *rectangle,const void *source)
{uint64_t start=scene_time_now();upload_certificates(rectangle,source);scene_time_add(SCENE_TIME_PRODUCER,start);}
static void upload_certificates(const void *rectangle,const void *source)
{
    const int16_t *r=rectangle;SceneProducerView v;uint32_t n,i,id;int row,b;
    HERC_TEX_ROW_MAPPING mapping;if(!enabled)return;if(r[2]<=0 || r[3]<=0)return;
    n=(uint32_t)r[2]*r[3]*2;if(n>VRAM)fail("upload source extent");refresh();memset(input,0,n);
    /* 1FC90 uploads a fixed128KiB even when the archive member/owner ends
     * earlier (FOREST/VORTEX). Preserve only the proven owned/read prefix;
     * rejecting the whole span loses valid artwork, certifying its tail
     * would invent bytes. Other producer classes retain their full bounds. */
    {Life *l=span(source,1);if(l && l->observed){uint32_t start=(uint32_t)((uintptr_t)source-l->base),limit=l->bytes-start;
        if(limit>n)limit=n;
        for(i=0;i<nr;i++)if(ranges[i].life==l->id){uint32_t a=ranges[i].offset,z=a+ranges[i].bytes;
            if(a<start)a=start;if(z>start+limit)z=start+limit;if(z>a)memset(input+a-start,ARCHIVE,z-a);}
    }}
    id=event();
    if(view(&v)){
        uintptr_t s=(uintptr_t)source;uint32_t window=0;
        int staged=v.staging && s>=(uintptr_t)v.staging && s-(uintptr_t)v.staging<32768 && n<=32768-(s-(uintptr_t)v.staging);
        /* Before this upload: resolve quadrants left open by an earlier
         * mid-decode flush, excluding cells of the window now being built
         * or flushed ([0, flushed position + this run + still pending)). */
        if(v.window_pending)memcpy(&window,v.window_pending,4);
        if(staged)window+=(uint32_t)(s-(uintptr_t)v.staging)/1024+(uint32_t)r[3]/32;
        resolve_deferred(&v,window);
        if(staged){
            /* ENG3 1A330 / ENG1 1F0F0 allocate and clear this whole owner;
             * every later staging byte comes from 03DA0/04CA0 part decodes. */
            Life *l=span(v.staging,32768);uint32_t pending;memset(input,0,n);
            if(l && l->observed && l->owner==(uintptr_t)v.staging_owner)staging_window(&v,r,(uint32_t)(s-(uintptr_t)v.staging),n,input,id);else staging_why=1;
            /* A flush that leaves nothing pending ends the window. */
            if(v.window_pending){memcpy(&pending,v.window_pending,4);if(!pending){++window_serial;remember_links(&v);}}
        }
        if(v.palette && s>=(uintptr_t)v.palette && s-(uintptr_t)v.palette<32*512 && n<=32*512-(s-(uintptr_t)v.palette)){
            Life *l=span(v.palette,32*512);if(l && l->observed && l->owner==(uintptr_t)v.palette_owner){
                uint32_t first=(uint32_t)(s-(uintptr_t)v.palette);
                for(i=0;i<32;i++){uint32_t a=i*512,z=a+512;if(a<first)a=first;if(z>first+n)z=first+n;
                    if(z>a)memset(input+a-first,palette_proof(&v,i,l->id),z-a);}
            }
        }
        if(effect_image(&v,s,n))memset(input,EFFECT,n);
    }
    mapping=herc_tex_row_mapping_for_entry_y(r[1]);
    {   /* Probe diagnostic only: which producer class proved this upload. */
        FILE *log=diagnostic_log();
        if(log){uint32_t proven=0,k;Life *l=span(source,1);uintptr_t s=(uintptr_t)source;int in_staging=0,in_palette=0;SceneProducerView w;
            for(k=0;k<n;k++)proven+=input[k]!=0;
            if(view(&w)){in_staging=w.staging&&s>=(uintptr_t)w.staging&&s-(uintptr_t)w.staging<32768;in_palette=w.palette&&s>=(uintptr_t)w.palette&&s-(uintptr_t)w.palette<32*512;}
            fprintf(log,"{\"event\":%u,\"tick\":%u,\"engine\":%u,\"rect\":[%d,%d,%d,%d],\"bytes\":%u,\"proven\":%u,\"arena\":%d,\"life\":%u,\"observed\":%d,\"life_offset\":%u,\"staging\":%d,\"why\":%d,\"claims\":%d,\"parts\":%d,\"window\":%u,\"palette\":%d,\"deferred\":%u,\"deferred_certified\":%u,\"retired_certified\":%u}\n",
                id,tick,engine,r[0],r[1],r[2],r[3],n,proven,within(s,1),l?l->id:0,l?l->observed:0,l?(uint32_t)(s-l->base):0,in_staging,staging_why,staging_claims,staging_parts,window_serial,in_palette,deferred_count,deferred_certified,retired_certified);}
    }
    n=0;
    for(row=0;row<r[3];row++)for(b=0;b<r[2]*2;b++,n++){
        uint32_t at=address(mapping,r[0]*2+b,r[1]+row);known[at]=input[n];page_dirty[at>>16]=1;writer[at]=id;writer_tick[at]=tick;writer_engine[at]=(unsigned char)engine;
    }
}
static void move_certificates(const void *rectangle,int x,int y);
void scene_producer_move(const void *rectangle,int x,int y)
{uint64_t start=scene_time_now();move_certificates(rectangle,x,y);scene_time_add(SCENE_TIME_PRODUCER,start);}
static void move_certificates(const void *rectangle,int x,int y)
{
    const int16_t *r=rectangle;int row,b;uint32_t id;HERC_TEX_ROW_MAPPING mapping;
    if(!enabled || r[3]<=0)return;id=event();mapping=herc_tex_row_mapping_for_entry_y(r[1]);
    for(row=0;row<r[3];row++){
        int fast=((((r[0]+r[2]-1)^r[0])&~127)==0 && (((x+r[2]-1)^x)&~127)==0);
        for(b=0;b<r[2]*2;){unsigned char temp[4];int k,n=fast && r[2]*2-b>=4?4:1;
            for(k=0;k<n;k++)temp[k]=known[address(mapping,r[0]*2+b+k,r[1]+row)];
            for(k=0;k<n;k++){uint32_t at=address(mapping,x*2+b+k,y+row);known[at]=temp[k]?(temp[k]|MOVE):0;page_dirty[at>>16]=1;writer[at]=id;writer_tick[at]=tick;writer_engine[at]=(unsigned char)engine;}
            b+=n;
        }
    }
}
const unsigned char *scene_producer_mask(void){return known;}
static void fill(SceneTextureValidity *r,uint32_t epoch,uint32_t kind,uint32_t id,uint32_t a,uint32_t n,uint32_t b,uint32_t m)
{
    uint32_t i,j=0,last=0,flags=0,last_tick=UINT32_MAX,last_engine=0;
    memset(r,0,sizeof(*r));r->kind=kind;r->id=id;r->generation=epoch;r->offset[0]=a;r->offset[1]=b;r->bytes[0]=n;r->bytes[1]=m;r->total=n+m;r->flags=1;r->first_unknown=UINT32_MAX;
    for(i=0;i<n+m;i++){uint32_t at=i<n?a+i:b+i-n;if(known[at]){j++;flags|=known[at];}else if(r->first_unknown==UINT32_MAX)r->first_unknown=i;
        if(writer[at]>last){last=writer[at];last_tick=writer_tick[at];last_engine=writer_engine[at];}}
    r->covered=j;r->state=j==n+m?SCENE_INITIALISED:SCENE_UNKNOWN;r->flags|=flags<<8;
    r->upload_event=last;r->upload_tick=last_tick;r->flags|=last_engine<<16;
}
static SceneTextureValidity *emit(uint32_t *count,const SceneTextureValidity *cached,uint32_t epoch)
{
    SceneTextureValidity *r;
    if(*count==capacity){capacity=capacity?capacity*2:1024;regions=realloc(regions,capacity*sizeof(*regions));if(!regions)fail("region allocation");}
    r=&regions[(*count)++];*r=*cached;r->generation=epoch;return r;
}
static void page_records(uint32_t page)
{
    uint32_t at=page*65536,limit=at+65536;
    fill(&page_summary[page],0,1,page,at,65536,0,0);page_run_count[page]=0;
    while(at<limit){uint32_t end=at+1;
        while(end<limit && known[end]==known[at] && writer[end]==writer[at])end++;
        if(page_run_count[page]==page_run_capacity[page]){page_run_capacity[page]=page_run_capacity[page]?page_run_capacity[page]*2:64;
            page_runs[page]=realloc(page_runs[page],page_run_capacity[page]*sizeof(SceneTextureValidity));if(!page_runs[page])fail("region allocation");}
        fill(&page_runs[page][page_run_count[page]++],0,3,page,at,end-at,0,0);at=end;
    }
}
static const SceneTextureValidity *partition(uint32_t epoch,uint32_t *count);
const SceneTextureValidity *scene_producer_regions(uint32_t epoch,uint32_t *count)
{uint64_t start=scene_time_now();const SceneTextureValidity *r=partition(epoch,count);scene_time_add(SCENE_TIME_REGIONS,start);return r;}
static const SceneTextureValidity *partition(uint32_t epoch,uint32_t *count)
{
    uint32_t i,k;SceneProducerView v;int have=view(&v);*count=0;
    if(have){uint32_t window=0;if(v.window_pending)memcpy(&window,v.window_pending,4);resolve_deferred(&v,window);if(!window)remember_links(&v);}
    deferred_count=0; /* every decode has returned by the tick's end */
    /* Assignment is a logical lifetime boundary even when old raw bytes are
     * still in VRAM. Never permit unassigned rows from a replacement cache. */
    if(have)for(i=0;i<32;i++)if(v.keys[i]==65535){unsigned char *a=known+0x60000+(224+i)*256,*b=known+0x70000+(224+i)*256;
        for(k=0;k<256;k++)if(a[k]||b[k])break;
        if(k<256){memset(a,0,256);memset(b,0,256);page_dirty[6]=page_dirty[7]=1;}}
    if(page_dirty[6]||page_dirty[7])for(i=0;i<32;i++)fill(&clut_rows[i],0,2,i,0x60000+(224+i)*256,256,0x70000+(224+i)*256,256);
    for(i=0;i<18;i++)if(page_dirty[i]){page_records(i);page_dirty[i]=0;}
    for(i=0;i<18;i++)emit(count,&page_summary[i],epoch);
    for(i=0;i<32;i++){SceneTextureValidity *r=emit(count,&clut_rows[i],epoch);if(have && v.keys[i]!=65535)r->flags|=2;}
    for(i=0;i<18;i++)for(k=0;k<page_run_count[i];k++)emit(count,&page_runs[i][k],epoch);
    return regions;
}
