# Fixture binding triage

Base `772eab571023c387f8eb60c92f6efa472c4170b4`, branch `lane/ref1`.
Question: which fixture/map differences are fixture mistakes, production bridge mistakes, or fixture rebasing that hides a source error?

**14 discrepancies resolved: 8 fixture wrong, 4 build wrong, 2 fixture-local.** Nine distinct files and nine symbols. Zero compiler calls, zero original/emulator execution, no source or ledger edits. Full instruction evidence, per-row recommendations, 12 affected/related class rows, and SHA-256 input pins are in `work/ref1/fixture_triage.json`. Original PE bytes and actual checkpoint `section_image.obj` files were read only. COFF symbol values below are offsets in `.hdata`, independently agreeing with the config RVAs.

## Six misleading ENG3 names: fixture wrong

All occur in `evidence/cmp1-15_rendering/fixtures/eng3_09da0.fixture.json`. Keep names; correct fixture region RVAs:

| Symbol | Fixture | Original and actual COFF | Exact original instruction VA and operand | Source line |
|---|---|---|---|---|
| `_g_264f0` | 264f0 | 39ab8 | 10009f1c `movsx esi, byte ptr [edx+10039ab8]` | sprite_cells_09da0.c:125 |
| `_g_264f8` | 264f8 | 39ac0 | 1000a166 `movsx ecx, byte ptr [ecx+10039ac0]` | :146 |
| `_g_26508` | 26508 | 39ad0 | 10009f2e `mov cl, byte ptr [eax+10039ad0]` | :128 |
| `_g_29590` | 29590 | 3f220 | 1000a045 `mov edi, 1003f220` | :172 |
| `_g_2df60` | 2df60 | 43180 | 10009e09 `mov edi, 10043180` | :63 |
| `_g_2d32c` | 2d32c | 42550 | 1000a033 `mov eax, dword ptr [10042550]` | :171 |

Source path is `src/eng3/sprite_cells_09da0.c`. The high-bit case branches at `10009de1` directly to `1000a0ec`, bypassing these imports. Therefore this does not contradict the measured skip-path behavior. The fixture's statement that other imports bind exact original ENG3 RVAs is false. Refresh fixture and dual provenance before using corrected evidence. Dependent class: `evidence/cmp1-15_rendering/classes.json`, `ENG3:09da0`, presently `VERIFIED_BEHAVIOURAL`.

## Four scroll-input discrepancies: build wrong

`_g_eng3_405b0` belongs at **405b0**, as its fixtures specify. Actual ENG3 bridge COFF and `config/eng3/section_image.json` put it at **405e8**, aliasing the distinct camera-Z scalar.

- ENG3 `10016c41`: `mov eax,[100405e8]`; `10016c4a`: `mov edi,[100405b0]`; following shifts are camera Z by 4 and scroll by 1. `src/eng3/handlers_16240.cpp:729` expresses those independent inputs correctly.
- ENG3 `100071a0`: `mov ecx,[100405b0]`; `100071a6`: `mov eax,[100405e8]`; shifts at `100071b2/100071b4` are 1/4. `src/eng3/handlers_023a0.c:2661` and :2662 agree.

Keep both pk22 `eng3_16c40` contract/fixture files and both px22 `eng3_071a0` contract/fixture files unchanged. Correct config `_g_eng3_405b0` to 405b0 and repair its false `recovery.json` diagnostic link binding under `eng3.eng3_16c40`. Neighboring recorded link values (`f5b03d8b`, `f304f8c1`, `58bf22b`, `89000001`) are further debt; independently audit them, do not transport them as native identities. Rebuild and protect accepted matches afterward.

Dependent finite classes `evidence/pk22_qualification/classes.json:eng3.eng3_16c40` and `evidence/px22_qualification/classes.json:eng3.071a0` remain limited to their correctly bound synthetic fixtures. They do not certify the currently wrong production bridge. Related own3 classes remain `UNSUPPORTED` for missing fixture bindings.

## Two kind-info discrepancies: fixture wrong

Change region RVA **6fee8 -> 3fbd0** in px22 `contract_eng3_05b40.json` and `eng3_05b40_fixture.json`. ENG3 `10005b6a` loads `eax,[edx*8+1003fbd0]`; actual bridge COFF agrees. Source: `src/eng3/handlers_023a0.c:2062`. RVA 6fee8 is ENG1's same-named table. State zero branches at `10005b62` to `10005bd1`, so the existing state-zero case never reads this table. Its finite call-order evidence is not contradicted; identity metadata needs correction and fresh receipt provenance. Dependent class: px22 `eng3.eng3_05b40`, presently `VERIFIED_BEHAVIOURAL`.

## Two ENG1 row discrepancies: fixture-local and source wrong at canonical base

Both cmp1_14 `eng1_30790_finite.json` and `eng1_tile_emission_with32810.json` bind `_g_actor_link_rows` at **72882**. Actual bridge and shared row owner place it at **72880**. Its struct is 12 bytes: live mask +0, second word +2, successors +4.

Original ENG1:

- `10030985`: `mov dx,word ptr [ebx+10072882]` (tpage, row+2).
- `100309e6`: `mov ax,word ptr [ebx+edx*2+10072884]` (successor, row+4).
- `10030c49`: `mov ax,word ptr [ebp+10072882]` (tpage, row+2).
- `10030ca8`: `mov dx,word ptr [ebp+ecx*2+10072884]` (successor, row+4).

Current `src/eng1/render_unit_30010.cpp:682` and :803 read `live_mask` (+0); comments incorrectly claim original row+0. Moving the fixture base +2 hides this error on selected paths and would also misplace successor accesses when reached. It does not repair production source.

Recommended concrete edits: use `unknown_002` (+2) for both tpage loads; correct comments; change both fixture region RVAs **72882 -> 72880**, retaining distinct sentinel bytes. Re-run both compilers plus a case that actually traverses successor links. The `VERIFIED_BEHAVIOURAL` classes in `evidence/cmp1_14_render_primitives/classes.json` for `eng1.eng1_30790` and `eng1.eng1_30a20` depend on the shifted fixtures; their documented alleged live-mask fixes must not be transported as canonical-base equivalence. Other related classes and exact dependency paths are in the JSON.

## Handoff

No investigation blocker. First integration blocker: the false ENG3 scroll binding and the ENG1 emitter field errors need integrator-owned corrections and fresh build/dual receipts. This read-only triage grants no matching acceptance and changes no class verdict. Pinned original hashes are ENG1 `01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757`, ENG3 `aefa1147deae55c4cb2290282f5142df00baa49a9cd59f671f7a3ce5b8b7fca7`; all remaining input hashes, including actual object files, are in the JSON.
