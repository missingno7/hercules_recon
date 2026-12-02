# Optional live modern backend

Current limitation: section54 marks every texture region UNKNOWN. Modern
therefore refuses the live ENG3 scene and presents its completed classic image.
Native scene rendering is implemented and has pre-validity diagnostic captures;
those captures do not establish initialized-material acceptance. Producer-side
INITIALISED records are required to enable that path in the current build.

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

From the repository root, launch the retained native probe:

```powershell
New-Item -ItemType Directory -Force work/campaign_r/rL2/live/play-profile | Out-Null
work/campaign_r/rL2/live/bin-msvc/hercules_eng1_probe.exe --windowed --assets assets/pc/HERCULES --profile work/campaign_r/rL2/live/play-profile --renderer modern
```

Navigate the normal TITLE menu/password UI and play with the existing configured
keyboard controls. Alt+Enter toggles desktop fullscreen. The window is resizable;
the GPU target follows actual swapchain pixels. Add `--modern-aspect 16:9` for
private horizontal widening, or `--modern-size 1920x1080` to choose initial client
size. Default modern framing is 4:3 with black bars. TITLE and ENG1 currently use
their completed indexed classic image through a GPU palette pass, always at 4:3;
they do not overlay or supply geometry to an ENG3 modern scene.

The host scheduler remains the original 33-ms accumulator/catch-up scheduler.
One owned scene copy is retained per completed tick. Display frames use the
SDL swapchain's VSYNC cadence independently of the scheduler. Camera sampling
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
column/frustum traversal. Object blocks/faces and resolved packed morph points
come from the scene catalog/tick. Opaque geometry uses GPU projection,
perspective-correct UVs, native sidedness and a D32 depth buffer. Sprite assemblies
use premove poses, signed origins, live cache/CLUT, shade and the separate sprite
focal from 9030. Native mode-5/231A0 matrices already include scale; modern factors
them back to world coordinates once, then projects them on the GPU. It preserves
the source planar texture mask, clip and indexed blend, with depth read and no
depth write. Shadow receiver bias is a small presentation correction, not a
simulation pose write. Sources: `src/title/u02b70.c`, `src/eng3/render_unit_22f00.cpp`,
`src/eng3/matrix_initializers_394b8.c`; ordering rules O13–O20/O22.

The colour target remains an integer palette index at native resolution. Source
index zero discards before depth writes; CLUT/shade lookup then precedes the
selected destination-indexed blend. Each blended draw samples a completed copy
of its destination. The final host shade remaps the composed indices before
palette expansion. This preserves shade-to-zero and all four blend modes;
`live/indexed_fixture.py` verifies six nonlinear table/zero-gate cases on the GPU.
There is no RGB alpha approximation for the game's semitransparency or fade.

Before uploading scene textures, modern validates each referenced page/engine
CLUT record: INITIALISED state, matching epoch, complete nonempty spans/coverage
and no unknown byte. WRITE_COVERED and assignment flags do not grant sampling.
Only referenced valid pages are uploaded. Missing, stale or unknown records
refuse the whole scene; a bounded material/CLUT diagnostic explains the first
failure, and the complete classic image is presented at 4:3 instead. There is
no override that renders rejected raw VRAM. Fallback captures use the explicit
`fallback_tick...png` prefix. See `port/scene/scene.md` section54.

Backdrop/HUD records are explicit 2D composition. The backdrop precedes the
world without depth; the Gauntlet's evidenced repeating strip can extend into
16:9 when its conditional band is inactive. Other backdrop episodes retain
their authored coverage and clips. HUD coordinates use a 320x240 virtual canvas;
left/right groups anchor to the corresponding content edges in 16:9. The source
panel's intra-group order and alternate texture bank are retained.

Finite regression/captures and remaining limitations are recorded in
`work/campaign_r/rL2/live/handoff.md`. `--modern-capture DIR` saves actually
rendered ticks 100/300/600 as PNGs; headless finite probes render every snapshot.
`--modern-input-smoke` is diagnostic only: RIGHT at ticks120–180, and in a window
resize/fullscreen/restore at ticks200/240/280. Scripted fixtures consume synthetic
keys; use the normal launch above for live keyboard play.
