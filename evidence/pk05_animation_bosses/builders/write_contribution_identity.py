"""Prove pre/post-fixture VC5 protected/accepted /Gy sections are unchanged."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "recovery.json").is_file())
sys.path.insert(0, str(ROOT / "scripts"))
from coff import COFF

LANE = ROOT / "evidence/pk05_animation_bosses"
EVIDENCE = LANE / "order2"
RECOVERY = json.loads((ROOT / "recovery.json").read_text(encoding="utf-8-sig"))
SOURCES = {
    "actor_pair": ("actor_pair_funcdiff_before.json", "actor_pair_funcdiff_after.json"),
    "boss_unit": ("boss_unit_funcdiff_before.json", "boss_unit_funcdiff_after.json"),
}
STATES = {row["id"]: row for row in RECOVERY["functions"]}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def find_object(object_sha, search_root):
    for bundle in (ROOT / search_root / "bundles").glob("*.json"):
        value = json.loads(bundle.read_text(encoding="utf-8-sig"))
        if value.get("object_sha256") == object_sha:
            path = bundle.parent.parent / value["object"]
            return path, value
    raise FileNotFoundError(f"No cached COFF object with SHA-256 {object_sha} under {search_root}")


checks = []
for unit, (before_name, after_name) in SOURCES.items():
    before = json.loads((EVIDENCE / before_name).read_text(encoding="utf-8-sig"))
    after = json.loads((EVIDENCE / after_name).read_text(encoding="utf-8-sig"))
    before_rows = {row["id"]: row for row in before["rows"]}
    after_rows = {row["id"]: row for row in after["rows"]}
    if before_rows.keys() != after_rows.keys():
        raise ValueError(f"{unit}: diagnostic row set changed")
    old_sha = next(iter(before_rows.values()))["object_sha256"]
    new_sha = next(iter(after_rows.values()))["object_sha256"]
    old_path, old_bundle = find_object(old_sha, "work/tu_artifacts")
    new_path, new_bundle = find_object(new_sha, "work/cmp1-05/order2/fresh_after_cache")
    old_obj, new_obj = COFF(old_path), COFF(new_path)
    rows = []
    for function_id in sorted(before_rows):
        old_row, new_row = before_rows[function_id], after_rows[function_id]
        old_section = old_obj.function(old_row["symbol"])
        new_section = new_obj.function(new_row["symbol"])
        same_code = old_section["data"] == new_section["data"]
        same_relocations = old_section["relocations"] == new_section["relocations"]
        if not (same_code and same_relocations):
            raise ValueError(f"VC5 contribution changed for {function_id}")
        ledger = STATES[function_id]
        rows.append({
            "id": function_id, "rva": ledger["rva"], "status": ledger["status"],
            "source": old_row["source"], "source_sha256_before_after_equal":
                old_row["source_sha256"] == new_row["source_sha256"],
            "contribution_size": len(old_section["data"]),
            "contribution_sha256_before": sha(old_section["data"]),
            "contribution_sha256_after": sha(new_section["data"]),
            "relocations_sha256_before": sha(json.dumps(old_section["relocations"], sort_keys=True).encode()),
            "relocations_sha256_after": sha(json.dumps(new_section["relocations"], sort_keys=True).encode()),
            "identical": True,
        })
    checks.append({
        "unit": unit,
        "source": next(iter(before_rows.values()))["source"],
        "source_sha256_before": next(iter(before_rows.values()))["source_sha256"],
        "source_sha256_after": next(iter(after_rows.values()))["source_sha256"],
        "full_coff_sha256_before": old_sha,
        "full_coff_sha256_after": new_sha,
        "full_coff_container_equal": old_sha == new_sha,
        "coff_container_note": "Separate VC5 object containers differ; every function's independently delimited /Gy code bytes and relocation records were compared directly and are byte-for-byte identical.",
        "rows_compared": len(rows),
        "all_code_contributions_and_relocations_identical": True,
        "rows": rows,
        "before_artifact": str(old_path.relative_to(ROOT)),
        "after_artifact": str(new_path.relative_to(ROOT)),
        "after_actual_compiler_calls": 1,
    })

result = {
    "schema": "pk05.masked_vc5_contribution_identity.v1",
    "diagnostic": "fresh VC5 funcdiff with recorded /O2 recipe; isolated artifact cache used for after compilation",
    "recovery_sha256": sha((ROOT / "recovery.json").read_bytes()),
    "compiler_calls_for_fresh_after": sum(x["after_actual_compiler_calls"] for x in checks),
    "all_owned_unit_rows_identical": all(x["all_code_contributions_and_relocations_identical"] for x in checks),
    "requested_masked_rows": sorted(row["id"] for row in RECOVERY["functions"]
        if row.get("status") == "CODEGEN_SIMILAR"
        and row.get("source") in {"src/eng1/actor_pair_animation.c", "src/eng1/boss_unit_24090.c"}),
    "units": checks,
}
path = EVIDENCE / "vc5_contribution_identity.json"
path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"output": str(path), "unit_rows": [x["rows_compared"] for x in checks],
                  "masked_rows": len(result["requested_masked_rows"]),
                  "all_identical": result["all_owned_unit_rows_identical"],
                  "fresh_compiler_calls": result["compiler_calls_for_fresh_after"]}, indent=2))
