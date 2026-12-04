"""Summarize nine finite dual-compiler masked-row fixtures and cumulative classes."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "recovery.json").is_file())
LANE = ROOT / "evidence/pk05_animation_bosses"
EVIDENCE = LANE / "order2"
FIXTURES = EVIDENCE / "fixtures"
SUMMARY_PATH = LANE / "observable_effects_summary.json"
FUNCTIONS = [
    ("actor", "eng1.native_code_target_001a220", "masked_001a220.json", "actor_vc5_masked_001a220.json",
     "actor_modern-msvc_masked_001a220.json", "Two 0x138-byte actors; zero and already-initialized state; initialization and 0x1a2b0 calls hooked."),
    ("actor", "eng1.native_code_target_001a3e0", "masked_001a3e0.json", "actor_vc5_masked_001a3e0.json",
     "actor_modern-msvc_masked_001a3e0.json", "One 0x138-byte actor; zero/nonzero state; initialization and 0x1a440 calls hooked."),
    ("actor", "eng1.native_code_target_001a410", "masked_001a410.json", "actor_vc5_masked_001a410.json",
     "actor_modern-msvc_masked_001a410.json", "One actor and one owner prefix; zero/nonzero unlink state; both unlink callees hooked."),
    ("actor", "eng1.native_code_target_01a950", "masked_01a950.json", "actor_vc5_masked_01a950.json",
     "actor_modern-msvc_masked_01a950.json", "One actor and a four-entry 16-byte prefix; alternating sprite updates and null-entry release."),
    ("boss", "eng1.native_code_target_023a50", "boss_023a50.json", "boss_vc5_boss_023a50.json",
     "boss_modern-msvc_boss_023a50.json", "Actor, owner and child records; both owner-x orderings, velocity range, and null/non-null child."),
    ("boss", "eng1.native_code_target_023b30", "boss_023b30.json", "boss_vc5_boss_023b30.json",
     "boss_modern-msvc_boss_023b30_retry.json", "Actor/owner/collision prefixes and program words at RVAs 0x58d78..0x59140; active movement/bounds, turn/delay, and death cleanup."),
    ("boss", "eng1.24090", "boss_24090.json", "boss_vc5_boss_24090.json",
     "boss_modern-msvc_boss_24090.json", "A 0x2000-byte script prefix and cursor/bound cells; ordinary op, zero-op range load, negative rewind, random rejection."),
    ("boss", "eng1.24320", "boss_24320.json", "boss_vc5_boss_24320.json",
     "boss_modern-msvc_boss_24320.json", "Actor, collision/context and 64 configuration WORDs; state-8 rollback and hit-threshold selection."),
    ("boss", "eng1.24780", "boss_24780.json", "boss_vc5_boss_24780.json",
     "boss_modern-msvc_boss_24780.json", "Actor/boss/collision prefixes and 0x8c0 pipeline backing; angle, callback offset, state-six unlink, and release."),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def report(path):
    return json.loads((EVIDENCE / path).read_text(encoding="utf-8-sig"))


def assert_observable_equality(item, label):
    if item["first_divergence"] is not None or item["passed"] != item["cases_run"]:
        raise ValueError(f"{label}: fixture did not pass all cases")
    for case in item["cases"]:
        if case["first_divergence"] is not None:
            raise ValueError(f"{label}/{case['case']}: first divergence present")
        if case["original"]["calls"] != case["candidate"]["calls"]:
            raise ValueError(f"{label}/{case['case']}: ordered call transcript differs")
        if case["original"]["outcome"] != case["candidate"]["outcome"]:
            raise ValueError(f"{label}/{case['case']}: outcome differs")
        if case["original"]["returns"] != case["candidate"]["returns"]:
            raise ValueError(f"{label}/{case['case']}: return value differs")
        if any(not region["equal"] for region in case["memory"].values()):
            raise ValueError(f"{label}/{case['case']}: writable memory differs")


def summarize_run(relative):
    item = report(relative)
    assert_observable_equality(item, relative)
    toolchain = item["provenance"]["toolchain"]
    if isinstance(toolchain, dict):
        compiler_kind = toolchain["kind"]
        compiler_version = toolchain.get("version")
        compiler_sha256 = toolchain.get("compiler_sha256")
    else:
        compiler_kind = toolchain
        compiler_version = "VC5 RTM"
        compiler_sha256 = None
    transcripts = []
    for case in item["cases"]:
        calls = case["original"]["calls"]
        transcripts.append({"case": case["case"], "calls": len(calls),
                            "transcript_sha256": sha(json.dumps(calls, sort_keys=True,
                                separators=(",", ":")).encode())})
    return {"receipt": f"evidence/pk05_animation_bosses/order2/{relative}",
            "compiler": compiler_kind,
            "compiler_version": compiler_version,
            "compiler_sha256": compiler_sha256,
            "compiler_calls": item["compiler_calls"], "cases_run": item["cases_run"],
            "passed": item["passed"], "first_divergence": None,
            "ordered_transcripts": transcripts,
            "all_case_memory_and_return_comparisons_equal": True,
            "compiler_check_count": sum(len(c["candidate"].get("compiler_checks", [])) for c in item["cases"])}


old_classes = json.loads((LANE / "classes.json").read_text(encoding="utf-8-sig"))
recovery = json.loads((ROOT / "recovery.json").read_text(encoding="utf-8-sig"))
ledger = {row["id"]: row for row in recovery["functions"]}
previous_ids = {"eng1.native_code_target_019f50", "eng1.native_code_target_01a0f0",
                "eng1.native_code_target_01a1d0", "eng1.native_code_target_01a440",
                "eng1.native_code_target_01a5a0", "eng1.eng1_interpret_animation_triples"}
previous_rows = [row for row in old_classes["classes"] if row["id"] in previous_ids]
all_rows = previous_rows[:]
new_rows, fixtures = [], []
for unit, function_id, fixture_name, vc5_name, modern_name, domain in FUNCTIONS:
    fixture_path = FIXTURES / fixture_name
    spec = json.loads(fixture_path.read_text(encoding="utf-8-sig"))
    vc5 = summarize_run(vc5_name)
    modern = summarize_run(modern_name)
    if vc5["cases_run"] != modern["cases_run"]:
        raise ValueError(f"{function_id}: compiler case counts differ")
    row = ledger[function_id]
    class_row = {
        "id": function_id, "rva": row["rva"], "class": "VERIFIED_BEHAVIOURAL",
        "evidence_path": "evidence/pk05_animation_bosses/observable_effects_summary.json",
        "blocker": f"None within {vc5['cases_run']} paired cases under fresh VC5 and pinned modern MSVC; finite synthetic-domain limit: {domain}"
    }
    all_rows.append(class_row)
    new_rows.append({"id": function_id, "rva": row["rva"],
                     "work_kind": "protected instruction-equal proof / reference / domain closure",
                     "recovery_status": row["status"], "class": class_row["class"],
                     "source": row["source"], "source_sha256": row["proof"]["source_sha256"],
                     "native_size": row["size"], "vc5_real_instruction_differences":
                         next(x for x in json.loads((EVIDENCE / ("actor_pair_funcdiff_after.json" if unit == "actor" else "boss_unit_funcdiff_after.json")).read_text())["rows"] if x["id"] == function_id)["real_difference_count"],
                     "domain": domain, "fixture": f"evidence/pk05_animation_bosses/order2/fixtures/{fixture_name}",
                     "fixture_scope": spec["scope"], "vc5": vc5, "modern_msvc": modern,
                     "class_evidence_path": class_row["evidence_path"]})
    fixtures.append({"path": f"evidence/pk05_animation_bosses/order2/fixtures/{fixture_name}",
                     "sha256": sha(fixture_path.read_bytes()), "function": function_id})

classes = {
    "schema": "cmp1.packet.classes.v1", "packet": "cmp1-05+cmp1-09",
    "base_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    "recovery_sha256": sha((ROOT / "recovery.json").read_bytes()),
    "source_sha256": {
        "src/eng1/actor_pair_animation.c": sha((ROOT / "src/eng1/actor_pair_animation.c").read_bytes()),
        "src/eng1/interpreters.c": sha((ROOT / "src/eng1/interpreters.c").read_bytes()),
        "src/eng1/actor_unit_282e0.cpp": sha((ROOT / "src/eng1/actor_unit_282e0.cpp").read_bytes()),
        "src/eng1/boss_unit_24090.c": sha((ROOT / "src/eng1/boss_unit_24090.c").read_bytes()),
        "evidence/pk05_animation_bosses/fixture_src/actor_unit_282e0.cpp": sha((LANE / "fixture_src/actor_unit_282e0.cpp").read_bytes()),
        "evidence/pk05_animation_bosses/fixture_src/actor_pair_animation_modern.c": sha((LANE / "fixture_src/actor_pair_animation_modern.c").read_bytes()),
        "evidence/pk05_animation_bosses/fixture_src/boss_unit_24090_modern.c": sha((LANE / "fixture_src/boss_unit_24090_modern.c").read_bytes()),
    },
    "original_eng1_sha256": "01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757",
    "fixture_summary": "evidence/pk05_animation_bosses/observable_effects_summary.json",
    "classes": all_rows,
    "class_counts": {key: sum(row["class"] == key for row in all_rows)
                      for key in ("STRICT", "VERIFIED_BEHAVIOURAL", "PROVISIONAL", "DISCREPANT", "UNSUPPORTED")},
    "ledger_rows_read_only": len(recovery["functions"]),
}
(LANE / "classes.json").write_text(json.dumps(classes, indent=2) + "\n", encoding="utf-8", newline="\n")

old_summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8-sig"))
if "earlier_source_reconstruction_order" in old_summary:
    old_summary = old_summary["earlier_source_reconstruction_order"]
combined = {
    "schema": "cmp1.packet.observable_effects.v2", "base_head": classes["base_head"],
    "recovery_sha256": classes["recovery_sha256"], "original_eng1_sha256": classes["original_eng1_sha256"],
    "earlier_source_reconstruction_order": old_summary,
    "masked_rows_order": {
        "packets": ["cmp1-05", "cmp1-09"], "scope": "cmp1-05 masked CODEGEN_SIMILAR rows plus all cmp1-09 rows; all nine remain byte-protected.",
        "source_changes": [], "recovery_changes": [],
        "vc5_contribution_identity": "evidence/pk05_animation_bosses/order2/vc5_contribution_identity.json",
        "fixture_overrides": {
            "actor": {"path": "evidence/pk05_animation_bosses/fixture_src/actor_pair_animation_modern.c",
                      "purpose": "Fixture-only noinline for 0x1a2b0 and exclusion of the 0x1a440 callee body so 0x1a3e0's call remains the requested recording-hook boundary."},
            "boss": {"path": "evidence/pk05_animation_bosses/fixture_src/boss_unit_24090_modern.c",
                     "purpose": "Fixture-only noinline annotations for same-unit 0x24090, 0x24120 and 0x24980 call boundaries."}
        },
        "compiler_calls": {"vc5_fixture_compile_attempts": 10,
                           "modern_msvc_fixture_compile_attempts": 14,
                           "pre_fixture_funcdiff_actual_calls": 1,
                           "post_fixture_funcdiff_actual_calls": 2,
                           "failed_modern_attempts_resolved": 2,
                           "duplicate_manual_vc5_fixture_attempts": 1,
                           "current_order_actual_calls_before_package_rehearsal": 27},
        "cases_per_compiler": 23, "total_compiler_case_runs": 46,
        "pass_counts": {"vc5": "23/23", "modern_ms_visual_studio": "23/23"},
        "fixture_inputs": fixtures, "functions": new_rows,
        "attempt_history": [
            {"id": "eng1.native_code_target_001a3e0", "compiler": "modern-msvc",
             "first_attempt": "candidate compilation exposed an inlined/unbound same-unit helper reference; resolved by excluding that helper body in the fixture-only override and binding the call to the recording hook.",
             "retry": "pass, 2/2"},
            {"id": "eng1.native_code_target_023b30", "compiler": "modern-msvc",
             "first_attempt": "candidate compilation exposed the compiler-generated /GS security-cookie binding; resolved with the harness's checked security-cookie runtime boundary and a seeded cookie cell.",
             "retry": "pass, 3/3"},
            {"id": "all nine", "compiler": "input root",
             "first_attempt": "default worktree root rejected the assets junction at Path containment; resolved by passing canonical read-only original root D:/Prog/hercules_recon."}
        ]
    }
}
SUMMARY_PATH.write_text(json.dumps(combined, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"classes": len(all_rows), "class_counts": classes["class_counts"],
                  "masked_rows": len(new_rows), "cases_per_compiler": 23,
                  "all_fixtures_pass": True, "summary": str(SUMMARY_PATH)}, indent=2))
