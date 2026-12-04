# cmp1-12 lane findings

Base: d7c74a8b12a975519ec977fea15dab08480d7864 (current main at rehearsal preparation). Recovery SHA-256: a8f7744fa414a8c1a9da3c4fc9519c9212e8a8622b2a82114d392aab93b180ab.
Packet census is from wave V, based on the older 5d04150 snapshot; all live ledger/source routing was checked against this worktree.

## Classification

- VERIFIED_BEHAVIOURAL: 4
- PROVISIONAL: 5
- UNSUPPORTED: 10
- STRICT: 0
- DISCREPANT: 0

No production source, config, shared header, or recovery row was changed. Existing partial-body guards remain in place.

## Verified fixtures

- eng1.083e0: 11 cases per compiler, 22 total; tests a fixture-only one-entry worklist prefix, actor kind/z/x boundaries, empty list, and pointer alias. No capacity or multi-item traversal claim.
- eng1.dispatch_local_156a0: 12 cases per compiler, 24 total; compares caller effects and ordered calls to 0x15780 then 0x12620. Callee bodies are intercepted; their behavior is excluded.
- eng3.eng3_204c0: 99 cases per compiler, 198 total; layer 0, force=1, count=0, starts -1/0/1. Confirms range and visit writes only; no lane/cell traversal or renderer claim.
- eng3.20c50: one case per compiler; count=1 with one stream DWORD, stop=side=winding=0, and recording hooks for GTE calls. The depth hook supplies fixed positive 128. No renderer output, external callee implementation, or broader pointer-bound claim.

All four final dual-compiler receipts pass. Earlier 20c50 runs failed because fixture hook metadata pointed at an invalid scratch address; the harness contract was corrected, and the final one-case replay passes under VC5 and modern MSVC.

## Diagnostics and blockers

Five VC5 funcdiff unit compiles covered all 12 live recovery rows. The normalized instruction/CFG diagnostic found dominant identical instructions in each row, but also classified real logic/reference/scheduling differences; this is not a strict match or semantic proof. Register maps were inconsistent for 0x15780, 0x32bd0, 0x20b60, 0x21200 and 0x21a10. The 0x12620 and 0x32bd0 funcdiffs follow stale recovery source recipes and are not evidence about the configured active providers.

The first blocker in packet order is eng1.native_code_target_00bc50: fixture generation reports 109 unresolved contracts across callees, globals, pointer graphs and extents. Remaining provisional/unsupported reasons are recorded per ID in classes.json and fixture_obligations.json.

Seven packet IDs have no current recovery row: 0x1f6f0, 0x1f750, 0x1f870, 0x26730, 0x1c010, 0x20190 and 0x22070. The generic fixture tools require exact recovery IDs, and recovery is integrator-owned. The source-owned 0x26730 guards for unsupported data extents and stack-dependent behavior remain unchanged.

Current provider conflicts:
- 0x12620: recovery points at pickup_lift_unit_12620.c, but config/eng1/sources.json omits it and selects simulation_dependency.c.
- 0x32bd0: recovery points at status_panel_32b10.c, but config selects cold_start_32bd0.c; its partial body still fails on coordinate rows outside the measured 192-row prefix.

The eng1_frame_differential.py and eng1_bounded_differential.py runners execute a test harness as a process, so they were not used; the packet requires native instructions to run only inside the bounded interpreter.

## Compiler calls

39 total: 5 funcdiff unit builds, 18 fixture-generator builds, and 16 dual-compiler differential builds across the recorded attempts. The final package rehearsal is reported separately.
