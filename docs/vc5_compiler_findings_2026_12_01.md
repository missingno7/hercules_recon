# VC5 RTM compiler findings, 2026-12-01 (campaign m)

Compact rules measured on the pinned VC5 RTM compiler (C/C++ 11.00.7022, C2 SHA-256 6d1406af...) by campaign m
lanes m3 (cross-version invariants), m6 (scheduling, scratch state, inlining, TU context) and m1 (live ranges and
register allocation). Each rule rests on controlled probes plus independent holdouts; probe sources, traces and
receipts are lane scratch and are not acceptance evidence. Mafia-RE (VC6 SP5, pinned 5c79306, no license) was read
for method only; no VC6 addresses, offsets or code were transplanted. These rules guide source hypotheses; they grant
no acceptance.

## Part 1: cross-version invariants (m3)

**Result:** the shared BSS hash transfers, but “definition order”, raw COFF names,
unconditional sibling-scope reuse, and universal `/Yu` ownership shortcuts do not.
183/250 research compiler calls, 0 gate calls, 0 accepted rows/bytes. No canonical
source, registry, compiler or original game module was changed or executed.

Target: Microsoft C/C++ 11.00.7022, RTM C2 SHA-256
`6d1406af5f62647347cfa7175cd7e108b838d6841a546396f29252198a14d73d`;
ordinary `/nologo /c /Gy /O2 /FAs`, with named PCH switches only in PCH experiments.
CL/C1/C1XX hashes, commands and input hashes are in `observations.json`
and `provenance.json`. No VC6 addresses, offsets or source code
were transplanted. Mafia-RE was read at `5c79306094f64b4953884218248adb47bd183eb6`.

“Established” means already supported on RTM and deliberately not rediscovered.
“Refined” means a previously open transfer or boundary now has RTM observations.
“Refuted” applies to the stated generalization, not to the external project's
specific observation. New storage/frame/PCH holdouts are separate **synthetic**
functions; they are compiler tests, not evidence of Hercules' original source.
The shared allocator receipts additionally cover two actual Hercules functions.

| Mechanism | RTM verdict | Trigger → effect; evidence and limit |
|---|---|---|
| BSS bucket hash | **Established** | For an eligible uninitialized key, `h=(4*h+(h>>4)+c)&0xffffffff`, bucket `(h^(h>>16))&1023`; traverse buckets ascending. Hercules `symbol_order.py` and October compiler findings already establish this. No hash rediscovery. Key spelling and collision rank require the rows below. |
| Optimized stack-frame allocation | **Refined** | Escaped function-scope arrays/records in the tested 72–140-byte ordinary layouts occupy increasing-size homes from low to high address, independent of declaration/use reversal. F1, two holdouts. This is not a universal frame algorithm or an internal density-sort proof. |
| Slot reference weighting | **Established** | A memory touch raises a home's weight; a same-size node overtakes strictly lighter predecessors, retaining current order on equal weights. Thus first-to-weight-two can win a final tie. RTM `velocity_o/s2/rule.md` §6 records `n,p,p,n` versus `n,p,n,p` in `eng1_204c0`; Blood RA-11 / Blupi ALLOC-03 describe the wider mechanism. Colour priority is a different quantity. No duplicate probe. |
| Slot reuse by liveness | **Refined** | Two spilled scalars with disjoint real live ranges can share one function-scope home; keeping the first live through the second definition requires two homes. F2 and branch/loop holdouts. Lexical buffer lifetimes add a separate restriction and size heuristic: sibling 16→28/32-byte objects share/grow a home; 16→36 do not, even in disjoint switch arms. F3. Braces alone do not guarantee reuse. |
| Live-range IDs / freelist | **Refined, coordinated with m1** | Freeing a descriptor pushes it onto a LIFO list; creation pops its descriptor and ID before spending a fresh increasing ID. m1 probe plus `eng1_35d70` and `eng3_22790`: 190 creation and 112 free predictions, zero failures; observer payloads and references unchanged. Exact priority/rank ties insert the newcomer first (130 queue checks). These receipts do not establish all split/interner ordering or the complete initial bucket walk. M1. |
| Colouring priority | **Established** | Order by descending signed priority, then descending unsigned reverse-definition stamp; choose the first allowed colour with minimum signed cost. RTM order observed: EAX, ECX, EDX, ESI, EDI, EBX, EBP. Calls, affinities and interference constrain the choice. `velocity_o/s2/rule.md` §§1–2 already establishes it; M1 adds 78 selection checks across probe/two native holdouts. Source declarations and raw frequency are not the queue key. |
| Scheduling tie-breakers | **Established; m6 ownership** | Ready queue: descending effective priority, then ascending node ID. Readiness, issue cycle and resource availability can prevent the first queued node issuing. RTM `velocity_o/s1/rule.md`: 1,959 ready-queue sorts, two native regions in TITLE 0x164b0 and controlled holdouts. No duplicate scheduler tracer or universal source-statement ordering rule. |
| First declaration vs definition | **Refined** | Within a BSS collision, the later **first declaration** comes first. Reversing definitions is inert after externs; reversing externs swaps offsets; repeating an extern is inert. S1: scalar discovery, record and byte-buffer holdouts. The current `symbol_order.py` “definition order” wording is too strong; review-only wording diff supplied. |
| C vs C++ symbol handling | **Refined** | Ordinary file statics and plain C++ globals hash the source identifier, even when COFF spells `_name$S…` or `?name@@…`. S2: C/C++ controls and independent writer/reader holdouts. C tentative external objects and C-linkage C++ objects are COFF communals here, not allocated object BSS homes; no new LINK-placement claim. Namespace members were not tested. |
| Explicit zero vs uninitialized | **Established; interaction refined** | Explicit-zero objects bypass the uninitialized walk and follow it in definition order. Prior extern order does not determine the zero run. S1/S5 also show an uninitialized peer preceding a zero object in the same hash bucket. Base rule already in October RTM findings; only declaration-rank interaction was open. No extension to partial/nonzero initializers. |
| Static class data members | **Refined** | Hash the full decorated member identity, including owner/type. Within a collision, declaration order **inside the class** determines rank; reversing out-of-class definitions does not. S3: scalar discovery, record and buffer holdouts. Explicit-zero members and namespaces are outside this collision test. |
| Function-local statics | **Refined** | Uninitialized objects hash the decorated C++ identity, not the bare local name or the entire RTM COFF wrapper. For `_?alpha@?1??tally@@YAHH@Z@4HA$S168`, the key is `?alpha@?1??tally@@YAHH@Z@4HA`. Remove exactly the compiler-added underscore/suffix, preserving source underscores. S4: tally/update/buffer holdouts; declaration reversal changes `$S` but not noncolliding home order. Explicit zero instead follows definitions. Dynamic guards were already established by Hercules r2/N4. |
| Ordinary deferred function emission | **Established** | Static/inline bodies needed out of line follow their first compiling user; external definitions start ready. Binary address order does not recover source order of deferred helpers. Blupi LAY-04 / `scratch/w-emitorder/REPORT.md` already includes native RTM matrix confirmation, including callback and class-static cases. No repeat probe. |
| PCH deferred header emission | **Refined** | `/YX` moves tested header initializer/outline helper emission behind source bodies. Header inline bodies **before** the item delay it; bodies after it, declarations and comments do not move the initializer in these controls. Source-only unused inline/static bodies advance it even though no body is emitted. P1/P2, linear discovery plus branch/loop holdouts. Exact byte-budget formula and every deferred item's threshold remain unproved. |
| “A `/Yu` object never owns header static initialization” | **Refuted as a general RTM transfer** | Explicit `/Yc`→`/Yu` retains the tested object, CRT registration and initializer bodies for an external object, class static and internal array. An on-disk `#error` header is successfully skipped while the same PCH bytes are read: P3. This refutes universal omission, not Mafia-RE's particular LS3DF ownership result. |

## Focused evidence

All labels resolve into `observations.json` and frozen inputs
under `probes/<label>/`. `audit.json` records 277 checks with zero
failures; the audit script was lane scratch.

| Ref | Discovery → two independent holdouts; measured prediction |
|---|---|
| S1 | `storage_probe_*` → `storage_holdout_record_*`, `storage_holdout_bytes_*`: colliding `store14/20`, `store15/21`, `store16/22`. Baseline/definition reversal/repeated extern: later-declared object at 0; extern reversal swaps it. Sizes 4/8/8. |
| S2 | `symbol_mode_*` → `mode_holdout_writer_*`, `mode_holdout_reader_*`: writer order owner/level/cache/active, reader scratch/width/stride/window, identical across C static, C++ static and C++ external BSS. Communals recorded separately. |
| S3 | `member_probe_*` → `member_holdout_member_*`, `member_holdout_array_*` discriminate decorated from bare keys. `member_collision_{probe,holdout_record,holdout_buffer}_*`: `entry14/20` collide at buckets 699/124/446; reversing class declarations swaps homes, definitions do not. |
| S4 | `local_probe_*` → `local_holdout_update_*`, `local_holdout_buffer_*`: 6/6 uninitialized orders follow decorated identity; hashing whole COFF names predicts the wrong order in all six. Three explicit-zero controls follow declarations/definitions instead. |
| S5 | `zero_interaction_{probe,holdout1,holdout2}_*`: zero definitions a→b yield offsets 0/4 with either extern order; making b uninitialized yields b=0,a=4. S1's record/buffer zero controls cover non-scalar storage. |
| F1 | `frame_probe_*` → `frame_holdout_record_*`, `frame_holdout_dispatch_*`: 12 declaration/use/overlap controls. Compiler listing coordinates for 12/28/60-byte buffers: -100/-88/-60. These coordinates are not literal EBP operands in an `/Oy` body. |
| F2 | `scalar_life_probe_*` → `scalar_live_parameter_holdout_branch_*`, `scalar_live_parameter_holdout_loop_*`: disjoint first/second = -4/-4; overlap = -8/-4. Holding parameter n live prevents a spare caller home obscuring the comparison. |
| F3 | `reuse_{probe,holdout_record,holdout_switch}_*`: function-scope 16+32 buffers = -48/-32, sibling scope = -32/-32. With 36 instead: both scopes -52/-36. Consistent with the SP3 half-size reuse boundary; not a model of arbitrary multislot packing. |
| P1 | `pch_volume_{probe,holdout_branch,holdout_loop}_*`: fresh `/YX` initializer after 15/11/8 source functions; add 24 header inline bodies before it → after 32(end)/24/18; place them after it → unchanged. Plain controls emit before the first source function. Plain vs `/YX` controls retain every common function's complete bytes and ordered symbolic relocations. |
| P2 | `pch_source_{probe,holdout_branch,holdout_loop}_*`: adding one unused 24-call inline/static function advances initialization to after 6/5/4 source functions; declarations/comments retain 15/11/8. The unused helper has no emitted function contribution. |
| P3 | `pch_linkage_{probe,holdout_class,holdout_internal}_{yc,yu,yu_skip_control}`: all three using objects contain the corresponding object and initializer. PCH SHA before/after is equal and nonnull; the frozen included input of each skip control contains `#error`. Nine repeated calls refreshed included-input provenance, counted in 183. |
| M1 | Frozen `coordination_inputs`: `m1_probes.json`, `m1_holdout_panel.json`, `m1_holdout_track.json`, observer source and capture/replay command subset. Selectors `_probe*`, `_eng1_35d70`, `_eng3_22790`; read-only observer equality in all three. No additional m3 compiler calls charged for referenced m1 work. |

## Limits, negatives and handoff

The knowledge audit preceded builds: Blood LOC-03/07, RA-07/11–15, CTX-06/11–13;
Blupi ALLOC-01/02/03/10/11/12/15, LOC-01, LAY-04; Hercules October findings,
velocity_o/s1+s2 and r2/N1–N7. Exact read hashes/commits are in provenance.json.
Mafia bsshash/vc6probe/variants/autopch/editscope supplied methods only: isolate
one source factor, inspect slots and symbolic references, check entire affected
objects, and distinguish PCH creation/use. Our probe implementations are original.

Negative/inconclusive results: sibling buffers 12→28→60 do **not** all coalesce;
dead incoming parameter homes obscure the first scalar holdouts; ten array-only
120–140-byte density controls retain size order and do not establish or refute
the SP3 internal >128-byte density sort. `/YX` cross-file reuse attempts changed
PCH bytes: that alone does not distinguish reuse from recreation. No reuse-count
or numerical PCH-budget formula is adopted. Complete split/interner/ID traversal
ordering remains with m1; scheduler extensions remain with m6.

First unproved extension: exact RTM large-frame density/restart conditions; final
array offsets cannot identify the internal sorter. This is outside the bounded
packing rules above. No optional tracing wave is required for these findings.

Review-only `symbol_order_wording.diff` passes
`git apply --check` and changes documentation only; it is **not applied**.
No register/stage/promotion package is appropriate for compiler-only results.
Generated objects, PCH files and full listings are discarded after the focused
receipt; frozen C/C++ inputs, summaries and reproduction scripts remain.

## Part 2: scheduling, scratch state, inlining and TU context (m6)

## Measured rules and limits

1. **Ready instructions: descending effective priority, then ascending ordinal.**
   This calibrates the established s1 rule, not a new scheduler algorithm. The call
   holdout has 13 adjacent priority ties; the loop holdout has two. Both have zero
   queue-order failures. Full TITLE, movie and track traces likewise have zero
   queue-sort failures. Eligibility/latency/resource rules still apply: first in
   the sorted queue is not necessarily ready to issue. `probes.py`, per-run
   `schedule.json`, and `title_reload_tie.json` retain the focused measurements.

2. **Scratch rotation resets before each function's local allocation; generated
   symbol numbering persists.** Moving a one-scratch predecessor or reversing TU
   function order leaves the probe, byte-store holdout and call holdout completely
   byte/relocation-identical, with identical scratch choices (six paired checks).
   The RTM reset store is at `0x42a15e`; the observation at `0x42a168` always sees
   cursor `0x496418` (EAX). `rotor_audit.json` has 103 reset observations. Function
   entry can still observe the previous cursor before this reset. Existing s2
   preferred-choice/fallback rules remain in force; this does not model spills.
   `context.json` separately observes monotonically allocated generated IDs across
   functions. Source reordering also changes frontend IDs, so these controls do
   not isolate a fixed-IL causal inline-history effect.

3. **Inline eligibility and size budget are separate.** Under `/Ob1`, the plain
   out-of-class member and ordinary function stay calls; the template member and
   explicit inline expand. Independent Pair-selector and Cursor-next template
   holdouts also expand. `/Ob2` additionally admits ordinary bodies; `/Ob0` calls
   all six. This corroborates N1, without proposing new game helpers or flags.

4. **RTM inline arithmetic:** root budget = `clamp(2*IL_size,1000,35000)`.
   After earlier eligibility gates, reject if accumulated size exceeds 35000;
   otherwise a callee fits if `size <= remaining` OR `size <= 40`. Sizes above 40
   debit the remaining budget. Nested traversal receives remaining budget divided
   by remaining sites, with signed truncation toward zero. RTM sites: root
   `0x40f3ab..0x40f411`, size gate `0x41148e..0x4114d1`, divide `0x411183`.
   `inline_audit.json` predicts 79/79 roots, 184/184 size decisions and 80/80 nested
   divisions. Independent linear/store holdouts yield 960->1920 and 1674->3348;
   bounded cap probe yields 18854->35000. These are IL units, not machine bytes.
   `models.py` implements only this arithmetic, not full inlining or a lexical
   source-size estimator. `/Ob` alternatives were synthetic diagnostics only.

5. **Common source tails may be duplicated; source statement count does not
   predict the boundary.** A common `finish(p)` after real branch prefixes emits
   two calls in the call/store/loop families, whether written once or in both
   arms. In the constant-store family, zero/one stores yield two calls and two
   stores yield one. Independent add/copy/byte/parameter-store holdouts refute a
   statement-count threshold: one add-store already shares, whereas two parameter
   stores still duplicate and three share. All are real differing branch prefixes,
   without redundant conditions or identical-arm steering. No universal byte or
   tuple cost threshold is claimed. The common join/arm controls do not establish
   the stronger constant-hoisting-before-final-tail-merging pass-order claim.

6. **Context predictions are conditional on measured IDs and fixed topology.**
   Blupi's RTM folded-symbol comparator/window model predicts 664/664 paired
   comparisons over independent arithmetic, byte-index and shifted-expression
   holdouts, including changed outcomes; every paired occurrence must agree.
   `context_audit.json` records zero unpaired comparisons in that controlled set.
   Declaration-only diagnostic padding is never proposed source. The model does
   not predict changed topology, full function bytes, or lexical declaration cost.

7. **Physical include context matters even without declarations.** Pasted API
   text versus the identical included text differs. Empty-header controls show
   that a first physical include changes IDs and some bytes; including the same
   file twice adds no further effect; a second distinct/nested file adds another.
   `#line` filename/number changes are byte-inert in these controls. The first root
   parameters shift by two for the first empty include; both later holdout
   functions shift by one. Thus it is not a uniform whole-TU +1 rule or a recovered
   C1 file-table algorithm. An empty include after the functions leaves their own
   IDs and bytes unchanged but raises the generated-ID seed by one. Real
   `string.h` before/after controls separate earlier frontend IDs from the final
   generated seed; header content can produce nonuniform shifts. No empty or
   arbitrary header is proposed for Hercules.


## Part 3: live-range history and register allocation (m1)

## Validated mechanisms

The controlled corpora are `probes.c` and `probes_extra.c`. The final independent
holdouts are `_eng1_35590` (1184 native bytes, full
`src/eng1/status_panel_32b10.c` context) and `_eng3_204c0` (560 native bytes, full
`src/eng3/track_unit_20010.cpp` context), selected after freezing the models.
Earlier checks of `_eng1_35d70` and `_eng3_22790` are also retained, but are not
needed as the independent validation of later spill-guard refinements.
Individual snapshots are summarized and
audited in `receipts/`; `validation.json` gives the aggregate. All whole-unit
ordinary/capture/replay controls pass, including functions outside the selected
trace. This proves observer neutrality at the measured function-byte and ordered
relocation boundary, not linked-image or gameplay equivalence.

| Trigger → predicted effect | RTM mechanism | Probe / two-holdout result |
|---|---|---|
| Empty free list → create descriptor with current high-water ID; increment the counter | Constructor `41d50c`, new ID write `41d53b`, completion `41d597`; counter `4998b0` | 414 exact creation, counter and list predictions across the two corpora and four game checks |
| Nonempty free list → pop the most recently freed descriptor, preserving its old ID; do not increment the counter | Head `4999c0`, link `+2c`, ID `+1c`; pop `41d5a3` | 24 observed corpus reuses, 48 early game reuses, 69 final holdout reuses; all exact pointer/ID/list/counter predictions |
| Free a descriptor → zero its 17 dwords, preserve ID, push it onto the LIFO list | `42f69f`; clear `42f6e0`, push `42f6ef`, restore ID `42f6f8` | 260 exact destructor/list predictions; no descriptor field other than ID/link survives |
| Start allocator for another function → reset ID to 1 and free head to zero | Writes `41fc5f..41fc70`, observed at `41fc75` | Every selected function reset agrees; frontend operand IDs remain a separate domain |
| Insert a range into colouring queue → descending signed priority, then descending unsigned definition stamp | `432156`, priority `+0c`, stamp `+40` | 289 queue predictions, zero failures; equal-priority a/b controls reverse with definition order, not declaration order |
| Given neighbour ranges and preferences → add eligible positive-benefit neighbours' preference weights, add `100*benefit` for a neighbour with one allowed register, subtract the range's own preferences; choose minimum signed cost, first allowed entry on a tie | `4308f1`, costs `4999d8`; integer order EAX, ECX, EDX, ESI, EDI, EBX, EBP; bind `430a7a` | 154 independently predicted cost arrays and choices, zero failures; a/b across-call controls choose ESI/EDI at equal priority 18 and stamps 10/9 |
| A chosen register interferes with an uncoloured neighbour → remove that register from the neighbour's allowed set | Before/after `430bdb/430be7` | 818 exact allowed-set transformations; empty sets enter additional split/rebuild handling |
| A rebuild creates a child on the measured `434e40` path → child receives the parent's definition stamp | Before/after `434e45/434e4d` | 4 probe and 57 game copies, all 61 exact |
| Local temporary with usable preference → take it without advancing the three-register cursor; otherwise scan EAX/ECX/EDX circularly, skipping owners and frontend-ID reservations; then general fallback | `42f35f`, preferred `42f4ac`, bind `42f660`; cursor `499898` | 146 predicted register/cursor pairs, zero failures, including preferred, rotating and fallback paths |
| Code-generation scratch request → scan after last index among already-used, non-live registers; byte requests also exclude registers above EBX; observed fallback scans the ordinary table | Picker `429d71`; last index `492a84`, length `492a88`, table `496418`, descriptor-used flag `492fd5 + 80*r` | 505 exact register/last-index predictions including fallback; 226 choices in the final two holdouts |
| Start code-generation block → set scratch last index to `n-1` | `42a51c` | 282 exact resets; this cursor is distinct from `499898` and does not inherit the function temporary rotor |
| Early low-reference range with nonpositive benefit → spill/drop on the measured path; later spill guard with equal first/last block or zero span flag → direct spill | Early `431f0d/431ec4 → 436ebb`; later `42af53 → 436ebb` | 59 exact dispatch predictions: 15 corpus, 27 early game checks, 17 final holdouts; benefit, priority and reference count are separate fields |

Scope/counterexamples:

- A rebuild does **not** universally create one child per group member. The
  controlled and held-out traces contain zero, one and several children per
  parent. On the observed child-construction path, parent IDs are nondecreasing
  within a rebuild and IDs are consumed from the LIFO free list. Other paths
  create additional children. The SP3 shortcut must not be used as a complete
  RTM region-splitting model.
- Full priority+stamp ties insert before existing equal entries in the inspected
  RTM code and seven game insertions, including both final holdouts. The controlled corpora did not
  generate that full tie (`probes_keys.c` is a recorded negative); this final
  tie detail is **observed/static**, not independently probe-plus-two-holdout
  validated. Physical-register cost ties are validated separately above.
- The scratch routine also has a second pass starting at index zero. That pass
  was statically decoded but was not selected in these probes/holdouts. The
  independently predicted used-circular and fallback paths are validated; the
  second pass remains unvalidated dynamically.
- The complete interference-construction routine `42fc37`, every operand benefit
  case, all split profitability, rematerialization and every stamp-copy site are
  not modeled. No claim is made to invert native code into unique original
  priorities or source. The s2 weighted priority rule remains the existing
  authority for its measured scope.
- The other arm of the late spill guard leads toward a single split, but the
  controlled and held-out dispatch checks above exercise direct spills. That
  alternative is statically decoded, not a dynamically validated profitability
  rule.

