# TITLE owner lane: partial recovery, finite behavior qualified

Base: `6292df7910068b3d91d6b5de24a6a6e6ae0583d5`. Canonical source,
configuration, recovery rows and existing evidence are unchanged. No acceptance
or owner-recovery credit is requested.

`TITLE:29128` is the empty prefix of a path, rather than a demonstrated writable
loader buffer. The original has 40 pushed-address references and one data
pointer, at `26110`. The complete HIGHLOW/raw-field audit is in
`access_audit.json`; every field is accounted for. TITLE `c1f0` copies the host
interface to `2bb40`. The async/sync wrappers (`c2a0`, `c3f0`) reach EXE `3d90`
and `3b50`. Their original formatting sites pass prefix/suffix to `sprintf`
with `%s%s` at EXE `36024`. The engine-select route (`c3d0` -> host `4040` ->
`5cd0`) also formats that pair. The `c280` route reaches the host no-op zero
callback. No audited consumer writes through this prefix.

The first NUL byte is semantically supported; its allocation extent and relation
to adjacent objects are not. `extent_control.json` records a fresh pinned VC5
control: changing only `char g_29128[4]` to `[1]` leaves all five complete function
contributions and ordered relocations identical, including the linked no-op peer
`title.016e0`. The BSS section sizes change from 60 to 57, which does not establish
the original unpadded allocation. Neither spelling receives owner credit.

`TITLE:29f98` has 19 direct DWORD reads and no population store in the relocation
audit. These test zero/nonzero; original signedness, declaration and enclosing
ownership remain unresolved. The independent entry decode finds the `d910`
read omitted by the supplemental linear decode. Three further uses (`5dcd`,
`5edf`, `5f54`) are immediate comparisons against the end of the process pool,
not reads of the flag. The census edges from `05db0`, `05e90`, `05f10` therefore
do not establish a dependency on that scalar. The pool itself is cleared for
`0x180` bytes at `5da4` and iterated with `0x18` stride: 16 records beginning
at `29e18`, ending numerically at `29f98`. This does not turn the adjacent scalar
into a pool member or prove a larger aggregate.

The existing complete-owner member profile requires an independently evidenced
complete extent and member layout. Neither owner supplies that evidence, so no
guessed structure, member macro, binding rename or repin was published.
`member_storage.py`, `member_compare.py`, `binding_rename.py`, `repin.py` and the
pk19 owner evidence were inspected; their acceptance conditions remain intact.

All 17 directly listed functions receive `VERIFIED_BEHAVIOURAL` for the precise
finite domains in `classes.json`: 270 checks, 135 native/source cases per
compiler, with 30 fresh final compiler calls. Sequence startup includes real
same-unit creation and animation helpers, modeled allocation backing and ordered
external effects. Menu startup and normal/alternate warm behavior are tested.
Password coverage is its phase-zero fade under three pause values, with seven
actor buffers; its startup/prefix load is excluded. Scheduler coverage includes
first/middle/last allocation, exhaustion, wake success/failure, head/interior
unlink and an outside pointer. Sprite coverage includes pause values, tick
parity, WORD timers and real slot cleanup, including modern inlining.

The real no-op `title.016e0` executes in scheduler cases. A variadic printf hook
is deliberately unnecessary here: the original diagnostic callee consumes no
arguments. Interpreting its format's missing third argument would measure a
fictional printing implementation and unconsumed stack data.

`protection.json` rechecks all 17 complete masked contributions, recorded masked
hashes, implied maps and source pins with fresh VC5 objects. Those diagnostics
retain their original proof category. No existing acceptance input changed,
so there are no affected RAW/RELOCATED/linked rows and no new consistency problem
is introduced by changed inputs. `consistency.json` explicitly records input
identity preservation, not a new whole-image consistency run or repayment of
old debt. Full regression was excluded by the worker contract.

Total compiler calls: **85**, including failed fixture preparations and
superseded controls; the complete command-derived breakdown is in `review.json`.
No command exceeded five minutes, original host startup was never executed,
and no external dependency was added. No rehearsal clone was created. The
package preflight receipt is retained under `work/ownt/package_preflight.json`.

First blocker: no extent-bearing access distinguishes the empty prefix's
allocation, and no independent population/aggregate witness establishes the
`29f98` owner. The next useful evidence must distinguish those layout hypotheses;
more section-image bytes or repeat consumer matching cannot do so.
