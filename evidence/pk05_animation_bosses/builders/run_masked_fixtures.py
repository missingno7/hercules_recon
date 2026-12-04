"""Run each masked-row fixture serially under VC5 and pinned modern MSVC."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "recovery.json").is_file())
LANE = ROOT / "evidence/pk05_animation_bosses"
FIXTURES = LANE / "order2/fixtures"
EVIDENCE = LANE / "order2"
ORIGINAL_ROOT = Path(r"D:\Prog\hercules_recon")
ROWS = [
    ("actor", "eng1.native_code_target_001a220", "masked_001a220.json", "src/eng1/actor_pair_animation.c"),
    ("actor", "eng1.native_code_target_001a3e0", "masked_001a3e0.json", "src/eng1/actor_pair_animation.c"),
    ("actor", "eng1.native_code_target_001a410", "masked_001a410.json", "src/eng1/actor_pair_animation.c"),
    ("actor", "eng1.native_code_target_01a950", "masked_01a950.json", "src/eng1/actor_pair_animation.c"),
    ("boss", "eng1.native_code_target_023a50", "boss_023a50.json", "src/eng1/boss_unit_24090.c"),
    ("boss", "eng1.native_code_target_023b30", "boss_023b30.json", "src/eng1/boss_unit_24090.c"),
    ("boss", "eng1.24090", "boss_24090.json", "src/eng1/boss_unit_24090.c"),
    ("boss", "eng1.24320", "boss_24320.json", "src/eng1/boss_unit_24090.c"),
    ("boss", "eng1.24780", "boss_24780.json", "src/eng1/boss_unit_24090.c"),
]


def run(unit, compiler):
    rows = [r for r in ROWS if r[0] == unit]
    source = rows[0][3]
    receipt = {"unit": unit, "compiler": compiler, "runs": [], "compiler_calls": 0}
    for _, function_id, fixture_name, _ in rows:
        stem = fixture_name.removesuffix(".json")
        output = EVIDENCE / f"{unit}_{compiler}_{stem}.json"
        command = [sys.executable, "scripts/differential.py", function_id,
                   str(FIXTURES / fixture_name), "--output", str(output),
                   "--compiler", compiler, "--original-root", str(ORIGINAL_ROOT)]
        if compiler == "modern-msvc":
            override_name = "actor_pair_animation_modern.c" if unit == "actor" else "boss_unit_24090_modern.c"
            command += ["--source-override", f"{source}=evidence/pk05_animation_bosses/fixture_src/{override_name}"]
        process = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=180)
        entry = {"id": function_id, "fixture": f"evidence/pk05_animation_bosses/order2/fixtures/{fixture_name}",
                 "output": f"evidence/pk05_animation_bosses/order2/{output.name}",
                 "command": command, "return_code": process.returncode,
                 "stdout": process.stdout.strip(), "stderr": process.stderr.strip()}
        if output.is_file():
            report_text = output.read_text(encoding="utf-8-sig")
            output.write_text(report_text, encoding="utf-8", newline="\n")
            report = json.loads(report_text)
            entry["cases_run"] = report["cases_run"]
            entry["passed"] = report["passed"]
            entry["compiler_calls"] = report["compiler_calls"]
            entry["first_divergence"] = report.get("first_divergence")
            receipt["compiler_calls"] += report["compiler_calls"]
        else:
            # A failed compile still consumes one compiler attempt for this
            # selected unit; an earlier validation error consumes none.
            entry["compiler_calls"] = int("compiler" in process.stderr.lower())
            receipt["compiler_calls"] += entry["compiler_calls"]
        receipt["runs"].append(entry)
        print(json.dumps({"id": function_id, "compiler": compiler,
                          "return_code": process.returncode,
                          "stdout": entry["stdout"], "stderr": entry["stderr"][:240]}, ensure_ascii=False))
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    out = EVIDENCE / f"{unit}_{compiler}_masked_run.json"
    out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"receipt": str(out), "compiler_calls": receipt["compiler_calls"],
                      "runs": len(receipt["runs"]),
                      "passed": sum(r.get("passed", 0) for r in receipt["runs"]),
                      "cases": sum(r.get("cases_run", 0) for r in receipt["runs"])}))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("actor", "boss") or sys.argv[2] not in ("vc5", "modern-msvc"):
        raise SystemExit("usage: run_masked_fixtures.py actor|boss vc5|modern-msvc")
    run(sys.argv[1], sys.argv[2])
