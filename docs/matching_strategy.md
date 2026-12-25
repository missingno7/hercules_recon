# Matching strategy (living record)

Integrator-owned, updated when a discovery changes priorities. recovery.json is the only
acceptance authority; this file records why work is ordered as it is. Measured state and
receipts live in evidence/ and in the dated docs; do not pin this file from evidence.

## Frontier (2026-10-31, census on 9ff6ae7: work/blockers/queue_l.json)

Accepted 1,140. Pending masked rows (CODEGEN_SIMILAR) 955; RECONSTRUCTED 149. Of 943 census rows,
11 had no identity blocker and no indirect transfer; most rows are blocked by several kinds.

Blocker families, by rows touched (a row counts once per family):

| Family | Rows touched | Rows blocked only by it | Lever |
| --- | --- | --- | --- |
| Callee recorded under another name (alias) | 223 | 12 | canonical naming migration, caller renames (REL32 refresh) |
| Callee with no ledger row at that address | 345 | 39 | reconstruct the callee in its owning unit (new rows) |
| Callee row exists but is not masked-equal | 114 | 9 | near-callee matching (often VC5 context effects) |
| Zero storage without an owner/anchor (data_zero) | 223 single-kind rows | - | loader-zero forms; owners + anchors |
| Initialized data (data_file) | 50 single-kind rows, ~11 KB | 50 | data-owner form with typed initializers |
| Register/register-based indirect CALL | 153 rows contain one | 35 | opaque-indirect-call-v1 (2026-10-31) |
| EXE statically linked library callees | ~60 rows | 19+ | closed library-member identity (not yet proven) |

Accepted after the wave-j integrations so far: **1,255** (commit d5e48a6).

Highest single gates: ENG1 0x26de0 (16 callers), shared remove_actor_preserving_resource
(ENG1 0x27410 + ENG3 0x1cd40, 18), TITLE title_054f0 (20) and title_164b0 (14), EXE operator delete
(14) and CDialog::EndDialog (10).

## Established compiler insights

- VC5 C2 orders commutative address operands (SIB base/index) by a descending key that compares
  folded symbol identity fold16(n)=((n&0xffff)^(n>>16))&0xffff with the temporary id; preceding
  declarations raise symbol identity. A real header that the unit plausibly included (for example
  <stdlib.h>) can therefore fix operand order without touching the function body
  (work/velocity_i/solSIB/findings.md; applied to actor_kind_create.c and actor_middle_create.c).
- Register, SIB and commutative tie-breaks depend on the unit's declaration count
  (work/velocity_e/sched/ROUND3.md); trace before editing (work/velocity_e/vc5model_sol/).
- Per-read volatile steering is owner-approved only per access with native evidence (0x171b0 held_5c);
  wave j extends it to two more held_5c reads in mode_handlers_16840.cpp with the same evidence class.
- VC5 C2 sorts every commutative input list (address sums, OR/AND chains of comparisons) in descending order
  of a 32-bit node key `(P << 24) | (W << 16) | L`:
  * P is an order-dependent priority built from the children.
  * W is the 8-bit sum of the children's W values.
  * L is the XOR of the children's low halves with the node's opcode; leaves carry symbol identity or a
    temporary id.
  Reordering the source terms alone does not change the output. Changing tree shape, operand sides or real
  unit context does (work/velocity_j/solCMP/findings.md: eng3_1f0a0 masked-equal, eng3_1f130 raw-equal).
  Predict with this key before compiling.
- Indexed pre-increment loops (`p[++i]` rather than a pointer walk) restore VC5's native loop peeling
  and induction-update order (solN1: _eng1_26de0, _eng1_26cd0).
- VC5 C2 register allocation (work/velocity_j/solREG/findings.md):
  * Live ranges are prioritised by signed cost (+0x0c), with ties broken by a reverse active-instruction
    definition ordinal (+0x40).
  * Split ranges inherit the parent's +0x40.
  * The minimum-cost register wins; equal costs keep the first allowed register.
  * Local scratch allocation rotates.
  The model replays 45/45 local and 36/36 global choices on held-out rows. The open problem is predicting
  liveness, priority and coalescing from source.
- A store/reload chain to a local outranks independent stack cleanup in VC5 scheduling (solTitle:
  title_164b0's last 17 bytes); no source form reproducing the native order has been found yet.
- The solVC5 classifier (work/velocity_j/solVC5/classify.py) puts the 150 non-equal rows into families:
  3 pure SIB swaps, 10 register-only, 134 mixed. A header that precedes the declarations changes SIB roles;
  total declaration count does not.

## Proof forms added this campaign

- loader-zero-indexed-v1 / loader-zero-paired-v1: address identity of loader-zero owners with a
  proven minimum extent (no capacity claim).
- opaque-indirect-call-v1 (scripts/opaque_call.py): admits FF /2 near CALLs through a register,
  register-based memory, or a proven data/BSS cell. Proves instruction identity only; every record
  states target "unidentified" and abi "unclaimed". JMP, prefixed, far and relocated register-based
  forms stay refused. Its cell check caught two masked-equal wrappers (eng3.shared_1ffa0,
  eng3.shared_20120) whose source calls interface slot 0x20 where the native calls 0x2ac.
- compile-renaming-byte-v1 (scripts/storage_alias_byte.py): one-byte scalar aliases with a /WX
  caller-type check, otherwise the unchanged word alias proof.

## Identity evidence: the binding constraint (wave j)

Independent anchors, not owners or content, now limit storage identities:
- Zero storage (solZ): 523 DLL symbols. 61 ready, 28 need only an owner, 230 have no anchor outside
  pending rows, 204 involve aliases or sub-objects.
- File data (dataform, prototype form `file-data-owner-v1`): 45 of 48 metadata rows lack a start anchor.
  One pilot (eng3.24f50) verifies end to end.
- The pinned design (docs/loader_zero_matching_2026_10_25.md) requires anchors outside the compared and
  selected callers. The worker contract also keeps them outside all pending rows, because the per-run
  overlap check would otherwise block the anchor-containing row's own later promotion.
- Decision (integrator, 2026-10-31, after the anchors2 review):
  * The verifier rule is unchanged: an anchor must lie outside the compared caller and the selected batch.
    81% of the accepted loader-zero anchors already sit inside pending rows.
  * The worker-contract rule "outside every pending row" is replaced by a planning rule. A symbol is
    schedulable with a stable witness (outside every row, or inside an accepted row), or with at least 3
    distinct host rows that name the cell consistently; RECONSTRUCTED hosts need strict mode.
  * Before a witness host is promoted, the proofs it hosts are re-anchored with scripts/reanchor.py.
  * No proof uses another row's acceptance status, so location cycles are not circular acceptance.
  * Compiled-layout proofs were rejected: they fit names to addresses the callers already imply.
  * Estimated unlock: about +17 rows and 78 of the 230 no-anchor symbols. The 40 accepted bindings whose
    witness host names the cell differently are reviewed storage aliases; they go to the naming migration.
- HERCULES.EXE is relocation-stripped, so no HIGHLOW fixups exist. EXE storage needs a different form, and
  the EndDialog library closure (work/velocity_j/solEXE) waits on the 0x215c90 restart cell.

## Failed or exhausted approaches (do not repeat without new evidence)

- host_file_open_only_3c50: historical missing-return codegen recorded
  (evidence/host_file_open_3c50_history_2026_10_31.json); canonical source keeps `return opened;`.
- eng3.eng3_1b4a0: local lifetime/frame shape; no context hypothesis closed it (wave i n01).
- Near rows far from equality (hundreds of differing bytes): eng3_24bb0, eng3_24870, eng3_1b650,
  eng1_32810, title_054f0, eng1 sprite_unit_03cd0 rows (wave j). Do not grind them without a mechanism.
- New-function attempts that stayed far: 0x19b40 (272 vs 224 bytes), 0x2b130 (425 bytes), 0x41000/0x41da0
  (wave j Luna; Sol retries in solN2).
- EXE identities withdrawn on 2026-10-27 stay withdrawn until a closed library-member proof exists;
  _cleanup_native_4b50 must not be reused.

## Workstreams (next)

1. Done:
   * opaque-call and byte-alias acceptances (1,179);
   * b11 callee reconstructions plus 15 freed rows (1,196);
   * b12: eng1_19b40 staged.
   Tools: work/velocity_j/bind_builder.py builds lane binding documents (verbatim accepted records,
   function identities, opaque calls, jump and byte tables, per-caller access surveys). repin.py accepts
   declared added functions and canonical src/ header context additions.
2. Re-pin batch b11 for the wave-j units, adding new rows for the reconstructed callees and retiring the
   behavioural duplicates in config/eng1/sources.json; then bind their callers.
3. Canonical naming migration (aliases, twin wrappers, duplicate providers in config/eng1/sources.json).
4. Data-owner form for initialized metadata tables (typed initializers, no asset payloads).
5. VC5 mechanism families from the residual-difference classifier; apply only validated mechanisms.
6. EXE library closure research (MFC/CRT members) under the 2026-10-27 audit constraints.

## Storage and data identity map (wave j, after solZ2 and sameunit)

- Remaining loader-zero blockers fall into five classes (work/velocity_j/solZ2/classification.json):
  | Pattern | Symbols | Rows freed alone | Path |
  | --- | --- | --- | --- |
  | (a) another name for an owned cell | 56 | 13 | caller renames; needs binding re-issue for accepted callers (repin T2) |
  | (b) member of a canonical owner | 49 | 23 | member access in callers; changes accepted relocation records |
  | (c) array or block | 105 | 33 | loader-zero-indexed-v1 minimum extent (zbatch2 in progress) |
  | (d) no anchor under the planning rule | 107 | 11 | none yet |
  | (e) other | 249 | 84 | individual review |
- Same-unit data (sameunit, 74 rows):
  * 198 of 232 same-unit symbols are uninitialized `.bss`, which content cannot identify; they need anchors.
  * Initialized objects are identified by a unique placement of the complete allocation in the image, the
    established byte-table and string-review evidence. 6 rows accepted so far.
  * Re-staged units often fail the same-section layout check, so their `.bss` ownership needs review.
- file-data-owner-v1 landed (7df80b5) after a second adversarial review fixed two holes:
  * payload pointer children must see the caller's identities;
  * the owner must be the last object in its section, so padding never counts as extent.
  It claims the owner object's storage only; first acceptance is eng3.24f50, with owner
  src/eng3/render_scale_39518.c. Typed initializers are for metadata tables only, never asset payloads.
- Comparator routing (a9abd48):
  * The fixed_disp32 hub also accepts coff-local-byte-table-v1, so byte tables combine with the other opt-in
    forms (eng1.interpret_word_stream accepted).
  * A pre-existing gap in every comparator is closed: a local table record must equal exactly one declared
    table. Rows with table records route to a hardened comparator; the pinned masked.py keeps the old rule
    and no longer receives them.
  * eng1_native_code_target_00f4f0 stays refused because its byte table has two native placements.
- EXE library members: 8 closures pass the draft library-member verifier, but no EXE row frees until an EXE
  storage cell is proven, and 11 rows are one scalar cell away (work/velocity_j/solEXE/). The EXE bottleneck is
  storage identity on a relocation-stripped image; the library form waits for it.
- Wrapper unification (one name per interface slot in all modules) is packaged in
  work/velocity_j/aliasplan/wrappers as W1-W6 plus W3. Fix M (the two misattributed ENG3 wrappers) and storage S2
  have landed. W1 landed as 6786a36. Its first refusal exposed a binding_rename gap: re-issued rows were compared with
  the parent manifest's provenance. Since 2cb6e73 they are compared with their descendant manifest, and the binding
  digest is now compared too. The batches free only 4 rows directly; their value is fewer alias blockers and one name
  per slot.

## Wave k (2026-10-31, census queue_v)

- Pending-row blockers (rows touched / rows blocked by that kind alone):
  | Kind | Rows touched | Blocked by it alone |
  | --- | ---: | ---: |
  | data_zero | 507 | 212 |
  | data_file | 267 | 58 |
  | function_unknown | 254 | 73 |
  | data_same_unit | 196 | 57 |
  | function_near | 88 | 14 |
  Of the function_unknown callee destinations, 132 already have a row under another name (the wrapper and alias
  migrations remove them); the rest are missing functions. Most of those are EXE library members; about 60 are
  ENG1/ENG3 game functions in unrecorded gaps.
- EXE: 234 pending rows, 110 blocked only by data identities and 77 only by zero storage. An EXE storage identity
  form is the largest single lever. Lane solXS (Sol) is testing a relocation-free anchor: a decoded absolute memory
  operand at a verified instruction boundary, never an immediate.
- Ten Luna lanes (k01-k10) reconstruct missing ENG1/ENG3 callees and the TITLE u02b70 near rows. They work only in
  units outside the wrapper batches, or deliver fragments.
- Tail jumps through proven cells: the three slot-0x258 wrappers (eng1.engine_host_update, eng3.1fec0, title.0ca00)
  fail fixed-slot-v1 because the EXE provider's stack effect is unresolved. A sibling opaque form,
  opaque-tail-jump-v1, admits only the absolute proven-cell JMP and claims no target or ABI. It is in implementation
  and will get an adversarial review before use.
- Storage migration S3 (solZ2 classes a and b, with T2 renames and rebinds for accepted callers) is being packaged by
  the naming agent on top of the wrapper chain.

### Wave k results (2026-10-31)

- Wrapper batches W1-W6 and W3 landed: one name per interface slot in ENG1/ENG3. Two of their packages went stale and
  were caught: W5's ENG3 restage of a row that fix M had already made strict was skipped
  (work/velocity_j/finish_batch.py), and wbatch regenerates every package from HEAD.
- b20 reconstructed 17 callees (k01, k02, k03, k04, k06, k08), including the new unit scene_state_1abf0.c. Near misses
  of 10 bytes or fewer (eng3_01190, eng1_19cf0) enter as the real units' functions without ledger rows; far-off
  reconstructions stay in their lanes.
- Accepted 1,272 (97049ef): 17 rows through bindK1, among them the three slot-0x258 wrappers under
  opaque-tail-jump-v1. Its adversarial review found a hole shared with the CALL cell form, a BSS cell over a
  loader-written import slot; both forms now refuse it. The review also required the JMP to be in tail position.
- New finding: VC5 numbers a jump table's own label ($L) after the whole unit, so adding a function or a declaration
  renames table labels of accepted rows. Reviewed $L renames (652e72c, e0f08ca) cover binding keys, table
  declarations, byte-table receipts and unit inventories; any other mention stays refused.
- solXS (EXE storage) is negative. Decoded absolute memory operands prove a preferred-base address use, but they
  free 0 rows, even with 33 new owners. EXE owners sit inside multi-object .bss sections, and boundaries need rooted
  entries. Next: a section-layout owner proof shared with solSU's same-unit form (caller-section-v1, hardened, 0 new
  rows yet). ENG3 compiles shared sound_od.c with /DENGINE3, a precedent for ENG3 variants of shared units (k09: ENG3
  carries its own variant of u02b70).
- The next owner obligations are the first accepted records of g_actor_pipeline_storage_71440 and
  g_eng1_actor_control_state_70ed8. Neither has a stable witness, so they need anchors from at least 3 hosts. They
  gate the rows the S3e, S3f and S3i storage packages free.
- Rows whose new masked boundary covers an accepted proof's anchor cannot be promoted (eng1.02d80,
  eng1.02920); their callers are unaffected. Re-anchor before promoting such hosts when a witness exists.

### Wave l (2026-11-01, census queue_x: 850 pending, 12 ready)

- Landed: storage packages S3c-S3i and W7 (chain, pins gated per package); b21 (new unit context_sequence_targets.c,
  0x44120); bindK2 (4 rows the S3 owner spellings freed); b22 (0x1a3e0, 0x18f60); b23 (two owners made COMMON).
  Strict rows: 1,235.
- Volatile, twice measured inert: k11's cast on 0x70198 and k08's `volatile g_eng1_setup_pointer_72020` both closed
  without volatile once the unit took the real declaration (setup_shared_state.h) or dropped an unrelated function.
  Lanes now must prove a kept volatile is needed (work/velocity_l/contract_l.md).
- Build budgets count per lane. Resuming two stalled lanes with a fresh budget closed 0x18f60 (two local declarations
  swapped: C2 then emits the native `add ebp,edi`) and took 0x44240 from 615 to 166 differing bytes (EBP/EBX swap fixed
  by first-definition order; the remainder is short-register clamp-store code from +0x257).
- New proof-tool extension: reviewed owner revision (`owner_revisions` in reviewed-binding-rename-v1, 73cbad2 on main).
  An owner unit that accepted bindings pin may change when a review lists every accepted row that uses the file as a
  loader-zero or file-data owner. Each such row gets a descendant manifest that differs from its parent only in that
  pin, and the after gate recompiles the owner and re-verifies all rows. First use: b23. Most documents pin owner files
  as provenance only and keep reading their snapshots.
- Re-pins that add an include declare it: batch `context_additions` (direct headers) expands to the closure difference.
- solSL (negative): a section-layout owner proof from one anchor is unsound here. The canonical multi-object .bss
  layouts disagree with native caller constraints (graphics: 15 members, sound bank: 3), and __crtheap is COMMON.
  Remaining options are independent evidence of the original contribution layout, or a direct-member form where each
  member has its own anchor.
- solOX: camera_x 70ca0 COMMON frees 3 hosts (bindK3, with the pipeline hosts). 72108/72110 have viable COMMON owners
  but free no rows alone. Control 70ed8 needs an interior-anchor form (specified in work/velocity_l/solOX). 71714 is
  owned by pipeline storage, so it needs an alias migration plus an owner revision. The FX owner passes zero-section-v1
  but lacks an anchor form.

### Wave l, second half (2026-11-01)

- Strict rows 1,245 -> 1,284: re-anchor l07 + bindK4 (2), b24 (0x41000) + b26 (0x2b130) + bindK7 (5 callers),
  b25 (solOY owner spellings) + re-anchor + bindK5 (16), b27 (solOZ owners) + bindK8 (18).
- Callee closures came from fresh per-lane budgets and Sol mechanism analysis. sol2b closed 0x2b130 in 10 builds after
  Luna stalled at 346 bytes: a unit-local declaration context reverses C2's Y/Z operand keys, so actor fields become
  the native coordinate carriers. When a stack reload looks like it needs a source change, try declaration context
  before rewriting the code.
- A callee closed in its real unit can collide with an older behavioral provider in the runtime selection. Retire
  that provider from config/<module>/sources.json. Keep the file when accepted evidence pins it as provenance.
- Owner packages (solOY, solOZ) are the main row source now: owner candidates, caller spellings, T2 label review,
  re-anchors out of hosts that are about to be promoted, then promotion in anchor-safe order. Rejected and fixed
  during review: `#define` alias layers (callers now use explicit owner expressions) and byte-dump tables (typed
  records such as Eng3CommandPair).
- owner_revisions now also accept canonical headers in an owner's include closure. A header edit that adds struct
  types renumbers $L labels in declaration-count-sensitive C++ units (actor_unit_282e0.cpp). Named members for the
  pipeline owner must therefore stay plain members of the existing union.
- Deferred with a design ready: exe-direct-member-v1 (work/velocity_l/solDM; frees 2 EXE rows now) and the interior
  member-offset anchor for control 70ed8 (work/velocity_l/solOX).

### Wave l, third part (2026-11-01): 1,284 -> 1,326

- b28 + bindK9 (solSIM, 21 rows) bootstrapped eng1.18b10 as a stable witness host and re-anchored seven references
  into it before promoting the hosts it freed. b29/b30/bindK10/bindK11 closed 0x41da0 and the 0x2b130 family
  (a stale caller spelling dispatch_engine_2c460 -> random_limit was the last blocker). b31 + bindK12 (solOT, 11 rows)
  added typed data owners (bob steps, lane sprites, ENG3 script 0x39f98 as Eng3CommandPair).
- Rejected after adversarial review: loader-zero-member-v1 (interior member-offset anchor). The member offset k came
  from a masked relocation addend in an unaccepted host, so a shifted base with re-indexed addends passed on
  identical native bytes. That is the compiled-layout proof again, and actor_control_state.h's union is not an
  original structure. Control 70ed8 rows wait for an independent addend-0 base witness. Member sites do not count
  toward the planning rule because they cannot serve as re-anchor targets.
- Parked callees: 0x17810 (native read/test without a consumer; dead-code forms are not admitted), 0x18900 (zero and
  owner EAX/ECX roles; l189 and s189 both stalled), 0x44240 (166 bytes), 0x1ae00, 0x2b130 is closed.
- Lane hygiene: sandboxed lanes can hit compiler launch failures (0xC0000142) under concurrency. The integrator's
  gates are authoritative.
- Rejected after adversarial review (2026-11-01): exe-direct-member-v1. Its anchors proved only the member start,
  while the rows it freed read interior cells bounded by the reconstructor's own declared size, which is the reason
  for the 2026-10-27 withdrawal. Any future EXE storage form needs an independent anchor for every accessed address,
  and native-only evidence for the start. It must also refuse to reopen a withdrawn identity's missing link.

### Wave l, Codex-only part (2026-11-01): 1,339 -> 1,359

- Owner ruling: only Codex workers (Sol 6.1 high, Luna xhigh). Fresh Sol workers run the adversarial reviews.
- Control state 70ed8: eng1 0x2cc50 was bootstrapped through the exact-base anchor in 0x2cd30 (solCB/solCC, bindK18). Its
  own 0x2cca1 is now a stable witness; 12 control rows followed (bindK18, b35/bindK19). Five more are masked-equal with
  separate cell spellings, but existing alias forms rename only whole scalars, and migrating them through the owner widens
  WORD accesses (solWW), so they stay parked.
- Near-miss wave (n1-n7) closed five RECONSTRUCTED rows (b37, b38). Shared units may carry minimal ENG3 branches under
  HERCULES_ENGINE3 when the native codegen differs (relative.c). A unit whose accepted rows hold whole-unit inventory
  proofs needs a reviewed-unit-delta-v3 declaration (l10).
- New tools: module-aware in-place staging (similar.py); the linked_object_unchanged re-pin path (four Sol review rounds).
  Rejected or parked: the in-extent byte-table form (two Sol rejections: hidden reachable code and foreign pointer
  extraction) and b40, which hit a blocker chain in the shared, linked and owner unit u02b70.c.
- Lane hygiene: a reconstruction must go in the unit its native neighbours bracket. l11 first put ENG3 0x8ca0 in a
  renderer unit at 0x22f00. Shared-unit ENG3 rows now sit in split flag profiles (/O2 versus /O2 /DHERCULES_ENGINE3),
  which a reviewed profile migration should unify.

### Wave m (2026-11-01..02, supervisor directive): 173,664 -> 190,416 strict bytes

- Highest yield: typed initialized-data owners for rows blocked only by data identities (solDF3: 22 ENG3 owner units,
  solDF1: 16 ENG1 owner units, solDF1b leftovers), then canonical caller spellings for callees that already exist as
  rows under another symbol (solSP; work/velocity_m/spelling.py lists 66 such pairs).
- Throughput: promote.py already accepts repeated --bindings (one per-row document each), so a lane's anchor-safe batch
  promotes in one gate run (16 rows in 221 s instead of ~52 min). scripts/pe.py now parses each original module once
  per process (gate 240 -> 150 s). Parallel compilation inside verify_rows was rejected after three Sol reviews: guard
  observation order cannot match the serial gate without serializing the compile/hash/guard transaction.
- Negative results with numbers (work/velocity_m/solTL/causes.md): TITLE natural-link data layout. All 362 rows are
  placed and 296 rows / 84,448 B differ only in data operands, but seven faithful fixes flipped 0 rows. Unowned storage
  (a 1 KB gap at 0x29990 that no module references) and unknown COMMON first-definers block it, and dummy storage is
  forbidden. TITLE same-unit data (solSU2): 0 rows.
- JNG transfer study (work/velocity_m/solJNG/assessment.md): funcmerge 0 measured recoverable wins; insdiff-style
  classes already exist in the solVC5 classifier and only need exposing; objproof/cgorder/peep2 need ELF/TU identity
  Hercules lacks; no compile daemon is needed.
- The linked gate fails closed: 20 opaque directive forms in TITLE sources make every re-pin carry
  linked_object_unchanged {src: [TITLE.DLL]} (+36 compiles per re-pin).
- Parked: absolute evidence keys (four Sol rounds; 52 legacy backslash keys; pre-existing junction/alias confinement
  weaknesses on main recorded in work/velocity_k/NOTES.md), solZ (5 rows wait on it), b40.

### Waves n and o (2026-11-02): 190,416 -> 204,272 strict bytes; compiler models for large functions

- Unblocked mechanisms: canonical evidence keys (scripts/evidence_keys.py: absolute slash/backslash keys canonicalize,
  OS-identity confinement, duplicate JSON keys refused; two review rounds) released solZ and b40; reviewed
  compiler-profile revision (repin compiler_profile_review, profile reviewed-append-define-v1: one appended /D macro
  for all accepted rows of a source/target, three review rounds) unified the ENG3 profile of u02b70.c.
- Near misses: an Opus round closed _eng3_028f0, _eng3_1b4a0 and _eng3_24870 (+ ENG1 twin) at ~60-90 builds each by
  writing the function like its matched relatives (inline table lookups, two-statement pointer forms, cast vs mask,
  local declaration order). Luna lanes on large rows stop early; enforce a minimum effort (200 builds or 15 logged
  hypotheses) and send compiler-behaviour questions to Sol as studies with synthetic reproducers.
- Gradient toolkit (work/gradient/, diagnostic only): layered score (control flow, frame incl. slot occupancy,
  register-abstracted instructions, registers, scheduling, unattributed bytes), oracle with ranked source edits,
  islands, TU coupling, isolated probe/search, shared ledger. Census: work/gradient/census.md.
- VC5 C2 scheduling (work/velocity_o/s1/rule.md): list scheduling by priority = height << 13 (+ load bonus), height =
  longest successor chain; ties by node ID. No deferred-pop merging: cleanup vs a following store is decided by which
  leads the longer chain (e.g. a store feeding an alias-sensitive reload chain wins).
- VC5 C2 register choice (work/velocity_o/s2/rule.md): priorities accumulate S*U per block (S = 2^(depth+1) weight x
  range-set count, U = lowered use coefficient) with a -S live-through penalty; colouring in descending signed
  priority, then descending reverse definition stamp; least cost, ties by table order EAX ECX EDX ESI EDI EBX EBP.
  Declaration order changes operand (SIB) order, not register ownership.
- Linking (work/velocity_o/s3/icf_findings.md): ENG1, ENG3 and HERCULES.EXE were linked with identical-COMDAT folding
  (independent CRT/MFC witnesses); TITLE NOICF. Un-merged identical call tails also occur in accepted rows, so they are
  not by themselves evidence of folded identities. A folded-identity form is a proposal only.

### Frontier review (2026-11-25, on 9c51713)

- First-party code (function-map leads) is 633,056 B:
  | State | Bytes | Share |
  | --- | ---: | ---: |
  | Strict | 204,448 | 32.3% |
  | Instruction-equal, references unproven | 211,527 | 33.4% |
  | RECONSTRUCTED (code differs) | 99,728 | 15.8% |
  | No source | 117,353 | 18.5% |

  Unsourced code is mostly ENG1 (272 spans / 87,800 B) and ENG3 (66 / 26,417 B). ENG1 0x15d00 (2,704 B)
  alone is the callee of 12 pending rows. title_054f0 and title_164b0 gate up to 34 TITLE rows.
- PSX debug types: the USA v1.0 disc's OV/OV10 holds 664 PsyQ SYM records (59 aggregates, 60 typedefs)
  after the overlay payload: evidence/psx_ov10_sym_2026_11_25.json, header evidence/psx_ov10_sym_types_2026_11_25.h,
  reader scripts/psx_sym.py.
  * NStype (0x134), SPtype (0xec) and TStype (0x94) are the ENG actor records; SDBASE is g_actor_resources'
    record; the member widths agree with 93-96% of native accesses.
  * Use real member types and signedness in near misses before other levers.
  * The Europe and v1.1 discs and the PC modules carry no such records.
- Sibling projects:
  * blood2 and blupi share the VC5 family. blupi's c2trace has an RTM profile pinned to our c2 SHA
    (expression keys only). blood2's compiler_kb symptom extractor runs unchanged on our objects.
  * pop2 reached a whole-image link by separating code exactness (CODE_MATCH) from reference proof and
    shrinking a link-consistency ledger to zero.
- Whole-image consistency tier: docs/consistency_tier.md, scripts/consistency.py.
  * It is separate from acceptance.
  * After the rvCON review fixes: grade A covers 62 DLL rows / 12,108 B and grade B 123 / 40,740 B;
    EXE (no fixups) A 51 / 3,376 B, B 43 / 8,336 B.
  * Calibration: 0 address contradictions on 1,483 accepted rows; 34 accepted-name collisions are listed
    for review. Mutations rejected: 200 of 200 in grade A.
  * Its ledger lists the name conflicts and definition defects. Repaying them (one name per object,
    typed owners for file data, callee rows) is the work queue it creates.

### Wave q (2026-11-26, autonomous, Codex workers): 204,448 -> 225,264 strict bytes

- Results:
  - Unsourced clusters in ENG1/ENG3 were written and refined: q6-q8, q10-q17, w1-w6, n1, t4, t5.
  - Reference bindings for the newly staged rows: w5 (two rounds) and o1, which also built 9 typed owners.
  - One source defect fixed: q4 (the g_actor_resources record).
  - Two rename packages: q5 and o1, repaying 48 consistency conflicts.
  - First-party strict coverage went from 32.3% to about 35.6%. Instruction-equal staged code grew by about 25 KB.
- Models:
  - gpt-6.2-sol refuses to write instruction-matched reconstruction for this game, even with accurate project
    context. It does review, tooling, audit and binding work.
  - gpt-6.1-sol (high/xhigh) did all reconstruction and refinement.
  - 6.2 review sessions are sometimes stopped by a false-positive cyber filter.
- Process (work/velocity_q/contract_q.md, one self-contained contract):
  - Packages check pre-image hashes of the files they touch instead of HEAD equality. Overlaps are refused and
    rebuilt; disjoint packages land in any order.
  - A standard clean-tree check, the linked_object_unchanged opt-in in every repin plan, and cleanup on failure.
  - Gate builds never count against the research budget. The full rehearsal runs at most twice: one lane used 7,719
    gate compiles.
  - One name per object, enforced by `scripts/consistency.py check`. Broad rename packages land at wave boundaries.
  - The minimum-effort rule is re-sent when a 6.1 lane stops early. Resumed lanes then closed 2-byte AL/CL residues
    (q16) and took 0x20300 from 418 to 4 bytes (q15).
- Stubborn register residues stayed open after 40-50 logged hypotheses each: title_0d910 (36 -> 15 register
  differences), title_1c500, eng1_35d70/33830, 0x20300 (4 bytes, register cursor). Their traces and findings are in
  work/velocity_q/t1, t2, t3, n1.

## External objects inside a unit's zero storage (`zero-section-member-v1`)

An explicit zero object such as `int g_29d94 = 0;` shares one `.bss` contribution with the
unit's other explicit zeros. `zero-section-v1` accepts only a section with a single object.
The member form (`scripts/zero_section_member.py`, 2026-12-24) accepts one strong external
symbol in an ordinary `.bss` when all of these hold:

- the record states its offset, the section size and the complete ordered list of object
  offsets, and a fresh object has exactly that inventory;
- a fresh `/Z7` object has the same layout, and its CodeView type gives exactly the bound size,
  so an alignment gap never counts as capacity;
- the section has no payload, relocations or COMDAT, and every use stays inside the object;
- the native zero-tail and independent anchor checks pass unchanged, and no other storage
  record of the module overlaps the object.

Compiler-private names can delimit the inventory, but are never the owner. A re-pin may move an
accepted COMMON owner to this form with the same address, size, uses and anchor, never back. When a
unit reconstruction (scripts/row_moves.py) collects cells in one unit, or takes cells out of a
provider file, an accepted zero-section owner may likewise move to its place in the new `.bss`; both
layouts are proved complete, and the new unit may be created by the same re-pin.

## Compiling the sound unit without /Gy in the ENG3 natural link

Owner ruling, 2026-12-24: allowed, only for the sound file and only with evidence. `scripts/match.py` and every
natural-link object use `/Gy`, which puts each function in its own 16-aligned section. The original ENG3 sound
functions follow each other without alignment (`0xae00`, `0xaf65`, `0xb059`, ...). Compiled `/Od /DENGINE3` without
`/Gy`, `src/eng1/sound_od.c` gives one 9,343-byte section that equals original `0xae00..0xd27f` in every byte outside
its relocation fields, with an original base fixup at exactly each absolute field.

`scripts/sound_section.py` admits that one module, file and flag set through the plan key
`"code_sections": "one-section-without-gy-v1"` and repeats this evidence on every build; any other request refuses.
The exception changes no acceptance rule: a function still needs all its linked bytes equal at its original address.
Another unit needs a new owner decision.

## Owner rulings for the whole-module links (2026-12-25)

A function counts as exact through a link only when a fresh link of the module reproduces its original bytes at its
original address. The rulings below only allow inputs of that link; none of them accepts a function.

- **HERCULES.EXE:** library-order hints for LINK; exact link settings where original evidence shows them (precompiled
  header, default folding, `/Gy` per file); `/FORCE:MULTIPLE` only for the duplicate `new` and `delete`; one switched-off
  debug line in `0x9740` as a documented placeholder.
- **ENG3.DLL:** the library-order hints only (floating-point support). No other force option or setting is covered.
- **Unused variables in ENG3.DLL and ENG1.DLL:** the rule already used for TITLE.DLL and HERCULES.EXE. A range may be
  declared as a documented unused variable only if nothing in the module refers to it and alignment cannot explain it.
  Each declaration states its address, size and evidence. ENG3 `0x3fab8` is the empty text of a removed call, not a
  variable, and is not declared.

Anything wider needs a new ruling.
