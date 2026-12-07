# ENG1 campaign coverage extension (sc1d)

This increment leaves canonical source, accepted matches and notification sites
unchanged. The source-built smoke host still completes the classic tick before
publishing an owned scene. Classic remains the default. The release host and
normal engine archive have no extractor, notification or GPU dependency.

## Additional immutable data

HSC2 engine1 assets add section64, one signed mesh selector per mesh directory
entry. Tick section65 copies each resident cell's referenced section X/Z and
its authored corner DWORD; section66 copies the live512-DWORD colour owner
`g_mesh_colors_6f4e8`. These are values, never borrowed pointers. Colour is tick
state because native5A60 regenerates it. The private accessor version is4.

The modern terrain helper factors the ordinary cylinder producers2E7A0/2F340
into continuous camera geometry. Native quarter-Z composition is separately
computed with the original packed scratch/SVECTOR narrowing, clamp and shifts.
The matrix uses the referenced section's X/Z and authored row anchor. Its
per-layer cache key must have a unique basis across retained cells and cannot
collide with a straight key or reset sentinel. An uncertain key omits its draws.

For mode0 semitransparent terrain, native relative cell/face emission order is
encoded explicitly. Source prepend order consumes higher sequence first at an
equal OT bucket; terrain is emitted after actors. Effective PC shading uses the
first face vertex's red value. Flat and interpolated corner lookup retain native
bank, signed-product and truncation rules. Out-of-owner colour indices refuse
the draw. Opaque fog uses the native cell depth scalar.

Selector1 cylinders need producer-time local cache/column provenance not present
in the completed state. Modes1/2 can submit a wrapped row repeatedly and need
per-submission semitransparent ordering; one retained cell cannot encode that.
These paths remain omitted. No depth offset, replacement mesh or texture fill
is used to cover them. See the exact symbol/address frontiers in
`work/sc1/d/terrain/findings.md` and the measured route audit.

## Backdrop and HUD variants

Callback identity is compared with the actual profile binding, independently of
the requested password. E400 (profile3) uses signed X/4 and Y/4-48. 36C40
(profile5) uses arithmetic X>>2 and low-DWORD-wrapped `(Y-0x250)/5`. They call
the same2FF0 tile-grid producer as the existing variants.

3C600 (profile9) publishes section67, `SceneOverlayItem[]` decoded from the
already sampled camera X, colour73488 and CLUT73480. The three3C980 bands have
native divisors3/6/12, 512-pixel scroll periods, exact page/UV boundaries and
LIFO composition. This increment retains the producer's actual strip rectangles
in16:9, including any authored overdraw to the right of320. It adds no new
left-side strip. The producer's `u<255` threshold is preserved.

Lane band1: these code64 strips and the 1EFA0 items rasterize in HERCULES.EXE
0CAB0, which copies each row's width bytes linearly from
page+((V<<8)&0xFFFF)+U (0CBB3..0CBF4; row step 0CC13..0CC1D) and skips texel 0.
At u==0xFF a band is one 257-wide strip: texel 255 of row V, then texels 0..255
of row V+1 (from row 255, the next page). It does not wrap inside the row. Modern
used to interpolate the byte-wrapped corner UVs 255..255, which drew one texel
column as horizontal streaks. Modern pad 6 now keeps the unwrapped half-open
U/V from the rectangle origin. The shader and the certificate use that same
linear address.

Native1FC90 uploads a fixed128KiB from the decoded root even when the archive
member/allocation ends earlier. The certificate now intersects the upload with
its observed allocation lifetime and actual archive-read ranges. It retains a
proven prefix and leaves the remaining tail UNKNOWN. FOREST and VORTEX archive
prefixes were independently compared byte-for-byte with the resulting VRAM;
all measured backdrop UVs lie inside those proven prefixes. No texture byte is
generated, inferred from appearance or authorized by a whole-page summary.

33420's two-pass HUD fade is observed through the existing known HUD writer
boundary. Its two40-byte rectangular records are admitted together only after
the specific CLUT sequence, code2E, pages1A0/1C0, matching XY/UV and positive
axis-aligned extents validate. Each still requires actual OT membership and
effective host material/clip observation. An isolated CLUT26 call cannot start
the path and the final call never arms a third record. This adds no world
packet geometry dependency. Original instructions/data and source hashes are in
`work/sc1/d/backdrop/static-receipt.json`.

## Finite coverage controls

`HERCULES_SCENE_CENSUS=PATH` appends one probe JSON record per completed ENG1
tick while extraction is active. It counts notices, unsupported scopes, admitted
parts, actual paired-gate state and group child scopes. There is no generic event
framework and no scene pointer lifetime change. Notices occur after native
visibility/cache/palette gates; an absent notice does not prove no earlier call.
A natural pair requires two admitted primary contexts with the same owner and
different frames, including a gate0 later call. A group requires a published
child draw. Merely carrying a flag is insufficient evidence.

The lane runner captures every classic state/frame hash and selected immutable
snapshots; `--eng1-checkpoint all` avoids exceeding Windows command-line limits.
`HERCULES_L2_SEQUENCE` labels dump filenames and selects dump checkpoints by
completed-snapshot ordinal; source tick/epoch inside each blob remain intact.
The census records both native tick and sequence. This is necessary for routes
that restart their native tick after death during a longer input tape.
`--modern-capture-ticks` selects completed GPU frames without changing engine
work. Full commands, measured results, natural coverage and visual limitations
belong to `work/sc1/sc1d_findings.md` and `work/sc1/d/verification.json`.
Widescreen continues to use only retained rows/cells and evidenced repeating
artwork; missing retained geometry remains a visible frontier.
