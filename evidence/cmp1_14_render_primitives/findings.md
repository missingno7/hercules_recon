# px14 / cmp1-14 findings

Base: `e782ab49469a26ecc08f585852645dcca8c69adc`; recovery SHA-256 `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`. Current `main` advanced to `c53c667`; `render_unit_30010.cpp` and `recovery.json` have no changes between the lane base and current main.

## Result

16 functions are `VERIFIED_BEHAVIOURAL` on the finite domains listed in `classes.json`; `eng1.eng1_32130` is `UNSUPPORTED` because the bounded interpreter cannot continue after either helper path. No function is claimed strict. Observable comparisons use ordered external call transcripts and arguments, mapped memory at call boundaries, and final state where the harness can continue. Fixture-only providers and hooks do not establish production data ownership or capacity.

The ENG3 rows `eng3_231a0` and `eng3_23440` were previously unsupported in the `own3` fixture set. Those fixtures passed null object pointers and count zero; `23440` also lacked its TITLE `0c770` hook and sprite-cell binding. The new finite specs pass a valid one-tile input and reuse the exact sprite-cell binding at RVA `0x42560` from the sibling ENG3 fixture, plus recorded TITLE hooks.

## Source corrections and concrete counterexamples

In `src/eng1/render_unit_30010.cpp`, `eng1_30790` and `eng1_30a20` now read `TitleCell.live_mask` from the row base instead of `unknown_002` at +2. The original code reads the first word at the selected row (`0x30790`, and `0x30a20+0x229`, RVA `0x30c49`).

The pre-fix `eng1_30790` receipt shows native tpage `0x1357` versus candidate `0x5678`; the fixture gives these values to `live_mask` and `unknown_002` respectively. The corrected candidate passes the saved one-tile dual-compiler fixture.

For `eng1_30a20`, the pre-fix dual receipt shows native tpage `0x0000` versus candidate `0x5678` at primitive byte offset `0x16`. The corrected source passes both tile cases under VC5 and modern MSVC (4/4 comparisons). See the before/after receipts in evidence.

## Protected contributions

A fresh VC5 compile of the containing render unit after both edits reports zero differing instructions, identical instruction multisets and equal sizes for the accepted relocated peers `eng1.profile_extent_31ec0`, `eng1.dispatch_local_30010`, `eng1.30050`, `eng1.spawn_actor_with_owner`, `eng1.30380`, `eng1.30430`, `eng1.30d00`, `eng1.extent_producer_30e40`, `eng1.310e0`, `eng1.320d0`, `eng3.shared_23860`, `eng1.32a30`, and `eng1.32aa0`; the same checks hold for masked `CODEGEN_SIMILAR` peers `eng1.30290`, `eng1.304f0`, `eng1.313e0`, and `eng1.32920`. See `eng1_render_unit_30010_final_all.json` and its run receipt.

## First blocker

`eng1.eng1_32130`: helper result `0xffffffff` faults at native PC `0x322e8` on `[esi+0x1f]`; helper result zero faults at `0x3228c`. Both VC5 and modern runs stop before final state/effect comparison because the fixture interpreter lacks mapped post-helper state. No semantic mismatch is inferred from these faults.


## px14b proof-pin refresh

The package is rebased to `c53c6670b0a1ae119eee884d86395b3fed4b1cd3` (recovery SHA-256 `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`). Fresh VC5 `repin.py` verification preserved all 1,592 accepted rows and refreshed pins for every accepted row sourced from `src/eng1/render_unit_30010.cpp`. The canonical `c53c667` ledger has 13 `FUNCTION_MATCH_RELOCATED` rows and 4 `CODEGEN_SIMILAR` rows on this source; all 13 relocated rows were included by the source-wide repin.

The masked stage verified all four masked byte spans and symbol maps, then refreshed their source pins. The final stage plan retains each row's existing evidence string. The package preflight passes. In the two-job dry-run, strict-before, repin, restage, masked-peers, strict-checkpoint, linked verification, and consistency returned success; the run was stopped at `working_pins` after exceeding the five-minute single-command limit. The scratch checkout was restored and rechecked clean. See `repin_preservation.json` for row IDs, hashes, and gate details.
