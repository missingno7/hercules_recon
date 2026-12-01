# Behavioral evidence

Behavioral evidence answers the semantics question in [project direction](project_direction.md): does
reconstructed source behave like the original? It is separate from matching. A behavioral result never changes a
`recovery.json` status and is never counted as strict, relocated, linked or consistency-tier credit.

Each result records its scope: the function, the original image and extent hashes, the compiled source and object
hashes, the inputs or symbolic domains covered, every stub or binding assumption, and what was compared. A finite
differential run proves only its cases. A symbolic proof proves only its declared domains and assumptions.

## Kinds

| Kind | Tool | Scope |
| --- | --- | --- |
| Finite original-x86 differential | `scripts/*_differential.py` | Listed cases; original function bytes run in an emulator against freshly compiled source with synthetic fixtures. No game process. |
| Generic original-x86 differential | `scripts/differential.py` | Fixture family or row ID: declared memory regions, stubbed callees with recorded order, RNG state; reports returns, complete declared-region diffs, call sequence and first divergence. |
| Bounded symbolic equivalence | `scripts/prove_equivalence.py` | Z3 counterexample query over declared argument domains and pointer placements; `UNSAT` means no observable difference within that scope. |

## Symbolic proofs, 2026-12-01

`evidence/behavior/symbolic_2026_12_01/` holds 24 proofs: 22 CODEGEN_SIMILAR rows and 2 RECONSTRUCTED rows,
covering 1,248 bytes of ledger extent. 14 depend on explicit global-binding assumptions, listed per receipt.
`proof_cases.json` defines the domains, `receipts/` holds one JSON receipt and one SMT-LIB query per function, and
`findings.md` gives the lane's calibration and self-tests. Replay:

    python scripts/prove_equivalence.py --cases evidence/behavior/symbolic_2026_12_01/proof_cases.json --output work/behavior/replay

Add `--ids <id> ...` for a subset. Outputs stay under the given `work/` directory.

## Differential receipts, 2026-12-01

`evidence/behavior/differential_2026_12_01/` holds lane v1's fixtures and receipts: 133/133 paired cases for ENG1
actor home-state, ENG3 step tolerance and the host pad shim with RNG controls (four RECONSTRUCTED rows, 832 B, plus
two matched controls). Negative controls show the harness detects changed returns, call order and transient writes
even when final memory agrees. `workflow.md` there describes fixture authoring.

## Progress metrics

`python scripts/progress.py` prints the practical-progress table (missing source, unresolved symbols, behavioral
receipts, link closure, runtime milestones from `config/milestones.json`). `scripts/depgraph.py` derives the
dependency families used to assign reconstruction work. Both are planning tools and grant no acceptance.
