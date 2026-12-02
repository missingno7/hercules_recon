# Opt-in arena / VRAM write-coverage diagnostic

This diagnostic preserves the uncleared engine caches. It writes no engine
memory, patches no instructions and adds no calls to matched source. It is
**not a complete memory-definedness/taint checker**. `covered` means a store
was observed during the current allocation lifetime, or a precise archive read
supplied the byte. A register store can still carry undefined data. Do not
publish coverage as a universal `INITIALISED` certificate.

`port/cmake/VramDiagnostic.cmake` defines `HERCULES_BUILD_VRAM_DIAGNOSTIC`, OFF
by default. Explicitly include that file, or supply it as
`CMAKE_PROJECT_INCLUDE`, and enable the option. Its deferred callback modifies
only `hercules_eng1_probe`, and requires `HERCULES_TRACE_ENG1=1`. The normal host,
service library, engine DLLs, rasterizer object, and default source selection
are unchanged. The header refuses compilation without the diagnostic define.
No change to the main CMakeLists is required. With another generated port view
(L2 extraction), apply this transformation to its generated port sources too.
Failing source-text anchors require review rather than silently losing a hook.

Set `HERCULES_VRAM_DIAG` to an existing writable directory before starting the
probe. The lane harness is `work/campaign_r/rV/run.py`: `build msvc|mingw 1`
and `capture msvc|mingw 1 training|gauntlet 600`. Its `0` variant builds the
unmodified port path for comparison. The MinGW host uses the established MSVC
rasterizer object; both hosts hold the same source-built MSVC diagnostic engine
DLLs fixed. This is a host-compiler comparison, not independently GCC-built
ENG1/ENG3. No original first-party executable or DLL is loaded.

## Method

1. The host supplies `g_host_source_arena`, a static 3 MiB backing array. The
   real pool allocator returns payloads without clearing them. A port callback
   invalidates **every byte of every new payload**, even when it happens to be
   zero or retains a previous object's write. Allocation events give owner
   cell, offset, requested size, flags and a monotonically increasing identity.
2. Read-only Windows pages trap stores to arena pages containing uncovered
   bytes. A small x86 decoder determines the store width and effective address;
   unknown stores stop the probe. Same-value stores count. Protection is
   restored with TF after one instruction. Forward REP MOVS/STOS can batch with
   a temporary execution breakpoint at the following instruction; code bytes
   are unchanged. MOVS copies source coverage. Other register/dataflow taint
   is **not** modeled. Store decoding is deliberately a finite supported set.
3. Archive reads temporarily permit kernel writes and mark exactly the
   successfully transferred SDL bytes, not the requested byte count. Pool
   compaction, bulk-free and shrink table boundaries snapshot allocation
   coverage and relocate it by live owner-cell identity. Owner-only shrink
   invalidates the new payload. Direct internal host allocator/relocator calls
   are outside these wrappers (see the survey); an upload with no observed
   allocation identity is uncovered.
4. Slot 129/130 observers copy source coverage into the 18*65536-byte VRAM map.
   Slot 131 and command-01 moves propagate it in original forward DWORD chunks
   on the fast route, forward bytes on the page-crossing route. The entry-y
   band is latched for the whole callback, including both move operands.
   Each destination byte names its latest upload/move event. The event names
   source range, rectangle, slot, engine, incoming tick and allocation identity.
   See `renderer_contract/texture_row_mapping.md` and `textures.md` for the
   address and overlap evidence. Clears performed by arena stores or defined
   zero uploads propagate normally. Classic colour clear targets the **indexed
   framebuffer**, not VRAM, and must not validate unrelated texture memory.
5. Before unchanged classic raster calls, the original-backed
   `renderer_d420_cab0` / E680 shape predicate permits an exact direct-rectangle
   certificate. Sprite/eligible rectangle UV regions are scanned in the shadow
   map; native clipping only removes samples from that checked superset. Wide
   sprite U is retained, and vertical-wrap cases are refused conservatively.
   A positive certificate permits the original draw with no exceptions.
   All other draws keep per-read checking. VRAM pages with any uncovered byte
   become NOACCESS. A fully covered page is a certificate for every byte load
   in that page. Other reads fault and check the exact byte. Known `MOV r8,m8`
   and `MOVZX r32,m8` loads reproduce their destination-register effect from
   an immutable copy of current VRAM (unchanged between uploads/moves); all
   other accesses single-step with temporary page access. No instruction is
   patched. Each upload/move ends the protected episode; the next raster call
   takes a fresh copy. This fast path is diagnostic, separately frame/state
   regressed, and is never compiled into release code.
6. Findings include incoming simulation tick, raster primitive ordinal,
   command, page base, CLUT word, effective byte offset/UV and writer event.
   The raster's packed UV recurrence is executed normally, including texel
   feedback. No guessed UV traversal or rectangular read envelope is used.

The actual PC polygon CLUT read is from the host `remap` LUT, **not** the
uploaded PSX palette-cache colour words. The LUT and shade/blend objects are
static/loader-initialized, then filled by 71A0/resource writers; they therefore
start defined in this native port. This implementation does not individually
instrument their reads or propagate taint through resource/decompression
writers into those LUTs. Thus “zero uncovered VRAM reads” must not be reported
as a full all-memory or all-CLUT-read initializedness proof.

Protection assumes one simulation/render thread. Other threads must not write
the arena or VRAM while a protected instruction is temporarily permitted.
No general callback-reentrancy or arbitrary x86 instruction coverage is claimed.
RMW stores establish write coverage, not that their old input was defined.
Allocation headers, internal music/SFX allocations, malformed resources,
external stacks/heaps and transitive gameplay-field initializedness require
separate analysis. These limits prevent a universal validity claim.

## Dumps and comparison

`events.jsonl` records allocation, upload, move, per-tick SHA256 and final counts.
At completed ticks 1/100/600, `.vram` retains all raw bytes, `.coverage` contains
one 0/1 byte per VRAM byte, and `.writer` contains one little-endian event ID per
byte. Preserve all three; never rewrite raw bytes for comparison.

`python -B port/diag/compare_vram.py LEFT RIGHT --out receipt.json` requires
the same tick set and coverage map, then compares every covered byte. A coverage
disagreement fails even if the common covered intersection agrees. Snapshot
files are length/hash checked independently. `--tick 1` explicitly limits a
repeat comparison to that tick. Unknown bytes remain in raw dumps and are
listed separately. There is no row-number, level, pointer or difference-based
mask. Comparisons are named **covered**, not proven initialized.

`vd_region(offset,bytes)` exposes coverage for a byte interval;
`vd_upload_region(x,y,width,height)` exposes logical CLUT/upload rows despite
swizzled VRAM placement. Both return total/covered byte counts, first uncovered
offset and latest writer event. Snapshot integration is requested in
`work/campaign_r/rX/requests.md`. Modern must refuse unknown/invalid material
data and must distinguish write coverage from evidence-proven initialization.
