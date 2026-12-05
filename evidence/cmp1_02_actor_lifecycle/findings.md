# cmp1-02 actor lifecycle findings

Base tested: `be1d5d7e3eb7c6cfe215957982d47ae5f7122ac8`. Current `main` at package preparation is `e5ca974b11d481ac7e5364c8cc5cfa36a53cb251`; the only intervening commit changes the linked-match gate and leaves `recovery.json` and the lane-owned source inputs unchanged.

## Results

- 14 in-scope functions: 1 `VERIFIED_BEHAVIOURAL`, 13 `PROVISIONAL`; no source fixes or acceptance changes. Protected CODEGEN_SIMILAR rows were excluded per Wave X.
- `eng1.tick_scripted_actor` freshly normalizes to the same instruction sequence and passes six bounded cases under VC5 and modern MSVC (12/12 total). The fixture uses the exact nine-DWORD table prefix at ENG1 RVA `0x58d50`, startup phase states 0/2/4/6/8, and a recording `release_actor` hook at RVA `0x27e20`. It proves only that finite normal-startup prefix and call boundary.
- Fresh VC5 `funcdiff` covered the ten in-scope IDs present in `recovery.json`, across five source/profile groups. `eng1.eng1_29870` has an instruction permutation with equal size; `eng1.eng1_296e0`, `eng1.eng1_299d0`, and `eng1.eng1_2a010` have non-relocation instruction differences. Host `bulk_free` normalizes exactly; `host_free` and `compact_pool` differ. These code comparisons produced no concrete observable counterexample, so they remain provisional.
- Four packet leads (`ENG1:21aa0`, `ENG1:21d10`, `ENG1:270c0`, `ENG1:27720`) have no current recovery row or compiler recipe. The two continuation bodies have native boundary evidence, but `funcdiff.py` and `differential.py` cannot address them without integrator-owned identity/source rows.
- The current `worklist_live_reads_differential.py` attempt stopped while linking its shared helper fixture: `_g_configuration_dword_71370`, `_g_kind_info`, `_g_configuration_dword_7139c` were unresolved. It never reached candidate replay.
- The ENG1 control rows are still recorded against `src/eng1/control_unit_2c030.c`, while current config selects `actor_control_update_2cd30.c` and `actor_control_tail.c`. Existing `2cd30` proof is pinned to a prior source hash. Do not edit the recovery/config mappings from this lane.
- Pool evidence remains domain-limited: existing engine-switch fixtures cover 11 bounded cleanup cases; the compaction semantic artifacts referenced by the old experiment are absent, and no direct compaction transcript was built. Modern replay is missing for these pool rows and both control rows.

## First blocker

`ENG1:21aa0` is an unrecorded packet lead. The exact native target is `_tick_spawn_phase` at RVA `0x21aa0`; current source contains `eng1_21aa0`, but no current ledger row binds its prototype/source to the native extent. The next integrator action is to assign that identity/source mapping, then build the dual-compiler observable-effect fixture. `ENG1:21d10` has the same current-ledger gap.

## Compiler accounting

17 `cl.exe` attempts total: 16 recorded under `work/cmp1-02/compiler-events` and one incidental import-time failure from a `--help` request to `eng1_spatial_query_differential.py`. All five `funcdiff` groups and the tick fixture compiles succeeded; the helper fixture link failed after its prerequisite compiles. No compiler jobs overlapped.
