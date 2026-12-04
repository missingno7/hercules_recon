# ENG1 owner constraints, base 6292df7

This lane remains **partial**. No production source, configuration, binding
registry, or recovery row changed. The evidence supports physical scalar views;
it does not distinguish an original aggregate from adjacent allocations. A new
`complete-owner-member-v1` binding would require an independently bounded
complete owner, so no member layout, field padding, alias, or capacity was invented.
`binding_rename.py` and `repin.py` consequently have no source change to publish.

| Root | Observed view | Native witnesses | Remaining owner question |
|---|---|---|---|
| 72110 | DWORD flag, 49 accesses | 15302 writes, 1679e tests | Original allocation bounds/grouping |
| 71370 | DWORD callback-table pointer, 77 memory accesses | 28190 loads row+1c; 281a9 stores; 1f08 reads | Pointer cell bounds/grouping; callback-table extents/dispatch identities separately |
| 7139c | DWORD callback-table pointer, 43 accesses | 281cb loads row+2c; 281fd stores; fbf2 reads | Same distinction; alternate callback stride8 |
| 72108 | WORD mode, 69 accesses | 15522 stores10; 19176/19190 store19; 12117 reads | Original bounds/grouping; handler index domain is not a table extent proof |
| 73484 | DWORD command cursor, 78 accesses | 2c6d load and 2c9b updated store | Cursor cell versus separately allocated backing/command shapes |
| 6ef90 | WORD counter plus DWORD over-read | 159a6 tests WORD, 159af increments WORD, 159b6 loads DWORD, 159bc masksffff | Two-byte logical cell versus four-byte allocation/over-read; do not infer a union |
| 72014 | DWORD flag, 18 accesses | 15308 clears; 461f4 reads | Allocation bounds/grouping |
| 7201c | DWORD mode, 30 accesses | 153e3 clears; 167a7 tests | Allocation bounds/grouping |
| 7216a | WORD value, 7 accesses | 155af writes; 1614e reads | Allocation bounds/grouping |
| 72194 | WORD value, 12 accesses | 12000 writes; 12311 reads | Allocation bounds/grouping |

`native_accesses.json` contains 397 primary operand observations and the adjacent
access inventory. Every original HIGHLOW target in the four audited windows is
accounted for, including code recovered by re-decoding ledger entries after the
linear database lost instruction alignment. There are zero uncovered code fixups.
All instruction bytes/hashes come afresh from the PE. This is a direct-reference
inventory, not an exhaustive symbolic proof of computed/adjacent-base aliases.

The requested roots have no indexed memory operands or address-taking operands.
The two immediate references to71370 are **exclusive bounds** in command functions
28300/28360 (comparisons28320/28380), not reads of the callback-pointer cell. The
native reset282e0 clears twenty pointer slots at71320. These two census edges
must not be treated as owner dependencies on71370. Indexed adjacent roots72040
(dispatch),72140 (counters),713e0 (action groups) remain separate alias/domain
obligations. No bulk operation in the audited windows establishes one aggregate
covering the assigned roots.

Configuration population is a scatter of individual stores, not a row memcpy.
The source row is72 bytes with eight records and one complete999 terminator at
68d30; the callback pointer values for all nine rows are recorded. Neither those
row extents nor the callback strides prove the receiving globals' allocation
boundaries. ENG1/ENG3/TITLE each import only KERNEL32 and export an engine entry,
not these data symbols. Their shared source names and equal preferred bases do
not establish cross-module storage identity. Module export/import lists and image
hashes are retained; indirect transfers through the runtime interface remain out
of scope.

`storage_checks.json` freshly compiles the three existing source data units with
VC5/O2 and checks all ten COMMON sizes plus independent native HIGHLOW/zero-tail
witnesses using `zero_storage`. Passing those checks establishes the existing
source cells and native zero initialization only. Every record explicitly rejects
complete-owner acceptance pending allocation evidence. Section availability and
the compiler's declared COMMON size are not owner recovery.

Six directly listed functions receive finite VERIFIED_BEHAVIOURAL classifications:
461f0 (54 cases),28300/28360 (19 combined),19160 (12),280f0 (256),16790 (36).
Each of the377 cases independently passes against the original under VC5 and
modern MSVC:754/754 comparisons. Fixtures observe full declared memory effects
and ordered modeled calls. They include signed WORD wrap, sprite wrap/threshold,
noncanonical nonzero flags, failed/partial/full command allocation, all256 signed
selector bytes, actor-root reload after callbacks and context-root reload after
dispatch. Real callback implementations, arbitrary aliases and untested pointer
shapes remain excluded. Configuration callback pointers are copied but not run.
No original host process was launched.

All other directly listed functions are represented once in `classes.json`, with
unresolved qualification or missing exact recovery-ID support stated explicitly.
No strict credit or new recovery acceptance is claimed. There are zero affected
accepted contributions because all production/compiler inputs and recovery.json
remain unchanged. The fresh consistency check passes with zero new problems and
zero accepted address disagreement; its23 repaid baseline debts are not changes
or credit attributable to this evidence-only lane.
