# ENG1 owner extents: partial, base 244facf

No exact native allocation extent or new complete owner was recovered for any
assigned root. The smallest useful original-backed experiment was to ask whether
the complete HIGHLOW inventory in six local windows contains endpoint or
whole-owner evidence absent from own1. It does not. This negative result does
not assert that no stronger evidence can ever be found.

244facf is newer than be1d5d7, contrary to the appended Wave X note. The current
census has 79 direct clients; the older census has 100. Their union has 101,
including the newly listed 31540. classes.json includes each once, with current
membership recorded explicitly. Current recovery.json remains authoritative.

All instruction addresses below are ENG1 RVAs. These are physical views and
required accessed footprints, not accepted allocation/member declarations.

| Root | Evidence-backed view | Native evidence | Exact-end/grouping evidence missing |
| --- | --- | --- | --- |
| 72110 | +0 DWORD flag | 15302 write; 1679e test; 49 direct observations | Scalar versus longer object or aggregate; native contribution endpoints |
| 71370 | +0 DWORD callback-table pointer | 28190 row+1c load, 281a9 store; 1f08 load | Pointer cell allocation and separate pointee bounds; 28320/28380 immediates are exclusive command-table bounds |
| 72108 | +0 WORD mode | 15522 store; 12117 read; 69 observations | Enclosing allocation and extent; handler index domains do not establish it |
| 7139c | +0 DWORD callback-table pointer | 281cb row+2c load, 281fd store; fbf2 load | Cell extent/grouping and separately bounded callback table |
| 5cee0 | 81-record initialized/accessed view, stride 20, 1620 bytes through 5d534 | 35b3 base LEA; 35c0 +4 WORD; 35c4 +8 DWORD; 35d6 +0 pointer; 35f3 +12; 3450 +18 WORD; 391e/3923 state scan, 398b stride, 398f exclusive state-field bound 5d544; 3402 bound 81 | Original end at 5d534 versus unused trailing rows or adjacent allocations; original typed unit/contribution record |
| 6ef90 | +0 WORD counter; DWORD load with high bits discarded | 159a6/159af WORD test/increment, 159b6 DWORD load, 159bc mask ffff | Two-byte allocation versus four-byte allocation/over-read; do not infer a union |
| 73484 | +0 DWORD command cursor | 2c6d load, 2c9b updated store; 78 observations | Cursor allocation grouping; command backing and packet shapes are separate owners |
| 7201c | +0 DWORD mode/flag | 153e3 clear, 167a7 test; 30 observations | Native allocation end/grouping |
| 7216a | +0 WORD state value | 155af write, 1614e read; 7 observations | Native allocation end/grouping |
| 72014 | +0 DWORD flag | 15308 clear, 461f4 read; 18 observations | Native allocation end/grouping |
| 72194 | +0 WORD state value | 12000 write, 12311 read; 12 observations | Native allocation end/grouping |
| 6ef88 | +0 DWORD state/flag | 15371 write, 1585c and 1644a read, 374d1 write | Native allocation end/grouping |
| 70d04 | +0 signed WORD camera adjustment | 154ad/1ac78 writes; 2fe57 MOVSX WORD; 269b6/269c0 arithmetic | Native allocation end/grouping; neighbouring camera cells are not a proven aggregate |

For 5cee0 the measured record view is +0 pointer, +4 count WORD, +6 unknown
two-byte content, +8 file-length DWORD, +12 buffer/reference pointer, +16
residency WORD, +18 auxiliary WORD. Native 35a0 also compares a **DWORD** at
+16, so replacing that access with a WORD requires its own behavioural proof.
Unknown +6 is not assigned a semantic type by its zero bytes. Fresh compilation
checks all 81 initialized rows, 81 local path strings and the sixteen-byte link
map; this content proof does not establish an original allocation endpoint.

native_accesses.json contains 416 observations at the roots and adjacent
references, all decoded afresh from the immutable PE, plus every HIGHLOW field
targeting the six windows. There are zero uncovered code fixups. LEA and
immediate operands remain distinguished from memory reads. The audit uses the
indexed decode plus ledger-entry decodes because inline data disrupts the linear
index. It does not claim exhaustive computed-pointer, address-arithmetic or
interface-alias closure. own1's module/export/import audit remains relevant:
equal preferred bases across ENG1, ENG3 and TITLE do not identify shared storage.

Fresh storage_checks.json records five VC5 calls: four canonical data units
provide twelve exact-size COMMON definitions with independent native loader-zero
witnesses, and the resource unit reproduces its initialized payload. These
modern source units do not establish original defining-TU contribution order.
The layout-name rule requires ownership first. Reproducing chosen neighbours
therefore cannot resolve this blocker. proposal.md gives the counterexamples and
the additional independent evidence required before any rule expansion.

The accepted-binding inventory finds 112 active ENG1 reference records at these
roots, all legacy profiles. Their span/identity claims remain intact. None is an
independent native end certificate. file-data-owner-v1 itself supports only a
minimum extent claim; there is no supported exact variant to reuse. Broader
historical record candidates are retained separately, not called acceptance.

No complete-owner-member-v1 record, binding rename or repin was fabricated.
Those tools require an exact owner_size with independently established native
ownership. No production source, compiler context, configuration, binding
registry or recovery row changed, so no accepted contribution is affected.
protection.json checks the complete recovery file against its Git blob and all
fixture source/include hashes against current HEAD. Full consistency/regression
was not rerun under the worker contract; unchanged-input consistency is reported
without presenting an older whole-image receipt as fresh evidence.

The fifteen fixture attempts cover 23 candidate entries. Twenty-two functions
pass both VC5 and modern MSVC, with 1166/1166 original-versus-source comparisons.
Seven of those functions are still direct clients in the 244facf census; the
other fifteen revalidate older listed clients. Full declared final memory,
ordered modeled call arguments and boundary snapshots are compared. Domains
include all 256 signed selector bytes, command-allocation failures, actor root
reloads, WORD wrap, callback success/failure, hit-state paths, scene sorting,
sprite flips/counts, cursor reload, HUD transitions and a mesh packet. Scope is
finite and excludes unmodeled real callee behaviour and arbitrary aliases.

0c940 has six passing VC5 cases but remains PROVISIONAL: modern MSVC leaves the
private walk_x_blocked helper out of line and differential.py refuses that
unselected contribution. It is not labelled DISCREPANT. Other unqualified
functions have individual missing domains in classes.json. CODEGEN_SIMILAR rows
are explicitly UNSUPPORTED for this lane, awaiting GROUP_LINKED work. No new
strict, relocated or exact-owner acceptance is claimed.

The package has new evidence copies only, with map-shaped selected/expected
rows, frozen LF inputs and no existing write targets (base_inputs is empty).
The optional scratch clone failed with Git sh CreateFileMapping Win32 error 5;
no clone remained and batch --dry-run --rebase was skipped. The package preflight
receipt is retained under work/own4. The compact reports retain every case and
event; only JSON whitespace is removed to avoid oversized receipts.
