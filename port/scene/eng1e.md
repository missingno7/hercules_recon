# ENG1 wrapped levels and profile objects

Base `582732f`. Classic remains the default. Extraction and typed notices are
probe-only and perform no gameplay writes. Modern consumes owned immutable
snapshots; it never invokes an engine builder, animation interpreter or reader.

The selected shared ENG1 `03CD0` provider is `title_02dc0` in
`src/title/u02b70.c`. The former local donor's hooks did not cover that provider.
Four guarded calls now bracket its already-selected sprite/floor emitters with
already-evaluated values. The enhanced private ENG1 archive receives the single
typed `scene_notify.h` by forced include. Ordinary builds and historical VC5
receive no new include, declaration or code. Complete VC5 contributions,
masked diagnostics and stock re-pin receipts are in `work/sc1/e/vc5/`.

Modes1/2 use `2DA90`'s wrapped geometry row `(preRow & 63)+2`, rather than the
published unwrapped row bounds. Section69 records a physical retained-cell
index, pre-wrap row, logical geometry row/column and potential emission rank.
It preserves repeated rows and original logical-column aliases into adjacent
retained backing rows. Each backing read stays inside its retained owner.
Static selection respects empty stops and selector1's extra column increment.
It does not replay native projection stops; GPU visibility remains a private
frustum policy over retained data. It grants no geometry outside those owners.

Selector1 `2EF60/2F120` geometry is admitted only for variant1 at zero pitch,
with a unique authored cache basis, no sentinel/straight collision and no
nonempty normal-cylinder producer sharing that key. In that case the cached
column cancels from continuous Y. Original point input ignores winding, while
face winding still controls culling. Native terminal ordering depth preserves
low32 negation before arithmetic shift and WORD narrowing. Failed proofs omit
draws. Original-instruction and copied-data algebra receipts live in
`work/sc1/e/terrain/`.

For wrapped profiles, profile objects use topology70D28, biased shape table70D2C and UVs70D30;
70D38/3C are different animated-texture directories. The topology WORD is a
signed DWORD index (`31598`), not a byte offset. The catalog retains every
vertex/face block and cache-export byte. Section70 copies ordinary owner-list
73490 order, actor identity, actual camera translation at actor+78, native
depth and `311A0` colour. It admits pure modes0/4/7 after native status/depth
gates. Mode4 (`32A30`) doubles packed input and fixes vertex ordering Z toC00;
mode7 (`32AA0`) doubles input with actual Z. `32810`/BB00/BC30 coefficients,
`31D30` origin translation, `31540` nonnegative face area and OT base4BF remain
separate from continuous GPU projection. Unknown script visibility gates are
refused.

Lane stat1 extends the catalog and section70 to every profile. Every profile's
31540 reads the same 70D28/70D2C/70D30 owners; the Training statue, pedestal and
drums (kinds 3F/4039/4031, shapes 53/38/39, mode0) were absent only because of
the earlier wrapped-profile restriction. Directory entries are consumed only
when an owner's frame selects them (313E0/31470). An entry that cannot satisfy
31540's own structure (first block 0 or >64 points, unreadable bytes, extent)
is catalogued as an unresolved shape: point_count0, no blocks, no partial data.
Training entry42 is such an entry; no observed owner selects it. Modern refuses
an owner selecting an unresolved shape. The original 32810 (0x32810..0x328F0)
fixes the matrix inputs: angle WORDs `(rx<<2)+70CD0`, `pad/2+(ry<<2)` (signed
truncating), `rz<<2`; owner flag0x4000 calls 2C900 (slot28C, host B9E0) instead
of 2C920 (slot290, BB00); flag0x80 always installs the three zero-extended
scale WORDs<<5. The ENG3/TITLE 196F0 undefined all-unit temporary does not
apply to ENG1, so that refusal is removed. 70CD0 is the draw-time pitch that
2E3B0 installs as transform[3].

Level6's `1EFA0/1EFE0` backdrop is a narrowly identified 2D producer. An existing
host projection seam records actual returned XY and upstream camera/projection
scalars. Admission also requires the exact frame-owned page record, bounded
OT1 writer prefix, authored anchor/gate, shape, colour, UV, CLUT and material
state. Section68 owns those anchor records. Unit sampling wraps U per texel;
this artwork is not stretched into invented widescreen coverage. Level7's
NULL backdrop callback is intentional.

The first remaining scene frontier is profile-object modes1/2/3/5/6 and
parent/child cache composition (`31540`, `31990`, `31A20`, `31BC0`). Hydra uses
these paths. Endpoint shapes do not prove reused producer-time vertices or
their order; this slice omits them. A narrowly typed mesh/cache notification
or a fully proven retained dependency join is needed next. No cached screen
coordinates are treated as independently recovered 3D geometry.

All material reads still require producer-proven texture bytes. The archive
observer binds only the selected canonical `archive_read` body's CRT `fread`
edge, calls the real CRT once and certifies its actual returned byte count.
The provider audit follows the actual enhanced archive in the linker map and
retains its existing executable-byte, source-body, pin and ambiguity checks.

Natural pair evidence requires a gate0 later leg, distinct frames, matching
owner/state and both draws published. A flag alone is insufficient. The finite
eight-route, two-tape scan found no such pair; level9 candidates all had next0.
The frozen per-run hashes and publication joins are in
`work/sc1/e/semantics/scan_inputs/`. They precede the profile-reader extension;
their capture hashes, rather than a later build receipt, identify those runs.
Final level6/7 comparisons, sheets and limitations are listed in
`work/sc1/sc1e_findings.md`.
