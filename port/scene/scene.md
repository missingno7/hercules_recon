# Read-only scene extraction (L2, HSC2 version 1)

This boundary observes a completed simulation tick and owns a copy of the data
needed by a scene consumer. It never advances the engine, calls a renderer
handler, rebuilds a track, opens an asset, or writes through an engine pointer.
It is independent of the classic boundary in `port/render/`. The `SCN1`
SceneFrame v1 traces there are projection diagnostics, a different format.

The present ENG3 reader is usable for static tile geometry, native camera and
actor state, and ordinary ANIMPSX part descriptions. Coverage is explicit;
this is not yet a complete modern scene or an interpolation-ready actor feed.

## Ownership and capture

`eng3_access.c` is an additional port-only TU linked into the source-built
ENG3 diagnostic DLL. Its exported `hercules_scene_access_v1()` returns a const
versioned accessor table. The reader fills a private shallow const view while
the simulation thread is quiescent; the pointers never enter the public blob.
The table refers to named data owners, with no original-RVA lookup, PDB lookup,
original DLL loading, or callback into gameplay.

Existing definitions reused directly:

| Data | Reconstructed owner / interpretation |
| --- | --- |
| `Eng3Map`, HUD cells, colour banks | `src/eng3/map_hud_storage.h`, `.c` |
| `Eng3View` | `src/eng3/view_state_405a0.h`, `.c` |
| Resource records | `src/shared/resource_record.h`, `src/eng3/resource_records.c` |
| Copied engine interface/context | `src/title/title_engine.h`, `src/shared/resource_context.h` |
| Normal/middle/alternate pool records | `src/eng3/actor_pools.c`, `actor_middle_pool_driver.c`, `handlers_16240.cpp` |
| Tracks, layer streams, ranges | `src/eng3/track_unit_20010.cpp`: 20190, 204C0, 22690, 22710, 22790 |
| Decoded map bindings | `src/eng3/handlers_16240.cpp`: 1AF10 |
| Sprite cache and part interpretation | `src/shared/resource_data.c`; `src/eng3/render_unit_22f00.cpp`: 231A0; `src/eng1/sprite_unit_03cd0.c`: 03CD0 (shared ENG3 projection) |
| Live host VRAM | `port/indexed_texture.h`, `src/pc/host_gpu_storage.c` (18 x 64 KiB, actual modern host storage) |
| Palette, CLUT, shade/blends | `port/cpu_video.c`, `src/pc/host_graphics_table_storage.h`, `.c` |
| Actual projection fields | `src/pc/host_gte_storage.c` (`g_host_gte`, 120-byte layout) |

The pool/layer definitions still live inside historical TUs. The reader uses
byte offsets corroborated by those consumers rather than introducing a new
competing Actor definition. Fields without established meanings stay raw.
It bounds counts, checks mapped readability, and stops on malformed live views.
Mapped readability is not a proof of an allocation's logical extent.

`host_view.py` creates a generated **port** host view in the build directory.
It adds L2 calls alongside the four existing L1 observation sites without
editing `port/title_host.c`. `scene_l2_end` runs immediately after
`host_engine_dispatch_5ec0()` returns, before the existing tick report, on the
same thread. A transition can start as TITLE and finish as ENG3; the engine-load
hook changes the current engine explicitly. Equal tick numbers are not captured
twice. Level reload, changed map binding, and backwards tick reset asset/history
state. The optional slot-143 wrapper forwards first and then records the shade
scalar; the raster path stays unchanged.

## C API and storage

`scene.h` is C/C++ compatible and independent of the game headers. Each blob
starts with a 688-byte `SceneSnapshot` header and up to 32 typed sections.
All records use fixed-width integers, little-endian x86 layout, four-byte
section alignment, and **offsets**, never native pointers. `scene_validate`
checks sizes/overlap; `scene_section` returns a const section; `scene_copy`
deep-copies a complete blob; `scene_free` releases one.

Assets and ticks are separate blobs. Each tick names the assets' 64-bit FNV-1a
content ID (`assets_id_hi:assets_id_lo`); this is a resource cache key, not a
cryptographic evidence hash. Upload static geometry once for that ID. Resource
IDs inside a catalog are one-based engine IDs, while lanes/layers/pool slots
are zero-based. Keep the assets blob until all referring snapshots are released.
`scene_set_consumer(callback, context)` receives immutable assets and tick views;
copy either inside the callback to retain it. Callbacks run on the simulation
thread and must not mutate engine/host state or re-enter the engine.

Assets contain every decoded tile record including empty IDs and culled faces,
packed point words, indexed quads, UV/page/CLUT/semitransparency descriptors,
all decoded lanes and their cell words, layer stream bindings, the engine's
already-built track cells, referenced attribute/shade tables and native
trigonometry table. Map-object shapes currently retain their header and first
vertex block only. This reader performs no archive or file-header parsing.
Relative mesh and UV indirections are the same in-memory data views read by
206F0 and 23D90, not a second loader.

Tick blobs contain camera, engine-selected row ranges, all occupied actor
pools, resource residency summaries, resolved live sprite parts, colour banks,
the host's actual 18-page VRAM storage, applied RGB palette, 31 CLUT remap rows,
shade and blend LUTs, partial global effects and the raw HUD cells. Texture
bytes are copied anew each tick because engine uploads/moves can change cache
pages. Consumers may compare section content to avoid redundant GPU uploads.
Palette and VRAM describe the host **at tick completion**, not historical
intermediate presentations during a tick.

## Coordinate and material semantics

`SceneCamera.view` is exactly the nine-long `Eng3View`. X/Z are fixed12
anchors, Y is ordinary world units, angles use 4096 units/turn; `height` is the
engine's extra view-axis offset. Projection centre and H are read from the
actual host GTE. These are native scene camera parameters, not a guessed
symmetric FOV or a GPU near/far policy. `follow` is the separate fixed-point
track-follow camera. See `renderer_contract/upstream_projection.md` and the
source-backed camera explanation in `work/campaign_r/rL2/formats.md`.

Static tile point words retain X=s8(byte0), Y=s16(bits8..23), and the authored
byte3. ENG3's projectors double the spatial coordinates. Byte3 acts as distance
on straight tracks and angular increment on curves. Layer/stream/column/row,
the cell mirror bit, height bias, and rebuilt track cells define deformation.
They must not be collapsed into a rigid model transform or rebuilt by an asset
parser. The extraction boundary deliberately does not replay projector/gameplay
functions to manufacture persistent world vertices.

Actors retain their **native track-space 16.16** position, track layer, short
rotation, scales, render flags, current/next frame and interpolation scalar.
The actor's +0x78 union is **not** copied as translation: in normal pool records
it can contain pointers to its own XYZ fields. Only renderer scratch gives
that offset a translation interpretation. `reserved_translation` stays zero.
A fully factored world pose is not yet exposed. Screen-space actors also retain
native position; use render flags to distinguish their coordinate mode.
Map-object continuation/morph streams also remain unresolved; `shape_id` is
only a render-mode hint and is not a promise of resolved topology.

Sprite assemblies resolve the current frame through the engine-owned resource
reference table, then retain each signed model rectangle, UV corners, actual
cache-cell page, live CLUT slot, frame and mirror/scale state. This reads the
same retained part stream/cache rows as the existing renderer. It does not
allocate a cache cell, upload a texture, request a palette, or call a resource
loader. The raw render mode/flags remain necessary: alternate colour/blend,
paired-frame, child/group and shadow composition are not completely resolved.
Part records currently use the ordinary sprite stream layout only; absence of
parts does not mean an actor is invisible. The shared driver invokes an
additional 231A0 draw for `render_flags & 8`; this uses forced semitransparency
and the original cache page, separately from the native render mode's material.
`draw_paths`, `secondary_material` and `secondary_y_offset` retain that distinction
without inventing a world/UI layer or replaying either draw. The existing
original-backed e3up binding identifies `title_17f50` with `eng3_231a0`.
Materials retain raw page/CLUT and
UVs; ABR is `(tpage >> 5) & 3`, direct-colour and semi bits are explicit.
Per-cell fog/shading inputs remain in the native attribute, shade, camera and
colour sections rather than being inferred from screen XY.

## Identity and discontinuities

Identity tuples are `(epoch, pool, slot, generation)`. Port-side counters advance
when a sampled slot becomes occupied or its kind/resource changes. Empty
samples mark despawn. Engine rebind, map replacement or tick reversal resets
history and increments epoch. No engine storage is modified.

**This is sampled lifecycle evidence.** A free/reallocation of the same kind
and resource entirely within one tick cannot be detected from endpoint state.
Every actor and tick has `SCENE_IDENTITY_SAMPLED`; a consumer must snap actors
while that flag is present. Do not enable actor interpolation based on these
counters alone. Complete lifecycle observation remains required by
`renderer_contract/temporal_state.md`. Camera cuts and teleports have no
recovered explicit marker yet, so camera interpolation is also not enabled.

## Visibility, composition and gaps

Preserve engine-selected layer/row ranges as scene-selection evidence. The
snapshot also retains full authored topology outside them for future reviewed
render-only widening. Selection must not write back to activation, spawning,
collision or gameplay. Backface, screen/depth gates and OT bucket quantization
are classic render approximations; a modern consumer can replace those after
it has recovered intentional composition. This package does not claim that
all row/layer selection is render-only.

Sky, explicit HUD/text/movie overlay items and clear/presentation composition
are unextracted. Zero overlay records carry an explicit coverage flag. HUD
source cells are included for future interpretation. Effects include engine
colour, hidden state, the actual palette/LUTs, and the host shade scalar.
`capture.c` observes host slot 143 after forwarding, preserving its return;
`host_070c0` initializes the scalar to 0x80 and stores only non-FF arguments.
The only direct host invocation outside the slot is FF (remap, no scalar write).
No surface remap is replayed by extraction. Read
`src/pc/host_graphics_06440.cpp::host_070c0`, ENG3 `handlers_16240.cpp` and
`handlers_279a0.c`, and renderer-contract composition/writer inventories next.
ENG1 and TITLE have no L2 reader yet. Their diagnostic runs test that enabling
the boundary leaves their existing output unchanged; they do not prove ENG1
scene coverage.

## Build, dump and reader

Set `HERCULES_BUILD_SCENE_EXTRACTION=ON` with the existing engine diagnostic and
source-built ENG3 target. `port/cmake/SceneExtraction.cmake` also supplies
`hercules_scene_engine(target)` and `hercules_scene_probe(target)` for an
equivalent lane-owned probe. The regular host never links the accessor,
extractor, dump tool or environment option. Existing L1 capture remains
independent and can be enabled for diagnostics.

Create a dump directory and set `HERCULES_L2_DUMP` before running the native
probe. It extracts every completed ENG3 tick, emits one asset blob per content
ID, and saves ticks 1,100,600 by default. `HERCULES_L2_TICKS=1,30,100,600`
selects saved ticks without changing capture cadence. `dump.c` writes only to
the supplied directory; the renderer never consumes a diagnostic trace.

`dump_scene.py OUTPUT PROBE [probe arguments ...]` is the small command-line
driver. It sets the dump directory, bounds process lifetime and retains frame
and state hashes instead of writing the probe's large hex frame stream.

`read_scene.py` validates sections and exposes `Blob`, `mesh_catalog(assets)`
and `camera_snapshot(tick, assets)` for Python consumers. The latter two adapt
the snapshot to the existing rL2 viewer's catalog/camera data shapes without
opening the archive. `mesh_catalog` resolves no engine state or transforms.

## Matching isolation

No `src/`, `config/`, assets, recovery row or compiler exception is changed.
The accessor defines only new port symbols and references existing data;
it is a separate DLL object, outside every historical unit selection. No
forced include, macro, instrumentation flag or source edit is added to an
accepted unit. The historical package verifier compiles its existing units
independently and never sees this TU. Linking this object can change final
native DLL addresses, which is not an accepted-function matching gate. Strict
RAW and relocated instruction/reference acceptance remain entirely unchanged.
No new matching status or whole-image equality is claimed.

Finite verification and every disagreement are recorded in
`work/campaign_r/rX/verification.json` and `handoff.md`.
