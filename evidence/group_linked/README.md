# GROUP_LINKED evidence (2026-12-07, regenerated after glv1)

This is the separate **GROUP_LINKED** receipt-only tier. It changes no
recovery.json status and makes no strict/relocated matching promotion.
Policy: `proof-local-native-witness-v2-2026-12-05`.
Population fingerprint: `7f43e2e7bfac43627634952b1cb8277d6462e74676177b6bbe8c79b163218aba`.
Result: 30 groups / 30 rows / 2506 bytes.

Verified checkout: `c8b0284852cf2cc7d3ed368055f7f7424868da3c`.
Verified recovery SHA-256: `bc80272aa64234eea8a01c3fad1b67a5b6f68b1d7c649d5821b140f6e27e63f0`.
Regenerated 2026-12-07 on the verified checkout above after commit c8b0284
(glv1: certificates list every closure predecessor). The certified group set,
rows, bytes and every certificate field other than the fingerprint-bound ones
(input_fingerprint, proof_sha256, certificate_sha256, proof.*) are identical to
the previous ae13220 set; none of the 30 has predecessors. A later change to
pinned inputs again requires fresh rederivation.

Command: `python -B scripts/group_linked.py --all --jobs 2 --output-dir work/gl_regen`.
The certified group set matches the ae13220 fixpoint.
Compact certificates retain the complete independent rederivation payload.
Each hashed proof lists `strict_verified_witness_owner_rows`: exactly the used
native witness providers freshly strict-verified for that proof. Independent
re-verification recomputes and compares this list; missing or forged lists fail.
Complete-owner member witnesses use consistency's complete owner key and pin
both the member and complete-owner native identities. An unresolved binding is
retained as a local refusal and propagates through its dependent references.

No compiler output or original asset is published. Freshness retains complete
raw COFF bytes, exact relocation symbol indices, original image hashes, sources,
accepted binding records, checker/policy, proof-local closure and predecessor
hashes. Raw build timestamp changes invalidate old certificates and require fresh
derivation; compare group sets and obligations across verification contexts.

Reverify from the repository root in private output (PowerShell):

    New-Item -ItemType Directory -Force work/group_linked_reverify/certificates
    Copy-Item evidence/group_linked/certificates/*.json work/group_linked_reverify/certificates/
    python -B scripts/group_linked.py --all --jobs 2 --output-dir work/group_linked_reverify

Repeat if new predecessor groups certify. Every retained proof is independently
rederived, including serialized JSON DAG replay. Imports terminate at verified
PE slots; the dependency inventory covers instruction-equal collected hosts and
recursively traversed pointer payloads, with no outgoing implementation edges
from failed/non-equal hosts. It does not claim whole-program cycle absence.
Receipt consistency/candidate graph describe shared base collection after
selection-independent pruning, before per-group proof-local pruning.
