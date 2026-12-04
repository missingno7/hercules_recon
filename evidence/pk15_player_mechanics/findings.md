# cmp1-15 player mechanics findings

Evidence was generated against base `d7c74a8b12a975519ec977fea15dab08480d7864`; recovery SHA-256 `a8f7744fa414a8c1a9da3c4fc9519c9212e8a8622b2a82114d392aab93b180ab`; original ENG1.DLL SHA-256 `01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757`. No owned source or recovery edits were made.

## Classification

- 14 `VERIFIED_BEHAVIOURAL`: one finite observable-effect case per function, replayed under VC5 and modern MSVC (28/28 compiler-case runs passed).
- 23 `PROVISIONAL`: unresolved contracts prevent replay for 22 rows; the 0x12a10 fixture generator exceeded its 60-second bound without writing an artifact.
- 1 `UNSUPPORTED`: stale `ENG1:2df20` census identity has no current recovery/source match and points outside this lane's ownership.
- 0 `STRICT`; 0 `DISCREPANT`.

The dual receipts preserve ordered stub-call targets and arguments, call-boundary before/after region hashes, ABI/return results, and final memory deltas. Providers are limited to the exact original bytes or cells each selected case reads. Callee behavior and untested domains remain outside the claims.

All 29 current `CODEGEN_SIMILAR` rows retain source hashes equal to the accepted pins; no owned source bytes changed. Six protected rows also have dual fixtures: 0x12910, 0x129e0, 0x16c40, 0x188a0, 0x2c030 and 0x39ff0.

## Diagnostics and blockers

Fresh VC5 function diagnostics: [pickup group](funcdiff_pickup.json), [mode group](funcdiff_modes.json). Each compiles its compiler unit once. Per-row unresolved fixture-generation contracts are summarized in [provisional fixture diagnostics](diagnostics/provisional_fixturegen.json). The stale identity is documented in [ownership_2df20.json](ownership_2df20.json).

First source blocker in packet order: `eng1.dispatch_local_12790` has unresolved callee contracts for `_play_sound`, `_reset_frame_state` and `_resource_cancel`, unresolved `_g_actor_resources` / `_g_engine_interface` bindings, and an unsupported `resource_reset` return contract.

## Integrator follow-up

The package parser error came from `selected_rows` and `expected_rows` being lists; both are now objects/maps. `base_inputs`, `inputs`, and `preimages` are also objects/maps. Package base is repinned to current `main` `6211f6b26a5288efe7a5c39ce88ade37bcb7e9b2` with recovery SHA-256 `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`.

Package hash/byte audit passes for all 51 evidence copies. `pkglib.preflight` against that main head passed with zero rebase drift and no existing destination entries. The required `batch.py --dry-run --rebase` command and its gates were not run: all scratch clone attempts fail in Git for Windows `sh.exe` with `CreateFileMapping`, Win32 error 5. Details are in [rehearsal.json](rehearsal.json).

Compiler-call count: 77 total (76 calls recorded in artifacts, including the failed first 0x188a0 fixture run, plus the 0x12a10 timeout attempt); this follow-up added zero.
