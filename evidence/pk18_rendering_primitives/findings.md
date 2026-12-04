# pk18 findings

- Base for rehearsal: `d7fdd2f80241abee6683709e061494f8416f8967`; current-main `recovery.json` SHA-256 `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`. All 41 packet rows retain their census status.
- 11 rows are `VERIFIED_BEHAVIOURAL` across nine finite fixture families: 31 scenarios, 62 VC5/modern comparisons. 30 rows remain `PROVISIONAL`; no row was judged `STRICT`, `DISCREPANT`, or `UNSUPPORTED`.
- Lane diagnostics and fixture work used 107 compiler calls before the batch package rehearsal; that gate's compiler calls are recorded separately.
- Fresh VC5 `funcdiff` ran one source unit at a time for all 34 ledger rows. Five ENG1 mesh entries still have no recovery row and no fixture; two unledgered ENG3 color entries were fixture-qualified from packet RVAs/extents.
- All 19 `CODEGEN_SIMILAR` packet contributions have identical fresh VC5 function-section bytes and ordered relocations between the lane base and current main. Packet source files hash identically at both revisions.
- No production source, `config/`, shared headers, `recovery.json`, or `assets/` files changed. Native code ran in Unicorn; no original host executable/module process ran.
- First blocker: `ENG1:2e3b0` has no recovery row. Its packet extent/source mapping exists, but an original-backed mesh visitor and renderer-call fixture domain is still missing.
