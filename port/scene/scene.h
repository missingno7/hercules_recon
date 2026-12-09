/* Read-only engine scene boundary. Little-endian, pointer-free owned blobs.
 * This is L2 version 1, distinct from diagnostic port/render/SceneFrame v1. */
#ifndef HERCULES_SCENE_H
#define HERCULES_SCENE_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
enum { SCENE_VERSION = 1, SCENE_MAX_SECTIONS = 32 };
enum SceneBlobKind { SCENE_ASSETS = 1, SCENE_TICK = 2 };
enum SceneSectionKind {
    SCENE_MESHES = 1, SCENE_PACKED_POINTS, SCENE_FACES, SCENE_MATERIALS,
    SCENE_LANES, SCENE_LANE_WORDS, SCENE_LAYERS, SCENE_LAYER_STREAMS,
    SCENE_TRACK_CELLS, SCENE_OBJECT_SHAPES, SCENE_OBJECT_POINTS,
    SCENE_SINE, SCENE_CELL_ATTRIBUTES, SCENE_CELL_SHADES,
    SCENE_CAMERA = 20, SCENE_RANGES, SCENE_ACTORS,
    SCENE_SPRITE_PARTS, SCENE_RESOURCES, SCENE_COLORS, SCENE_VRAM,
    SCENE_PALETTE_RGB, SCENE_CLUT_REMAP, SCENE_SHADE_LUT, SCENE_BLEND_LUTS,
    SCENE_EFFECTS, SCENE_OVERLAYS, SCENE_HUD_STATE,
    SCENE_OVERLAY_ITEMS, SCENE_EFFECTIVE_CAMERA, SCENE_ACTOR_POSES,
    SCENE_SUBMISSIONS, SCENE_OBJECT_BLOCKS, SCENE_OBJECT_FACES,
    SCENE_OBJECT_CACHE, SCENE_EPOCH, SCENE_SUBMISSION_PARTS,
    SCENE_MORPH_POINTS, SCENE_OBJECT_INSTANCES, SCENE_PREMOVE_ACTORS, SCENE_PREMOVE_POSES,
    SCENE_ACTOR_RENDER_INFO, SCENE_PREMOVE_PARTS, SCENE_SPRITE_ORIGINS, SCENE_BACKDROP_STATE,
    SCENE_PALETTE_CACHE, SCENE_PREMOVE_RENDER_INFO, SCENE_SPRITE_PROJECTION,
    SCENE_TEXTURE_VALIDITY,
    SCENE_ENG1_STATE, SCENE_ENG1_CELLS, SCENE_ENG1_BACKDROP, SCENE_ENG1_TILE_WORDS, SCENE_ENG1_CLEAR,
    SCENE_ENG1_RESIDENT_CELLS, SCENE_ENG1_RETAINED_ROWS,
    SCENE_ENG1_SPRITES, SCENE_ENG1_SPRITE_PARTS,
    SCENE_ENG1_MESH_SELECTORS, SCENE_ENG1_CELL_BASIS, SCENE_ENG1_COLORS,
    SCENE_ENG1_PARALLAX_ITEMS, /* SceneOverlayItem[], authored 3C600/3C980 strips */
    SCENE_ENG1_BACKDROP_ANCHORS, /* SceneEng1BackdropAnchor[], known 1EFE0 writer */
    SCENE_ENG1_CELL_VISITS, /* SceneEng1CellVisit[], wrapped source selection */
    SCENE_ENG1_OBJECT_POSES, /* SceneEng1ObjectPose[], 31330/31470 processing order */
    SCENE_ENG1_OBJECT_STREAMS, /* uint8_t[], copied +5C handler streams (modes2/5/6) */
    SCENE_ENG1_OBJECT_ACTORS, /* SceneActor[], owner record copy per pose (same index) */
    SCENE_ENG1_EFFECT_TRIANGLES, /* SceneEng1EffectTriangle[], 027A0/02920 consumed FT3 */
    SCENE_ENG3_FOG /* assets: SceneEng3Fog, level row clamp/shift read by ENG3 206F0 */
};
enum SceneCoverage {
    SCENE_HAS_STATIC = 1u, SCENE_HAS_CAMERA = 2u, SCENE_HAS_ACTORS = 4u,
    SCENE_HAS_SPRITE_PARTS = 8u, SCENE_HAS_HOST_TEXTURES = 16u,
    SCENE_IDENTITY_SAMPLED = 32u, /* Intra-tick free/reuse remains unobserved. */
    SCENE_OBJECT_FIRST_BLOCK_ONLY = 64u,
    SCENE_OVERLAYS_UNEXTRACTED = 128u, SCENE_SKY_UNEXTRACTED = 256u,
    SCENE_EFFECTS_PARTIAL = 512u, SCENE_ENGINE_UNSUPPORTED = 1024u,
    SCENE_HAS_OVERLAYS = 2048u, SCENE_HAS_EFFECTIVE_CAMERA = 4096u,
    SCENE_HAS_WORLD_POSES = 8192u, SCENE_HAS_OBJECT_BLOCKS = 16384u,
    SCENE_HAS_SUBMISSIONS = 32768u
};
typedef struct SceneSection {
    uint32_t kind, offset, count, stride, bytes;
} SceneSection;
typedef struct SceneSnapshot {
    char magic[4]; /* HSC2 */
    uint32_t version, bytes, kind, engine, level, tick, epoch, coverage;
    uint32_t assets_id_lo, assets_id_hi, section_count;
    SceneSection sections[SCENE_MAX_SECTIONS];
} SceneSnapshot;
typedef SceneSnapshot SceneAssets;
typedef struct SceneMesh {
    uint32_t id, first_point, point_count, first_face, face_count;
} SceneMesh;

/* ENG1 keeps a different coordinate system from ENG3. Packed mesh points are
 * s8 X, s16 Y, s8 Z. Cells below are decoded retained rows, never packets.
 * transform is the effective 2F840 state; [5] has no assigned interpretation. */
typedef struct SceneEng1State {
    int32_t transform[8], camera_z, camera_z_base;
    int32_t center_x, center_y, focal, mode, width, group_count, hidden;
    int32_t fog_shift, fog_limit;
} SceneEng1State;
typedef struct SceneEng1Cell {
    int32_t row, column, layer, height;
    uint32_t packed, section_index, flags;
    int32_t section_x, section_z;
    uint32_t angles, reference, row_variant;
} SceneEng1Cell;
typedef struct SceneEng1CellBasis {
    int32_t row,column,layer,reference_x,reference_z;
    uint32_t corners,flags; /* bit0: corner DWORD observed; flat route doesn't need it */
} SceneEng1CellBasis;
/* Potential source visits, not a claim of native projection admission. The
 * retained cell/basis identity is physical; geometry coordinates can alias an
 * adjacent backing row at the mode1/2 column edges. Repeated visits stay distinct. */
typedef struct SceneEng1CellVisit {
    uint32_t resident_cell;
    int32_t pre_row, geometry_row, geometry_column;
    uint32_t rank;
} SceneEng1CellVisit;
/* flags: SCENE_POSE_*. actor: SCENE_ACTORS identity or UINT32_MAX (31470
 * children need not be pool members); geometry uses SCENE_ENG1_OBJECT_ACTORS.
 * parent indexes this section (UINT32_MAX: none);
 * cache_base is 31330 byte_020 when SCENE_POSE_CACHE_BASE is set. */
enum { SCENE_POSE_DRAW=1u, SCENE_POSE_CHILD=2u, SCENE_POSE_PARENT=4u, SCENE_POSE_CACHE_BASE=8u, SCENE_POSE_UNKNOWN=16u };
typedef struct SceneEng1ObjectPose {
    uint32_t actor,order,flags,color;
    int32_t camera[3],native_depth;
    uint32_t parent,cache_base,first_stream,stream_bytes;
} SceneEng1ObjectPose;
typedef struct SceneEng1Backdrop {
    int32_t scroll_x,scroll_y,width,height;
    uint32_t kind,color; /* Grid1..4;5:3C600 strips;6:known1EFA0 screen writer. */
    uint16_t clut,pad;
} SceneEng1Backdrop;
typedef struct SceneEng1RetainedRow {
    int32_t layer,first,count,width,classic_first,classic_last,height;
} SceneEng1RetainedRow;
typedef struct SceneMeshFace {
    uint32_t topology, material_word, material;
    uint8_t vertex[4];
} SceneMeshFace;
/* ENG3 206F0 terrain CLUT row = clamp((visit depth-0x40)>>shift,1,limit),
 * from the current level's g_eng3_levels_39870 row (bytes 12/13). */
typedef struct SceneEng3Fog { int32_t limit, shift; } SceneEng3Fog;
typedef struct SceneMaterial {
    uint16_t uv[4], tpage, clut;
    uint32_t flags; /* bit0 semi, bit1 direct texel; ABR=(tpage>>5)&3 */
} SceneMaterial;
typedef struct SceneLane { uint32_t id, columns, rows, first_word; } SceneLane;
typedef struct SceneLayer {
    uint32_t id, first_stream, stream_count, first_track, track_count;
    uint8_t link, width, extent, depth;
    uint16_t rotation, placement_count;
} SceneLayer;
typedef struct SceneLayerStream { uint32_t lane; int32_t lateral; } SceneLayerStream;
typedef struct SceneTrackCell {
    int32_t x, z; /* fixed12 */
    int16_t angle08, angle0a;
    uint16_t unknown0c;
    uint8_t curve, pivot;
} SceneTrackCell;
typedef struct SceneObjectShape {
    uint32_t id, origin_packed, first_point, point_count, topology_word;
    uint32_t boxes, cull_radius; /* Only first vertex block is resolved. */
} SceneObjectShape;
typedef struct SceneCamera {
    int32_t view[9]; /* Eng3View, not a generic Euclidean pose; see scene.md */
    int32_t follow[3], height, active_layer;
    int32_t center_x, center_y, focal, width, height_pixels;
} SceneCamera;
typedef struct SceneRange { int32_t tick, first, end; } SceneRange;
typedef struct SceneActor {
    uint32_t pool, slot, generation, flags; /* Identity = epoch,pool,slot,generation */
    uint32_t kind, resource, frame, next_frame, layer, render_mode, render_flags;
    int32_t position[3]; /* Native 16.16: ENG3 track / ENG1 grid, not world XYZ.
                         * The layer field is an ENG1 profile when engine==1. */
    int16_t rotation[4];
    int32_t reserved_translation[3]; /* Zero: +0x78 in a pooled actor can hold pointers. */
    uint16_t scale[3], cache_cell, palette_override, palette_loaded, clut_slot;
    int16_t y_offset; /* Native +0x26: 058E0 clip-band lift, 23440 zoff (0x40000). */
    uint32_t first_part, part_count, animation_fraction, shape_id;
} SceneActor;
typedef struct SceneSpritePart {
    uint32_t actor, index;
    int32_t left, right, top, bottom; /* Model-space, engine signed sizes */
    SceneMaterial material;
    uint32_t cache_cell, header;
    /* Shared sprite driver also calls 231A0 when render_flags & 8.
     * That path forces semi=1, uses the unmodified cache page and no zoff. */
    SceneMaterial secondary_material;
    uint32_t draw_paths; /* bit0 native render mode, bit1 additional ENG3 231A0 */
    int32_t secondary_y_offset;
} SceneSpritePart;
typedef struct SceneResource {
    uint32_t id, entry_count, file_length, residency, loaded;
} SceneResource;
typedef struct SceneEffects {
    int32_t engine_colour, hidden, shade_level;
    uint32_t flags; /* bit0 shade known, bit1 object face gate, bit2 gate known,
                    * bit3 ambient known; bits8..15 native ambient byte */
} SceneEffects;
/* Reserved composition record; zero items means unextracted when coverage says so. */
typedef struct SceneOverlay {
    uint32_t kind, order, actor, material;
    int32_t xywh[4];
} SceneOverlay;
enum SceneOverlayKind { SCENE_UI_HUD=1, SCENE_UI_BACKDROP=2, SCENE_UI_CLIP=3, SCENE_UI_PAGE=4 };
typedef struct SceneOverlayItem {
    uint32_t kind, order, ot_slot, flags; /* flags: bit0 linked, bit1 conditional band */
    int32_t xywh[4];
    SceneMaterial material;
    uint32_t color, anchor; /* 0 native, 1 left, 2 right; native canvas 320x240 */
    int32_t clip[4]; /* x,y,w,h, engine display-buffer Y removed */
} SceneOverlayItem;

/* Known P6 1EFE0 2D producer output plus its actual projection seam. Camera
 * values retain native GTE MAC scalars; they are not a guessed smooth anchor.
 * overlay indexes SCENE_OVERLAY_ITEMS in this same owned snapshot. */
typedef struct SceneEng1BackdropAnchor {
    uint32_t overlay;
    int32_t source_anchor, camera[3], projection[3], actual_xy[2];
    uint32_t flags; /* bit0 slot114 latched, bit1 writer/OT1 proven, bit2 material */
} SceneEng1BackdropAnchor;
typedef char scene_eng1_backdrop_anchor_layout[sizeof(SceneEng1BackdropAnchor)==44?1:-1];
typedef struct SceneEffectiveCamera {
    int32_t view[9], height, active_layer, center_x, center_y, focal;
    int32_t rotation_q12[9]; /* Factored native world-to-camera basis, includes x2. */
    float translation[3];
    uint32_t flags, simulation_tick; /* bit0 latched at slot175; bit1 pitch supported */
} SceneEffectiveCamera;
typedef struct SceneActorPose {
    uint32_t actor, flags; /* bit0 world point valid, bit1 screen space, bit2 wrap */
    float world[3];
    int32_t track_basis_q12[9];
} SceneActorPose;
typedef struct SceneSubmission {
    SceneActor state; /* Actual owner state at render, separate from final simulation. */
    uint32_t owner_actor, order, color, flags; /* owner_actor UINT32_MAX = scratch child */
    int32_t rotation_q12[9], translation[3], clip[4];
    float world[3];
    uint32_t first_part, part_count;
    uint32_t draw_path, observed_parts; /* 1 native projected mode5, 2 extra231A0 */
    int32_t screen[2], native_depth;
    int32_t model_y_offset;
} SceneSubmission;
/* Producer-scoped ENG1 draws, including restored pairs and scratch children.
 * group_parent indexes final ACTORS, child ordinal indexes its authored spans.
 * No native pointers survive. Children snap with their parent's sampled ID. */
typedef struct SceneEng1Sprite {
    SceneSubmission draw;
    int32_t origin[2],scale_q8[2],rotation_q15[2];
    float camera[3];
    uint32_t family,group_parent,group_child; /* 1 ordinary,2 mode5,3 floor */
    int32_t group_local[3],group_rotation_q12[9],group_translation[3],group_accumulation;
    uint32_t group_flags; /* Authored span values + actual child projection basis. */
} SceneEng1Sprite;
typedef struct SceneEng1SpritePart {SceneSpritePart part;uint32_t color;} SceneEng1SpritePart;
/* One consumed 027A0 effect-list POLY_FT3 (ENG1 02920). camera is the GTE
 * MAC of the vertex 02920 projected into x0,y0 (slot114 at &p->x0); screen is
 * that projection. 02920: x1=x0-(short)sz/0x800+2 (dx1), y1=y0, x2=x0+width
 * (dx2, its second argument); y2 is the poly's retained apex Y (0 from 02500,
 * or 02A80). bucket is the OT index 0x4BF-d/4, d=(short)sz&~3 clamped
 * 0..0x12F8. order shares the sprite-notice LIFO sequence. color/material are
 * the effect's own retained packet words (02500 UVs/CLUT/tpage, 02A10 RGB);
 * material.uv[3] is unused. actor is pool<<16|slot of the effect owner. */
typedef struct SceneEng1EffectTriangle {
    float camera[3];
    int16_t screen[2],dx1,dx2,y2,sz;
    int32_t bucket;
    uint32_t order,index,actor,color;
    SceneMaterial material;
    int32_t clip[4];
} SceneEng1EffectTriangle;
typedef char scene_eng1_effect_layout[sizeof(SceneEng1EffectTriangle)==76?1:-1];
typedef struct SceneActorRenderInfo {
    uint32_t actor;int32_t screen[2],native_depth;
    uint32_t simulation_flags,status,shade_scale,shade_weight;
} SceneActorRenderInfo;
typedef struct SceneSpriteOrigin {
    uint32_t owner_kind,owner,resource,frame; /* 0 final actor, 1 premove actor, 2 submission */
    int32_t origin[2]; /* Signed ANIMPSX assembly origin, before facing/scale/rotation */
    uint32_t part_count;
} SceneSpriteOrigin;
typedef struct SceneBackdropState {
    uint32_t kind,active_band; /* 1 Gauntlet callback, 2 Cyclops callback, 0 absent */
    int32_t scroll_x,scroll_y,band[2][4];
    uint32_t color;
    /* Host frame clear under every layer: EXE AC60 clears from the frame
     * prefix +18..+1B (ENG3 0AD60 copies the level row RGB there) and
     * 06EE0 resolves the palette index. Index valid when observed != 0. */
    uint32_t clear_observed,clear_index;
} SceneBackdropState;
typedef struct ScenePaletteCache {uint32_t assigned_mask;uint16_t keys[32];} ScenePaletteCache;
typedef struct SceneSpriteProjection {int32_t center_x,center_y,focal;} SceneSpriteProjection;

enum SceneValidityState { SCENE_UNKNOWN=0, SCENE_WRITE_COVERED=1, SCENE_INITIALISED=2 };
typedef struct SceneTextureValidity {
    uint32_t kind,id,generation; /* 1 page summary, 2 CLUT row, 3 exact byte span */
    uint32_t offset[2],bytes[2]; /* Canonical SCENE_VRAM spans; CLUT rows split across pages. */
    uint32_t state,covered,total,first_unknown;
    uint32_t upload_event,upload_tick,flags; /* UINT32_MAX means event/tick unavailable. */
    /* generation is the snapshot epoch. UNKNOWN is never material permission.
     * first_unknown is a concatenated-span byte index, UINT32_MAX if none.
     * flags bit0 raw storage, bit1 producer-assigned CLUT;
     * bits8..13: archive=1, whole CLUT=2, checked RLE=4, move=8, native clear=16,
     * 02B30 effect image=32;
     * bits16..23: last writer's engine (0 TITLE, 1 ENG1, 3 ENG3). */
} SceneTextureValidity;
typedef struct SceneObjectBlock {
    uint32_t shape, index, first_point, point_count, first_face, face_count;
    uint32_t first_cache, cache_count, continuation;
} SceneObjectBlock;
typedef struct SceneObjectFace {
    uint32_t topology, material_word;
    uint8_t vertex[4]; /* Native packet strip: 0,1,3,2 */
    SceneMaterial material;
} SceneObjectFace;
typedef struct SceneMorphPoint {uint32_t block,index;int32_t xyz[3];} SceneMorphPoint;
typedef struct SceneObjectInstance {
    uint32_t actor,shape,next_shape,fraction,first_point,point_count,flags;
    /* flags bit0 resolved; bit1 mode3 morph; bit2 projected-cache dependency;
     * bit3 actor indexes PREMOVE_ACTORS (otherwise final ACTORS). */
} SceneObjectInstance;
enum SceneEpochReason {
    SCENE_EPOCH_ENGINE=1, SCENE_EPOCH_HEADER=2, SCENE_EPOCH_POOL=4,
    SCENE_EPOCH_RESTART=8, SCENE_EPOCH_FOCUS=16, SCENE_EPOCH_LAYER=32,
    SCENE_EPOCH_WRAP=64, SCENE_EPOCH_RESOURCE=128
};
typedef struct SceneEpoch {
    uint32_t reasons, continuity, focus_pool, focus_slot, camera_layer;
    uint32_t lifecycle_samples, lifecycle_complete; /* complete remains zero */
} SceneEpoch;
/* A snapshot owns every byte. memcpy(snapshot, snapshot->bytes) is a deep copy.
 * Assets are separate immutable blobs; retain by ID until the last referencing tick.
 * Consumers never retain engine pointers and never call engine code. */
const void *scene_section(const SceneSnapshot *, uint32_t kind, uint32_t stride, uint32_t *count);
SceneSnapshot *scene_copy(const SceneSnapshot *);
void scene_free(SceneSnapshot *);
int scene_validate(const void *, size_t);
int scene_texture_ready(const SceneSnapshot *,uint32_t offset,uint32_t bytes);
typedef void (*SceneConsumer)(const SceneAssets *, const SceneSnapshot *, void *);
void scene_set_consumer(SceneConsumer, void *); /* Same simulation thread only. */
#ifdef __cplusplus
}
#endif
#endif
