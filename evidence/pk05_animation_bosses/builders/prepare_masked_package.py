"""Freeze cumulative cmp1-05/cmp1-09 observable-effect evidence into pkglib."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "recovery.json").is_file())
LANE = ROOT / "work/cmp1-05"
PACKAGE = LANE / "package"
INPUTS = PACKAGE / "inputs"
TRACKED_EVIDENCE = ROOT / "evidence/pk05_animation_bosses"
LEGACY_EVIDENCE = LANE / "evidence"
EVIDENCE = TRACKED_EVIDENCE if (TRACKED_EVIDENCE / "observable_effects_summary.json").is_file() else LEGACY_EVIDENCE
ORDER2 = EVIDENCE / "order2"
TARGET_ROOT = "evidence/pk05_animation_bosses"
MAIN_HEAD = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "main"], text=True).strip()
BASE_HEAD = MAIN_HEAD
RECOVERY_BYTES = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{BASE_HEAD}:recovery.json"])
RECOVERY_SHA = hashlib.sha256(RECOVERY_BYTES).hexdigest()
ORIGINAL_SHA = "01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


files = []


def add(src, rel):
    files.append((Path(src), rel))


# Earlier six-row qualification and its receipt set.
for name in [
    "tooling_diagnostics.json", "actor_pair_funcdiff.json", "actor_pair_funcdiff.run.json",
    "actor_pair_funcdiff_frame.json", "actor_pair_funcdiff_frame.run.json", "actor_pair_call_audit.json",
    "animation_triples_funcdiff.json", "animation_triples_funcdiff.run.json",
    "actor_pair_observable_fixture.json", "actor_pair_vc5.json", "actor_pair_modern.json",
    "animation_triples_observable_fixture.json", "animation_triples_vc5.json",
    "animation_triples_modern.json", "animation_triples_modern_hooked.json",
]:
    add(EVIDENCE / name, name)
for name in ["build_pair_fixture.py", "build_triple_fixture.py", "summarize_fixtures.py", "write_lane_receipts.py"]:
    tracked_builder = EVIDENCE / "builders" / name
    add(tracked_builder if tracked_builder.is_file() else LANE / name, f"builders/{name}")
tracked_actor_fixture = EVIDENCE / "fixture_src/actor_unit_282e0.cpp"
add(tracked_actor_fixture if tracked_actor_fixture.is_file() else LANE / "fixture_src/actor_unit_282e0.cpp", "fixture_src/actor_unit_282e0.cpp")

# Current protected masked-row order: unit diagnostics, original disassembly,
# direct before/after contribution identity, fixture declarations and all
# passing dual-compiler receipts (including the documented 23b30 retry).
for name in ["actor_pair_funcdiff_before.json", "actor_pair_funcdiff_before.run.json",
             "actor_pair_funcdiff_before.md", "actor_pair_funcdiff_after.json",
             "actor_pair_funcdiff_after.run.json", "boss_unit_funcdiff_before.json",
             "boss_unit_funcdiff_before.run.json", "boss_unit_funcdiff_before.md",
             "boss_unit_funcdiff_after.json", "boss_unit_funcdiff_after.run.json",
             "original_disasm.txt", "vc5_contribution_identity.json",
             "actor_vc5_masked_run.json", "actor_modern-msvc_masked_run.json",
             "boss_vc5_masked_run.json", "boss_modern-msvc_masked_run.json"]:
    src = EVIDENCE / "order2" / name
    # funcdiff markdown/run outputs are emitted alongside the raw reports.
    if not src.is_file():
        candidate = EVIDENCE / "order2" / name
        if candidate.is_file():
            src = candidate
    add(src, f"order2/{name}")

fixture_names = ["masked_001a220.json", "masked_001a3e0.json", "masked_001a410.json", "masked_01a950.json",
                 "boss_023a50.json", "boss_023b30.json", "boss_24090.json", "boss_24320.json", "boss_24780.json"]
for name in fixture_names:
    add(ORDER2 / "fixtures" / name, f"order2/fixtures/{name}")

for stem in ["masked_001a220", "masked_001a3e0", "masked_001a410", "masked_01a950"]:
    for mode in ["actor_vc5", "actor_modern-msvc"]:
        add(ORDER2 / f"{mode}_{stem}.json", f"order2/{mode}_{stem}.json")
for stem in ["boss_023a50", "boss_24090", "boss_24320", "boss_24780"]:
    for mode in ["boss_vc5", "boss_modern-msvc"]:
        add(ORDER2 / f"{mode}_{stem}.json", f"order2/{mode}_{stem}.json")
add(ORDER2 / "boss_vc5_boss_023b30.json", "order2/boss_vc5_boss_023b30.json")
add(ORDER2 / "boss_modern-msvc_boss_023b30_retry.json", "order2/boss_modern-msvc_boss_023b30_retry.json")
for name in ["build_masked_specs.py", "run_masked_fixtures.py", "write_contribution_identity.py",
             "write_masked_summary.py", "prepare_masked_package.py"]:
    tracked_builder = EVIDENCE / "builders" / name
    add(tracked_builder if tracked_builder.is_file() else LANE / "order2" / name, f"builders/{name}")
for name in ["actor_pair_animation_modern.c", "boss_unit_24090_modern.c"]:
    tracked_fixture = EVIDENCE / "fixture_src" / name
    add(tracked_fixture if tracked_fixture.is_file() else LANE / "order2/fixture_src" / name, f"fixture_src/{name}")
tracked_classes = EVIDENCE / "classes.json"
add(tracked_classes if tracked_classes.is_file() else LANE / "classes.json", "classes.json")
add(EVIDENCE / "observable_effects_summary.json", "observable_effects_summary.json")

# Keep the package list deterministic and reject missing inputs before writing.
deduped, seen = [], set()
for src, rel in files:
    if rel in seen:
        continue
    seen.add(rel)
    if not src.is_file():
        raise FileNotFoundError(src)
    deduped.append((src, rel))

PACKAGE.mkdir(parents=True, exist_ok=True)
INPUTS.mkdir(parents=True, exist_ok=True)
copies, inputs, preimages, order = [], {}, {}, []
PATH_REWRITES = [
    ("work/cmp1-05/qualification_evidence/", TARGET_ROOT + "/"),
    ("work/cmp1-05/evidence/", TARGET_ROOT + "/"),
    ("work/cmp1-05/order2/fixture_src/", TARGET_ROOT + "/fixture_src/"),
    ("work/cmp1-05/fixture_src/", TARGET_ROOT + "/fixture_src/"),
    ("work/cmp1-05/order2/", TARGET_ROOT + "/order2/"),
]

def rewrite_value(value):
    if isinstance(value, str):
        for old, new in PATH_REWRITES:
            value = value.replace(old, new)
        return value
    if isinstance(value, list):
        return [rewrite_value(item) for item in value]
    if isinstance(value, dict):
        return {rewrite_value(key): rewrite_value(item) for key, item in value.items()}
    return value

for src, rel in deduped:
    frozen = INPUTS / rel
    frozen.parent.mkdir(parents=True, exist_ok=True)
    if rel == "classes.json":
        data = rewrite_value(json.loads(src.read_text(encoding="utf-8-sig")))
        for row in data["classes"]:
            row["evidence_path"] = f"{TARGET_ROOT}/observable_effects_summary.json"
        data["fixture_summary"] = f"{TARGET_ROOT}/observable_effects_summary.json"
        data["base_head"] = BASE_HEAD
        data["recovery_sha256"] = RECOVERY_SHA
        frozen.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    elif rel == "observable_effects_summary.json":
        data = rewrite_value(json.loads(src.read_text(encoding="utf-8-sig")))
        data["base_head"] = BASE_HEAD
        data["recovery_sha256"] = RECOVERY_SHA
        frozen.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    elif src.suffix.lower() in {".json", ".md", ".txt", ".c", ".cpp"}:
        content = src.read_text(encoding="utf-8-sig")
        for old, new in PATH_REWRITES:
            content = content.replace(old, new)
        frozen.write_text(content, encoding="utf-8", newline="\n")
    else:
        shutil.copyfile(src, frozen)
    key = "inputs/" + rel
    target = f"{TARGET_ROOT}/{rel}"
    inputs[key] = sha(frozen)
    preimages[target] = None
    copies.append({"from": key, "to": target, "phase": "before_repin"})
    order.append(f"{key} -> {target}")

source_paths = ["src/eng1/actor_pair_animation.c", "src/eng1/interpreters.c", "src/eng1/actor_unit_282e0.cpp", "src/eng1/boss_unit_24090.c"]
provenance = {
    "schema": "pk05.masked_animation.provenance.v1",
    "base_head": BASE_HEAD,
    "current_main_at_freeze": MAIN_HEAD,
    "recovery_sha256": RECOVERY_SHA,
    "original_eng1_sha256": ORIGINAL_SHA,
    "source_sha256": {name: sha(ROOT / name) for name in source_paths},
    "fixture_override_sha256": {
        "actor_pair_animation_modern.c": sha(LANE / "order2/fixture_src/actor_pair_animation_modern.c"),
        "boss_unit_24090_modern.c": sha(LANE / "order2/fixture_src/boss_unit_24090_modern.c"),
    },
    "protected_vc5_contributions": f"{TARGET_ROOT}/order2/vc5_contribution_identity.json",
    "compiler_calls_before_rehearsal": 27,
    "class_counts": {"STRICT": 0, "VERIFIED_BEHAVIOURAL": 15, "PROVISIONAL": 0,
                      "DISCREPANT": 0, "UNSUPPORTED": 0},
    "source_changes": [], "recovery_changes": [],
    "scope": "Six earlier cmp1-05 source-reconstructed animation rows plus cmp1-05's four masked rows and all five cmp1-09 boss rows.",
}
prov_path = INPUTS / "provenance.json"
prov_path.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8", newline="\n")
inputs["inputs/provenance.json"] = sha(prov_path)
prov_target = f"{TARGET_ROOT}/provenance.json"
preimages[prov_target] = None
copies.append({"from": "inputs/provenance.json", "to": prov_target, "phase": "before_repin"})
order.append(f"inputs/provenance.json -> {prov_target}")

manifest = {
    "name": "cmp1-05_cmp1-09_masked_observable_2026_12_04",
    "base": {"head": BASE_HEAD, "recovery_sha256": RECOVERY_SHA},
    "scope": "Evidence-only dual-compiler observable-effect qualification. All nine newly covered masked rows remain byte-protected; no production source or recovery changes.",
    "preimages": preimages,
    "external": {"assets/pc/HERCULES/ENG1.DLL": ORIGINAL_SHA},
    "inputs": inputs,
    "copies": copies,
    "base_inputs": {}, "selected_rows": {}, "expected_rows": {}, "stages": [],
}
(PACKAGE / "package.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
(PACKAGE / "order.txt").write_text("\n".join(order) + "\n", encoding="utf-8", newline="\n")
(PACKAGE / "integrate.py").write_text(
    "from pathlib import Path\nimport sys\n"
    "here=Path(__file__).resolve().parent\n"
    "root=next(p for p in here.parents if (p/'work/velocity_q/pkglib.py').is_file())\n"
    "sys.path.insert(0,str(root/'work/velocity_q'))\nimport pkglib\n"
    "if __name__=='__main__': pkglib.main(here/'package.json')\n", encoding="utf-8")
print(json.dumps({"package": str(PACKAGE), "files": len(copies),
                  "input_bytes": sum((INPUTS / rel).stat().st_size for _, rel in deduped)
                                 + prov_path.stat().st_size,
                  "base_head": BASE_HEAD, "current_main_at_freeze": MAIN_HEAD,
                  "classes": 15, "target_root": TARGET_ROOT}, indent=2))
