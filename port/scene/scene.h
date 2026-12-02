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
    SCENE_EFFECTS, SCENE_OVERLAYS, SCENE_HUD_STATE
};
enum SceneCoverage {
    SCENE_HAS_STATIC = 1u, SCENE_HAS_CAMERA = 2u, SCENE_HAS_ACTORS = 4u,
    SCENE_HAS_SPRITE_PARTS = 8u, SCENE_HAS_HOST_TEXTURES = 16u,
    SCENE_IDENTITY_SAMPLED = 32u, /* Intra-tick free/reuse remains unobserved. */
    SCENE_OBJECT_FIRST_BLOCK_ONLY = 64u,
    SCENE_OVERLAYS_UNEXTRACTED = 128u, SCENE_SKY_UNEXTRACTED = 256u,
    SCENE_EFFECTS_PARTIAL = 512u, SCENE_ENGINE_UNSUPPORTED = 1024u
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
typedef struct SceneMeshFace {
    uint32_t topology, material_word, material;
    uint8_t vertex[4];
} SceneMeshFace;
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
    int32_t position[3]; /* Engine track coordinates, 16.16; not world XYZ. */
    int16_t rotation[4];
    int32_t reserved_translation[3]; /* Zero: +0x78 in a pooled actor can hold pointers. */
    uint16_t scale[3], cache_cell, palette_override, palette_loaded, clut_slot, pad;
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
    uint32_t flags; /* bit0 host shade known; other effects not yet extracted */
} SceneEffects;
/* Reserved composition record; zero items means unextracted when coverage says so. */
typedef struct SceneOverlay {
    uint32_t kind, order, actor, material;
    int32_t xywh[4];
} SceneOverlay;
/* A snapshot owns every byte. memcpy(snapshot, snapshot->bytes) is a deep copy.
 * Assets are separate immutable blobs; retain by ID until the last referencing tick.
 * Consumers never retain engine pointers and never call engine code. */
const void *scene_section(const SceneSnapshot *, uint32_t kind, uint32_t stride, uint32_t *count);
SceneSnapshot *scene_copy(const SceneSnapshot *);
void scene_free(SceneSnapshot *);
int scene_validate(const void *, size_t);
typedef void (*SceneConsumer)(const SceneAssets *, const SceneSnapshot *, void *);
void scene_set_consumer(SceneConsumer, void *); /* Same simulation thread only. */
#ifdef __cplusplus
}
#endif
#endif
