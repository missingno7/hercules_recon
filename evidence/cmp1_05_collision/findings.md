# cmp1-05 collision lane

Base: `1d48625b0fd31ebcb72585f317788c486dd4c9be`; `recovery.json` SHA-256 `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`.

## Result

- The packet has 15 in-scope functions in `src/eng1/effect_handlers.c`; its 27 protected peers were not changed or classified.
- All 15 rows are `VERIFIED_BEHAVIOURAL` over the finite domains recorded in `classes.json`.
- Fourteen fixture inputs cover 36 cases per compiler (72 VC5/modern-MSVC comparisons). Every paired run passed with no observable divergence.
- No production source, `recovery.json`, configuration, or asset changed. This is evidence-only; no matching status is advanced.
- Fresh `funcdiff.py` diagnostic: one VC5 compiler call, one source/flag group, 15 rows. It reports 11 real-logic, 3 extent, and 1 scheduling family rows. These classifications are diagnostic; they are not acceptance evidence. The differentials check ordered calls/arguments, call-boundary/final memory, ABI and return within their fixtures.

## Codegen comparison

The normalized instruction/CFG diagnostic fully decoded all 15 contributions. None is strict instruction-equal. Register-map consistency and stack-slot-map counts below are compiler-layout evidence only; real opcode differences remain unclassified outside each fixture's domain.

| RVA | Family | Real instruction differences | Register map consistent | Stack-slot mappings | Size equal | Moved pairs |
|---|---|---:|:---:|---:|:---:|---:|
| `0x1b370` | extent | 40 | no | 0 | no | 1 |
| `0x1b7f0` | real logic | 25 | no | 0 | yes | 2 |
| `0x1bce0` | extent | 65 | no | 5 | no | 31 |
| `0x1bf40` | real logic | 66 | no | 8 | yes | 40 |
| `0x1c720` | real logic | 149 | no | 13 | yes | 40 |
| `0x1d170` | scheduling | 7 | no | 0 | yes | 8 |
| `0x1d780` | extent | 27 | yes | 0 | no | 1 |
| `0x1dd50` | real logic | 49 | no | 0 | yes | 13 |
| `0x1e020` | real logic | 5 | yes | 0 | yes | 0 |
| `0x1e140` | real logic | 15 | no | 0 | yes | 15 |
| `0x1e3f0` | real logic | 31 | yes | 0 | yes | 0 |
| `0x1e600` | real logic | 40 | no | 0 | yes | 2 |
| `0x1e8b0` | real logic | 2 | yes | 0 | yes | 0 |
| `0x1e9d0` | real logic | 9 | yes | 0 | yes | 2 |
| `0x1ea90` | real logic | 16 | yes | 0 | yes | 0 |

The `001d170` contribution is the only one flagged as reordered. The 72 finite fixture comparisons found no call, argument, ABI, return, or observed-memory counterexample; that does not classify the remaining real instruction differences as benign.

## Fixture coverage

| Fixture | Function(s) | Cases per compiler | Measured domain |
|---|---|---:|---|
| `fixture_1b370.json` | `001b370` | 3 | Invalid status and Aux3Index immediately below/above the valid range; no collision service is entered. |
| `fixture_1b7f0.json` | `01b7f0` | 2 | Fall values 2/3; animation-interpreter hook returns zero. |
| `fixture_animation_finite.json` | `001bce0`, `001bf40` | 2 | Empty child list at frame/subframe 34; two Aindex decrement cases. |
| `fixture_1c720.json` | `001c720` | 2 | Empty child list, no effect, two placement offsets. |
| `fixture_1d170.json` | `001d170` | 2 | No schedule/no spawn; timer post-decrement from 1 and 0. |
| `fixture_1d780.json` | `001d780` | 2 | Aux3Index 1/2; nonnull effect at index 2. |
| `fixture_1dd50.json` | `001dd50` | 3 | No-event tail, selected Aspeed and Ptable signs. |
| `fixture_1e020.json` | `01e020` | 3 | Aindex/frame threshold and release boundary. |
| `fixture_1e140.json` | `001e140` | 3 | Idle camera-shake parity and landing-flag override. |
| `fixture_1e3f0.json` | `01e3f0` | 3 | Below-threshold move and two random/sound threshold branches. |
| `fixture_1e600.json` | `01e600` | 2 | No-hit movement with collision-query boundary. |
| `fixture_1e8b0.json` | `01e8b0` | 3 | Countdown parity, frame 0x3e and landing threshold. |
| `fixture_1e9d0.json` | `01e9d0` | 3 | Ordinary step, Scale decrement, Y threshold crossing. |
| `fixture_1ea90.json` | `01ea90` | 3 | ScaleY bypass, below-target step and count 1 to 2 landing. |

Recorder hooks model only service boundaries. The full behavior of extent/collision, animation, actor allocation/release, event, palette, sound, and effect services remains outside the stated cases. The exact per-function exclusions are in `classes.json`.

The `001b370` fixture maps the 64 recovery contributions in its source unit to resolve cross-contribution references; only the 3 `001b370` cases are selected for execution. Those mappings do not classify or change the other unit rows.

## Compiler calls and blocker

- Total compiler calls: **79** — 1 fresh `funcdiff.py` build, 42 calls for the other 13 fixture groups including failed setup retries, and 36 attempts for the `001b370` fixture before and including its passing paired run. The itemized count is in `compiler_calls.json`.
- First blocker: `001b370` has only early-return coverage. Its interior-index collision path needs separately bounded original-backed actor extents, container geometry and service results before its broader behavior can be qualified.

## Rehearsal

The package/hash audit passed for 51 inputs and 51 evidence destinations. Rehearsal did not run: all three attempts to clone current `main` failed before creating the scratch directory with `sh.exe ... CreateFileMapping ... Win32 error 5`. No `batch.py` gates ran. The worktree base is `1d48625`; current `main` is `c53c6670b0a1ae119eee884d86395b3fed4b1cd3`. The source unit and the 15 recovery rows are byte/row-identical between them.
