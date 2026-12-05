# px09: level progression

Base source tree: `ae13220ed7d495efdae0488b4e9f256ed7493d6d` (recovery SHA-256 `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`). Current main at packaging time: `62cbbe89d7187a9d486411e78f08fa88c223c9a7`; the nine proposed identities below remain absent there. Worktree source/recovery state was clean. No production source, config, or recovery changes were made.

## Classification

| Class | Count | IDs |
|---|---:|---|
| STRICT | 0 | ? |
| VERIFIED_BEHAVIOURAL | 4 | `eng1.u1_02500`, `eng3.eng3_20b60`, `eng3.eng3_21200`, `eng3.eng3_21a10` |
| PROVISIONAL | 1 | `eng1.native_code_target_0015780` |
| DISCREPANT | 1 | `ENG1:027a0` |
| UNSUPPORTED | 9 | `eng1.12040`, `ENG1:1f220`, `ENG1:1f320`, `ENG1:1f6f0`, `ENG1:1f750`, `ENG1:1f870`, `ENG1:20ea0`, `ENG3:20190`, `ENG3:22070` |

## Dual compiler fixtures

- `eng1.u1_02500`: VC5 and modern MSVC each pass 1/1 case. The finite path has a zero-primitive descriptor and allocator failure (allocator target RVA `0x2c3c0`, returns zero); call arguments, return, and declared final memory are compared. The success path is not covered.
- `eng3.eng3_20b60`: both compilers pass 1/1. One typed straight cell and specified synthetic sine samples; four wrapper calls recorded at ENG3 RVAs `0x1ff40`, `0x1ff60`, `0x1fd20`, `0x1fd30`.
- `eng3.eng3_21200`: both pass 1/1. Layer zero with a two-cell synthetic layer, declared engine-interface/height/scale providers, and the same four recorded wrappers.
- `eng3.eng3_21a10`: both pass 1/1. Count one, 8-byte stream prefix (native/source reads the second DWORD), shade/color/view providers, and five recorded wrappers at TITLE/ENG3 RVAs `0x1fca0`, `0x1fd00`, `0x1fd80`, `0x1fcf0`, `0x1fd70`.

These are finite observable-effect comparisons against the pinned original, not universal proofs. No accepted instruction bytes changed.

## Blockers

`ENG1:027a0` is a concrete discrepancy: the 384-byte native span reads globals and entry fields, calls known internal RVAs and entry callbacks, and writes global renderer state; the active source body contains only local declarations. No fix is proposed without an exact recovery row and bounded data/callee contracts.

`eng1.12040` fixture inspection leaves 23 contracts (21 globals and two callee contracts), including nine local switch labels without an independent RVA map. `eng1.native_code_target_0015780` leaves 20 contracts (14 globals, four callee return sequences, two callee contracts); no counterexample was established, so it remains PROVISIONAL.

The other eight missing-row functions have defined source symbols in packet-owned files, but no matching recovery rows on current main. `funcdiff.py` and `fixture_gen.py` require exact recovery IDs. `recovery_rows_proposal.json` gives the packet RVA/extent, current source symbol and prototype for integrator review. No recovery edits were made.

## Diagnostics and effort

Fresh `funcdiff.py` normalized instruction/CFG reports cover the six indexed rows in four source units; all six reports identify instruction equality at the contribution level, while register-map/frame classifications vary. This is diagnostic only. Fixture generator COFF inspection ran for the six indexed rows. Dual fixture attempts used the bounded interpreter only; original game modules were not executed.

Compiler-call count: **24** total ? 4 funcdiff unit compiles, 6 fixture-generation/COFF inspections, and 14 dual-compiler replay attempts (8 final passing compiler runs plus 6 failed/adjusted attempts). Rehearsal gate calls, if any, are reported separately after rehearsal.
