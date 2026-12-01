#!/usr/bin/env python3
"""Compare bounded original PE32 functions with freshly compiled VC5 contributions."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import file_digest as stream_digest
import json
import os
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "recovery.json").is_file())
ORACLE_UTILS = ROOT / "renderer_contract/tests"
UNICORN_DEPS = Path(r"C:\tools\hercules\renderer-oracle-python")
sys.path[:0] = [str(ROOT / "scripts"), str(ORACLE_UTILS), str(UNICORN_DEPS)]
from coff import COFF
from match import DEFAULT_TOOLCHAIN, compile_inputs, digest, verify_toolchain
from oracle_common import verify_runtime, write_receipt
from pe import PE
import unicorn as ux
from unicorn import x86_const

PAGE = 0x1000
STACK, STACK_SIZE = 0x62000000, 0x10000
SP, STOP = STACK + 0x8000, STACK + 0xf000
CODE = 0x70000000
REGISTERS = {name: getattr(x86_const, "UC_X86_REG_" + name.upper())
             for name in ("eax", "ebx", "ecx", "edx", "esi", "edi", "ebp", "esp", "eip", "eflags")}
NONVOLATILE = {"ebx": 0x12345678, "esi": 0x23456789, "edi": 0x3456789a, "ebp": 0x456789ab}
ENTRY_REGS = {**NONVOLATILE, "eax": 0, "ecx": 0, "edx": 0, "eflags": 0x202}
WIDTHS = {"u8": 1, "u16": 2, "u32": 4}
MAX_REGION_BYTES = 1 << 20
MAX_OBSERVED_BYTES = 4 << 20


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, variables=None):
    if isinstance(value, str):
        if value.startswith("$"):
            require(variables is not None, f"Variable reference is not allowed here: {value}")
            return variables[value[1:]]
        return int(value, 0)
    if type(value) is not int:
        raise ValueError(f"Expected integer, got {value!r}")
    return value


def scalar(value, size):
    require(-(1 << (size * 8 - 1)) <= value < 1 << (size * 8), f"Value {value} exceeds {size} bytes")
    return (value & ((1 << (size * 8)) - 1)).to_bytes(size, "little")


def inside(address, size, start, extent):
    return size > 0 and start <= address and address + size <= start + extent


def align(size):
    return (size + PAGE - 1) & -PAGE


def overlaps(left, right):
    return left[0] < right[0] + right[1] and right[0] < left[0] + left[1]


def repo_path(root, key):
    path = (root / key).resolve()
    require(path.is_relative_to(root), f"Path escapes its input root: {key}")
    return path


def compile_object(source, flags, obj, toolchain_id):
    env = os.environ.copy()
    for key in ("CL", "_CL_"):
        env.pop(key, None)
    toolchain = DEFAULT_TOOLCHAIN
    env.update(PATH=str(toolchain / "bin") + os.pathsep + env.get("PATH", ""),
               INCLUDE=str(toolchain / "include"), LIB=str(toolchain / "lib"))
    command = [str(toolchain / "bin/cl.exe"), "/nologo", "/c", "/Gy", *flags,
               "/Fo" + str(obj), str(source)]
    start = datetime.now(timezone.utc)
    tick = time.perf_counter()
    result = None
    metrics = os.environ.get("HERCULES_COMPILE_METRICS_DIR")
    metrics_dir = repo_path(ROOT, metrics) if metrics else None
    if metrics_dir:
        require(metrics_dir.is_relative_to(ROOT / "work"), "Compiler metrics must stay under work/")
    try:
        result = subprocess.run(command, cwd=obj.parent, env=env, capture_output=True, timeout=60)
    finally:
        if metrics_dir:
            metrics_dir.mkdir(parents=True, exist_ok=True)
            write_receipt(metrics_dir / (uuid.uuid4().hex + ".json"),
                          {"command": command, "source_path": str(source), "flags": flags,
                           "source_sha256": digest(source.read_bytes()), "toolchain_id": toolchain_id,
                           "started_utc": start.isoformat(), "ended_utc": datetime.now(timezone.utc).isoformat(),
                           "elapsed_seconds": time.perf_counter() - tick,
                           "returncode": result.returncode if result is not None else None,
                           "error": None if result is not None and result.returncode == 0 else "compile failed"})
    require(result.returncode == 0 and obj.is_file(),
            "VC5 compilation failed: " + (result.stdout + result.stderr).decode(errors="replace"))
    return COFF(obj)


def candidate_code(rows, bindings, scratch, pins, toolchain_id):
    """Relocate selected /Gy contributions in fixture memory (host warm pattern)."""
    objects, functions, symbols = {}, {}, dict(bindings)
    builds = []
    address = CODE
    for row in rows:
        key = row["source"], tuple(row["flags"])
        if key not in objects:
            source = repo_path(ROOT, key[0])
            flags = list(key[1])
            for path, value in compile_inputs(source, flags, DEFAULT_TOOLCHAIN).items():
                require(pins.setdefault(path, value) == value, f"Compile input changed between units: {path}")
            obj = scratch / f"unit-{len(objects)}.obj"
            objects[key] = compile_object(source, flags, obj, toolchain_id)
            builds.append({"source": key[0], "flags": ["/Gy", *flags],
                           "object_sha256": digest(objects[key].data)})
        symbol = row["symbol"]
        require(symbol not in symbols, f"Duplicate candidate symbol {symbol}")
        function = objects[key].function(symbol)
        require(0 < function["size"] <= MAX_REGION_BYTES, f"Unsupported contribution size for {symbol}")
        functions[row["id"]] = (address, function)
        symbols[symbol] = address
        address += align(function["size"])
    code = {}
    for name, (entry, function) in functions.items():
        payload = bytearray(function["data"])
        for relocation in function["relocations"]:
            symbol, offset, kind = (relocation[k] for k in ("symbol", "offset", "type"))
            require(symbol in symbols, f"{name}: missing fixture binding for {symbol}")
            require(kind in (6, 0x14) and 0 <= offset <= len(payload) - 4,
                    f"{name}: unsupported relocation {relocation}")
            value = symbols[symbol] + struct.unpack_from("<I", payload, offset)[0]
            if kind == 0x14:
                value -= entry + offset + 4
            struct.pack_into("<I", payload, offset, value & 0xffffffff)
        code[name] = (entry, bytes(payload))
    return code, builds


def region_inputs(spec, pe, original_root, pins):
    regions = {}
    total = sum(integer(item["size"]) for item in spec)
    require(0 <= total <= MAX_REGION_BYTES, "Declared regions exceed 1 MiB per side")
    for item in spec:
        name, size = item["name"], integer(item["size"])
        require(name not in regions and 0 < size <= MAX_REGION_BYTES, f"Invalid region {name}")
        require(("va" in item) != ("rva" in item), f"{name}: specify one address form")
        address = pe.image_base + integer(item["rva"]) if "rva" in item else integer(item["va"])
        require(0 < address <= 0x100000000 - size, f"{name}: invalid x86 range")
        span = (address, size)
        require(not overlaps(span, (STACK, STACK_SIZE)), f"{name}: overlaps harness stack")
        for other in regions.values():
            require(not overlaps(span, (other["va"], other["size"])), f"{name}: overlapping regions")
        initial = item.get("initial", {"fill": 0})
        require(len(initial) == 1, f"{name}: specify one initializer")
        if "pe_rva" in initial:
            rva = integer(initial["pe_rva"])
            data = pe.read_rva(rva, size)
        elif "file" in initial:
            resource = initial["file"]
            path = repo_path(original_root, resource["path"])
            if path not in pins:
                pins[path] = file_digest(path)
            require(pins[path] == resource["sha256"], f"{name}: resource hash differs")
            offset = integer(resource["offset"])
            require(0 <= offset and offset + size <= path.stat().st_size, f"{name}: resource slice exceeds file")
            with path.open("rb") as stream:
                stream.seek(offset)
                data = stream.read(size)
        elif "hex" in initial:
            data = bytes.fromhex(initial["hex"])
        else:
            data = scalar(integer(initial["fill"]), 1) * size
        require(len(data) == size, f"{name}: initializer length differs from region size")
        kind = item.get("kind", "buffer")
        require(kind in ("buffer", "global", "rng", "resource"), f"{name}: unsupported kind")
        regions[name] = {"va": address, "size": size, "kind": kind, "initial": initial,
                         "initial_sha256": digest(data), "data": data,
                         "writable": item.get("writable", kind != "resource"),
                         "trace_writes": item.get("trace_writes", False), "writes": item.get("writes", [])}
    return regions


def file_digest(path):
    with path.open("rb") as stream:
        return stream_digest(stream, "sha256").hexdigest()


def cases_from(spec):
    names = set()
    for case in spec["cases"]:
        require("generate" not in case, "Use random_cases for generated inputs")
        name = case["name"]
        require(name not in names, f"Duplicate case {name}")
        names.add(name)
        yield case
    for group in spec.get("random_cases", []):
        seed, count = integer(group["seed"]), integer(group["count"])
        require(1 <= count <= 1000, "Random case count must be 1..1000")
        rng = random.Random(seed)
        for index in range(count):
            name = f'{group["name"]}/{index}'
            require(name not in names, f"Duplicate case {name}")
            names.add(name)
            values = dict(group.get("vars", {}))
            for variable, bounds in group["generate"].items():
                if set(bounds) == {"choices"}:
                    values[variable] = rng.choice(bounds["choices"])
                else:
                    require(set(bounds) == {"min", "max"}, f"Invalid RNG domain for {variable}")
                    values[variable] = rng.randint(integer(bounds["min"]), integer(bounds["max"]))
            yield {k: v for k, v in group.items() if k not in ("generate", "count", "seed", "vars", "name")} | {
                "name": name, "vars": values, "random": {"seed": seed, "index": index}}


def encode_writes(data, writes, variables):
    for offset, kind, value in writes:
        offset, size = integer(offset, variables), WIDTHS[kind]
        require(inside(offset, size, 0, len(data)), f"Initializer write at {offset:#x} exceeds its region")
        data[offset:offset + size] = scalar(integer(value, variables), size)


def changed_bytes(before, after):
    """Lossless maximal contiguous runs of changed bytes, relative to a region."""
    diffs = []
    cursor = 0
    while cursor < len(before):
        if before[cursor] == after[cursor]:
            cursor += 1
            continue
        start = cursor
        while cursor < len(before) and before[cursor] != after[cursor]:
            cursor += 1
        diffs.append({"offset": start, "before": before[start:cursor].hex(), "after": after[start:cursor].hex()})
    return diffs


def validate_responses(responses):
    for response in responses:
        require(isinstance(response, dict) and set(response) <= {"eax", "ecx", "edx", "writes"},
                "Stub responses support eax, ecx, edx and writes")


class OutsideFixture(Exception):
    def __init__(self, kind, **location):
        self.details = {"kind": kind, **location}


def execute(image, base, native, code, entries, helpers, stubs, regions, initial, case,
            registers, args, variables, instruction_limit, observation_budget):
    machine = ux.Uc(ux.UC_ARCH_X86, ux.UC_MODE_32)
    # Same preferred-base PE mapping as the existing bounded/angle fixtures.
    # Only the native side receives original image bytes.
    if native:
        machine.mem_map(base, align(len(image)))
        machine.mem_write(base, image)
    machine.mem_map(STACK, STACK_SIZE)
    pages = set()
    for start, size in [(r["va"], r["size"]) for r in regions.values()] + [(p, 1) for p in stubs]:
        for page in range(start & -PAGE, align(start + size), PAGE):
            if not (native and base <= page < base + align(len(image))) and page not in pages:
                machine.mem_map(page, PAGE)
                pages.add(page)
    if not native:
        for address, payload in code.values():
            machine.mem_map(address, align(len(payload)))
            machine.mem_write(address, payload)
    for address in stubs:
        if not (native and base <= address < base + len(image)):
            machine.mem_write(address, b"\xcc")

    def read(address, size):
        return bytes(machine.mem_read(address, size))

    def reg(name):
        return machine.reg_read(REGISTERS[name])

    def set_reg(name, value):
        machine.reg_write(REGISTERS[name], value & 0xffffffff)

    for name, before in initial.items():
        machine.mem_write(regions[name]["va"], before)
    for name, value in registers.items():
        set_reg(name, int.from_bytes(scalar(value, 4), "little"))
    set_reg("esp", SP)
    machine.mem_write(SP, b"".join(scalar(value, 4) for value in [STOP, *args]))
    trace, transitions = [], []
    counts = Counter()
    valid_code = list(entries.values()) if native else [(va, len(data)) for va, data in code.values()]
    target_entry = (entries if native else code)[case["entry"]][0]
    targets_by_va = {va: name for name, (va, _) in (entries if native else code).items()}
    started = False

    def observed_region(name):
        region = regions[name]
        return read(region["va"], region["size"])

    def access_allowed(address, size, writable):
        return inside(address, size, STACK, STACK_SIZE) or any(
            inside(address, size, item["va"], item["size"]) and (not writable or item["writable"])
            for item in regions.values())

    def check_access(address, size, writable):
        if not access_allowed(address, size, writable):
            raise OutsideFixture("undeclared_write" if writable else "undeclared_read",
                                 address=address, size=size)

    watched = [(name, region["va"], region["size"]) for name, region in regions.items()
               if region.get("trace_writes")]

    def observe_write(address, size, value, origin):
        for name, start, extent in watched:
            if inside(address, size, start, extent):
                if size > 8:
                    raise OutsideFixture("wide_traced_store", address=address, size=size)
                observation_budget.consume(64 + size * 2)
                payload = (value & ((1 << (size * 8)) - 1)).to_bytes(size, "little")
                transitions.append({"region": name, "offset": address - start,
                                    "before": read(address, size).hex(), "after": payload.hex(),
                                    "origin": origin, "calls_entered": len(trace)})

    def memory_hook(_uc, access, address, size, value, _data):
        check_access(address, size, access == ux.UC_MEM_WRITE)
        if access == ux.UC_MEM_WRITE:
            observe_write(address, size, value, "machine")

    def observe_call(name, policy, synthetic):
        observation_budget.consume(64 + 8 * len(policy["args"]))
        esp = reg("esp")
        stack_offset = 4
        arguments = []
        for arg in policy["args"]:
            if arg in WIDTHS:
                if not inside(esp + stack_offset, 4, STACK, STACK_SIZE):
                    raise OutsideFixture("call_frame_outside_stack", stub=name)
                arguments.append(int.from_bytes(read(esp + stack_offset, WIDTHS[arg]), "little"))
                stack_offset += 4
            else:
                arguments.append(reg(arg))
        record = {"callee": name, "stubbed": synthetic, "arguments": arguments}
        trace.append(record)
        return esp, arguments, record

    def snapshots(policy):
        observation_budget.consume(sum(regions[name]["size"] for name in policy.get("observe", [])))
        return {name: observed_region(name).hex() for name in policy.get("observe", [])}

    def stub_call(name, policy):
        esp, arguments, record = observe_call(name, policy, True)
        record["before"] = snapshots(policy)
        responses = case.get("responses", {}).get(name, policy.get("responses", []))
        index = counts[name]
        counts[name] += 1
        response = responses[index] if index < len(responses) else policy.get("default")
        if response is None:
            raise OutsideFixture("stub_response_exhausted", stub=name, call_index=index)
        pop = integer(policy.get("pop", 0))
        if not inside(esp, 4 + pop, STACK, STACK_SIZE):
            raise OutsideFixture("call_frame_outside_stack", stub=name)
        ret = int.from_bytes(read(esp, 4), "little")
        writes = []
        for target, offset, kind, value in response.get("writes", []):
            address = arguments[integer(target["arg"])] if isinstance(target, dict) else integer(target, variables)
            payload = scalar(integer(value, variables), WIDTHS[kind])
            address += integer(offset, variables)
            check_access(address, len(payload), True)
            observation_budget.consume(24 + len(payload))
            observe_write(address, len(payload), int.from_bytes(payload, "little"), name)
            machine.mem_write(address, payload)
            writes.append({"va": address, "bytes": payload.hex()})
        outputs = {}
        for register in ("eax", "ecx", "edx"):
            if register in response:
                value = int.from_bytes(scalar(integer(response[register], variables), 4), "little")
                set_reg(register, value)
                outputs[register] = value
        record["writes"] = writes
        record["register_outputs"] = outputs
        record["after"] = snapshots(policy)
        record["response_index"] = index if index < len(responses) else "default"
        set_reg("esp", esp + 4 + pop)
        set_reg("eip", ret)

    def code_hook(_uc, address, size, _data):
        nonlocal started
        if address in stubs:
            stub_call(*stubs[address])
            return
        if not any(inside(address, size, va, extent) for va, extent in valid_code):
            raise OutsideFixture("unexpected_execution", address=address)
        if started and address in targets_by_va:
            name = targets_by_va[address]
            if name not in helpers:
                raise OutsideFixture("untraced_callee", callee=name, address=address)
            policy = helpers[name]
            _, _, record = observe_call(name, policy, False)
            record["before"] = snapshots(policy)
        started = True

    machine.hook_add(ux.UC_HOOK_CODE, code_hook)
    machine.hook_add(ux.UC_HOOK_MEM_READ | ux.UC_HOOK_MEM_WRITE, memory_hook)
    outcome = {"kind": "returned"}
    try:
        machine.emu_start(target_entry, STOP, count=instruction_limit)
        if reg("eip") != STOP:
            outcome = {"kind": "instruction_limit", "pc": reg("eip")}
    except OutsideFixture as error:
        outcome = error.details | {"pc": reg("eip")}
    except ux.UcError as error:
        outcome = {"kind": "emulator_fault", "errno": error.errno, "pc": reg("eip")}
    abi = {"esp_delta": reg("esp") - SP, "nonvolatile": {name: reg(name) for name in NONVOLATILE}}
    if outcome["kind"] == "returned":
        expected = 4 + integer(case.get("pop", 0))
        if abi["esp_delta"] != expected or any(reg(n) != registers[n] & 0xffffffff for n in NONVOLATILE):
            outcome = {"kind": "abi_violation", "expected_esp_delta": expected}
    result = {name: reg(name.split(":")[0]) & ((1 << (8 * WIDTHS[name.split(":")[1]])) - 1)
              for name in case.get("returns", [])} if outcome["kind"] == "returned" else {}
    final = {name: observed_region(name) for name in initial}
    for name, responses in case.get("responses", {}).items():
        if outcome["kind"] == "returned" and counts[name] < len(responses):
            outcome = {"kind": "unused_scripted_responses", "stub": name, "consumed": counts[name]}
            break
    return {"outcome": outcome, "abi": abi, "returns": result, "calls": trace,
            "state_transitions": transitions}, final


class ObservationBudget:
    def __init__(self):
        self.remaining = MAX_OBSERVED_BYTES

    def consume(self, size):
        if self.remaining < size:
            raise OutsideFixture("observation_budget")
        self.remaining -= size


def first_difference(original, candidate, left, right, regions):
    for field, kind in (("calls", "call"), ("state_transitions", "state_transition")):
        for index in range(max(len(original[field]), len(candidate[field]))):
            native_event = original[field][index] if index < len(original[field]) else None
            source_event = candidate[field][index] if index < len(candidate[field]) else None
            if native_event != source_event:
                return {"kind": kind, "index": index, "original": native_event, "candidate": source_event}
    for field in ("outcome", "abi", "returns"):
        if original[field] != candidate[field] or (field == "outcome" and original[field]["kind"] != "returned"):
            return {"kind": field, "original": original[field], "candidate": candidate[field]}
    for name, before in left.items():
        if before != right[name]:
            offset = next(i for i, (a, b) in enumerate(zip(before, right[name])) if a != b)
            return {"kind": "memory", "region": name, "offset": offset, "va": regions[name]["va"] + offset,
                    "original": before[offset], "candidate": right[name][offset]}
    return None


def run(selector, fixture, scratch, original_root):
    recovery = ROOT / "recovery.json"
    recovery_bytes, fixture_bytes = recovery.read_bytes(), fixture.read_bytes()
    spec = json.loads(fixture_bytes)
    require(spec["schema"] == 1, "Unsupported fixture schema")
    ids = list(spec["functions"])
    require(ids and len(ids) == len(set(ids)) <= 64, "Fixture needs 1..64 distinct function IDs")
    require(selector == spec["family"] or selector in ids, "Selector is outside the fixture")
    ledger = {row["id"]: row for row in json.loads(recovery_bytes)["functions"]}
    rows = [ledger[name] for name in ids]
    target, expected_hash = rows[0]["target"], rows[0]["target_sha256"]
    require(all((row["target"], row["target_sha256"]) == (target, expected_hash) for row in rows),
            "A fixture must use one pinned PC image")
    oracle = repo_path(original_root, target)
    pe = PE(oracle)
    require(digest(pe.data) == expected_hash, "Oracle differs from the ledger pin")
    require(pe.pe.FILE_HEADER.Machine == 0x14c and pe.pe.OPTIONAL_HEADER.Magic == 0x10b, "Expected x86 PE32")
    image_size = pe.pe.OPTIONAL_HEADER.SizeOfImage
    require(0 < image_size <= 64 << 20, "Unsupported image size")
    image = pe.pe.get_memory_mapped_image().ljust(image_size, b"\0")
    require(len(image) == image_size, "PE mapping exceeds SizeOfImage")
    entries = {}
    for row in rows:
        rva, size = integer(row["rva"]), integer(row["size"])
        require(any(inside(rva, size, section["virtual_address"], section["raw_size"])
                    and section["characteristics"] & 0x20000000 for section in pe.sections),
                f'{row["id"]}: native extent is outside file-backed code')
        entries[row["id"]] = (pe.image_base + rva, size)
    runtime = verify_runtime(ux, UNICORN_DEPS)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, timeout=10).strip()
    toolchain_id = verify_toolchain(DEFAULT_TOOLCHAIN)
    support = ["scripts/coff.py", "scripts/env.py", "scripts/match.py", "scripts/pe.py",
               "renderer_contract/tests/oracle_common.py", "toolchains/manifest.json"]
    pins = {ROOT / path: file_digest(ROOT / path) for path in support}
    pins.update({recovery: digest(recovery_bytes), fixture: digest(fixture_bytes),
                 oracle: expected_hash, Path(__file__).resolve(): file_digest(Path(__file__)),
                 Path(runtime["native_dll_path"]): runtime["native_dll_sha256"]})
    regions = region_inputs(spec["regions"], pe, original_root, pins)
    constants = {key: integer(value) for key, value in spec.get("constants", {}).items()}
    require(not (regions.keys() & constants.keys()), "Duplicate region/constant name")
    constants.update({name: row["va"] for name, row in regions.items()})
    stubs, bindings = {}, {symbol: integer(value, constants) for symbol, value in spec.get("bindings", {}).items()}
    for symbol, address in bindings.items():
        require(any(inside(address, 1, r["va"], r["size"]) for r in regions.values()),
                f"{symbol}: data binding is outside declared regions")
    for name, policy in spec.get("stubs", {}).items():
        require(("va" in policy) != ("rva" in policy), f"{name}: specify one stub address")
        address = pe.image_base + integer(policy["rva"]) if "rva" in policy else integer(policy["va"])
        require(0 < address < 0xffffffff and address not in stubs
                and not inside(address, 1, STACK, STACK_SIZE), f"{name}: invalid stub address")
        require(not any(inside(address, 1, r["va"], r["size"]) for r in regions.values()),
                f"{name}: stub overlaps data")
        stubs[address] = (name, policy)
        for symbol in policy.get("symbols", []):
            require(symbol not in bindings, f"Duplicate binding {symbol}")
            bindings[symbol] = address
    helpers = spec.get("trace_helpers", {})
    require(set(helpers) <= set(ids), "Unknown traced helper")
    for name, policy in [*stubs.values(), *helpers.items()]:
        require(all(arg in WIDTHS or arg in ("ecx", "edx") for arg in policy["args"]),
                f"{name}: invalid argument signature")
        require(set(policy.get("observe", [])) <= regions.keys(), f"{name}: unknown observed region")
        require(integer(policy.get("pop", 0)) in (0, 4 * sum(a in WIDTHS for a in policy["args"])),
                f"{name}: invalid stack cleanup")
    for _, policy in stubs.values():
        validate_responses(policy.get("responses", []))
        if "default" in policy:
            validate_responses([policy["default"]])
    for start, size in entries.values():
        require(not any(inside(address, 1, start, size) for address in stubs), "Stub overlaps native code")
    for region in regions.values():
        span = (region["va"], region["size"])
        for section in pe.sections:
            if section["characteristics"] & 0x20000000 and overlaps(
                    span, (pe.image_base + section["virtual_address"],
                           max(section["virtual_size"], section["raw_size"]))):
                require(not region["writable"] and not region["writes"]
                        and "pe_rva" in region["initial"]
                        and pe.image_base + integer(region["initial"]["pe_rva"]) == region["va"],
                        "A region overlapping native code must be unmodified file-backed bytes")
                region["code_read_only"] = True
    code, builds = candidate_code(rows, bindings, scratch, pins, toolchain_id)
    for address, data in code.values():
        require(not overlaps((address, align(len(data))), (pe.image_base, align(len(image))))
                and all(not overlaps((address, align(len(data))), (r["va"], r["size"])) for r in regions.values())
                and all(not inside(p, 1, address, align(len(data))) for p in stubs),
                "Candidate contribution mapping conflicts with fixture")
    selected = []
    stub_names = {name for name, _ in stubs.values()}
    for case in cases_from(spec):
        require(case["entry"] in ids, f'{case["name"]}: unknown function ID')
        if selector == spec["family"] or selector == case["entry"]:
            selected.append(case)
    require(0 < len(selected) <= 1000, "Selector needs 1..1000 cases")
    require(len(selected) * sum(r["size"] for r in regions.values()) <= MAX_OBSERVED_BYTES,
            "Case matrix exceeds 4 MiB of declared regions across the plan; split the fixture")
    limit = integer(spec.get("instruction_limit", 50000))
    require(0 < limit <= 1000000, "Instruction budget must be 1..1000000 per side")
    results = []
    divergence = None
    observation_budget = ObservationBudget()
    native_observation_budget = ObservationBudget()
    for case in selected:
        values = {key: integer(value, constants) for key, value in case.get("vars", {}).items()}
        require(not (values.keys() & constants.keys()), "Case variable shadows a constant")
        variables = constants | values
        require(set(case.get("writes", {})) <= regions.keys(), "Case writes name unknown regions")
        require(set(case.get("responses", {})) <= stub_names, "Case response names unknown stub")
        for responses in case.get("responses", {}).values():
            validate_responses(responses)
        require(all(name in ("eax:u8", "eax:u16", "eax:u32", "edx:u32") for name in case.get("returns", [])),
                "Unsupported return register or width")
        require(integer(case.get("pop", 0)) in (0, 4 * len(case.get("args", []))), "Invalid entry stack cleanup")
        args = [integer(value, variables) for value in case.get("args", [])]
        require(len(args) <= 128, "Too many stack arguments")
        registers = ENTRY_REGS | {key: integer(value, variables) for key, value in case.get("registers", {}).items()}
        require(set(registers) == set(ENTRY_REGS), "Unsupported entry register")
        initial = {}
        for name, region in regions.items():
            data = bytearray(region["data"])
            writes = [*region["writes"], *case.get("writes", {}).get(name, [])]
            require(not writes or not region.get("code_read_only"), "Case would modify native code")
            encode_writes(data, writes, variables)
            initial[name] = bytes(data)
        common = (code, entries, helpers, stubs, regions, initial, case, registers, args, variables, limit)
        original, left = execute(image, pe.image_base, True, *common, native_observation_budget)
        candidate, right = execute(image, pe.image_base, False, *common, observation_budget)
        difference = first_difference(original, candidate, left, right, regions)
        report = {"case": case["name"], "entry": case["entry"], "inputs": case,
                  "resolved_variables": values, "stack_args": args, "entry_registers": registers,
                  "initial_sha256": {n: digest(data) for n, data in initial.items()},
                  "original": original, "candidate": candidate, "first_divergence": difference, "memory": {}}
        for name, before in initial.items():
            left_diff = changed_bytes(before, left[name])
            right_diff = left_diff if left[name] == right[name] else changed_bytes(before, right[name])
            report["memory"][name] = {"original": left_diff, "candidate": right_diff,
                                       "equal": left[name] == right[name]}
        results.append(report)
        if divergence is None and difference is not None:
            divergence = {"case": case["name"], "entry": case["entry"], **difference}
    for path, digest_before in pins.items():
        require(file_digest(path) == digest_before, f"Input changed during verification: {path}")
    source_files = {}
    for path, value in pins.items():
        if path.is_relative_to(ROOT) and (path.is_relative_to(ROOT / "src") or path.is_relative_to(ROOT / "config")):
            source_files[path.relative_to(ROOT).as_posix()] = value
        elif path.is_relative_to(DEFAULT_TOOLCHAIN):
            source_files["toolchain/" + path.relative_to(DEFAULT_TOOLCHAIN).as_posix()] = value
    return {
        "schema": 1, "kind": "bounded_function_differential", "family": spec["family"], "selector": selector,
        "scope": spec["scope"], "limit": "Finite observed function behavior under the declared initial state, ABI and stubs.",
        "execution": "x86 Unicorn at reviewed RVAs and relocated fresh COFF entries, without OS module startup",
        "provenance": {"head": head, "recovery_sha256": pins[recovery], "fixture_sha256": pins[fixture],
                       "harness_sha256": pins[Path(__file__).resolve()], "target": target,
                       "target_sha256": expected_hash, "toolchain": toolchain_id, "emulator": runtime,
                       "python": sys.version.split()[0], "source_sha256": source_files,
                       "support_sha256": {path: pins[ROOT / path] for path in support}},
        "builds": builds, "compiler_calls": len(builds),
        "functions": [{k: row[k] for k in ("id", "status", "rva", "size", "source", "symbol", "flags")} |
                      {"native_extent_sha256": digest(pe.read_rva(integer(row["rva"]), integer(row["size"]))),
                       "candidate_va": code[row["id"]][0], "candidate_size": len(code[row["id"]][1]),
                       "candidate_sha256": digest(code[row["id"]][1])} for row in rows],
        "regions": {name: {k: v for k, v in row.items() if k != "data"} for name, row in regions.items()},
        "entry_defaults": {"registers": ENTRY_REGS, "stack_va": STACK, "stack_size": STACK_SIZE,
                           "esp": SP, "return_sentinel": STOP, "stack_fill": 0},
        "bindings": bindings, "stubs": {name: policy | {"resolved_va": va}
                                         for va, (name, policy) in stubs.items()}, "trace_helpers": helpers,
        "constants": constants, "random_cases": spec.get("random_cases", []), "instruction_limit": limit,
        "observation_budget_bytes_per_side": MAX_OBSERVED_BYTES,
        "cases_run": len(results), "passed": sum(row["first_divergence"] is None for row in results),
        "first_divergence": divergence, "cases": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selector", help="Fixture family or exact recovery ID")
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="JSON receipt under work/")
    parser.add_argument("--original-root", type=Path, default=ROOT)
    args = parser.parse_args()
    output = args.output.resolve()
    fixture = args.fixture.resolve()
    if not output.is_relative_to(ROOT / "work") or output == fixture:
        parser.error("Choose a separate receipt under work/")
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="differential-", dir=output.parent) as temp:
            scratch = Path(temp)
            report = run(args.selector, fixture, scratch, args.original_root.resolve())
            staged_receipt = scratch / "receipt.json"
            staged_receipt.write_bytes((json.dumps(report, indent=2) + "\n").encode("utf-8"))
            staged_receipt.replace(output)
    except (ValueError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        parser.error(str(error))
    print(f'{report["passed"]}/{report["cases_run"]} cases passed. {output}')
    if report["first_divergence"]:
        print(json.dumps(report["first_divergence"]))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
