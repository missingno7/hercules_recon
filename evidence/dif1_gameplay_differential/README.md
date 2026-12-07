# Lane dif1: original-differential gameplay verification (foundation)

Base main caa567d, branch lane/dif1, all changes uncommitted. Owner direction 2026-12-07: make comparison
against the ORIGINAL instructions and data the main runtime verification route. This lane builds the reusable
tool, an execution-frequency ranking, ground-truth controls, and a first run on the 10 most-executed
provisional ENG1 rows. No game source, configuration, ledger or evidence was changed.

## Files (uncommitted)

| file | role |
|---|---|
| `scripts/gameplay_differential.py` | `frequency` and `run` subcommands (receipts below) |
| `port/instrumentation/call_capture.c` | Win32 debugger capture of sampled live calls in the SOURCE-BUILT smoke host (EXE target `hercules_call_capture`, links no game code) |
| `port/instrumentation/entry_counts.c` | private `_penter` entry counters, only in the opt-in probe build |
| `port/cmake/GameSmoke.cmake` | `hercules_call_capture` (EXCLUDE_FROM_ALL) and option `HERCULES_BUILD_ENTRY_COUNTS` (default OFF: engine archive objects `/Gh /Ob0`, counters linked into the diagnostic engine DLLs only) |
| `tests/test_gameplay_differential.py` | unit tests (relocation/binding rule, routes, helpers) |

Nothing reaches the release host, the regular game-smoke binaries or any VC5 build: the capture tool is a
separate EXE, and the counters exist only when a build is configured with `-DHERCULES_BUILD_ENTRY_COUNTS=ON`.

## Method (`run`)

1. Provider identity from the existing provider gate (`port_providers.audit`, cached per build/recovery hash).
2. `hercules_call_capture` starts `hercules_game_smoke.exe` (same command line as
   `capture_eng1_init.smoke_run`, read policy playable) under DEBUG_ONLY_THIS_PROCESS. A hardware breakpoint on
   `native_scheduled_dispatch` reads `eng1_training_tick`; on planned ticks a second hardware breakpoint arms
   the provider entry (PDB). A sampled call: snapshot of every data section of host, TITLE and ENG1 (incl. the
   section image) and the live stack; the body is single-stepped; each callee runs free to its return address
   (one more hardware breakpoint) and is recorded with target, PDB signature (argument widths, pointee sizes,
   calling convention, return type), registers, caller stack slice, the body writes since the previous
   boundary and every byte the callee changed; the return state is snapshotted. Nothing is patched.
3. Replay: the ORIGINAL `assets/pc/HERCULES/ENG1.DLL` (sha 01b78ae8...) is read as data, relocated to the live
   section-image origin (ENG1 data RVA == image offset), so original absolute data references hit the same live
   bytes. Original `.text` HIGHLOW immediates that name a function entry are bound to the port provider exactly
   as the section image binds data cells (link-map providers plus every original data cell whose live value is
   a port address). Unicorn (pinned runtime from `differential.py`) executes from the captured entry registers,
   stack and memory. Every call the original makes is matched in order against the port transcript:
   same identity -> arguments compared at declared widths (stack-local pointers by pointee bytes the original
   wrote), callee writes and eax/edx/ecx/esp replayed from the recording; an original ENG1 callee the port did
   not call (inlined) is executed from original instructions and listed as `descended`; port-only helpers
   (engine-module code with no original RVA: CRT, guards) are transparent and their writes count as body
   writes. At every matched callee boundary and at return the caller-visible memory is compared with the port
   state reconstructed from the recording (order is observable there), then return value (PDB width), esp and
   callee-saved registers.
4. Receipt per function: original hash, source hash, provider, port build/EXE/DLL hashes, provider-gate counts,
   capture commands and routes, cases captured/unique, verdict, first divergence with the original instruction
   RVA that wrote the differing byte, warnings. Bounded: samples per function (default 16), callees per sample,
   delta bytes, instruction budget, receipt size; identical input states (hash of every original read, entry
   stack arguments and callee responses) are deduplicated; raw snapshots are deleted unless `--keep-raw`.

```
python -B scripts/gameplay_differential.py run eng1.<id> --build <game-smoke build> \
    [--routes training password3 ...] [--tapes mixed idle] [--samples 16] --output work/<lane>/<id>.json
python -B scripts/gameplay_differential.py frequency --probe-build <ENTRY_COUNTS build> --build <game-smoke build> \
    --output work/<lane>/frequency.json
```

## Execution-frequency ranking (`work/dif1/frequency.json`)

Probe build `work/dif1/build-probe` (`-DHERCULES_BUILD_ENTRY_COUNTS=ON`). Routes as the checkpoint: Training and
passwords 1,2,3,5,6,7,8,9,10,11 (password 4 is not a smoke route), each idle and `mixed`, 3,000 ticks, 22 runs
through `capture_eng1_init.smoke_run`. All 11 idle tick tapes equal `game_smoke_baseline.json`, so the
counters did not change game behaviour on those routes. 1,201 executed functions (760 ENG1, 441 ENG3 by
symbol only). ENG1 ledger rows executed: FUNCTION_MATCH 49/80, FUNCTION_MATCH_RELOCATED 366/763,
CODEGEN_SIMILAR 158/232, RECONSTRUCTED 86/119; plus 28 executed sourced functions without a ledger row
(sources.json RVA) and 73 port-only helpers.

Accuracy: exact entry counts of the port's compiled functions on these deterministic routes (no sampling);
`/Ob0` makes calls the regular build would inline countable, so counts follow the port source call graph, not
the original binary's; only engine archive objects are instrumented (host/TITLE not counted); one tick = one
completed engine dispatch; ENG3 rows are not yet joined to the ledger.

Most executed provisional ENG1 functions (route count out of the 8 ENG1 routes):

| # | RVA | port symbol | status | entries | routes |
|---|---|---|---|---|---|
| 1 | 0x2df20 | dispatch_local_2df20 | NO_LEDGER_ROW | 8,040,018 | 8 |
| 2 | 0x2e3b0 | dispatch_local_2e3b0 | RECONSTRUCTED | 5,518,634 | 6 |
| 3 | 0x3cd0 | eng1_03cd0 (eng1.shared_03cd0) | CODEGEN_SIMILAR | 1,770,787 | 8 |
| 4 | 0x2ef60 | dispatch_local_2ef60 | RECONSTRUCTED | 1,545,064 | 2 |
| 5 | 0x2f120 | dispatch_local_2f120 | RECONSTRUCTED | 1,545,064 | 2 |
| 6 | 0x32300 | eng1_32300 | RECONSTRUCTED | 1,537,035 | 8 |
| 7 | 0x3bd0 | eng1_03bd0 | CODEGEN_SIMILAR | 1,385,011 | 8 |
| 8 | 0x311a0 | eng1_311a0 | RECONSTRUCTED | 1,302,439 | 8 |
| 9 | 0x2ed10 | dispatch_local_2ed10 | RECONSTRUCTED | 671,066 | 5 |
| 10 | 0x3f60 | eng1_03f60 | CODEGEN_SIMILAR | 658,455 | 8 |
| 11 | 0x20990 | query_decode_20990 | NO_LEDGER_ROW | 560,692 | 7 |
| 12 | 0x32130 | eng1_32130 | RECONSTRUCTED | 524,555 | 6 |
| 13 | 0x4010 | eng1_04010 | RECONSTRUCTED | 492,407 | 8 |
| 14 | 0x51d0 | release_actor_resource_state | CODEGEN_SIMILAR | 484,971 | 8 |
| 15 | 0x2a880 | actor_bounds_2a880 | NO_LEDGER_ROW | 479,117 | 8 |

## Results on the 10 most-executed provisional ledger rows (`work/dif1/top10/*.json`)

Regular build `work/dif1/build`, all 8 ENG1 routes, `mixed` tape, up to 16 calls per function (2 per route,
spread over ticks 0..2950; fallback arms every tick when a planned tick has no call). NO_LEDGER_ROW rows
(2df20, 20990) need a ledger extent and were skipped.

| id | RVA | status | verdict | unique cases | routes | callees | original instr. | port bytes written |
|---|---|---|---|---|---|---|---|---|
| eng1.dispatch_local_2e3b0 | 0x2e3b0 | RECONSTRUCTED | EQUAL | 12 | 6 | 108 | 1660 | 34277 |
| eng1.shared_03cd0 | 0x3cd0 | CODEGEN_SIMILAR | EQUAL_WITH_WARNINGS | 16 | 8 | 70 | 2480 | 39508 |
| eng1.dispatch_local_2ef60 | 0x2ef60 | RECONSTRUCTED | EQUAL | 4 | 2 | 16 | 516 | 6214 |
| eng1.dispatch_local_2f120 | 0x2f120 | RECONSTRUCTED | EQUAL | 4 | 2 | 108 | 1876 | 5692 |
| eng1.eng1_32300 | 0x32300 | RECONSTRUCTED | EQUAL | 16 | 8 | 108 | 2760 | 3028 |
| eng1.03bd0 | 0x3bd0 | CODEGEN_SIMILAR | EQUAL | 16 | 8 | 16 | 372 | 39653 |
| eng1.eng1_311a0 | 0x311a0 | RECONSTRUCTED | EQUAL | 16 | 8 | 0 | 1083 | 256 |
| eng1.dispatch_local_2ed10 | 0x2ed10 | RECONSTRUCTED | EQUAL | 7 | 5 | 321 | 7147 | 1500 |
| eng1.03f60 | 0x3f60 | CODEGEN_SIMILAR | EQUAL | 16 | 8 | 16 | 592 | 3883 |
| eng1.eng1_32130 | 0x32130 | RECONSTRUCTED | EQUAL | 10 | 6 | 40 | 402 | 12024 |

No divergence. One warning class, not fixed here (lane does not edit game source):

- **eng1.shared_03cd0 -> eng1_03f60, argument 2** (15/16 cases). Original 0x3ef9/0x3efd forwards its own
  dword argument slot (0x00000007, 0x00000107); the port passes the low byte 07 with different upper slot bytes
  (0x00922807). Port `src/eng1/sprite_unit_03cd0.c` declares `eng1_03f60(..., unsigned char count)` (line 198)
  but defines `eng1_03f60(int a1, TitleObject *p, int a3)` (line 397, MSVC C4028), so the PDB width is 4.
  Port 03f60 forwards `a3` to 04010/04330/04650/048b0 whose definitions take `unsigned char`; original 03f60
  forwards the dword (0x3fb2/0x3fc9/0x3fe0) and lane sh2 showed original 0x4311 reads the byte. The tool keeps
  such a case EQUAL_WITH_WARNINGS until the callees' read width is shown from original instructions for every
  consumer; a full-width consumer would be a real divergence.
- Uninitialised stack reads by the ORIGINAL body (warnings, both build kinds): e.g. eng1_30790 0x30897
  `mov ecx,[esp+10h]` then `and ecx,0FFh` and 0x308f5 `mov ebx,[esp+18h]` after a word store; the upper bytes are
  port stack residue in the replay and the observed results were equal.

## Ground-truth controls (`work/dif1/controls/`, `run_controls.sh`)

Positive (accepted strict rows, regular build, Training/password3/password9, `mixed`): all EQUAL, 40 unique
cases, 190 matched callees, 230 boundary comparisons.

| id | status | cases | note |
|---|---|---|---|
| eng1.dispatch_engine_2c770 | FUNCTION_MATCH_RELOCATED | 9 | host-table wrapper: callee = host packet submit, 14 KB of port writes |
| eng1.dispatch_local_2e600 | FUNCTION_MATCH_RELOCATED | 9 | 174 callees |
| eng1.interpret_word_stream | FUNCTION_MATCH_RELOCATED | 9 | leaf |
| eng1.extent_producer_30e40 | FUNCTION_MATCH_RELOCATED | 7 (+2 duplicates) | |
| eng1.initialize_alternate_actor | FUNCTION_MATCH | 3 | |
| eng1.apply_frame_motion_3d | FUNCTION_MATCH | 3 | |

Negative (known past bugs re-introduced in a separate build `work/dif1/build-neg`; exact edit in
`negative_controls.patch`, source and `config/eng1/sources.json` restored immediately; canonical receipts on
the same routes are EQUAL):

- **eng1_30790 reads `live_mask` instead of `unknown_002`** (729dc0e): DIVERGENT 3/3. First divergence at the
  callee boundary before `title_0c820` (original call 0x30997): packet tpage at `_g_host_source_arena+0x2c2ece`
  original `8c00`, port `0f00`; original writer RVA **0x30993** (the store after the 0x30985 load of
  `[row*12 + 0x72882]`).
- **dispatch_local_258e0 scans middle actors from `g_configuration_word_713aa`** (45e75c6), in the ACTIVE
  provider `src/eng1/actor_pipeline_255f0.cpp`: Training/password3/5 keep `713aa = 3` with inactive actors
  0..2, so those inputs are honestly EQUAL; password9 DIVERGENT 4/4: original writer RVA **0x25ac1** (saved-x
  store of a middle actor the port skipped), `_g_host_source_arena+0x2f605a`, original `c0000000 40030000`,
  port zero.

## What the tool cannot see (also in every receipt's `limits`)

- Only sampled inputs: equality proves those calls (here up to 16 per function); input-dependent bugs need the
  route that exercises them (258e0 above). Callees are replayed from the port, not verified by the caller.
- Port side is the regular modern MSVC game-smoke body; VC5 builds are not exercised.
- Memory: data sections of host, TITLE and ENG1 plus the live stack. An original access outside them is
  `UNSUPPORTED outside_capture`; port-only storage beside the section image (source-owned statics, guard
  records) is listed, not compared; a source-owned static that shadows an original cell shows as a divergence.
- Floating point: callee x87 returns / float arguments are UNSUPPORTED; body float math runs on Unicorn x87
  (original, entry FPU control word restored) against SSE2 (port).
- Host services (SDL, files, audio, timing, RNG source) appear only as recorded callees.
- Concurrent host-thread writes between debugger events would count as port body writes (not observed: all
  positive controls equal).
- Arguments: a byte-sized value whose upper slot bytes differ is a warning (EQUAL_WITH_WARNINGS), not a
  divergence; stack-local pointer arguments compare only pointee bytes the original itself wrote, sized by the
  port PDB type.
- Original indirect calls through its import table, writes into original code, and functions without a ledger
  extent are not supported; ENG3/TITLE/EXE functions need a module entry in `MODULES` (ENG1 only so far).

## Gates

- `python -B -m unittest tests.test_gameplay_differential` OK (no existing test imports the touched files).
- `python -B scripts/similar.py verify`: 711 masked rows, 0 failures.
- `python -B scripts/consistency.py check --jobs 2`: exit 0, 0 new.
- `python -B scripts/checkout_pins.py`: 0 problems (both autocrlf modes).
- Provider check on `work/dif1/build`: 2,411 provider_equal, 168 absent_unselected, 0 failures.
- Probe build idle tapes equal the checkpoint baseline on all 11 routes (above).
- Game-smoke checkpoint (`run_game_smoke_checkpoint.ps1 -BuildDirectory work/dif1/build`): passed, 16 routes
  deterministic, idle baseline unchanged, 0 new unproven reads (password10 mixed ends in the existing ENG3
  game-over endpoint at tick 1217). Summary in `work/sit1/` of this worktree.

## First blocker / next steps

- Callee identity for port-only helpers and inlining is heuristic (transparent = engine-module code without an
  original RVA; original callees the port did not call are executed from original instructions). Rows whose
  provider has no recorded RVA (e.g. dispatch_local_2df20, query_decode_20990, the two most executed
  NO_LEDGER_ROW functions) cannot be targeted until they have a ledger extent.
- The 03cd0 -> 03f60 width warning needs original read-width evidence for every consumer (04010, 04330,
  04650, 048b0) before it is closed; the port definition/declaration mismatch (C4028) is a source finding for
  the owner of `src/eng1/sprite_unit_03cd0.c`.
- Extend `MODULES` to ENG3 (same section-image construction) and join ENG3 frequency rows to the ledger.

Builds used (deleted at handoff, regenerable): `work/dif1/build` (regular game smoke), `work/dif1/build-probe`
(`-DHERCULES_BUILD_ENTRY_COUNTS=ON`), `work/dif1/build-neg` (regular + `negative_controls.patch`). Compiler
calls: four MSVC CMake builds at `--parallel 1` plus capture-tool rebuilds; no VC5 compilation by the tool.
