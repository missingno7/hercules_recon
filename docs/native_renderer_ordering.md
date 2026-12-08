# Visibility and ordering — lane rO

Base `af144daba72f635b0d79965622a7ce0c62e09d2e`; read-only investigation, 2026-12-02. **Partial:** the recovered mechanism inventory is delivered; original visual evidence does not cover every special rule or level.

**Question:** Can all recovered OT order/visibility be replaced by GPU depth/frustum operations without losing an intentional image? Prediction: no; explicit non-depth order and clip bands provide counterexamples.

**Answer:** opaque depth sorting is replaceable; explicit priority, masks, shadows, blending, state episodes and script visibility are not. MIXED rules must be split by ownership before widening visibility.

## Evidence and limits

Read the architecture’s [Visibility and ordering](../docs/native_renderer.md) policy. No source, config, ledger, assets or port files were edited; no compilation, original module execution or game launch occurred. The classic seam and release build are unchanged. Existing match status is reported only from recovery.json; this investigation grants no acceptance.

The fresh viewport audit passes. The additional static witness file hashes 20 address envelopes in four pinned PC images, recording selected instructions and any undecoded tail. These are static observations; linear disassembly does not establish a CFG or identify jump-table bytes as code. Capture hashes identify the original indexed bytes plus RGB palette, not PNG file encoding.

Static host evidence uses EXE `587ae2e9…`; the saved CAPTURED runs use the documented no-CD `b3ab3ee9…` variant. Original engine hashes agree. The existing [oracle boundary audit](../work/campaign_s/orc/boundary_audit.json) verifies selected common renderer/palette/input extents; this is not whole-EXE identity. Every selected run receipt records display/registry/profile restoration and no observer errors. ENG1 run B ordinal 617 is byte-identical in indexed+palette content to run A ordinal 615, but B is used because A retains `ISOLATION_REVIEW_REQUIRED`.

Renderer-contract docs intentionally leave generic packet semantic ownership open. This inventory adds producer/caller associations and labels unresolved mappings explicitly. In particular, handler-3 matrix setup is not a screen-clip packet, tag 0x68 does not rasterize on the PC consumer, and TITLE’s 01dd0 is empty; none justifies inventing a visible layer.

## Original images reviewed

| ID | Original capture / ordinal | Observation |
|---|---|---|
| G001 | work/campaign_s/orc/runs/orc-gauntlet-a/capture / 1967 (original frame, not committed) | Gauntlet completed tick 1 (pre-tail counter 0); nearly black opening image, panel barely visible. |
| G100 | work/campaign_s/orc/runs/orc-gauntlet-a/capture / 2066 (original frame, not committed) | Gauntlet tick 100; sky/distant art, course, columns, Hercules, ground silhouette and bottom HUD. |
| G600 | work/campaign_s/orc/runs/orc-gauntlet-a/capture / 2566 (original frame, not committed) | Gauntlet tick 600; trees/fence/course, avatar and bottom HUD overlap. |
| E300 | work/campaign_s/orc/runs/orc-level-b/capture / 617 (original frame, not committed) | ENG1 Training tick 300, verified live pre-tail counter 299; foliage, monument in front of actor region, top HUD. Same indexed+palette hash as run A ordinal 615; B has CAPTURED isolation receipt. |
| TCARD | work/campaign_s/orc/runs/orc-calibrate3/capture / 170 (original frame, not committed) | TITLE Your Basic D.I.D. story card; Meg, illustrated figures/text and decorative border. |

Original examples corroborate the visible composition only. A row’s capture gap states when the exact gate/material/producer remains unobserved. See evidence/renderer/ordering_2026_12_02.json for full indexed+palette hashes, raw counter samples and export hashes.

## ENG3 render frontier coverage

| Original entry | Route | Inventory rows |
|---|---|---|
| 0 / 0x9030 | Scaled sprite router to 0x90e0, 0x9420 or 0x99b0; FT4 writers | O01–O04, O14, O19, O23, O32 |
| 1 / 0x90e0 | Direct sprite FT4 writer | O01–O04, O14, O19, O23, O32 |
| 2 / 0x22de0 | Parent predicate and child list | O08–O12, O18, O32 |
| 3 / 0x22e40 | Parent/matrix setup, child depth predicate and dispatcher | O08–O12, O18, O32 |
| 4 / 0x22f00 | Span group, 0x68 state-only records, optional child draw | O01–O04, O18, O23, O32 |
| 5 / 0x23440 | FT4 projected sprites, depth override, clip bracket and blend | O02–O04, O14–O19 |
| World / 0x20190 → 0x204c0 → 0x206f0 | Layer/row/cell traversal, transform variants, face emit | O02–O03, O08–O13, O19, O22, O34 |
| Mesh / 0x23ce0 → 0x23d90 or 0x23e20 → 0x23ef0 | Mesh groups, depth admission, face flags/NCLIP/average Z | O02, O11, O13–O14, O18–O19, O22, O32 |
| Backdrop / 0x16c40 or 0x71a0; HUD / 0x250f0 → 0x25620 | Explicit screen composition, separate from object handler table | O05–O07, O20–O24 |

This covers the recovered producer frontier, not a census of every reachable level script or a proof that every row ran in the reviewed captures. Source aliases are module-specific; a shared TITLE-named function does not imply its TITLE RVA or behavior in ENG3. Unresolved data flags and invisible gates remain named blockers.

## Inventory

| ID | Class | Mechanism |
|---|---|---|
| [O01](#o01) | MIXED | Ascending OT traversal and reverse prepend ties |
| [O02](#o02) | APPROXIMATION | World cell and actor-face depth buckets |
| [O03](#o03) | MIXED | Per-face authored OT offset |
| [O04](#o04) | REQUIRED | Actor depth override and screen-coordinate actors |
| [O05](#o05) | REQUIRED | Gauntlet backdrop before geometry |
| [O06](#o06) | MIXED | Conditional backdrop bands and live-head insertion |
| [O07](#o07) | REQUIRED | Cyclops backdrop and other-level callback selection |
| [O08](#o08) | MIXED | Layer graph, finite row window and lateral enumeration |
| [O09](#o09) | MIXED | Range table also owns spawn/removal decisions |
| [O10](#o10) | APPROXIMATION | Cell-origin depth and lateral screen-stop gates |
| [O11](#o11) | APPROXIMATION | Parent/mesh depth gates before emission |
| [O12](#o12) | APPROXIMATION | Child positive-depth predicates |
| [O13](#o13) | MIXED | Back-face test, authored sidedness and conditional face hiding |
| [O14](#o14) | APPROXIMATION | Screen-edge bounds and raster clipping |
| [O15](#o15) | REQUIRED | Object clip-band bracketing |
| [O16](#o16) | REQUIRED | Ground shadow / planar sprite projection |
| [O17](#o17) | REQUIRED | Paired-frame and attached-part order tricks |
| [O18](#o18) | REQUIRED | Compound-object span and child order |
| [O19](#o19) | REQUIRED | Semitransparency and zero-source cutouts |
| [O20](#o20) | REQUIRED | HUD status panel slot and intra-panel reverse order |
| [O21](#o21) | REQUIRED | Dialog, pause/demo text and glyph order |
| [O22](#o22) | REQUIRED | Distance shading, palette state and opening fades |
| [O23](#o23) | REQUIRED | OT state packets and live callback ordering |
| [O24](#o24) | REQUIRED | Frame clear, remap and presentation order |
| [O25](#o25) | REQUIRED | Catch-up draw suppression is not object visibility |
| [O26](#o26) | MIXED | ENG1 row/section traversal and authored stop markers |
| [O27](#o27) | MIXED | ENG1 tile/background priority and backdrop sprites |
| [O28](#o28) | APPROXIMATION | ENG1/TITLE numerical depth admission and average sorting |
| [O29](#o29) | REQUIRED | TITLE screen cards, overlays and authored depth slots |
| [O30](#o30) | REQUIRED | TITLE crossfades, wave grid and scripted visibility |
| [O31](#o31) | REQUIRED | Movies and independent desktop/backbuffer text |
| [O32](#o32) | REQUIRED | Actor enable/resource/state hiding |
| [O33](#o33) | APPROXIMATION | GTE integer projection, single-point clamp and coordinate narrowing |
| [O34](#o34) | MIXED | Different OT origins for world, actor and UI families |

## Per-mechanism findings

<a id="o01"></a>
### O01 — MIXED: Ascending OT traversal and reverse prepend ties

Sources: EXE `host_0ac60` RVA `0xac60`, [src/pc/host_gpu_0a3a0.c:180](../src/pc/host_gpu_0a3a0.c#L180); EXE `frame_chain_write` RVA `0xac20`, [src/pc/frame_chain_write.c:2](../src/pc/frame_chain_write.c#L2).

**Mechanism.** AC20 builds forward sentinels. AC60 walks low addresses to high, following live links; new packets prepend, so equal buckets consume newest first. ENG3 has 0x800 heads; ENG1/TITLE 0x500.

**Intent evidence.** Depth-derived far-to-near order compensates for a depthless framebuffer. E1/F3, explicit sprite depths, blended primitives and parts use this same stream intentionally. Primitive family alone does not identify a layer.

**Modern implementation.** Opaque world: depth test/write on, replace painter order. Preserve source owner, local order, explicit overrides and effective material/clip state in L2 snapshots; use these for ordered content. Do not retain all 0x800 slots as GPU layers.

**Risk.** A global material sort loses command state and tie intent; a blanket depth test loses HUD/backdrop rules.

**Original capture.** G100, E300, TCARD.

Related evidence: [renderer_contract/frame.md](../renderer_contract/frame.md), [renderer_contract/screen_ownership.md](../renderer_contract/screen_ownership.md).

<a id="o02"></a>
### O02 — APPROXIMATION: World cell and actor-face depth buckets

Sources: ENG3 `eng3_206f0` RVA `0x206f0`, [src/eng3/track_unit_20010.cpp:601](../src/eng3/track_unit_20010.cpp#L601); ENG3 `eng3_23ef0` RVA `0x23ef0`, [src/eng3/render_unit_22f00.cpp:959](../src/eng3/render_unit_22f00.cpp#L959); ENG3 `eng3_231a0` RVA `0x231a0`, [src/eng3/render_unit_22f00.cpp:354](../src/eng3/render_unit_22f00.cpp#L354).

**Mechanism.** Static cells use clamp(0x7ff-visit.depth,0x80,0x7fe). Actor faces use ot[0x7fe-z], with two-corner sum>>3 or four-corner sum>>4 (actor flag 0x40), clamped to 0x7fe. Sprite producers use 0x7fe-(depth&~3).

**Intent evidence.** Scalar averages and low-bit removal approximate occlusion, with no per-pixel Z. They cannot resolve intersecting opaque faces. Exceptions are separated in O03/O04/O13/O17.

**Modern implementation.** Depth test/write on for opaque and alpha-tested world geometry; keep continuous pre-projection positions. Retain the old scalar/order only as diagnostics and transparent tie metadata.

**Risk.** Removing bucket clamping does not permit reading outside decoded geometry; source sprite depth is not necessarily physical Z.

**Original capture.** G100, G600. These are scene context, not a capture of a particular quantization failure.

Related evidence: [renderer_contract/geometry.md](../renderer_contract/geometry.md).

<a id="o03"></a>
### O03 — MIXED: Per-face authored OT offset

Sources: ENG3 `eng3_206f0` RVA `0x206f0`, [src/eng3/track_unit_20010.cpp:601](../src/eng3/track_unit_20010.cpp#L601); ENG1 `dispatch_local_2df20` RVA `0x2df20`, [src/eng1/control_unit_2c030.c:1060](../src/eng1/control_unit_2c030.c#L1060).

**Mechanism.** Both FT4 and GT4 cell paths subtract ((uv_word>>22)&0x3fc) BYTES from the depth-selected head; equivalently an unsigned 0..255 bucket offset (uv_word>>24). This is separate from texture-coordinate addressing.

**Intent evidence.** A resource field explicitly changes order independently of projected depth. It may correct opaque bucket errors, enforce decals/coplanar art, or place blending; its individual material roles are not yet associated.

**Modern implementation.** Retain the offset as authored order metadata. For verified coplanar receiver/decal pairs use a small depth bias plus read-only depth; for transparency use explicit relative order. Remove only a proven opaque sorting correction.

**Risk.** Do not interpret the value as physical displacement or universally disable Z. Decal identity is unresolved.

**Original capture.** G100, E300. No original packet/resource-to-visible-face association proves which visible surface uses a nonzero offset.

<a id="o04"></a>
### O04 — REQUIRED: Actor depth override and screen-coordinate actors

Sources: ENG3 `eng3_23440` RVA `0x23440`, [src/eng3/render_unit_22f00.cpp:457](../src/eng3/render_unit_22f00.cpp#L457); TITLE `title_02b70` RVA `0x2b70`, [src/title/u02b70.c:90](../src/title/u02b70.c#L90); ENG1 `eng1_30a20` RVA `0x30a20`, [src/eng1/render_unit_30010.cpp:702](../src/eng1/render_unit_30010.cpp#L702); ENG3 `eng3_17130` RVA `0x17130`, [src/eng3/handlers_16240.cpp:864](../src/eng3/handlers_16240.cpp#L864).

**Mechanism.** ENG3 flag 0x2000 copies object+0x3e to depth+0x10 before masked OT selection. Screen-coordinate actors use 0x40000000 and direct XY; TITLE forces depth 4 in its draw loop. ENG3 UI-like actor initialization sets 0xc0000000 and +0x3e=4.

**Intent evidence.** These values bypass world projection or physical depth explicitly. They are composition/priority, not visibility approximations.

**Modern implementation.** Explicit ordered 2D layer for proven screen owners, depth test/write off. Retain order keys for world actors using override; decide their depth test by owner/material, not by flag alone.

**Risk.** Depth override can be used by world effects too. +0x3e also has scale roles in other modes; tag metadata with render mode.

**Original capture.** G100, TCARD. HUD is visible; no capture isolates a specific override actor.

<a id="o05"></a>
### O05 — REQUIRED: Gauntlet backdrop before geometry

Sources: ENG3 `eng3_16c40` RVA `0x16c40`, [src/eng3/handlers_16240.cpp:725](../src/eng3/handlers_16240.cpp#L725); ENG3 `eng3_072a0` RVA `0x72a0`, [src/eng3/handlers_023a0.c:2656](../src/eng3/handlers_023a0.c#L2656).

**Mechanism.** The level-2 after_draw callback wraps a 512-wide scrolling source, emits up to three 0x64 rectangles into bucket 0, and prepends E1 page records at ot[1]/ot[2]. Camera-relative XY and page boundaries are explicit.

**Intent evidence.** Callback runs after cell emission, yet the low slots render first. This deliberately composes sky/distant art beneath course geometry. Level configuration 0x39870 selects this callback.

**Modern implementation.** Draw backdrop first with depth test/write off; preserve camera-dependent scroll, wrap, texture-page pieces and shade. Then opaque world with Z. Do not give the backdrop finite world occlusion depth.

**Risk.** The conditional band path in O06 cannot be folded into this unconditional pass.

**Original capture.** G100, G600.

Related evidence: [src/eng3/level_config_data_39870.c](../src/eng3/level_config_data_39870.c).

<a id="o06"></a>
### O06 — MIXED: Conditional backdrop bands and live-head insertion

Sources: ENG3 `eng3_16c40` RVA `0x16c40`, [src/eng3/handlers_16240.cpp:725](../src/eng3/handlers_16240.cpp#L725); EXE `host_callback_ac50` RVA `0xac50`, [src/pc/host_callback_leaves.c:9](../src/pc/host_callback_leaves.c#L9).

**Mechanism.** When 0x3fb8c is nonzero, rectangle packets use 0x35110/0x35118, bounded vertical endpoints and bucket-1 backdrop pieces. At original 0x16d41/0x16d49 and 0x16dec/0x16df4, AC50 receives the VALUE of ot[3]/ot[2], not their address. AC50 inserts through that address token.

**Intent evidence.** Original bytes establish a deliberate state/order trick beyond screen clipping. An empty ot[3] holds &ot[4]; a nonempty one can hold a primitive address. Thus a hard-coded slot-3 clip event is incorrect. The effect/trigger meaning is unresolved.

**Modern implementation.** Preserve the band/state episode and exact relative order in extraction. Implement semantic masking with scissor/stencil or a composited intermediate only after its intended screen effect is identified. Depth alone cannot replace a band mask.

**Risk.** Highest composition blocker: trigger, live heads and visible effect lack a joined capture. Source call syntax is easy to misread as ordinary bucket prepend.

**Original capture.** No joined visible example. Neutral Gauntlet images do not establish that the conditional path fired.

Related evidence: [renderer_contract/state.md](../renderer_contract/state.md).

<a id="o07"></a>
### O07 — REQUIRED: Cyclops backdrop and other-level callback selection

Sources: ENG3 `eng3_071a0` RVA `0x71a0`, [src/eng3/handlers_023a0.c:2633](../src/eng3/handlers_023a0.c#L2633).

**Mechanism.** Level 8 selects 0x71a0: camera-relative wrapped 0xc0-high sprite strips at bucket 0, followed by E1 records at buckets 0 and 1. Level 10 has a null after_draw callback in the current decoded config.

**Intent evidence.** The level descriptor explicitly selects composition. There is no evidence for applying the Gauntlet sky to every ENG3 level.

**Modern implementation.** Owner-specific backdrop pass, depth off. Preserve per-level callback/material selection through existing decoded state; do not duplicate loaders or invent a sky for level 10.

**Risk.** Only levels 2/8/10 use ENG3 config rows here; saved original Gauntlet does not validate Cyclops/Titan output.

**Original capture.** No joined visible example. No original level-8 or level-10 capture supplied.

**Port note (lane e3sky).** The 071A0 strips carry only the sky. The Titan and the ruined skyline are pool-0 actors with render mode 6 (g_220D0[6] = title_03D10, ENG3 0x9D10): screen XY from 24A80, raw +3A/+3C scale, OT depth +3E = 2010/2042, so their sprites land in buckets 38/6 (0x7FE-(+3E&~3)). That is below every terrain bucket (20010 clamps to >=0x80) and every 24A80-visible sprite bucket (>=0x3BE). Modern draws them depth-off in the backdrop pass, merged with the strips by bucket. Compared only against the port's classic frames, not an original capture.

Related evidence: [src/eng3/level_config_data_39870.c](../src/eng3/level_config_data_39870.c).

<a id="o08"></a>
### O08 — MIXED: Layer graph, finite row window and lateral enumeration

Sources: ENG3 `eng3_20190` RVA `0x20190`, [src/eng3/track_unit_20010.cpp:428](../src/eng3/track_unit_20010.cpp#L428); ENG3 `eng3_204c0` RVA `0x204c0`, [src/eng3/track_unit_20010.cpp:515](../src/eng3/track_unit_20010.cpp#L515).

**Mechanism.** Camera angle chooses start row; spread is 0x4063b+0x4063c. Current layer, neighbours and a link layer are visited with width/extent/depth checks. Lateral loops start at camera column with limits 8 and 9; packed odd entries encode skip runs. The writer sets 0x4078c[layer].first/end/tick.

**Intent evidence.** Finite row/column search approximates a frustum; decoded graph membership and packed empty/skip entries may exclude unrelated or intentionally absent content. The same ranges also drive simulation (O09). This identifies source writers missing from the older bounded viewport fixture, not runtime table contents.

**Modern implementation.** Read existing decoded topology. Build render-only bounds/frustum visibility for valid instances on eligible layers; preserve authored membership, absent cells and state-based visibility. Never widen/write the engine range cells.

**Risk.** Rendering every layer may expose disconnected or hidden geometry; widening the original writer changes spawning.

**Original capture.** G100, G600. Views show the corridor, not the classification of every graph edge or excluded cell.

Related evidence: [renderer_contract/fixtures/viewport_visibility/viewport_visibility.md](../renderer_contract/fixtures/viewport_visibility/viewport_visibility.md).

<a id="o09"></a>
### O09 — MIXED: Range table also owns spawn/removal decisions

Sources: ENG3 `eng3_16550` RVA `0x16550`, [src/eng3/handlers_16240.cpp:525](../src/eng3/handlers_16240.cpp#L525); ENG3 `eng3_1c430` RVA `0x1c430`, [src/eng3/handlers_16240.cpp:3807](../src/eng3/handlers_16240.cpp#L3807); ENG3 `eng3_1c290` RVA `0x1c290`, [src/eng3/handlers_16240.cpp:3764](../src/eng3/handlers_16240.cpp#L3764).

**Mechanism.** range_first/end require the current tick, clamp negative rows then shift by 7. 0x16550 tests actor X against this range plus 0x100. 0x1c290/0x1c430 traverse placement records using it and dispatch creation/resource helpers with authored flags.

**Intent evidence.** This is a shared simulation/render boundary, not a renderer-only gate. A render visibility improvement must not change actor existence, resource timing or RNG.

**Modern implementation.** Leave original range writer/readers and gameplay cadence unchanged. Use a separate immutable render candidate set. Out-of-view actors that were never spawned cannot be invented by the renderer.

**Risk.** More render geometry in widescreen does not authorize extra actors, AI, spawning or resource work.

**Original capture.** No joined visible example. Saved frames cannot prove absent actor lifecycle or RNG; state-hash regression is needed if extraction changes.

<a id="o10"></a>
### O10 — APPROXIMATION: Cell-origin depth and lateral screen-stop gates

Sources: ENG3 `eng3_20c50` RVA `0x20c50`, [src/eng3/track_unit_20010.cpp:850](../src/eng3/track_unit_20010.cpp#L850); ENG3 `eng3_20ed0` RVA `0x20ed0`, [src/eng3/track_unit_20010.cpp:929](../src/eng3/track_unit_20010.cpp#L929); ENG3 `eng3_21390` RVA `0x21390`, [src/eng3/track_unit_20010.cpp:1060](../src/eng3/track_unit_20010.cpp#L1060); ENG3 `eng3_21a10` RVA `0x21a10`, [src/eng3/track_unit_20010.cpp:1211](../src/eng3/track_unit_20010.cpp#L1211).

**Mechanism.** Straight variants reject negative cell-origin depth and set scan-stop at X<0/X>0x160 or X>0x140/X<-0x20 depending on side. Curved 0x21390 rejects negative projected center depth; 0x21a10 requires camera center Z>=0x20 then uses Z>>2.

**Intent evidence.** Cell-center rejection and scan margins are coarse visibility shortcuts. They are not polygon clipping and can discard a face crossing the near plane.

**Modern implementation.** GPU homogeneous clipping plus conservative render-only cell bounds; depth test/write on for opaque. Retain original center arithmetic for scene checks, not render admission.

**Risk.** Only replace render decisions; original scan-stop publication feeds O08/O09. Curved and straight gates are different.

**Original capture.** G100. No near-plane crossing or widened-frustum original sequence is available.

<a id="o11"></a>
### O11 — APPROXIMATION: Parent/mesh depth gates before emission

Sources: ENG3 `eng3_24a80` RVA `0x24a80`, [src/eng3/render_unit_22f00.cpp:1478](../src/eng3/render_unit_22f00.cpp#L1478); ENG3 `eng3_24b00` RVA `0x24b00`, [src/eng3/render_unit_22f00.cpp:1501](../src/eng3/render_unit_22f00.cpp#L1501); ENG3 `eng3_23d90` RVA `0x23d90`, [src/eng3/render_unit_22f00.cpp:898](../src/eng3/render_unit_22f00.cpp#L898); ENG3 `title_17bf0` RVA `0x22e40`, [src/title/r17ad0.c:123](../src/title/r17ad0.c#L123).

**Mechanism.** 0x24a80 first checks high-X>>7 against indexed lower<=X<upper, then projects and accepts signed depth 0x20..0x640. 0x24b00 uses asymmetric X/scale margin and produces translation Z/4. Mesh admission 0x23d90 accepts depth 1..0x680. Rejection sets output flag 0x08/zero depth in selected callers.

**Intent evidence.** Finite positive-depth ranges avoid invalid projection and OT addresses. The indexed interval portion belongs to MIXED O08, not a proven pure frustum. The fixture establishes no parent projected-XY screen test.

**Modern implementation.** Render-only GPU near/far clipping and conservative bounds for decoded valid meshes, Z on for opaque. Preserve original visibility-result writes and their gameplay/resource consumers in simulation.

**Risk.** Far cut can also hide unfinished level geometry; distance shade is REQUIRED O22. Do not simply drop every parent check and expose all layers.

**Original capture.** G100. No capture identifies the exact rejected parent or far-plane boundary.

Related evidence: [renderer_contract/fixtures/viewport_visibility/viewport_visibility.md](../renderer_contract/fixtures/viewport_visibility/viewport_visibility.md).

<a id="o12"></a>
### O12 — APPROXIMATION: Child positive-depth predicates

Sources: ENG3 `title_19470` RVA `0x24770`, [src/eng3/render_unit_22f00.cpp:1324](../src/eng3/render_unit_22f00.cpp#L1324); ENG3 `title_194e0` RVA `0x247e0`, [src/eng3/render_unit_22f00.cpp:1339](../src/eng3/render_unit_22f00.cpp#L1339); ENG3 `title_17bf0` RVA `0x22e40`, [src/title/r17ad0.c:123](../src/title/r17ad0.c#L123).

**Mechanism.** Transform/project writes child XY and signed depth WORD, then accepts strictly >0x40. Rotated child helper uses the same threshold. Handler 3 skips A410/8DA0 on false. Handler 2 has different traversal behavior; do not infer identical child filtering.

**Intent evidence.** A single child point is an approximation to full sprite/mesh near-plane clipping, not an authored layer.

**Modern implementation.** Clip decoded child geometry in the GPU and use conservative bounds; preserve authored child presence and parent state separately.

**Risk.** Do not re-run child callbacks to recover missing faces. Compound-object list order still matters for transparency.

**Original capture.** G100. No saved capture isolates an individual child threshold crossing.

Related evidence: [renderer_contract/eng3_handlers.md](../renderer_contract/eng3_handlers.md).

<a id="o13"></a>
### O13 — MIXED: Back-face test, authored sidedness and conditional face hiding

Sources: ENG3 `eng3_206f0` RVA `0x206f0`, [src/eng3/track_unit_20010.cpp:601](../src/eng3/track_unit_20010.cpp#L601); ENG3 `eng3_23ef0` RVA `0x23ef0`, [src/eng3/render_unit_22f00.cpp:959](../src/eng3/render_unit_22f00.cpp#L959); TITLE `title_18bf0` RVA `0x18bf0`, [src/title/u17cb0.cpp:917](../src/title/u17cb0.cpp#L917).

**Mechanism.** Track faces run screen-area NCLIP with a per-cell winding bit; actor-face positive clip rejects in ENG3 (opposite sign in ENG1/TITLE). Actor face w&8 plus w&1 bypasses NCLIP; w&8 plus w&4 skips when 0x3fc7c==0; w&0x40 permits the second triangle test.

**Intent evidence.** Ordinary NCLIP approximates visible sidedness; explicit bypass/conditional flags encode material or visibility intent. Original instructions at 0x24060..0x2408a confirm the conditional global test. The global writer/meaning is unresolved.

**Modern implementation.** Use GPU face culling with recovered winding and per-face sidedness. Retain conditional-face enable state independently of the frustum; carry quad topology consistently. Do not indiscriminately turn on every culled face.

**Risk.** The second-triangle rule is not proof every w&0x40 surface is double-sided. Wrong winding removes the whole corridor; lifting conditional hiding exposes intentional internals.

**Original capture.** G100, E300. Captures show visible front surfaces, not which faces used bypass/conditional flags.

<a id="o14"></a>
### O14 — APPROXIMATION: Screen-edge bounds and raster clipping

Sources: ENG3 `eng3_23720` RVA `0x23720`, [src/eng3/render_unit_22f00.cpp:581](../src/eng3/render_unit_22f00.cpp#L581); ENG3 `title_19570` RVA `0x24a00`, [src/eng3/render_unit_22f00.cpp:1423](../src/eng3/render_unit_22f00.cpp#L1423); ENG3 `title_02dc0` RVA `0x8da0`, [src/title/u02b70.c:214](../src/title/u02b70.c#L214).

**Mechanism.** Sprite dispatcher uses 320x240 tests and a frame-box predicate unless flag 0x80000 bypasses it; flags&8 permit a second pass=1 extent test. Mesh extent helper uses focal, scale and depth. Host rasterizers crop final pixel loops.

**Intent evidence.** These fixed-size edge tests save CPU work. Full-viewport clipping is a GPU task. The intentional object-band scissors in O15 are distinct.

**Modern implementation.** Conservative sprite/mesh bounds in the target viewport followed by GPU clipping; retain source-space overlay anchors. No blanket scaling of emitted packets can recover rejected objects.

**Risk.** The original frame-box return expression is not automatically a conventional AABB overlap test. Avoid copying it into a widened scene frustum.

**Original capture.** G100, G600. Screen-edge context only; no capture proves an offscreen object or exact culling branch.

Related evidence: [renderer_contract/sprite_geometry.md](../renderer_contract/sprite_geometry.md).

<a id="o15"></a>
### O15 — REQUIRED: Object clip-band bracketing

Sources: ENG3 `eng1_058e0` RVA `0xa760`, [src/eng1/sprite_unit_03cd0.c:1454](../src/eng1/sprite_unit_03cd0.c#L1454); ENG3 `eng1_059f0` RVA `0xa870`, [src/eng1/sprite_unit_03cd0.c:1496](../src/eng1/sprite_unit_03cd0.c#L1496); ENG3 `eng3_08ca0` RVA `0x8ca0`, [src/title/u02b70.c:171](../src/title/u02b70.c#L171); ENG1 `eng1_058e0` RVA `0x58e0`, [src/eng1/sprite_unit_03cd0.c:1454](../src/eng1/sprite_unit_03cd0.c#L1454).

**Mechanism.** Flag 0x10000 brackets drawing with F3 drawing-area records. Projected object Y/offset determines a band, clamped to 0..0xef; 0x20000 selects upper/lower behavior and 0x40000 can adjust sprite Y. Due to prepend, the last emitted band packet is consumed before draw and the earlier full-area packet after it.

**Intent evidence.** This deliberately hides a portion of one object, even when it lies inside the screen and passes Z. It is not replaceable by viewport/frustum clipping.

**Modern implementation.** Extract per-item semantic clip mask and transformed band boundary; use scissor for axis-aligned original framing or stencil/clip plane when appropriate. Keep depth policy of the underlying item; restore clipping after it.

**Risk.** Batching across the bracket leaks clipping into another actor. Replacing with depth may reveal submerged/behind-plane sprite portions; the exact visual scenario is not joined.

**Original capture.** No joined visible example. No saved original capture isolates flag 0x10000 and its band. Obtain a targeted effect/occlusion scene.

Related evidence: [renderer_contract/state.md](../renderer_contract/state.md).

<a id="o16"></a>
### O16 — REQUIRED: Ground shadow / planar sprite projection

Sources: ENG3 `title_02dc0` RVA `0x8da0`, [src/title/u02b70.c:214](../src/title/u02b70.c#L214); ENG3 `eng3_231a0` RVA `0x231a0`, [src/eng3/render_unit_22f00.cpp:354](../src/eng3/render_unit_22f00.cpp#L354); ENG1 `eng1_30790` RVA `0x30790`, [src/eng1/render_unit_30010.cpp:599](../src/eng1/render_unit_30010.cpp#L599); TITLE `title_17f50` RVA `0x17f50`, [src/title/u17cb0.cpp:359](../src/title/u17cb0.cpp#L359).

**Mechanism.** After the normal sprite, flags&8 emits a second FT4 pass through 0x231a0. Matrix 0x394b8 rotates sprite XY into the ground plane (X scale 8192; Y maps to -Z); local Z=0, translation includes +0x28*2. Color/tag is 0x2e000000. Both passes select the actor bucket, so prepend places this pass before the normal sprite.

**Intent evidence.** Explicit second geometry plus dark blended color and horizontal plane is strong shadow intent. G100/G600 show a dark ground silhouette below/right of Hercules. This is a visual example, not a producer-to-pixel trace.

**Modern implementation.** Preserve the authored planar silhouette, offset, texture mask and indexed blend. Draw over receiving opaque ground with depth read on, write off and a small verified receiver bias; order before its owner sprite. Prefer this art over inventing dynamic shadow-map lighting.

**Risk.** Always-on-top shadow crosses walls/HUD. Opaque depth writes from a shadow can hide the character. Exact receiver/offset association still needs L2 evidence.

**Original capture.** G100, G600.

Related evidence: [src/eng3/matrix_initializers_394b8.c](../src/eng3/matrix_initializers_394b8.c), [renderer_contract/indexed_blend.md](../renderer_contract/indexed_blend.md).

<a id="o17"></a>
### O17 — REQUIRED: Paired-frame and attached-part order tricks

Sources: ENG3 `eng3_08ca0` RVA `0x8ca0`, [src/title/u02b70.c:171](../src/title/u02b70.c#L171); ENG3 `eng1_05370` RVA `0xa470`, [src/eng1/sprite_unit_03cd0.c:1202](../src/eng1/sprite_unit_03cd0.c#L1202); TITLE `title_02cc0` RVA `0x2cc0`, [src/title/u02b70.c:129](../src/title/u02b70.c#L129); TITLE `title_04470` RVA `0x4470`, [src/title/u02b70.c:1130](../src/title/u02b70.c#L1130).

**Mechanism.** Flags 0x8000000/0x4000000 choose which of two frame identities is emitted first, with saved/restored +0x34/+0x46 and alternate +0x36/+0x48. Pool flag 0x800000 links an attached +0x60 partner before or after its owner according to partner 0x4000000. List prepend and OT prepend both affect final order.

**Intent evidence.** Explicit alternate ordering encodes intentional overlaps, especially transparent sprite parts; this is not recoverable by sorting their identical world transforms.

**Modern implementation.** Snapshot both frame/part identities with parent relation and final relative composition order. Keep atomic ordering for 2D/transparent parts; depth test by owner but no per-part opaque depth write unless justified.

**Risk.** L2 extraction must read post-update state without repeating the save/draw/restore logic or moving the shared actor. Same transform does not make parts interchangeable.

**Original capture.** TCARD, G100. Visible composite characters provide context; no current frame proves a particular flag combination.

<a id="o18"></a>
### O18 — REQUIRED: Compound-object span and child order

Sources: ENG3 `eng3_22f00` RVA `0x22f00`, [src/eng3/render_unit_22f00.cpp:201](../src/eng3/render_unit_22f00.cpp#L201); ENG3 `title_17b90` RVA `0x22de0`, [src/title/r17ad0.c:103](../src/title/r17ad0.c#L103); ENG3 `title_17bf0` RVA `0x22e40`, [src/title/r17ad0.c:123](../src/title/r17ad0.c#L123).

**Mechanism.** Mode 4 walks 16-byte spans; flags control accumulated rotations and per-span positions, resources and child dispatch. Modes 2/3 traverse ordered child pointer lists. Nonzero mode selects one of six original handlers at 0x35010.

**Intent evidence.** Authored span/child structure and transforms are scene data. Order is required where parts overlap transparently; physical opaque occlusion can use depth.

**Modern implementation.** Retain source child ordinal, local transform, parent identity and mode as composition metadata. Use depth for opaque parts and stable order for transparent/coplanar pieces.

**Risk.** Do not flatten compound objects into a guessed billboard, or mistake handler-3 matrix setup for an F3 screen-clip command.

**Original capture.** G100. No capture/asset association of specific span or child IDs.

Related evidence: [renderer_contract/eng3_handlers.md](../renderer_contract/eng3_handlers.md).

<a id="o19"></a>
### O19 — REQUIRED: Semitransparency and zero-source cutouts

Sources: ENG3 `eng3_23b00` RVA `0x23b00`, [src/eng3/render_unit_22f00.cpp:779](../src/eng3/render_unit_22f00.cpp#L779); ENG3 `eng3_23440` RVA `0x23440`, [src/eng3/render_unit_22f00.cpp:457](../src/eng3/render_unit_22f00.cpp#L457); ENG3 `eng3_206f0` RVA `0x206f0`, [src/eng3/track_unit_20010.cpp:601](../src/eng3/track_unit_20010.cpp#L601); EXE `host_0ac60` RVA `0xac60`, [src/pc/host_gpu_0a3a0.c:180](../src/pc/host_gpu_0a3a0.c#L180).

**Mechanism.** Actor flag 4 selects 0x2e vs 0x2c; flags&3 select tpage blend bits 5..6. Track face bit 0x20 selects blended FT4/GT4. Sprite HUD mode 4 selects 0x66. Host consumes destination-dependent indexed lookup blends; zero sampled source skips stores, while shade-to-zero is not identical to transparent source.

**Intent evidence.** Destination-dependent blend is noncommutative. Transparent texture holes in foliage, sprites, panels and ground shadow preserve underlying art; generic opaque texture rectangles are wrong.

**Modern implementation.** Alpha-test index zero before depth writes for opaque cutouts. Transparent pass: depth read on/write off for world, sorted back-to-front within owner constraints and stable ties; depth off for 2D. Preserve selected blend/shade/CLUT semantics rather than assuming ordinary source-over alpha.

**Risk.** A global transparent-last pass can change interleaved authored occluders. Keep explicit local composition constraints and verify against originals; all four blend modes lack a visible capture matrix.

**Original capture.** G100, G600, E300. Visible holes/shadow support art intent; mode-specific translucent effects lack joined original examples.

Related evidence: [renderer_contract/indexed_blend.md](../renderer_contract/indexed_blend.md), [renderer_contract/pixels.md](../renderer_contract/pixels.md).

<a id="o20"></a>
### O20 — REQUIRED: HUD status panel slot and intra-panel reverse order

Sources: ENG3 `eng3_250f0` RVA `0x250f0`, [src/eng3/handlers_25040.c:205](../src/eng3/handlers_25040.c#L205); ENG3 `eng3_25620` RVA `0x25620`, [src/eng3/handlers_25040.c:304](../src/eng3/handlers_25040.c#L304); ENG1 `dispatch_local_33620` RVA `0x33620`, [src/eng1/draw_commands.c:79](../src/eng1/draw_commands.c#L79).

**Mechanism.** ENG3 panel sprites and final E1 use frame+0x2070 = ot[0x7fa]. ENG1 uses frame+0x1374 = ot[0x4bb]. Call order builds borders/fills/caps; prepend reverses consumption. Mode 4 is blended. Depth-4 actors can share these same buckets.

**Intent evidence.** Fixed screen coordinates and distinct panel art establish explicit UI ownership. G100/G600 show bars along the bottom; E300 has the panel at the top. A numeric slot alone does not put every same-slot actor behind the HUD.

**Modern implementation.** Depth test/write off for panel items; preserve border/fill/highlight composition order and material state, with source logical coordinates/anchors. Resolve shared-slot actor/HUD order from actual producer order, not a new unconditional UI-last assumption.

**Risk.** Overlaying the whole classic 320x240 image hides the modern scene. Treat panel pieces separately. Preserve per-level panel positioning.

**Original capture.** G100, G600, E300.

Related evidence: [renderer_contract/screen_ownership.md](../renderer_contract/screen_ownership.md).

<a id="o21"></a>
### O21 — REQUIRED: Dialog, pause/demo text and glyph order

Sources: ENG3 `dispatch_local_1f40` RVA `0x7330`, [src/eng1/level_frame_01e50.c:277](../src/eng1/level_frame_01e50.c#L277); ENG1 `dispatch_local_2450` RVA `0x2450`, [src/eng1/level_frame_01e50.c:452](../src/eng1/level_frame_01e50.c#L452).

**Mechanism.** State-driven dialog strings and blink phases generate glyph sprites using mode/CLUT selection; script chooses fixed XY and selected/unselected appearance. ENG3 dialog data is at 0x35010-adjacent tables, with PAUSED/CONTINUE/QUIT/etc.

**Intent evidence.** The visible words, blink timing and selection state are composition intent, independent of world Z. The shared ENG3 dispatcher is selected at RVA 0x7330 (not its ENG1 address).

**Modern implementation.** Depth off; explicit text item list preserving glyph order and original atlas/CLUT. Observe existing state, do not advance blink clocks in rendering.

**Risk.** Saved neutral gameplay has no pause/menu overlay; desktop TextOut is a separate route O31.

**Original capture.** No joined visible example. No original pause/dialog capture in the selected image set; targeted integrator capture needed.

<a id="o22"></a>
### O22 — REQUIRED: Distance shading, palette state and opening fades

Sources: ENG3 `eng3_206f0` RVA `0x206f0`, [src/eng3/track_unit_20010.cpp:601](../src/eng3/track_unit_20010.cpp#L601); ENG3 `eng3_23b00` RVA `0x23b00`, [src/eng3/render_unit_22f00.cpp:779](../src/eng3/render_unit_22f00.cpp#L779); ENG3 `eng1_color_fade_step_5d50` RVA `0xacb0`, [src/eng1/sprite_unit_03cd0.c:1623](../src/eng1/sprite_unit_03cd0.c#L1623); ENG1 `eng1_color_profile_5dc0` RVA `0x5dc0`, [src/eng1/color.c:185](../src/eng1/color.c#L185).

**Mechanism.** Cell depth selects a clamped shade level and LUT inputs independently of OT. Actor lighting uses cell flags/shade corners/ambient and +0x4a. ENG3 fade step updates color grids and host shade slot before frame building. G001 is nearly black while the same palette is used at G100.

**Intent evidence.** Distance attenuation, per-object shade and whole-image remap are intentional appearance. Replacing far gates must not discard fog/shading. Color-grid fade and final host remap are separate contributors.

**Modern implementation.** Snapshot palette, selected shade/blend data and fade state at tick boundary; apply at the original local/global scopes. Final remap occurs after composition when active; depth off for that final operation.

**Risk.** Do not infer a linear RGB fade or black alpha quad from dark pixels alone. Gamma/CLUT and aliasing may affect every visible layer differently.

**Original capture.** G001, G100.

Related evidence: [renderer_contract/palette.md](../renderer_contract/palette.md), [renderer_contract/screen_ownership.md](../renderer_contract/screen_ownership.md).

<a id="o23"></a>
### O23 — REQUIRED: OT state packets and live callback ordering

Sources: EXE `host_0ac60` RVA `0xac60`, [src/pc/host_gpu_0a3a0.c:180](../src/pc/host_gpu_0a3a0.c#L180); EXE `host_0a8f0` RVA `0xa8f0`, [src/pc/host_gpu_0a3a0.c:106](../src/pc/host_gpu_0a3a0.c#L106).

**Mechanism.** E1 changes page/blend state; F3 changes drawing area; command 01 invokes A8F0 VRAM move and may synchronously service BD80. AC60 reloads a callback-mutated next link at 0xaca2. Tag 0x68 refreshes group-0x60 page state but does not rasterize a tile on this PC consumer.

**Intent evidence.** These are ordered state/resource dependencies, not geometric visibility or visible-pixel count. A 0x68 record is not proof of a white marker in the scene.

**Modern implementation.** L2 snapshots contain effective immutable materials, clip scopes and resource versions after original updates; renderer must not execute callbacks or replay gameplay. Preserve classic live traversal unchanged. Use O06/O15 for intentional clips.

**Risk.** Skipping apparently nondrawing packets loses page selection, synchronization and resource mutation. Unresolved packet state cannot become a guessed layer.

**Original capture.** No joined visible example. No frame capture can identify a nondrawing packet; connected original fixture supplies control-order evidence.

Related evidence: [renderer_contract/composition_ordering.md](../renderer_contract/composition_ordering.md), [renderer_contract/module_packets.md](../renderer_contract/module_packets.md).

<a id="o24"></a>
### O24 — REQUIRED: Frame clear, remap and presentation order

Sources: EXE `host_0ac60` RVA `0xac60`, [src/pc/host_gpu_0a3a0.c:180](../src/pc/host_gpu_0a3a0.c#L180); EXE `graphics_native_069a0` RVA `0x69a0`, [src/pc/graphics_palette.cpp:21](../src/pc/graphics_palette.cpp#L21).

**Mechanism.** AC60 optionally clears, locks, traverses, requests 70C0(0xff) remap, unlocks and presents, then BD80. 69A0 palette application unlocks/clears/presents before applying palette entries. Remap has a guard and can skip pixel work.

**Intent evidence.** Clears overwrite prior contents; post-composition remap affects the existing image. Pre-apply presentation uses the preceding palette, as documented by the oracle.

**Modern implementation.** Explicit clear/composition/final-color/present phases preserving observed palette epochs. Modern presentation may run independently, but must consume a complete immutable scene/global-effect state.

**Risk.** Do not invent an extra clear that erases retained content, apply palette one frame early, or count every remap request as executed pixels.

**Original capture.** G001, G100. Still captures show results; the temporal sequence comes from the original-backed caller/fixture evidence.

Related evidence: [renderer_contract/composition_ordering.md](../renderer_contract/composition_ordering.md), [renderer_contract/screen_ownership.md](../renderer_contract/screen_ownership.md).

<a id="o25"></a>
### O25 — REQUIRED: Catch-up draw suppression is not object visibility

Sources: EXE `host_0ac60` RVA `0xac60`, [src/pc/host_gpu_0a3a0.c:180](../src/pc/host_gpu_0a3a0.c#L180).

**Mechanism.** Host BA01FC skips pixel services/presentation but does not skip OT traversal and callbacks. Source port passes suppression through the classic renderer seam.

**Intent evidence.** This is scheduler/side-effect ordering, distinct from frustum culling. Skipping the simulation step or callback path would change game state.

**Modern implementation.** Keep simulation/host service cadence unchanged and let modern rendering consume snapshots on its own cadence. Do not treat suppressed classic frames as hidden scenes.

**Risk.** Presentation ordinal is not automatically simulation tick; counter mapping is required for capture comparisons.

**Original capture.** No joined visible example. Suppressed iterations have no presented frame by definition.

Related evidence: [renderer_contract/frame_pacing.md](../renderer_contract/frame_pacing.md), [port/render/scene_frame.md](../port/render/scene_frame.md).

<a id="o26"></a>
### O26 — MIXED: ENG1 row/section traversal and authored stop markers

Sources: ENG1 `dispatch_local_2da90` RVA `0x2da90`, [src/eng1/mesh_traversal.c:29](../src/eng1/mesh_traversal.c#L29); ENG1 `dispatch_local_2e3b0` RVA `0x2e3b0`, [src/eng1/mesh_prepare.c:23](../src/eng1/mesh_prepare.c#L23); ENG1 `dispatch_local_2e7a0` RVA `0x2e7a0`, [src/eng1/mesh_prepare.c:140](../src/eng1/mesh_prepare.c#L140).

**Mechanism.** Mode-dependent layer counts (6 or 2), row extents (24 or 32), lateral limits (10 or 16), row/column stop flags, and packed empty-cell termination bits bound traversal. Mode 0 checks row extents; other modes wrap row&0x3f. Visible bounds 0x70e6c are published.

**Intent evidence.** Finite scans and projected XY stop flags approximate visibility. Mode/layer membership, wrap topology, authored stop bits and shared bounds may also constrain valid world/activation; those cannot be erased indiscriminately.

**Modern implementation.** Depth/frustum cull valid decoded level geometry separately; preserve topology and original simulation bounds publication. Keep the existing transform/curve interpretation and render-only winding.

**Risk.** Training does not cover every ENG1 mode; widening row bounds without checking their simulation readers violates the shared-state constraint.

**Original capture.** E300. Forest image is context only; no saved capture identifies a specific stop marker or wrapped section.

<a id="o27"></a>
### O27 — MIXED: ENG1 tile/background priority and backdrop sprites

Sources: ENG1 `eng1_tile_draw_2ff0` RVA `0x2ff0`, [src/eng1/tile_draw_2ff0.c:158](../src/eng1/tile_draw_2ff0.c#L158); ENG1 `eng1_frame_target_01efa0` RVA `0x1efa0`, [src/eng1/color_transition_init.c:153](../src/eng1/color_transition_init.c#L153); ENG1 `eng1_native_code_target_001efe0` RVA `0x1efe0`, [src/eng1/color_transition_init.c:164](../src/eng1/color_transition_init.c#L164).

**Mechanism.** Tile word high-byte bit0 selects bucket 0/1, independent of physical depth; emitter uses page/color class and wrap runs. 1efa0 emits two dedicated distant sprites then prepends frame+0x70 at bucket 1. 1efe0 additionally admits its backdrop only for a camera-relative wrapped delta in 1024..3072.

**Intent evidence.** Resource priority bits and explicit early slots define required composition. The camera-relative backdrop admission may combine repeat/behind-camera suppression with coarse visibility, so the complete mechanism is MIXED.

**Modern implementation.** Depth off for verified 2D backdrop/tile layers; retain bucket0-before-bucket1 relationship and camera-relative parallax/repeat intent. Opaque 3D foreground goes through depth. Evaluate backdrop angular gate semantics before changing visibility.

**Risk.** An early bucket bit is not evidence of foreground over actors; here both are early. Do not turn the two tile classes into arbitrary UI layers.

**Original capture.** E300. No exact tile-to-pixel or backdrop-sprite identity in this image.

Related evidence: [renderer_contract/screen_ownership.md](../renderer_contract/screen_ownership.md).

<a id="o28"></a>
### O28 — APPROXIMATION: ENG1/TITLE numerical depth admission and average sorting

Sources: ENG1 `title_195f0` RVA `0x320d0`, [src/eng1/render_unit_30010.cpp:1685](../src/eng1/render_unit_30010.cpp#L1685); ENG1 `eng1_313e0` RVA `0x313e0`, [src/eng1/render_unit_30010.cpp:1135](../src/eng1/render_unit_30010.cpp#L1135); ENG1 `eng1_31540` RVA `0x31540`, [src/eng1/render_unit_30010.cpp:1196](../src/eng1/render_unit_30010.cpp#L1196); TITLE `title_18a90` RVA `0x18a90`, [src/title/u17cb0.cpp:856](../src/title/u17cb0.cpp#L856); TITLE `title_18bf0` RVA `0x18bf0`, [src/title/u17cb0.cpp:917](../src/title/u17cb0.cpp#L917).

**Mechanism.** ENG1 parent accepts 1..0x480; mesh admission 0x313e0 accepts 1..0x440. ENG1 actor OT base is 0x4bf; mesh world base 0x4ff. TITLE mesh gate (depth-1)<=0x47e means 1..0x47f and actor-face sort clamps to 0x4fe. Child gates use >0x40. Explicit mode depths remain O04.

**Intent evidence.** Finite thresholds protect projection and OT; scalar face averages approximate per-pixel occlusion. Family-origin differences are separately MIXED in O34.

**Modern implementation.** GPU depth/clipping for world geometry; keep authored 2D/priority semantics and simulation visibility flags. Do not copy ENG3 mask/base/threshold constants into ENG1 or TITLE.

**Risk.** TITLE consists largely of deliberately composed screen objects; classify owners before applying Z globally.

**Original capture.** E300, TCARD. No original threshold-crossing example supplied.

<a id="o29"></a>
### O29 — REQUIRED: TITLE screen cards, overlays and authored depth slots

Sources: TITLE `title_01de0` RVA `0x1de0`, [src/title/u01de0.c:92](../src/title/u01de0.c#L92); TITLE `title_02090` RVA `0x2090`, [src/title/u01de0.c:154](../src/title/u01de0.c#L154); TITLE `title_028c0` RVA `0x28c0`, [src/title/u01de0.c:354](../src/title/u01de0.c#L354); TITLE `title_02b70` RVA `0x2b70`, [src/title/u02b70.c:90](../src/title/u02b70.c#L90).

**Mechanism.** Background split sprites, overlay sprites and flat blended rectangles accept explicit depth/slot, prepend E1 before their draw, and use direct screen XY. TITLE controller/sequence code requests low-slot cards and high-slot 0x4fe overlay transitions. Character screen actors use depth4.

**Intent evidence.** TCARD shows Meg over illustrated figures and readable text inside decorative bands. Scene roles come from the writer/caller, not 0x64/FT4 packet family. Authored depth and script order compose these elements.

**Modern implementation.** Ordered 2D passes, depth test/write off, source-space anchors and per-item material/fade. Preserve sequence-local crossfade order; do not depth-sort these by a fabricated 3D camera.

**Risk.** Global UI-last loses interleaved story characters/background overlays. TITLE 01dd0 is an empty helper, not the ENG1/ENG3 clip-band service.

**Original capture.** TCARD.

Related evidence: [renderer_contract/title_handlers.md](../renderer_contract/title_handlers.md), [renderer_contract/screen_ownership.md](../renderer_contract/screen_ownership.md).

<a id="o30"></a>
### O30 — REQUIRED: TITLE crossfades, wave grid and scripted visibility

Sources: TITLE `title_028c0` RVA `0x28c0`, [src/title/u01de0.c:354](../src/title/u01de0.c#L354); TITLE `title_023c0` RVA `0x23c0`, [src/title/u01de0.c:224](../src/title/u01de0.c#L224).

**Mechanism.** Sequence 1 independently fades two card sources with 01de0(depth0/1) and changes actor shade. The title overlay controller uses 028c0(...,depth=0x4fe). 023c0 initializes a 25x25 wave grid/24x24 quads used as a distorted textured transition.

**Intent evidence.** Script-selected image visibility, wipe/crossfade deformation and shade are designed animation, not visibility approximations. The numeric grid can be rendered by GPU, but its source animation is retained.

**Modern implementation.** Snapshot transition geometry/state and ordered card sources; depth off for card/overlay effects. Keep fade clocks in simulation. GPU interpolation may render the same deformation at native resolution.

**Risk.** A single final black overlay cannot reproduce independent source crossfades or a deformed card. Specific original transition images remain unreviewed.

**Original capture.** TCARD. TCARD is a composed card, not a verified wave-grid or crossfade frame.

Related evidence: [src/title/seq1.c](../src/title/seq1.c).

<a id="o31"></a>
### O31 — REQUIRED: Movies and independent desktop/backbuffer text

Sources: EXE `host_05450` RVA `0x5450`, [src/pc/host_movie_05350.cpp:89](../src/pc/host_movie_05350.cpp#L89); EXE `host_06440` RVA `0x6440`, [src/pc/host_graphics_06440.cpp:30](../src/pc/host_graphics_06440.cpp#L30).

**Mechanism.** Movie slot148/EXE5450 copies decoded indexed rows directly into the locked view after palette operations, then presents; later restores palette. Slot149/EXE6440 TextOutA targets GetDC(NULL) in windowed mode or attached backbuffer DC fullscreen. These bypass the OT.

**Intent evidence.** Independent visible writers cannot be inferred as a topmost world/UI packet. Local movie ordering is documented; chronology against an arbitrary OT frame and actual text pixels remains unproved.

**Modern implementation.** Modern host explicitly owns movie/image/text presentation epochs and palette changes. Depth off. Port snapshots/extraction must not drop those writers or assume every presentation came from slot89.

**Risk.** A preserved OT does not prove complete visible-output ownership; do not fabricate TextOut triggers or movie dimensions/capacity.

**Original capture.** No joined visible example. No reviewed original movie/TextOut frame in this lane; writer-level static contracts only.

Related evidence: [renderer_contract/movie_writer.md](../renderer_contract/movie_writer.md), [renderer_contract/gdi_text_writer.md](../renderer_contract/gdi_text_writer.md), [renderer_contract/screen_ownership.md](../renderer_contract/screen_ownership.md).

<a id="o32"></a>
### O32 — REQUIRED: Actor enable/resource/state hiding

Sources: ENG3 `eng1_05370` RVA `0xa470`, [src/eng1/sprite_unit_03cd0.c:1202](../src/eng1/sprite_unit_03cd0.c#L1202); ENG3 `eng3_23ef0` RVA `0x23ef0`, [src/eng3/render_unit_22f00.cpp:959](../src/eng3/render_unit_22f00.cpp#L959); ENG3 `title_02dc0` RVA `0x8da0`, [src/title/u02b70.c:214](../src/title/u02b70.c#L214); TITLE `title_04470` RVA `0x4470`, [src/title/u02b70.c:1130](../src/title/u02b70.c#L1130).

**Mechanism.** Live-kind/0x80000000/frame-valid tests select draw lists; flags 0x800 and 0x10000000 select separate paths. Missing/unready resource, zero frame/count and context+0x40 suppress emission. Rejected/disabled objects can invoke clear/release helpers; this is not only frustum work.

**Intent evidence.** Actor lifecycle, script visibility and resource residency are authored/gameplay constraints. A full decoded mesh existing in memory does not authorize displaying it.

**Modern implementation.** Read immutable lifecycle/render-enable/resource state, preserving simulation clears/releases and update order. Frustum widening applies only to render-eligible scene instances; never instantiate guessed hidden actors.

**Risk.** Treating every absent classic primitive as culling reveals disabled parts, unspawned objects or stale reused pool slots.

**Original capture.** No joined visible example. Absence cannot be proven from pixels; requires actor/asset state evidence.

Related evidence: [renderer_contract/temporal_state.md](../renderer_contract/temporal_state.md).

<a id="o33"></a>
### O33 — APPROXIMATION: GTE integer projection, single-point clamp and coordinate narrowing

Sources: EXE `host_0b320` RVA `0xb320`, [src/pc/host_gte_0b2f0.c:42](../src/pc/host_gte_0b2f0.c#L42); EXE `host_0b740` RVA `0xb740`, [src/pc/host_gte_0b2f0.c:165](../src/pc/host_gte_0b2f0.c#L165).

**Mechanism.** Original GTE converts transformed coordinates to integer/WORD outputs; batch and single-point arithmetic differ, including the single-point small-Z clamp versus unclamped batch projection. Downstream NCLIP and screen gates operate on these rounded results.

**Intent evidence.** This is the raster pipeline approximation targeted by native L2 rendering. Preserve recovered camera/transform meaning while removing screen snapping and perspective loss.

**Modern implementation.** GPU transform/projection, subpixel geometry, near-plane clipping and perspective-correct sampling. Use original arithmetic only for classic/L1/L2 validation, never as the modern geometry source.

**Risk.** Do not change gameplay queries that reuse projected state or matrices. Read pre-projection scene data without repeating engine code.

**Original capture.** G100, E300. Still captures do not establish temporal jitter or exact clamp activation.

Related evidence: [renderer_contract/upstream_projection.md](../renderer_contract/upstream_projection.md), [renderer_contract/batch_reference.md](../renderer_contract/batch_reference.md).

<a id="o34"></a>
### O34 — MIXED: Different OT origins for world, actor and UI families

Sources: ENG1 `eng1_30a20` RVA `0x30a20`, [src/eng1/render_unit_30010.cpp:702](../src/eng1/render_unit_30010.cpp#L702); ENG1 `dispatch_local_2df20` RVA `0x2df20`, [src/eng1/control_unit_2c030.c:1060](../src/eng1/control_unit_2c030.c#L1060); ENG3 `eng3_23440` RVA `0x23440`, [src/eng3/render_unit_22f00.cpp:457](../src/eng3/render_unit_22f00.cpp#L457); ENG3 `eng3_206f0` RVA `0x206f0`, [src/eng3/track_unit_20010.cpp:601](../src/eng3/track_unit_20010.cpp#L601).

**Mechanism.** ENG1 world cells use base 0x4ff while actors use 0x4bf: a 0x40-bucket family offset in addition to the selected depth. ENG3 cells use 0x7ff-depth (clamped), actors 0x7fe-(depth&~3), and panel bucket 0x7fa; a forced depth-4 actor shares that panel head.

**Intent evidence.** Different origins and reserved priority space can encode both painter correction and intentional sprite/world placement. Their numeric difference alone does not establish a world-space distance or permission to discard it.

**Modern implementation.** Keep producer family and explicit order metadata. Recover actual camera-space transforms for Z; retain intentional family/overlay constraints for sprites and coplanar art. Retire a base bias only when an original-backed overlap proves it is an opaque-depth approximation.

**Risk.** Blindly converting every slot to one common Z coordinate changes actor/level ordering; blindly drawing all HUD last changes same-head ties.

**Original capture.** G100, E300. Images show resulting overlaps, not a joined per-family conflict at equal physical depth.

## Modern extraction requirements

The L2 SceneFrame should retain actual camera/geometry/transforms, render-enable and lifecycle identity, source material and texture version, palette/shade/blend state, per-face winding/visibility flags, per-item owner and child ordinal, explicit depth/priority override, authored face order offset, and clip scope. Read decoded engine data. Never replay a draw callback to discover an identity, re-run RNG, instrument a matched function, or use L0/L1 as the modern scene input.

A provisional implementation can draw the verified Gauntlet backdrop with depth off, opaque/cutout world geometry with depth test/write on, receiver-bound shadows and world translucency with depth read/no write plus explicit local order, and proven HUD/card owners with depth off. This is not a universal four-pass contract: shared-slot actors, conditional bands and interleaved transparent/opaque content require the recovered local constraints. Every sampled-zero cutout must avoid depth writes.

Replace only render admission. Keep engine row tables, actor activation/resource gates, simulation visibility flags, order of state mutations, and RNG unchanged. Render-only candidates/frustum bounds may be widened separately after authored topology and hidden geometry are understood. Pixel equality remains the classic criterion; source/state hashes and side-by-side semantic checks are the modern criterion.

## First blockers and smallest next experiments

1. O06: no joined original capture of the conditional Gauntlet backdrop band, its trigger and live-head state. Do not approve a fixed-layer translation for it.
2. O03/O13: authored per-face OT offsets and 0x3fc7c face hiding lack decoded-material/visibility-state-to-pixel associations; preserve them as mixed rules.
3. O08/O09: writer/readers identify shared row ranges statically; widening simulation publication remains unauthorized. No whole-level graph/hidden-geometry proof.
4. Original images cover Gauntlet, ENG1 Training and one TITLE card only; special clip bands, blend-mode combinations, other ENG3 levels, movies/text and transitions lack reviewed examples.

The integrator should obtain a targeted original O06 episode with frame hash, trigger cells, live OT head tokens and effective F3/E1 sequence, using the existing authorization/isolation gate. Join that to read-only L2 material/owner evidence. Next sample one flag-0x10000 actor, one nonzero face OT offset, one conditional hidden-face case and each blend mode. No game run is requested or performed by this lane.

## Verification and provenance

`python -B renderer_contract/tests/audit_viewport_visibility.py --repo-root . --exe work/discs/pc_install/HERCULES.EXE --eng3 assets/pc/HERCULES/ENG3.DLL --output work/campaign_r/rO/viewport_visibility.json` → PASS (fresh-file output; use a new filename to repeat).

`python -B work/campaign_r/rO/audit_spans.py` → four original image hashes and 20 compact static envelopes; no code execution.

`python -B work/campaign_r/rO/make_ordering.py` → validates source references and five saved raw capture hashes, then writes this report and evidence/renderer/ordering_2026_12_02.json. `verification.json` pins all evidence inputs and report files. Compiler calls: **0**. No processes started by the lane remain running. No build tree was created.
