"""Run fixture-schema cases against native and fully mapped source-unit code.

This lane-only adapter uses the shared differential interpreter, COFF linker,
fixture scaffolding and compiler pins. It adds every /Gy function contribution
from one source unit to the candidate map so calls to that unit's real local
helpers execute as source code inside Unicorn.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "recovery.json").is_file())
sys.path.insert(0, str(ROOT / "scripts"))
import differential as diff
from coff import COFF
from match import DEFAULT_TOOLCHAIN, compile_inputs, digest, verify_toolchain
from pe import PE


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_spec(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    return diff.expand_scaffolding(raw)


def compile_and_relocate(spec, compiler, out, pins, bindings):
    out.mkdir(parents=True, exist_ok=True)
    ledger = {row["id"]: row for row in json.loads((ROOT / "recovery.json").read_bytes())["functions"]}
    selected = [ledger[identity] for identity in spec["functions"]]
    unindexed = spec.get("unindexed_functions", [])
    units = []
    for row in selected:
        unit = (row["source"], tuple(row.get("flags", [])))
        if unit not in units:
            units.append(unit)
    for row in unindexed:
        unit = (row["source"], tuple(row.get("flags", ["/O2"])))
        if unit not in units:
            units.append(unit)
    for entry in spec.get("source_units", []):
        unit = (entry["source"], tuple(entry.get("flags", ["/O2"])))
        if unit not in units:
            units.append(unit)
    target_rows = {(row["source"], row["symbol"]): row for row in [*selected, *unindexed]}
    map_only = set(spec.get("map_only", []))
    support_rows, objects, functions, symbols, builds = [], {}, {}, dict(bindings), []
    if compiler == "vc5":
        toolchain = verify_toolchain(DEFAULT_TOOLCHAIN)
    elif compiler == "modern-msvc":
        pins[ROOT / "toolchains/manifest.json"] = sha(ROOT / "toolchains/manifest.json")
        toolchain = diff.modern_toolchain(pins)
    else:
        raise ValueError(f"Unsupported compiler: {compiler}")
    cursor = diff.CODE
    object_by_unit = {}
    seen_symbols = set()
    for unit_index, (source_name, flags) in enumerate(units):
        source = (ROOT / source_name).resolve()
        pins[source] = sha(source)
        obj_path = out / f"candidate-{unit_index}.obj"
        if compiler == "vc5":
            compile_flags = [*flags, "/I" + str(source.parent)]
            for path, value in compile_inputs(source, compile_flags, DEFAULT_TOOLCHAIN).items():
                pins.setdefault(Path(path), value)
            obj = diff.compile_object(source, compile_flags, obj_path, toolchain)
            command = [str(DEFAULT_TOOLCHAIN / "bin/cl.exe"), "/nologo", "/c", "/Gy",
                       *compile_flags, "/Fo" + str(obj_path), str(source)]
            build_flags = compile_flags
        else:
            obj, command = diff.modern_object(source, source, obj_path, pins)
            build_flags = command[1:-1]
        unit_key = source_name, tuple(flags)
        objects[unit_key] = obj
        object_by_unit[unit_key] = obj
        builds.append({"source": source_name, "command": command,
                       "flags": build_flags, "object_sha256": digest(obj.data)})
        for symbol in obj.symbols.values():
            if not symbol["type"] & 0x20 or symbol["section"] <= 0:
                continue
            key = (source_name, symbol["name"])
            if key in seen_symbols:
                continue
            section = obj.function(symbol["name"])
            identity = target_rows.get(key)
            row_id = identity["id"] if identity else f"support:{source_name}:{symbol['name']}"
            if map_only and symbol["name"] not in map_only and row_id not in map_only:
                continue
            row = {"id": row_id, "symbol": symbol["name"], "source": source_name,
                   "flags": list(flags)}
            support_rows.append(row)
            functions[row_id] = (cursor, section)
            diff.require(symbol["name"] not in symbols,
                         f"Duplicate source-unit symbol binding: {symbol['name']}")
            symbols[symbol["name"]] = cursor
            cursor += diff.align(section["size"])
            seen_symbols.add(key)
    for row in [*selected, *unindexed]:
        diff.require((row["source"], row["symbol"]) in seen_symbols,
                     f"Missing source contribution for {row['symbol']}")
    code = diff.relocate_contributions(support_rows, objects, functions, symbols,
                                       "modern-msvc" if compiler == "modern-msvc" else "vc5", cursor)
    return code, support_rows, builds, toolchain


def resolved_stubs(spec, pe, constants, bindings):
    stubs = {}
    for name, policy in spec.get("stubs", {}).items():
        diff.require(("va" in policy) != ("rva" in policy), f"{name}: expected one stub address")
        address = pe.image_base + diff.integer(policy["rva"]) if "rva" in policy else diff.integer(policy["va"], constants)
        stubs[address] = (policy.get("callee_name", name), policy)
        for symbol in policy.get("symbols", []):
            diff.require(symbol not in bindings, f"Duplicate fixture binding {symbol}")
            bindings[symbol] = address
    return stubs


def run_one(spec, fixture_path, compiler, output, original_root):
    output.mkdir(parents=True, exist_ok=True)
    recovery_path = ROOT / "recovery.json"
    recovery_bytes = recovery_path.read_bytes()
    ledger = {row["id"]: row for row in json.loads(recovery_bytes)["functions"]}
    rows = [ledger[name] for name in spec["functions"]]
    unindexed = spec.get("unindexed_functions", [])
    rows.extend(unindexed)
    support_rows = [ledger[name] for name in spec.get("source_support_ids", [])]
    diff.require(rows, "Fixture has no function entries")
    target = rows[0]["target"]
    expected_hash = rows[0]["target_sha256"]
    diff.require(all((row["target"], row["target_sha256"]) == (target, expected_hash) for row in rows),
                 "Fixture functions must use one pinned PC image")
    oracle = (original_root / target).resolve()
    pe = PE(oracle)
    diff.require(digest(pe.data) == expected_hash, "Oracle differs from the ledger pin")
    image_size = pe.pe.OPTIONAL_HEADER.SizeOfImage
    image = pe.pe.get_memory_mapped_image().ljust(image_size, b"\0")
    diff.require(len(image) == image_size, "PE mapping differs from the declared image size")

    pins = {ROOT / path: sha(ROOT / path) for path in (
        "scripts/coff.py", "scripts/env.py", "scripts/match.py", "scripts/pe.py",
        "scripts/fixture_scaffolding.py", "renderer_contract/tests/oracle_common.py",
        "toolchains/manifest.json")}
    pins.update({recovery_path: digest(recovery_bytes), fixture_path: sha(fixture_path),
                 oracle: expected_hash, Path(__file__).resolve(): sha(__file__)})
    from oracle_common import verify_runtime
    import unicorn as ux
    runtime = verify_runtime(ux, diff.UNICORN_DEPS)
    pins[Path(runtime["native_dll_path"])] = runtime["native_dll_sha256"]

    regions = diff.region_inputs(spec["regions"], pe, original_root, pins)
    constants = {key: diff.integer(value) for key, value in spec.get("constants", {}).items()}
    diff.require(not (regions.keys() & constants.keys()), "Duplicate fixture region/constant name")
    constants.update({name: row["va"] for name, row in regions.items()})
    bindings = {key: diff.integer(value, constants) for key, value in spec.get("bindings", {}).items()}
    for symbol, address in bindings.items():
        diff.require(any(diff.inside(address, 1, r["va"], r["size"]) for r in regions.values()),
                     f"{symbol}: binding is outside declared fixture regions")
    stubs = resolved_stubs(spec, pe, constants, bindings)
    code, mapped_rows, builds, toolchain = compile_and_relocate(
        spec, compiler, output / "build", pins, bindings)

    entries = {}
    for row in [*rows, *support_rows]:
        rva, size = diff.integer(row["rva"]), diff.integer(row["size"])
        entries[row["id"]] = (pe.image_base + rva, size)
    helper_policies = {row["id"]: {"internal": True} for row in rows}
    helper_policies.update({row["id"]: {"internal": True} for row in support_rows})
    helper_policies.update({row["id"]: {"internal": True} for row in mapped_rows
                            if row["id"] not in spec["functions"]})
    helper_policies.update(spec.get("trace_helpers", {}))
    instruction_limit = diff.integer(spec.get("instruction_limit", 50000))
    cases = list(diff.cases_from(spec))
    diff.require(cases, "Fixture has no cases")
    diff.require(sum(r["size"] for r in regions.values()) * len(cases) <= diff.MAX_OBSERVED_BYTES,
                 "Fixture exceeds the declared observation budget")

    results = []
    budget = diff.ObservationBudget()
    for case in cases:
        values = {key: diff.integer(value, constants) for key, value in case.get("vars", {}).items()}
        variables = constants | values
        args = [diff.integer(value, variables) for value in case.get("args", [])]
        registers = diff.ENTRY_REGS | {key: diff.integer(value, variables)
                                       for key, value in case.get("registers", {}).items()}
        initial = {}
        for name, region in regions.items():
            payload = bytearray(region["data"])
            writes = [*region.get("writes", []), *case.get("writes", {}).get(name, [])]
            diff.encode_writes(payload, writes, variables)
            initial[name] = bytes(payload)
        common = (image, pe.image_base, code, entries, helper_policies, stubs, regions, initial,
                  case, registers, args, variables, instruction_limit)
        native, left = diff.execute(image, pe.image_base, True, code, entries, helper_policies,
                                    stubs, regions, initial, case, registers, args, variables,
                                    instruction_limit, budget)
        candidate, right = diff.execute(image, pe.image_base, False, code, entries, helper_policies,
                                        stubs, regions, initial, case, registers, args, variables,
                                        instruction_limit, budget)
        divergence = diff.first_difference(native, candidate, left, right, regions)
        results.append({"case": case["name"], "entry": case["entry"], "inputs": case,
                        "native": native, "candidate": candidate, "first_divergence": divergence,
                        "final_memory_equal": all(left[name] == right[name] for name in left),
                        "native_changed": {name: diff.changed_bytes(initial[name], left[name])
                                           for name in initial if initial[name] != left[name]},
                        "candidate_changed": {name: diff.changed_bytes(initial[name], right[name])
                                              for name in initial if initial[name] != right[name]}})
    for path, expected in pins.items():
        diff.require(sha(path) == expected, f"Input changed during replay: {path}")
    return {"schema": 1, "kind": "lane_unit_dual_compiler_bounded_differential",
            "family": spec["family"], "compiler": compiler, "scope": spec["scope"],
            "execution": "Unicorn x86 PE mapping; all source-unit /Gy functions are relocated candidate contributions.",
            "provenance": {"head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                           "recovery_sha256": digest(recovery_bytes), "fixture_sha256": sha(fixture_path),
                           "runner_sha256": sha(__file__), "target": target, "target_sha256": expected_hash,
                           "toolchain": toolchain, "emulator": runtime,
                           "source_sha256": {row["source"]: sha(ROOT / row["source"]) for row in rows},
                           "input_sha256": {str(path): value for path, value in pins.items()}},
            "build": {"units": builds, "mapped_source_functions": len(mapped_rows),
                      "support_functions": [row["symbol"] for row in mapped_rows
                                            if row["id"] not in spec["functions"]]},
            "regions": {name: {key: value for key, value in row.items() if key != "data"}
                        for name, row in regions.items()},
            "bindings": bindings, "stubs": {name: policy | {"resolved_va": address}
                                             for address, (name, policy) in stubs.items()},
            "trace_helpers": helper_policies, "cases_run": len(results),
            "passed": sum(result["first_divergence"] is None for result in results),
            "first_divergence": next(({"case": result["case"], **result["first_divergence"]}
                                      for result in results if result["first_divergence"]), None),
            "cases": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--compiler", choices=("vc5", "modern", "both"), default="both")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--original-root", type=Path, default=ROOT)
    args = parser.parse_args()
    fixture_path, output, original_root = args.fixture.resolve(), args.output.resolve(), args.original_root.resolve()
    if not output.is_relative_to(ROOT / "work") or not fixture_path.is_relative_to(ROOT / "work"):
        parser.error("Fixture and output must stay under work/")
    spec = load_spec(fixture_path)
    compilers = ("vc5", "modern-msvc") if args.compiler == "both" else ("modern-msvc" if args.compiler == "modern" else "vc5",)
    receipts = {}
    scratch_root = output.parent / (output.stem + "_build")
    for compiler in compilers:
        receipts[compiler] = run_one(spec, fixture_path, compiler, scratch_root / compiler,
                                     original_root)
    result = {"schema": 1, "kind": "lane_unit_dual_compiler_bounded_differential",
              "family": spec["family"], "compilers": receipts,
              "compiler_calls": len(compilers),
              "cases_run": sum(receipt["cases_run"] for receipt in receipts.values()),
              "passed": sum(receipt["passed"] for receipt in receipts.values()),
              "all_equal": all(receipt["passed"] == receipt["cases_run"] for receipt in receipts.values()),
              "first_divergence": next(({"compiler": compiler, **receipt["first_divergence"]}
                                        for compiler, receipt in receipts.items()
                                        if receipt["first_divergence"]), None)}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_equal": result["all_equal"], "compiler_calls": result["compiler_calls"],
                      "cases_run": result["cases_run"], "receipt": str(output)}))
    return 0 if result["all_equal"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
