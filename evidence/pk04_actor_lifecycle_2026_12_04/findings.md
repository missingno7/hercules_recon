# Packet cmp1-04 findings

Base: `35e54475c31a8cc4a5d887fe462860e23cc208ad` (main, 2026-12-04). Evidence-only package: no source, config, shared header, recovery row, or asset changed. The 16 dual-compiler receipts were generated at `33e1a430565bdcb61382df391cdc231a17dfa59d`; the diff from that head to `35e54475c31a8cc4a5d887fe462860e23cc208ad` for `src/`, `config/`, `scripts/`, `recovery.json`, and `docs/workflow.md` is empty. Recovery SHA-256 is `a8f7744fa414a8c1a9da3c4fc9519c9212e8a8622b2a82114d392aab93b180ab`. Original target hashes are pinned in `package.json.external.

Classifications cover all 46 packet rows: 1 STRICT, 16 VERIFIED_BEHAVIOURAL, 29 PROVISIONAL, 0 DISCREPANT, 0 UNSUPPORTED. Masked rows remain byte-protected. Each behavioral row stores its exact finite domain and per-compiler case count in `classes.json` and the nested fixture receipts.

## Strict proof

`eng1.tick_scripted_actor` freshly compiled with `msvc5_rtm`; its 96-byte function sequence is relocated-exact, with 3 verified references and 0 non-reference byte differences. The normalized instruction diagnostic is included beside the exact match receipt. One compiler invocation is recorded.

## Dual-compiler fixtures

Each line reports cases run by VC5 and modern MSVC. Both pass every listed case. Domains are finite and fixture-only; they do not prove universal behavior, production capacities, or complete callee contracts.
- `eng1.tick_particle`: VC5 46/46, modern MSVC 46/46; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `eng1.initialize_flicker`: VC5 51/51, modern MSVC 51/51; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `eng1.tick_flicker`: VC5 61/61, modern MSVC 61/61; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `eng1.native_code_target_021810`: VC5 171/171, modern MSVC 171/171; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `eng1.native_code_target_021880`: VC5 142/142, modern MSVC 142/142; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `eng1.tick_burst`: VC5 43/43, modern MSVC 43/43; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `eng1.initialize_sound_effect`: VC5 89/89, modern MSVC 89/89; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `eng3.eng3_1e540`: VC5 53/53, modern MSVC 53/53; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `eng3.eng3_1e6d0`: VC5 53/53, modern MSVC 53/53; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `eng3.eng3_1ec20`: VC5 78/78, modern MSVC 78/78; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `exe.host_save_arena_4450`: VC5 36/36, modern MSVC 36/36; Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. Results do not prove universal equivalence or source identity.
- `exe.host_pool_initialize_4510`: VC5 20/20, modern MSVC 20/20; Finite HERCULES host-pool initializer replay: four valid pool IDs and arena sizes 16, 20, 31, 256, 4096 within one 4096-byte synthetic arena. The HERCULES.EXE format string is PE-backed; the no-op diagnostic is a recording hook with exact target/arguments. No live heap capacity claim.
- `exe.host_pool_allocate_4570`: VC5 28/28, modern MSVC 28/28; Bounded host allocator replay with pool ID 0, one 16-word synthetic free block and a single writable output pointer slot initially null. Requests 0,1,5,8,9,56,57 bytes and allocator flags 0,0x10,0x20,0x30 are compared. Format bytes are PE-backed; diagnostic call arguments are recorded. No live heap capacity claim.
- `exe.host_pool_shrink_4690`: VC5 1/1, modern MSVC 1/1; One original-backed no-shrink branch: four-word block means 8 payload bytes; request 8 bytes and owner-only=0. The return is zero with no move, diagnostic, or coalesce call. The exact PE remalloc format provider and native CRT memmove hook satisfy linkage only; neither hook is reached. This does not measure relocation or capacity behavior.
- `exe.host_pool_coalesce_4830`: VC5 4/4, modern MSVC 4/4; Pool IDs 0..3 only; one synthetic 16-byte pool prefix for ID 0 contains two adjacent two-word free blocks and a one-word used sentinel. Coalescing behavior and finite region digests are compared; no host heap capacity claim.
- `exe.count_used`: VC5 4/4, modern MSVC 4/4; Four valid pool IDs read one 16-byte synthetic descriptor run (free size 2, used size 1, free size 1). The provider models fixture state only; no live pool capacity is asserted.

## Provisional rows

### ENG1:21aa0

No recovery.json row or settled native prototype/source identity exists for this 352-byte function-map extent. It has not been bound as a direct fixture target, so shared-pool inputs, call transcript, and observable effects remain unmeasured; the normalized VC5 report has 21 differences.

### ENG1:21d10

No dual-compiler observable-effects fixture is saved for this function or its original ten-destination switch at 0x21ea4. The earlier normalized VC5 report has 46 real differences; the caller/domain and modern replay remain unproved.

### eng1.dispatch_local_255f0

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng1.dispatch_local_25620

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng1.dispatch_local_258e0

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng1.dispatch_local_25d00

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng1.dispatch_local_262a0

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng1.call_26480

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### ENG1:270c0

No passing dual-compiler fixture is saved. The earlier allocator fixture link lacked actor/configuration providers; no complete post-tooling transcript for this target is present. No semantic discrepancy is established.

### ENG1:27720

No passing dual-compiler fixture is saved. The earlier coordinate-factory fixture link lacked actor/configuration providers; no complete post-tooling transcript for this target is present. No semantic discrepancy is established.

### eng1.eng1_296e0

VC5 normalized comparison has 20 real differences; no original-vs-source observable-effects fixture was completed.

### eng1.eng1_29870

VC5 comparison has no unmatched instructions but reports reordering and an inconsistent register map; no original-vs-source observable-effects fixture was completed.

### eng1.eng1_299d0

VC5 normalized comparison has 20 real differences; no original-vs-source observable-effects fixture was completed.

### eng1.29c20

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng1.eng1_2a010

VC5 comparison has three unaligned tail bytes; no original-vs-source observable-effects fixture was completed.

### eng1.dispatch_local_2a170

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng1.eng1_2a570

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng1.eng1_native_code_target_02cd30

Partial body retains its fail-on-entry guard at data address 0x7217c. Original collision-pointee/data ownership is missing; recovery.json still selects the unowned combined source while config selects actor_control_update_2cd30.c. Current-provider compilation is 2288 bytes versus the 1216-byte target extent; no semantic fixture completed.

### eng1.eng1_native_dep_002d440

Partial body retains range guards for reads beyond measured data extents: bounds rows at 0x70e6c within the 0x70e4c 128-byte prefix, and transition rows at 0x6567c within 18 measured 12-byte rows. Caller/domain evidence proving all indices stay within those extents (or later original data evidence) is missing. recovery.json still selects the unowned combined source while config selects actor_control_tail.c. Current-provider compilation is 624 bytes versus the 1392-byte target extent; no semantic fixture completed.

### eng1.shared_300c0

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng3.shared_1d600

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng3.shared_1dbc0

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng3.1e000

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng3.shared_1e8e0

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng3.shared_1ecf0

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### eng3.1f410

Protected masked row remains byte-unchanged. No dual-compiler observable-effects fixture was completed for this entry, so its call/data domain and behavior remain unqualified.

### exe.host_pool_free_4750

Included in the 11-case VC5 engine-switch fixture; modern-MSVC fixture is missing.

### exe.host_pool_bulk_free_47c0

VC5 normalized comparison has no unmatched instructions, but the only behavioral fixture is the bounded 11-case engine-switch suite; modern-MSVC fixture is missing.

### exe.host_pool_compact_48a0

Included in the 11-case VC5 engine-switch fixture; VC5 body is 320 bytes versus the 336-byte native extent with 39 normalized differences, and modern-MSVC fixture is missing.

## Shared actor data findings

- ENG1 RVA `0x72860` is one PC pointer cell. `src/eng1/actor_storage.c` stores it as `void *g_normal_actor_pool`; `cluster_view.h` aliases it as `ClusterActor *`; allocator code uses a local `NormalPoolSlot *` view with stride `0x134` and a 16-bit kind at `+0x2e`; pipeline code uses a sparse local `ActorPipelineView`. These are consumer views of the same pointer cell, not evidence for a complete shared Actor type. Keep one storage owner and consumer-local views; do not merge these into one canonical struct without additional original evidence.
- Other actor pool pointer cells are at ENG1 RVAs `0x73494` and `0x734e0`; their capacities and complete allocation extents remain unproved. Four-slot fixtures are synthetic and do not establish live capacity.
- The tick-script prefix at ENG1 RVA `0x58d50` is nine DWORDs `[0,0,1,1,2,2,3,3,-1]`; only this prefix through index 8 is established.
- `2cd30` remains guarded for missing original-backed DWORD pointee/layout at `0x7217c`. `2d440` remains guarded outside measured bounds rows (`0x70e6c`, 128-byte prefix owned from `0x70e4c`) and transition rows (`0x6567c`, 18 measured rows of 12 bytes owned from `0x65678`). Caller-domain evidence or later original extent evidence is missing. Recovery source identity still differs from current config selection for both.

## ENG1:21aa0 proposal

See `proposal_eng1_21aa0.md`. The function-map extent has no `recovery.json` row; the proposal is non-accepting and assigns no implementation source.

## Packaging and limits

The 16 paired reports account for 32 compiler invocations; fresh strict verification adds one, for 33 recorded invocations. `funcdiff` was cached and records zero new compiler calls. No fresh-clone rehearsal was run, per the latest integrator instruction; existing package/hash preflight and LF/hash checks were run against the package inputs.
