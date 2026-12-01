# Bounded x86 differential verification

The pilot asked whether a single declarative fixture runner could compare fresh VC5 source with reviewed original PC entries and identify the first observed difference in a negative control. It compared 133 paired cases across three families. Each execution began at a selected function in a fresh Unicorn x86 VM. The original side mapped the recovery-pinned PE at its preferred base. The source side mapped selected fresh COFF contributions, with explicit fixture bindings for data and callees. No Windows image loader, original process, game window, DLL or EXE startup, or device API participated.

## Run a fixture

From the repository root in PowerShell, use the lane runner until it is installed at `scripts/differential.py`.

```powershell
$lane = 'work/campaign_s/v1'
$env:HERCULES_COMPILE_METRICS_DIR = 'work/campaign_s/compiler_events'
foreach ($family in 'eng1_actor_home','eng3_step_tolerance','host_pad_shim') {
    python -B "$lane/scripts/differential.py" $family "$lane/fixtures/$family.json" --output "$lane/receipts/$family.json"
    if ($LASTEXITCODE) { break }
}
```

An exact recovery ID filters the case matrix and keeps its declared helper contributions available.

```powershell
python -B "$lane/scripts/differential.py" exe.host_041a0 "$lane/fixtures/host_pad_shim.json" --output "$lane/host_pad_only.json"
```

Each invocation compiles each selected translation unit and flag set once, then reuses that fresh object for its cases. The temporary objects live beside the output and are removed on exit. `--original-root` points to the checkout holding the pinned original files when the source checkout lacks them. The runner uses the repository's PE/COFF readers, VC5 toolchain and include-closure checks, and existing Unicorn runtime verification. Its preferred-base mapping, stack sentinel, and COFF relocation follow the existing bounded and warm differential runners.

## Fixture schema

Use schema `1`. The top level declares `family`, `scope`, `functions`, `regions`, and `cases`. In `scope`, name the observed behavior, which data is native or synthetic, and which dependency bodies are stubbed. Recheck the original instructions for the entry extent, callees, addresses, access widths, and ABI. [ENG1 actor-home fixture](fixtures/eng1_actor_home.json)

| Field | Declaration |
| --- | --- |
| `functions` | Recovery IDs from one pinned x86 PE. Include every real helper that may execute. Each real helper entered after the initial call must have a `trace_helpers` signature. |
| `regions` | Named, disjoint ranges using `rva` for an address in the selected PE or `va` for an absolute fixture address. Each has a byte `size`, a `kind` of `buffer`, `global`, `resource`, or `rng`, and optional `writable` and `trace_writes` flags. |
| `initial` | Choose `fill` for a repeated byte, `hex` for exact bytes, `pe_rva` for file-backed PE bytes, or `file` with checkout-relative `path`, byte `offset`, and whole-file `sha256`. Omit to use zero fill. Read-only regions allow initialization before execution. |
| `writes` | Region defaults and per-case overrides use `[offset, width, value]`. Widths are `u8`, `u16`, and `u32` in little-endian order. Cases can seed pointer fields, globals, or RNG state this way. |
| `bindings` | Map candidate data symbols to declared fixture addresses. Use the native VA when both sides use the same storage. A region name such as `$actor` resolves to its VA. Selected recovery IDs supply the real code symbols. |
| `stubs` | Each named callee declares one `rva` or `va`, optional candidate `symbols` at that address, and `args`. Use a declared pointer cell to route indirect calls. Native instructions at the stub entry remain intact. Unicorn handles the boundary without executing the callee body. |
| `args` and `pop` | Callee argument signatures accept `u8`, `u16`, or `u32` from four-byte stack slots, or `ecx` and `edx`. Callee and top-level `pop` specify the byte count popped by the callee, excluding the return address. Default is zero. |
| `responses` and `default` | A stub can provide indexed responses plus a default for later calls. Cases may override the response list and must consume every explicit case response. Responses can set `eax`, `ecx`, or `edx` and write through `[target, offset, width, value]`. The target is a fixed or named address, or a zero-based `{"arg": n}` from the call. |
| `observe` | On a stub, list complete regions to snapshot before and after the synthetic response. On a real helper, list entry snapshots. Enable `trace_writes` on a region when exact write ordering and store widths are part of the comparison. |
| `cases` | Each names an `entry` and can set `vars`, `registers`, `args`, per-region `writes`, and `returns`. Entry registers are the seven general registers excluding ESP plus EFLAGS. Return views are `eax:u8`, `eax:u16`, `eax:u32`, and `edx:u32`. Omit return views for void functions. |
| `random_cases` | A case template plus `seed`, `count`, and a `generate` map of variables to inclusive `min`/`max` or discrete `choices`. Keep valid address, selector, and record domains explicit. The receipt includes each expanded input and the Python version. |

Numbers may be JSON integers or strings such as `"0x134"`. Use `"$name"` for case variables, fixture constants, and region addresses in scalar input positions. Model aliases inside one region when a machine access crosses their boundary. For original resource data, identify the slice independently before referencing it. A PE table used as common input measures its consumer under those bytes. Source data ownership and natural link placement need their own evidence.

The current loader supports selected `/Gy` i386 code contributions with `DIR32` and `REL32` relocations to named fixture addresses or selected code symbols. Object-local data and jump-table label relocations that need a separate COFF contribution layout fail at unresolved bindings. Split cross-image tests by entry image or extend the loader with a reviewed mapping. The runner guards execution extents, reads and writes to declared data or the harness stack, and nonvolatile registers and ESP at return. Stack scratch, instruction counts, and undeclared return registers are outside the comparison. The instruction limit and aggregate observation limits keep a fixture bounded.

## Read the receipt

The receipt records exact target, native extent, fresh object, relocated contribution, harness, fixture, compile-context, toolchain and runtime hashes. Each case includes its effective input, ordered real-helper and stub calls, ABI and selected return values, optional write transitions, and changes for every declared region. Stub records include observed arguments, the response actually applied, and named memory snapshots where requested.

Each memory delta contains every changed byte, grouped into contiguous runs with region-relative offsets and exact before/after hex. An empty delta means that region finished with its initial bytes. For a traced region, individual stores include before/after bytes and the number of callee entries already observed. The trace compares physical stores, including repeated writes and store widths. Use it where that precision belongs in the fixture. The current trace supports stores of up to eight bytes. Entry and exit deltas apply to every region whether individual stores are traced or not.

The global `first_divergence` identifies the first failing case in fixture order. Within a case, the runner compares calls, traced stores, completion and ABI, declared returns, then region bytes in declaration order. It retains each side's observations and reports the smallest differing byte offset in the first differing region. This is observation order. Causal diagnosis still requires examining the original and candidate at that boundary. Paired faults still fail a case. Exit status `0` means all selected cases passed, `1` means the receipt recorded a case failure, and `2` means the fixture or run could not produce a valid receipt.

## Pilot receipts

| Family | RECONSTRUCTED entries | Result | Observed boundary |
| --- | --- | --- | --- |
| ENG1 actor home-state | `eng1.eng1_10a40`, `eng1.eng1_10cc0` | 40/40 | Complete actor, real 32-word home-Z table, record and null-owner paths, scripted RNG and frame-call order, RNG-side record mutation and cursor wrap. [Receipt](receipts/eng1_actor_home.json) |
| ENG3 step tolerance | `eng3.eng3_1ec20` | 36/36 | Complete actor, sentinel and signed threshold edges, ordered arguments to the synthetic track query, and Y reloaded after a stub write. [Receipt](receipts/eng3_step_tolerance.json) |
| Host pad shim | `exe.host_041a0` | 57/57 | 30 pad cases and 27 already-matched RNG controls through `exe.host_04260` and `exe.host_04280`. Pad flags and edges, RNG bounds and carry transitions, no stubbed services. [Receipt](receipts/host_pad_shim.json) |

The synthetic controls distinguished a changed return, a changed final byte, a changed callee or argument, and different transient stores with the same final byte. They also detected an undeclared read and write, unexpected execution, instruction-budget exhaustion, a stack-pop mismatch, and a missing stub response. An archive-slice probe accepted a SHA-256-pinned read of `HERCULES.FS` and rejected a bad pin. A fresh host-family rerun reproduced every observation and relocated contribution hash. The raw COFF object hash differed across builds. Exact-ID selection ran 30 pad cases. A deliberately shortened pad fixture produced an exit-`1` receipt when both sides attempted the same out-of-scope read.

## Handoff

- Copy the lane `scripts/differential.py` to `scripts/differential.py`. The unified diff passed `git apply --check`. [Diff](differential.diff)
- Publish the `receipts/` and `fixtures/` directories under `evidence/behavior/differential_2026_12_01/`. Git clean-filter checks preserved all delivery bytes at their destination paths. Verify the staged Git blob hashes against the lane files and receipt provenance before committing.
- All four pilot entries retain their `RECONSTRUCTED` status. This work adds behavioral observations for 832 bytes of ledger extents, with two matched controls. It changes no game source, link dependencies, or matching acceptance.
- The ownership check used campaign claims, the earlier r1/r3 lane records, and existing differential scripts and evidence. The r1/r3 references to these entries were consistency or link records. No behavioral receipt for the selected entries was found.
- The final receipts use three compiler calls. The lane used 19 across development and verification.

Started at `7fd59af8b279d9f59ce8259fdcf9d91048fa7419` and finished at `48217916f7283cce476d8aeea4ed1af328a7796c`. Both snapshots had recovery SHA-256 `6952fcc1b69b772e6d95ded4724b83bcbf9cdf2f98a645ad851db7305ca737ad`. The receipts establish agreement for their finite fixtures and observed boundaries. They leave gameplay, whole-module, and universal equivalence open.
