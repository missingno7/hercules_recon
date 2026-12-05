# GROUP_LINKED evidence (2026-12-05, glw4)

This is the separate **GROUP_LINKED** receipt-only tier. It changes no
recovery.json status and makes no strict/relocated matching promotion.
Policy: `proof-local-native-witness-v2-2026-12-05`.
Population fingerprint: `76705043b7b691e27b7d89ebe99324c2e6d93b04319e693a96ef27b253bf30ab`.
Result: 30 groups / 30 rows / 2506 bytes.

Verified checkout: `ae13220ed7d495efdae0488b4e9f256ed7493d6d`.
Verified recovery SHA-256: `08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90`.
Main advanced after this run with rendering source/config updates and 17 row
proof repins. The integration base is separately pinned in the package. This
receipt preserves its actual verified ae13220 inputs; it is not a fresh
certification of the subsequently changed main inputs. Their changed fingerprint
requires fresh rederivation. No certificate hash is repinned to unverified input.

Command: `python -B scripts/group_linked.py --all --jobs 2 --output-dir work/glw/glw4/population_final`.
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
