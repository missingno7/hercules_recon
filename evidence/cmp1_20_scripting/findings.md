# pk20 findings

Base: `d7c74a8b12a975519ec977fea15dab08480d7864`; recovery SHA-256 `a8f7744fa414a8c1a9da3c4fc9519c9212e8a8622b2a82114d392aab93b180ab`.

Scope: 51 packet rows. Current ledger status: {'CODEGEN_SIMILAR': 47, 'NO_ROW': 1, 'RECONSTRUCTED': 3}. No source, configuration, or recovery files changed; protected contribution inputs remained unchanged.

Classes: {'VERIFIED_BEHAVIOURAL': 6, 'UNSUPPORTED': 1, 'PROVISIONAL': 44}; no strict source match was established.

Dual-compiler behavioral fixtures (counts below are total VC5 + modern cases):
- `eng1.1fe40`: 10/10 passed; finite caller domain in the paired fixture and receipt.
- `eng1.1fea0`: 128/128 passed; finite caller domain in the paired fixture and receipt.
- `eng1.20030`: 150/150 passed; finite caller domain in the paired fixture and receipt.
- `eng1.context_defaults`: 16/16 passed; finite caller domain in the paired fixture and receipt.
- `eng1.dispatch_local_11fc0`: 6/6 passed; finite caller domain in the paired fixture and receipt.
- `eng1.shared_03410`: 16/16 passed; finite caller domain in the paired fixture and receipt.

VC5-only fixture rows: 18 (each VC5 run passed; modern replay blocked before cases).
- `eng1.1ff50`: VC5 67/67.
- `title.011f0`: VC5 3/3.
- `title.01300`: VC5 250/250.
- `title.12710`: VC5 100/100.
- `title.12810`: VC5 10/10.
- `title.12cc0`: VC5 68/68.
- `title.12dc0`: VC5 7/7.
- `title.13310`: VC5 82/82.
- `title.13430`: VC5 7/7.
- `title.13ad0`: VC5 7/7.
- `title.14230`: VC5 7/7.
- `title.14790`: VC5 7/7.
- `title.14f20`: VC5 7/7.
- `title.15480`: VC5 68/68.
- `title.15580`: VC5 7/7.
- `title.15ae0`: VC5 68/68.
- `title.15be0`: VC5 7/7.
- `title.16230`: VC5 7/7.

Main blockers:
- `eng1.dispatch_local_15090`: 57 unresolved fixture contracts (23 callee, 17 data binding, 16 return sequence, 1 pointer graph); `funcdiff` is diagnostic only.
- Modern TITLE fixtures fail before replay because the bounded COFF reader rejects the generated `.bss` section. `eng1.1ff50` instead fails modern COFF binding for `_grid_scan_20b50`.
- `ENG1:03910`: no current recovery row/selector; the existing process-based runner is outside this lane?s interpreter-only rule. Its guarded body remains untouched.

Diagnostic comparison for the three source-reconstruction rows: fresh VC5 `funcdiff` reports are retained for 0x11fc0, 0x15090 and 0x20030. No source fixes were justified by the finite fixtures; no concrete behavioral counterexample remains open.

Compiler invocations before package rehearsal: 132 (fixture generation 78, differential runs 50 including two aborted first fixture attempts, funcdiff 3, accidental setup-help compile 1).
