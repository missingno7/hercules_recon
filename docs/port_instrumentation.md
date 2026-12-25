# Port instrumentation

Some reconstructed functions carry checks the original game never had. They report a
read outside measured storage instead of performing it silently. The modern port
needs them. The historical build must not contain them, because VC5 then emits code
that the original does not have.

Owner ruling, 2026-12-24: such reconstruction-only instrumentation is excluded from the
historical VC5 build and retained in the port. It is a narrow exception to the rule of
one source without build modes (AGENTS.md).

## Rules

- `src/shared/port_diagnostics.h` is the only switch. `HERC_PORT_DIAGNOSTICS` is 0 under
  the pinned VC5 compiler (`_MSC_VER` 1100) and 1 everywhere else. A fixture that tests
  a check with VC5 passes `/DHERC_PORT_DIAGNOSTICS=1`.
- The gameplay access is written once, outside the switch. `HERC_PORT_INDEX(check, index)`
  passes the index of that access through the port's check, which returns it unchanged
  or reports. `HERC_PORT_ONLY(statement)` holds a check that computes nothing the game uses.
  `#if HERC_PORT_DIAGNOSTICS` encloses only check functions and their declarations, and has no `#else`.
- Accesses, arithmetic, control flow, evaluation order and side effects are the same in
  both builds. A check runs at the same point, with the same arguments and message, as before.
- A check stays in both builds when it stands for missing gameplay logic, unresolved
  semantics or a storage model that is not established.
- Leaving a check out proves nothing. The read stays unproven, with its entry in
  `config/eng1/incomplete.json` and in the port's read records, until it is resolved
  independently. Strict and playable read policies in the port are unchanged
  (`src/eng1/read_policy.h`, `port/README.md`).
- Other reconstruction-only instrumentation follows the same rules where it demonstrably
  interferes with matching. The scene notifications (`src/shared/scene_notify.h`) already
  compile to nothing under VC5.

`tests/test_port_instrumentation.py` checks the inventory, the form of each region and
that the historical objects do not refer to a diagnostic.

## Inventory

"Kind" says what the check precedes. The last column gives the original instructions that
perform the access without a check.

| Source | Function | Kind | Check | Original access |
|---|---|---|---|---|
| `src/eng1/actor_handlers_mid.c` | eng1_native_code_target_021f60, phase test | read | cluster group index outside the measured rows at 0x6fd00 | ENG1.DLL 0x22076 (index sign-extended at 0x2206b) |
| `src/eng1/actor_handlers_mid.c` | eng1_22440, nine reads of a group's phase, top or bottom | read | the same index range; two of the nine precede a call that only receives the pointer | ENG1.DLL 0x2262e, 0x22656, 0x228da, 0x22955, 0x22a87 |
| `src/eng1/actor_pipeline_255f0.cpp` | eng1_call_26040, later passes | read | group beyond the one measured kind-info row 0x6fee8, or beyond the pointer allocation 0x70d5c..0x70ed8 | ENG1.DLL 0x261cf, 0x261e3 |
| `src/eng1/control_unit_2c030.c` | eng1_native_dep_002d440, bounds row | read | z class outside -5..15 of the 128-byte owner 0x70e4c | ENG1.DLL 0x2d520, 0x2d527, 0x2d867, 0x2d86e |
| `src/eng1/control_unit_2c030.c` | eng1_native_dep_002d440, classifier row | read | row outside the 18 measured rows at 0x65678 | ENG1.DLL 0x2d669, 0x2d69e, 0x2d76a, 0x2d79f |
| `src/eng1/descriptor_resource_scan.c` | eng1_target_03910, both byte lists | read | byte lists terminated by 0xff whose allocation length is not known | ENG1.DLL 0x392d, 0x394a, 0x395a, 0x3976 |
| `src/eng1/setup_source.c` | dispatch_local_15090, descriptor | read | level outside the 12 rows at 0x5a690, subindex outside the measured child rows | ENG1.DLL 0x15425 |
| `src/eng1/setup_source.c` | dispatch_local_15090, category | read | level outside the 12 rows at 0x55278 | ENG1.DLL 0x15544 |
| `src/eng1/status_panel_32b10.c` | dispatch_local_32bd0 | read | row outside the 192 measured pairs at 0x5dd80 | ENG1.DLL 0x32d5c, 0x32d64, 0x32dbe, 0x32dc6 |
| `src/shared/resource_rebind.c` | resource_rebuild_blob, resource_select_group, resource_rebuild_group_rows | read and store | row index beyond the end of the reconstructed owner 0x70d5c..0x70ed8; every row inside it, including the ones that overlap later fields, is modelled and needs no check | ENG1.DLL 0x2074a, 0x20842, 0x20884, 0x208a2, 0x20948, 0x20950, 0x20954, 0x2095d |

## Checks that stay in both builds

| Source | Function | Reason |
|---|---|---|
| `src/eng1/camera_smoothing_26730.c` | eng1_call_26730 | The checks mark unresolved semantics: the level-6 equal-colour path depends on stack history that is not established, and the list lengths are bounded by measured prefixes of the pipeline storage. |
| `src/eng1/actor_pipeline_255f0.cpp` | eng1_call_26040, first pass | It precedes stores into rows beyond the one kind-info row whose storage is proven (0x260a0, 0x260a9). The storage model has to be settled first. |
| `src/eng1/actor_handlers_mid.c` | eng1_22440, group rows and actor writes | The checks precede stores into group rows (0x2268b, 0x226ce, 0x22711, 0x22755) and through actor pointers taken from unproven rows. |
| `src/eng1/query_20990.c`, `src/eng1/grid_query_20b50.c` | 20990, 20b50 | The coefficient rows before and after the owned data, and the group storage behind the measured rows, have no reconstructed owner. |
