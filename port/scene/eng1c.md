# ENG1 typed sprite notices (sc1c)

The owner-approved exceptions to read-only extraction are the selected ENG1
03CD0 and304F0 producers. [eng1b.md](eng1b.md) continues to describe terrain,
composition, backdrop and the immutable completed-tick boundary. The canonical
tick still performs its complete classic work. No SDL/GPU dependency, scene
allocation, resource decoder or renderer policy is added to engine source.

## Optional source interface

`src/shared/scene_notify.h` defines two small typed borrowed records: one
sprite emitter scope and one group/child scope. Every argument is an existing
local or pointer, evaluated once. Source guards exclude the include and calls
entirely unless `HERCULES_SCENE_NOTIFICATIONS` is defined on a modern compiler.
Historical VC5 excludes them even if that define is accidentally present.
Explicit source guards matter: merely including an empty header changed VC5
scheduling in reconstructed functions32130/32300 in a controlled compile.
No filler declarations or compiler steering was introduced.

The port-owned DLL leaf `eng1_notify.c` forwards synchronously to a size-checked
sink. The source-built diagnostic accessor binds the host sink; the engine
does not know its implementation. Calls with no sink have no retained result.
Only a private enhanced projection archive enables notices. Ordinary ENG1
objects remain separate, including in a build containing both target families.
The release host links neither the sink nor scene/modern/diagnostic objects.
`HERCULES_BUILD_SCENE_NOTIFICATIONS=OFF` builds the extraction probe without
source calls, providing the classic equivalence control.

ENG1 uses `src/eng1/sprite_unit_03cd0.c` for03CD0, not the TITLE identity row's
`src/title/u02b70.c`. The source graph excludes the `.shared_` row as a provider;
instrumenting TITLE would add an unused second path. No TITLE source is changed.

03CD0 notices bracket each selected primary emitter after clipping/cache/palette
resolution, and separately bracket the optional30790 floor emitter. This catches
03BD0's temporary paired frame/cache before restoration. 304F0 notices retain
the parent, span window and evaluated flags/count; child notices occur after
the scratch child has frame/flags/cache and after its actual31DC0/31E30 projection.
The ordinal derives from the authored16-byte span address, including holes and
utility point spans. Both native calls03BD0 and03CD0 remain intact.

## Owned scene representation

Sections62/63 are `SCENE_ENG1_SPRITES` (348-byte SceneEng1Sprite) and
`SCENE_ENG1_SPRITE_PARTS` (76-byte SceneEng1SpritePart). Private accessor revision3
adds the original1024-entry signed Q15 sprite trig table. HSC2 remains version1;
existing ENG3 records and consumers retain their layouts.

Each draw owns its actual actor state, native depth/order, model origin/parts,
scale, rotation coefficients, effective colour/material/clip and transformed
camera anchor. Projected mode5/floor draws retain their actual installed matrix
and translation. A group child retains its parent actor index, authored span
ordinal/raw position, actual child projection basis/translation and evaluated
accumulation/flags. It uses the sampled parent generation; no persistent scratch
slot identity is fabricated. Raw group span meanings vary with flags and are
preserved without assigning a universal world-coordinate interpretation.

The sink decodes already-resident sprite part records immediately, before
temporary state can be restored or resources reused. It copies only colour,
CLUT and page scalars from the completed known FT4 writer span, never packet
XY or UV. This also distinguishes310E0's temporary two-pass material state.
The existing CPU state observation supplies effective clip for every part.
Incomplete, unbound, transform-inconsistent or clip-inconsistent draws are
omitted. Capacity violations fail the probe explicitly. Producer texture-byte
validity remains mandatory; no notice grants texture permission by itself.

Tick staging contains private addresses only for correlation. Extraction
rebinds sampled owners and copies all public arrays into an owning snapshot;
no engine pointer, borrowed record, stream or callback survives publication.
Modern renders the snapshot at an independent presentation rate. ENG1 pose
interpolation remains disabled; this is ownership support, not a lifecycle proof.
An empty section62 authoritatively suppresses endpoint reconstruction. Probes
without the notification export retain the earlier bounded read-only route.

## Native sprite semantics

Original PC semantics are identified in `work/sc1/c/semantics/handoff.md` and
`receipt.json`, including oracle hash and instruction ranges. Key producers:

- 03F60 depth-scales with signed IDIV of low32 scale*(focal>>1). Its unit-helper
  test is `(sx|sy)==256`. Mode1 calls04010 directly; mode6=04C10 uses direct
  actor scale and overrides native depth fromWORD3E.
- 04010/04330/04650/048B0 keep the signed origin outside rotation. Scaled
  origins and local endpoints use separate low32 products/SAR8; facing negates
  the scaled origin after SAR. Rotation uses doubled signed5A848 Q15 entries,
  low32 products/SAR16 and final WORD wrapping. The host4096 Q12 camera table
  is not substituted.04010's unit/unrotated UV endpoints and256-edge handling
  differ from the scaled/rotated emitters and are preserved.
- Original D549->CAB0 and E7BB->C8F0 rectangles use a half-open UV domain.
  The modern consumer calls `renderer_quad_direct_shape_eligible` on its
  source-derived native corners; eligible opaque quads and colour128 blended
  quads use floor sampling and exclude the far endpoint from texture permission.
  Snapshot UV words remain exact producer values. This avoids sampling adjacent
  cells at high output resolution without inventing border bytes or extending
  texture certificates. See `renderer_contract/polygon_dispatch.md` and its
  original-byte fixture receipts; other quads retain the existing sampler.
- The opaque, exact unit X-flipped rectangle takes generic D420, not CAB0.
  OriginalDC3E/DC47 initialize integer UV and DC8A fetches before DC8D..DC9A
  increments: its domain is `(Umin,Umax] x [Vmin,Vmax)`. The consumer tests
  the same axis/unit equations with negated native X, selecting ceil-U/floor-V
  and that permission domain. A source D420 fixture forces the generic route
  over exact8/16/32/64-pixel widths and checks U/V fetches, surfaces and guards;
  static original span/site hashes are in `work/sc1/c/fixture/generic_uv_static.json`.
  Other flipped slopes, rotated geometry and shaded generic paths keep the
  earlier sampler; no universal PC raster equivalence is claimed.
- Mode8=310E0 can temporarily alter shade scale, low blend flags and CLUT for
  two03F60 passes. Per-pass emitted material scalars retain those values before
  the caller's restored endpoint state could hide them.
- 03BD0's paired ordering and group3075B/30769 double draw are observed, not
  inferred from final frame fields. Notice emission order plus native part
  prepend defines ties; the existing2DF20 mask joins actor and terrain buckets.
- A world billboard lifts native model offsets around the actual camera MAC
  anchor, rather than a quantized packet point. Screen40000000 sprites use
  their authored screen anchor and the native depth/order in a private camera
  plane. No unproven HUD side anchoring is inferred for generic screen actors.

The source build includes the already-landed shfix729dc0e row+2 texture-page
correction for30790/30A20. It is a dependency, not a new sc1c behavioural fix.

## Proof scope and remaining frontier

Fresh pinned VC5 compiles compare complete code and ordered relocations against
pristine+shfix controls, including every accepted and masked row in the two
edited units and the hooked functions independently of ledger provider labels.
The same comparisons run with the enhanced macro defined under VC5. Source
hash changes ship through the repin package; no matching status is promoted.

The Training/password1 idle/mixed600-tick matrix compares actual compile-off
and compile-on modules. Source-only controlled fixtures exercise rare rotation,
paired, screen and group branches through unchanged producer bodies, the real
sink and real consumer. Their parent projection environment is controlled;
they do not prove natural campaign reachability or new original binary matches.
GPU sheets distinguish campaign frames from those fixtures.

Remaining omissions include curved terrain/profile objects, non-sprite utility
point markers in group spans, and effects without an established scene owner.
Source notifications do not recover unretained geometry or widen gameplay
activation. The existing texture-validity and widescreen frontiers remain.
Receipts, build inputs, finite checks and pictures: `work/sc1/c/`.
