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
Training entries 42-46, 49, 50 and 52 are such entries (see lane inv2 below);
no observed owner selects them. Modern refuses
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
state. Section68 owns those anchor records. Sampling follows native 0CAB0
linear rows (see eng1d.md, lane band1); this artwork is not stretched into invented widescreen coverage. Level7's
NULL backdrop callback is intentional.

Profile-object modes2/3/5/6 and 31470 parent/child composition are a retained
dependency join, not a notification. Section70 lists, in 31330/31470
processing order, every owner whose 31540 pass ran (status2, not hidden), each
parent (transform only, first block) and each +120 child (parent 311A0 colour,
no 313E0 gates). Section72 copies each owner record (children need not be pool
members); section71 holds the exact +5C stream bytes 31990/31A20/31BC0 read.
Modern replays the 64-slot vertex scratch and the frame 70840 export cache:
18F80/32A30/32AA0 transforms, 31990 transform-and-move, 31A20 cache copies,
31A70/31BC0 integer morphs toward w_036 by +4C (the `mid+(hi<<16)` borrow is
kept; 31A70 with +4C zero is 18F80; g_70C44 restarts per 31540 and continues
across blocks with its one-DWORD skip). Exports are camera-space points of the
same scratch slots, never packet XY. The 31330 byte_020 export count before a
top-level owner verifies the replayed cache; on mismatch cache and scratch
become unknown. A face that reads an unknown slot is refused. The 32920 radial
mode1 input (flag 0x2000000) stays refused. Lane stat1 runs of levels 6/7
replayed every Hydra/Medusa face with no unknown slot and no byte_020
mismatch; `port/scene/coverage.py` reruns that check.

Lane slash1: the sword-slash trail (kind A007, spawned by 27D40 for the
player) and the level7 skeleton slashes (A02E, 23A50) are alternate-pool
kinds with bit 0x8000. Allocator 27B00 places them in [713B6,713BA), past
the active prefix that 03A50/05370 scan. 05370 still links such a slot into
the draw list as the +60 partner of a scanned owner with render flag
0x800000, and 03A50 draws it through 320D0/03BD0/03CD0 (mode0, flags
0x04000605: 311A0 semi bit 4, blend mode 1). The sprite notice was dropped
because the partner was not locatable. View version 7 adds `partner_limit`
(713BA); notices and projection points locate pool2 slots below it, and
section actors include exactly the referenced partner slots. Modern draws
them as ordinary notified sprites (packet CLUT/tpage, blended).
The original 31470 (31496 TEST AX,AX; JE 31539) returns after the parent
transform when the parent's w_034 is 0: no first-block handler and no child.
Section70 now emits no child pose under a frame0 parent; the level7 Medusa
children (eye-to-target beam faces) were drawn by modern only.

`port/scene/coverage.py` (probe builds, `HERCULES_SCENE_COVERAGE`) compares per
tick what classic drew with what the scene admitted and modern drew: packets
the host consumed, attributed to sprite notices, submissions, HUD and backdrop
items; owner-list objects whose 31540 pass ran, by mode, with refusal reasons;
sprite scopes and parts; modern quads and texture refusals per family; object
replay unknown faces and byte_020 resyncs. Terrain packets are attributed
exactly: only 2DF20 calls host slot100 (B6B0, the three NCLIP XYs) and
slot119 (GT4 XY); a surviving face then calls slot117 or slot119, so the next
117/119 packet after 100 is terrain (observer wrap, ENG1 only). The packet's
XY bounding box against 320x240 splits in/out of view. An epoch's first tick
runs two 2DA90 passes; only the last is counted. Object and grid packets
remain a lump. With `HERCULES_SCENE_TERRAIN_FACES`, both sides also emit every
terrain face's screen corners for per-face matching (lane terr1 tools).
Semi-transparent polygons (command bit1, e.g. 0x2E/0x3E) are counted per owner
against modern blended quads of the same family; unattributed sprite-class
packets are keyed by the sprite scope (mode/kind/flags/drop reason) whose
primitive span contains them. The counts measure only the runs given.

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

Lane terr1: mode0 terrain row selection. 2DA90 visits rows `transform[6]+n`
(side0, n from 0) and `transform[6]-n` (side1, n from 1), where 2F840 sets
`transform[6]=(camera_x-0x20)>>6`. It publishes 70E6C bounds as
`camera_x/64 -+ n` (truncating, 2DE9B..2DECF), with n its final loop index.
When `camera_x&63<32` the two centres differ by one row: the old section56
`bounds[0]<=row<=bounds[1]` filter dropped the leftmost visited row and added
one unvisited row on the right. Section56 now recovers the visited interval:
n is the last visited row, except when the side ran to its end (`n==end`,
`end=ends[side]+side`, ends 24 then the previous visited layer's `n+2`,
2DE94), and a range break (2DD36) only names a row outside the layer. A
`camera_x` inconsistent with transform[6] keeps the published bounds. The ENG1
view (version 8) adds `camera_x` (70CA0). Retained-row windows still publish
the native bounds. Matched against the observed 2DF20 packets this removes all
classic-only in-view terrain faces in the seven measured runs (P9 3866 ticks:
305 faces/6606 px to 0) and every per-tick terrain semi count difference (P9
1224 ticks to 0; the band1 lump). Remaining in-view differences are faces
whose projected thickness is about 2 px or less: classic NCLIP decides
sidedness on rounded integer XY, modern on continuous geometry. Column and row
projection stops (2E3B0/2E7A0 origin SX/SY tests) are screen bounds and are not
replayed; modern also draws mode0 columns past them up to authored stops, which
measured only outside the 4:3 view. See `work/terr1/README.md` in the lane.

Lane face1: native face selection. The 2DF20 sidedness test is
2E0F1..2E177 (GT4) and 2E27B..2E2F1 (FT4). It passes the 70F30+0x40 cache SXY of
v0/v1/v2 through host B6B0/B4B0/B4A0, skips MAC0<0 for winding 0 and MAC0>0
for winding 1, and draws MAC0==0. The cache SXY come from B920 (B740 MAC
narrowed to WORD, Z clamped to >=1, `(focal<<16)/Z`, `(h*MAC>>16)+offset`). All
host steps are FUNCTION_MATCH_RELOCATED; the ENG1 producers are original
instructions read from ENG1.DLL. Modern recomputes the SXY from section data
(`port/modern/eng1_terrain.hpp`). On the attacks tape (1342-1500 ticks each for
Training and P3/5/6/7/9/11), every classic terrain packet, in or out of view,
matched a modern face's integer corners exactly. Inside the view, modern now
draws exactly the classic set. Level 6's mode-4 object is the floor; see
port/modern/README.md for the ordering policy.

Lane inv2: catalog directory slots. An unresolved entry's placeholder shape
was never stored: `object_require` refuses every push while `object_bad` is
set, and it was still set. Each unresolved entry therefore shifted every later
catalog slot down by one, and modern (which reads `object_shapes[frame-1]`)
saw 81 shapes for Training's 89 entries. Owners selecting frames 82-89 had
no replayable geometry, and their 70840 exports were lost for the rest of the
pass. Training's destructible pillar (kind 4040, frames 85/86/87: intact and
cracked states) and its flying chunks (kind 4041, frames 88/89) are mode-0
owner-list objects, so modern did not draw them. Frames 42-81 resolved against
a later entry's `point_count` and `origin_packed`. Their blocks are keyed by id;
the mixed and walk-right tapes (1500 ticks) rendered pixel-identically. The
placeholder now clears `object_bad`. The catalog checks that slot i-1 holds
entry i, and modern requires `id==frame`. Only Training has unresolved
entries among the installed ENG1 maps (levels 3/5/6/7/9/11: 23/27/78/16/18/1
entries, all resolved). The eight Training entries have a first vertex-count
WORD of 0 or 0xFF00/0xFF01 (entries 42-45 and 49 are 4-12-byte headers that
overlap the next entry; all have cull radius 0xFF). The handlers decrement
that count before testing it, so these entries are not drawable shapes. `--input-log` replays
an interactive session for these checks (port/README.md).

Lane paths1: ENG1 draw-dispatch closure. 05370 sends listed slots with +0x54
bit 0x800 to the effect list 734F8. 027A0/02920 draw that list as POLY_FT3
(0x24-0x27). 02500 is ENG1's only caller of the host setPolyFT3 slot.
Extraction (notify_host.c): a slot114 projection into a listed owner's
two-buffer poly array (+0x58, 2*prims*32 bytes) records the vertex camera MAC
and SXY. The following slot120 (title_0c840, newly wrapped) records SZ.
Polys the host consumed are published as section SCENE_ENG1_EFFECT_TRIANGLES:
- dx1 = 2-(short)sz/0x800 and y1 = y0, checked against the retained packet;
- dx2 = x2-x0 (02920's width argument);
- the retained apex y2 (zero from 02500, or written by 02A80);
- OT index 0x4BF-d/4, with d = (short)sz&~3 clamped to 0..0x12F8;
- the sprite-notice LIFO order;
- the packet's own 02500/02A10 words: RGB, UV, CLUT, tpage and semi bit;
- the consumed clip.
Modern family `effect` lifts the two screen offsets about the camera point at
its depth, as for sprites. It draws one blended triangle with shade = red
(E680: raw texel, shade row, then ABR blend) in bucket/LIFO order.
The image upload (027A0 -> 0C890, rect x=0x7F, y=0x200+offset, w=1, the 0x180
bank, page 16) has producer class 32. The live 0x400-byte e->image must equal
the output of 02B30 (FUNCTION_MATCH) for the current rows (+0x34) and for the
pattern (+0x6C). The pattern must be static data in the engine module image.
Otherwise the bytes stay UNKNOWN and modern refuses the triangle.
Static effect kinds:
- level 5, kind 0035: rain, spawned at level init by 337B0.
- level 6, kind 002C: rain, spawned by 1ABF0 and shown by 1ED30.
- level 9, kind 0038: spawned by 3C130. Kind 002B's init 39F20 shows it.
Measured: password 5 with the walk-right tape and password 6 with the
hydra-sword tape draw classic == enhanced (0 refused). Level 9's 002B was
never observed, so its effect was not reached.
Every store to actor+0x23 in ENG1 .text writes 0 or 2-8. Mode 1 is never
written, so owner mode 1 (32920, radial) is unreachable. All 0x20000000
resource writers use mode 4 (304F0). Plain resource writers use modes 0, 5
and 8. The 03CD0 modes 1/2/3/4/7 and the other 4D6F8 node callbacks are
therefore unreachable in this binary. Tables and evidence:
`work/paths1/README.md` in the lane.

Lane e1res: coverage attribution. The `terrain:faces in view` row compared
classic packets, in view by their integer XY, with modern faces in view by
their continuous corners. Faces straddling a screen edge were counted on one
side only: a continuous edge at exactly x=320.0 has native SX 319 (classic
draws column 319), and a level 6 edge at continuous x=0.4 has SX -1. Every
face selection already matched; sweep3 found differences in 35 of 47 runs
and both replays because of this counting rule. Modern now marks
`TERRAIN_IN_VIEW` from the native corners, the classic packet test. The
remaining visible part of that edge is the raster convention in
port/modern/README.md. Slot118 (title_0c830, which only 31540 calls in ENG1)
also ends a pending slot100 terrain mark, as does slot108.
The unowned FT4 0x2E packets were 31540 object faces with the 311A0 semi bit
(the level 7 Medusa beams and their zero-area frames). Coverage now owns
`object` packets: the slot118 packet address, or the 31540 CLUT form
`0x7830+(lvl<<6)`, lvl 1..29, on an otherwise unattributed FT4. Only 2DF20
shares that form, and terrain is attributed first. Rows compare them with
modern `object` quads; classic keeps only NCLIP front faces. The last 0x2E
pairs, two per tick in the first ~31 ticks of levels 6, 7 and 11, were 33420
HUD fade passes of a zero-width panel item (x=208, w=0, CLUT rows 0x20/0x26,
pages 0x1A0/0x1C0). `hud_fade_quad` now admits zero extents; no pixel is
drawn by either side, and modern counts them as `hud_empty`.
