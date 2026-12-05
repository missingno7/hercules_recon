# ENG1 read-only scene boundary (sc1)

This describes the initial slice. The sc1b additions and current limitations are
in [eng1b.md](eng1b.md); in particular they supersede the composition, backdrop,
HUD and floor-pass omissions below.

ENG1 uses HSC2 v1 with engine=1. It has a separate, size-checked
`hercules_scene_eng1_v1` accessor in the **source-built diagnostic DLL**.
It copies existing data owners; it defines no replacement game storage and
calls no engine service. The release host links neither this TU nor the reader.
The optional source-module smoke host also supports extraction/modern rendering.
Its existing loader verifies the source marker and build directory before loading.

Capture runs on the simulation thread immediately after canonical dispatch,
beside ENG3's completed-tick seam. The canonical tick performs all classic work.
Every public blob owns its bytes and contains offsets instead of pointers.
Modern receives no packets, engine pointers, file reader or engine callback.
Archive/upload/allocation observation for texture certificates remains independent
of scene geometry. No diagnostic trace is a renderer input.

## Native data and timing

The accessor includes `src/eng1/resource_runtime_data.h` and reads the actual
`g_resource_rebind_state_70d5c` subobjects. It does not duplicate its interior
symbols. Rebuilt rows (70DCC/70E0C), cumulative heights (70E4C), cell lookup
(70D54) and 16-byte section records (70D58) come from canonical
20670/20830/208F0. Mesh count is the retained root WORD+0C. The directory uses
signed16 relative DWORD deltas and inclusive one-based IDs. Points are signed8
X, signed16 Y, signed8 Z. Faces start four bytes after the point array, with
four six-bit indices and a separate material/order word.

Sources: `src/shared/resource_rebind.c`, the selected 2DF20 in
`src/eng1/control_unit_2c030.c`, `renderer_contract/eng1_resource_closure.md`.
Do not substitute the unselected duplicate mesh/camera candidates for these
providers. Existing original-backed resource evidence supplies the layout;
this boundary adds no function matching or source identity claim.

Section55, `SCENE_ENG1_STATE` (19 signed32 values), contains effective
`g_render_transform_70c60[8]`, camera Z/base, center/H, mode, column width,
group count, hidden state and the native fog shift/limit. 2F840 sets the
effective transform **before** actor callbacks. Final follow-camera intent is
not substituted for it. Transform[5] retains its raw value without a meaning.
Z/base are the completed values consumed by the later terrain pass. Angles
use4096 units/turn; transform horizontal origins and section origins use Q12.
The copied trig table is a **cosine** table despite historical sine names.

Section56, `SCENE_ENG1_CELLS` (48 bytes), contains row/column/layer, cumulative
height, packed cell, section index/flags and the section's x/z/angles/reference/
row+variant fields. The reader keeps the engine-published row/layer interval;
unvisited layers (-127) are omitted. Modern's private column widening respects
the authored empty-cell stop bits. It does not change activation or gameplay.
Mapped readability and bounded counts are checked; they do not prove every
allocation's logical extent for arbitrary malformed game state.

## Current GPU interpretation

The shared mesh/face/material/sine asset sections retain decoded topology.
Straight cells factor the selected 2E3B0/2E600/2E6C0/2ED10 geometry and BB00
basis into continuous camera-space XYZ. Prep0's stored transformed cell origin
and prep1's local origin are two forms of the same single addition. Native
scale8192 supplies the factor2. Modern removes classic screen/depth rejection,
projection WORD narrowing and Z clamp; GPU perspective projection and depth
testing operate on those 3D points at4:3 or16:9. The renderer does not replay a
GTE service, mesh traversal or packet producer. The camera-space flag disables
ENG3's private camera interpolation policy for ENG1.

Ordinary mode0 actors retain the common actor prefix, actual completed-draw
screen/depth, shade/status and assembled live cache parts. ENG1 +38 is a
profile, **not an ENG3 layer**. 03F60's focal/2 and depth-scaled billboard is
lifted into camera3D; depth is the stored native quarter-Z. Active-prefix counts
(713A8/713A0/713B6) constrain sampling separately from allocation capacities.
Identity remains sampled; endpoint state cannot prove intra-tick slot reuse.
Port-owned generations advance on sampled occupation/kind/resource changes;
slots outside a shrunken active prefix become unoccupied. Engine load, root/pool
rebinding and backwards tick reset the epoch/history. These are observed seams,
not complete lifecycle or camera continuity proof.
Normalized UVs are not a claim of classic pixel equality.

Texture permission uses the same exhaustive exact-byte section54 partition as
ENG3. The ENG1 producer accessor exposes81 real resource records, the palette
owner7348C, staging owner72870, token keys and permanent seed. 1F0F0 clears the
whole staging allocation; subsequent RLE certificates require fully read input
and the existing checked stream preconditions. Allocation alone grants no
permission. Unknown bytes omit dependent draws; no live bypass exists.

## Explicit omissions and next evidence

- Cylindrical variants and selector1 need a separately verified geometric
  factoring. They are omitted, never treated as straight terrain.
- HUD/backdrop composition, mesh/profile objects, screen/rotated/paired/group/scratch
  sprite paths and the additional ground-plane sprite pass are not extracted.
  Coverage retains the unextracted overlay/sky and partial-effects flags.
- Semitransparent terrain/ordinary sprites need their effective producer colour
  (including per-vertex shading and 311A0). Those draws are omitted; opaque PC
  D420 does not sample that colour. No neutral shade is invented for E680.
- The ordinary endpoint list cannot prove every temporary render-time frame,
  child or cache state. It is not complete submission/lifecycle coverage.
- 30790 produces ENG1 shadows from the same sprite art with the 5CE50 floor
  matrix and draw-local translation plus actor WORD+28*2. Original30985 reads
  cell row+2. The initial sc1 claim of row+0 was incorrect: it copied a source
  reconstruction error, independently identified by static oracle bytes in
  sc1b. Final pooled +78 alone is not adequate pose provenance. The bounded
  sc1b observer now copies the actual submitted transform; see eng1b.md.
- Authored hidden/stop selection and the complete effect/composition order
  remain separate obligations; finite screenshots do not prove completeness.

Finite commands, input hashes, omissions and pictures are in
`work/sc1/findings.md` and `verification.json`. Classic remains the default and
the comparison reference. No `src/`, `config/`, ledger, evidence or pinned doc
is changed by this lane.
