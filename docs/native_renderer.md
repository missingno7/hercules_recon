# Native renderer architecture and roadmap

> **Status (2026-12-02):** feature work paused by owner priority after the texture-validity contract; port/render,
> port/scene and port/modern stay as built. Resume when most levels run in the classic game.

Owner direction, 2026-12-02. This replaces the earlier "high-resolution
emulation of the original rasterizer" plan. The goal is a faithful modern source
port of Hercules: one reconstructed game, two rendering backends.

| Backend | Purpose | Acceptance |
|---|---|---|
| **Classic** | The original PC pipeline (software GTE, PSX-style ordering tables and primitives, 320x240 indexed framebuffer, shade/palette LUTs), with its limitations | Pixel-exact against original captures (`work/campaign_s/orc`); the regression oracle |
| **Modern** | A native, hardware-accelerated renderer that draws the game's *scene*, the way Polymost draws Build's sectors rather than emulating its column renderer | Semantic and visual fidelity to the original's art and composition; not pixel-identical |

Gameplay is shared. By default both backends run the identical simulation and
must produce identical game-state hashes. Modern-mode gameplay adaptations
(e.g. for widescreen) are allowed only as explicit, evidence-backed, individually
reviewed changes isolated from classic behaviour. None are approved yet.

## How the original draws

Engines (ENG1/ENG3/TITLE) load meshes and level data, update actors, set
rotation/translation matrices and light/colour state in a software PSX-style
geometry unit (EXE host GTE, `src/pc/host_gte_*`), project points to integer
screen coordinates, back-face cull, build textured/shaded primitives into an
ordering table, and submit it through host slot 89 (+0x164, EXE 0xAC60). The host
rasterizes affine, unclipped, depth-less polygons into a 320x240 indexed image,
then remaps through shade tables and a palette. Per-vertex depth, sub-pixel
position, culled faces and perspective information are gone by that point.

The modern renderer must therefore read the scene **before** projection.

## Layers

```
simulation (reconstructed engines, original timing, RNG, state)   <- unchanged
        |  read-only observation, never re-executed
scene extraction  ->  SceneFrame (immutable snapshot per simulation tick)
        |                                   |
classic backend (original host path)   modern backend (SDL3 GPU)
        |                                   |
   320x240 indexed image            native resolution, own frame rate
```

`SceneFrame` holds: camera (position, orientation, projection parameters),
static level geometry references, actor instances (stable identity, mesh and
animation-frame identity, world transform), materials (texture page, CLUT, UV,
semi-transparency mode, shading/lighting inputs), 2D overlay items (HUD, sprites,
text, movies) with composition order, and global effects (fade level, palette
state, clears). Rendering consumes snapshots only: it never calls engine code,
advances RNG or mutates game state.

## Extraction levels

| Level | Source | Gives | Limits |
|---|---|---|---|
| L0 | Ordering-table primitives at slot 89 | Exactly what classic draws | Integer screen space; no depth, no culled faces |
| L1 | Host GTE/matrix/colour slots + primitive emission, associated by provenance | Model-space vertices, matrices, light inputs per emitted face, UV/material | Only faces the engine emitted this frame; per-frame association |
| L2 | Engine state and assets: mesh/level formats, actor pool, camera, animation tables | Full topology (incl. culled faces), persistent meshes, stable identities, camera intent | Needs format and state recovery per engine |

**Decision (2026-12-02, after measurement):** the modern renderer is built on
**L2**. L1 capture through the projection slots (committed opt-in, `port/render/`)
reproduces classic packets exactly but attributes only about 1% (Training) and
8.5% (Gauntlet) of primitives to their source faces, because the callbacks carry
no face identity. L0 and L1 stay as **diagnostic evidence** for validating the
recovered scene semantics; the modern renderer does not consume them.

The renderer seam (`port/render/renderer.h`) is the **classic** rendering and
verification boundary. The modern renderer consumes a separate, reusable,
read-only **scene extraction boundary** (`port/scene/`, in progress) that reads
the engines' own decoded level geometry, meshes, shapes, actor state,
transforms, camera, animation and material/texture state. It must not duplicate
asset loaders, scene interpretation or gameplay logic, and must not become a set
of level-specific hacks: offline file parsers (such as the first Gauntlet proof)
are cross-checks, not the production path.

### Matching constraint

Engine and host sources are matched against VC5 (`recovery.json`). Do not add
observer calls to matched functions. Observe through:

1. **Read-only state readers** in `port/scene/` using the reconstructed structure
   definitions and data owners (the engines' decoded, in-memory data).
2. **Host-interface wrappers in `port/`.** Engines reach the host only through the
   250-DWORD interface table, which the port assembles (`port/title_host.c`).
   A wrapper calls the real host slot, then records inputs and outputs (texture
   uploads and palette state, for example).
3. **Asset parsers** only as independent cross-checks (read-only; never modify `assets/`).

### Visibility and ordering

Classify each original visibility and ordering mechanism (ordering-table slots,
depth gates, section/row selection, back-face culling, draw order of sky,
shadows, decals, transparency and HUD) as either **required for scene
correctness** (intentional composition the modern renderer must reproduce) or
**an approximation** that GPU depth testing, clipping and frustum culling replace.

Classification (2026-12-02, [native_renderer_ordering.md](native_renderer_ordering.md)):
34 mechanism families, 18 required, 7 approximations, 9 mixed. Opaque depth
sorting is replaceable by the depth buffer; explicit priority, masks, shadows,
blending, state episodes and script-driven visibility are not. Mixed rules are
split by ownership before any visibility is widened.

Any unavoidable source change follows the normal matching gates (and, if
compiler-dependent, `docs/compiler_exceptions.md`). Strict guarantees are never
weakened for the renderer.

## Modern renderer goals

- GPU transform, projection, clipping, perspective-correct texturing, depth
  testing; arbitrary resolution and aspect.
- Eliminate vertex snapping, jitter, affine warping, resolution-dependent edges
  and unintended ordering artifacts.
- Preserve intent: palette effects and fades, lighting/shading, transparency
  modes, special composition rules (sky, HUD, overlays, movie). Indexed textures
  may stay (CLUT lookup in shaders) where that reproduces palette effects most
  naturally; the framebuffer need not be indexed.
- Depth buffering for opaque geometry; semi-transparent and intentionally
  ordered content follows recovered composition semantics, not a blanket
  depth test.

## Timing and interpolation

Simulation keeps original cadence. Rendering runs independently (60/120/144+).
Interpolate between consecutive `SceneFrame`s at the level of camera pose, actor
transforms and animation frames (with stable identities), not final screen
vertices. Snap on discontinuities: spawn/despawn, actor-slot reuse, camera cuts,
level restarts, teleports. Identity must come from observed lifecycle events
(raw pool addresses are reused; see `renderer_contract/temporal_state.md`).

## Widescreen

More than a wider framebuffer: camera framing, projection, render visibility,
level boundaries, object activation, spawning, gameplay culling and HUD anchors.
First keep gameplay identical and widen only render visibility; inventory every
gate that affects gameplay (activation, AI, spawn) separately from render-only
culling. Gameplay adaptations come later as reviewed proposals.

Inventory (2026-12-02, [native_renderer_boundaries.md](native_renderer_boundaries.md)):
visibility is **shared simulation input**. ENG1 terrain bounds feed scripted actor
positions; ENG3 terrain ranges feed spawning and cleanup; projected actor
coordinates and visible/rejected flags drive lifetime, AI, sound and effect
selection; camera framing feeds spawning. So the modern renderer keeps its own
private projection and visibility, snapshots after the canonical writes of each
tick, never re-runs render-list builders or animation interpreters, and never
publishes widened values back into game state. The same document lists the
per-tick order, pose, animation, allocation, release, restart, focus and clock
facts that interpolation needs (stable identity requires port-side lifecycle
observation; raw slots are reused).

## Verification

| Subject | Criterion |
|---|---|
| Classic | Pixel-exact original captures (A/B-stable runs, tick-mapped) |
| Extraction | Re-projection of L1/L2 data through original arithmetic reproduces classic primitives exactly; extraction never changes state hashes |
| Modern | Semantic scene checks (visible meshes, materials, transforms, composition order) plus side-by-side review against original captures |
| Gameplay | Identical state hashes with either backend and any render rate, unless an approved modern-mode adaptation applies |

## Reuse of earlier work

`renderer_contract/` stays the evidence base: packet layouts, palette/shade/texture
semantics, edge and fill rules (classic backend), projection points and vertex
association (L1), temporal-state findings, visibility gates, composition and
writer inventories. The DLL-hooking boundary (`ddraw.dll` proxy, pre-entry table
publication, original-process interception) no longer drives the architecture,
because the port owns the host. `dropin_renderer/` contributes its SDL3 GPU probe,
indexed-texture backend and capture structures where they fit; it is not the
final structure. The per-file review is [native_renderer_reuse.md](native_renderer_reuse.md).
Port renderer code is C by default; the modern backend may use C++17 where it
reuses dropin_renderer pieces (port code is not matched source).

## Roadmap

| Phase | Deliverable | Gate |
|---|---|---|
| R0 Seam | Done (23c2ed2): renderer interface in `port/render/`; classic = existing host path | Frames byte-identical; original comparisons still pass |
| R1 L1 diagnostics | Done: opt-in slot wrappers produce `SceneFrame` v1 for validation | Re-projection reproduces classic packets (verified); coverage 1-8.5%, so not the modern input |
| R2 Playable level | Scene extraction boundary (`port/scene/`) plus a live modern backend: one level (Gauntlet) playable with geometry, textures, animated actors, sky, effects, sprites and HUD | State hashes unchanged; side-by-side review; then further levels to expose gaps |
| R3 L2 scene | Level and actor mesh formats, camera parameters, animation identity, persistent GPU resources | Coverage per level; L1/L2 agreement on emitted faces |
| R4 Composition | HUD/2D, transparency modes, fades/palette, sky, movies, text in recovered order | Side-by-side review; no invented layers |
| R5 Timing | Independent render loop, state interpolation, discontinuity handling | Identical state hashes at any render rate |
| R6 Widescreen | Boundary inventory, render-only widening, HUD anchoring; later reviewed gameplay proposals | Gameplay identical unless an approved adaptation applies |
| R7 Options | Filtering, MSAA, texture options | Off by default where it changes intent |

Classic fidelity work (all levels frame-exact) continues in parallel and remains
the reference for everything above.
