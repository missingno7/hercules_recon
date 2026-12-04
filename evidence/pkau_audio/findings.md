# pkau audio low-WORD resolution

READY against main d7c74a8b12a975519ec977fea15dab08480d7864 (pk19 had not
landed at freeze). This package supersedes the earlier Option B / compiler-type
exception proposal. No production source, compiler inventory or recovery change
is included. TITLE r04d80.c, host_sound_startup.cpp and host_sound_bank.cpp are
byte-identical to main; all ten selected source units and every canonical input
pinned by the fixture receipts were checked against that revision's Git blobs.

The host static interface cell at RVA 0x36540 (table 0x361b8 + 0x388) contains
0x0040bf20. The native loader passes that table and each first-use DLL export
copies 250 DWORDs to its interface view: ENG1 0x2c19f -> 0x70f20, ENG3
0x1f84f -> 0x407a0, TITLE 0xc20f -> 0x2bb40. The fresh original-byte audit
finds no replacement slot writer/table-address escape. The wrappers are ENG1
0x2cb80, ENG3 0x20120 and TITLE 0xcc10; all forward seven DWORD slots to the
same host provider. TITLE installs no separate implementation.

At EXE 0xbf38, mov ax,word ptr [esp+0x18] reads only the program's low WORD
(entry ESP+8 after four saved registers). 0xbf3d tests AX, 0xbf46 compares AX
with 127, and 0xbf50 movsx ebx,ax replaces all index bits from that WORD.
0xbf58 and 0xbfa3 index the volume/sample tables with this derived index.
0xbfb7 calls 0xf940 with a table-derived sample; 0xbfc4 calls 0xc160 with
the returned voice and computed volumes. There is no raw argument-2 DWORD
read, store, tail transfer, stack-address escape or pass-through. The incoming
upper WORD is never observed on any original provider path.

The TITLE hook therefore observes argument 2 as u16. The prior full-DWORD hook
was overobserving ABI residue; it did not demonstrate a gameplay discrepancy.
All 11 rows pass both compiler fixtures: 22 reports, 508/508 cases. An additional
populated-bank regression varies upper WORDs 0, 0x5007 and 0xffff for low WORDs
0, 1, 127, 128 and 0xffff: 30/30 cases pass, and each side's full outcomes,
ABI checks, calls and memory hashes are invariant across the upper WORDs.
The original 78-case host_0bf20 suite's empty-header limitation is explicit.

The modern SDK's default DSBUFFERDESC fails main's 20-byte compile assertion;
DIRECTSOUND_VERSION=0x0600 selects the original layout (EXE 0xfefc writes
0x14). Main's PCM format is already 16 bytes, so no startup/bank source fix is
needed. Fixture-only /Ob1 leaves title_fx_pan out of line; its address is
reserved with execution forbidden. These nonlinked cases never enter it.
The original calls and complete finite-state comparison remain the authority.

Fresh VC5 checks preserve all 24 peers, ordered relocations, and both complete
objects except timestamps; all 11 accepted full-contribution hashes equal
their existing ledger pins. Fresh funcdiff compiled 10 units for 11 rows,
remaining diagnostic only. This package grants no matching acceptance.
No command exceeded five minutes, and no original game process was launched.
