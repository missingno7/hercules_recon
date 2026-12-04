# pk22 findings

Observed worktree base: `0e27bb150a4662ea59419d936c0e82860dce2a4f` (recovery SHA-256 `a8f7744fa414a8c1a9da3c4fc9519c9212e8a8622b2a82114d392aab93b180ab`).
Handoff main base: `bce48a084bbc1c9e14020a879c36e873e8cc94c0` (recovery SHA-256 `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`).
Current packet row identity drift: 0 rows; owned source drift: 0 files.
The main branch advanced during the lane. The original fixture receipts retain their worktree-base provenance; packet-row identity and owned-source byte comparisons were checked before this handoff.

## Classification

Rows: 55 total; VERIFIED_BEHAVIOURAL 7, PROVISIONAL 43, UNSUPPORTED 5, STRICT 0, DISCREPANT 0.
No production source, config, or recovery rows were changed. Protected CODEGEN_SIMILAR contributions were not modified.

## Deterministic unit diagnostics

- `src/eng3/handlers_16240.cpp`: 43 rows; funcdiff: 33 reference-only, 10 real-logic opcode differences; no behavioral mismatch inferred from these counts.
- `src/eng3/handlers_0e020.cpp`: 1 row; funcdiff scheduling family with 11 real instruction differences.
- `src/eng1/actor_effects_0ef10.c`: 1 row; funcdiff reference-only.
- `src/shared/registry_allocation.c`: 2 rows; funcdiff reference-only.
- `src/title/u0c1f0.c`: 3 rows; funcdiff reference-only.

The five source units were compiled serially once each with the recorded VC5 `/O2` recipes. Per-unit `funcdiff` JSON contains normalized instructions/CFG and its classification. The remaining call ordering, memory effects and boundary state require differential cases; diagnostics alone do not prove behavior.

## Dual-compiler fixtures

- `eng3.eng3_171a0`: 2/2; finite synthetic HUD/cursor initialization.
- `eng3.19100`: 80/80; fixture-generated actor-byte domain.
- `eng3.16af0`: 1286/1286; finite level-2 actor/water/sound transition, recorder-backed sound service.
- `eng3.eng3_16c40`: 12/12; six synthetic renderer-state/call-boundary cases per compiler.
- `eng3.eng3_1b100`: 14/14; finite type/fx domain and original-backed 80-byte scale table.
- `eng3.eng3_1b650`: 10/10; synthetic map header and two profile records.
- `eng3.1c5c0`: 8/8; synthetic zero/one/two-sample prefixes and smoothing states.
These finite tests exclude startup, runtime data ownership/capacity, and any unmodeled callee behavior stated in each contract.

## Remaining blockers

Compiled fixture generation was attempted for each remaining current row. The first unmodeled dependency per provisional current row is recorded in `contract_blockers.json`: unresolved data identity/extent, pointer graph/bound, or callee argument/response contract. Those rows remain PROVISIONAL; no discrepancy can be inferred from absent fixture coverage.
Five packet identities lack current recovery rows and therefore could not be fixture selectors: ENG1:083d8, ENG1:125f0, ENG1:20300, ENG1:4ad20, ENG3:0d27f. `ENG1:20300` has a config lead for `_engine_dispatch`, but its target/source/prototype identity is incomplete. Keep the existing guard at ENG1:4ad20 pending original-backed extent/code.

## Package/rehearsal status

Package: `work/cmp1_lane_22/package/package.json`; ordered copies: `work/cmp1_lane_22/package/order.txt`. The custom package/hash audit passed for 43 frozen inputs and destinations plus three original-module hashes; receipt: `work/cmp1_lane_22/package_audit.json`.

No scratch clone was created: D: reported zero free bytes after generated fixtures, and the workspace policy rejected removal of the two single large regenerable fixture outputs. `batch.py --dry-run --rebase` and its strict, masked-peer, linked, consistency, working-pin, and both `core.autocrlf` checkout-pin gates remain unrun; see cleanup.json.

Compiler accounting: 80 completed compiler calls (5 `funcdiff`, 59 recorded `fixture_gen`, 14 successful dual replay builds, 2 builds from the first failed 1b650 replay), plus two interrupted `fixture_gen` attempts whose compiler launches could not be confirmed.
