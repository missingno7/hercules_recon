# pk16 findings

Packet `cmp1-16` covers 46 rows; 8 are VERIFIED_BEHAVIOURAL, 2 UNSUPPORTED, and 36 PROVISIONAL. No row qualified STRICT or DISCREPANT.

Lane evidence was produced from `d7c74a8b12a975519ec977fea15dab08480d7864` / recovery SHA-256 `a8f7744fa414a8c1a9da3c4fc9519c9212e8a8622b2a82114d392aab93b180ab`. Main advanced to `6211f6b26a5288efe7a5c39ce88ade37bcb7e9b2` / `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`; all owned source files and all recovery-backed packet rows are byte/field-identical across those bases. Four ENG3 rows remain config-only and retain their existing dual fixture evidence.

## Dual-compiler results

- `eng1.eng1_color_grid_update_5a60`: 136/136 cases passed on VC5 and modern MSVC; fixture-only global prefixes and a recording hook at 0x5e00.
- `exe.host_041a0`: 60/60 target-only cases passed across both compilers; the combined control fixture also tests unrelated host 0x4260/0x4280 rows.
- `eng1.shared_05660`: 16/16 cases passed across both compilers.
- `eng1.shared_05780`: 20/20 cases passed across both compilers with rows 0..31, positive palette counts 1/2/255/256, 256-entry source rows and a 32-row output arena. The generated unrestricted integer-boundary fixture faulted outside this domain and was discarded.
- `ENG3:090e0`, `09420`, `09740`, `099b0`: existing per-entry 80-case dual-compiler fixtures pass; source SHA matches current source.
- `eng1.color_fade_step_5d50`: VC5 passes 85/85; modern MSVC cannot bind cross-contribution `_eng1_color_grid_update_5a60` in the dual runner.
- `exe.host_070c0`: VC5 passes 14/14 in the null-surface state domain; modern MSVC cannot model the writable `.data` section. Full screen remapping remains outside this fixture domain.

## Instruction diagnostics and blockers

Fresh VC5 function-diff diagnostics were run for six compiler units covering all 12 packet source-reconstruction bodies in this worktree. Only 0x1eb60 has equal decoded instructions after relocation operand normalization; its references are not accepted strict bytes. No production source changed.

First blocker in packet order: `eng1.03bd0` still needs exact global identity/extent for `_g_dispatch_frame_current_71ec4` and a reviewed call ABI/response for `_eng1_03cd0`. The remaining PROVISIONAL rows list their first missing global, pointer-capacity, callee, or ABI contract in `classes.json` and `fixture_obligations.json`.

Total investigation compiler calls: **82** (including failed/unsupported attempts and one COFF resolver error); rehearsal gate compiler calls will be appended after the final dry-run.
