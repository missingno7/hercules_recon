# px21 / cmp1-21 findings

Base worktree `c53c6670b0a1ae119eee884d86395b3fed4b1cd3`; current canonical `main` at rehearsal was `ae13220ed7d495efdae0488b4e9f256ed7493d6d`. The intervening landings did not change the recovery blob or owned ENG1 source/config inputs. The source recovery bytes in this worktree hash to `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`. The reviewed compiler unit is `src/eng1/actor_handlers_high.c` (`acb9f08d8e29e7afc0592405fc747b82c454246c725cd06e33c07cd29a45ab4`); no source changes were made.

## Classification

| Class | Count |
|---|---:|
| VERIFIED_BEHAVIOURAL | 7 |
| PROVISIONAL | 3 |
| UNSUPPORTED | 3 |
| STRICT / DISCREPANT | 0 |

No source or accepted instruction bytes changed. The `funcdiff.py` pass freshly compiled the shared ENG1 source unit once and fully decoded both native and compiled extents. None of the seven ledger-backed targets was a strict match: real instruction differences were 4 (`040b00`), 11 (`040c10`), 61 (`040e50`), 8 (`446d0`), 1 (`0461f0`), 5 (`046230`), and 11 (`046320`). The tool's largest instruction-class bucket was `identical` for each row, but operand/instruction differences remain. `040e50` also compiled to 384 bytes against 432 native bytes. The deterministic comparison records the residuals; finite fixture equality does not erase them or prove source identity.

## Dual-compiler fixtures

All fixtures compared ordered recording-hook calls and arguments, declared memory at call boundaries, final memory, and return values where present. Every fixture passed with fresh VC5 and pinned modern MSVC, under Unicorn only. Domains are finite as follows:

- `040b00`: 64 input combinations per compiler over actor flags and render flags, with sprite/mode fields varied; verifies attach-list call arguments and actor state.
- `040c10`: 20 cases per compiler across zero-state, rejected contact, and accepted contact paths with 4/5/6 spawn outcomes and signed/wrapping coordinate edges.
- `040e50`: 96 cases per compiler for states at or above 8 and selected `unknown_94`/render-flag values; records the signed-pair interpreter call. Lower states and table-driven behavior are outside this fixture.
- `446d0`: 264 cases per compiler from byte-valued palette inputs expanded into RGB triples; checks the 64-byte output prefix.
- `0461f0`: 72 cases per compiler across raw `frame_tick` values, sprite threshold neighbors, and setup state; records release calls and actor memory.
- `046230`: 6 initializer cases per compiler covering sprite, RNG response, z branches, and signed/wrapping pool coordinates.
- `046320`: 504 cases per compiler for states 2/3 with previous-value, timer, category, and coordinate edges. Animation-table and state-transition paths are deliberately excluded.

Aggregate counts are 1,026 cases for VC5 and 1,026 for modern MSVC; all 2,052 case executions passed. Fixture and receipt files are listed in package `order.txt`.

## Remaining packet rows

- `ENG1:083d8`: the reported 8-byte span is `CC` padding with no direct call references and no selected source. The private source-unit proposal recommends resolving the census identity before any production ownership or code assignment.
- `ENG1:418a0` and `ENG1:447c0`: retained the prior own1 `UNSUPPORTED` classification because the exact recovery-ID blocker is unchanged; Wave X says skip unchanged unsupported rows.
- `ENG1:41a50`: selected source exists but no recovery identity allows the shared fixture tools to select it; no finite observable-effect fixture was available without inventing an identity.
- `ENG1:43440`: config marks this source known-incomplete. The unresolved hit response, grid query, and grid data prevent an original-backed bounded contract; no source/trap changes were made.
- `ENG3:0a700`: retained the prior own3 `UNSUPPORTED` classification; its exact-ID blocker is unchanged.

## Verification accounting

Fresh function-evidence compiler calls: 29 total — one `funcdiff.py` call, eight fixture-generation calls, and twenty `differential.py` compiler invocations (ten VC5, ten modern MSVC). Fixture-generation probes marked `--no-compile` made zero compiler calls.

One `batch.py --dry-run --rebase --compiler-jobs 2` rehearsal used a scratch clone at current main `ae13220ed7d495efdae0488b4e9f256ed7493d6d`. The strict baseline passed (1,592 rows, 1,590 exact comparisons, 263 reported compiler calls); package strict checkpoint passed; masked peers verified 711 rows in 176 sources with zero failures; linked verification checked 43 rows with zero failures and 43 informational provenance drifts; consistency reported zero new defects and 23 repaid. The batch reached its five-minute cap during `working_pins` and was stopped, so the batch command has no complete success receipt. A separate `working_pins` check on all 21 copied package files passed (1,590 rows, 87,488 pins, 592 snapshots, no filter-byte changes). Both `core.autocrlf=true` and `false` checkout-index passes on the same scratch clone reported zero pin problems (same counts). The rehearsal event directory contains 2,060 compiler-event records; the strict baseline's own summary reports 263 calls. The scratch clone and rehearsal outputs remain listed in `cleanup.json` because recursive cleanup is prohibited.
