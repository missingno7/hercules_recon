# Optional live modern backend

ENG1 and ENG3 use producer-proven texture ranges from SceneSnapshot section54. The
renderer checks each draw's conservative wrapped UV rectangle and omits only
draws that could sample UNKNOWN bytes. Valid draws continue; ENG3 no longer
falls back to a complete classic frame because one material is unavailable.
TITLE retains its indexed-image presenter. ENG1 source probes now consume an
engine1 L2 scene; see [the ENG1 boundary](../scene/eng1b.md)
for native composition, backdrop/HUD, submitted floor silhouettes and omissions.
Enhanced source probes additionally support scoped rotated, paired, screen and
group sprites through [typed ENG1 notices](../scene/eng1c.md). The normal engine
archive and release host contain no notification code.
Campaign route coverage, additional backdrop/colour data and retained-data
frontiers are described in [the sc1d extension](../scene/eng1d.md).
Passwords6/7, wrapped visits and profile objects are described in
[the sc1e extension](../scene/eng1e.md). Hydra's special mesh/cache modes remain
an extraction gap; a scene presentation does not imply complete scene coverage.

This probe-only SDL3 GPU backend consumes `port/scene/SceneSnapshot`, separately
from the classic renderer seam. Classic stays the default. The ordinary release
host never links modern code, the extractor or diagnostics. No engine function,
render builder, animation interpreter, asset reader or classic packet stream is
called by modern. The canonical tick still performs its complete classic work;
this first live integration retains that work for state/frame regression.

Build the existing MSVC x86 engine probe with
`HERCULES_BUILD_MODERN_RENDERER=ON`, `HERCULES_BUILD_SCENE_EXTRACTION=ON` and
the existing ENG1/ENG3 diagnostic options in `port/README.md`. The focused
reproduction command is `python -B work/campaign_r/rL2/live/build.py msvc`;
it rebuilds the host from port sources and retains source-built rX engine DLLs.
`build.py mingw` builds the same backend with GCC i686 and those same MSVC DLLs.
SDL is pinned to 3.4.16. The GPU driver is SDL's D3D12 backend, with DXBC compiled
by the system `d3dcompiler_47.dll`; no new external shader dependency is needed.

For source DLL switching and keyboard play, build the source smoke host. From
the repository root in PowerShell (MSVC2022 Win32, SDL3.4.16):

```powershell
$cmake = 'C:/Program Files/Microsoft Visual Studio/2022/Community/Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe'
& $cmake -S port -B work/sc1/e/build -G 'Visual Studio 17 2022' -A Win32 -DSDL3_DIR=C:/tools/sdl3-3.4.16-i686/lib/cmake/SDL3 -DHERCULES_BUILD_GAME_SMOKE=ON -DHERCULES_BUILD_ENG1_INIT_PROBE=ON -DHERCULES_BUILD_ENG3_DIAGNOSTIC=ON -DHERCULES_BUILD_SCENE_EXTRACTION=ON -DHERCULES_BUILD_SCENE_NOTIFICATIONS=ON -DHERCULES_BUILD_MODERN_RENDERER=ON -DHERCULES_ENG1_GAP_LINK_LOG=D:/Prog/hercules_scene1/work/sc1/e/eng1-link.log
& $cmake --build work/sc1/e/build --config RelWithDebInfo --target hercules_eng1_probe_link_audit -- /m:1 /nodeReuse:false
& $cmake --build work/sc1/e/build --config RelWithDebInfo --target hercules_game_smoke -- /m:1 /nodeReuse:false
```

`python -B work/sc1/e/build.py --notices on` records these build inputs and
copies the complete source bundle to `work/sc1/e/bin-play`. The CMake smoke
output is `work/sc1/e/build/smoke/RelWithDebInfo`. Keep the source `title.dll`,
`eng1.dll`, `eng3.dll`, SDL3 and their matching PDBs beside the executable.
Before retaining the bundle, run the selected-provider audit against the actual build:

```powershell
python -B scripts/census.py --port-build work/sc1/e/build --configuration RelWithDebInfo --jobs 1 --output work/sc1/e/providers-on.json
```

The host verifies source DLL markers and the host directory before loading.
It is a probe build; the release host remains independent of this renderer.

Launch the retained source game host:

```powershell
New-Item -ItemType Directory -Force work/sc1/e/play/manual-profile | Out-Null
& .\work\sc1\e\bin-play\hercules_game_smoke.exe --windowed --assets .\assets\pc\HERCULES --profile .\work\sc1\e\play\manual-profile --renderer modern --modern-size 960x720 --steps 10000
```

Navigate the normal TITLE menu/password UI and play with the existing configured
keyboard controls: arrows move, Z jumps, X swings the sword, C punches, D
power-punches and S changes weapon. Omit script-walk, tape and engine-idle
options for keyboard play. The 10000-dispatch limit is a finite probe cap.
Alt+Enter toggles desktop fullscreen. The window is resizable;
the GPU target follows actual swapchain pixels. Add `--modern-aspect 16:9` for
private horizontal widening, or `--modern-size 1920x1080` to choose initial client
size. Default modern framing is 4:3 with black bars. TITLE uses its completed
indexed classic image through a GPU palette pass at 4:3. ENG1 and ENG3 draw
their own scene snapshots; no classic world image is composited into a scene.
The retained bundle is freshly source-built and its source-module switching is
checked by finite routes. Those checks do not certify live keyboard interaction
on a user's desktop; the prior desktop restriction is recorded in
`work/sc1/d/play/final_receipt.json`.

The host scheduler remains the original 33-ms accumulator/catch-up scheduler.
One owned scene copy is retained per completed tick. Display frames use the
SDL swapchain's VSYNC cadence independently of the scheduler. ENG3 camera sampling
interpolates the last two effective views with one tick of latency. It snaps on
epoch/focus/layer/resource/wrap observations, discontinuous focal state, gaps,
nonzero pitch, >=128-unit displacement or >=256/4096-turn change. This is a
**temporary conservative camera continuity policy**, not a universal camera-cut
proof. Actors snap while `SCENE_IDENTITY_SAMPLED` remains set; endpoint equality
cannot prove intra-tick lifetime continuity. See `port/scene/scene.md` and the
open requests in `work/campaign_r/rX/requests.md`.

`scene_mesh.cpp` factors decoded tile/track coordinates into private world
geometry (ENG3 20C50/20ED0/21390/21A10), reads already-built tracks, and retains
engine-eligible layers/rows plus authored skip runs. It widens only its own
column/frustum traversal. ENG1 terrain follows 2DA90's visited row interval
(lane terr1, `port/scene/eng1e.md`) and its native per-cell near rejection:
2E3B0 omits a straight cell whose WORD MAC Z is below 0xC0 (0x100 when turned
or pitched) and 2E7A0 a cylinder whose quarter Z is below 0x40; this is not a
screen bound, so it also applies in 16:9 (it did not fire in the measured
routes). Origin projection stops are screen bounds and are not replayed. Object blocks/faces and resolved packed morph points
come from the scene catalog/tick. Opaque geometry uses GPU projection,
perspective-correct UVs, native sidedness and a D32 depth buffer. Sprite assemblies
use premove poses, signed origins, live cache/CLUT, shade and the separate sprite
focal from 9030. Native mode-5/231A0 matrices already include scale; modern factors
them back to world coordinates once, then projects them on the GPU. It preserves
the source planar texture mask, clip and indexed blend, with depth read and no
depth write. Shadow receiver bias is a small presentation correction, not a
simulation pose write. Sources: `src/title/u02b70.c`, `src/eng3/render_unit_22f00.cpp`,
`src/eng3/matrix_initializers_394b8.c`; ordering rules O13-O20/O22. These world
factoring/receiver policies are ENG3-specific. ENG1 retains camera XYZ and uses
native OT keys for actor/terrain composition, with no receiver correction.

ENG1 terrain face selection (lane face1). 2DF20 keeps a face when host B4B0's
NCLIP over the cached integer SXY of vertices 0,1,2 is >=0 (winding 0) or <=0
(winding 1); zero-area faces are drawn. `eng1_terrain.hpp` recomputes those SXY
from scene data through the producers' integer route (2E3B0/2E600/2E6C0/2ED10,
2E7A0/2EA50/2F340, 2EF60/2F120 into B740/B920). In every measured run each
classic terrain packet had a modern face with identical integer corners. When a
face's native corners meet the original 320x240 view, modern applies that native
decision and draws both GPU triangles from continuous geometry. Outside the view
(16:9 margins, widened rows/columns), continuous GPU sidedness remains: the
original never drew those faces. The native SXY do not position geometry. The
continuous surface sits on average +0.9/+0.6 px (x/y) from the native corners,
at most 3.1 px for near cylinders such as level 7 cell 10,6,1. Those offsets
come from the native floors (Q12 products, the even-floored translation and the
projection), so they are precision, not extraction error. Anchoring vertices to
the native integers would reintroduce per-vertex wobble and cracks between cells.

Native raster convention (lane e1res). This is separate from anchoring. B920
stores SX/SY as `floor((h*MAC>>16)+offset)`, and the matched host rasterizer
(0C2E0/0D420) fills rows `[y0,y1)` and spans `[xl>>16,xr>>16)` from those
integers. A classic face therefore covers pixel `i` when its continuous leading
edge is below `i+1`; the GPU tests the pixel centre `i+.5`. Over in-view
straight cells the continuous corners sit +0.48/+0.46 px from the native ones
(uniform, the floor). ENG1 terrain faces and 31540 object faces, both projected
through B920, are drawn `0.5-1/64` classic px up-left (vertex mode 0.25,
`eng1_native_raster`, shader). The 1/64 keeps exact-integer edges, such as the
MAC=0 centre line or horizon where SX equals the offset, on their own pixel.
Their texture keeps its previous phase: the UV is moved back by the same offset
through screen derivatives and clamped to the face's texel rectangle, so a
boundary pixel never reads a neighbouring texel. Sprites, effects and 2D items
already use the native integers and are unchanged. Geometry-only check
(work/e1res `rastersim.py`, 300 ticks, every tenth): the pixel-set difference
between the host fill of the native corners and GPU coverage of the continuous
corners fell 27.1->20.5 % (L9), 20.5->10.9 % (L7), 18.7->13.1 % (Training),
19.8->16.2 % (L11), 11.6->7.3 % (L3), 10.4->6.2 % (L6) and 9.5->6.4 % (L5).
Cylinder cells keep a further +0.26 px x bias from the 2E7A0/2EA50 Q12
truncations. That bias is not corrected; the remainder is per-face precision.

Paint order versus depth (lane face1). Modern keeps a depth buffer for opaque
terrain and objects. Translucent and sprite draws are still ordered by OT
bucket against the opaque bucket mask. Painter differences from the original's
coarse OT are treated as artefacts and left depth-correct. Three cases are
measured:
- level 9 pillar bases (2DF20 buckets from the cell origin and the authored
  per-face displacement) drawn over the nearer cloud cell;
- the level 6 boulder (mode 0, real Z) against the Hydra jaw;
- the interpenetrating Training pedestal slab and drum (mode 0, 31540
  two- or four-vertex average Z).
One forced order is reproduced. 32A30 (mode 4) stores ordering Z 0xC00 for every
point, where 32AA0 (mode 7) stores the actual Z; nothing else differs between
them. In the measured level 6 run, the only mode-4 object is the arena floor disc (frame 3), not the
boulder. Modern depth-tests such faces with depth scaled by `0xC00/originZ`
(vertex sample_u, shader camera-space path). The shape and XY stay unchanged.
The floor therefore sorts as if it were at 0xC00, as in the original, and objects
resting on it are not clipped by it.

The colour target remains an integer palette index at native resolution. Source
index zero discards before depth writes; CLUT/shade lookup then precedes the
selected destination-indexed blend. Each blended draw samples a completed copy
of its destination. The final host shade remaps the composed indices before
palette expansion. This preserves shade-to-zero and all four blend modes;
`followup5/indexed_fixture.py` also checks opaque/shaded route separation,
partial-range permission, direct colour and per-draw refusal on the GPU.
There is no RGB alpha approximation for the game's semitransparency or fade.

Before uploading scene textures, modern validates the current epoch's exact
kind3 partition of raw VRAM. INITIALISED spans must have complete coverage and
no unknown byte. Missing/malformed/stale/WRITE_COVERED spans grant no sampling.
The six vertices of each draw bound a conservative UV rectangle, including
nearest-sample rounding and modulo-256 wrapping (pad 6 code64 rows instead check
the exact linear row/page bytes of native 0CAB0). Unknown texels in that bound
omit that draw, with at most eight diagnostics. Accepted draws retain source
order and clip state; batching happens only after refusal. The GPU atlas starts
with deterministic unused bytes, then receives **only certified raw bytes** on
referenced pages. Unknown raw storage is never uploaded. This is conservative:
unknown padding inside the rectangle can hide a draw even if no covered pixel
would sample it. A page-summary or palette assignment is never permission.

Direct-colour mesh materials use the authored constant palette index, without
a texture read. For PC opaque D420, engine CLUT words224..255 normalize to raw
row zero: no PSX palette-cache bytes are sampled or required. Host remap rows
480..510 come from SCENE_CLUT_REMAP. E680/DD70 semitransparency ignores CLUT,
optionally shades a nonzero raw source, then performs destination-indexed blend.
Opaque D420/CC50 does not apply the red shade row. The LUT/palette sections retain
the actual completed host writers (071A0/068C0), independently of VRAM validity;
see renderer_contract/palette.md, pixels.md and shaded_edges.md.

ENG3 terrain/object colour (lane e3shade, `eng3_shade.hpp`). The terrain CLUT
row is 206F0's clamp((visit.depth-0x40)>>shift,1,limit), with shift/limit from
the level row (`SCENE_ENG3_FOG`, g_eng3_levels_39870 bytes 12/13: L2/L8 5/29,
L10 6/30). visit.depth is recomputed per cell with the original integer path:
one reference point per cell (straight 20C50/20ED0: the cell origin; curved
21390/21A10: the curve corner), BB00/BC30 Z row, WORD B740 with Z>=1, >>2.
The old float centroid with fixed 5/29 doubled L10's rows and was off by one or
more on 30-70% of measured L8 cells. Semitransparent terrain faces (E680) now use
the red byte of colour lane 0 as their shade row, as the PC route does: GT4 cells
take vertex v0's 20ED0/21A10 corner-shade interpolation into the colour table,
FT4 (flags&8) cells colors[(u8)(flags>>6)+(flags&7)*64]. Opaque terrain still
ignores colour (D420). Objects (23EF0) take the row from the actor's own native
depth (+0x10)>>5 (1..29) and are semitransparent only when flags_054&4, with the
23B00 colour word: engine colour 40630 scaled by w_04a when it is not 0x80
(byte-wrapped). Sprites use the same scaling. Limits: 23B00's floor-lit route
(flags_054&0x600) needs ambient 40634, an unowned diagnostic cell, so those
actors keep the engine colour; 21A10 never writes the reference Y, which is
unread only at zero pitch (all measured ticks); modern's GPU geometry has no
pitch either. 21A10's own near rejection (MAC Z<0x20) is replayed by e3geo.

ENG3 world geometry and actors (lane e3geo). Terrain point byte3 is signed in
every native projector (20C50/20ED0 `sar 0x17`, 21390/21A10 `sar 0x18`); the
unsigned read had opened the L10 arch/ceiling holes. Terrain and object faces
follow host polygon admission (AC60 -> D420/E680): a face with a corner at
camera Z < 1, or a projected bounding span >= 0x800 in X or Y, is not drawn
(the L8 near dark-red slab). Faces the host still draws from WORD-wrapped
corners are not reproduced. 21A10 returns -1 when its curve reference corner
has MAC Z < 0x20 and 206F0 then emits no packet for the cell; modern skips the
cell the same way. Actor sprites and object origins use the drawn anchor of
24A80/24B00 -> 24BB0 (`native_anchor`): the BB00/BC30 matrix on the data_014
sine table, translation floored to even camera units, position words narrowed
by >>16, the integer curve-angle step (dist/2) and (T*k)>>12 radius, WORD B740.
The resulting camera-space point is mapped back through the zero-pitch camera
inverse, so the GPU anchor equals native w_0c/w_0e/w_10 (88,342 of 88,342
actor-ticks exact on the L2/L8/L10 mixed tapes). Mode-0 sprite size is 03050's
integer v = scale*(g_2CBE8/2)/w_10 per 256 texels. The previous continuous pose
was up to ~11 px off at near depth (L2 near dummy, L10 ice crystals) and made
Hercules appear in front of a nearer dummy. Pre-movement owners retired after
their draw keep the cell they drew when the frame reference still names their
own 0x46 cell (b_02 == 0x46, use count 0); otherwise they stay unresolved.
By design: textures are perspective-correct, so near faces that the host
interpolates affinely over a huge screen area (L2 near plank/column, L10 near
rock slab) show different texel detail. Terrain and object vertices stay
continuous (terrain +0.6..1.4 px vs native); object vertices are native since
lane e3obj (below).

ENG3 object faces (lane e3obj) follow 23D90 -> 23EF0 per vertex with the
original integers (`native_object`/`native_vertex`). 24F50 builds the object
matrix with host BB00 from (rx<<2, (ry<<2)+r, rz<<2), r = 24BB0's -(cell
angle08 + yaw), and BC30 by w_03a<<5 (per axis with flags_054&0x80; that branch
skips BC30 when (x|y|z)==0x100, so the matrix stays x1). The translation is
the 24B00 anchor MAC plus 193E0's unrotated camera-space origin offset
(o*w)>>7. Each vertex is host B6F0/B920: MAC = WORD((M*V>>12)+T), MAC Z<1
clamps to 1, SXY = WORD((((H<<16)/Z)*MAC>>16)+OF). Face selection is
23EF0's: w&8&&w&1 bypasses NCLIP; otherwise host B4B0 MAC0(v0,v1,v3)>0
rejects unless w&0x40 and MAC0(v1,v2,v3)<=0, which emits the whole quad; then
the host refuses a WORD-SXY span >= 0x800. Accepted faces draw with no GPU
culling at the native MAC points (mapped back through the camera inverse), so
the GPU projects them within rounding of the integer SXY. There is no near
rejection or subdivision in 23EF0: per-object gates are 23D90's w_10 range
and 19570 radius test; the OT bucket is per face ((v0.z+v2.z)>>3, or the
4-corner sum>>4 with flags_054&0x40) and the CLUT row per object. A face
with a clamped corner has wrapped SXY; the host may draw it from garbage
corners, modern does not (counted as object_clamped). Extraction no longer
applies 24420's packed X/Y carry to 24280 points (mode 0, or fraction 0): a
negative X had lowered Y by one unit. Measured with `HERCULES_E3OBJ_REJECTS`
packet dumps, every accepted on-screen native face equals a classic packet's
WORD XY (3,612 faces, L2/L8/L10), and no NCLIP-rejected face appears there.
By design: textures stay perspective-correct, so a face with a corner a few
units in front of the eye (L10 near slab, MAC Z 5..12) shows a different texel
spread than the host's affine 4-gon edge walk; the selected faces, UVs, CLUT
and texture window are the original's.

ENG3 near-camera selection (lane e3near). Terrain faces are selected with the
original integers (`native_cell`/`native_terrain_point`): per row 20B60
(straight) or 21200 (curved) build the cell matrix (BB00, BC30 x2, even-floored
translation), each packed point goes through 20C50/20ED0/21390/21A10's integer
offsets and host B920, and 206F0's NCLIP over v0,v1,v2 (MAC0<0 rejects winding
0, MAC0>0 winding 1) plus the host 0x800 span refusal decide the face; a face
with a clamped corner (MAC Z<1) is not drawn (open: the host draws such a
face from its wrapped corners when the span stays below 0x800; classic emits 10
such faces in L2 mixed, ticks 20-23, 52 and 704). Accepted faces draw both GPU triangles without GPU culling at the
continuous vertices (positions unchanged). Measured with
`HERCULES_E3OBJ_REJECTS` packet dumps on L2/L8/L10 walk-left and mixed, every
tick: 3.95M accepted on-screen (and 0.93M off-screen) terrain faces all equal a
classic packet's four WORD SXY; none of 0.99M NCLIP-rejected faces appears there. 204C0's column walk (eight
columns per side, ending after a straight cell whose reference point projects
outside SX -0x20..0x140 resp. 0..0x160) is reproduced as a diagnostic category
only: it is a screen bound, so unvisited cells are still drawn (on L2 a few far
horizon faces per tick fall inside the 4:3 view; none near the camera).
Objects now follow 24B00/23D90's whole-object gates, which modern had replaced
by GPU clipping: 24B00 zeroes w_10 when the actor X>>7 is at or past the
layer's engine row range end, or (X - w_03a*32/256 - 0x30)>>7 is before its
first row; 23D90 draws nothing when (w_10-1) > 0x67F unsigned (anchor MAC Z
below 4 or beyond 0x1A03), and when the unsigned WORD w_0c > 0x140 or w_0e >
0xF0 it calls 24A00 (TITLE 19570, matched), which culls the object when its
anchor SXY plus the shape radius (scale*(focal>>1)/w_10*k>>8) misses the view.
The depth and range gates are not screen bounds and apply in 16:9; 19570's X
interval widens to the modern 16:9 view (-54..374). w_0c/w_0e/w_10 come from
the native anchor (24B00: B920 SXY, MAC Z/4). These gates removed the L2
one-tick left-half polygon (anchor MAC Z 1..3, w_10 0, ticks 1627/1634), the
L2 right-edge rock (range first row passed, walk-left 1280 cluster) and the
L8 near slabs at 2878/2917. Measured the same way: no gated face appears in a
classic packet (10,798 gated faces); all 658,470 accepted on-screen object
faces stay exact. By design and unchanged:
near faces with a corner a few units in front of the eye (L10 rock, L8 wall at
mixed 320) show perspective-correct texel spread where the host walks UV
affinely across the screen; their faces, SXY, UVs and CLUT rows are equal.

ENG3 actor ownership and order (lane e3own, details in
work/campaign_s/e3own/wt/work/e3own/README.md).
- Released owners. 03CD0 decodes a frame during the 08B20 draw, and the owner
  can be released later in the same dispatch: its live_mask is cleared, but b_02
  and the cell links stay, and the frame-end flush still uploads the cells (L2
  dummy breaking, ticks 701/1759).
  - The producer certifies such a chain only under all of these conditions:
    b_02 changed since the last window end, its quadrants are free, it
    reproduces 04CA0's exact quadrant classes (ENG3 0x39AB8 {1,3,5,15}), and no
    other recent chain touches it.
  - Pre-movement extraction takes the drawn cell from a b_02 that changed
    between the pre-movement copy and the tick end.
  - For interpolation work: an actor can be drawn and freed in one tick; debris
    allocated that tick first draws in the next tick; freed cells are reused by
    other owners in the next tick. Key cache identity by (resource, frame,
    b_02, window), not by cell.
- O15 water band. With flags_054&0x10000, 058E0 re-projects the anchor lifted
  by +0x26 (SceneActor.y_offset) and clips everything the actor emits to the
  rows above that waterline (0x20000) or below it. With 0x20000|0x40000 the band
  ends at the old w_0e and the sprite moves down. Modern uses the same integer
  waterline as a batch scissor at any width (L2 wading Hercules).
- Transparent order (O01/O02/O03). Semitransparent cell faces use their native
  slot, clamp(0x7ff-visit.depth)-(uv>>24) from the cell's single reference
  corner. ENG3 sprites and submissions use 0x7fe-(w_10&~3). Within a slot, the
  actor is drawn before the face (20190 inserts before 08B20), and continuous
  anchor depth breaks ties between sprites. This restores the L10 mist floor
  over Hercules' legs; it was not a reflection.
- Open: L10 crystal sprites still sit 1-2 px from classic. Their pose is
  native; the integer sprite placement is unverified.

The source plane for the tick100 left shadow is 3..9 world units below sloping
terrain. A bounded O16 receiver policy projects its silhouette along camera rays
onto a nearby static opaque ground triangle (within64 units, slope <=37 degrees).
It preserves source screen coverage, UV mask, blend and depth-read/write-off,
with the existing small depth bias. Walls and actor meshes are not receivers;
wall occlusion still uses the depth buffer. This is a modern presentation policy,
not an original dynamic-light or universal receiver-ownership claim.

Backdrop/HUD records are explicit 2D composition. The backdrop precedes the
world without depth; the Gauntlet (16C40) and Cyclops (071A0) strips repeat
their source explicitly and can extend into 16:9 (the Gauntlet only while its
conditional band is inactive). Other backdrop episodes retain their authored
coverage and clips. The observed host clear index (frame prefix +18..+1B, ENG3
0AD60's level RGB) is the ENG3 canvas clear; Gauntlet shows it at the horizon
under the strip's lower edge. ENG3 render mode 6 (03D10) sprites sit at their
own native screen XY with raw +3A/+3C scale and the +3E ordering depth: the
Cyclops Titan and skyline (buckets 38/6, below every terrain and 24A80 sprite
bucket) join the backdrop pass in bucket order; the HERCULES letters (bucket
2042) are drawn in the ordered screen pass, centred. They snap per tick like
the strips; windowed camera interpolation does not move them. HUD coordinates use a 320x240 virtual canvas;
left/right groups anchor to the corresponding content edges in 16:9. The source
panel's intra-group order and alternate texture bank are retained.
SPRT-form HUD, backdrop items and kind-0 ENG1 grid runs copy one texel per
canvas pixel from page+(V<<8)+U+column (CAB0/C8F0, pad 6). Unit FT4 fade
items sample [u0,u1) (pad 3), and halved grid kinds use the generic top-left
texel set (pad 5). Interpolating the inclusive last texel with nearest
rounding was exact only at 1x and drew seams between abutting items at 3x
(lane seam1). `HERCULES_SCENE_PACKET_DUMP=T1,T2` with
`HERCULES_SCENE_COVERAGE` adds the consumed classic packets and the modern
2D/sprite quads at those ticks to the coverage lines (diagnostic only).

Finite regression/captures and remaining limitations are recorded in
`work/campaign_r/rL2/live/handoff.md`. `--modern-capture DIR` saves actually
rendered ticks 100/300/600 as PNGs. `--modern-capture-ticks
100,300,600,1500,3000` selects other completed ticks; headless finite probes
render every snapshot.
Add `--modern-capture-sequence` to select by completed-snapshot ordinal since
host launch. This keeps captures aligned with a finite input tape when native
level ticks reset after death; the PNG label is the ordinal and the log retains
the source tick/epoch. Snapshot simulation identity is unchanged.
`--modern-input-smoke` is diagnostic only: RIGHT at ticks120-180, and in a window
resize/fullscreen/restore at ticks200/240/280. Scripted fixtures consume synthetic
keys; use the normal launch above for live keyboard play.

`--modern-motion DIR` records up to90 640x360 PNG display samples during ticks
90..179, at no more than25 samples/s, plus actual monotonic timestamps, camera
pose, interpolation alpha and sampled-identity flags in motion.jsonl. These are
live GPU readbacks, not replayed snapshot files. Actor transforms still snap
while scene.md requires SCENE_IDENTITY_SAMPLED; camera is interpolated, so some
actor-to-camera relative stepping remains visible at the original 33-ms cadence.
The archive-only fixture may define HERCULES_MODERN_PREVALIDITY_FIXTURE for the
integrator-authorized composition cross-check. Canonical CMake and live probes
never define it, and there is no runtime validity bypass option.

The motion option reduces only the probe's *visual* checkpoint to the endpoint.
Per-tick state hashes remain enabled; normal full600 frame verification uses
no motion option and still captures every neutral Gauntlet classic frame.
This prevents synchronous native-window readback/hex-reporting each tick from
limiting the diagnostic display loop to roughly12 fps. The live motion GIF is
subsampled from display frames; motion.jsonl records its actual sample times.
Source-built producer DLLs for this round come from rX/producer/bin-msvc; both
MSVC and MinGW host runs use that MSVC x86 engine, never an original game DLL.
