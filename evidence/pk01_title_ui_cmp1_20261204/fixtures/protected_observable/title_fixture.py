"""Bounded TITLE native/source instruction fixtures with explicit call hooks.

Original PC code is interpreted under Unicorn. No original DLL is loaded by the
Windows loader or executed as a host process. Native and relocatable source
contributions share the TITLE image/data coordinate system; every callee entry
outside the selected function is stopped, recorded, seeded, and returned from.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

def _find_repo_root(path):
    for parent in path.resolve().parents:
        if (parent / 'src').is_dir() and (parent / 'scripts').is_dir():
            return parent
    raise RuntimeError('repository root not found from ' + str(path))
ROOT = _find_repo_root(Path(__file__).resolve())
LANE = ROOT / "work/pk01"
sys.path[:0] = [str(ROOT / "scripts"), "C:/tools/hercules/python",
                "C:/tools/hercules/renderer-oracle-python"]

import capstone
import differential
from coff import COFF
from pe import PE
import pefile
from title_behavioral import context_files
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

ORIGINAL = ROOT / "assets/pc/HERCULES/TITLE.DLL"
ORIGINAL_SHA256 = "b17a37fb1bd5002c54cedb6dba1509bc1ca2d8483fa9724d8e4ade04fe79188b"
BASE = 0x10000000
DATA = 0x61000000
DATA_SIZE = 0x80000
STACK = 0x63000000
SP = STACK + 0x8000
STOP = STACK + 0xf000
CODE = 0x20000000

TARGETS = {
    "title.title_164b0": ("src/title/r16110.c", "_title_164b0", 0x164b0, 5664),
    "title.title_1c500": ("src/title/u197f0.c", "_title_1c500", 0x1c500, 3712),
    "title.title_09a40": ("src/title/u09a40.c", "_title_09a40", 0x9a40, 592),
    "title.title_09c90": ("src/title/u09a40.c", "_title_09c90", 0x9c90, 912),
    "title.title_0a020": ("src/title/u09a40.c", "_title_0a020", 0xa020, 736),
    "title.title_03100": ("src/title/u02b70.c", "_title_03100", 0x3100, 800),
    "title.title_03420": ("src/title/u02b70.c", "_title_03420", 0x3420, 800),
    "title.title_03740": ("src/title/u02b70.c", "_title_03740", 0x3740, 624),
    "title.title_039b0": ("src/title/u02b70.c", "_title_039b0", 0x39b0, 864),
    "title.decimal_digits": ("src/title/u197f0.c", "_set_decimal_digits", 0x1a2c0, 224),
}
EXPLICIT_SYMBOL_RVAS = {"g_engine_interface": 0x2bb40, "rand": 0x1d7b0,
                        "make_colour": 0x189a0, "s_fade": 0x2ace0,
                        "s_hold": 0x2ace4, "s_intro_variant": 0x2ace8,
                        "s_continue_flag": 0x2acec}
CALL_RVAS = {}
RESERVED = {"if", "for", "while", "switch", "sizeof", "return"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def pack32(value):
    return struct.pack("<I", value & 0xffffffff)


def get32(uc, address):
    return struct.unpack("<I", uc.mem_read(address, 4))[0]


def put32(uc, address, value):
    uc.mem_write(address, pack32(value))


def put16(uc, address, value):
    uc.mem_write(address, struct.pack("<H", value & 0xffff))


def put8(uc, address, value):
    uc.mem_write(address, bytes([value & 0xff]))


def c_function_body(source, name):
    text = Path(source).read_text(encoding="latin1")
    clean = re.sub(r"/\*.*?\*/|//[^\n]*", " ", text, flags=re.S)
    match = re.search(r"\b" + re.escape(name.lstrip("_")) + r"\s*\([^;]*?\)\s*\{", clean, re.S)
    if not match:
        raise ValueError(f"missing source body: {name} in {source}")
    depth, index = 1, match.end()
    while depth and index < len(clean):
        if clean[index] == "{":
            depth += 1
        elif clean[index] == "}":
            depth -= 1
        index += 1
    if depth:
        raise ValueError("unclosed source body: " + name)
    # Exclude the declaration and expose only executable body text so the
    # scanner does not report the function itself as a call.
    return clean[match.end():index - 1]


def expression_calls(body):
    """Return direct C call names and source argument counts for hook fallback."""
    result = {}
    pattern = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_]\w*)\s*\(")
    for match in pattern.finditer(body):
        name, start = match.group(1), match.end()
        if name in RESERVED:
            continue
        depth, commas, nonspace = 0, 0, False
        index, quote, escape = start, None, False
        while index < len(body):
            ch = body[index]
            if quote:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == quote:
                    quote = None
            elif ch in ('"', "'"):
                quote = ch
                nonspace = True
            elif ch == "(":
                depth += 1
                nonspace = True
            elif ch == ")":
                if depth == 0:
                    break
                depth -= 1
                nonspace = True
            elif ch == "," and depth == 0:
                commas += 1
            elif not ch.isspace():
                nonspace = True
            index += 1
        if index < len(body):
            argc = 0 if not nonspace else commas + 1
            result.setdefault(name, set()).add(argc)
    return result


def source_objects():
    calls = json.loads((LANE / "compiler_calls.json").read_text(encoding="utf-8"))
    found = {}
    for item in calls["source_unit_compile_events"]:
        if item.get("returncode") != 0:
            continue
        source = item["source_path"].replace("\\", "/").split("/src/", 1)[-1]
        source = "src/" + source
        obj_arg = next((arg for arg in item["command"] if arg.startswith("/Fo")), None)
        if obj_arg is None:
            continue
        obj = Path(obj_arg[3:])
        if sha(ROOT / source) != item["source_sha256"] or not obj.is_file():
            continue
        if sha(obj) != item.get("object_sha256", sha(obj)):
            continue
        found[source] = dict(path=obj, sha256=sha(obj), source_sha256=item["source_sha256"],
                             event=item)
    return found


def modern_compile(source, output, pins):
    source_path = ROOT / source
    vc = differential.MODERN_CL.parents[3]
    obj = output / (Path(source).stem + ".modern.obj")
    deps = obj.with_suffix(".deps.json")
    command = [str(differential.MODERN_CL), "/nologo", "/c", "/O2", "/Gy", "/GS-", "/TC"]
    if source == "src/title/u197f0.c":
        # Preserve native call boundaries for the fixture. The optimized
        # modern build inlines title_1a3a0 into title_1c500, while the original
        # and VC5 contribution call it; /Ob0 keeps callees behind the same
        # recording hooks without changing the source or its state logic.
        command.append("/Ob0")
    command += [
               "/sourceDependencies", str(deps)]
    for directory in [vc / "include", vc / "atlmfc/include", differential.MODERN_SDK / "um",
                      differential.MODERN_SDK / "shared", differential.MODERN_SDK / "ucrt",
                      source_path.parent]:
        command.append("/I" + str(directory))
    command.extend(["/Fo" + str(obj), str(source_path)])
    env = os.environ.copy()
    for key in ("CL", "_CL_", "INCLUDE", "LIB"):
        env.pop(key, None)
    result = subprocess.run(command, cwd=output, env=env, capture_output=True, timeout=90)
    if result.returncode or not obj.is_file():
        raise RuntimeError("Modern MSVC compile failed: " +
                           (result.stdout + result.stderr).decode(errors="replace"))
    dep_doc = json.loads(deps.read_text(encoding="utf-8-sig"))["Data"]
    for include in dep_doc["Includes"]:
        path = Path(include).resolve()
        pins[str(path)] = sha(path)
    pins[str(source_path)] = sha(source_path)
    return COFF(obj), dict(command=command, object=str(obj), object_sha256=sha(obj),
                         source_sha256=sha(source_path), includes=dep_doc["Includes"],
                         exit_code=result.returncode, stdout=(result.stdout+result.stderr).decode(errors="replace"))


def target_rva(symbol, row):
    value = symbol.lstrip("_")
    # Source globals are named with their original native data RVA.
    found = re.search(r"(?:^|_)g_([0-9a-fA-F]{5,6})(?:\$|$)", value)
    if found:
        return int(found.group(1), 16)
    found = re.search(r"(?:^|_)title_([0-9a-fA-F]{4,6})(?:$|\$)", value)
    if found:
        return int(found.group(1), 16)
    if value in EXPLICIT_SYMBOL_RVAS:
        return EXPLICIT_SYMBOL_RVAS[value]
    candidates = row.get("link_symbols", {})
    for name in (symbol, "_" + value, value):
        if name in candidates:
            address = int(str(candidates[name]), 0)
            if BASE <= address < BASE + 0x40000:
                return address - BASE
            if 0 < address < 0x40000:
                return address
    raise ValueError(f"no original-backed RVA binding for COFF reference {symbol} in {row['id']}")


def relocate_object(coff, row, code_base=CODE, image=None):
    section = coff.function(row["symbol"])
    symbol = next(s for s in coff.symbols.values()
                  if s["name"] == row["symbol"] and s["section"] > 0)
    raw = bytearray(section["data"])
    local_refs = {}
    const_sections = {}
    const_segments = []
    next_const = DATA + 0x60000
    for rel in section["relocations"]:
        name = rel["symbol"]
        same = [s for s in coff.symbols.values()
                if s["name"] == name and s["section"] == symbol["section"]]
        if name.startswith("$L") and len(same) == 1:
            target = code_base + same[0]["value"]
            local_refs[name] = dict(section=symbol["section"], value=same[0]["value"], target=target)
        elif any(s["name"] == name and s["section"] > 0 and
                 coff.sections[s["section"] - 1]["name"].startswith(".rdata")
                 for s in coff.symbols.values()):
            data_symbol = next(s for s in coff.symbols.values()
                               if s["name"] == name and s["section"] > 0)
            section_index = data_symbol["section"] - 1
            data_section = coff.sections[section_index]
            if section_index not in const_sections:
                original_at = -1
                section_data = data_section["data"]
                if image is not None and section_data:
                    native_image = image.pe.get_memory_mapped_image()
                    original_at = native_image.find(section_data)
                    if original_at >= 0 and native_image.find(section_data, original_at + 1) >= 0:
                        original_at = -1
                if original_at >= 0:
                    const_base, binding = BASE + original_at, "original_unique_bytes"
                else:
                    const_base = next_const
                    next_const += (max(1, len(section_data)) + 0xfff) & ~0xfff
                    const_segments.append(dict(address=const_base, data=section_data,
                                               section=section_index, name=data_section["name"]))
                    binding = "synthetic_object_constant"
                const_sections[section_index] = dict(base=const_base, binding=binding,
                                                     size=len(section_data), name=data_section["name"])
            target = const_sections[section_index]["base"] + data_symbol["value"]
        else:
            target = BASE + target_rva(name, row)
        offset, kind = rel["offset"], rel["type"]
        addend = struct.unpack_from("<I", raw, offset)[0]
        if kind == 6:
            value = addend + target
        elif kind == 20:
            value = addend + target - (code_base + offset + 4)
        else:
            raise ValueError(f"unsupported COFF relocation {kind} for {name} in {row['id']}")
        struct.pack_into("<I", raw, offset, value & 0xffffffff)
    return bytes(raw), local_refs, const_segments


def call_cleanup_map(code, base, source_arg_counts=None):
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    insns = list(md.disasm(code, base))
    result = {}
    for index, insn in enumerate(insns):
        if insn.mnemonic != "call":
            continue
        argc = None
        target_rva = None
        if insn.operands and insn.operands[0].type == capstone.x86_const.X86_OP_IMM:
            target = insn.operands[0].imm & 0xffffffff
            if BASE <= target < BASE + 0x40000:
                target_rva = target - BASE
        known_counts = (source_arg_counts or {}).get(target_rva, set())
        if len(known_counts) == 1:
            # The C expression is authoritative when the compiler reserves a
            # shared outgoing-argument area and cleans it after several calls.
            argc = next(iter(known_counts))
        if argc is None:
            for following in insns[index+1:index+10]:
                if following.mnemonic in ("call", "ret", "retf"):
                    break
                if following.mnemonic == "add" and len(following.operands) == 2 and \
                        following.operands[0].type == capstone.x86_const.X86_OP_REG and \
                        following.reg_name(following.operands[0].reg) == "esp" and \
                        following.operands[1].type == capstone.x86_const.X86_OP_IMM:
                    value = following.operands[1].imm
                    if value >= 0 and value % 4 == 0:
                        argc = value // 4
                        break
                if following.mnemonic == "lea" and len(following.operands) == 2 and \
                        following.operands[0].type == capstone.x86_const.X86_OP_REG and \
                        following.reg_name(following.operands[0].reg) == "esp" and \
                        following.operands[1].type == capstone.x86_const.X86_OP_MEM and \
                        following.reg_name(following.operands[1].mem.base) == "esp":
                    value = following.operands[1].mem.disp
                    if value >= 0 and value % 4 == 0:
                        argc = value // 4
                        break
        if argc is None and len(known_counts) > 1:
            # A source unit can call one variadic or overloaded helper with
            # different arities. For the ambiguous call site, a locally
            # visible push sequence disambiguates the outgoing arguments.
            pushed = 0
            locally_unresolved = False
            for previous in reversed(insns[:index]):
                if previous.mnemonic in ("call", "ret", "retf"):
                    break
                if previous.mnemonic == "push":
                    pushed += 1
                elif previous.mnemonic == "add" and len(previous.operands) == 2 and \
                        previous.operands[0].type == capstone.x86_const.X86_OP_REG and \
                        previous.reg_name(previous.operands[0].reg) == "esp" and \
                        previous.operands[1].type == capstone.x86_const.X86_OP_IMM:
                    break
                elif previous.mnemonic in ("sub", "lea", "mov") and len(previous.operands) >= 1 and \
                        previous.operands[0].type == capstone.x86_const.X86_OP_REG and \
                        previous.reg_name(previous.operands[0].reg) == "esp":
                    locally_unresolved = True
                    break
            if not locally_unresolved and pushed in known_counts:
                argc = pushed
        if argc is None:
            # stdcall callees do not have caller cleanup. Resolve their arity
            # from the matching direct C call expression; an unknown indirect
            # call remains a technical harness limit instead of being recorded
            # with a fabricated zero-argument transcript.
            counts = known_counts
            if len(counts) == 1:
                argc = next(iter(counts))
            elif len(counts) == 0 and target_rva is not None:
                argc = 0
            else:
                raise ValueError(f"cannot derive argument count at {insn.address:#x}, target {target_rva!r}")
        result[insn.address + insn.size] = argc
    return result


def writable_spans(pe):
    return [(BASE + section["virtual_address"], section["virtual_size"], section["name"])
            for section in pe.sections if section["characteristics"] & 0x80000000]


def snapshot(uc, spans):
    chunks = [bytes(uc.mem_read(start, size)) for start, size, _ in spans]
    # Reserve the upper 128 KiB for object constants (.rdata); it is executable
    # input, not writable state. Compare the complete synthetic writable domain.
    chunks.append(bytes(uc.mem_read(DATA, 0x60000)))
    return b"".join(chunks)


def stack_digest(uc):
    return hashlib.sha256(bytes(uc.mem_read(STACK, 0x10000))).hexdigest()


def observable_call_transcript(calls):
    """Drop raw stack addresses while retaining their canonical stack-pointer role."""
    codegen_stack_fields = {"args_raw", "stack_esp", "stack_memory_before_sha256",
                            "stack_memory_after_sha256"}
    return [{key: value for key, value in call.items() if key not in codegen_stack_fields}
            for call in calls]


def base_machine(pe):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    size = max(0x40000, (pe.pe.OPTIONAL_HEADER.SizeOfImage + 0xfff) & ~0xfff)
    uc.mem_map(BASE, size)
    uc.mem_write(BASE, pe.pe.get_memory_mapped_image())
    uc.mem_map(DATA, DATA_SIZE)
    uc.mem_map(STACK, 0x10000)
    uc.mem_map(CODE, 0x10000)
    uc.mem_write(STACK, bytes([0xa5]) * 0x10000)
    return uc


def set_global32(uc, rva, value):
    put32(uc, BASE + rva, value)


def setup_case(uc, row, case):
    kind = row["id"]
    args = list(case.get("args", []))
    if kind in ("title.title_09a40", "title.title_09c90", "title.title_0a020"):
        for index, rva in enumerate((0x2a228, 0x2a230, 0x2a234, 0x2a22c)):
            object_address = DATA + 0x1000 + index * 0x200
            set_global32(uc, rva, object_address)
            uc.mem_write(object_address, bytes([0x30 + index]) * 0x134)
            put16(uc, object_address + 0x34, 0x4444 + index)
            put32(uc, object_address + 0x54, 0x10000010 + index)
        for rva, key in ((0x2a1e8, "state"), (0x2a1e0, "state_1e0"),
                         (0x2a1c4, "state_1c4"), (0x2a1f0, "index"),
                         (0x2a1d8, "index_1d8"), (0x2a1c0, "index_1c0")):
            if key in case:
                put32(uc, BASE + rva, case[key])
        for rva, values in case.get("table_overrides", {}).items():
            start = int(rva, 0) if isinstance(rva, str) else rva
            for idx, value in enumerate(values):
                put16(uc, BASE + start + idx * 2, value)
    elif kind in ("title.title_164b0", "title.title_1c500"):
        obj = DATA + 0x1000
        uc.mem_write(obj, bytes([0x5a]) * 0x200)
        put32(uc, obj + 0x4, case.get("state", case.get("process_state", 0)))
        put32(uc, obj + 0x8, case.get("delay", 0))
        args = [obj]
        # Typed synthetic prefix for either the title-game state or tally
        # screen context. All original dependencies still target TITLE RVAs.
        context = DATA + 0x4000
        set_global32(uc, 0x2bb44, context)
        uc.mem_write(context, bytes([0]) * 0x1000)
        put16(uc, context + 0x5c, case.get("cursor_x", 0))
        put16(uc, context + 0x5e, case.get("buttons", 0))
        for offset, value in case.get("context_bytes", {}).items():
            put8(uc, context + int(offset, 0) if isinstance(offset, str) else context + offset, value)
        for offset, value in case.get("context_words", {}).items():
            put16(uc, context + int(offset, 0) if isinstance(offset, str) else context + offset, value)
        for offset, value in case.get("context_dwords", {}).items():
            put32(uc, context + int(offset, 0) if isinstance(offset, str) else context + offset, value)
        for rva, val in case.get("globals", {}).items():
            set_global32(uc, int(rva, 0) if isinstance(rva, str) else rva, val)
        for rva, val in case.get("private_globals", {}).items():
            set_global32(uc, int(rva, 0) if isinstance(rva, str) else rva, val)
        if kind == "title.title_1c500":
            # title_1c500 dereferences these original BSS pointers in state 2.
            for index, name in enumerate(("g_2b108", "g_2b05c")):
                object_address = DATA + 0x1000 + 0x400 + index * 0x200
                uc.mem_write(object_address, bytes([0x40 + index]) * 0x134)
                put32(uc, BASE + target_rva(name, row), object_address)
            # State 0xffff reads this fixed pointer table. Back the first 12
            # entries with synthetic objects; later entries are out of domain.
            try:
                table_rva = target_rva("g_2b118", row)
                for index in range(12):
                    object_address = DATA + 0x2000 + index * 0x200
                    uc.mem_write(object_address, bytes([0x50 + index]) * 0x134)
                    put32(uc, BASE + table_rva + index * 4, object_address)
            except ValueError:
                pass
    elif kind.startswith("title.title_03") or kind == "title.title_039b0":
        obj, stream = DATA + 0x1000, DATA + 0x4000
        uc.mem_write(obj, bytes([0x33]) * 0x134)
        put16(uc, obj + 0x0c, case.get("x", 37))
        put16(uc, obj + 0x0e, case.get("y", -11))
        put16(uc, obj + 0x10, case.get("depth", 2))
        put8(uc, obj + 0x1e, case.get("clut", 3))
        put16(uc, obj + 0x46, case.get("cell", 0x20))
        put32(uc, obj + 0x54, case.get("flags", 0))
        put16(uc, obj + 0x74, case.get("angle", 0))
        # Rooted pools and stream are synthetic typed prefixes; full backing is
        # compared, and max capacities are explicitly outside this domain.
        set_global32(uc, 0x2cc04, DATA + 0x10000)
        set_global32(uc, 0x2df40, DATA + 0x30000)
        put32(uc, BASE + 0x2df40, DATA + 0x30000)
        count = case.get("count", 1)
        stream_bytes = bytes(case.get("stream", [2, 0xfe, 0x80, 0x3f, 4, 6, 0x10,
                                                  0x20, 2, 0x80, 0x20, 0x30, 2, 0x80]))
        uc.mem_write(stream, stream_bytes + bytes(max(0, 4096-len(stream_bytes))))
        args = [stream, obj, count]
        if row["id"] in ("title.title_03740", "title.title_039b0"):
            args.extend([case.get("sx", 256), case.get("sy", 256)])
    elif kind == "title.decimal_digits":
        # Keep legacy exact finite-domain receipt; this source has no callees.
        args = list(case.get("args", []))
    return args


def service_result(row, case, target, args, ordinal, uc):
    result = int(case.get("default_result", 0))
    if target == 0x09980:
        seq = case.get("input_results", [])
        result = int(seq[ordinal] if ordinal < len(seq) else 0)
    elif target == 0x1d7b0:
        result = int(case.get("rand_result", 0))
    elif target == 0x0c450:
        result = int(case.get("allocation_result", 1))
        if args and result:
            put32(uc, args[0], DATA + 0x50000)
    seeded = case.get("target_results", {}).get(hex(target))
    if seeded is not None:
        result = int(seeded[ordinal] if isinstance(seeded, list) and ordinal < len(seeded)
                     else seeded[-1] if isinstance(seeded, list) and seeded else seeded)
    if row["id"] == "title.title_164b0" and case.get("mutate_context_on") == target:
        set_global32(uc, 0x2bb44, DATA + 0x5000)
    return result


def run_one(image, row, source_obj, case, native=False, compiler="vc5", source_arg_counts=None):
    uc = base_machine(image)
    args = setup_case(uc, row, case)
    if native:
        start = BASE + row["rva"]
        code = image.read_rva(row["rva"], row["size"])
        lower, upper = start, start + row["size"]
        const_segments = []
    else:
        code, _local_refs, const_segments = relocate_object(source_obj, row, image=image)
        uc.mem_write(CODE, code)
        for segment in const_segments:
            uc.mem_write(segment["address"], segment["data"])
        start, lower, upper = CODE, CODE, CODE + len(code)
    argc_by_return = call_cleanup_map(code, start, source_arg_counts)
    regs = {UC_X86_REG_EBX: 0x11220001, UC_X86_REG_ESI: 0x11220002,
            UC_X86_REG_EDI: 0x11220003, UC_X86_REG_EBP: 0x11220004}
    for reg, value in regs.items():
        uc.reg_write(reg, value)
    uc.reg_write(UC_X86_REG_ESP, SP)
    uc.mem_write(SP, pack32(STOP) + b"".join(pack32(value) for value in args))
    uc.reg_write(UC_X86_REG_EFLAGS, 0x202)
    spans = writable_spans(image)
    calls, pending = [], []
    target_counts = {}
    errors = []

    def hook(machine, address, size, _):
        if address == STOP:
            return
        if lower <= address < upper:
            return
        # Any control transfer leaving the selected contribution is an explicit
        # service boundary; never execute another original or source function.
        pending.append(address)
        machine.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    pc = start
    for _ in range(512):
        pending.clear()
        try:
            uc.emu_start(pc, STOP, count=200000)
        except Exception as error:
            raise RuntimeError((row["id"], case, compiler, hex(uc.reg_read(UC_X86_REG_EIP)), str(error))) from error
        eip = uc.reg_read(UC_X86_REG_EIP)
        if eip == STOP:
            break
        if not pending:
            raise RuntimeError((row["id"], case, compiler, "stopped without external target", hex(eip)))
        target = pending[-1]
        stack = uc.reg_read(UC_X86_REG_ESP)
        ret = get32(uc, stack)
        argc = argc_by_return.get(ret)
        if argc is None:
            raise RuntimeError((row["id"], case, compiler, "call-site argument count unavailable", hex(ret), hex(target)))
        call_args = [get32(uc, stack + 4 + 4 * index) for index in range(argc)]
        call_args_canonical = ["<stack-local>" if STACK <= value < STACK + 0x10000
                               else hex(value) for value in call_args]
        target_rva = target - BASE if BASE <= target < BASE + image.pe.OPTIONAL_HEADER.SizeOfImage else None
        if target_rva is None:
            raise RuntimeError((row["id"], case, compiler, "external target not in mapped TITLE image", hex(target)))
        stack_pointees_before = [hex(get32(uc, value)) if STACK <= value < STACK + 0xfffc else None
                                 for value in call_args]
        before = hashlib.sha256(snapshot(uc, spans)).hexdigest()
        stack_before = stack_digest(uc)
        ordinal = target_counts.get(target_rva, 0)
        target_counts[target_rva] = ordinal + 1
        result = service_result(row, case, target_rva, call_args, ordinal, uc)
        after = hashlib.sha256(snapshot(uc, spans)).hexdigest()
        stack_after = stack_digest(uc)
        stack_pointees_after = [hex(get32(uc, value)) if STACK <= value < STACK + 0xfffc else None
                                for value in call_args]
        calls.append(dict(target_rva=hex(target_rva), argc=argc, args=call_args_canonical,
                          args_raw=[hex(value) for value in call_args],
                          stack_esp=hex(stack),
                          stack_pointees_before=stack_pointees_before,
                          stack_pointees_after=stack_pointees_after,
                          stack_memory_before_sha256=stack_before,
                          stack_memory_after_sha256=stack_after,
                          memory_before_sha256=before, memory_after_sha256=after, result=hex(result & 0xffffffff)))
        pc = ret
        uc.reg_write(UC_X86_REG_ESP, stack + 4)
        uc.reg_write(UC_X86_REG_EAX, result & 0xffffffff)
        uc.reg_write(UC_X86_REG_ECX, 0xdeadbeef)
        uc.reg_write(UC_X86_REG_EDX, 0xcafebabe)
        uc.reg_write(UC_X86_REG_EFLAGS, 0x202)
    else:
        raise RuntimeError((row["id"], case, compiler, "external call boundary cap"))
    final = hashlib.sha256(snapshot(uc, spans)).hexdigest()
    return dict(calls=calls, final_memory_sha256=final,
                final_stack_memory_sha256=stack_digest(uc),
                synthetic_constant_sections=[dict(address=hex(s["address"]), size=len(s["data"]),
                                                  section=s["section"], name=s["name"])
                                             for s in const_segments],
                stack_at_return=hex(uc.reg_read(UC_X86_REG_ESP)))


def initial_cases(row_id):
    cases = []
    if row_id in ("title.title_09a40", "title.title_09c90", "title.title_0a020"):
        tables = {
            "title.title_09a40": {2: (0x25528, [4, -1]), 4: (0x25568, [1, -1]),
                                   5: (0x25568, [2, 999, 0x31b, 14, -1]),
                                   7: (0x255d0, [3, 999, 0x321, -1])},
            "title.title_09c90": {2: (0x25600, [1, -1]), 4: (0x25638, [2, 999, 0x321, -1]),
                                   7: (0x25680, [4, -1]), 8: (0x25680, [5, 999, 0x318, 0x18, -1]),
                                   10: (0x256c8, [6, -1]), 11: (0x256c8, [7, 999, 0x31b, 0x11, -1])},
            "title.title_0a020": {2: (0x25710, [2, 999, 0x31b, -1]), 5: (0x25748, [3, -1]),
                                   6: (0x25778, [4, -1]), 8: (0x25790, [5, -1]),
                                   9: (0x25790, [6, 999, 0x31b, 0x18, -1])},
        }
        state_key = {"title.title_09a40": "state", "title.title_09c90": "state_1e0",
                     "title.title_0a020": "state_1c4"}[row_id]
        index_key = {"title.title_09a40": "index", "title.title_09c90": "index_1d8",
                     "title.title_0a020": "index_1c0"}[row_id]
        for state in range(12):
            table = tables[row_id].get(state)
            overrides = {}
            if table:
                rva, values = table
                overrides[hex(rva)] = values
            cases.append(dict(name=f"state_{state}_prefix", **{state_key: state},
                              **{index_key: 0}, table_overrides=overrides))
        cases.append(dict(name="invalid_state", **{state_key: 0x100}, **{index_key: 0}))
    elif row_id.startswith("title.title_03") or row_id == "title.title_039b0":
        for count in (1, 2, 3, 255, 0):
            for flags, angle in ((0, 0), (0x10, 0x100), (3, 0x3ff)):
                records = []
                for index in range(256 if count == 0 else count):
                    header = 0x80 | (index & 0xf) if index + 1 < count or count == 0 and index < 255 else 0
                    records.extend((0x8e if index & 1 else 0x4f,
                                    (index * 37 + 0x80) & 0xff,
                                    (index * 19 + 0x7f) & 0xff,
                                    header))
                stream = [0x81, 0x7f, 0x80] + records
                cases.append(dict(name=f"count_{count}_flags_{flags:x}_angle_{angle:x}", count=count,
                                  flags=flags, angle=angle, stream=stream,
                                  sx=0x180, sy=-0x80))
        if row_id in ("title.title_03740", "title.title_039b0"):
            for sx, sy in ((0, 0), (1, 1), (255, 257), (-256, 512), (0x7fff, -0x7fff)):
                cases.append(dict(name=f"scale_{sx}_{sy}", count=2, flags=0x10, angle=1,
                                  sx=sx, sy=sy, stream=[0x80, 0x81, 0x7f, 0x8f, 0x80, 0x7f, 0x81, 0]))
        for cell, depth, x, y, clut, flags in ((0, 0, -32768, 32767, 0, 0),
                                               (0x10, 1, 32767, -32768, 0xff, 0x11),
                                               (0x100, 0x400, -1, 1, 0xe0, 0x13),
                                               (0x3ff, 4094, 0, 0, 31, 3)):
            cases.append(dict(name=f"object_{cell:x}_{depth}_{x}_{y}_{clut}_{flags:x}", count=2,
                              cell=cell, depth=depth, x=x, y=y, clut=clut, flags=flags,
                              angle=0x201, sx=0x100, sy=0x100,
                              stream=[0x80, 0x81, 0x80, 0x9f, 0x7f, 0x81, 0x80, 0]))
    elif row_id == "title.title_1c500":
        for state in (1, 2, 3, 4, 0xfffe, 0xffff):
            cases.append(dict(name=f"state_{state:04x}", state=state, cursor_x=0x1234, buttons=0,
                              context_bytes={"0x00": 6, "0x0c": 2, "0x0d": 1, "0x0e": 3,
                                             "0x10": 1, "0x11": 0, "0x1c": 0},
                              context_words={"0x14": 5, "0x16": 7, "0x18": 10, "0x1a": 11}))
        for state, substate, buttons in ((1, 0, 0), (1, 3, 0x4000), (1, 4, 0),
                                         (1, 5, 0), (2, 1, 8), (2, 3, 0x4008),
                                         (2, 4, 0x4008)):
            cases.append(dict(name=f"state_{state}_sub_{substate}_buttons_{buttons:x}", state=state,
                              buttons=buttons, globals={"0x2b1d0": substate, "0x2afe4": 0,
                                                       "0x2afe8": 0x80},
                              context_bytes={"0x00": 6, "0x0c": 2, "0x0d": 1, "0x0e": 3,
                                             "0x11": 0, "0x1c": 0}))
        cases.append(dict(name="state_ffff_alloc_failure", state=0xffff, allocation_result=0,
                          context_bytes={"0x00": 6, "0x0c": 2, "0x0d": 1, "0x0e": 3, "0x11": 0}))
        for level in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 0xff):
            cases.append(dict(name=f"state_2_level_{level:02x}", state=2, buttons=0,
                              globals={"0x2b1d0": 1},
                              context_bytes={"0x00": level, "0x0c": 2, "0x0d": 1,
                                             "0x0e": 3, "0x11": 0, "0x1c": 0}))
        for g2afe4, unknown11 in ((0, 0), (0x78, 0), (0x80, 0), (0x88, 0), (0, 0xf)):
            cases.append(dict(name=f"state_1_sub4_fade_{g2afe4:x}_p_{unknown11:x}", state=1,
                              buttons=0, globals={"0x2b1d0": 4, "0x2afe4": g2afe4},
                              context_bytes={"0x00": 6, "0x0c": 2, "0x0d": 1,
                                             "0x0e": 3, "0x11": unknown11}))
    elif row_id == "title.title_164b0":
        source = ROOT / "src/title/r16110.c"
        body = c_function_body(source, "_title_164b0")
        states = sorted({int(value, 0) for value in re.findall(
            r"^    case\s+(0x[0-9a-fA-F]+|[0-9]+)\s*:", body, re.M)})
        for state in states:
            cases.append(dict(name=f"state_{state:04x}", state=state, context_bytes={
                "0x00": 3, "0x0b": 3, "0x0c": 4, "0x0e": 1, "0x11": 0}))
        for state, extra in ((0x27, dict(input_results=[0, 8])),
                             (0x27, dict(input_results=[8])),
                             (0x27, dict(input_results=[0], private_globals={"0x2ace8": 1})),
                             (0x27, dict(input_results=[8], private_globals={"0x2ace8": 1})),
                             (0x25, dict(input_results=[0])),
                             (0x25, dict(input_results=[8])),
                             (0x34, dict(private_globals={"0x2ace0": 0, "0x2ace4": 0})),
                             (0x34, dict(private_globals={"0x2ace0": 0x7f, "0x2ace4": 0})),
                             (0x34, dict(private_globals={"0x2ace0": 0x80, "0x2ace4": 0})),
                             (0x35, dict(private_globals={"0x2ace0": 0x80, "0x2ace4": 0x77})),
                             (0x35, dict(private_globals={"0x2ace0": 0x80, "0x2ace4": 0x78})),
                             (0x36, dict(private_globals={"0x2ace0": 0})),
                             (0x36, dict(private_globals={"0x2ace0": 1})),
                             (0x36, dict(private_globals={"0x2ace0": 7})),
                             (0x36, dict(private_globals={"0x2ace0": 8})),
                             (0xe7, dict(private_globals={"0x2ace8": 1}, target_results={"0x6350": [1]})),
                             (0x29, dict(context_bytes={"0x00": 3, "0x0e": 1})),
                             (0x29, dict(context_bytes={"0x00": 3, "0x0e": 0})),
                             (0x28, dict(context_bytes={"0x00": 3}, globals={"0x2bb30": 0, "0x2bb34": 0,
                                                                            "0x2bb38": 0}))):
            branch_case = dict(name=f"state_{state:04x}_branch_{len(cases)}", state=state,
                               context_bytes={"0x00": 3, "0x0b": 3, "0x0c": 4,
                                              "0x0e": 1, "0x11": 0})
            branch_case.update(extra)
            cases.append(branch_case)
        for level in range(12):
            for unknown_00e in (0, 1):
                cases.append(dict(name=f"state_0029_level_{level}_mode_{unknown_00e}", state=0x29,
                                  context_bytes={"0x00": level, "0x0b": 3, "0x0c": 4,
                                                 "0x0e": unknown_00e, "0x11": 0}))
        for bb30, bb34, level, bb38 in ((1, 0, 3, 0), (0, 1, 3, 7),
                                        (0, 0, 0, 0), (0, 0, 1, 0), (0, 0, 11, 0)):
            cases.append(dict(name=f"state_0028_{bb30}_{bb34}_{level}_{bb38}", state=0x28,
                              context_bytes={"0x00": level, "0x0b": 3, "0x0c": 4,
                                             "0x0e": 1, "0x11": 0},
                              globals={"0x2bb30": bb30, "0x2bb34": bb34, "0x2bb38": bb38}))
        cases.append(dict(name="state_00dc_input_branch", state=0xdc,
                          context_bytes={"0x00": 3, "0x06": 1, "0x0b": 3, "0x0c": 4,
                                         "0x0e": 1}, input_results=[0]))
        for rand_value in (0, 1, 6, 7, 0x7fffffff):
            cases.append(dict(name=f"state_00dc_rand_{rand_value:x}", state=0xdc,
                              context_bytes={"0x00": 3, "0x06": 0, "0x07": 7,
                                             "0x0b": 3, "0x0c": 4, "0x0e": 1},
                              rand_result=rand_value))
        for state in (0xa0, 0xa1, 0xa2, 0xa3, 0xa5, 0xa6, 0xa7, 0xa8, 0xa9, 0xaa):
            for level in (0, 1, 5, 11):
                cases.append(dict(name=f"state_{state:04x}_path_{level}", state=state,
                                  context_bytes={"0x00": level, "0x0b": 3, "0x0c": 4,
                                                 "0x0e": 1, "0x11": 0}))
    return cases


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    selected = argv or ["title.title_09a40"]
    if selected == ["--all"]:
        selected = list(TARGETS)
    image = PE(ORIGINAL)
    if sha(ORIGINAL) != ORIGINAL_SHA256 or image.image_base != BASE:
        raise ValueError("TITLE oracle identity or image base changed")
    state = json.loads((ROOT / "recovery.json").read_text(encoding="utf-8"))
    rows = {item["id"]: dict(item, rva=int(item["rva"], 0)) for item in state["functions"]}
    objects = source_objects()
    pins = {}
    modern_tool = differential.modern_toolchain(pins)
    output = LANE / "modern"
    output.mkdir(parents=True, exist_ok=True)
    results, builds = [], {}
    for row_id in selected:
        source, symbol, rva, size = TARGETS[row_id]
        row = rows[row_id]
        if (row["source"], row["symbol"], row["rva"], row["size"]) != (source, symbol, rva, size):
            raise ValueError("recovery function extent differs from focused target table: " + row_id)
        if source not in objects or objects[source]["source_sha256"] != sha(ROOT / source):
            raise ValueError("no current VC5 object matching source hash: " + source)
        vc5 = COFF(objects[source]["path"])
        if source not in builds:
            modern, build = modern_compile(source, output, pins)
            builds[source] = dict(coff=modern, build=build)
            print("modern compile", source, build["exit_code"], flush=True)
        modern = builds[source]["coff"]
        cases = initial_cases(row_id)
        body = c_function_body(ROOT / source, symbol)
        source_calls = expression_calls(body)
        source_arg_counts = {}
        for name, counts in source_calls.items():
            try:
                target = target_rva(name, row)
            except ValueError:
                continue
            source_arg_counts.setdefault(target, set()).update(counts)
        for case in cases:
            native = run_one(image, row, None, case, native=True, compiler="native",
                             source_arg_counts=source_arg_counts)
            result = dict(id=row_id, case=case, source_calls={k: sorted(v) for k, v in source_calls.items()},
                          native=native, compilers={})
            for mode, obj in (("vc5", vc5), ("modern_msvc", modern)):
                compiled = run_one(image, row, obj, case, native=False, compiler=mode,
                                   source_arg_counts=source_arg_counts)
                result["compilers"][mode] = dict(equal=(observable_call_transcript(native["calls"]) ==
                                                        observable_call_transcript(compiled["calls"]) and
                                                        native["final_memory_sha256"] == compiled["final_memory_sha256"]),
                                                  source=compiled)
            results.append(result)
            print(row_id, case["name"], {k: v["equal"] for k, v in result["compilers"].items()}, flush=True)
        document = dict(
            scope=__doc__, original_sha256=sha(ORIGINAL), base=hex(BASE), data_domain={
                "writable_module_spans": [dict(rva=hex(start-BASE), size=size, section=name)
                                          for start, size, name in writable_spans(image)],
                "synthetic_data_base": hex(DATA), "synthetic_data_bytes_mapped": DATA_SIZE,
                "synthetic_writable_bytes_hashed": 0x60000,
                "synthetic_constant_reserve": {"base": hex(DATA + 0x60000), "bytes": 0x20000,
                                                "included_in_writable_digest": False},
                "stack_capture": "All 64 KiB of writable stack are hashed at each call entry/return and function return. Raw stack hashes and addresses are diagnostic only because compiler frame layout differs; pointer arguments to stack locals are canonicalized and their pointed-to dword values are compared.",
                "external_calls": "Every control transfer outside the selected function is intercepted. Records include original target RVA, source-derived argument count or caller-cleanup inference, raw and canonical arguments, stack pointee values, full writable-module and synthetic-domain digests at call entry/return, and the seeded result."},
            function_id=row_id, fixture_script=str(Path(__file__).resolve()),
            fixture_script_sha256=sha(__file__), modern_toolchain=modern_tool,
            function_return_contract="void entrypoint; EAX at return is undefined and intentionally not compared",
            source_sha256={s: sha(ROOT/s) for s in builds},
            vc5_objects={s: dict(path=str(objects[s]["path"]), sha256=objects[s]["sha256"],
                                source_sha256=objects[s]["source_sha256"],
                                compiler_event=objects[s]["event"]) for s in builds},
            modern_builds={s: b["build"] for s,b in builds.items()},
            cases=[result for result in results if result["id"] == row_id])
        dump(LANE / "title_fixture_probe.json", dict(document, cases=results))
        dump(LANE / "fixture_receipts" / (row_id.replace(".", "_") + ".json"), document)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
