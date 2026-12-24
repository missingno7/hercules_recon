# Read-only scene extraction (L2, HSC2 version 1)

This boundary observes a completed simulation tick and owns a copy of the data
needed by a scene consumer. It never advances the engine, calls a renderer
handler, rebuilds a track, opens an asset, or writes through an engine pointer.
It is independent of the classic boundary in `port/render/`. The `SCN1`
SceneFrame v1 traces there are projection diagnostics, a different format.

The present ENG3 reader exposes tile and map-object topology, native and world
poses, effective camera, render-time sprite submissions, and owned HUD/backdrop
items. Coverage is explicit;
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
state. Typed host wrappers observe the shade scalar, camera setup, engine-owned
2D writer records, projected sprite submissions and pool-level lifecycle seams.
The raster path stays unchanged. A generated port CPU-video view reads effective
host material state for already-identified 2D owners; its observer receives no
packet geometry and never supplies world geometry to the modern renderer.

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
trigonometry table. Map-object shapes retain all vertex blocks, topology and
continuation/cache-save metadata. This reader performs no archive or file-header parsing.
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
World points and the native track basis are in `SCENE_ACTOR_POSES`; projected
render-time transforms are in `SCENE_SUBMISSIONS`. Screen-space actors retain
native position and an explicit screen-space pose flag.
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
The assets blob adds `SCENE_ENG3_FOG` (74): the current level row's
206F0 row clamp/shift (g_eng3_levels_39870 bytes 12/13), read in
`eng3_access.c`; modern recomputes each cell's native depth from it.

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
`renderer_contract/temporal_state.md`. The original camera section alone has no
continuity proof. The follow-up epoch/effective-camera records now expose
observed cuts; a consumer may use those for a labelled conservative private
camera policy. That is not proof of complete teleport/cut coverage, and does
not permit actor interpolation while identity remains sampled.

## Visibility, composition and gaps

Preserve engine-selected layer/row ranges as scene-selection evidence. The
snapshot also retains full authored topology outside them for future reviewed
render-only widening. Selection must not write back to activation, spawning,
collision or gameplay. Backface, screen/depth gates and OT bucket quantization
are classic render approximations; a modern consumer can replace those after
it has recovered intentional composition. This package does not claim that
all row/layer selection is render-only.

HUD panel items and backdrop pieces are in `SCENE_OVERLAY_ITEMS`; the legacy
reserved `SCENE_OVERLAYS` section stays empty. Pause/dialog/movie ownership and
full clear/presentation episodes are not complete. HUD source cells remain
available. Effects include engine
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

## Follow-up sections and phase ownership

Blob version 1 and every pre-existing record layout remain unchanged. The
private engine accessor is ABI **2**, with both table-size and view-size checks;
rebuild the source-built engine DLL and host together when `engine_view.h`
changes. `hercules_scene_access_v1` is the retained export spelling, not its ABI.
Current follow-up evidence is in `work/campaign_r/rX/followup2/`.

| Section | Contents and consumer contract |
| --- | --- |
| 34 `SCENE_OVERLAY_ITEMS` | Typed HUD/backdrop rectangles, UV origin/material, colour, actual OT bucket/order, native 320x240 clip, group anchor. Kind 3/4 are clip/page episodes, not textured rectangles. Flags bit0 means linked, bit1 conditional backdrop band, bit2 effective host material observed. Draw items require linked/material flags. |
| 35 `SCENE_EFFECTIVE_CAMERA` | View, height and host centre/H latched after slot 175 during 22070, before 08B20 and movement. Bit0 means latched; bit1 means the zero-pitch factored world basis is valid. Final follow-camera intent remains in the original camera section. |
| 36 `SCENE_ACTOR_POSES` | Per-final-actor world point and track basis from already-built engine track cells and native trig table, using the source 24BB0 factoring. Flags distinguish world and screen coordinates. Native 16.16 remains untouched in SceneActor. |
| 37 `SCENE_SUBMISSIONS` | Actual owner frame/cache/scale at the projected draw, its exact native GTE rotation/translation, colour, clip, native screen/depth, and one assembled part range. These matrices already include native scale: do not apply actor scale or the camera a second time. |
| 38/39/40 object blocks/faces/cache | All blocks, indexed faces/materials and native continuation/save bytes. Object packet corner order is 0,1,3,2. Topology's authored flags remain raw, including sidedness/hiding. |
| 41 `SCENE_EPOCH` | Observed engine/header/pool/restart/focus/layer/resource/wrap cuts and focus pool/slot. Continuity=1 means no cut observed; it is not proof of complete lifecycle continuity. `lifecycle_complete` stays zero. |
| 42 `SCENE_SUBMISSION_PARTS` | One draw's normalized geometry/material. `draw_path=1` is the native projected route, `2` is the observed 231A0 billboard-matrix route. Do not emit both paths again. `observed_parts` tracks the actual part writers; consecutive parts are coalesced up to the decoded assembly's part count. |
| 43/44 morph points/object instances | Native packed-coordinate interpolation from 24420, including 32-bit multiplication/wrap, packed X/Y carry and WORD narrowing. The carry exists only on the interpolating path (mode 3, fraction != 0); 24280 (mode 0, or 24420 with fraction 0) reads the WORDs of v>>8 without carry. Flags bit0 resolved, bit1 mode-3 morph, bit2 projected-cache dependency, bit3 owner indexes PREMOVE_ACTORS (otherwise final ACTORS). Both phases append into the same arrays; each instance owns its point range. Modes 2/5/6 require additional cache provenance; a block catalog alone does not solve those dependencies. |
| 45/46/48 premove actors/poses/parts | State latched at effective camera setup before 08B20. Parts use that frame, never the final advanced animation. Current engine reference/cache bindings are used, preferring actual observed submissions. Unassigned/unbound frames have zero parts. |
| 47/52 final/premove render info | Original simulation enable flags, render status, projected XY/depth and shade scale/weight, keyed to the corresponding actor array. Premovement projected XY/depth may still be the prior draw; final render info retains the draw's stored results. |
| 49 `SCENE_SPRITE_ORIGINS` | Signed ANIMPSX assembly origin before facing/scale/rotation, keyed by owner_kind: 0 final actor, 1 premove actor, 2 submission. Part coordinates already include this origin. |
| 50 `SCENE_BACKDROP_STATE` | Actual configured callback kind, native scroll, conditional band episode/endpoints and colour. Callback identity comes from the decoded after_draw owner, not a hard-coded level number. The last two words are the host frame clear observed this tick (cpu_video 06EE0 palette index via `scene_l2_clear`), the layer under the backdrop. |
| 51 `SCENE_PALETTE_CACHE` | Assigned-row mask and keys from engine palette slots. Unassigned rows cannot produce sprite parts; this is assignment, not byte validity. |
| 53 `SCENE_SPRITE_PROJECTION` | The centre and focal cells 4061c, 40620 and 40624, latched before collection. Its focal is the 9030 sprite-router focal, distinct from host GTE H. No fixed-320 assumption is used. |
| 54 `SCENE_TEXTURE_VALIDITY` | Kind1:18 page summaries; kind2:32 split512-byte engine CLUT rows; kind3:ordered exhaustive exact-byte spans within pages. INITIALISED requires full producer proof for the declared span; partially known summaries remain UNKNOWN. Records retain epoch, proven/total bytes, first unknown, latest upload/move event and incoming simulation tick. Producer flags identify archive, whole-row CLUT, checked RLE, move and native clear. |

`SCENE_SUBMISSIONS` covers observed projected sprites. Ordinary 9030 sprites
are screen-scaled by their own focal/depth and do not have a meaningful native
GTE submission matrix. Use premove state/parts, signed origins, the sprite
projection section and render info for those. Group scratch children have
`owner_actor=UINT32_MAX`; no false pool identity is assigned. Path tags derive
from native matrix-owner setup plus the opaque mode-5 discriminator. Rare
paired-frame/state-reuse paths still need joined provenance; actual captured
matrices and colour are authoritative even where complete call identity is not.

ENG3 does not retain one universal GTE world-camera matrix: terrain/actor
paths build per-track matrices and rounded translations. The effective camera
section is the algebraic world factoring of the **latched** native view using
its own Q12 trig table and x2 scale; per-submission matrices are copied directly
from host state. This distinguishes the actual draw phase from next-frame
camera intent without claiming a universal bit-exact world matrix. Nonzero
pitch clears the factored-basis-valid bit. World positions of submissions are
derived by inverting that basis on the actual native camera translation.

HUD/backdrop values are copied after their own writer computed them: slot 122
identifies 25620's HUD palette request, and slot 188 observes 072A0's owned
sprite record. Slot 169/171 observe clip/page state. Host material-state
observation rejoins page selector, ABR and alternate-bank bits, including the
HUD's 0x180 bank; no classic 3D packet geometry is consumed. In particular,
rectangle width/height and UV **origin** are authoritative for these native
variable sprites: byte-wrapped opposite-corner UVs must not erase a 256-wide
span. Native source U progression can cross a byte boundary.

The measured Gauntlet backdrop lives at host OT bucket 1 in the source-built
fixture; retain the captured bucket/order rather than assuming a slot from an
aggregate's relative array name. The HUD is at bucket 0x7fa. Right panel/icon/
gauge anchors follow the source 250F0 groups; a long left bar cap remains left.
The conditional band is captured by the engine's active flag and shared
rectangle owners. Its visible trigger remains unexercised in the neutral run.

Snapshot VRAM preserves raw host bytes, including unknown storage, as requested
by rV. Palette reset 04760 marks never-assigned rows with key FFFF; 047D0 writes
assigned 512-byte rows; 04870 uploads all 32 rows at (768,224,256,32). Section 51
reports assignment and parts cannot expose an unassigned CLUT row. Only the
cross-host diagnostic comparison masks producer-unassigned row halves on pages
6/7, per integrator direction. Raw snapshot and host bytes are never zeroed or
repaired. Engine/host memory and original initialization behavior
are unchanged. The source of earlier cross-host differences is documented in
`work/campaign_r/rM/vram/handoff.md`; assigned rows are never normalized.

Section54 now uses release-safe producer certificates from `producer.c`, not
diagnostic store coverage. `host_view.py` adds observations only to generated
port views: the asset reader marks exactly the transferred prefix after a
successful SDL read, never the native requested-size return. Allocation slot30,
free16, owner-only shrink40 and pool-reset41 establish/end source lifetimes.
The host's own `HostPoolState` owner cells preserve range offsets across actual
compaction/copying shrink. Certificates require an observed allocation; an
unobserved internal host allocation is UNKNOWN. Old IDs are never recycled.

Slots129/130 copy source certificates through the contract's entry-latched
address mapping. Both slot131 and command01 reach the observed port move seam;
it propagates certificates in original forward DWORD/byte order. An unknown
upload overwrites previous permission with UNKNOWN. Each upload/move has a
monotonic event ID and incoming tick. ID0 means no observed writer; tick
UINT32_MAX means unavailable. Bits16..23 name the last writer's engine, so a
retained TITLE upload tick is not mistaken for a future ENG3 tick. Producer
bits8..11 are archive1, whole CLUT2, checked RLE4 and move8 (bit12, the former
whole-staging clear16, is no longer emitted). `covered` counts producer-proven bytes,
not diagnostic WRITE_COVERED bytes. WRITE_COVERED is never emitted as permission.
Last-writer tick/engine/version storage is bounded by the fixed VRAM extent;
there is no growing upload-history allocation. Source and upload version
exhaustion fail closed instead of recycling an identity.

ENG3's extra const producer accessor exposes actual palette/staging owners,
resource records, keys and initialized seed data before map readiness. It is
independent of the completed-tick accessor ABI. Palette sources are recognized
by their data owner, not rectangle size/row number/address patterns. The original
whole-row writer TITLE+47D0 / ENG3+A9D0 writes exactly256 WORDs for1<=n<=256:
n=256 copies256; otherwise 1zero+(n-1)source+(256-n)repeats. Both are accepted
relocated rows in the unchanged ledger; input counts outside that domain are
not certified. A key must be assigned, its resource file must have an exact
archive-read certificate, and its palette span/count must be bounded. The
permanent seed uses the actual initialized32-WORD owner and04760's key. Row
proof persists only for the same cache-allocation lifetime/key. Unassigned
FFFF rows remain UNKNOWN even when raw old bytes persist. A source proof grants
VRAM permission only through an observed upload. See the pinned original span
receipt `work/campaign_r/rX/producer/original_producers.json`.

Staging uploads are certified per part, per upload window (lane strm1). The
former gate certified a whole staging upload only while every resource record
had a fully read, token-checked file. It guarded staging bytes whose decoder
input was not yet read, and scratch under/overrun. It could not say which
decode wrote which bytes, so one streaming resource (Training ticks 0, 13 and
26..32) left every upload of that window UNKNOWN; those cells then stayed
refused until re-decoded, hiding the hero, Phil and effects for many ticks.

03DA0/04CA0 decode a part at window position pos (1024 bytes = 32 rows of 32)
and quadrant slot `cell_order[bits]`; 041D0/050D0 upload positions in window
list order, and the upload rectangle names the cells. A cell joins a window
only when wholly free, so a quadrant held in an uploaded cell was decoded in
this window. At each staging upload the producer reads (version-2 producer
view, existing owners only) the cell table, link bits->slot table, the window
cell list and its pending count, and walks every live use-table chain
(`use[f]` count nonzero). A part rectangle (w*4 bytes x rows) is certified
RLE4 only when: its chain is the unique holder of its quadrants and the cell
mask holds them; the chain links exactly the frame's non-bit7 parts and ends
at 0xFFFF; the rectangle lies inside its link's quadrants; the resource file
is fully archive-read; no read into that resource lifetime happened while
staging writes were pending in the current window; and the frame's token
stream fills the rows without overrunning the 0x400 scratch. A cell also
listed at a later window position is left to that final writer. All other
uploaded staging bytes are UNKNOWN; there is no whole-staging clear proof.
This check emits no pixels, chooses no frames/cache cells, rebuilds no
geometry and calls no engine routine; it is not an alternate decompressor.
A lane-only re-decode cross-check (not committed) matched every certified
part byte-for-byte: Training 508, Hydra 3838, ENG3 levels 2/8 5301/4818.

Mid-decode flushes (lane cert1). When 04CA0 finds the window full it calls
050D0 before the frame's chain head and use count are stored (03CD0 writes
`use->b_02`/`use->a_00++` only after return), so that upload cannot name the
in-progress quadrants' holder. The producer records each such quadrant
(cell, mask bits, final position, writer event, archive-read count) as
deferred instead of certifying it. At the next staging upload or partition,
a deferred quadrant is certified RLE4 only when: its cell is no longer in the
current window; a now-live chain is its unique holder with the chain/rectangle
/token checks above; the part's bits lie within the deferred bits; no archive
read happened since the flush and the resource lifetime was not dirtied in
that window; and `writer[]` still names the flush event for each byte. Bytes
whose writer changed stay UNKNOWN. Deferred records are dropped at engine
change, `forget` and partition. P9 idle went from 124 refused draws to 0.

Submit boundary (lane cert1). ENG1 calls the frame submit (host slot 89,
`title_0c6b0`) once per main iteration, and a restart (060F9 -> 1F320 ->
iteration) makes two submits in one dispatch. Each submit presents a frame,
but the snapshot is taken at dispatch end. Notification-enabled builds wrap
slot 89: staging (notices, items, `eng1_draws`, effect lists and ranges)
recorded before the previous submit returned is dropped at the next submit,
and coverage moves those packets to `superseded` (row "earlier frame in
dispatch"). `scene_l2_engine` now restarts notification staging when the
engine is loaded mid-dispatch, so the first ENG1 tick of an epoch composes
notices instead of falling back to unowned submissions.

`scene_texture_ready(snapshot,offset,bytes)` checks exact contiguous spans,
including epoch and complete proof. Kind3 records partition all raw VRAM in
address order and never cross a page. Consumers validate the conservative set
of bytes a material can sample and upload only INITIALISED spans. A partially
initialized page6/7 can supply valid sprite texels while its unassigned palette
tail remains UNKNOWN; a page-summary UNKNOWN does not invalidate proven kind3
spans. Direct-colour materials have no texture dependency. Unknown sampled
bytes refuse that material/batch, not permission to repair or upload raw data.
Renderer-owned unused GPU bytes may be deterministically initialized separately.

Snapshots own raw bytes and immutable certificates. Record generation is the
snapshot epoch; `(generation,upload_event)` versions uploaded contents across
resource reuse, while source allocation generations remain port-side. Freeing
a source does not erase already produced VRAM; overwriting VRAM replaces its
proof. Old snapshots retain their own old bytes, never live slot permissions.
PC palette lookup is distinct: D420 normalizes `(clut>>6)-480`, unsigned >30 to
row0. Engine CLUT rows224..255 therefore use raw-index D60C, not PSX cache data.
Only actually sampled palette data creates a material dependency. Host remap
rows are `SCENE_CLUT_REMAP`, loaded by host068C0's complete0x1F00 archive read;
they must not be confused with kind2 engine cache rows. `port/diag` remains
test-only and is never included/called by production extraction.

Effects flags reserve the native object-face visibility gate (bit1, known bit2)
and ambient byte (bits8..15, known bit3) used by 23EF0/23B00. Both known bits
are currently **clear**: the selected ENG3 diagnostic has guarded, unowned
data for these names. An unconditional accessor read was rejected by the data
guard and removed. No guard is weakened and no gameplay value is substituted.
Keep the raw authored hiding flags and treat their unresolved gate explicitly.
ENG1 sets both bits from `g_6ffbc` (read-only view field `face_gate`):
31540 skips w&8, w&4 (not w&1) faces only while it is zero. The Hydra
regrowth handler 1D780 sets it after the first decapitation and 1ABF0
clears it, so those faces (the chest between the necks) appear from then on.

Lifecycle polls now occur at camera setup, pool allocations/releases and tick
completion. A successful logical actor allocation scans kind==0 and can write
the new kind without any host call; removal with no children/resources can
likewise complete between seams. No port-only host wrapper can prove every
such reuse. The sampled-identity flag therefore remains; no engine table or
matched function is patched. Epoch cuts include the source restart reset call,
header/pool rebinding, focus/layer/resource changes and authored position-wrap
crossings. Neutral fixtures do not prove every restart/teleport/wrap path.

ENG1 wrapped modes1/2 retain physical cells and separate section69 potential
visits (resident index, pre-wrap row, geometry row/column and emission rank).
The original2DA90 wraps the row to2..65, admits mode-specific logical edge
columns that may alias an adjacent retained backing row, and repeats some
rows. Every backing read is bounded by the retained owner. Static selection
preserves empty stops and selector1 extra column increments; original
projection/packet builders are never replayed. GPU visibility of these
potential visits is a private frustum policy, not proof of native admission.

Selector1 terrain is admitted only at zero pitch, variant1, with a unique
authored orbit basis, no sentinel/straight collision, and no nonempty normal
cylinder sharing that cache key. Under this proof,2EF60/2F120 cached column
translation cancels from continuous Y; terminal native depth is retained
separately for composition. Failed proofs omit draws. Source-selected shared
03CD0 now emits the same small typed notices as the previous local producer;
the enhanced private ENG1 archive alone receives scene_notify.h by forced
include, preserving the historical shared TU include closure.
