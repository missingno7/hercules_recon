# SceneFrame v1 (port diagnostic)

This port-only L1 observer follows [the native renderer architecture](../../docs/native_renderer.md).
`renderer.c` is the renderer endpoint. Its default backend delegates submission,
uploads, VRAM moves, palette/shade changes, clears and presentation to the
existing classic providers. It does not change packet decoding or rasterization.
Caller-side upload validation and the live OT traversal remain in their current
owners. A new endpoint must implement every backend entry and retain callback
ordering. The classic CPU image remains available as the regression oracle.

`scene_capture.c` is compiled **only** into the optional ENG1 diagnostic when
`HERCULES_BUILD_SCENE_CAPTURE=ON`. The ordinary host contains neither the recorder
nor its environment option. Set `HERCULES_SCENE_DUMP` to an existing directory to
activate wrappers before TITLE copies the host table. An unset option installs
no wrappers. No matched engine/host function is instrumented. No original DLL
is loaded: the existing probe loader selects its source-built diagnostic DLL.

One immutable snapshot is closed after each `native_scheduled_dispatch`, before
the existing state-hash observer. Engine IDs are TITLE=0, ENG1=1, ENG3=3. `dispatch`
is the host dispatch ordinal. `tick_pre_tail` is the context counter sampled
before dispatch, **not** an inferred presentation ordinal. `tick_completed` is
sampled after the dispatch returns. Startup/reset can
make those counters differ. Gauntlet retains every tick; ENG1 retains the first
and each tenth completed tick. Counters on stderr cover every dispatch.

## Geometry and provenance

The [single-point](../../renderer_contract/upstream_projection.md) and
[batch](../../renderer_contract/batch_projection.md) evidence owns the arithmetic.
The wrappers call the saved provider once with unchanged arguments. They copy
the actual GTE inputs, rotation, translation, center/focal, camera outputs and
projected WORD pairs. Slots 100–104, 106–114, 117–121, 163–165 and 174–175 are
wrapped with their actual port signatures. There are no separate lighting or
colour GTE setters in `host_gte_0b2f0.c`; engine-computed shading is preserved as
the raw per-corner colour bytes and effective classic shade/CLUT state.

Each projected vertex gets a frame-local ID. Slot 114 binds that ID to the
destination screen-pair address; slots 117/118/119 bind the three lane IDs to
their packet output addresses. The actual live classic OT consumer resolves
packet identities. An instrumented successful four-byte table resolution
supplies the current OT slot, including changes encountered during traversal.
No additional OT traversal occurs. Joining uses output-address provenance,
never XY equality. Equality is a falsifier after the join: disagreement clears
the binding and increments `packet_mismatches`.

This captures the original-backed ENG3/TITLE FT4 sequence 102→107→117 then
101→106→114, including reused scratch addresses with changed point roles.
See [cross-module geometry](../../renderer_contract/cross_module_geometry.md).
Slot 100 (`B6B0`) receives **values**, so it clears all three lane IDs. The
[ENG1 mesh association](../../renderer_contract/eng1_geometry_association.md)
requires a face-word/pre-read observer at 2E0F1/2E27B and commit confirmation;
its fourth corner is copied directly by engine code. Those identities cannot
be proved from this callback alone. Such faces retain their complete L0 wire
packet with zero unresolved vertex references. This is an explicit coverage
gap, never a coordinate-based guess. Direct 2D writers likewise remain L0.

Each recorded projection is checked immediately against
`hercules_projection_eval` or `hercules_projection_batch_eval`, without changing
the real GTE state. Batch Z=0 and the single-point min-Z clamp stay distinct.
The Python reader independently repeats the wrap/narrow/divide arithmetic and
checks each available packet corner. `full/emitted` is the fraction of all
emitted drawable primitives (including sprites/known 0x68 writers) with all
corners bound to checked model vertices. It is not a fraction of all scene
geometry, a proof of culled geometry, or a claim that uncovered packets pass
reprojection. Every retained frame reports projection/packet failures and
bounded-buffer overflow; overflow makes the snapshot incomplete.

## Wire format

Each `NNNNNNNN.scn` is little endian, packed and self-contained. Files are
written to `.tmp`, closed, then renamed. External gzip compression is supported
by the reader; compression is outside the process. For compact handoff,
`.scenes.xz` contains consecutive raw SCN1 snapshots in one XZ stream; each
header's `bytes` field delimits its snapshot. `iter_frames(path)` streams either
format with the Python standard library. There are no native pointers
in the wire schema: `*_token` DWORDs are process-local provenance labels, not
stable actor/asset identity and must not be dereferenced offline.

The exact C layout is in [scene_frame.h](scene_frame.h). Arrays follow the
88-byte `SceneHeader` in this order:

| Array | Size each | Contents |
|---|---:|---|
| transforms | 44 | nine signed Q12 rotation WORDs, explicit zero padding, three signed translations, signed screen center X/Y, focal bits |
| vertices | 40 | callback sequence, source token, zero-based transform index, projection slot, model XYZ, screen XY, valid flag, camera XYZ |
| faces | 100 | packet token, actual OT slot, traversal order, four 1-based vertex IDs (0 unresolved), effective page/ABR/CLUT/red state, wire length, corner count, full flag, original wire prefix up to 52 bytes |
| calls | 84 | callback sequence/slot, three argument tokens/bits, up to 32 bytes before and after the provider |

Transform indices refer to `transforms`; a rejected capacity allocation uses
`0xffffffff`. Vertex ID zero is unresolved. The packet command lives at wire
byte 7. FT4 UV, page, CLUT and RGB offsets come from the shared
[packet contract](../../renderer_contract/hercules_packets.h); GT4 raw bytes
retain all four shading colours even though the PC consumer uses only red0.
`blend_mode` is the effective AC60 page-mode cell (ABR bits), not a newly invented
blend enum. Semitransparency comes from command bit 1. Packet raw UV/CLUT/page
words and effective state are kept separately because E1 changes sprite state.
State/clear/VRAM command packets remain in traversal order with zero corners.

`SceneCall` stores pointer arguments as tokens and integer arguments as their
bits. Slots 101/102 retain input XYZ; matrix load setters retain their source;
163/164 retain angle inputs and output matrices; 165 retains input matrix,
output matrix and scale vector in adjacent records. Output-copy values are
also held in vertices/bound packet fields. No interpretation is assigned to
unknown bytes. Matrices are effective model-to-camera transforms. World camera
position/orientation, mesh identity, actor lifetime, animation identity,
unemitted faces and persistent topology are **unresolved L2 fields** in v1.

`flags & 1` means at least one slot-89 submission was suppressed. `flags & 2`
marks the dispatch that resolved the engine, which may contain TITLE setup
operations too. The engine/level metadata is updated at resolution so the first
completed gameplay tick is not mislabeled as TITLE. `overflow`
bits 1/2/4/8/16 denote transform/vertex/face/call/write-binding capacity loss.
`submissions` distinguishes empty from submitted dispatches. Camera transforms
may differ per object; no single effective matrix is mislabeled as the camera.

Read offline:

```powershell
python -B port/render/read_scene.py work/campaign_r/rS/after/gauntlet-scenes.scenes.xz --output work/campaign_r/rS/gauntlet-readback.json
```

Import `read_frame(path)` or `iter_frames(path)` to access the header and tuple arrays; `TRANSFORM`,
`VERTEX`, `FACE`, `CALL` expose their `struct.Struct` layouts. `verify(frame)`
returns independent projection and bound-packet mismatch counts. The reader
rejects truncated headers/arrays, trailing bytes and out-of-range references.
An offline GPU consumer must retain L0 composition for unresolved faces and
must not infer stable identities from these per-frame tokens.
