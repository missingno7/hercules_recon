# Native renderer architecture and roadmap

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

Start with **L1** for the first end-to-end proof (fastest route to real geometry
rendered with GPU transforms), self-checked by re-projecting through the original
GTE arithmetic and reproducing classic L0 packets bit for bit. Move content to
**L2** progressively: static level geometry first, then actors and animation.

### Matching constraint

Engine and host sources are matched against VC5 (`recovery.json`). Do not add
observer calls to matched functions. Observe through:

1. **Host-interface wrappers in `port/`.** Engines reach the host only through the
   250-DWORD interface table, which the port assembles (`port/title_host.c`).
   A wrapper calls the real host slot, then records inputs and outputs.
2. **Read-only state readers** using the reconstructed structure definitions.
3. **Asset parsers** for the original data files (read-only; never modify `assets/`).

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
| R0 Seam | Renderer interface in `port/`; classic = existing host path | Frames byte-identical; original comparisons still pass |
| R1 L1 extraction | Slot wrappers produce `SceneFrame` v1 (vertices, matrices, faces, UV/material, OT slot) | Re-projection reproduces classic packets on every frame of reference runs |
| R2 GPU proof of concept | SDL3 GPU draws Training/Gauntlet from `SceneFrame` v1 at native resolution with GPU transforms and depth | Recognisable, stable level and actors; state hashes unchanged |
| R3 L2 scene | Level and actor mesh formats, camera parameters, animation identity, persistent GPU resources | Coverage per level; L1/L2 agreement on emitted faces |
| R4 Composition | HUD/2D, transparency modes, fades/palette, sky, movies, text in recovered order | Side-by-side review; no invented layers |
| R5 Timing | Independent render loop, state interpolation, discontinuity handling | Identical state hashes at any render rate |
| R6 Widescreen | Boundary inventory, render-only widening, HUD anchoring; later reviewed gameplay proposals | Gameplay identical unless an approved adaptation applies |
| R7 Options | Filtering, MSAA, texture options | Off by default where it changes intent |

Classic fidelity work (all levels frame-exact) continues in parallel and remains
the reference for everything above.
