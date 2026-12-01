# v2 bounded symbolic equivalence

24 functions have completed counterexample queries with Z3 `UNSAT`: 22 existing
CODEGEN_SIMILAR rows and two RECONSTRUCTED rows. Their ledger extents total 1,248
bytes; this is not byte-matching credit, and unreachable padding is not executed.
No canonical source, registry, build configuration or evidence was changed.

## Replay and artifacts

From the repository root:

```powershell
python work/campaign_s/v2/prove.py --cases work/campaign_s/v2/proof_cases.json --output work/campaign_s/v2/receipts
python work/campaign_s/v2/selftest.py
python work/campaign_s/v2/calibrate.py
```

The first command freshly compiles 13 complete canonical units with the pinned
VC5 RTM toolchain, /Gy and each row's ordered flags. It writes one JSON receipt
and one standalone SMT-LIB counterexample query per function. A successful exit
requires every selected result to be UNSAT. `--ids` selects a subset. Explicit
`--reuse-builds` is an optional hash-checked diagnostic replay; it is not the
default. Build directories were removed at handoff; use the fresh command.

`prove.py` can be copied to scripts/ unchanged: pass this cases path and a work/
output path. It discovers the repository root from recovery.json and uses the
existing COFF reader, compiler pin validator and local include-context reader.
Those adapters are tooling, not independent identity evidence. All compiler
outputs remain under the supplied work/ output directory. No full source clone,
link, OS loader, game process, original initializer or original host was run.

- `receipts/summary.json`: proof results and exact input hashes.
- `receipts/<id>.json`: source/include context, compile command, source-object
  hash, original image/extent hashes, assumptions, domains, paths and result.
- `receipts/<id>.smt2`: declared existential counterexample query, including all
  array/bitvector declarations. UNSAT means no observation difference in scope.
- `proof_cases.json`: all argument domains, pointer placements, return widths and
  conditional symbol-to-address bindings; no acceptance authority.
- `calibration.json`, `selftest.json`: independent engine calibration and query
  sensitivity checks.
- `tools.json`: installed package origins/versions and SHA-256 for their Python
  bindings and DLLs, plus the real Python interpreter. Nothing was downloaded.
- `handoff.json`, `baseline.json`, `end_state.json`: exact IDs, source ownership,
  native identities, base/end hashes and compiler accounting.

## Exact theorem and trust boundary

The theorem compares the original x86 function with a fresh native x86 compile
of its entire current source unit. Both are lifted from their own decoded
instructions; neither expected results nor a second gameplay implementation are
hand-written. Candidate relocations are interpreted in operand expressions,
with the existing COFF addends. Executable bytes are never rewritten. Relocations
must occupy decoded dword fields and have explicit DIR32 mappings. External
calls/jumps, unknown instructions, unresolved references, undefined flag use,
path/step exhaustion, unknown solver results and incomplete termination coverage
reject the proof.

All initial general registers and the byte-addressed flat little-endian memory
are symbolic. ESP is 0x70008000. The return sentinel and argument copies are
installed in that memory. Each manifest scalar `u32` ranges over every 32-bit bit
pattern. Any bounded domain uses unsigned inclusive min/max. Fixed pointer
arguments refer to disjoint buffers at the manifest addresses, separated from
stack and global addresses; nullable pointers range over exactly zero or their
specified buffer address. Matrix rotation also fixes the table pointer stored
at 0x4361cc to 0x22000000. All table contents remain arbitrary. There is no sine
range/shape assumption, bounds ordering assumption, or initialized-data seed.
Manifest `bytes` fields document nominal record spans; they are not a memory
safety theorem or an inferred allocation capacity.

The observable state is the declared-width return (16 or 32 bits; none for void),
all final memory outside the private interval
`[entry_ESP-4096, entry_ESP+4+4*argument_count)`, final ESP, return PC and all four
nonvolatile registers. Both sides must independently preserve incoming EBX,
ESI, EDI and EBP, return to the sentinel, and perform the declared stack cleanup
(all selected entries are cdecl). This excludes compiler-private stack and value
argument copies, volatile registers, flags and timing. Pointees and globals are
observable. An existential symbolic observer checks *every* byte outside that
private interval, including writes outside the nominal record spans.

Every feasible path terminates within the contribution: 35 paths per side,
maximum 93 executed instructions. Separate domain-satisfiability and termination
coverage queries prevent empty-domain or missing-path successes. No loop
unwinding or external callee summary was needed for the delivered leaves.

This is a compiler-profile machine-semantics proof, not a proof of the C abstract
machine, source identity, or a modern compiler's treatment of signed overflow,
shifts, implementation-defined narrowing, object bounds or aliasing. Memory is
assumed valid flat RAM wherever accessed. In particular arbitrary config bytes
may select adjacent bytes beyond the named config array; the proof preserves
those x86 accesses and does not invent an array capacity. Access faults, hardware
I/O, concurrent mutation, volatile behavior and arbitrary runtime relocation bases
are outside scope. Fixed buffer placements do not prove all pointer alias cases.

The capstone lifter, its instruction models, COFF/PE decoding, the pinned compiler,
Z3 and the small sound address-interval simplification are trusted components.
The lifter is not itself a formally verified x86 implementation. Calibration and
negative controls below test that boundary; they do not eliminate it.

## Completed functions

All rows below are UNSAT. `Any` means every input bit pattern or memory byte in
the scope above, not sampled values. The ten entries marked `none` have no global
binding assumptions. The other fourteen are explicitly conditional on the symbol
maps in proof_cases.json; these maps are not independent reference acceptance.

| ID | Input domain / effect | Global binding assumptions |
| --- | --- | --- |
| eng1.2c030 | Any two 32-bit values; signed compare and shift/add helper | none |
| eng1.point_in_box_2a810 | Any three 32-bit coordinates and six arbitrary signed WORD bounds; fixed 12-byte record | none |
| exe.host_0a3a0 | Any two 32-bit values; low-WORD packing result | none |
| exe.host_0a3c0 | Any three 32-bit values, first ignored; low-WORD packing | none |
| exe.host_0a3e0 | Any packet bytes; set byte +7 | none |
| exe.host_0a480 | Any packet bytes and 32-bit enable; change bit 1 of byte +7 | none |
| exe.host_0b9c0 | Arbitrary fixed matrix/vector buffers; copy three DWORD translation fields; return matrix | none |
| exe.host_0bcd0 | Any 32-bit values; return second argument | none |
| exe.host_0bc30 | RECONSTRUCTED: nine arbitrary signed matrix WORDs and three arbitrary scale DWORDs; update matrix and return it | none |
| exe.host_0bb00 | RECONSTRUCTED: arbitrary signed angle WORDs and arbitrary lookup table WORDs; fixed disjoint output; return matrix | table pointer cell |
| exe.host_0be10 | Any 32-bit input; index masked to 0..1023; arbitrary signed table WORDs | lookup base |
| exe.host_0c0e0 | Any first argument; write zero DWORD through fixed second pointer | none |
| exe.host_0c1c0 | Voice 0..23; each output independently null/fixed; arbitrary voice DWORDs | left/right tables |
| exe.host_0c220 | Any 32-bit mode; write mode==5 | delivery scalar |
| exe.host_0c2d0 | Any callback bits; exchange callback scalar, no invocation | callback scalar |
| exe.archive_position | Handle 1..16; arbitrary indexed position DWORD | logical-position base |
| exe.archive_close | Handle 1..16; write -1; return zero | logical-position base |
| exe.host_input_set_last_state | Any two DWORDs, including independent -1 sentinels | two state scalars |
| exe.host_sequence_next | Any counter DWORD; wrapping increment and old-value return | sequence scalar |
| exe.audio_native_fdd0 | Any two argument DWORDs; low WORD stores | two audio scalars |
| exe.cleanup_native_6ec0 | Any argument; low BYTE store; zero-extended dialog BYTE as low-WORD return | display/dialog scalars |
| exe.restart_selector_4b50 | Any level, config bytes and restart scalar; all four control paths | config/restart bases |
| exe.host_01f40 | Arbitrary initial memory; write 256 | shim scalar |
| exe.host_01f50 | Arbitrary initial memory; write zero | shim scalar |

The archive domain 1..16 is only an explicit proof slice, not a claim that the
original or reconstructed allocation has sixteen entries. All global maps are
visible in each individual receipt rather than hidden in a linker fixture.

## Validation and measured negatives

Unicorn 2.1.4 independently executed the original selected instruction ranges
for 768 concrete cases (32 per function), comparing 9,973 instruction steps:
full instruction trace, all eight registers, every written byte including the
private stack, and every defined final modeled flag. All agreed with the lifter.
The concrete byte generator supplies nonzero arbitrary-looking data to all read
pages, and includes signed-edge scalar arguments and both nullable branches.
This calibration is finite and is not the function equivalence proof.

The self-test additionally discharged 180 symbolic interval-bound queries and
60 Select/Store-preservation queries. Five output/ABI corruption controls produce
SAT counterexamples (return low bit, nonvolatile register, extra observable store,
return PC and stack cleanup). Dropping a feasible path also yields SAT. Altering
only a private argument copy or a short return's unspecified high WORD remains
UNSAT as required by the declared observation. Undefined overflow use is rejected.

The first matrix query observed all incoming argument slots and produced SAT:
the original reuses its second value-argument slot for an intermediate, while
this source compile keeps that intermediate in a register. That is a scope
counterexample, not a matrix-output bug. After declaring argument copies private,
the general array query hit its 30-second limit. Conservative unsigned intervals
now discard provably disjoint stack stores from reads; overflowing or unknown
intervals fall back to the full range. The matrix proof completes in under one
second without restricting angles or table values. Calibration was rerun after
this change. No solver timeout was counted as a proof.

The claimed input-mapping/population helper was baseline-compiled but deferred:
naive symbolic path enumeration would branch on each of 28 population bits. It
has no completed result. A merge-aware executor or a direct CBMC harness is its
next bounded mechanism; the delivered runner fails closed on path exhaustion.

## Handoff

53 compiler calls total: 14 initial selection builds and three fresh 13-unit
runs (including the final exact-byte SMT serialization recheck). Source changes: zero. New function rows: zero.
Unresolved names removed: zero. New accepted matching rows/bytes: zero. A matching
integration rehearsal is inapplicable because this lane changes no canonical
source or matching state.

Start HEAD dd30e17aa1e087b375d5679ebfb464a93329843b; end HEAD is recorded in
end_state.json (another lane advanced main). recovery.json remained
6952fcc1b69b772e6d95ded4724b83bcbf9cdf2f98a645ad851db7305ca737ad. Final source/include
and proof-input hashes were checked against the receipts. No commit was made.
Only this lane's regenerated objects/logs were removed; compiler metrics in the
contract-required shared directory remain for the integrator. No scratch clone
or background process remains. No blocker remains for the delivered scopes;
portable-C semantics and independent binding acceptance are distinct next work.
