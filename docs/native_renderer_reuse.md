# renderer_contract/ and dropin_renderer/ reuse review (R-A)

Review of 2026-12-02 for [docs/native_renderer.md](native_renderer.md), made from READMEs, headers and doc summaries (not every evidence file). Grep `evidence/` for pins before moving or retiring anything; nothing has been deleted.

Basis: docs/native_renderer.md (2026-12-02), both READMEs, headers and doc summaries; evidence JSON not read.
Classes: KC = KEEP-CLASSIC, KM = KEEP-MODERN, H = HISTORICAL, RC = RETIRE-CANDIDATE (nothing deleted).
Port consumers: `port/CMakeLists.txt` already links `hercules_renderer_contract` into the title host targets; `port/cpu_video.*`, `window_video.*`, `indexed_texture.h`, `title_host.c` (slot wrappers), `port/instrumentation/*` (oracle/replay).

## renderer_contract/ C sources (target `hercules_renderer_contract`, no GPU deps)

| File / group | Class | Reason | Phase / port consumer |
|---|---|---|---|
| hercules_host_abi.h/.c | KC+KM | 250-DWORD interface layout, slot 81/89 constants; slot-89 wrapper decodes against it | R0/R1; `title_host.c` slot wrappers |
| hercules_packets.h/.c | KC | Checked decode of FT4/GT4/0x68/group-0x60 wire layouts: L0 reference for classic and the re-projection oracle | R0, R1 |
| hercules_frame.h/.c | KC+KM | Per-module OT descriptors and bounded walker: classic ordering and L1 face order/OT slot | R0, R1 (SceneFrame OT slot field) |
| hercules_state.h/.c, hercules_state_wire.h | KC | E1/F3/command-01 state masks, clip clamps, VRAM-move rect | R0; R4 clip/clear semantics |
| hercules_staging.h/.c | KC | AC60 staging cells, suppression gate, operation descriptors (palette/VRAM/present ordering) | R0, R4 |
| hercules_textures.h/.c, hercules_surface.h | KC+KM | Upload/page/VRAM addressing; texture identity for materials | R0; R1 materials; `indexed_texture.h` |
| hercules_pixels.h/.c | KC | Indexed shade/blend/palette/fill reference steps | R0 (`cpu_video.c`); R4 blend modes |
| hercules_rectangle.h/.c, hercules_quad_dispatch.h | KC | D420/CAB0 rectangle route and stores | R0 |
| hercules_sprite_geometry.*, hercules_sprite_raster.* | KC+KM | Sprite clip/setup/raster; also defines 2D overlay items | R0; R4 (HUD/sprites) |
| hercules_packed_uv.*, hercules_route_uv_models.* | KC | Packed D60C and CC50/E680 UV recurrence; exact classic texturing and correct UV in L1 material | R0; R1 UV extraction |
| hercules_edge_steps.* | KC | Reciprocal/edge-step fixed-point (affine fill rules) | R0 |
| hercules_projection.h/.c | KM | Single-point GTE projection reference, joined views | R1 re-projection check; R2 |
| hercules_reprojection.h/.c | KM | Private rational 4:3 reprojection from camera XYZ: GPU transform parity and widescreen basis | R1, R2, R6 |
| hercules_cif.h/.c | KC | CIF/palette builder semantics (movie/palette path) | R4 palette/movie |
| CMakeLists.txt | KM | Existing link seam for `port/` | R0 |

## renderer_contract/ documents (74 md)

| Group | Class | Reason | Phase / consumer |
|---|---|---|---|
| packets, module_packets, eng3_handlers, title_handlers, consumer_coverage, producer_reachability, upload_domain_bounds | KC | Packet layouts, producer extents, handler emission | R0/R1 |
| pixels, indexed_rectangle, indexed_blend, shaded_edges, fill_edges, polygon_edges, polygon_dispatch, quad_interpolation, skewed_quads, reciprocal_domain, packed_uv_*, route_uv_*, texture_row_mapping, sprite_geometry | KC | Fill/edge/shade/blend/texel addressing rules; classic oracle | R0 (`cpu_video.c`) |
| palette, textures, texture_ownership, staging, state, dirty_gate, surface_contract | KC | Palette/LUT/texture/state ordering, presentation request semantics | R0, R4 |
| geometry, upstream_projection, batch_projection, batch_reference, cross_module_geometry, real_resource_reprojection, reprojection_policy | KM | Where projection points and fourth points are; precision/alias limits | R1, R2 |
| eng1/eng3/title_geometry_association (+ observer.h, evidence/title_geometry_association.md), eng1_resource_closure | KM | Vertex-to-packet association per module: core of L1 | R1, R3 |
| temporal_state, frame_lifetime, frame_pacing | KM | Camera history, pool address reuse (no stable identity), frame boundaries | R5 |
| native_resolution, blockers, capture_extent | KM | Readiness matrix, widescreen blocker inventory | R2, R6 |
| composition_ordering, movie_writer, gdi_text_writer, screen_ownership, presentation | KM | Complete composition/writer inventory: HUD, text, movie, clears, fades | R4 |
| closure, ownership, frame, notification, notification_target, callback_metadata, compatibility, source_closure, native_dispatch, exe_variant | KC (reference) | Call/data closure and cross-module ABI facts, consulted when wrapping slots | R0/R1 |
| interception, interface_publication, preentry_publication, startup_import, loader, bootstrap_gates, bootstrap_order, live_capture, presentation_takeover, README interception sections | H | Original-process table publication / ddraw / pre-entry attach; port owns host now | none (evidence) |
| fixtures docs: eng3_depth_accept, eng3_visibility_source, viewport_visibility | KM | Engine visibility/depth gates: render-only vs gameplay culling inventory | R6 |

## renderer_contract/ fixtures and tests

| Group | Class | Reason | Phase / consumer |
|---|---|---|---|
| tests/test_*.c and test_*.cpp (packets, pixels, projection, reprojection, rectangle, sprite_*, packed_uv, route_uv, edge_steps, state, staging, frame, host_abi, cif, capture_extent) | KC/KM | Portable unit oracles for the C library, run by `tests/run_portable_tests.py` | R0, R1 regression |
| tests/test_original_*.py, original_ac60_mixed_runner.py, oracle_common.py | KC | Unicorn runs of original code: independent pixel/edge/staging oracle | R0 |
| tests/audit_*.py | mixed | KC/KM for pixel, geometry, temporal, visibility, composition audits; H for loader, import_preentry, interface_publication, bootstrap_*, callback_*, idle_owner | evidence |
| tests/compare_exe_variants.py, capture_original_route_states.py | KC | Variant identity and route-state capture | R0 |
| fixtures/composition (+ raster) | KM | Composition event/raster model (phases 19/20) | R4 |
| fixtures/batch_projection, batch_reference, projection | KM | Projection observer and candidate reference | R1 |
| fixtures/eng1_association, eng1_preparation, eng1_real_mesh, eng3_geometry_association, eng3_visibility_source, eng3_depth_accept, title_geometry_association, temporal, viewport_visibility | KM | Per-module association/visibility/temporal fixtures with predictions | R1, R3, R5, R6 |
| fixtures/packed_uv, route_uv | KC | Native trace replays for UV recurrence | R0 |
| fixtures/early_loader_probe, loader_probe, preentry_probe, presentation_probe (+ postentry_adapter) | H | ddraw stubs, pre-entry diagnostics, synthetic original-module hosting | none |
| evidence/*.json (113) | per doc | Pinned identities; some are sha-pinned by proofs, do not edit | - |

## dropin_renderer/

| Item | Class | Reason | Phase / consumer |
|---|---|---|---|
| backends/sdl_gpu_probe.cpp | KM | Only existing SDL3 GPU code (D3D12 runtime HLSL, fenced readback) | R2 (new `port/` GPU backend) |
| backends/indexed_gpu.* | KM | R8_UINT storage-texture indexed target; CLUT-in-shader path | R2, R4 |
| backends/indexed_reference.*, indexed_sprite_reference.* | KC+KM | CPU reference of FT4 rectangle/blend via shared utilities; GPU parity oracle | R0, R2 |
| backends/geometry_diagnostic.* | KM | Camera + packet corners to private reprojected 4:3 view keeping original point indices: L1 association prototype | R1, R2 |
| core/indexed_memory.*, indexed_command.hpp, indexed_sprite_command.hpp | KM | Owned VRAM/palette storage and detached upload snapshots; aligns with `port/indexed_texture.h` | R1, R2 |
| core/event.hpp, capture/packet_capture.* | KM | Provenance-carrying packet/event records: model for SceneFrame capture | R1 |
| core/archive_reader.*, title_resource.*, tools/title_resource_cli.cpp | RC | Duplicates `port/asset_archive.*`; keep only TITLE image/palette decode if the port lacks it | - |
| tools/hercules_preview.cpp, run_preview.py, docs/game_checkpoint.md | RC | Windowed resource checkpoint viewer superseded by the port window host; reuse only resize/diff ideas | - |
| tools/indexed_rectangle_cli.cpp, geometry_diagnostic_cli.cpp, run_real_mesh_geometry.py, tests/real_mesh | KM | CPU/GPU comparison and real-mesh diagnostics | R1, R2 harness |
| tests/test_indexed_*, test_commands, test_archive_reader, run_indexed_rectangle.py, run_indexed_blend.py, run_title_screen.py | KM | Original vs shared CPU vs GPU comparison runners; adapt as GPU regression | R2 |
| proxy/ (ddraw.dll forwarder, ddraw_proxy, host_bootstrap, engine_table_proxy, ddraw.def) | H | Original-process DDRAW interception; port owns host | none |
| tests/combined_host.c, mock_ddraw_backend.*, proxy_test, proxy_system_smoke, run_combined.py, docs/combined_dll* | H | Combined proxy/host-shim verification in synthetic hosts | none |
| tests/verify_historical.py, docs/initial_slice, indexed_slice, blend_slice, local_toolchain.json | H | Slice receipts and toolchain pins; SDL3 provenance entry still useful | - |
| CMakeLists.txt, tests/run_build.py | KM | Build/receipt runner for SDL3 GPU targets; fold SDL3 option into `port/CMakeLists.txt` | R2 |

## Top 10 reuse items

1. hercules_packets + hercules_frame + hercules_host_abi: decode slot-89 OT input in the port wrapper (R0/R1).
2. hercules_projection / hercules_reprojection: GTE re-projection oracle gating L1 bit-exact against classic packets (R1).
3. eng1/eng3/title geometry_association docs, observer.h and fixtures: vertex-to-face association for SceneFrame v1 (R1, R3).
4. Pixel semantic set (pixels, edge/fill/shade/blend, packed_uv, route_uv, edge_steps, rectangle, sprite_raster): keep classic `cpu_video.c` exact (R0).
5. dropin sdl_gpu_probe + indexed_gpu (R8_UINT, CLUT in shader): seed of the R2 GPU backend.
6. indexed_memory / indexed_command: texture, palette, VRAM snapshot model, aligned with `port/indexed_texture.h` (R1/R2).
7. packet_capture / event.hpp: provenance-carrying capture structures to shape SceneFrame (R1).
8. temporal_state, frame_lifetime, frame_pacing: identity-by-lifecycle rules, no stable pool identity (R5).
9. composition_ordering + composition fixtures + movie/GDI/screen_ownership/palette inventories: R4 layer order, fades, text, movie.
10. native_resolution, viewport_visibility, eng3_depth_accept/visibility_source: render-only vs gameplay gate inventory (R6).

## Gaps

- No SceneFrame definition exists; evidence is L0 (post-projection) or per-fixture association, not live per-frame L1 in port runs. Association proven on finite cases (ENG1 culled prefix, ENG3/TITLE FT4), not full coverage.
- No L2 mesh/level parsers or actor-pool stable identity (no per-slot generation); camera history only X/Y.
- Fourth-point/batch projection and upstream material (lighting, semi-transparency) ownership not observed live.
- GPU code is a solid-colour probe plus indexed rectangles; no depth, perspective-correct textured meshes or textured-triangle path.
- dropin core is C++17 while port is C: decide rewrite in C vs adding a C++ target.
- Composition inventory is per fixture; slot-149 trigger and framework/computed routes unresolved (R4).
- Many docs/evidence files are sha-pinned by accepted proofs: grep evidence/ before editing, moving or retiring anything.
