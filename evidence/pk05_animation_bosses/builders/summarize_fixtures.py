"""Normalize differential.py receipts into explicit target-RVA transcripts."""
import copy
import json
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "recovery.json").is_file())
EVIDENCE = ROOT / "evidence/pk05_animation_bosses"
SOURCES = {
    "actor_pair_vc5": "actor_pair_vc5.json",
    "actor_pair_modern": "actor_pair_modern.json",
    "animation_triples_vc5": "animation_triples_vc5.json",
    "animation_triples_modern_hooked": "animation_triples_modern_hooked.json",
}
results = {}
overall = {}
for name, filename in SOURCES.items():
    path = EVIDENCE / filename
    report = json.loads(path.read_text(encoding="utf-8-sig"))
    stubs = report["stubs"]
    cases = []
    for row in report["cases"]:
        native, source = row["original"], row["candidate"]
        assert row["first_divergence"] is None, (filename, row["case"], row["first_divergence"])
        assert native["calls"] == source["calls"], (filename, row["case"], "call transcript differs")
        assert all(item["equal"] for item in row["memory"].values()), (filename, row["case"], "memory differs")

        def transcript(side):
            records = []
            for event in side["calls"]:
                target = stubs[event["callee"]]["resolved_va"]
                normalized = copy.deepcopy(event)
                normalized["target_va"] = target
                normalized["target_rva"] = hex(target - 0x10000000)
                records.append(normalized)
            return records

        cases.append({
            "case": row["case"], "entry": row["entry"],
            "call_transcript_equal": True,
            "native_calls": transcript(native),
            "source_calls": transcript(source),
            "final_memory_equal": True,
            "final_memory_diff_receipt": row["memory"],
            "native_return": native["returns"], "source_return": source["returns"],
            "native_abi": native["abi"], "source_abi": source["abi"],
        })
    results[name] = {
        "receipt": "evidence/pk05_animation_bosses/" + filename,
        "compiler": report["provenance"]["toolchain"],
        "compiler_calls": report["compiler_calls"],
        "source_hashes": report["provenance"]["source_sha256"],
        "functions": report["functions"],
        "regions": report["regions"],
        "stubs": stubs,
        "cases_run": report["cases_run"], "cases_passed": report["passed"],
        "cases": cases,
    }
    overall[name] = {"cases_run": report["cases_run"], "cases_passed": report["passed"],
                     "compiler_calls": report["compiler_calls"]}

out = {
    "schema": "cmp1.packet.observable_effects.v1",
    "base_head": "5d041509acc313a01f6a1f822466cc0c227877fb",
    "original_eng1_sha256": "01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757",
    "runs": results,
    "summary": overall,
    "total_cases": sum(row["cases_run"] for row in overall.values()),
    "total_passed": sum(row["cases_passed"] for row in overall.values()),
    "compiler_calls": sum(row["compiler_calls"] for row in overall.values()),
}
target = EVIDENCE / "observable_effects_summary.json"
target.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"output": str(target), "total_cases": out["total_cases"],
                  "total_passed": out["total_passed"], "compiler_calls": out["compiler_calls"]}, indent=2))
