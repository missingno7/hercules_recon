"""Private modern-MSVC replay driver for focused pkau audio fixtures."""
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "recovery.json").is_file())
LANE = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
sys.path[:0] = [str(SCRIPTS), "C:/tools/hercules/python", "C:/tools/hercules/renderer-oracle-python"]
import base_differential as differential

def load_harness(name, argv):
    sys.argv = [name, *argv]
    path = LANE / "decode_vc5.py"
    spec = importlib.util.spec_from_file_location("pkau_" + name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def modern_compiler(out, pinned):
    calls = []
    vc = differential.MODERN_CL.parents[3]
    def compile_source(source, flags):
        source = Path(source).resolve()
        objdir = out / "modern_objects"
        objdir.mkdir(parents=True, exist_ok=True)
        obj = objdir / (source.stem + "_" + hashlib.sha256(source.read_bytes()).hexdigest()[:10] + ".obj")
        _co, command = differential.modern_object(source, source, obj, pinned)
        calls.append({"source": str(source), "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                      "object": str(obj), "object_sha256": hashlib.sha256(obj.read_bytes()).hexdigest(),
                      "command": command})
        return obj, command
    return compile_source, calls

def modern_linker(module):
    actual = module.subprocess
    linker = differential.MODERN_CL.parent / "link.exe"
    class ProcessProxy:
        @staticmethod
        def run(command, *args, **kwargs):
            if command and Path(command[0]).name.lower() == "link.exe":
                command = [str(linker), *command[1:]]
            return actual.run(command, *args, **kwargs)
    module.subprocess = ProcessProxy

def decoder():
    out = ROOT / "work/pkau/lowword/decoder_ms"
    out.mkdir(parents=True, exist_ok=True)
    module = load_harness("host_sound_decoder_differential", ["--output", str(out), "--report", str(LANE / "dec_vc5.json")])
    pins = {}
    tool = differential.modern_toolchain(pins)
    module.compile_source, compiles = modern_compiler(out, pins)
    modern_linker(module)
    build = module.build()
    cases = []
    for scenario in module.scenarios():
        native = module.execute("native", build, scenario)
        candidate = module.execute("source", build, scenario)
        cases.append({"scenario": scenario, "native": native, "candidate": candidate, "equal": native == candidate})
        if native != candidate:
            break
    report = {"target": "exe.host_sound_decode_2410", "scope": "native PE instructions vs modern MSVC source object under the existing Unicorn fixture; no game process",
              "modern_toolchain": tool, "compiles": compiles, "compiler_calls": len(compiles),
              "build": build, "cases": cases, "all_equal": bool(cases) and all(c["equal"] for c in cases),
              "case_count": len(cases), "inputs_sha256": {str(p): h for p, h in pins.items()}}
    (LANE / "dec_ms.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"target": report["target"], "cases": len(cases), "all_equal": report["all_equal"],
                      "modern_calls": len(compiles), "report": str(LANE / "dec_ms.json")}))

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "decoder"
    if target == "decoder": decoder()
    else: raise SystemExit(f"unsupported target {target}")
