# Group proofs for circular dependencies

Status: **approved by the owner (2026-12-02) for implementation and a pilot**, with the refinements in "Owner
refinements" below. Both tiers stay separate from recovery.json statuses during and after the pilot; results go to the
owner before any bulk promotion. Owner direction 2026-12-02: investigate group-level proofs with strongly connected components (SCCs)
as joint proof units; circular consistency alone is not proven equivalence; keep group proofs separate from strict
matches and from bounded behavioural tests.

## Why groups

About 800 groups of non-accepted rows (TITLE 489, ENG1 205, ENG3 110, plus EXE) cannot reach
FUNCTION_MATCH_RELOCATED one row at a time: each row's references need an independently accepted anchor, and inside a
cycle the anchor is another row of the same cycle. The existing whole-image consistency design
([consistency_tier.md](consistency_tier.md), `scripts/consistency.py`) checks one symbol-to-address map across a
module. It proves the code is consistent with one layout. It does not, by itself, prove that the group behaves like
the original.

## Proof unit

A **group** is an SCC of the reference graph restricted to non-accepted rows of one module, computed fresh from the
current source (calls, jumps, data references, function-pointer tables). Membership is exact: the group is recomputed
on every run and a proof is void if membership changes. Groups that cross modules are split at the module boundary;
cross-module references count as external dependencies.

## Two proposed tiers (both separate from recovery.json strict statuses)

### GROUP_LINKED — joint code identity

Every requirement must hold:

1. **Code.** Every member's complete fresh VC5 `/Gy` contribution is instruction-equal to its native extent under
   the existing masked comparison and the operand rules of consistency_tier.md (claim item 1).
2. **External anchors.** Every reference from any member to a target outside the group resolves to an independently
   accepted anchor: a FUNCTION_MATCH / RELOCATED / LINKED row, an accepted data binding with exact size, or a PE
   import slot. No external reference may rely on the group's own map.
3. **Internal bijection.** Inside the group, each symbol maps to exactly one native address, every use agrees, each
   function symbol's address is its own member's entry, and no two data keys overlap (consistency_tier.md items 2–3).
4. **Data contents.** Every data object the group owns or references internally has an accepted record with exact
   size; initialised data and constants equal the native image bytes; BSS objects are sized and zero-initialised as in
   the original image.
5. **Reproducibility.** Recomputed from fresh compiles on every landing; any change to a member, an anchor, a data
   record or the compiler/flags invalidates it.

Meaning: the group's code and its internal links are the original's, given the anchored outside world. This is the
same evidence as RELOCATED, established jointly instead of per row.

### GROUP_EQUIVALENT — joint semantic proof

For groups where some member is not instruction-equal (CODEGEN_SIMILAR or RECONSTRUCTED members). Every requirement
must hold:

1. **Interface.** The group's entry points (members called from outside the group, including through tables) are
   listed with their argument types and calling conventions, derived from the source and checked against the native
   prologues and callers.
2. **Shared state.** The complete set of global/static state each member reads or writes is enumerated by static
   analysis of both the original instructions and the compiled source; the two sets must be equal. Each cell has a
   declared type and value domain.
3. **Side effects.** All effects are declared: writes to state, heap/pool allocation, calls to external functions
   (with argument values and order), RNG draws, I/O and host-interface calls.
4. **External dependencies.** Calls leaving the group go only to callees that are strict, RELOCATED, GROUP_LINKED or
   separately GROUP_EQUIVALENT; in the proof they are modelled by contracts taken from those proofs, never by
   invented behaviour.
5. **Input domain.** The proof states its domain: argument ranges, state-cell ranges, pointer graphs (object shapes,
   aliasing assumptions) and callee responses. The domain must cover every value observed at the group's entry points
   in the recorded level runs, plus the ranges permitted by the reconstructed types.
6. **Proof.** For every entry point, over the declared domain, original x86 and compiled source (VC5; plus modern
   MSVC and MinGW for the port) produce equal return values, equal final contents of every declared state cell, and an
   equal ordered trace of external calls and RNG draws. Accepted forms: bounded symbolic proof (UNSAT for any
   difference over the domain), or exhaustive enumeration when the domain is finite and small. Sampled differential
   tests alone are **not** sufficient for this tier; they stay bounded behavioural evidence.
7. **No undeclared effects.** In the emulator, writes outside the declared cells fail the proof on either side.
8. **Reproducibility.** Proof inputs are pinned; any change to a member, contract, domain or compiler invalidates it.

Meaning: inside the declared domain and contracts, the group cannot be distinguished from the original. Outside the
domain nothing is claimed.

## What never qualifies

- Circular symbol consistency alone (consistency_tier.md CONSISTENT) without items 2 and 4 of GROUP_LINKED.
- Instruction equality of members whose external references are unanchored.
- Finite sampled differential tests (they remain "bounded behavioural evidence").
- Frame-exact game runs (they remain integration/regression evidence).

## Reporting

GROUP_LINKED and GROUP_EQUIVALENT never change a recovery.json status and never count as FUNCTION_MATCH or
FUNCTION_MATCH_RELOCATED. They are reported in their own columns, with the group ID, members, anchors, domain and proof
receipts.

## Pilot before use

After approval: implement the checks in a separate tool, run an adversarial review on the implementation, and pilot on
a handful of small groups (one per module) before any bulk run. Report pilot results to the owner before promoting.

## Owner refinements (2026-12-02)

**GROUP_LINKED is deterministic tooling, not agent work.** Extend `scripts/consistency.py`, `scripts/depgraph.py`,
the COFF/PE tooling and the reference verifier to: collect instruction-equal candidates and their complete reference
obligations; build and condense the SCC graph; solve internal symbol/address constraints jointly; verify external
anchors, exact data extents, initial contents, relocation addends, function entry identities and pointer-table targets;
account explicitly for valid aliases, interior pointers and shared storage; reject ambiguous or unsupported mappings;
where practical, reconstruct the expected linked function bytes in private verification memory and compare every byte
with the original; process eligible groups in dependency order and propagate new proofs until no group qualifies.
Generated machine code and production binaries are never modified; relocation reconstruction is verification only.
Agents investigate only unresolved ambiguities, missing evidence or genuinely hard cases.

**GROUP_EQUIVALENT proofs are compositional.** Do not re-prove identical machine code; prefer small obligations
(shared symbolic summaries, relational execution of differing regions, inductive contracts for cycles) over monolithic
execution when sound. Requirements in addition to the tier above: independently justified input domains (observed
gameplay inputs generate fixtures and counterexamples but never justify complete domain coverage); state and pointer
correspondence across different memory layouts; complete observable effects including reads, writes, heap objects,
RNG, host callbacks and termination; sound aliasing and external responses; no circular assumption without a justified
induction or simultaneous proof; no promotion on solver timeout, UNKNOWN, unexplored paths or unsupported
instructions; reuse across compiler builds only where identical relevant code and compatible execution assumptions are
independently established.

**Anchors from earlier group proofs (owner, 2026-12-02).** A previously proven GROUP_LINKED group may serve as an
external anchor for another group, provided its proof is valid and independently verified, the condensed dependency
graph remains acyclic, and invalidation propagates transitively through all dependent proofs.

**Owner ruling (2026-12-05): proof-local witness selection.** For GROUP_LINKED accepted-anchor closure only, selected pending callers are the current group's freshly collected reference closure (calls, jumps, recursively referenced data-pointer payloads, references traversed through accepted implementation anchors, and independently reverified predecessor certificate closures). A witness overlapping any member or pending row in that closure remains refused. Witness edges returning to those pending assumptions, including two-caller and transitive witness cycles, are refused. An unrelated pending caller in the same verification run does not invalidate a native witness: its identity must remain grounded in hash-pinned original bytes, complete existing-form decode and exact original relocation/encoding checks, and a separately freshly verified accepted binding/owner; correctness of an unproven reconstructed witness host is never assumed. Preserve symbol identity, exact bytes, relocation addends/kinds, data extents (minimum stays minimum), fixed-base exclusion/context checks and freshness. Certificates and the population fingerprint pin policy proof-local-native-witness-v2-2026-12-05, selected reference closures and witness inputs; changed policy, sources, references, witnesses or predecessors invalidate and reverify all dependent proofs. This changes neither strict/relocated matching acceptance nor recovery.json statuses.

The dependency/cycle inventory is limited to references emitted by the existing
collector for instruction-equal rows, recursively traversed data-pointer
payloads, and independently reverified predecessor closures. Failed or
non-instruction-equal native hosts have no outgoing implementation edges in this
inventory; imports terminate at independently checked PE import slots, rather
than tracing the imported implementation. A native witness outside the selected
closure uses only verified original bytes, not correctness of that host's
unproven reconstruction. This scope does not claim whole-program cycle absence.
Every pinned data/BSS/callback record's provider is freshly strictly verified;
COFF-key resolution failure or missing verification context refuses. Base-pass
minimum-extent and unsupported-provenance exclusions remain active and propagate
through every scoped accepted-anchor closure. Population consistency and SCC
collection statistics describe the shared base after selection-independent
pruning, not per-group pruning results. Fresh object fingerprints retain every
raw COFF byte, including relocation symbol indices and build metadata.
