# Lane v4 differential verification

## Result

The v3 inventory was absent, so `scripts/candidate_scan.py` derived the uncovered set from `recovery.json`, `evidence/behavior/`, root `scripts/*_differential.py`, and lane claims. It ranks by reconstructed function size and excludes the named campaign claims. At handoff the scan reports 147 RECONSTRUCTED rows, 256 behavior/script-covered rows, 63 eligible rows, and 826 claimed addresses.

This lane added 18 RECONSTRUCTED rows across 15 final receipts. All 53 recorded case executions passed; every final receipt has `first_divergence: null`. The table lists direct-entry cases per recovery row. For `exe.host_0cc50`, one of its two observed paths is the nested helper call from the `exe.host_0d420` CLUT case.

## Per-row results

### TITLE

| Recovery row / source | Cases and first divergence | Exact tested scope | Receipt |
| --- | --- | --- | --- |
| `title.title_0d910` — `src/title/u0cc90.c` | 4/4 pass; none. `state0_motion_table_index_20`, `state0_last_frame_wraps_to_state1`, `state2_audio_selector_boundary`, `negative_control_paused_state_has_no_tick_or_audio` | A synthetic 0x134-byte TitleObject; original file-backed TITLE `.data` including the real motion and sequence tables; loader-zero BSS. Covers the listed state-0/state-2 paths and paused negative control. Other uncalled helpers are traps. | [title opening receipt](receipts/title_opening_state.json) |
| `title.title_1c500` — `src/title/u197f0.c` | 2/2 pass; none. `case4_exit_sets_terminal_state_and_calls_slots_in_order`, `negative_control_state0_is_noop` | Terminal case-4 exit with a synthetic TitleProc/context, original TITLE `.data`, zero-filled BSS, and two callback pointers. Callback order is recorded; state-0 is the no-op negative control. | [title tally receipt](receipts/title_tally_exit.json) |
| `title.title_09c90` — `src/title/u09a40.c` | 3/3 pass; none. `state0_negative_control_no_change`, `state1_calls_option_setup_and_resets_sequence`, `state2_consumes_terminal_sequence_sentinel` | Original file-backed TITLE `.data` and zero-filled BSS, a synthetic TitleObject, and a recorded `title_054f0` stub. The state-2 case reads the real `g_25600` sequence at index 26 (value 1) and index 27 (terminal -1). Other option states are excluded. | [title options receipt](receipts/title_options_state.json) |

### HERCULES.EXE

| Recovery row / source | Cases and first divergence | Exact tested scope | Receipt |
| --- | --- | --- | --- |
| `exe.host_0d420` — `src/pc/host_raster_0c2e0.c` | 4/4 pass; none. Average, clipped-average, renderer-disabled negative control, and CLUT-through-dispatch cases. | Average-texel/CLUT paths with the original clip rectangle, zero-filled BSS, 320x240 destination initialized to 0x33, and texture index 6. The CLUT case initializes only row-0 entry 6 to 0x5a and reciprocal values `floor(2^30/n)` for n=1..16. | [raster receipt](receipts/host_raster_average_fill.json) |
| `exe.host_0cc50` — `src/pc/host_raster_0c2e0.c` | 2 observed paths pass; none. `direct_clut_trapezoid` and the nested `clut_trapezoid_through_dispatch` path. | Reconstructed CLUT helper body under the same texture, CLUT-row and reciprocal-table setup as the parent raster fixture. | [raster receipt](receipts/host_raster_average_fill.json) |
| `exe.host_0dd70` — `src/pc/host_raster_0c2e0.c` | 1/1 pass; none. `shaded_sprite_quad_fast_path` | Axis-aligned, unscaled-UV sprite fast path with helper stubs and call recording. This path returns before reading shade/blend table contents. | [raster receipt](receipts/host_raster_average_fill.json) |
| `exe.host_0e680` — `src/pc/host_raster_0c2e0.c` | 1/1 pass; none. `opaque_sprite_quad_fast_path` | Axis-aligned, unscaled-UV opaque sprite fast path with helper stubs and call recording. This path returns before reading shade/blend table contents. | [raster receipt](receipts/host_raster_average_fill.json) |
| `exe.host_037a0` — `src/pc/host_movie_player_03140.cpp` | 2/2 pass; none. `inactive_media_negative_control`, `busy_media_cancel` | Synthetic palette pointer, volume domain `{0x80}`, zero-filled movie-player/header globals, and the original `.rdata` constants at RVA 0x2e000 (1000.0f and -0.5f). Covers inactive return and busy cancellation with `host_03680` call recording; audio, timer, thread and multimedia paths are excluded. | [movie-player receipt](receipts/host_movie_player_early_return.json) |
| `exe.host_0a3f0` — `src/pc/host_gpu_0a3a0.c` | 3/3 pass; none. Callback 0, callback 1, and callback 0 then 2. | Finite arguments `tp={2}`, `abr={1}`, `x={704}`, `y={256}`. The original `host_zero_callback` RVA 0xa340 is stubbed with response-sequence and call-order recording. Covers low-page selection as the negative control and both high-page predicates, including short-circuit call counts. | [TPAGE receipt](receipts/host_tpage_callback.json) |

### ENG1

| Recovery row / source | Cases and first divergence | Exact tested scope | Receipt |
| --- | --- | --- | --- |
| `eng1.dispatch_local_32bd0` — `src/eng1/status_panel_32b10.c` | 4/4 pass; none. `unpaused_rate_steps`, `paused_rate_negative_control`, `countdown_zero_crossing`, `mode2_fade_and_coordinate_table` | Finite panel update/draw paths using original coordinate-table bytes and zero-filled global storage with explicit panel/context/frame pointers. Rectangle, sprite, finish and upload helpers are recorded stubs; renderer bodies are excluded. | [ENG1 panel receipt](receipts/eng1_status_panel_update.json) |
| `eng1.eng1_interpret_animation_triples` — `src/eng1/actor_unit_282e0.cpp` | 3/3 pass; none. `negative_toggle_then_positive_command`, `countdown_interpolation`, `negative_control_null_command` | Synthetic Actor and command stream: opcode -3 toggles render bit 0x10, then opcode 2 targets 8 for four ticks; a countdown interpolation path and null-command negative control are included. Random/helper opcodes are excluded and callees are recorded stubs. | [animation receipt](receipts/eng1_animation_triples.json) |
| `eng1.eng1_native_dep_002d440` — `src/eng1/control_unit_2c030.c` | 4/4 pass; none. Opcode 1 assignment, opcode 0 negative control, negative cursor clamp, opcode 2 direction selection. | One Actor and a two-record synthetic control stream with declared signed coordinates. Original classifier bytes and zero-filled globals are mapped; selected records do not read classifier/resource-group tables. Frame and sound callees are recorded stubs; RNG is excluded. | [control-record receipt](receipts/eng1_control_record_dispatch.json) |
| `eng1.20030` — `src/eng1/setup_dispatch.c` | 2/2 pass; none. `bounds_helper_failure_negative_control`, `overlapping_bounds_return_one` | Synthetic 12-byte Query2a170Bounds and Actor pointer. `actor_bounds_2a880` is stubbed; the positive response writes six short bounds through the helper output pointer. Tests helper failure and overlapping x/y intervals without the +/-2048 wrap adjustment. | [bounds receipt](receipts/eng1_bounds_overlap.json) |

### ENG3

| Recovery row / source | Cases and first divergence | Exact tested scope | Receipt |
| --- | --- | --- | --- |
| `eng3.eng3_15680` — `src/eng3/handlers_14190.cpp` | 3/3 pass; none. Idle, state-2 sidecar threshold, state-8 out-of-switch negative control. | Finite noninteraction/fallthrough paths for one Actor with profile 0; original loader-zero globals, an explicitly initialized kind-info sidecar offset, and a synthetic owner context. Selected helper calls are recorded stubs; no ENG1 module call or positive interaction branch is claimed. | [ENG3 fallthrough receipt](receipts/eng3_handler_fallthrough.json) |
| `eng3.eng3_0eeb0` — `src/eng3/handlers_0e020.cpp` | 3/3 pass; none. Idle vector/update, two-field frame-gate negative control, pending frame with profile mismatch. | Valid Actor/focus pointers, `unknown_dc=0`, state bits clear, and zero-filled globals. Vector/frame/follow-up helpers are recorded stubs; sine table, RNG and actor-spawn paths are excluded. | [ENG3 idle receipt](receipts/eng3_handler_idle.json) |
| `eng3.eng3_250f0` — `src/eng3/handlers_25040.c` | 4/4 pass; none. Active bar, paused negative control, mode-3 timer zero-crossing, changed cells/gauge. | Original HUD coordinate bytes at RVA 0x396e8 plus explicit context, HUD state, frame-list pointer and primitive buffer. Sprite, rectangle, finish and upload helpers are recorded stubs. | [ENG3 HUD receipt](receipts/eng3_hud_update.json) |
| `eng3.eng3_195d0` — `src/eng3/handlers_16240.cpp` | 2/2 pass; none. `mode2_negative_target_z_sets_render_bit_and_moves`, `state0_out_of_switch_negative_control` | Original file-backed .data and loader-zero BSS with three synthetic 0x134-byte Actors. State 2 with negative target z checks x/z movement and render bit 0x10; mode 0 is the negative control. Engine calls are recorded stubs; other switch states, vector difference, RNG, collision and actor creation are excluded. | [ENG3 mode-5 receipt](receipts/eng3_mode5_movement.json) |
| `eng3.eng3_22790` — `src/eng3/track_unit_20010.cpp` | 2/2 pass; none. `null_ranges_negative_control`, `old_ranges_released_before_zero_byte_allocation` | Original file-backed .data and zero-filled BSS with layer count 0, so layer tables, sine values and cell geometry are not read. Covers null-range control and release-before-zero-byte-allocation call order using helper stubs. Allocation semantics and renderer work are excluded. | [ENG3 track receipt](receipts/eng3_track_zero_layers.json) |

## Supporting entries

These are not additional RECONSTRUCTED rows, but their entry bodies were exercised by the listed receipts:

- `title.0c4d0` (`FUNCTION_MATCH_RELOCATED`): two wrapper-selector cases in the [title opening receipt](receipts/title_opening_state.json).
- `title.0c4e0` and `title.0c5a0` (`FUNCTION_MATCH_RELOCATED`): one callback case each in the [title tally receipt](receipts/title_tally_exit.json).
- `exe.host_0c2e0` (`CODEGEN_SIMILAR`): one direct flat-fill control in the [raster receipt](receipts/host_raster_average_fill.json).

## Provenance and method

- Branch HEAD: `55f7a9dc3804c0a08d09d6603fd16b9eae34649d`.
- Working `recovery.json` SHA-256: `ee08155025e722687ac1a07bfe08e086f6c29a8ea254c5869ed4a4f51fafc429`. All 15 final receipts pin this same HEAD and recovery hash.
- Original target hashes pinned by receipts:
  - `HERCULES.EXE`: `587ae2e90fd2d1827dab6a2745340240e500846f974f718278e2a50199769c1d`
  - `ENG1.DLL`: `01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757`
  - `ENG3.DLL`: `aefa1147deae55c4cb2290282f5142df00baa49a9cd59f671f7a3ce5b8b7fca7`
  - `TITLE.DLL`: `b17a37fb1bd5002c54cedb6dba1509bc1ca2d8483fa9724d8e4ade04fe79188b`
- Toolchain/emulator: `msvc5_rtm`, Unicorn 2.1.4. Final receipts account for 17 compiler calls. The lane recorded 103 compiler invocations total: 101 returned 0; two early exploratory path probes returned 2 because they passed a relative source/object path. Those were setup failures, not fixture divergences. Source, fixture, target, toolchain and harness hashes are in each receipt.
- The copied v1 harness was extended in three bounded ways: resolve same-contribution VC5 `$L` jump-table labels; permit read-only access to the selected function’s own code extent for embedded switch data; and alias shifted VC5 `$S` suffixes only when one explicit fixture binding has the same unsuffixed static name. The current raster family binds the aggregate graphics table to its original address and preserves the fixture’s explicit CLUT and reciprocal initializers.
- Differential execution is x86 Unicorn over original PE function bytes and freshly compiled VC5 contributions. No game process, OS startup, renderer backend, or multimedia API was run.

## Setup findings and remaining frontier

There were no semantic divergences in final receipts. One preliminary TITLE run failed at an undeclared read when the original and candidate both read a switch table embedded inside the selected code contribution. The harness read policy and local-label relocation were corrected; the final TITLE opening receipt passes 6/6. A preliminary movie-player fixture lacked the two compiler float constants; both were bound to the original `.rdata` bytes at RVA 0x2e000 before its final 2/2 run. The temporary failing TITLE diagnostic receipt was removed.

The next largest eligible row is `eng1.eng1_3ff30` (1,712 bytes, `src/eng1/player_scene_3a040.c`). Its actor/worklist, RNG and physics state has not been reduced to a grounded bounded fixture. The following large blockers are `eng3.eng3_21a10` (track cells and sine/renderer state), `eng1.eng1_32300` (camera transforms and row-pointer arrays), and two mixed-ownership ENG1 entries (`eng1.eng1_native_code_target_02cd30`, `eng1.dispatch_local_2da90`) whose source ownership/link references are not sufficiently grounded for a behavioral fixture. `eng3.eng3_24bb0` and the renderer entries `eng1.eng1_31540`/`eng3.eng3_23ef0` need original cell/view or ordering-table state not built in this lane.
