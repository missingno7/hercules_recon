# pk01 findings ? TITLE UI/menus

Base `5d041509acc313a01f6a1f822466cc0c227877fb`; packets `cmp1-01`, `cmp1-02`, `cmp1-03`.

- In scope: 10 functions. Classes: 10 VERIFIED_BEHAVIOURAL; 0 STRICT, PROVISIONAL, DISCREPANT, or UNSUPPORTED.
- The 9 new native/source interpreter fixtures cover 326 cases; all pass under current-hash VC5 objects and pinned modern MSVC. `title.decimal_digits` retains its 31,095-case dual-compiler fixture. No concrete observable discrepancy remains.
- The harness interprets original TITLE instructions under Unicorn and never launches TITLE.DLL. Every call leaving the selected contribution is hooked with seeded returns. Transcripts include ordered target RVAs, argument counts and canonical arguments, call-boundary writable-memory hashes, stack-local pointee values, and final memory. Entry points are void.
- The 0x164b0 `_rand` relocation is bound to original TITLE RVA `0x1d7b0`; seeded results cover 0, 1, 6, 7, and `0x7fffffff`. The 0x1c500 modern fixture uses `/Ob0` to preserve the original/VC5 external-call boundary for `title_1a3a0`; source logic is unchanged.
- Script handlers use seeded short prefixes; emitter fixtures cover counts 0, 1, 2, 3, 255, selected signed coordinates/scales, flags, cells and angles. State, capacity and engine-profile limits are recorded per class row.
- Fresh normalized VC5 instruction/CFG comparisons still show non-byte-identical contributions; these differences are diagnostic and do not contradict the behavioral fixture class. Source files, `recovery.json`, shared headers, config, and assets were unchanged.
- Focused compiler invocations: 30 total (the original 6 plus 24 modern fixture compiles); the four fresh VC5 source-unit objects were reused because their source hashes are unchanged. Rehearsal results are in `gates.json`.

First blocker: none in the declared finite domains. Remaining limits are the untested values outside those domains and the separately verified semantics of hooked callees.
