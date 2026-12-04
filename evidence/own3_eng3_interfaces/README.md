# OWN3 ENG3 interface cells

STATUS: partial. Base main6292df7910068b3d91d6b5de24a6a6e6ae0583d5.

The four assigned unresolved names identify three ENG3-local loader-zero pointer
cells, not unresolved external engine storage. Existing accepted source definitions
already own each four-byte cell. The selection lacked four spelling aliases.
`owners.json` names the existing owner profiles and independent binding witnesses;
`accesses.json` contains all345 direct cell operands, HIGHLOW inventory, scans of
the other three PC modules and the conditional EXE allocator owner-slot chain.
No original host module was loaded or started; fixtures emulate individual functions.

- 0x42540: `_g_2d320` and `_g_normal_actor_pool` -> `_g_eng3_actor_42540`.
  Allocation1a34d passes its address; normal actors have stride0x134 and kind WORD+2e.
  EXE4570 reads/writes the owner slot, EXE4750 can clear it through payload-4.
- 0x40b8c: `_g_configuration_dword_71370` -> `_g_eng3_game_40b8c`.
  Selector1da49/1da69 copies NasMetrics+1c; per-kind records hold three actor callbacks.
  Complete table extents remain provisional beyond the77/74/74 observed prefixes.
- 0x41448: `_g_dispatch_frame_current_71ec4` -> `_g_eng3_frame_41448`.
  Current-frame cell, distinct from base cell4144c; allocation4110 bytes gives two
  frames of stride2088. Ordering table begins+88 and contains800 DWORDs.
  Complete environment member semantics remain provisional.

No containing aggregate is evidenced across these cells. Existing scalar owner
bindings are reused; `complete-owner-member-v1` would require inventing an aggregate.
The lane uses `binding_rename.expected_contribution` for fresh selected-unit checks.
Canonical sources and recovery.json remain byte-identical; no repin or acceptance.

`config/eng3/sources.json` adds only the four aliases. `config/eng3/link_plan.json`
reconciles the stale117 objects to the existing configured122; no new source choice.
The diagnostic link reaches LINK with226 unresolved (previous230), all four assigned
names gone, and the existing duplicate `_dispatch_local_02cb0` retained.

Protection:11 complete adapted units retain every instruction/data byte and reviewed
relocation targets.105 accepted RAW/relocated rows freshly pass;11 affected legacy
linked rows also pass (all43 TITLE linked rows checked, with43 existing normalized
whole-image provenance drifts). The237 shared-source rows are enumerated explicitly.
Consistency passes: zero new problems, zero accepted address disagreement;23 old
debts disappear. Source coverage, data ownership and acceptance remain distinct.

Classes:21 VERIFIED_BEHAVIOURAL /18 UNSUPPORTED /0 STRICT /0 PROVISIONAL /
0 DISCREPANT.45 finite cases per compiler,90 successful native/candidate comparisons.
Five fixture-only declaration adaptations preserve the exact entry bodies while
preventing modern sibling inlining across explicit recording boundaries. Other
fixtures use unmodified canonical units. See `fixtures.json` and the frozen specs.
Four client identities are selected providers absent from recovery.json;14 other
clients still need precise fixture domains/reference maps or modern helper closure.
Unsupported fixture execution is not evidence of a source discrepancy.

First blocker: complete pointee ownership is still provisional; affected remaining
functions need individually reviewed fixture/ABI closure. Recorded RECONSTRUCTED
link maps can contain invalid implied RVAs (e.g.16c40 camera aliases and250f0 HUD
references). They must not be used as identities or repaired by guessed bindings.

Compiler calls:2035 including exploratory failures, protective owner builds,
consistency and linked-module replay; exact accounting is in compiler_accounting.json.
The package has base_inputs for both existing config write targets, no ledger writes,
and only config/evidence copies. Pinned text is LF. No commits and no main/other-lane
writes. No scratch clone rehearsal: pkglib rebase preflight is the package gate used.
