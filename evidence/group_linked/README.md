# GROUP_LINKED evidence (2026-12-05, glw3)

This is the separate **GROUP_LINKED** receipt-only tier. It changes no
recovery.json status and makes no strict/relocated matching promotion.
Policy: `proof-local-native-witness-v2-2026-12-05`.
Population fingerprint: `42e7eec61f1ffaa9640565b0290b5f4cc3a74a458bc5eeb3406d06335a6f7007`.
Fixpoint: 30 groups / 30 rows / 2506 bytes.

Command: `python -B scripts/group_linked.py --all --jobs 2 --output-dir work/glw/glw3/population`.
The final two full populations have identical certified group sets. Compact
certificates retain complete rederivation payloads, native witness records,
proof-local closure and predecessor hashes; no compiler outputs are published.
Freshness pins complete raw COFF bytes, including timestamp and exact relocation
symbol indices, plus original images, sources, binding records, checker and policy.
Fresh raw-object changes invalidate old certificates and trigger rederivation.

To reverify from the repository root in private output (PowerShell):

    New-Item -ItemType Directory -Force work/group_linked_reverify/certificates
    Copy-Item evidence/group_linked/certificates/*.json work/group_linked_reverify/certificates/
    python -B scripts/group_linked.py --all --jobs 2 --output-dir work/group_linked_reverify

Repeat while new predecessor groups certify. Every retained certificate is
freshly rederived in dependency order, including on-wire JSON replay; a changed
fingerprint requires rederivation. Compare group IDs and obligations across
contexts, rather than expecting raw build timestamps to preserve fingerprints.
Data/bss/callback binding providers must pass fresh strict owner verification.
Minimum extents, unsupported identities, circular assumptions and stale inputs
remain refused. The collector graph covers instruction-equal collected hosts;
failed/non-equal hosts have no outgoing implementation edges, and PE import slots
are terminal identities. It does not assert whole-program absence of cycles.
Receipt consistency/candidate graph describe shared base collection after
selection-independent pruning, before each group's proof-local pruning.
