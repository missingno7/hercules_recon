# pkex package findings

Package base: `35e54475c31a8cc4a5d887fe462860e23cc208ad`; recovery SHA-256 `a8f7744fa414a8c1a9da3c4fc9519c9212e8a8622b2a82114d392aab93b180ab`. Fixture replays were recorded at `33e1a430565bdcb61382df391cdc231a17dfa59d`; the intervening `35e5447` change contains the already-landed `pk05` evidence package and does not change `src/`, `config/`, `scripts/`, or `docs/` inputs. No production source, shared registry, or recovery ledger changes.

Classes: 0 STRICT, 11 VERIFIED_BEHAVIOURAL, 5 PROVISIONAL, 1 DISCREPANT, 0 UNSUPPORTED. The eleven dual-compiler passes cover the input sampler, configuration apply/registry open-failure path/timing dispatch, and seven masked host/input helpers. Each contract narrows the claim to its declared finite domain. Registry read-config is verified only on open failure; success-query provider identity remains unresolved.

`exe.host_input_collect` remains provisional because modern MSVC does not bind `_host_input_sample_7c50` as the same-unit helper contribution. `exe.host_input_mapping_build` remains provisional because the modern transcript lacks the original helper-boundary call.

`exe.host_frame_paint_9740` is discrepant: original native paint entry installs an inactive outer EH registration; the candidate frame does not. The 27-case receipt confirms the outer registration mismatch.

`EXE:10a20` and `EXE:10a30` have proposal-only first-party-scope exclusions in `source_scope_exclusion_proposal.json`. The proposal does not modify shared registries. `EXE:09410` remains provisional pending interface ownership.
