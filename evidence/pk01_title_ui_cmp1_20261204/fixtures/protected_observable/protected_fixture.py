"""Dual-compiler observable-effect fixtures for pk01 protected TITLE/ENG3 rows.

Original DLL instructions execute only inside Unicorn. Source contributions are
relocated COFF members. Every transfer outside the selected contribution is a
recorded boundary and returns the case's seeded result. Writable module memory,
the declared synthetic arena, call arguments and boundary memory are compared.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import subprocess
import sys
from collections import defaultdict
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

import title_fixture as tf
import differential
from coff import COFF
from pe import PE
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import *

PACKETS = ROOT.parent.parent / "wave_v/packets.json"
RECOVERY = ROOT / "recovery.json"
BEFORE = LANE / "protected_before.json"
VC5_OBJECTS = LANE / "vc5_before_artifacts/objects"
MODERN_OUT = LANE / "modern_protected"
RESULTS = LANE / "protected_fixtures"
MODULE_PATHS = {
    "TITLE.DLL": ROOT / "assets/pc/HERCULES/TITLE.DLL",
    "ENG3.DLL": ROOT / "assets/pc/HERCULES/ENG3.DLL",
}
CALLBACK_BASE = tf.CODE + 0xE000
EXTERNAL_HOOK_RVAS = {"memset": 0x3f000, "memcpy": 0x3f004, "memmove": 0x3f008}
ARG_BASE = tf.DATA + 0x20000
GLOBAL_OBJECT_BASE = tf.DATA + 0x30000
ALLOC_BUFFER = tf.DATA + 0x40000
ALLOC_OBJECT = tf.DATA + 0x50000
CONTEXT = tf.DATA + 0x10000


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def parse_int(value):
    if isinstance(value, int):
        return value
    return int(str(value), 0)


def module_name(target: str) -> str:
    return Path(target).name.upper()


def packet_ids():
    packet_doc = json.loads(PACKETS.read_text(encoding="utf-8"))
    rows = {}
    for packet in packet_doc["packets"]:
        if packet["id"] not in {"cmp1-01", "cmp1-02", "cmp1-03"}:
            continue
        for item in packet["functions"]:
            if item.get("work_kind") != "protected instruction-equal proof / reference / domain closure":
                continue
            rows[item["id"]] = (packet, item)
    return rows


def load_rows():
    before_doc = json.loads(BEFORE.read_text(encoding="utf-8"))
    recovery_doc = json.loads(RECOVERY.read_text(encoding="utf-8"))
    recovery = {row["id"]: row for row in recovery_doc["functions"]}
    packet_info = packet_ids()
    result = []
    for diagnostic in before_doc["rows"]:
        rid = diagnostic["id"]
        if rid not in packet_info:
            continue
        rec = recovery[rid]
        packet, _ = packet_info[rid]
        row = dict(diagnostic)
        row.update(
            rva=parse_int(rec["rva"]), size=int(rec["size"]), target=rec["target"],
            target_sha256=rec["target_sha256"], link_symbols=rec.get("link_symbols", {}),
            module=module_name(rec["target"]), flags=rec.get("flags", ["/O2"]),
            packet=packet["id"],
        )
        row["function_symbol"] = rec["symbol"]
        row["tu_artifact_key"] = diagnostic["tu_artifact_key"]
        result.append(row)
    if len(result) != len(packet_ids()):
        raise ValueError(f"protected row mismatch: diagnostics {len(result)}, packet rows {len(packet_ids())}")
    return result


def symbol_key(name):
    text = str(name)
    if text.startswith("__imp_"):
        text = text[6:]
    return re.sub(r"\$S\d+$", "", text)


def build_module_symbol_maps(recovery):
    maps = defaultdict(dict)
    for row in recovery["functions"]:
        target = row.get("target")
        if not target or "rva" not in row or not row.get("symbol"):
            continue
        key = symbol_key(row["symbol"])
        maps[module_name(target)][key] = parse_int(row["rva"])
    return maps


def symbol_rva(name, row, images, module_symbol_maps):
    module = row["module"]
    image = images[module]
    link_symbols = row.get("link_symbols", {})
    keys = [name]
    if not name.startswith("_"):
        keys.append("_" + name)
    keys.append(symbol_key(name))
    # Packet/recovery reference maps have module-specific addresses and take
    # priority over the symbol spelling, especially for ENG3 cross-module twins.
    for candidate in keys:
        if candidate in link_symbols:
            address = parse_int(link_symbols[candidate])
            return address - image.image_base if address >= image.image_base else address
    normalized_keys = {symbol_key(candidate) for candidate in keys}
    for candidate, value in link_symbols.items():
        if symbol_key(candidate) in normalized_keys:
            address = parse_int(value)
            return address - image.image_base if address >= image.image_base else address
    for candidate in keys:
        candidate = symbol_key(candidate)
        if candidate in module_symbol_maps.get(module, {}):
            return module_symbol_maps[module][candidate]
    value = symbol_key(name).lstrip("_")
    if module == "TITLE.DLL":
        if value in EXTERNAL_HOOK_RVAS:
            return EXTERNAL_HOOK_RVAS[value]
        match = re.search(r"(?:^|_)g_([0-9a-fA-F]{4,6})(?:$|_)", value)
        if match:
            return int(match.group(1), 16)
        match = re.search(r"(?:^|_)title_([0-9a-fA-F]{4,6})(?:$|_)", value)
        if match:
            return int(match.group(1), 16)
        if value in tf.EXPLICIT_SYMBOL_RVAS:
            return tf.EXPLICIT_SYMBOL_RVAS[value]
    raise ValueError(f"no original-backed {module} RVA for symbol {name!r} in {row['id']}")


def target_label(target_rva, module, recovery, callback_labels=None):
    if callback_labels and target_rva in callback_labels:
        return callback_labels[target_rva]
    candidates = []
    for row in recovery["functions"]:
        if module_name(row.get("target", "")) != module:
            continue
        try:
            if parse_int(row["rva"]) == target_rva:
                candidates.append(row.get("symbol", row.get("id", hex(target_rva))))
        except (KeyError, TypeError, ValueError):
            continue
    candidates = sorted(set(candidates))
    return candidates[0] if candidates else f"{module.lower()}+{target_rva:#x}"


def compile_modern(source: str, flags: list[str], output: Path, pins: dict):
    output.mkdir(parents=True, exist_ok=True)
    source_path = ROOT / source
    mode_key = "_eng3" if "/DHERCULES_ENGINE3" in flags else ""
    stem = Path(source).stem + mode_key
    obj_path = output / (stem + ".modern.obj")
    deps_path = output / (stem + ".modern.deps.json")
    vc = differential.MODERN_CL.parents[3]
    command = [str(differential.MODERN_CL), "/nologo", "/c", "/O2", "/Gy", "/GS-", "/Ob0"]
    command.extend(flags)
    command.append("/TP" if source_path.suffix.lower() == ".cpp" else "/TC")
    command.extend(["/sourceDependencies", str(deps_path)])
    for directory in [vc / "include", vc / "atlmfc/include", differential.MODERN_SDK / "um",
                      differential.MODERN_SDK / "shared", differential.MODERN_SDK / "ucrt",
                      source_path.parent]:
        command.append("/I" + str(directory))
    command.extend(["/Fo" + str(obj_path), str(source_path)])
    env = os.environ.copy()
    for key in ("CL", "_CL_", "INCLUDE", "LIB"):
        env.pop(key, None)
    result = subprocess.run(command, cwd=output, env=env, capture_output=True, timeout=90)
    log = (result.stdout + result.stderr).decode(errors="replace")
    if result.returncode or not obj_path.is_file():
        raise RuntimeError(f"modern compile failed for {source} {flags}: {log}")
    dep_doc = json.loads(deps_path.read_text(encoding="utf-8-sig"))["Data"]
    for include in dep_doc["Includes"]:
        p = Path(include).resolve()
        pins[str(p)] = tf.sha(p)
    pins[str(source_path)] = tf.sha(source_path)
    return COFF(obj_path), dict(command=command, object=str(obj_path), object_sha256=tf.sha(obj_path),
                              source_sha256=tf.sha(source_path), includes=dep_doc["Includes"],
                              exit_code=result.returncode, log=log)


def source_text_with_local_includes(source):
    pending = [ROOT / source]
    seen = set()
    chunks = []
    while pending:
        path = pending.pop()
        path = path.resolve()
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        text = path.read_text(encoding="latin1")
        chunks.append(text)
        for inc in re.findall(r'^\s*#\s*include\s*"([^"]+)"', text, flags=re.M):
            choices = [path.parent / inc, ROOT / "src/title" / inc, ROOT / "src/shared" / inc]
            found = next((candidate for candidate in choices if candidate.is_file()), None)
            if found is not None:
                pending.append(found)
    joined = "\n".join(chunks)
    return re.sub(r"/\*.*?\*/|//[^\n]*", " ", joined, flags=re.S)


def source_declarations(source):
    text = source_text_with_local_includes(source)
    declarations = {}
    pattern = re.compile(
        r"^\s*(?P<storage>(?:(?:static|extern|const|volatile|register)\s+)*)"
        r"(?P<type>(?:(?:unsigned|signed)\s+)?(?:struct\s+)?[A-Za-z_]\w*)\s*"
        r"(?P<pointers>\*+)?\s*(?P<name>[A-Za-z_]\w*)"
        r"(?P<array>(?:\s*\[[^\]]*\])*)\s*(?P<tail>=.*)?;\s*$", re.M)
    for match in pattern.finditer(text):
        name = match.group("name")
        dims = re.findall(r"\[\s*(\d*)\s*\]", match.group("array") or "")
        count = int(dims[0]) if dims and dims[0].isdigit() else (1 if dims else 0)
        declarations[name] = dict(type=match.group("type").strip(), pointers=match.group("pointers") or "",
                                  array_count=count, initialized=bool(match.group("tail")),
                                  storage=(match.group("storage") or "").strip())
    pointer_to_array = re.compile(
        r"^\s*(?P<storage>(?:(?:static|extern|const|volatile|register)\s+)*)"
        r"(?P<type>(?:(?:unsigned|signed)\s+)?(?:struct\s+)?[A-Za-z_]\w*)\s*"
        r"\(\s*\*(?P<name>[A-Za-z_]\w*)\s*\)\s*(?P<array>(?:\s*\[[^\]]*\])+)",
        re.M)
    for match in pointer_to_array.finditer(text):
        declarations[match.group("name")] = dict(
            type=match.group("type").strip(), pointers="*", array_count=0,
            initialized=False, storage=(match.group("storage") or "").strip(),
            pointer_prefix_bytes=0x1000)
    return declarations


def function_signature(source, symbol):
    clean = re.sub(r"/\*.*?\*/|//[^\n]*", " ", (ROOT / source).read_text(encoding="latin1"), flags=re.S)
    name = symbol.lstrip("_")
    match = re.search(r"\b" + re.escape(name) + r"\s*\(([^;{}]*?)\)\s*\{", clean, flags=re.S)
    if not match:
        raise ValueError(f"cannot locate signature for {source}:{symbol}")
    raw_params = match.group(1).strip()
    if not raw_params or raw_params == "void":
        params = []
    else:
        params = []
        for raw in raw_params.split(","):
            raw = raw.strip()
            p = re.search(r"([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*$", raw)
            if not p:
                raise ValueError(f"cannot parse parameter {raw!r} for {symbol}")
            params.append(dict(name=p.group(1), type=raw[:p.start()].strip(), raw=raw))
    body = tf.c_function_body(ROOT / source, symbol)
    value_return = bool(re.search(r"\breturn\s+(?!;)", body))
    return params, body, "value" if value_return else "void"


def global_rva_for_name(name, row, image, module_symbol_maps):
    target = "_" + name.lstrip("_")
    candidates = [target]
    for key in row.get("link_symbols", {}):
        if symbol_key(key) == target:
            candidates.append(key)
    for candidate in candidates:
        try:
            return symbol_rva(candidate, row, {row["module"]: image}, module_symbol_maps)
        except ValueError:
            pass
    return None


def callback_layout():
    text = (ROOT / "src/title/title_engine.h").read_text(encoding="latin1")
    return {int(offset, 16): f"engine_interface.slot_{offset.lower()}"
            for offset in re.findall(r"\*slot_([0-9a-fA-F]{3})\s*\)", text)}


CALLBACK_OFFSETS = callback_layout()
CALLBACK_ADDR_TO_LABEL = {CALLBACK_BASE + offset: label for offset, label in CALLBACK_OFFSETS.items()}


def split_switches(body):
    found = []
    for match in re.finditer(r"\bswitch\s*\((.*?)\)\s*\{", body, flags=re.S):
        open_at = match.end() - 1
        depth, end = 1, open_at + 1
        while end < len(body) and depth:
            if body[end] == "{":
                depth += 1
            elif body[end] == "}":
                depth -= 1
            end += 1
        switch_body = body[open_at + 1:end - 1]
        labels = []
        for value in re.findall(r"\bcase\s+([^\s:]+)\s*:", switch_body):
            try:
                labels.append(int(value, 0))
            except ValueError:
                continue
        found.append((match.group(1).strip(), list(dict.fromkeys(labels))))
    return found


def scalar_seed(param, case_index):
    name = param["name"].lower()
    if name in {"n", "m", "len", "length", "count", "size", "num", "bytes"} or \
            any(token in name for token in ("count", "length", "size", "num")):
        domain = [0, 1, 2, 3]
    elif any(token in name for token in ("index", "idx", "which", "slot", "state", "command", "flag", "mode")):
        domain = [0, 1, 2, 3, 0xffffffff]
    elif name in ("x", "y", "sx", "sy", "angle", "shade", "depth"):
        domain = [0, 1, 0xffffffff, 3]
    else:
        domain = [0, 1, 0xffffffff, 3]
    return domain[case_index % len(domain)]


def make_cases(row, params, body, image, declarations, module_symbol_maps):
    switches = split_switches(body)
    cases = []
    base_count = max(4, min(6, len(params) + 1))
    for index in range(base_count):
        cases.append(dict(name=f"scalar_seed_{index}", seed_index=index, global_overrides={},
                          memory_writes=[], hook_results={}, default_result=0,
                          allocation_result=1, pointer_pattern=index % 4))
    if row["id"] in {"title.06840", "title.06a50"}:
        for index, case in enumerate(cases):
            case.setdefault("parameter_overrides", {})["a3"] = (0, 1, 0x100, 0x200)[index % 4]
    if row["id"] == "title.03da0":
        # The format decoder reads a counted block at q + 4*n and terminates
        # each block with byte 2. Seed that marker at every bounded start.
        for case in cases:
            case["pointer_markers"] = {"q": {"stride": 4, "value": 2}}
            case["global_overrides"]["g_2d32c"] = tf.DATA + 0x18000
    if row["id"] == "eng3.shared_084e0":
        # The original parser ends its byte stream at 0xff; bound the synthetic
        # prefix with that source-format sentinel after at most fifteen bytes.
        for case in cases:
            case["pointer_markers"] = {"s": {"stride": 0x1000, "start": 15, "value": 0xff}}
    # Exercise labels from each directly addressable state selector. Keep
    # domains finite; full Cartesian combinations are outside this fixture.
    for switch_index, (expr, labels) in enumerate(switches):
        chosen = labels[:12]
        if len(labels) > 12 and 0xffffffff in labels and 0xffffffff not in chosen:
            chosen[-1] = 0xffffffff
        for ordinal, label in enumerate(chosen):
            case = dict(name=f"switch_{switch_index}_{label & 0xffffffff:08x}",
                        seed_index=ordinal, global_overrides={}, memory_writes=[],
                        hook_results={}, default_result=0, allocation_result=1,
                        pointer_pattern=ordinal % 4, switch_value=label)
            param_match = re.fullmatch(r"([A-Za-z_]\w*)", expr)
            if param_match and any(p["name"] == param_match.group(1) for p in params):
                case.setdefault("parameter_overrides", {})[param_match.group(1)] = label & 0xffffffff
            else:
                field = re.fullmatch(r"([A-Za-z_]\w*)(?:\[(\d+)\])?(?:->|\.)(?:\w+_)?([0-9a-fA-F]{2,3})", expr)
                scalar = re.fullmatch(r"([A-Za-z_]\w*)", expr)
                if field:
                    global_name, element, offset = field.group(1), int(field.group(2) or 0), int(field.group(3), 16)
                    rva = global_rva_for_name(global_name, row, image, module_symbol_maps)
                    if rva is not None:
                        decl = declarations.get(global_name, {})
                        element_count = decl.get("array_count", 1)
                        stride = 0x10 if element_count > 1 else 0
                        targets = range(min(element_count, 4)) if element_count > 1 else [element]
                        for item in targets:
                            case["memory_writes"].append([rva + item * stride + offset, 2, label & 0xffff])
                elif scalar:
                    rva = global_rva_for_name(expr, row, image, module_symbol_maps)
                    if rva is not None:
                        case["global_overrides"][expr] = label & 0xffffffff
                    else:
                        call = re.fullmatch(r"([A-Za-z_]\w*)\s*\(.*\)", expr)
                        if call:
                            symbol = "_" + call.group(1)
                            try:
                                target = symbol_rva(symbol, row,
                                                    {row["module"]: image}, module_symbol_maps)
                                case["hook_results"][f"{target:#x}"] = label & 0xffffffff
                            except ValueError:
                                pass
                else:
                    call = re.match(r"([A-Za-z_]\w*)\s*\(", expr)
                    if call:
                        try:
                            target = symbol_rva("_" + call.group(1), row,
                                                {row["module"]: image}, module_symbol_maps)
                            case["hook_results"][f"{target:#x}"] = label & 0xffffffff
                        except ValueError:
                            pass
            cases.append(case)
    # If a state handler allocates into a pointer-to-pointer, keep an explicit
    # failure-path case. The pointer remains inside the synthetic arena on success.
    if "title_0c450" in body and not any(c.get("allocation_result") == 0 for c in cases):
        case = dict(cases[0])
        case["name"] = "allocation_failure"
        case["allocation_result"] = 0
        cases.append(case)
    # This deterministic limit avoids combinatorial state products.
    return cases


def pointer_bytes(pattern, size):
    if pattern == 0:
        return bytes(size)
    if pattern == 1:
        return bytes([0x41, 0, 1, 0]) * (size // 4) + bytes(size % 4)
    if pattern == 2:
        return bytes((i * 13 + 7) & 0xff for i in range(size))
    return bytes([0xff]) * size


def setup_case(uc, row, case, params, declarations, image, module_symbol_maps):
    # Interface and host context are typed synthetic prefixes. The interface
    # callback addresses are trap hooks and never execute native host code.
    interface_rva = global_rva_for_name("g_engine_interface", row, image, module_symbol_maps)
    callback_map = {}
    if interface_rva is not None:
        write32(uc, tf.BASE + interface_rva + 0x000, 0x5ac00cac)
        write32(uc, tf.BASE + interface_rva + 0x004, CONTEXT)
        write32(uc, tf.BASE + interface_rva + 0x008, ALLOC_BUFFER)
        write32(uc, tf.BASE + interface_rva + 0x00c, 0x20000)
        write32(uc, tf.BASE + interface_rva + 0x010, tf.DATA + 0x18000)
        write32(uc, tf.BASE + interface_rva + 0x014, tf.DATA + 0x19000)
        for offset, label in CALLBACK_OFFSETS.items():
            address = CALLBACK_BASE + offset
            write32(uc, tf.BASE + interface_rva + offset, address)
            uc.mem_write(address, b"\xc3")
            callback_map[address] = label
        cursor = parse_int(case.get("context_cursor", 0)) & 0xffff
        buttons = parse_int(case.get("context_buttons", 0)) & 0xffff
        uc.mem_write(CONTEXT, bytes(0x8000))
        write16(uc, CONTEXT + 0x5c, cursor)
        write16(uc, CONTEXT + 0x5e, buttons)
        for offset, value, width in case.get("context_writes", []):
            write_width(uc, CONTEXT + int(offset), int(width), int(value))
    # Source-unit BSS pointer globals point at bounded synthetic structures;
    # initialized reference tables remain the original PE bytes.
    declarations = declarations or {}
    symbol_values = row.get("link_symbols", {})
    pointer_cursor = 0
    for symbol in symbol_values:
        ident = symbol_key(symbol).lstrip("_")
        decl = declarations.get(ident)
        if ident == "g_engine_interface" or not decl or decl["initialized"] or not decl["pointers"]:
            continue
        try:
            rva = symbol_rva(symbol, row, {row["module"]: image}, module_symbol_maps)
        except ValueError:
            continue
        count = max(1, min(int(decl.get("array_count", 0) or 1), 64))
        prefix_bytes = max(0x200, int(decl.get("pointer_prefix_bytes", 0x200)))
        stride = (prefix_bytes + 0x1ff) & ~0x1ff
        for index in range(count):
            address = GLOBAL_OBJECT_BASE + pointer_cursor
            pointer_cursor += stride
            write32(uc, tf.BASE + rva + index * 4, address)
            uc.mem_write(address, bytes(prefix_bytes))
    for label, rva in EXTERNAL_HOOK_RVAS.items():
        address = tf.BASE + rva
        uc.mem_write(address, b"\xc3")
        callback_map[address] = f"external:{label}"
    # Seed direct caller pointers and their bounded backing. The typed prefix
    # follows source parameter types; unknown pointed data is limited to 4 KiB.
    args = []
    arg_meta = []
    param_overrides = case.get("parameter_overrides", {})
    for index, param in enumerate(params):
        type_text = param["type"].lower()
        if "*" in param["type"]:
            address = ARG_BASE + index * 0x1000
            args.append(address)
            arg_meta.append(dict(index=index, name=param["name"], type=param["type"], address=address))
            uc.mem_write(address, bytes(0x1000))
            if "**" in param["type"]:
                write32(uc, address, 0)
            elif "titleproc" in type_text:
                write32(uc, address + 4, param_overrides.get("state", case.get("switch_value", 0)))
                write32(uc, address + 8, 1)
            elif "titleobject" in type_text or "titleobj" in type_text:
                write32(uc, address + 0x54, 0)
                write16(uc, address + 0x34, case.get("switch_value", 0))
                # Empty object-linked lists are represented with the original
                # sentinel values, keeping this finite domain inside the
                # synthetic object prefix.
                for offset in (0x44, 0x46, 0x48):
                    write16(uc, address + offset, 0xffff)
            elif "char" in type_text or "byte" in type_text:
                uc.mem_write(address, pointer_bytes(case.get("pointer_pattern", 0), 0x1000))
            elif "int" in type_text or "long" in type_text or "short" in type_text:
                write_width(uc, address, 4 if "long" in type_text or "int" in type_text else 2,
                            case.get("switch_value", 0))
            marker = case.get("pointer_markers", {}).get(param["name"])
            if marker:
                for offset in range(int(marker.get("start", 0)), 0x1000, int(marker["stride"])):
                    uc.mem_write(address + offset, bytes([int(marker["value"]) & 0xff]))
        else:
            value = param_overrides.get(param["name"])
            if value is None:
                value = scalar_seed(param, int(case.get("seed_index", 0)))
            args.append(int(value) & 0xffffffff)
            arg_meta.append(dict(index=index, name=param["name"], type=param["type"], value=int(value) & 0xffffffff))
    for name, value in case.get("global_overrides", {}).items():
        rva = global_rva_for_name(name, row, image, module_symbol_maps)
        if rva is not None:
            write32(uc, tf.BASE + rva, int(value))
    for rva, width, value in case.get("memory_writes", []):
        write_width(uc, tf.BASE + int(rva), int(width), int(value))
    # Synthetic arena table prefixes for common TITLE consumers.
    return args, arg_meta, callback_map


def write16(uc, address, value):
    uc.mem_write(address, struct.pack("<H", value & 0xffff))


def write32(uc, address, value):
    uc.mem_write(address, struct.pack("<I", value & 0xffffffff))


def write_width(uc, address, width, value):
    if width == 1:
        uc.mem_write(address, bytes([value & 0xff]))
    elif width == 2:
        write16(uc, address, value)
    else:
        write32(uc, address, value)


def call_arg_counts(source, row, body, image, module_symbol_maps):
    counts = defaultdict(set)
    for name, arities in tf.expression_calls(body).items():
        try:
            rva = symbol_rva("_" + name, row, {row["module"]: image}, module_symbol_maps)
        except ValueError:
            continue
        counts[rva].update(arities)
    # Indirect callback expressions in the selected function body supply the
    # argument count when the native target can only be resolved at runtime.
    indirect_pattern = re.compile(
        r"\b[A-Za-z_]\w*(?:(?:->|\.)[A-Za-z_]\w*|\s*\[[^\]]+\])+\s*\(([^()]*)\)")
    indirect = set()
    for match in indirect_pattern.finditer(body):
        arities = tf.expression_calls("probe(" + match.group(1) + ")").get("probe", set())
        indirect.update(arities)
    if indirect:
        counts[None].update(indirect)
    return dict(counts)


def canonical_value(uc, value, image, const_segments=()):
    if tf.STACK <= value < tf.STACK + 0x10000:
        return "<stack-local>"
    if tf.DATA <= value < tf.DATA + 0x60000:
        return f"data+{value - tf.DATA:#x}"
    if tf.BASE <= value < tf.BASE + image.pe.OPTIONAL_HEADER.SizeOfImage:
        rva = value - tf.BASE
        for section in image.pe.sections:
            start = section.VirtualAddress
            if start <= rva < start + max(section.Misc_VirtualSize, section.SizeOfRawData):
                if not section.Characteristics & 0x80000000:
                    raw = bytes(uc.mem_read(value, min(128, start + max(section.Misc_VirtualSize,
                                                                        section.SizeOfRawData) - rva)))
                    nul = raw.find(b"\0")
                    if nul >= 0:
                        raw = raw[:nul + 1]
                    return "constant:" + sha_bytes(raw)
                return f"module+{rva:#x}"
        return f"module+{rva:#x}"
    if tf.CODE <= value < tf.CODE + 0x10000:
        return f"code+{value - tf.CODE:#x}"
    return hex(value & 0xffffffff)


def pointee_digest(uc, address, limit):
    try:
        return sha_bytes(bytes(uc.mem_read(address, limit)))
    except Exception:
        return None


def tail_call_arg_counts(code, base, lower, upper):
    md = tf.capstone.Cs(tf.capstone.CS_ARCH_X86, tf.capstone.CS_MODE_32)
    md.detail = True
    insns = list(md.disasm(code, base))
    counts = defaultdict(set)
    for index, insn in enumerate(insns):
        if insn.mnemonic != "jmp" or not insn.operands or \
                insn.operands[0].type != tf.capstone.x86_const.X86_OP_IMM:
            continue
        target = insn.operands[0].imm & 0xffffffff
        if lower <= target < upper or not tf.BASE <= target < tf.BASE + 0x40000:
            continue
        segment = []
        for previous in reversed(insns[:index]):
            if previous.mnemonic in ("call", "jmp", "ret", "retf"):
                break
            segment.append(previous)
        argc = 0
        for previous in segment:
            if previous.mnemonic == "push":
                argc += 1
            elif previous.mnemonic in ("mov", "movzx", "movsx") and len(previous.operands) == 2 and \
                    previous.operands[0].type == tf.capstone.x86_const.X86_OP_MEM and \
                    previous.operands[0].mem.base and \
                    previous.reg_name(previous.operands[0].mem.base) == "esp":
                offset = previous.operands[0].mem.disp
                if offset >= 4 and offset % 4 == 0:
                    argc = max(argc, offset // 4)
        counts[target].add(argc)
    return dict(counts)


def callee_parameter_types(row, target_rva, image):
    if target_rva is None:
        return []
    for symbol, address in row.get("link_symbols", {}).items():
        value = parse_int(address)
        rva = value - image.image_base if value >= image.image_base else value
        if rva != target_rva:
            continue
        try:
            params, _body, _contract = function_signature(row["source"], symbol_key(symbol))
            return [param["type"] for param in params]
        except ValueError:
            continue
    return []


def service_result(uc, target_rva, target_label_text, args, ordinal, case, module):
    result = int(case.get("default_result", 0))
    override = case.get("hook_results", {}).get(f"{target_rva:#x}")
    if override is not None:
        result = int(override)
    elif "title_17ad0" in target_label_text or "malloc" in target_label_text or "calloc" in target_label_text:
        result = ALLOC_OBJECT
    elif "title_0c450" in target_label_text:
        result = ALLOC_BUFFER if int(case.get("allocation_result", 1)) else 0
        if args and result:
            write32(uc, args[0], ALLOC_BUFFER)
    elif "title_0c4a0" in target_label_text:
        arg = args[0] if args else 0
        result = {0x140: 640, 0x100: 256, 0x10: 16}.get(arg, arg)
    elif "rand" in target_label_text.lower():
        result = int(case.get("rand_result", 0))
    elif target_label_text == "external:memcpy" or target_label_text == "external:memmove":
        if len(args) >= 3:
            count = max(0, min(int(args[2]), 0x1000))
            if count:
                uc.mem_write(args[0], bytes(uc.mem_read(args[1], count)))
    elif target_label_text == "external:memset":
        if len(args) >= 3:
            count = max(0, min(int(args[2]), 0x1000))
            if count:
                uc.mem_write(args[0], bytes([int(args[1]) & 0xff]) * count)
    elif "_open" in target_label_text:
        result = 3
    elif "_read" in target_label_text:
        result = int(case.get("read_result", 0))
    elif "_write" in target_label_text:
        result = int(case.get("write_result", 1))
    elif target_label_text.startswith("engine_interface.slot_"):
        result = int(case.get("slot_results", {}).get(target_label_text, 0))
    return result & 0xffffffff


def run_one(image, row, source_obj, case, native, compiler, params, body,
            source_arg_counts, module_symbol_maps, module_recovery):
    uc = tf.base_machine(image)
    args, arg_meta, callback_map = setup_case(uc, row, case, params,
                                               source_declarations(row["source"]),
                                               image, module_symbol_maps)
    if native:
        start = tf.BASE + row["rva"]
        code = image.read_rva(row["rva"], row["size"])
        lower, upper = start, start + row["size"]
        const_segments = []
    else:
        code, _local_refs, const_segments = tf.relocate_object(source_obj, row, image=image)
        uc.mem_write(tf.CODE, code)
        for segment in const_segments:
            uc.mem_write(segment["address"], segment["data"])
        start, lower, upper = tf.CODE, tf.CODE, tf.CODE + len(code)
    for offset in CALLBACK_OFFSETS:
        address = CALLBACK_BASE + offset
        if not callback_map or address not in callback_map:
            uc.mem_write(address, b"\xc3")
    argc_by_return = tf.call_cleanup_map(code, start, source_arg_counts)
    tail_counts = tail_call_arg_counts(code, start, lower, upper)
    for reg, value in {UC_X86_REG_EBX: 0x11220001, UC_X86_REG_ESI: 0x11220002,
                       UC_X86_REG_EDI: 0x11220003, UC_X86_REG_EBP: 0x11220004}.items():
        uc.reg_write(reg, value)
    uc.reg_write(UC_X86_REG_ESP, tf.SP)
    uc.mem_write(tf.SP, tf.pack32(tf.STOP) + b"".join(tf.pack32(value) for value in args))
    uc.reg_write(UC_X86_REG_EFLAGS, 0x202)
    spans = tf.writable_spans(image)
    calls, pending, target_counts = [], [], {}

    def hook(machine, address, size, _):
        if address == tf.STOP or lower <= address < upper:
            return
        pending.append(address)
        machine.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    pc = start
    for _ in range(512):
        pending.clear()
        try:
            uc.emu_start(pc, tf.STOP, count=200000)
        except Exception as error:
            raise RuntimeError((row["id"], case["name"], compiler,
                                hex(uc.reg_read(UC_X86_REG_EIP)), str(error))) from error
        eip = uc.reg_read(UC_X86_REG_EIP)
        if eip == tf.STOP:
            break
        if not pending:
            raise RuntimeError((row["id"], case["name"], compiler,
                                "stopped without external target", hex(eip)))
        target = pending[-1]
        stack = uc.reg_read(UC_X86_REG_ESP)
        ret = tf.get32(uc, stack)
        argc = argc_by_return.get(ret)
        # A tail call preserves the original return address at stack[0] and
        # writes its outgoing arguments after that sentinel. Infer the arity
        # from stack slots set up before the direct jump.
        tail_call = ret == tf.STOP
        if tail_call:
            tail_arities = tail_counts.get(target, set())
            if len(tail_arities) == 1:
                argc = next(iter(tail_arities))
            else:
                target_arities = source_arg_counts.get(target - tf.BASE, set()) \
                    if tf.BASE <= target < tf.BASE + 0x40000 else set()
                if len(target_arities) == 1:
                    argc = next(iter(target_arities))
        if argc is None:
            raise RuntimeError((row["id"], case["name"], compiler,
                                "call-site argument count unavailable", hex(ret), hex(target)))
        args_at = stack + 4
        call_args = [tf.get32(uc, args_at + 4 * index) for index in range(argc)]
        if target in callback_map:
            target_key = callback_map[target]
            target_rva = None
        elif tf.BASE <= target < tf.BASE + image.pe.OPTIONAL_HEADER.SizeOfImage:
            target_rva = target - tf.BASE
            target_key = target_label(target_rva, row["module"], module_recovery, callback_labels=None)
        else:
            target_rva = None
            target_key = f"external:{target:#x}"
        param_types = callee_parameter_types(row, target_rva, image)
        effective_args = []
        for index, value in enumerate(call_args):
            type_text = param_types[index].lower() if index < len(param_types) else ""
            if "*" not in type_text:
                if "char" in type_text or "byte" in type_text:
                    value &= 0xff
                elif "short" in type_text or "word" in type_text:
                    value &= 0xffff
            effective_args.append(value)
        canonical_args = [canonical_value(uc, value, image, const_segments) for value in effective_args]
        before = hashlib.sha256(tf.snapshot(uc, spans)).hexdigest()
        stack_before = tf.stack_digest(uc)
        pointees_before = []
        for value in call_args:
            limit = 4 if tf.STACK <= value < tf.STACK + 0x10000 else 32
            pointees_before.append(pointee_digest(uc, value, limit)
                                   if (tf.STACK <= value < tf.STACK + 0x10000 or
                                       tf.DATA <= value < tf.DATA + 0x60000) else None)
        ordinal = target_counts.get(target_key, 0)
        target_counts[target_key] = ordinal + 1
        result = service_result(uc, target_rva if target_rva is not None else -1,
                                target_key, call_args, ordinal, case, row["module"])
        after = hashlib.sha256(tf.snapshot(uc, spans)).hexdigest()
        stack_after = tf.stack_digest(uc)
        pointees_after = []
        for value in call_args:
            limit = 4 if tf.STACK <= value < tf.STACK + 0x10000 else 32
            pointees_after.append(pointee_digest(uc, value, limit)
                                  if (tf.STACK <= value < tf.STACK + 0x10000 or
                                      tf.DATA <= value < tf.DATA + 0x60000) else None)
        calls.append(dict(target=target_key, target_rva=(hex(target_rva) if target_rva is not None else None),
                          argc=argc, args=canonical_args, args_raw=[hex(value) for value in call_args],
                          arg_types=param_types[:argc], boundary_memory_before_sha256=before,
                          boundary_memory_after_sha256=after, pointees_before=pointees_before,
                          pointees_after=pointees_after, result=hex(result),
                          stack_memory_before_sha256=stack_before,
                          stack_memory_after_sha256=stack_after))
        pc = ret
        uc.reg_write(UC_X86_REG_ESP, stack if tail_call else stack + 4)
        uc.reg_write(UC_X86_REG_EAX, result)
        uc.reg_write(UC_X86_REG_ECX, 0xdeadbeef)
        uc.reg_write(UC_X86_REG_EDX, 0xcafebabe)
        uc.reg_write(UC_X86_REG_EFLAGS, 0x202)
    else:
        raise RuntimeError((row["id"], case["name"], compiler, "external call boundary cap"))
    final = hashlib.sha256(tf.snapshot(uc, spans)).hexdigest()
    result = dict(calls=calls, final_writable_memory_sha256=final,
                  return_eax=hex(uc.reg_read(UC_X86_REG_EAX)),
                  stack_at_return=hex(uc.reg_read(UC_X86_REG_ESP)),
                  stack_memory_sha256=tf.stack_digest(uc), argument_setup=arg_meta,
                  synthetic_constant_sections=[dict(address=hex(s["address"]), size=len(s["data"]),
                                                    section=s["section"], name=s["name"])
                                               for s in const_segments])
    return result


def observable(result, return_contract):
    # Compiler-dependent frame addresses and intra-function stores are diagnostic.
    record = dict(calls=[{k: call[k] for k in ("target", "target_rva", "argc", "args",
                                               "boundary_memory_before_sha256",
                                               "boundary_memory_after_sha256", "pointees_before",
                                               "pointees_after", "result")}
                         for call in result["calls"]],
                  final_writable_memory_sha256=result["final_writable_memory_sha256"])
    if return_contract == "value":
        record["return_eax"] = result["return_eax"]
    return record


def run_unit(unit_key, all_rows=None):
    rows = load_rows() if all_rows is None else all_rows
    selected = [r for r in rows if (r["source"], tuple(r["flags"])) == unit_key]
    if not selected:
        return None
    source, flags = unit_key
    before_report = json.loads(BEFORE.read_text(encoding="utf-8"))
    recovery = json.loads(RECOVERY.read_text(encoding="utf-8"))
    module_symbol_maps = build_module_symbol_maps(recovery)
    vc5_keys = {r["tu_artifact_key"] for r in selected}
    if len(vc5_keys) != 1:
        raise ValueError(f"one unit resolved to multiple VC5 artifacts: {source} {flags}")
    vc5_path = VC5_OBJECTS / (next(iter(vc5_keys)) + ".obj")
    if not vc5_path.is_file():
        raise FileNotFoundError(vc5_path)
    vc5_obj = COFF(vc5_path)
    modern_obj, modern_compile_record = compile_modern(source, flags, MODERN_OUT, {})
    tool_pins = {}
    # compile_modern's include pins are needed in the receipt. Recompile is not
    # performed here; dependencies are collected from the .deps record.
    deps_path = MODERN_OUT / (Path(source).stem + ("_eng3" if "/DHERCULES_ENGINE3" in flags else "") + ".modern.deps.json")
    dep_doc = json.loads(deps_path.read_text(encoding="utf-8-sig"))["Data"]
    for include in dep_doc["Includes"]:
        p = Path(include).resolve()
        tool_pins[str(p)] = tf.sha(p)
    tool_pins[str(ROOT / source)] = tf.sha(ROOT / source)
    out_functions = []
    for row in selected:
        image = PE(MODULE_PATHS[row["module"]])
        if tf.sha(MODULE_PATHS[row["module"]]) != row["target_sha256"]:
            raise ValueError(f"original module identity changed: {row['module']}")
        tf.target_rva = lambda name, target_row: symbol_rva(
            name, target_row, {target_row["module"]: image}, module_symbol_maps)
        params, body, return_contract = function_signature(row["source"], row["symbol"])
        declarations = source_declarations(row["source"])
        cases = make_cases(row, params, body, image, declarations, module_symbol_maps)
        source_counts = call_arg_counts(source, row, body, image, module_symbol_maps)
        function_row = dict(row)
        function_row["symbol"] = row["function_symbol"]
        vc5_member = vc5_obj.function(function_row["symbol"])
        modern_member = modern_obj.function(function_row["symbol"])
        contribution_sha = sha_bytes(bytes(vc5_member["data"]))
        modern_contribution_sha = sha_bytes(bytes(modern_member["data"]))
        case_rows = []
        for case in cases:
            try:
                native = run_one(image, function_row, None, case, True, "native", params,
                                 body, source_counts, module_symbol_maps, recovery)
                vc5 = run_one(image, function_row, vc5_obj, case, False, "vc5", params,
                              body, source_counts, module_symbol_maps, recovery)
                modern = run_one(image, function_row, modern_obj, case, False, "modern", params,
                                 body, source_counts, module_symbol_maps, recovery)
                native_obs = observable(native, return_contract)
                vc5_obs = observable(vc5, return_contract)
                modern_obs = observable(modern, return_contract)
                vc5_ok, modern_ok = native_obs == vc5_obs, native_obs == modern_obs
                mismatches = []
                if not vc5_ok:
                    mismatches.append("vc5")
                if not modern_ok:
                    mismatches.append("modern_msvc")
                case_rows.append(dict(name=case["name"], inputs=case, pass_vc5=vc5_ok,
                                      pass_modern_msvc=modern_ok, mismatches=mismatches,
                                      native=native, vc5=vc5, modern_msvc=modern,
                                      observable_native=native_obs,
                                      observable_vc5=vc5_obs,
                                      observable_modern_msvc=modern_obs))
            except Exception as error:
                case_rows.append(dict(name=case["name"], inputs=case, pass_vc5=False,
                                      pass_modern_msvc=False, technical_error=str(error)))
                break
        failures = [case for case in case_rows if not case.get("pass_vc5") or not case.get("pass_modern_msvc")]
        technical = any("technical_error" in case for case in case_rows)
        if technical:
            classification = "UNSUPPORTED"
            blocker = case_rows[-1].get("technical_error", "harness failure")
        elif failures:
            classification = "DISCREPANT"
            blocker = "Concrete observable counterexample; source is protected and unchanged."
        else:
            classification = "VERIFIED_BEHAVIOURAL"
            blocker = (f"Finite domain: {len(cases)} generated cases; scalar parameters use bounded seeds, "
                       "pointer arguments use at most 4 KiB typed prefixes, state selectors use the "
                       "listed switch labels, and external calls return the recorded seeded results.")
        out_functions.append(dict(
            id=row["id"], rva=hex(row["rva"]), module=row["module"], source=source, flags=flags,
            class_name=classification, blocker=blocker, contribution_sha256=contribution_sha,
            modern_contribution_sha256=modern_contribution_sha,
            vc5_object_sha256=tf.sha(vc5_path), modern_object_sha256=tf.sha(MODERN_OUT / (
                Path(source).stem + ("_eng3" if "/DHERCULES_ENGINE3" in flags else "") + ".modern.obj")),
            source_sha256=tf.sha(ROOT / source), return_contract=return_contract,
            case_count=len(case_rows), vc5_passes=sum(bool(c.get("pass_vc5")) for c in case_rows),
            modern_msvc_passes=sum(bool(c.get("pass_modern_msvc")) for c in case_rows),
            failures=failures, cases=case_rows))
    receipt = dict(schema_version=1, scope="protected CODEGEN_SIMILAR rows; source and recovery unchanged",
                   compiler_unit=dict(source=source, flags=flags, vc5_object=str(vc5_path),
                                      vc5_object_sha256=tf.sha(vc5_path), modern=modern_compile_record,
                                      modern_toolchain="Microsoft Visual Studio 2022 MSVC 14.44.35207 x86",
                                      modern_call_boundaries="/Ob0 keeps callees behind explicit hooks"),
                   original_module=selected[0]["module"], original_module_sha256=selected[0]["target_sha256"],
                   function_count=len(out_functions), case_count=sum(r["case_count"] for r in out_functions),
                   functions=out_functions, toolchain_pins=tool_pins)
    target = RESULTS / (Path(source).stem + ("_eng3" if "/DHERCULES_ENGINE3" in flags else "") + ".json")
    write_json(target, receipt)
    return target, receipt


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--unit", help="source path, optionally followed by |comma-separated flags")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args(argv)
    rows = load_rows()
    unit_groups = []
    for row in rows:
        key = (row["source"], tuple(row["flags"]))
        if key not in unit_groups:
            unit_groups.append(key)
    if args.list:
        for source, flags in unit_groups:
            print(source + "|" + ",".join(flags), sum((r["source"], tuple(r["flags"])) == (source, flags) for r in rows))
        return 0
    if not args.unit:
        parser.error("--unit required; groups are processed serially")
    if "|" in args.unit:
        source, flag_text = args.unit.split("|", 1)
        flags = tuple(x for x in flag_text.split(",") if x)
        key = (source, flags)
    else:
        matches = [group for group in unit_groups if group[0] == args.unit]
        if len(matches) != 1:
            parser.error("source path selects zero or multiple compiler units; pass source|flags")
        key = matches[0]
    target, receipt = run_unit(key, rows)
    counts = defaultdict(int)
    for row in receipt["functions"]:
        counts[row["class_name"]] += 1
    print(json.dumps(dict(receipt=str(target), function_count=receipt["function_count"],
                          case_count=receipt["case_count"], classes=dict(counts)), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
