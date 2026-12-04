"""Finite Unicorn comparison for the configured, unledgered ENG1 color writer."""
from __future__ import annotations

import hashlib
import itertools
import json
import os
from pathlib import Path
import random
import struct
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "recovery.json").is_file())
OUT = ROOT / "work/pk17/fixtures/eng1_color"
sys.path[:0] = [str(ROOT / "scripts"), "C:/tools/hercules/python",
                "C:/tools/hercules/renderer-oracle-python"]

import capstone
from capstone.x86_const import X86_OP_IMM
from coff import COFF
from match import DEFAULT_TOOLCHAIN, compile_source, digest, verify_toolchain
from pe import PE
import pefile
import unicorn as ux
from unicorn import x86_const

import differential

SOURCE = ROOT / "src/eng1/color.c"
CONFIG = ROOT / "config/eng1/sources.json"
ORACLE = ROOT / "assets/pc/HERCULES/ENG1.DLL"
SYMBOL = "_eng1_frame_color_write_5e00"
RVA, EXTENT = 0x5E00, 0xA0
BASE, CODE = 0x10000000, 0x70000000
HELPER_CODE = CODE + 0x1000
DATA, DATA_SIZE = 0x61000000, 0x2000
STACK, STACK_SIZE = 0x62000000, 0x10000
SP, STOP = STACK + 0x8000, STACK + 0xF000
EXPECTED_ORACLE_SHA256 = "01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757"
CHANNELS = {"_g_frame_global_734f0": 0x734F0,
            "_g_frame_global_734f1": 0x734F1,
            "_g_frame_global_734f2": 0x734F2,
            "_g_dispatch_frame_base_71ec8": 0x71EC8}
REGS = {name: getattr(x86_const, "UC_X86_REG_" + name.upper())
        for name in ("eax", "ebx", "ecx", "edx", "esi", "edi", "ebp", "esp", "eip", "eflags")}
NONVOLATILE = {"ebx": 0x12345678, "esi": 0x23456789,
               "edi": 0x3456789A, "ebp": 0x456789AB}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def align(value: int) -> int:
    return (value + 0xFFF) & ~0xFFF


def pack32(value: int) -> bytes:
    return struct.pack("<I", value & 0xFFFFFFFF)


def compile_inputs():
    OUT.mkdir(parents=True, exist_ok=True)
    if sha(ORACLE) != EXPECTED_ORACLE_SHA256:
        raise ValueError("ENG1.DLL differs from its fixed oracle identity")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    configured = [row for row in config.get("functions", [])
                  if row.get("source") == "src/eng1/color.c"
                  and int(row.get("rva", "0"), 0) == RVA
                  and row.get("symbol") == SYMBOL]
    if len(configured) != 1:
        raise ValueError("The configured ENG1 extent/source mapping changed")
    recovery = json.loads((ROOT / "recovery.json").read_text(encoding="utf-8"))
    if any(row.get("rva") == hex(RVA) and row.get("target") == "assets/pc/HERCULES/ENG1.DLL"
           for row in recovery["functions"]):
        raise ValueError("This fixture is only for the function with no recovery row")

    metrics = OUT / "compiler_events"
    os.environ["HERCULES_COMPILE_METRICS_DIR"] = str(metrics)
    vc5_toolchain = verify_toolchain(DEFAULT_TOOLCHAIN)
    manifest = json.loads((ROOT / "toolchains/manifest.json").read_text(encoding="utf-8"))
    vc5_manifest = next(row for row in manifest["toolchains"]
                        if row["directory"] == DEFAULT_TOOLCHAIN.name)
    vc5_obj_path, vc5_command = compile_source(SOURCE, ["/O2"])
    vc5_obj = COFF(vc5_obj_path)

    pins: dict[Path, str] = {}
    modern_toolchain = differential.modern_toolchain(pins)
    modern_obj_path = OUT / "modern_color.obj"
    modern_obj, modern_command = differential.modern_object(
        SOURCE, SOURCE, modern_obj_path, pins)
    for path in (SOURCE, CONFIG, ORACLE, Path(__file__).resolve(),
                 ROOT / "scripts/match.py", ROOT / "scripts/coff.py",
                 ROOT / "scripts/pe.py", ROOT / "scripts/differential.py",
                 ROOT / "scripts/env.py", ROOT / "toolchains/manifest.json"):
        pins[path] = sha(path)
    return {
        "vc5": (vc5_obj, vc5_obj_path, vc5_command, vc5_toolchain),
        "modern-msvc": (modern_obj, modern_obj_path, modern_command, modern_toolchain),
        "pins": pins,
        "vc5_manifest": vc5_manifest,
    }


def contribution(obj: COFF) -> dict:
    fn = obj.function(SYMBOL)
    return fn


def relocate(fn: dict, at: int, internal: dict[str, int] | None = None) -> bytes:
    payload = bytearray(fn["data"])
    internal = internal or {}
    for item in fn["relocations"]:
        name, offset, kind = item["symbol"], item["offset"], item["type"]
        key = name if name.startswith("_") else "_" + name
        if key in CHANNELS:
            target = BASE + CHANNELS[key]
        elif name in internal:
            target = internal[name]
        else:
            raise ValueError(f"Unsupported relocation in {SYMBOL}: {item}")
        addend = struct.unpack_from("<I", payload, offset)[0]
        if kind == 6:  # IMAGE_REL_I386_DIR32
            value = target + addend
        elif kind == 0x14:  # IMAGE_REL_I386_REL32
            value = target + addend - (at + offset + 4)
        else:
            raise ValueError(f"Unsupported relocation kind {kind:#x}: {item}")
        struct.pack_into("<I", payload, offset, value & 0xFFFFFFFF)
    return bytes(payload)


def disassembly(raw: bytes, address: int, origin: int) -> dict:
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    rows = []
    edges = []
    decoded_bytes = 0
    for ins in decoder.disasm(raw, address):
        offset = ins.address - origin
        ops = ins.op_str
        if ins.group(capstone.CS_GRP_JUMP) or ins.group(capstone.CS_GRP_CALL):
            immediates = [operand.imm for operand in ins.operands if operand.type == X86_OP_IMM]
            if immediates:
                target = immediates[0]
                edges.append({"from": offset, "to": target - origin, "kind": ins.mnemonic})
                ops = ops.replace(hex(target), f"off_{target - origin:x}")
        rows.append({"offset": offset, "bytes": ins.bytes.hex(),
                     "instruction": (ins.mnemonic + (" " + ops if ops else ""))})
        decoded_bytes += ins.size
    return {"decoded_bytes": decoded_bytes, "total_bytes": len(raw),
            "complete": decoded_bytes == len(raw), "instruction_count": len(rows),
            "instructions": rows, "control_flow_edges": edges}


def cases() -> list[dict]:
    result = []
    edge = (0, 1, 254, 255)
    for rgb in itertools.product(edge, repeat=3):
        result.append({"name": "edge_" + "_".join(map(str, rgb)), "channels": rgb})
    for channel in range(3):
        for value in range(256):
            rgb = [0x80, 0x7F, 0x55]
            rgb[channel] = value
            result.append({"name": f"channel{channel}_all_{value:02x}", "channels": tuple(rgb)})
    rng = random.Random(0x5E00)
    for index in range(64):
        result.append({"name": f"mixed_seed_5e00_{index:03d}",
                       "channels": tuple(rng.randrange(256) for _ in range(3))})
    return result


def writable_sections(pe: PE) -> list[dict]:
    result = []
    for section in pe.sections:
        if section["characteristics"] & 0x80000000:
            size = max(section["virtual_size"], section["raw_size"])
            if size:
                result.append({"name": section["name"],
                               "va": BASE + section["virtual_address"],
                               "rva": section["virtual_address"], "size": size})
    if not result:
        raise ValueError("No writable module sections were found")
    return result


def initial_frame(case_index: int) -> bytes:
    rng = random.Random(0x71EC0000 + case_index)
    return bytes(rng.randrange(256) for _ in range(DATA_SIZE))


def execute(image: bytes, image_size: int, writable: list[dict], raw: bytes,
            helper_raw: bytes | None, native: bool,
            channels: tuple[int, int, int], frame: bytes, arg: int) -> dict:
    machine = ux.Uc(ux.UC_ARCH_X86, ux.UC_MODE_32)
    machine.mem_map(BASE, align(image_size))
    machine.mem_write(BASE, image)
    machine.mem_map(DATA, align(DATA_SIZE))
    machine.mem_write(DATA, frame)
    machine.mem_map(STACK, STACK_SIZE)
    if not native:
        machine.mem_map(CODE, align(len(raw)))
        machine.mem_write(CODE, raw)
        if helper_raw:
            machine.mem_map(HELPER_CODE, align(len(helper_raw)))
            machine.mem_write(HELPER_CODE, helper_raw)
    for index, value in enumerate(channels):
        machine.mem_write(BASE + 0x734F0 + index, bytes([value]))
    machine.mem_write(BASE + 0x71EC8, pack32(DATA))
    machine.mem_write(SP, pack32(STOP) + pack32(arg))
    machine.reg_write(REGS["esp"], SP)
    machine.reg_write(REGS["eflags"], 0x202)
    for name, value in NONVOLATILE.items():
        machine.reg_write(REGS[name], value)

    code_start = BASE + RVA if native else CODE
    code_size = EXTENT if native else len(raw)
    code_ranges = [(code_start, code_start + code_size)]
    if not native and helper_raw:
        code_ranges.append((HELPER_CODE, HELPER_CODE + len(helper_raw)))
    writable_ranges = [(row["va"], row["va"] + row["size"]) for row in writable]
    allowed_reads = [(BASE, BASE + image_size), (DATA, DATA + DATA_SIZE),
                     (STACK, STACK + STACK_SIZE), *code_ranges]
    allowed_writes = writable_ranges + [(DATA, DATA + DATA_SIZE), (STACK, STACK + STACK_SIZE)]
    calls = []
    internal_calls = []
    outside = []
    instruction_count = 0

    def code_hook(uc, address, size, _):
        nonlocal instruction_count
        if address == STOP:
            uc.emu_stop()
            return
        instruction_count += 1
        if not any(start <= address < end for start, end in code_ranges):
            outside.append({"kind": "execution", "address": hex(address)})
            uc.emu_stop()
        elif not native and address == HELPER_CODE:
            esp = uc.reg_read(REGS["esp"])
            component = struct.unpack("<I", bytes(uc.mem_read(esp + 4, 4)))[0]
            internal_calls.append({"target": "_eng1_clamp_above_255", "component": component})

    def memory_hook(uc, access, address, size, value, _):
        ranges = allowed_writes if access == ux.UC_MEM_WRITE else allowed_reads
        if not any(start <= address and address + size <= end for start, end in ranges):
            outside.append({"kind": "write" if access == ux.UC_MEM_WRITE else "read",
                            "address": hex(address), "size": size})
            uc.emu_stop()

    machine.hook_add(ux.UC_HOOK_CODE, code_hook)
    machine.hook_add(ux.UC_HOOK_MEM_READ | ux.UC_HOOK_MEM_WRITE, memory_hook)
    entry = BASE + RVA if native else CODE
    machine.emu_start(entry, STOP, count=100000)
    if machine.reg_read(REGS["eip"]) != STOP:
        outside.append({"kind": "did_not_return", "pc": hex(machine.reg_read(REGS["eip"]))})
    if machine.reg_read(REGS["esp"]) != SP + 4:
        outside.append({"kind": "stack_delta", "actual": machine.reg_read(REGS["esp"]) - SP})
    nonvolatile = {name: machine.reg_read(REGS[name]) for name in NONVOLATILE}
    if nonvolatile != NONVOLATILE:
        outside.append({"kind": "nonvolatile", "actual": nonvolatile})
    module = {row["name"]: bytes(machine.mem_read(row["va"], row["size"])) for row in writable}
    backing = bytes(machine.mem_read(DATA, DATA_SIZE))
    return {"calls": calls, "module_writable": module, "synthetic_backing": backing,
            "return": None, "abi": {"esp_delta": machine.reg_read(REGS["esp"]) - SP,
                                     "nonvolatile": nonvolatile},
            "source_internal_calls": internal_calls,
            "instructions_executed": instruction_count, "outside_domain": outside}


def summarize(execution: dict) -> dict:
    return {"calls": execution["calls"],
            "module_writable_sha256": {name: digest(value)
                                       for name, value in execution["module_writable"].items()},
            "synthetic_backing_sha256": digest(execution["synthetic_backing"]),
            "return": execution["return"], "abi": execution["abi"],
            "instructions_executed": execution["instructions_executed"],
            "outside_domain": execution["outside_domain"]}


def main() -> int:
    builds = compile_inputs()
    pe = PE(ORACLE)
    image = pe.pe.get_memory_mapped_image().ljust(pe.pe.OPTIONAL_HEADER.SizeOfImage, b"\0")
    image_size = pe.pe.OPTIONAL_HEADER.SizeOfImage
    writable = writable_sections(pe)
    native_bytes = pe.read_rva(RVA, EXTENT)
    native_diag = disassembly(native_bytes, BASE + RVA, BASE + RVA)
    results = []
    mismatches = []
    compiler_info = {}
    for mode in ("vc5", "modern-msvc"):
        obj, obj_path, command, toolchain = builds[mode]
        fn = contribution(obj)
        helper_fn = obj.function("_eng1_clamp_above_255")
        candidate_raw = relocate(fn, CODE, {"_eng1_clamp_above_255": HELPER_CODE})
        helper_raw = relocate(helper_fn, HELPER_CODE)
        diagnostic = disassembly(candidate_raw, CODE, CODE)
        compiler_info[mode] = {"object": str(obj_path), "object_sha256": sha(obj_path),
                               "command": [str(x) for x in command],
                               "toolchain": toolchain,
                               "candidate_size": len(candidate_raw),
                               "candidate_function_sha256": digest(candidate_raw),
                               "same_unit_helper_size": len(helper_raw),
                               "same_unit_helper_sha256": digest(helper_raw),
                               "relocations": fn["relocations"],
                               "diagnostic": diagnostic}
        for index, case in enumerate(cases()):
            frame = initial_frame(index)
            arg = 0xA5000000 | index
            native = execute(image, image_size, writable, b"", None, True,
                             case["channels"], frame, arg)
            candidate = execute(image, image_size, writable, candidate_raw, helper_raw, False,
                                 case["channels"], frame, arg)
            native_summary, source_summary = summarize(native), summarize(candidate)
            behavioral_fields = ("calls", "module_writable_sha256", "synthetic_backing_sha256",
                                 "return", "abi", "outside_domain")
            equal = all(native_summary[field] == source_summary[field]
                        for field in behavioral_fields)
            expected = list(frame)
            r, g, b = case["channels"]
            for offset, value in ((0x19, r), (0x1A, g), (0x1B, b),
                                  (0x14A1, r), (0x14A2, g), (0x14A3, b)):
                expected[offset] = value
            expected = bytes(expected)
            native_effect_ok = native["synthetic_backing"] == expected
            source_effect_ok = candidate["synthetic_backing"] == expected
            row = {"name": case["name"], "channels": list(case["channels"]),
                   "arg": arg, "domain": "three independently seeded unsigned-byte channels; 0x2000-byte frame backing",
                   "native": native_summary, "source": source_summary,
                   "source_internal_calls": candidate["source_internal_calls"],
                   "equal": equal, "native_effect_matches_original_instructions": native_effect_ok,
                   "source_effect_matches_original_instructions": source_effect_ok}
            results.append({"compiler": mode, **row})
            if not equal or not native_effect_ok or not source_effect_ok:
                mismatches.append({"compiler": mode, **row})

    source_native = sha(SOURCE)
    final_pins = builds["pins"]
    changed = {str(path): {"expected": value, "actual": sha(path)}
               for path, value in final_pins.items() if not path.is_file() or sha(path) != value}
    receipt = {
        "schema": "pk17.eng1_color_fixture.v1",
        "id": "ENG1:05e00", "rva": "0x5e00", "configured_native_extent": EXTENT,
        "recovery_row": None,
        "configured_source": "src/eng1/color.c", "symbol": SYMBOL,
        "configured_source_record": configured_record(),
        "source_sha256": source_native,
        "oracle": str(ORACLE), "oracle_sha256": sha(ORACLE),
        "execution": "Unicorn x86 PE mapping: native original instructions at 0x10005e00; relocated source contribution at 0x70000000. No OS process or original module loader.",
        "domain": {
            "arguments": "one ignored 32-bit cdecl frame-word argument; tested fixed mixed values across 896 cases",
            "globals": "three typed unsigned-byte channels at ENG1 RVAs 0x734f0, 0x734f1, 0x734f2; each byte individually spans all 256 values; edge Cartesian product and 64 deterministic mixed triples",
            "pointer": "frame pointer global at RVA 0x71ec8 points into 0x2000 bytes of seeded synthetic backing; only that allocation is in-domain",
            "effects": "full writable PE sections and full synthetic backing compared; return ignored for void ABI; no external calls expected or observed",
        },
        "native_diagnostic": native_diag,
        "compilers": compiler_info,
        "vc5_toolchain_manifest": builds["vc5_manifest"],
        "input_sha256": {str(path): value for path, value in
                          sorted(final_pins.items(), key=lambda item: str(item[0]).lower())},
        "case_count": len(results) // 2, "compiler_case_count": len(results),
        "passed": len(results) - len(mismatches), "mismatches": mismatches,
        "results": results,
        "source_hashes_unchanged": not changed, "source_hash_mismatches": changed,
        "limitations": ["Finite typed-byte domain, not a universal proof.",
                        "No display, renderer, host callback or whole-module startup is exercised.",
                        "The original code range comes from the packet/configured 0x5e00 extent because no recovery row exists."],
    }
    receipt_path = OUT / "eng1_color_fixture.json"
    receipt_path.write_bytes((json.dumps(receipt, indent=2) + "\n").encode("utf-8"))
    print(f"ENG1:05e00: {receipt['passed']}/{receipt['compiler_case_count']} compiler cases passed; receipt {receipt_path}")
    return 0 if not mismatches and not changed else 1


def configured_record() -> dict:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    return next(row for row in config["functions"]
                if row.get("source") == "src/eng1/color.c"
                and int(row.get("rva", "0"), 0) == RVA
                and row.get("symbol") == SYMBOL)


if __name__ == "__main__":
    raise SystemExit(main())
