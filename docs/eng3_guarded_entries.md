# ENG3 guarded entries, lane e3g

Fifteen determinate entries now have selected source bodies: the original eight
at 0x78f0/0x7b90/0x7d10/0x8050/0x8120/0x8340/0x8610/0x8b20, then
0x9da0, 0x1c010, 0x22070 and 0x90e0/0x9420/0x9740/0x99b0. All are
VERIFIED_BEHAVIOURAL within reviewed instructions and finite fixture domains.
There are no STRICT claims or new acceptance rows. The new units use typed
views and explicit offsets without inferred payload capacities. Original checks,
clamps and clears remain; no additional ones are introduced.

The original eight use plain externs, typed views and E8/E16/E32/EP macros.
Their previous volatile declarations and the raw store-order rejection criterion
are withdrawn. All 104 original cases pass freshly under VC5 /O2 and modern
MSVC x86 /O2. The seven extensions add 471 cases: 68 for cell/quadrant/RLE,
19 for placement initialization/update, 64 for the camera, and 80 per sprite
emitter. Total: 575/575 per compiler. The comparison observes ordered original
external calls and arguments, complete declared memory at each external call
boundary, final memory, declared return values and ABI. Intra-function store
scheduling or merging between calls is allowed. Input stack rectangles are
compared by contents. Full-region SHA-256 snapshots keep receipts bounded.
Negative controls with restored final globals but a changed call-boundary state,
and with changed upload scratch bytes, both fail as intended.

The actual same-unit helper is composed when modern MSVC inlines 0x7b90 or the
0x20010 wrapper. Compiler-generated memset is checked against the installed,
hash-pinned i386 CRT byte-fill/destination-return contract; it is compiler
lowering rather than an invented game service. No compiler exception or
alternate implementation is used. Fresh funcdiff --frame diagnostics are
retained in the delivery. Large differences and its heuristic ?real logic?
family do not replace the instruction, call, arithmetic and memory review.
[The evidence](../evidence/e3g_guarded_entries.json) gives each classification,
source/fixture hashes, extent, finite results and reload review.

0x9da0 retains the native unchecked literal writes, repeat overflow exit, cell
search/reuse, quadrant masks, linking/rollback and flush order. A fixture writes
1025 literal bytes into synthetic adjacent storage, testing the original access
past the 1024-byte static scratch rather than adding a bound. 0x1c010 uses group,
header, template, placement and output strides of 8/16/10/8/20 bytes. The unsigned
WORD count populated from a signed byte remains unclamped; fixtures include
negative source counts and twelve groups. The captured type base, header/count
reloads after allocation, untouched first record and update flag are explicit.

0x22070 selects the existing body in proof-pinned track_unit_20010.cpp without
editing that file. Its native read-only WORD scan always terminates: the original
0xffff sentinel is at 0x39a38. Its unused result has no observable effect, so
modern optimization of the scan does not justify a guard. The sprite emitters
retain byte count wrap (zero means 256 iterations), signed dimensions, exact
UV edge arithmetic and widths, low32 coordinate packing, cell links and untouched
primitive padding. Rotated forms read the original sine table at 0x38688.

The MSVC source-only diagnostic, whole-archive link audit and password-route
probe link with zero unresolved names and no diagnostic overrides. Each new
guard release was followed by levels 2/8/10 with a 5,000-step TITLE budget,
password idle 2/8/10 and 600 requested training ticks:

| Released entry | Level 2 ticks / next | Level 8 ticks / next | Level 10 ticks / next |
| --- | --- | --- | --- |
| 0x9da0 | 0 / 0x1c010 | 0 / 0x1c010 | 0 / 0x1c010 |
| 0x1c010 | 0 / 0x22070 | 0 / 0x22070 | 0 / 0x22070 |
| 0x22070 | 0 / 0x90e0 | 0 / 0x90e0 | 0 / 0x9740 |
| 0x90e0 | 1 / 0x9740 | 0 / 0x9740 | 0 / 0x9740 |
| 0x9420 | 1 / 0x9740 | 0 / 0x9740 | 0 / 0x9740 |
| 0x9740 | 2 / 0x99b0 | 2 / 0x99b0 | 82 / 0x99b0 |
| 0x99b0 | 600 / none | 600 / none | 600 / none |

Final paired capture summaries repeat on all three levels and exit 0. This is a
finite source-probe smoke test; original-host execution and original-game A/B
comparison were not performed. The existing 0xdc20 guard is not reached by
these routes and is outside this delivery's recovered entries.

Level 10's texture FNV still varies. A private read-only source-probe observer
found one differing DWORD in upload 1729, at source +0x1c324 / arena +0x2a7d1c.
The `TORMENT\MAP_PSX.BIN` read starts at arena +0x19e9bc and returns all
0x10903c requested bytes, ending at +0x2a79f8. The 256x256 upload reads 0x4000
bytes past that loaded payload. The varying DWORD is 0x324 bytes into this
resource-uninitialized tail, immediately after stale free-pool descriptor
0x80005402, and contains an address inside the run's thread stack. It survives
the MAP read unchanged. This agrees with the allocator's retained owner-slot
metadata. The static arena/VRAM backing starts zeroed; reused resource tails
retain prior data. Upload 1728 and the following panel upload have identical
source bytes in the pair. The observer was removed and the port file restored
byte-for-byte. No memory was cleared to conceal this result. The private
delivery retains compact measurements and logs; extracted texture dumps are
discarded. This identifies the source-probe cause, without claiming an original
game runtime comparison or changing proof-pinned loader source.


The preceding byte-level diagnosis comes from the earlier private observer run;
its receipts are preserved with that provenance. Two fresh observer-free final
level-10 runs still first diverge at upload 1729 (768,256,256,256), with map FNVs
208c3948 and c489faf1. Both complete 600 ticks. Capture-summary repeatability
does not include the full texture-upload FNV transcript.

Nine additional names are address views in the existing verified section image:
0x40664, 0x3fa28, 0x35100, 0x40528, 0x4052c, 0x405f8, 0x405fc, 0x40600,
and 0x3fc78. Direct native operands establish these addresses. They add no
storage or production capacity. Accepted source files, ENG1 sources/config and
canonical recovery state remain unchanged.
