# px13 findings ? rendering/primitives

## Scope and result

Baseline: worktree `b33d879779167cd3be7ae2d9073345bffc8ddcb9`; `recovery.json` SHA-256 `08645CD9369C70E7D6B1EB2A262C81098E7140A3235599541FA68246D2BB7C90`. The packet's 17 in-scope functions are each classified once in `classes.json`: **17 VERIFIED_BEHAVIOURAL**, 0 STRICT, 0 PROVISIONAL, 0 DISCREPANT, 0 UNSUPPORTED. These classes apply only to the stated finite fixture domains. No production source, config, or recovery rows changed.

## Observable-effect fixtures

Each successful receipt was freshly replayed against the original image and the source unit under VC5 and modern MSVC. The interpreter compared ordered recorded calls and arguments, call-boundary observations, final memory and returns. There were ten successful dual-compiler suites (20 compiler invocations):

| Functions | Fixture domain | Receipt |
|---|---|---|
| `eng1.eng1_04010`, `04330`, `04650`, `048b0` | One unrotated/rotated/scaled sprite case per entry, including flip/blend paths and renderer helper calls | `receipts/eng1_sprite_emitters_dual.json` |
| `ENG1:05e00` | Zero, mixed-byte and signed high-byte color components; both frame destinations | `receipts/eng1_frame_color_write_dual.json` |
| `eng1.dispatch_local_2e7a0`, `2ef60` | Orbit rebuild/cache-hit variants with scripted depth values; mesh rebuild and cache hit | `receipts/eng1_mesh_orbit_dual.json` |
| `ENG3:0aaa0`, `0ad60` | Three color-ramp/update branches and direct two-buffer clear | `receipts/eng3_color_fade_current.json` |
| `exe.host_037a0` | Active movie's initial pacing branch: clock 200 ms beyond target, `Sleep(100)`, negative frame-count return, palette output untouched | `receipts/host_movie_pacing_return_dual.json` |
| `exe.graphics_tables_initialize_71a0` | Original initial table image and palette/remap writes | `receipts/host_graphics_tables_dual.json` |
| `exe.host_0b320` | Identity transform at positive, zero and negative depth | `receipts/host_gte_0b320_dual.json` |
| `exe.host_0b9e0` | Quarter turns, mixed angles, signed high bits and wrap | `receipts/host_gte_0b9e0_dual.json` |
| `title.title_17f50`, `181e0`, `186e0` | One sprite/tpage, blend/flip/zoff, or direct-quad tile per entry; original tables and helper source included | `receipts/title_sprite_primitives_dual.json` |
| `title.title_18bf0` | Context-ready early return, including prefix and renderer call transcript | `receipts/title_18bf0_early_return_dual.json` |

## Compiler diagnostics

Six fresh VC5 `funcdiff.py` unit compiles were run serially. The reports are under `diagnostics/` in the package. They are diagnostic only and grant no match acceptance. Dominant decoded-instruction classifications: sprite `04010/04650` identical, `04330/048b0` register-only; both mesh functions register-only; movie `037a0` identical/scheduling; graphics initializer identical; GTE `0b320` identical and `0b9e0` register-only/extent; all four title rows identical-dominant (17f50 scheduling). Residual opcode, relocation, stack-offset and unaligned differences remain in the reports, so none is claimed as STRICT.

## First blocker and limits

A broader ready-chunk movie replay was tried. VC5 and modern MSVC returned the same frame count and final memory, but the transcript differed because the fixture recorded the VC5 `__ftol` runtime helper as a call while modern MSVC inlined that conversion. This is a fixture trace-model limitation, not a demonstrated game-state counterexample. The successful pacing fixture avoids that helper. Media conversion, loader synchronization, COM audio-buffer paths and the remaining movie branches are unqualified. Other functions likewise have finite sample domains only; see each row's `blocker` and fixture cases. No original executable was run.

Compiler invocations: 66 total, including the six diagnostics, 20 calls for the final ten dual suites, and earlier bounded fixture attempts. No compiler job remains running.
