# rw1 missing-row registration and closure

Base: `e2a072c3ec45235284afef9da974b34b3bb42e56`
Recovery SHA-256: `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`

## Attempts

- Full 21-row package: `pkglib` preflight passed. `closure_before` stopped in the existing ENG1 behavioral build after 19 compiler calls with `ValueError: Member macro compilation changed complete instructions/data/references` from `scripts/member_storage.py`. The package rolled back with recovery SHA unchanged.
- ENG3-only package: preflight passed; `closure_before` stopped before compiler work because the existing ENG3 source selection contains `_eng3_07ee0` without a ledger row. That function is outside this 27-item assignment and was not added.
- The latest-main recheck at `e782ab49469a26ecc08f585852645dcca8c69adc` found none of the 21 candidate IDs or exact RVAs in `recovery.json`; its recovery hash remains `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`. The `_eng3_07ee0` selection/ledger mismatch is also present there.
- No registration compiler/peer checks or `closure_after` comparison ran. No unresolved-name delta is claimed.

## Observable-effect fixtures

Four existing ENG3 fixtures passed both compilers: `eng3.07d10` (36/36 combined cases), `eng3.08b20` (10/10), `eng3.1c010` (38/38), and `eng3.22070` (128/128). They ran with temporary RECONSTRUCTED diagnostic selectors and the existing helper `eng3.07b90`; `recovery.json` was restored byte-for-byte after each run. These receipts are finite behavioral evidence only, not a persisted registration or acceptance claim. The first attempt replayed three fixtures before the missing `eng3.07b90` selector was added; final four-fixture replay used 8 calls, and all replay attempts used 14 calls total.
The other 17 selected-source functions each received a fresh VC5 fixture-generation pass. Every generated fixture has unresolved data/callee/pointer/return contracts and is recorded in `fixture_obligations.json`; no dual replay is claimed for them. The `eng1.engine_dispatch` attempt added the `cdecl_variadic` capture hook for the config-selected debug provider. Both compilers built, but replay stopped before cases at the unresolved `_g_dispatch_entry_state_6fcec` binding; 66 other contracts remain. Fixture generation used 18 VC5 calls, the hook replay used 2 compiler calls, and package closure used 19 compiler calls (53 recorded calls across these activities).

## Protection and packaging limits

No source or canonical recovery bytes changed. Fresh protected-peer verification did not run because registration was never reached. Clone rehearsal was not run after the closure blocker.
The installed `pkglib` rejects `recovery.json` in `preimages` and its rebase helper excludes generated registration-ledger writes from `base_inputs`; the manifest pins the ledger through `base.recovery_sha256` and freezes all four existing config write targets in `base_inputs`.
