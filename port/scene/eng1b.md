# ENG1 scene continuation (sc1b)

This extends [eng1.md](eng1.md), retaining the completed-tick, owning HSC2 v1
contract. It adds no matching acceptance. Only the probe links the accessor,
observer and modern renderer. Classic still performs its complete work and
remains the default. Modern consumes copied sections, never engine callbacks,
world packet coordinates, an animation interpreter or an asset reader.

## Native composition

The selected 2DF20 in `src/eng1/control_unit_2c030.c` links a terrain face to
`0x4ff - cell_depth - (material_word >> 24)`. The equivalent byte displacement
is `(material_word >> 22) & 0x3fc`. 2E3B0/BB00 produce the cell-origin scalar:
signed WORD inputs, Q12 cosine coefficients, scale8192, low32 arithmetic,
signed WORD camera Z, clamp to1, then quarter-Z. This scalar is distinct from
each surface's continuous camera Z. 03F60 and30A20/30790 use
`0x4bf - actor.WORD10`. The host consumes ascending buckets; prepend links
reverse emission within a bucket. 05370 traverses descending slots and prepends
alternate, middle, normal pools to the resource list; the resulting draw list
is normal, middle, alternate, each ascending slot.

Terrain keeps geometric GPU depth. A separate alpha-tested, backface-tested
terrain mask stores native bucket rank for the actor/terrain join. Actors test
that mask with equal buckets allowed: terrain was submitted after actors, so
the terrain prepend is consumed first on a tie. Actor ties reverse native
emission, including part order and observed projected submissions. This is an
explicit composition key, not a geometric depth bias. Blended terrain remains
omitted because its effective per-vertex colour is unavailable.

At password1 mixed300, Hero frame339 depth160 is bucket1055. Mesh137 layer1,
row18/column12 faces5/4 have offsets82/79, buckets1037/1040. Their physical
Z626..635 is closer than Hero's lifted Z640, yet native order draws Hero later.
`work/sc1/b/order_join.json` joins copied scene geometry at classic190,145.
The Training white objects are resource2 frames116/117, pool2 slots11/12,
also bucket1055. The upper one at classic259,40 is covered by the weapon HUD;
the lower one at259,73 is visible. The earlier omission of HUD exposed it.
The receipt also records the originally reported205,50/63 rays.

## Backdrop, clear and HUD

The accessor compares the current70D24 callback against the actual source
profile table bindings (row1=42320, row11=2FA0), including the copied binding
identity. It does not infer a callback from the current level number. 42320
calls2FF0 with cameraX>>2 and signed(cameraY-0x250)/3; 2FA0 supplies its own
scroll. Section57 (28B) records scroll, dimensions, kind, colour and CLUT;
58 copies the70D44 WORD grid after its signed width/height header.

2FF0 emits17 rows of16px tiles, canonical columns0..20 inclusive. Native
horizontal modulo/reset proves periodic columns. Adjacent words coalesce
when signed(start+runWidth)==signed(next). Kind0 uses full-size UVs, bit0
halves UV width and bit1 halves UV height. Word bits select page9C/9E lists;
bootstrap1F320's E1 records establish those pages even for inherited sprite
commands. The modern backdrop preserves canonical runs and adds separate
periodic runs at the widescreen sides. Unknown texture bytes still omit draws.

Section59 is `[clear_observed, palette_index]`. A port-generated CPU view
copies the actual clear index only when classic performs its clear. No
palette approximation is used; without a clear the modern canvas is retained.

The HUD observer correlates the known clut(0x160,0x20..0x25) producer, simple
64/66 rectangle fields and actual OT4BB membership with the CPU's effective
material/clip state. It does not forward world packets. Records in section34
retain actual host consumption order. Full320x240 clips expand with the private
canvas; authored partial clips remain explicit. HUD items anchor to their
native side. The nonrectangle33420 fade path is omitted, not reinterpreted.

## Projected sprites and floor silhouettes

Existing host slot114 identifies a real pooled owner only at its actor+0C
projection destination; group scratch alternate slot0 is excluded. Slot108
distinguishes the native5CE50 floor matrix from primary rotation. After the
canonical slot117 FT4 projection, the observer copies current actor frame,
cache, palette, actual GTE rotation/translation, native depth and colour. It
does not copy packet XY or UV. The exact fourth-corner slot114 destination is
recognized without losing the owner. Consecutive40B parts coalesce only with
identical owner/material scalar/transform and the declared frame part count.
The CPU observation supplies effective clip. Only complete, owner-bound,
clip-proven submissions are published (sections37/42). Unanchored live screen
or special mode5/floor paths disable this bounded observation for that tick.

Mode5 uses the submitted matrix, which already includes32810's scale and
camera convention; it is not reconstructed from final actor pose. 30790 uses
the actual floor rotation and translation, including signed actorWORD28*2.
No receiver search, plane projection or shadow bias is added. Primary mode5
and extra floor passes use native ordering and indexed blend/colour semantics.
Ordinary mode0 endpoint silhouettes are not fabricated. A separate mode5 FX
actor can itself be the player's ground silhouette.

Original PC ENG1.DLL SHA256
`01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757`
has `66 8b 93 82 28 07 10` at RVA30985 and
`66 8b 85 82 28 07 10` at30C49: both read the cache page at72882 (row+2).
The current reconstructed30790/30A20 instead use row+0 `live_mask`.
The modern resolver uses original row+2. Source-built classic is therefore
not a material oracle for these two paths until the canonical error is fixed.
No `src/` change is made here; the static evidence is recorded for sh1 in
`work/sc1/b/sprite_paths_evidence.md`. This explains a possible visual
difference, not the player's reported intermittent classic glitch.

## Retained widescreen frontier

Section56 retains the classic row interval. Section60 copies additional
nonempty cells only within retained row counts of visited layers; section61
records each layer's first/count/width/classic interval/cumulative height.
Both directions respect authored empty-cell bit31/bit0 stops. Modern16:9
privately tests these retained mesh points against its frustum. It changes no
70E6C bounds, projected actor status, activation, streaming or resource policy.
This follows E1-R01..R03 of
`evidence/renderer/widescreen_boundaries_2026_12_02.json`. The Training test
fills the former bottom-left wedge from retained geometry. A missing row,
unvisited layer, unsupported curved cell or unretained sprite remains absent;
periodic backdrop art does not authorize invented terrain beyond that frontier.

## First remaining blocker

Complete ordinary rotated/paired/screen and group submissions cannot be
recovered from current host calls: 04010/04330/04650/048B0 write directly,
03BD0 temporarily restores frame/cache, and304F0 reuses alternate slot0 with
no parent/child identity crossing the host seam. Screen03A50 bypasses the
owner projection hook. A typed, read-only producer notification at03CD0 /
03F00/03F1D and304F0's3075B/30769 calls is needed for complete provenance.
Editing those source producers is outside this lane. Mesh/profile objects,
cylindrical terrain, semi terrain/ordinary sprites, fades and effects remain
partial. Coverage flags describe extracted families, not full coverage of
all members. HSC2 stays v1; the private size-checked ENG1 accessor is revision2.

Finite proofs and actual GPU sheets are in `work/sc1/b/verification.json`
and `work/sc1/b/pictures/`. They prove only the tested routes/tapes/ticks.
