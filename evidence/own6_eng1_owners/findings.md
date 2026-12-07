# own6 findings

STATUS: PARTIAL. The31 physical owner/view records are established at their
measured footprints; exact original static allocation ends/grouping remain
unproved. There are no new matching acceptances and no guard removals.

- 71370 and7139c are DWORD callback-address cells, not actor-pool bases. Their
  only decoded direct writers are281a9 and281fd, selecting row+1c/+2c from
  the72-byte configuration rows. Consumers use12-/8-byte callback records.
- Counts/intervals/cursors in71370..713c8 are independent WORD views. The
  mutable cursors71374/713ac/713b8/713c4 must not become aliases of their
  initial configuration values. No encompassing control-block struct is inferred.
- 72860 has one Actor* owner; ClusterActor is a loaded-pointer consumer view.
  Allocation1f112, sweep274e0, initializer27520 and reload2584b establish
  the308-byte normal element view. Middle/alternate requests retain their
  original extra308 bytes without assigning that tail a guessed role.
- 5cee0 supplies81 operational records at stride20. Initial payloads/path
  references reproduce freshly. The DWORD+16 read at35a0 is retained. The
  exclusive state-scan bound5d544 does not prove a static allocation end.
- Fresh audit:1201 HIGHLOW fields in the assigned windows, zero uncovered code
  fixups. 28320/28380 reference71370 as the separate command table's end.
  Computed-alias closure is not claimed.
- 258e0 and25d00:72 finite cases each independently compared with original
  under VC5 and modern MSVC,144/144 passed. Cases cover pools, list flags,
  resource byte snapshots, removal order, wrapping and callback root/count and table-pointer writes.
- All44 direct clients are classified in classes.json, descending bytes:
  VERIFIED_BEHAVIOURAL2 / PROVISIONAL34 / UNSUPPORTED8 / STRICT0 /
  DISCREPANT0. Higher-byte clients retain their explicit state/callee/selector
  blockers rather than receiving credit for owner-only work.
- All1592 existing accepted functions passed fresh strict verification;
  all711 masked rows passed fresh verification. The14 section-image tests pass.

The three typed data-definition candidates, headers and precise configuration
adaptation proposal are in work/own6/package. Active data-source definitions
remain base bytes pending the integrator repin (1371 pins,417 accepted users).
No source/header containing existing function bodies was edited. No original
executable or DLL was launched as a process; finite original replay used Unicorn.

Checkpoint: PASS,16 deterministic routes, zero idle-baseline changes. Existing
Password7 stops at the22440 cluster-index guard; Password10 retains its TITLE
script-budget stop. TITLE endpoint routes retain their zero-tick results.
Provider provenance:2411 equal active providers, zero failures.
Compiler calls:635 wrapper-recorded VC5 plus4 modern-MSVC fixture calls;
port MSBuild invocations were serial and are accounted separately.
Full results are in validation.json.

Automatic approval review rejected recursive scratch cleanup as blocked by
policy, including the bounded compiler-events directory. No detailed reason
was supplied. Ignored build/output/trace paths remain in cleanup_pending.json.
