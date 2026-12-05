# px10 / cmp1-10 findings

Base: worktree HEAD b33d879779167cd3be7ae2d9073345bffc8ddcb9; recovery SHA-256 08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90. No production source, config, shared header, or recovery row changed.

## Classifications

| Class | Count | IDs |
|---|---:|---|
| STRICT | 0 | ? |
| VERIFIED_BEHAVIOURAL | 1 | eng1.eng1_0ebd0 |
| PROVISIONAL | 4 | c940, e8d0, 1ae00, 32bd0 |
| DISCREPANT | 0 | ? |
| UNSUPPORTED | 6 | 03270, 03470, 034d0, 03a50, 26730, ENG3:1c010 |

## Evidence

Fresh VC5 `funcdiff.py` comparisons covered c940/e8d0/ebd0 in one source-unit compile and 1ae00 in one compile. The three ENG1 level-actor contributions have exact equal extents, but real instruction differences remain: c940 4, e8d0 5, ebd0 39. The 1ae00 contribution has 35 differences. Register-map consistency is false for e8d0, ebd0, and 1ae00. This diagnostic is not treated as a behavioral verdict. The 32bd0 diagnostic used the stale recovery provider `status_panel_32b10.c`; it is included only to document that provider mismatch, not as current-source proof.

`eng1.eng1_0ebd0` passes one declared case under both VC5 and modern MSVC (2/2 compiler cases, no divergence). Ordered calls match: `dbg_printf`, `title_0c350`, `title_0c450`, `resource_reclaim`, `title_0c450`. The first allocation and retry return null, the function returns -1, and both sides write `0x1234` to the file-size cell. MUSIC.MUS and the debug format use original PE bytes; modern literal symbols are bound to those same pinned byte regions. The context prefix is fixture-only synthetic input. This proves only the selected allocation-failure path, not successful loading or callback behavior.

Fixture attempts for c940, e8d0, and 1ae00 were generated and passed to the shared differential harness. They stop during build/mapping, before execution, on the unresolved bindings/callees recorded in `classes.json`. A 32bd0 replay used a work-only copy of active `cold_start_32bd0.c` because recovery still selects `status_panel_32b10.c`; it also stopped before execution. Partial guards at 03a50 and 32bd0 remain unchanged because the beyond-domain original evidence is missing.

The six UNSUPPORTED rows have no exact current recovery row, so exact-ID instruction and differential tools cannot model them. The 26730 and ENG3:1c010 blockers were already recorded by pk12 and remain unchanged.

## Package rehearsal

The evidence package hash/preimage audit and package-level bind, masked-peer, and strict-checkpoint steps passed. On scratch `main` e2a072c, strict baseline passed 1,592 rows (263 calls), masked verification passed 711 rows/176 sources (111 calls), linked verification passed 43 rows with 0 failures and 43 provenance drifts (9 calls), and consistency passed with 0 new/24 repaid (1,645 calls). The batch was stopped before the five-minute command cap while `working_pins` was running; it exited with interrupt code 3221225794, not a reported pin mismatch. `checkout_pins` under both autocrlf settings was not reached. The batch run record remains status `running` because the cap interrupted finalization.

Focused lane compiler calls: 28 (includes failed fixture attempts). Rehearsal compiler calls: 2,028. Combined observed calls: 2,056.
