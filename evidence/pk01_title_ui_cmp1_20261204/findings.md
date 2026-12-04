# pk01 TITLE UI and menu qualification

Frozen package base: 35e54475c31a8cc4a5d887fe462860e23cc208ad. The package changes evidence only; it changes no production source or recovery row.

## Classification

The consolidated report contains 98 functions across cmp1-01, cmp1-02, and cmp1-03: 95 VERIFIED_BEHAVIOURAL, 3 DISCREPANT, and no STRICT, PROVISIONAL, or UNSUPPORTED rows. The earlier 10 behavioral rows retain their existing fixture receipts. The 88 protected CODEGEN_SIMILAR rows each have a dual-compiler receipt under fixtures/protected_observable/.

## Fixture domain and method

The 88 native function bodies execute inside Unicorn. Every transfer outside the selected body is intercepted as a recording hook with seeded return values. The comparison covers ordered calls and arguments, memory digests at call boundaries, final writable module memory plus a 0x60000-byte synthetic arena, and return EAX. Inputs use declared scalar seeds, typed 4 KiB pointer prefixes, fixed pointer/global/table seeds, and bounded helper effects. Values outside those declared prefixes and capacities are outside the measured domain.

All 85 protected verified rows passed on native instructions, the recorded VC5 build, and pinned modern MSVC. Three protected rows have observable transcript mismatches on modern MSVC; their native and VC5 runs agree. No bytes were changed to address them because those source contributions are protected. Callee semantics are outside this fixture and remain separately qualified.

## Concrete discrepancies

- title.1ac10 (RVA 0x1ac10), u197f0.json, scalar_seed_0: native and VC5 call _title_0c4a0 with 0x3, 0x20, 0x20; modern calls with 0x20, 0x20, 0x3. The later _title_19a40 call, final writable memory, and return agree.
- title.06840 (RVA 0x6840), u06350.json, scalar_seed_0: modern adds memcpy(module+0x2c9c0, data+0x21000, 0), absent from native and VC5. Final writable memory and return agree.
- title.03da0 (RVA 0x3da0), u02b70.json, scalar_seed_2: modern adds memset(module+0x29590, 0x89, 0x7c); native and VC5 use inline stores. Final writable memory and return agree.

## Protected contribution identity

Fresh VC5 function contributions were checked before and after the fixture work: all 88 per-function hashes are identical across 12 compiler units. The same 88 rows retain their CODEGEN_SIMILAR metadata on the current main base. TITLE and ENG3 source/config paths have no drift between the fixture compilation base and 35e54475c31a8cc4a5d887fe462860e23cc208ad. The exact before/after diagnostics and identity receipt are packaged alongside the fixtures.
