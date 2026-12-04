"""Write packet classifications and concise tooling diagnostics."""
import hashlib
import json
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "recovery.json").is_file())
LANE = ROOT / "evidence/pk05_animation_bosses"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

summary_path = LANE / "observable_effects_summary.json"
summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
rows = [
    ("eng1.native_code_target_019f50", "0x19f50", "actor_pair_vc5", "actor_pair_modern", 4,
     "Finite actor-pair domain: row indices 0..63, signed setup categories -1..1, clear/consume branches, and seeded allocator response."),
    ("eng1.native_code_target_01a0f0", "0x1a0f0", "actor_pair_vc5", "actor_pair_modern", 4,
     "Finite actor-pair domain: null/new, valid/rejected target, and independent predicate/action branches with seeded callee responses."),
    ("eng1.native_code_target_01a1d0", "0x1a1d0", "actor_pair_vc5", "actor_pair_modern", 4,
     "Finite actor-pair domain: tick low bits and high bits, collision WORD underflow edges, and seeded initial actor flags."),
    ("eng1.native_code_target_01a440", "0x1a440", "actor_pair_vc5", "actor_pair_modern", 4,
     "Finite actor-pair domain: rows 0, 1, 20, and 63, camera threshold, context branch, and 20-entry weapon/bounds prefixes."),
    ("eng1.native_code_target_01a5a0", "0x1a5a0", "actor_pair_vc5", "actor_pair_modern", 5,
     "Finite actor-pair domain: null/regular entries, spawn success/failure, hit response, trail-index wrap, and array prefixes bounded at 20."),
    ("eng1.eng1_interpret_animation_triples", "0x28aa0", "animation_triples_vc5", "animation_triples_modern_hooked", 15,
     "Finite triple-interpreter domain: one 0x130-byte actor, one 20-byte control, 32 command triples per image, three image pointers, four callbacks, four KindInfo rows, and twelve position longs."),
]
classes = []
for rid, rva, vc5, modern, count, domain in rows:
    assert summary["runs"][vc5]["cases_passed"] == summary["runs"][vc5]["cases_run"]
    assert summary["runs"][modern]["cases_passed"] == summary["runs"][modern]["cases_run"]
    classes.append({
        "id": rid,
        "rva": rva,
        "class": "VERIFIED_BEHAVIOURAL",
        "evidence_path": "evidence/pk05_animation_bosses/observable_effects_summary.json",
        "blocker": f"None within {count} paired VC5 and pinned modern-MSVC fixture cases; finite-domain limit: {domain}",
    })

class_counts = {name: sum(row["class"] == name for row in classes) for name in
                ("STRICT", "VERIFIED_BEHAVIOURAL", "PROVISIONAL", "DISCREPANT", "UNSUPPORTED")}
recovery = json.loads((ROOT / "recovery.json").read_text(encoding="utf-8-sig"))
(LANE / "classes.json").write_text(json.dumps({
    "schema": "cmp1.packet.classes.v1",
    "packet": "cmp1-05",
    "base_head": "5d041509acc313a01f6a1f822466cc0c227877fb",
    "recovery_sha256": "af044124418a1bacfc7b429018adf39f69c31d6bc4be43266414f754330dc167",
    "source_sha256": {
        "src/eng1/actor_pair_animation.c": sha(ROOT / "src/eng1/actor_pair_animation.c"),
        "src/eng1/interpreters.c": sha(ROOT / "src/eng1/interpreters.c"),
        "src/eng1/actor_unit_282e0.cpp": sha(ROOT / "src/eng1/actor_unit_282e0.cpp"),
        "evidence/pk05_animation_bosses/fixture_src/actor_unit_282e0.cpp": sha(LANE / "fixture_src/actor_unit_282e0.cpp"),
    },
    "original_eng1_sha256": "01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757",
    "fixture_summary": "evidence/pk05_animation_bosses/observable_effects_summary.json",
    "classes": classes,
    "class_counts": class_counts,
    "ledger_rows_read_only": len(recovery["functions"]),
}, indent=2) + "\n", encoding="utf-8", newline="\n")

tooling = {
    "schema": "cmp1.packet.tooling_diagnostics.v1",
    "triple_frame_listing": {
        "result": "funcdiff --frame fails during frame binding",
        "reason": "ValueError: overlapping listing bytes",
        "effect": "No behavior fixture was blocked; the native/source differential harness ran the configured extent directly.",
    },
    "conservative_fixture_gen": {
        "result": "Earlier no-compile triple generator attempt exited without a receipt after approximately 89 seconds.",
        "effect": "Replaced by the explicit finite-domain triple fixture consumed by scripts/differential.py.",
    },
    "modern_stock_inlining": {
        "result": "Stock modern MSVC /O2 replay passed 14/15 cases; select_frame was inlined, so the source side did not enter the external recording hook.",
        "counterexample": False,
        "resolution": "A fixture-only __declspec(noinline) on the select_frame declaration retained the call boundary; the same pinned modern MSVC then passed 15/15. The helper body and canonical source are unchanged.",
        "canonical_source_sha256": sha(ROOT / "src/eng1/actor_unit_282e0.cpp"),
        "fixture_override_sha256": sha(LANE / "fixture_src/actor_unit_282e0.cpp"),
    },
    "source_changes": [],
    "recovery_changes": [],
}
(LANE / "tooling_diagnostics.json").write_text(json.dumps(tooling, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"class_counts": class_counts, "rows": len(classes)}, indent=2))
