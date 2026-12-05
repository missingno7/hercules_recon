# px15 findings — cmp1-15 rendering/primitives

Base: `d97ae758f28c9936447c095f687ef442ee6cf058`; recovery SHA-256 `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`.

At packaging time the shared `main` branch had advanced to `1d48625b0fd31ebcb72585f317788c486dd4c9be`. I rechecked all 25 packet IDs against `main:recovery.json`; statuses and the recovery hash are unchanged. All ten owned source files also hash-identically to their `main` versions. The package therefore retains the evidence base `d97ae75` and is rehearsed with `--rebase` on the newer `main` checkout.

## Classification

- 12 `VERIFIED_BEHAVIOURAL`: `eng1.u1_02fa0`, `eng1.u1_02ff0`, `eng1.dispatch_local_2da90`, `eng1.dispatch_local_2f120`, `eng1.2ff50`, `ENG3:09da0`, `exe.host_070c0`, and host GPU `0a3f0`, `0a640`, `0a710`, `0a8f0`, `0ac60`.
- 12 `PROVISIONAL`: ENG1 unindexed mesh `2e3b0`, `2ed10`, `2f340`, `2f840`, `2fb70`; host `05350`, `05450`, `05760`, `5a50`, `06440`, `068c0`; and graphics primitive `06ff0`.
- 1 `UNSUPPORTED`: `exe.host_bitmap_copy_6530` because the VC5 `__ftol` versus modern inline x87 conversion boundary still has no dual-compiler comparison.
- No fresh strict matches or unresolved counterexamples. No source, configuration, or recovery rows changed.

Full row ledger: [`classes.json`](classes.json). Provisional/unsupported boundaries: [`fixture_gaps.md`](fixture_gaps.md).

## Fresh compiler diagnostics

Six fresh VC5 source-unit compiles produced normalized instruction/CFG reports. The reports show no strict equality for these rows, and fixture classes below therefore claim finite behavior only:

| Function | Diagnostic summary | First real difference |
| --- | --- | --- |
| `eng1.dispatch_local_2da90` | dominant identical; 6 opcode differences | `0x86` `or ebp, -1` vs candidate store at `0x89` |
| `eng1.dispatch_local_2f120` | dominant register-only; 19 opcode differences | native loads argument at `0x0b`; candidate argument load at `0x11` |
| `exe.host_05450` | dominant identical; 1 opcode difference | native stack load at `0x1bd`; candidate shifted load at `0x1c2` |
| `exe.host_070c0` | dominant identical; one unaligned NOP | native NOP at `0x7f` |
| host GPU `0a3f0`, `0a640`, `0a710`, `0a8f0`, `0ac60` | mixed; retained per-row classes and relocations in diagnostics | `0a710` is dominant register-only; other rows are dominant identical with listed opcode differences |
| tile `02fa0`, `02ff0` | `02fa0` dominant identical; `02ff0` alignment-heavy with real opcode/branch differences | see per-row disassembly in the diagnostic receipt |

Fresh diagnostics do not include the five unindexed ENG1 extents or `ENG3:09da0`; the latter is exercised by the unit runner, which accepts packet-backed unindexed metadata. The other five ENG1 extents have no indexed recovery identity, so their blocker is recorded without guessed ABI/data.

## Observable fixture receipts

Each dual receipt records ordered external calls, their arguments, call-boundary memory, and final memory/return comparison for its declared finite domain:

| Fixture | Result | Domain limit |
| --- | --- | --- |
| ENG1 tile `02fa0`/`02ff0` | 14/14, VC5 and modern MSVC | Explicit tile/frame cases only; no scene-wide claim. |
| ENG1 mesh `2ff50` | 10/10, VC5 and modern MSVC | Explicit command-table flag cases only. |
| ENG1 local dispatch `2da90` | 6/6, VC5 and modern MSVC | Empty-group traversal modes only. |
| ENG1 local dispatch `2f120` | 2/2, VC5 and modern MSVC | One count-two stream, sparse synthetic sine values, and recording helpers at original ENG1 RVAs. |
| ENG3 sprite cells `09da0` | 2/2, VC5 and modern MSVC | One high-bit skip descriptor; controlled globals are at original RVAs `0x3fa38` and `0x3fa3c`. |
| Host graphics `070c0` | 10/10, VC5 and modern MSVC | Finite early/reject branches; full 320x240 remap path exceeds the interpreter instruction budget. The fixture-only source override exports the original static shade byte to the modern compiler harness. |
| Host GPU `0a3f0` | 6/6, VC5 and modern MSVC | Finite callback return/input domain. |
| Host GPU `0a640` | 6/6, VC5 and modern MSVC | Wrapper/callback boundary only. |
| Host GPU `0a710` | 8/8, VC5 and modern MSVC | Low-half byte-loop, page-crossing and empty high-half range; fast-copy/high nonempty paths excluded. |
| Host GPU `0a8f0` | 6/6, VC5 and modern MSVC | Bounded slow byte-loop and page-crossing cases. |
| Host GPU `0ac60` | 2/2, VC5 and modern MSVC | Suppressed empty order list only; no renderer command/rasterization claim. |
| Host bitmap copy `6530` | 26/26, VC5 only | Current run is single-compiler and does not resolve the earlier modern x87/CRT mismatch. |

The unit-aware runner was needed for tile because the generic VC5 route could not bind the same-unit `_frame_cursor` contribution. ENG1 `2f120` showed substantial instruction/register allocation differences but no discrepancy in its finite fixture. No source change was warranted from these bounded results.

## Compiler calls and integrity

The retained fresh diagnostics and final fixture receipts contain 32 compiler invocations: 6 funcdiff calls, 24 calls in dual fixture receipts, and 2 VC5 calls in the bitmap-copy harness. Several failed exploratory runs wrote to the same receipt path before the final receipt replaced them; their overwritten call counts are not included. No `src/`, `config/`, or `recovery.json` changes are present in the worktree, so accepted function contributions remain source-identical to the base checkout.

## First blocker

The first unresolved family is the ENG1 mesh group: five packet extents have no `recovery.json` function rows, argument/return ABI, or independently mapped renderer boundaries. `dispatch_local_2f120` is fixture-qualified only for its small explicit vertex stream; it does not close the neighboring color, clip, traversal, or frame capacities. Further progress needs original-backed identities and helper contracts for those extents, followed by bounded fixtures.
