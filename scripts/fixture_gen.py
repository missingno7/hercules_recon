#!/usr/bin/env python3
"""Generate finite differential fixtures from recovery rows, types and original access shapes.

The generator is deliberately conservative. Scalar C types provide ABI-width
domains; pointers, enums, globals and calls need an evidenced contract before
their cases are runnable. Output remains schema 1 and is consumed by
scripts/differential.py.
"""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import time
import struct
import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "recovery.json").is_file())
sys.path.insert(0, str(ROOT / "scripts"))

from coff import COFF
from fixture_scaffolding import expand as expand_scaffolding
from cv4_sizes import C11 as CV_C11, data_sizes as cv_data_sizes, numeric as cv_numeric
from cv4_sizes import records as cv_records, type_sizes as cv_type_sizes
from env import ROOT as SCRIPT_ROOT
from match import DEFAULT_TOOLCHAIN, compile_inputs, digest, verify_toolchain
from pe import PE

assert SCRIPT_ROOT == ROOT

DATA_BASE = 0x50000000
DATA_STRIDE = 0x10000
RETURN_REGS = {8: "eax:u8", 16: "eax:u16", 32: "eax:u32"}
ALIASES = {
    "byte": "unsigned char", "boolean": "unsigned char", "word": "unsigned short",
    "dword": "unsigned long", "uint": "unsigned int", "uint8_t": "unsigned char",
    "uint16_t": "unsigned short", "uint32_t": "unsigned long",
    "int8_t": "signed char", "int16_t": "short", "int32_t": "int",
    "size_t": "unsigned long", "uintptr_t": "unsigned long", "intptr_t": "long",
    "ulong": "unsigned long", "ulong_ptr": "unsigned long", "long_ptr": "long",
    "hresult": "long",
}
PRIMITIVES = {
    "char": (8, True), "signed char": (8, True), "unsigned char": (8, False),
    "short": (16, True), "short int": (16, True), "signed short": (16, True),
    "signed short int": (16, True), "unsigned short": (16, False),
    "unsigned short int": (16, False), "int": (32, True), "signed": (32, True),
    "signed int": (32, True), "unsigned": (32, False), "unsigned int": (32, False),
    "long": (32, True), "long int": (32, True), "signed long": (32, True),
    "signed long int": (32, True), "unsigned long": (32, False),
    "unsigned long int": (32, False), "bool": (8, False), "_bool": (8, False),
    "wchar_t": (16, False),
}


class FixtureError(ValueError):
    pass


def _strip_comments(text: str) -> str:
    return re.sub(
        r"/\*.*?\*/|//[^\n]*|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'",
        lambda m: " " + "\n" * m[0].count("\n") if m[0].startswith(("/", "'")) else m[0],
        text, flags=re.S,
    )


def _matching(text: str, start: int, left: str = "(", right: str = ")") -> int:
    depth = 0
    for i in range(start, len(text)):
        if text[i] == left:
            depth += 1
        elif text[i] == right:
            depth -= 1
            if depth == 0:
                return i
    raise FixtureError(f"unclosed {left!r}")


def _split_top_level(text: str, separator: str = ",") -> list[str]:
    result, start = [], 0
    depth = {"(": 0, "[": 0, "<": 0}
    pairs = {")": "(", "]": "[", ">": "<"}
    for i, char in enumerate(text):
        if char in depth:
            depth[char] += 1
        elif char in pairs:
            depth[pairs[char]] -= 1
        elif char == separator and not any(depth.values()):
            result.append(text[start:i].strip())
            start = i + 1
    tail = text[start:].strip()
    if tail:
        result.append(tail)
    return result


def parse_parameter(param: str, index: int = 0) -> dict:
    value = re.sub(r"\s+", " ", param.strip())
    if value == "...":
        return {"index": index, "name": f"arg{index}", "type": value, "kind": "unknown"}
    if re.search(r"\(\s*\*|\(\s*&", value):
        return {"index": index, "name": f"arg{index}", "type": value, "kind": "unknown"}
    if "[" in value and "]" in value and "*" not in value:
        name_match = re.search(r"([A-Za-z_]\w*)\s*\[[^]]*\]\s*$", value)
        name = name_match.group(1) if name_match else f"arg{index}"
        return {"index": index, "name": name, "type": value, "kind": "pointer", "array_parameter": True}
    candidates = list(re.finditer(r"\b[A-Za-z_]\w*\b", value))
    name = f"arg{index}"
    type_text = value
    if candidates:
        candidate = candidates[-1]
        before = value[:candidate.start()].rstrip()
        token = candidate.group()
        if before and token not in ("const", "volatile", "struct", "enum", "union"):
            if not re.search(r"\b(?:struct|enum|union)\s+$", before):
                name = token
                type_text = (before + " " + value[candidate.end():]).strip()
    type_text = re.sub(r"\s+", " ", type_text).strip()
    pointer_depth = type_text.count("*")
    base = type_text.replace("*", " ").strip()
    base = re.sub(r"\b(?:const|volatile|register|__restrict|restrict)\b", "", base)
    base = re.sub(r"\s+", " ", base).strip()
    if pointer_depth:
        kind = "pointer"
    elif re.search(r"\benum\b", base):
        kind = "enum"
    elif base.startswith(("struct ", "union ")):
        kind = "aggregate"
    elif base in PRIMITIVES or base.lower() in ALIASES:
        kind = "scalar"
    else:
        kind = "typedef_or_unknown"
    return {"index": index, "name": name, "type": type_text, "base_type": base,
            "pointer_depth": pointer_depth, "kind": kind}


def _function_definition(text: str, name: str) -> dict | None:
    """Find a top-level function definition, skipping prototypes and calls."""
    clean = _strip_comments(text)
    brace_text = re.sub(
        r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'",
        lambda m: " " * len(m[0]), clean,
    )
    for match in re.finditer(r"\b" + re.escape(name) + r"\s*\(", clean):
        open_at = clean.find("(", match.start())
        try:
            close_at = _matching(clean, open_at)
        except FixtureError:
            continue
        after = close_at + 1
        while after < len(clean):
            if clean[after].isspace():
                after += 1
                continue
            attr = re.match(
                r"(?:__cdecl|__stdcall|__fastcall|__thiscall|_cdecl|_stdcall|"
                r"WINAPI|CALLBACK|APIENTRY|noexcept)\b", clean[after:],
            )
            if attr:
                after += attr.end()
                continue
            if clean.startswith("__declspec", after):
                paren = clean.find("(", after)
                if paren >= 0:
                    after = _matching(clean, paren) + 1
                    continue
            break
        if after >= len(clean) or clean[after] != "{":
            continue
        prefix_start = max(clean.rfind(c, 0, match.start()) for c in ";{}") + 1
        prefix = clean[prefix_start:match.start()].strip()
        if (not prefix or not re.search(r"[A-Za-z_]\w*", prefix)
                or "(" in prefix or "=" in prefix
                or re.match(r"(?:if|while|for|switch|return|sizeof|catch)\b", prefix)):
            continue
        return_type = re.sub(r"\s+", " ", prefix).strip()
        return_type = re.sub(
            r"\b(?:extern|static|inline|virtual|__cdecl|__stdcall|__fastcall|__thiscall|"
            r"_cdecl|_stdcall|WINAPI|CALLBACK|APIENTRY)\b", "", return_type,
        )
        return_type = re.sub(r"\s+", " ", return_type).strip()
        convention_text = prefix + clean[match.start():after]
        convention = "cdecl"
        for spelling, value in (("__stdcall", "stdcall"), ("_stdcall", "stdcall"),
                                ("WINAPI", "stdcall"), ("CALLBACK", "stdcall"),
                                ("__thiscall", "thiscall"), ("__fastcall", "fastcall")):
            if spelling in convention_text:
                convention = value
                break
        params_text = clean[open_at + 1:close_at].strip()
        params = [] if not params_text or params_text == "void" else _split_top_level(params_text)
        return {
            "name": name, "return_type": return_type, "calling_convention": convention,
            "parameters": [parse_parameter(p, i) for i, p in enumerate(params)],
            "declaration": clean[prefix_start:close_at + 1].strip(),
        }
    return None


def _source_context(source: Path, flags: list[str] | tuple[str, ...]) -> dict[Path, str]:
    include_dirs = [source.parent, ROOT / "src", ROOT / "src/shared"]
    for flag in flags:
        if flag.startswith(("/I", "-I")) and len(flag) > 2:
            include_dirs.append(Path(flag[2:].strip('"')))
    seen: dict[Path, str] = {}

    def visit(path: Path):
        path = path.resolve()
        if path in seen or not path.is_file():
            return
        text = path.read_bytes().decode("latin1")
        seen[path] = text
        for inc in re.finditer(r'^\s*#\s*include\s*"([^"]+)"', _strip_comments(text), re.M):
            candidates = [path.parent / inc.group(1)] + [d / inc.group(1) for d in include_dirs]
            child = next((p for p in candidates if p.is_file()), None)
            if child is not None and child.resolve().is_relative_to(ROOT):
                visit(child)

    visit(source)
    return seen


def _typedef_aliases(texts: list[str]) -> dict[str, str]:
    aliases = {}
    for text in texts:
        clean = _strip_comments(text)
        for match in re.finditer(r"\btypedef\s+([^;{}]+?)\s+([A-Za-z_]\w*)\s*;", clean):
            base, alias = match.group(1).strip(), match.group(2)
            if "*" not in base and "(" not in base:
                aliases[alias] = base
        for match in re.finditer(
            r"\btypedef\s+[^;{}]*?\(\s*(?:(?:__cdecl|__stdcall|_cdecl|_stdcall|WINAPI|CALLBACK)\s+)?"
            r"\*+\s*([A-Za-z_]\w*)\s*\)\s*\([^;{}]*\)\s*;", clean,
        ):
            aliases[match.group(1)] = "void *"
    return aliases


def _normal_type(text: str, aliases: dict[str, str] | None = None) -> str:
    aliases = aliases or {}
    value = re.sub(r"\s+", " ", text.strip())
    value = re.sub(r"\b(?:const|volatile|register|__restrict|restrict)\b", "", value)
    value = re.sub(r"\s+", " ", value).strip()
    if "*" in value:
        return value
    seen = set()
    while value in aliases and value not in seen:
        seen.add(value)
        value = re.sub(r"\s+", " ", aliases[value].strip())
    return ALIASES.get(value.lower(), value)


def scalar_domain(type_text: str, aliases: dict[str, str] | None = None) -> dict | None:
    raw = re.sub(r"\s+", " ", type_text.strip())
    if "*" in raw or re.search(r"\benum\b", raw):
        return None
    canonical = _normal_type(raw, aliases)
    if canonical not in PRIMITIVES:
        return None
    bits, signed = PRIMITIVES[canonical]
    if canonical in ("bool", "_bool"):
        return {"kind": "scalar", "bits": 8, "signed": False, "min": 0, "max": 1,
                "declared_type": raw}
    low = -(1 << (bits - 1)) if signed else 0
    high = (1 << (bits - (1 if signed else 0))) - 1
    return {"kind": "scalar", "bits": bits, "signed": signed, "min": low, "max": high,
            "declared_type": raw}


def _type_bytes(type_text: str, aliases: dict[str, str], layouts: dict[str, dict]):
    raw = re.sub(r"\s+", " ", type_text.strip())
    if "*" in raw:
        return 4, 4, "pointer"
    canonical = _normal_type(raw, aliases)
    if "*" in canonical:
        return 4, 4, "pointer"
    if canonical in PRIMITIVES:
        size = PRIMITIVES[canonical][0] // 8
        return size, min(size, 4), "scalar"
    key = canonical.removeprefix("struct ").removeprefix("union ")
    if key in layouts and layouts[key].get("size"):
        return layouts[key]["size"], layouts[key]["alignment"], "aggregate"
    return None


def _integer_constant(expression: str, *, positive: bool = True) -> int:
    """Evaluate integer array extents with arithmetic only."""
    tree = ast.parse(expression.strip(), mode="eval")

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Div)):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if right == 0:
                raise FixtureError("division by zero in array extent")
            return left // right
        raise FixtureError(f"unsupported array extent expression: {expression}")

    value = visit(tree)
    if positive and value <= 0:
        raise FixtureError(f"non-positive array extent: {expression}")
    return value


def _field_parts(item: str, default_type: str | None = None):
    value = item.strip()
    callback = re.fullmatch(
        r"(.+?)\(\s*(?:(?:__cdecl|__stdcall|_cdecl|_stdcall|WINAPI|CALLBACK)\s+)?"
        r"\*+\s*([A-Za-z_]\w*)\s*\)\s*\([^)]*\)", value,
    )
    if callback:
        return callback.group(1).strip() + " *", callback.group(2), None
    count_text = None
    array = re.search(r"\[\s*([^]]+)\s*\]\s*$", value)
    if array:
        count_text = array.group(1)
        value = value[:array.start()].rstrip()
    name = re.search(r"([A-Za-z_]\w*)\s*$", value)
    if not name:
        return None
    prefix = value[:name.start()].strip()
    if not prefix:
        if default_type is None:
            return None
        prefix = default_type
    elif default_type is not None and prefix == "*":
        prefix = default_type + " *"
    return prefix, name.group(1), count_text


def _split_field_decl(declaration: str):
    # C permits one shared type in declarations such as "short x, y, z".
    pieces = _split_top_level(declaration, ",")
    if len(pieces) <= 1:
        return [(declaration, None)]
    first = _field_parts(pieces[0])
    if first is None:
        return [(piece, None) for piece in pieces]
    return [(pieces[0], None), *((piece, first[0]) for piece in pieces[1:])]


def parse_struct_layouts(texts: list[str], aliases: dict[str, str] | None = None) -> dict[str, dict]:
    aliases = aliases or {}
    definitions = {}
    pattern = re.compile(
        r"\btypedef\s+struct(?:\s+([A-Za-z_]\w*))?\s*\{([^{}]*)\}\s*([A-Za-z_]\w*)?\s*;"
        r"|\bstruct\s+([A-Za-z_]\w*)\s*\{([^{}]*)\}\s*;", re.S,
    )
    for text in texts:
        for match in pattern.finditer(_strip_comments(text)):
            tag = match.group(1) or match.group(4)
            body = match.group(2) if match.group(2) is not None else match.group(5)
            alias = match.group(3)
            for name in (tag, alias):
                if name:
                    definitions[name] = body
    layouts, pending = {}, dict(definitions)
    for _ in range(len(pending) + 1):
        progress = False
        for name, body in list(pending.items()):
            offset, alignment, fields = 0, 1, []
            possible = True
            for declaration in body.split(";"):
                declaration = declaration.strip()
                if not declaration:
                    continue
                for item, default_type in _split_field_decl(declaration):
                    if ":" in item or "}" in item:
                        possible = False
                        break
                    parts = _field_parts(item, default_type)
                    if not parts:
                        possible = False
                        break
                    field_type, field_name, count_text = parts
                    info = _type_bytes(field_type, aliases, layouts)
                    if info is None:
                        possible = False
                        break
                    size, align, kind = info
                    try:
                        count = _integer_constant(count_text) if count_text else 1
                    except (FixtureError, SyntaxError):
                        possible = False
                        break
                    alignment = max(alignment, align)
                    offset = (offset + align - 1) & -align
                    fields.append({"name": field_name, "type": field_type, "offset": offset,
                                   "size": size * count, "element_size": size, "count": count, "kind": kind})
                    offset += size * count
                if not possible:
                    break
            if possible:
                layouts[name] = {
                    "name": name, "size": (offset + alignment - 1) & -alignment,
                    "alignment": alignment, "fields": fields,
                    "pointer_fields": [f for f in fields if f["kind"] == "pointer"],
                }
                del pending[name]
                progress = True
        if not progress:
            break
    for name in pending:
        layouts[name] = {"name": name, "size": None, "alignment": None,
                         "fields": [], "pointer_fields": [], "unknown_layout": True}
    return layouts


def _codeview_layouts(coff: COFF | None) -> tuple[dict[str, dict], dict]:
    """Read VC5 /Z7 UDT sizes and member offsets from the fresh C11 type stream."""
    if coff is None:
        return {}, {"available": False, "reason": "fresh COFF unavailable"}
    streams = [section["data"] for section in coff.sections if section["name"] == ".debug$T"]
    if len(streams) != 1 or not streams[0].startswith(CV_C11):
        return {}, {"available": False, "reason": "VC5 C11 type stream absent or ambiguous"}
    try:
        stream = streams[0]
        sizes = cv_type_sizes(stream)
        types = {index: (kind, payload) for index, (kind, _, payload) in
                 enumerate(cv_records(stream, len(CV_C11)), 0x1000)}
    except (ValueError, KeyError, struct.error) as error:
        return {}, {"available": True, "error": str(error)}

    primitive_names = {
        0x10: "signed char", 0x20: "unsigned char", 0x30: "char",
        0x68: "signed char", 0x69: "unsigned char", 0x70: "float",
        0x11: "short", 0x21: "unsigned short", 0x31: "short",
        0x71: "short", 0x72: "unsigned short", 0x73: "unsigned short",
        0x12: "long", 0x22: "unsigned long", 0x32: "long",
        0x74: "long", 0x75: "unsigned long", 0x13: "double",
        0x23: "unsigned long long", 0x33: "long long",
    }

    def type_name(index: int, seen: set[int] | None = None) -> str:
        seen = seen or set()
        if index in seen:
            return f"cv_type_{index:x}"
        seen.add(index)
        if index < 0x1000:
            base, mode = index & 0xff, index >> 8
            if mode:
                return "void *"
            return primitive_names.get(base, f"cv_type_{index:x}")
        row = types.get(index)
        if not row:
            return f"cv_type_{index:x}"
        kind, payload = row
        if kind == 0x1002 and len(payload) >= 4:
            return type_name(struct.unpack_from("<I", payload)[0], seen) + " *"
        if kind == 0x1003 and len(payload) >= 4:
            return type_name(struct.unpack_from("<I", payload)[0], seen)
        if kind in (0x1004, 0x1005, 0x1006):
            return names.get(index, f"cv_type_{index:x}")
        return f"cv_type_{index:x}"

    names = {}
    udts = {}
    for index, (kind, payload) in types.items():
        if kind not in (0x1004, 0x1005, 0x1006) or len(payload) < 18:
            continue
        # VC5 C11 UDT header: count/property in bytes 0..3, field-list index
        # in bytes 4..7, then derived/vshape indexes and the numeric size.
        fields = struct.unpack_from("<I", payload, 4)[0]
        size, end = cv_numeric(payload, 16)
        if end >= len(payload):
            continue
        name_length = payload[end]
        if end + 1 + name_length > len(payload):
            continue
        name = payload[end + 1:end + 1 + name_length].decode("latin1")
        if not name:
            continue
        names[index] = name
        if size and size > 0:
            udts[name] = {"name": name, "size": int(size), "alignment": 4,
                          "fields": [], "pointer_fields": [], "codeview_type_index": hex(index)}

        field_row = types.get(fields)
        if not field_row or field_row[0] != 0x1203:
            continue
        field_payload = field_row[1]
        members, cursor, valid = [], 0, True
        while cursor < len(field_payload):
            if field_payload[cursor] >= 0xf0:
                cursor += max(1, field_payload[cursor] - 0xf0)
                continue
            if cursor + 2 > len(field_payload):
                valid = False
                break
            leaf = struct.unpack_from("<H", field_payload, cursor)[0]
            if leaf != 0x1405 or cursor + 8 > len(field_payload):
                valid = False
                break
            type_index = struct.unpack_from("<I", field_payload, cursor + 4)[0]
            member_offset, name_at = cv_numeric(field_payload, cursor + 8)
            if member_offset is None or name_at >= len(field_payload):
                valid = False
                break
            member_length = field_payload[name_at]
            name_end = name_at + 1 + member_length
            if name_end > len(field_payload):
                valid = False
                break
            member_name = field_payload[name_at + 1:name_end].decode("latin1")
            member_size = sizes(type_index)
            if member_size is None or member_size <= 0:
                # Preserve the independently decoded name and offset. VC5
                # forward UDT references often leave only this member's size
                # unresolved in the type stream.
                member_size = 0
            row = types.get(type_index)
            field_kind = "pointer" if (type_index >= 0x1000 and row and row[0] == 0x1002) else "scalar"
            element_size, count = max(1, int(member_size)), 1
            if type_index >= 0x1000 and row and row[0] == 0x1003 and len(row[1]) >= 8:
                element_index = struct.unpack_from("<I", row[1])[0]
                element_size = sizes(element_index) or member_size
                count = max(1, int(member_size) // int(element_size))
                field_kind = "scalar" if element_index < 0x1000 else "aggregate"
            field_type = type_name(type_index)
            member = {"name": member_name, "type": field_type, "offset": int(member_offset),
                      "size": int(member_size), "element_size": int(element_size), "count": int(count),
                      "kind": field_kind, "codeview_type_index": hex(type_index)}
            members.append(member)
            cursor = name_end
        if valid and name in udts:
            udts[name]["fields"] = members
            udts[name]["pointer_fields"] = [member for member in members if member["kind"] == "pointer"]
    return udts, {"available": True, "type_records": len(types), "udt_layouts": len(udts),
                  "type_stream_sha256": digest(stream)}


def _merge_codeview_layouts(source_layouts: dict[str, dict], codeview_layouts: dict[str, dict]):
    merged = copy.deepcopy(source_layouts)
    conflicts = []
    for name, cv_layout in codeview_layouts.items():
        source = merged.get(name)
        if not source or not source.get("size"):
            merged[name] = copy.deepcopy(cv_layout)
            continue
        if int(source["size"]) != int(cv_layout["size"]):
            conflicts.append({"type": name, "source_size": source["size"],
                              "codeview_size": cv_layout["size"]})
            continue
        source_fields = {field["name"]: field for field in source.get("fields", [])}
        cv_fields = {field["name"]: field for field in cv_layout.get("fields", [])}
        for field_name in source_fields.keys() & cv_fields.keys():
            if int(source_fields[field_name]["offset"]) != int(cv_fields[field_name]["offset"]):
                conflicts.append({"type": name, "field": field_name,
                                  "source_offset": source_fields[field_name]["offset"],
                                  "codeview_offset": cv_fields[field_name]["offset"]})
        for field_name, field in cv_fields.items():
            source_fields.setdefault(field_name, field)
        source["fields"] = sorted(source_fields.values(), key=lambda field: int(field["offset"]))
        source["pointer_fields"] = [field for field in source["fields"] if field.get("kind") == "pointer"]
        source["codeview_size"] = cv_layout["size"]
        source["layout_sources"] = ["source/header", "VC5 CodeView"]
    return merged, conflicts


def _top_level_declarations(text: str):
    """Yield file-scope semicolon statements, including transparent extern-C blocks."""
    clean = _strip_comments(text)
    start = index = depth = 0
    extern_c = False
    initializer = False
    while index < len(clean):
        if depth == 0 and clean.startswith('extern "C"', index):
            brace = clean.find("{", index, index + 32)
            if brace >= 0:
                extern_c = True
                depth = 1
                index = brace + 1
                start = index
                continue
        char = clean[index]
        if char == "{":
            if depth == 0:
                initializer = "=" in clean[start:index]
            depth += 1
        elif char == "}":
            if extern_c and depth == 1:
                extern_c = False
                depth = 0
                start = index + 1
                initializer = False
            else:
                depth = max(0, depth - 1)
                if depth == 0 and not initializer:
                    start = index + 1
                elif depth == 0:
                    initializer = False
        elif char == ";" and (depth == 0 or (extern_c and depth == 1)):
            yield clean[start:index + 1]
            start = index + 1
            initializer = False
        index += 1


def parse_global_declarations(texts: list[str], aliases: dict[str, str] | None = None,
                              layouts: dict[str, dict] | None = None) -> dict[str, dict]:
    """Infer only complete file-scope object extents from source declarations."""
    aliases, layouts = aliases or {}, layouts or {}
    result = {}
    storage_words = {"extern", "static", "const", "volatile", "register", "inline"}
    for text in texts:
        for statement in _top_level_declarations(text):
            raw = statement.strip().rstrip(";").strip()
            if not raw or raw.startswith("#"):
                continue
            raw = raw.split("=", 1)[0].strip()
            if any(c in raw for c in "{}()"):
                continue
            if raw.startswith("typedef "):
                continue
            pieces = _split_top_level(raw, ",")
            shared_type = None
            for position, piece in enumerate(pieces):
                declaration = piece.split("=", 1)[0].strip()
                match = re.search(r"([A-Za-z_]\w*)\s*((?:\s*\[[^]]*\]\s*)*)$", declaration)
                if not match:
                    continue
                name = match.group(1)
                arrays = re.findall(r"\[\s*([^]]*)\s*\]", match.group(2))
                prefix = declaration[:match.start()].strip()
                if position == 0:
                    shared_type = prefix
                elif not prefix and shared_type:
                    prefix = shared_type
                elif prefix and shared_type and prefix.startswith("*"):
                    prefix = shared_type + " " + prefix
                if not prefix:
                    continue
                words = re.findall(r"\b(?:extern|static|const|volatile|register|inline)\b", prefix)
                is_const = "const" in words
                base = re.sub(r"\b(?:extern|static|const|volatile|register|inline)\b", "", prefix)
                base = re.sub(r"\s+", " ", base).strip()
                size_info = _type_bytes(base, aliases, layouts)
                size = size_info[0] if size_info else None
                if arrays:
                    count = 1
                    for extent in arrays:
                        if not extent.strip():
                            count = None
                            break
                        try:
                            count *= _integer_constant(extent)
                        except (FixtureError, SyntaxError):
                            count = None
                            break
                    size = size * count if size is not None and count is not None else None
                record = {"name": name, "type": base, "size": size, "const": is_const,
                          "storage": "static" if "static" in words else "external" if "extern" in words else "file_scope",
                          "array_extents": arrays}
                result.setdefault(name, []).append(record)
    return result


def _source_function_name(symbol: str) -> str | None:
    return None if symbol.startswith("?") else (symbol.lstrip("_") or None)


def _boundaries(domain: dict) -> list[int]:
    if "choices" in domain:
        choices = list(dict.fromkeys(int(v) for v in domain["choices"]))
        return choices if len(choices) <= 16 else list(dict.fromkeys([choices[0], choices[1], *choices[-2:]]))
    low, high = int(domain["min"]), int(domain["max"])
    return list(dict.fromkeys(v for v in (low, low + 1, -1, 0, 1, high - 1, high) if low <= v <= high))


def _domain_for_parameter(param: dict, aliases: dict[str, str], contract: dict) -> dict | None:
    declared = contract.get("domains", {}).get(str(param["index"]))
    if declared is None:
        declared = contract.get("domains", {}).get(param["name"])
    if declared is not None:
        if "choices" in declared:
            choices = list(dict.fromkeys(int(x) for x in declared["choices"]))
            if not choices:
                raise FixtureError(f"empty choices domain for {param['name']}")
            return {"kind": "scalar", "choices": choices, "min": min(choices), "max": max(choices),
                    "declared_type": param["type"], "contract": True}
        if "min" in declared and "max" in declared:
            low, high = int(declared["min"]), int(declared["max"])
            if low > high:
                raise FixtureError(f"invalid domain for {param['name']}")
            return {"kind": "scalar", "min": low, "max": high, "bits": declared.get("bits"),
                    "signed": declared.get("signed"), "declared_type": param["type"], "contract": True}
        raise FixtureError(f"malformed domain for {param['name']}")
    return scalar_domain(param.get("base_type", param["type"]), aliases)


def _read_recovery() -> list[dict]:
    return json.loads((ROOT / "recovery.json").read_text(encoding="utf-8"))["functions"]


def _find_row(recovery_id: str, rows: list[dict] | None = None) -> dict:
    matches = [row for row in (rows if rows is not None else _read_recovery()) if row["id"] == recovery_id]
    if len(matches) != 1:
        raise FixtureError(f"expected exactly one recovery row for {recovery_id}, got {len(matches)}")
    return matches[0]


def _compile_unit(row: dict, scratch: Path) -> tuple[COFF | None, dict]:
    source, flags = (ROOT / row["source"]).resolve(), list(row.get("flags", []))
    scratch = scratch.resolve()
    input_hashes = {str(path): value for path, value in compile_inputs(source, flags, DEFAULT_TOOLCHAIN).items()}
    toolchain_id = verify_toolchain(DEFAULT_TOOLCHAIN)
    scratch.mkdir(parents=True, exist_ok=True)
    obj = scratch / (hashlib.sha256((row["source"] + "|" + "|".join(flags)).encode()).hexdigest()[:16] + ".obj")
    env = os.environ.copy()
    env.pop("CL", None)
    env.pop("_CL_", None)
    env["PATH"] = str(DEFAULT_TOOLCHAIN / "bin") + os.pathsep + env.get("PATH", "")
    env["INCLUDE"] = str(DEFAULT_TOOLCHAIN / "include")
    env["LIB"] = str(DEFAULT_TOOLCHAIN / "lib")
    command = [str(DEFAULT_TOOLCHAIN / "bin/cl.exe"), "/nologo", "/c", "/Gy", "/Z7", *flags,
               "/Fo" + str(obj), str(source)]
    started = time.perf_counter()
    result = subprocess.run(command, cwd=scratch, env=env, capture_output=True, timeout=60)
    record = {
        "source": row["source"], "flags": ["/Gy", "/Z7", *flags], "command": command,
        "returncode": result.returncode, "elapsed_seconds": time.perf_counter() - started,
        "toolchain_id": toolchain_id, "input_sha256": input_hashes,
        "stdout": result.stdout.decode(errors="replace"), "stderr": result.stderr.decode(errors="replace"),
    }
    if result.returncode or not obj.is_file():
        return None, record
    for path, value in input_hashes.items():
        if digest(Path(path).read_bytes()) != value:
            raise FixtureError(f"compiler input changed while compiling: {path}")
    coff = COFF(obj)
    record["object_sha256"] = digest(obj.read_bytes())
    record["object_path"] = str(obj.relative_to(ROOT))
    return coff, record


def _function_declarations(context: dict[Path, str]) -> dict[str, dict]:
    declarations = {}
    for text in context.values():
        clean = _strip_comments(text)
        for match in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", clean):
            name = match.group(1)
            if name in {"if", "while", "for", "switch", "sizeof", "return"}:
                continue
            open_at = clean.find("(", match.start())
            try:
                close_at = _matching(clean, open_at)
            except FixtureError:
                continue
            start = max(clean.rfind(";", 0, match.start()), clean.rfind("}", 0, match.start()),
                        clean.rfind("{", 0, match.start())) + 1
            prefix = clean[start:match.start()].strip()
            if not prefix or "=" in prefix or "(" in prefix:
                continue
            args = clean[open_at + 1:close_at].strip()
            params = [] if args in ("", "void") else _split_top_level(args)
            convention = "stdcall" if re.search(
                r"\b(?:__stdcall|_stdcall|WINAPI|CALLBACK|APIENTRY)\b", prefix
            ) else "cdecl"
            return_type = re.sub(
                r"\b(?:extern|static|inline|virtual|__cdecl|__stdcall|__fastcall|__thiscall|"
                r"_cdecl|_stdcall|WINAPI|CALLBACK|APIENTRY)\b", "", prefix,
            )
            return_type = re.sub(r"\s+", " ", return_type).strip()
            if not return_type or return_type in {"if", "while", "for", "switch", "return", "sizeof"}:
                continue
            declarations[name] = {
                "return_type": return_type, "calling_convention": convention,
                "parameters": [parse_parameter(p, i) for i, p in enumerate(params)],
                "declaration": clean[start:close_at + 1].strip(),
            }
    return declarations


def _function_source_body(text: str, name: str) -> str:
    clean = _strip_comments(text)
    for match in re.finditer(r"\b" + re.escape(name) + r"\s*\(", clean):
        open_at = clean.find("(", match.start())
        try:
            close_at = _matching(clean, open_at)
        except FixtureError:
            continue
        after = close_at + 1
        while after < len(clean) and clean[after].isspace():
            after += 1
        if after >= len(clean) or clean[after] != "{":
            continue
        try:
            end = _matching(clean, after, "{", "}")
        except FixtureError:
            continue
        return clean[after + 1:end]
    return ""


def _enum_domains(texts: list[str]) -> dict[str, list[int]]:
    """Read explicit enumerator values and implicit increments from source headers."""
    domains = {}
    pattern = re.compile(
        r"\b(?:typedef\s+)?enum(?:\s+([A-Za-z_]\w*))?\s*\{([^{}]*)\}\s*([A-Za-z_]\w*)?\s*;",
        re.S,
    )
    for text in texts:
        for match in pattern.finditer(_strip_comments(text)):
            tag, body, alias = match.groups()
            values, current = [], -1
            valid = True
            for item in _split_top_level(body):
                piece = item.strip()
                name_value = piece.split("=", 1)
                try:
                    current = _integer_constant(name_value[1], positive=False) if len(name_value) == 2 else current + 1
                except (FixtureError, SyntaxError):
                    valid = False
                    break
                values.append(current)
            if valid and values:
                for name in (tag, alias):
                    if name:
                        domains[name] = list(dict.fromkeys(values))
    return domains


def _declared_return_domain(type_text: str, aliases: dict[str, str],
                            enum_domains: dict[str, list[int]]):
    raw = re.sub(r"\s+", " ", type_text.strip())
    if "*" in raw or "[" in raw or re.search(r"\b(?:void|struct|union)\b", raw):
        return None
    enum_name = None
    enum_match = re.fullmatch(r"enum\s+([A-Za-z_]\w*)", raw)
    if enum_match:
        enum_name = enum_match.group(1)
    else:
        normalized = _normal_type(raw, aliases)
        enum_match = re.fullmatch(r"enum\s+([A-Za-z_]\w*)", normalized)
        if enum_match:
            enum_name = enum_match.group(1)
        elif normalized in enum_domains:
            enum_name = normalized
    if enum_name in enum_domains:
        values = enum_domains[enum_name]
        return {"kind": "enum", "bits": 32, "signed": True, "choices": values,
                "min": min(values), "max": max(values), "declared_type": raw}
    return scalar_domain(raw, aliases)


def _call_return_indexes_memory(source: str, name: str) -> bool:
    """Flag clear C source uses where an integer call result is an array subscript."""
    clean = _strip_comments(source)
    call = re.escape(name) + r"\s*\([^;{}]*?\)"
    if re.search(r"\[[^]]*" + call + r"[^]]*\]", clean, re.S):
        return True
    assigned = set(re.findall(r"\b([A-Za-z_]\w*)\s*=\s*" + call, clean, re.S))
    return any(re.search(r"\[[^]]*\b" + re.escape(variable) + r"\b[^]]*\]", clean)
               for variable in assigned)


def _seeded_domain_values(domain: dict, seed: int, random_count: int) -> list[int]:
    values = _boundaries(domain)
    rng = random.Random(seed)
    if "choices" in domain:
        choices = list(dict.fromkeys(int(value) for value in domain["choices"]))
        if choices:
            values.extend(rng.choice(choices) for _ in range(random_count))
    else:
        values.extend(rng.randint(int(domain["min"]), int(domain["max"]))
                      for _ in range(random_count))
    return values


def _decoded_pointer_shapes(row: dict, function: dict, bindings: dict,
                            binding_provenance: list[dict], global_decls: dict,
                            layouts: dict, aliases: dict, unknown: list[dict]) -> dict:
    """Derive finite pointer extents from original instruction memory operands.

    This is deliberately a small, linear x86 data-flow pass. It follows stack
    arguments, register copies, LEA biases and statically addressed pointer
    fields. An indexed access whose index is not statically known is retained as
    an explicit unknown extent rather than bounded by a guessed capacity.
    """
    image = PE(ROOT / row["target"])
    code = image.read_rva(int(row["rva"], 0) if isinstance(row["rva"], str) else int(row["rva"]),
                          int(row["size"], 0) if isinstance(row["size"], str) else int(row["size"]))
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    parameters = function.get("parameters", [])
    ptr_params = {p["index"] for p in parameters if p.get("kind") == "pointer"}
    access = {i: [] for i in ptr_params}
    dynamic = {i: [] for i in ptr_params}
    targets = {}
    direct = {}
    provenance = {item.get("symbol"): item for item in binding_provenance}
    identities_by_va = {}
    for symbol, record in provenance.items():
        if not record.get("rva") or not record.get("size"):
            continue
        rva = int(record["rva"], 0) if isinstance(record["rva"], str) else int(record["rva"])
        identities_by_va[image.image_base + rva] = symbol
    declaration_by_symbol = {}
    for symbol in provenance:
        bare = _data_name(symbol)
        declaration_by_symbol[symbol] = next(iter(global_decls.get(bare, [])), None)

    # Register facts are either stack offsets, constants, or pointers with an
    # object identity and an accumulated byte bias.
    regs = {"esp": ("stack", 0)}
    constants = {}
    candidate_fields = {}
    child_access = {}
    esp = 0

    def reg_name(insn, number):
        return insn.reg_name(number) if number else None

    def resolve_mem(insn, operand):
        mem = operand.mem
        base = reg_name(insn, mem.base)
        index = reg_name(insn, mem.index)
        disp = int(mem.disp)
        indexed = False
        if index:
            if index not in constants:
                indexed = True
            else:
                disp += int(constants[index]) * max(1, int(mem.scale))
        fact = regs.get(base) if base else None
        if fact and fact[0] == "stack" and not indexed:
            return ("stack", int(fact[1]) + disp, base)
        if fact and fact[0] in ("arg", "global", "child"):
            return (fact[0], fact[1], int(fact[2]) + disp, indexed, base)
        if not base and not index:
            address = disp & 0xffffffff
            symbol = identities_by_va.get(address)
            if symbol:
                return ("absolute", symbol, 0, False, None)
        return None

    for insn in decoder.disasm(code, 0):
        ops = insn.operands
        mnemonic = insn.mnemonic
        # Track common frame setup and stack adjustment so [ebp+8] and
        # [esp+N] both map to declared parameters.
        if mnemonic == "push":
            esp -= 4
            regs["esp"] = ("stack", esp)
        elif mnemonic == "pop":
            esp += 4
            regs["esp"] = ("stack", esp)
        elif mnemonic in ("sub", "add") and len(ops) >= 2 and ops[0].type == X86_OP_REG:
            dest = reg_name(insn, ops[0].reg)
            if dest == "esp" and ops[1].type == X86_OP_IMM:
                esp += int(ops[1].imm) * (1 if mnemonic == "add" else -1)
                regs["esp"] = ("stack", esp)

        # Resolve source memory and collect reads/writes. Capstone operand
        # access flags are present in the pinned version, with mnemonic
        # fallbacks for instructions whose flags are omitted.
        pending_sources = []
        for op_index, operand in enumerate(ops):
            if operand.type != X86_OP_MEM:
                continue
            resolved = resolve_mem(insn, operand)
            if not resolved:
                continue
            access_flags = getattr(operand, "access", 0)
            reads = bool(access_flags & capstone.CS_AC_READ)
            writes = bool(access_flags & capstone.CS_AC_WRITE)
            if not reads and not writes:
                writes = op_index == 0 and mnemonic.startswith(("mov", "stos", "xchg"))
                reads = not writes or mnemonic in ("xchg", "add", "sub", "and", "or", "xor", "inc", "dec")
            width = max(1, int(operand.size))
            kind, owner, offset = resolved[:3]
            indexed = bool(resolved[3]) if len(resolved) > 3 else False
            if kind == "stack":
                if op_index != 1 or len(ops) < 2 or ops[0].type != X86_OP_REG:
                    continue
                stack_at = int(owner)
                for param in parameters:
                    if param.get("kind") == "pointer" and stack_at == 4 + 4 * int(param["index"]):
                        regs[reg_name(insn, ops[0].reg)] = ("arg", int(param["index"]), 0)
                        break
                continue
            if kind == "absolute":
                symbol = owner
                declaration = declaration_by_symbol.get(symbol)
                direct.setdefault(symbol, []).append({"offset": int(offset), "width": width,
                                                       "read": reads, "write": writes})
                if op_index == 1 and len(ops) and ops[0].type == X86_OP_REG and declaration:
                    if "*" in declaration.get("type", ""):
                        regs[reg_name(insn, ops[0].reg)] = ("global", symbol, 0)
                continue
            entry = {"offset": int(offset), "width": width, "read": reads, "write": writes,
                     "instruction": hex(insn.address), "indexed": indexed}
            if kind == "arg":
                index = int(owner)
                if index in access:
                    access[index].append(entry)
                    if indexed:
                        dynamic[index].append(entry)
                if reads and width == 4 and op_index == 1 and ops[0].type == X86_OP_REG:
                    candidate_fields[reg_name(insn, ops[0].reg)] = ("arg", index, int(offset))
            elif kind == "global":
                symbol = owner
                targets.setdefault(symbol, []).append(entry)
                if indexed:
                    targets.setdefault(symbol + "#dynamic", []).append(entry)
                if reads and width == 4 and op_index == 1 and ops[0].type == X86_OP_REG:
                    candidate_fields[reg_name(insn, ops[0].reg)] = ("global", symbol, int(offset))
            elif kind == "child":
                child_key = (owner, int(offset))
                child_access.setdefault(child_key, []).append(entry)
                if indexed:
                    child_access.setdefault((owner, int(offset), "dynamic"), []).append(entry)

        # Assign register facts after processing source operands.
        if mnemonic in ("mov", "movzx", "movsx", "movsxd", "lea") and len(ops) >= 2 and ops[0].type == X86_OP_REG:
            dest = reg_name(insn, ops[0].reg)
            source = ops[1]
            if mnemonic == "lea" and source.type == X86_OP_MEM:
                mem = source.mem
                base = reg_name(insn, mem.base)
                fact = regs.get(base) if base else None
                if fact and fact[0] in ("arg", "global", "child") and not mem.index:
                    regs[dest] = (fact[0], fact[1], int(fact[2]) + int(mem.disp))
                else:
                    regs.pop(dest, None)
            elif source.type == X86_OP_REG:
                src = reg_name(insn, source.reg)
                if src in regs:
                    regs[dest] = regs[src]
                else:
                    regs.pop(dest, None)
                if src in constants:
                    constants[dest] = constants[src]
                else:
                    constants.pop(dest, None)
            elif source.type == X86_OP_IMM:
                constants[dest] = int(source.imm)
                regs.pop(dest, None)
            elif source.type == X86_OP_MEM:
                resolved = resolve_mem(insn, source)
                if resolved and resolved[0] == "stack":
                    stack_at = int(resolved[1])
                    matched = next((p for p in parameters if p.get("kind") == "pointer"
                                    and stack_at == 4 + 4 * int(p["index"])), None)
                    if matched:
                        regs[dest] = ("arg", int(matched["index"]), 0)
                    else:
                        regs.pop(dest, None)
                elif dest in candidate_fields:
                    parent_kind, parent, field_offset = candidate_fields.pop(dest)
                    regs[dest] = ("child", (parent_kind, parent, field_offset), 0)
                elif resolved and resolved[0] == "absolute":
                    symbol = resolved[1]
                    declaration = declaration_by_symbol.get(symbol)
                    if declaration and "*" in declaration.get("type", ""):
                        regs[dest] = ("global", symbol, 0)
                    else:
                        regs.pop(dest, None)
                else:
                    regs.pop(dest, None)
            constants.pop(dest, None)
        elif mnemonic not in ("cmp", "test", "push", "call", "ret", "nop", "leave"):
            # Unknown register writes invalidate stale pointer facts.
            for reg_id in getattr(insn, "regs_write", ()):
                name = reg_name(insn, reg_id)
                if name:
                    regs.pop(name, None)
                    constants.pop(name, None)

    shapes = {"arguments": {}, "global_targets": {}, "direct_globals": direct,
              "child_access": [{"key": [repr(part) for part in key], "accesses": value}
                               for key, value in child_access.items()]}
    for index in ptr_params:
        param = parameters[index]
        raw = param.get("base_type", param.get("type", "")).replace("*", "").strip()
        type_name = _normal_type(raw, aliases).removeprefix("struct ").removeprefix("union ")
        layout = layouts.get(type_name, {})
        declared_size = int(layout.get("size") or (scalar_domain(type_name, aliases) or {}).get("bits", 0) // 8)
        records = access[index]
        low = min([0, *(item["offset"] for item in records)])
        high = max([declared_size, *(item["offset"] + item["width"] for item in records)])
        if records:
            shapes["arguments"][index] = {
                "type": type_name, "declared_size": declared_size,
                "accesses": records, "prefix": max(0, -low), "size": max(1, high - low),
                "basis": ["source/header type", "original decoded memory operands"],
            }
        else:
            # The caller decides whether an explicit reviewed object supplied
            # its own shape; this marker is consumed there.
            shapes["arguments"][index] = {"type": type_name, "declared_size": declared_size,
                                          "accesses": [], "prefix": 0,
                                          "size": max(1, declared_size), "basis": ["source/header type"]}
        if dynamic[index]:
            unknown.append({"kind": "pointer_extent", "subject": f"arg_{index}",
                            "accesses": dynamic[index],
                            "reason": "Original code uses an index whose bound is not statically established.",
                            "evidence_needed": "A reviewed pointer capacity or loop-bound contract."})
    for symbol, records in targets.items():
        if symbol.endswith("#dynamic"):
            continue
        declaration = declaration_by_symbol.get(symbol)
        if not declaration or "*" not in declaration.get("type", ""):
            continue
        raw = declaration["type"].split("*", 1)[0].strip()
        type_name = _normal_type(raw, aliases).removeprefix("struct ").removeprefix("union ")
        declared_size = int(layouts.get(type_name, {}).get("size") or
                            (scalar_domain(type_name, aliases) or {}).get("bits", 0) // 8)
        low = min([0, *(item["offset"] for item in records)])
        high = max([declared_size, *(item["offset"] + item["width"] for item in records)])
        shapes["global_targets"][symbol] = {
            "type": type_name, "declared_size": declared_size, "accesses": records,
            "prefix": max(0, -low), "size": max(1, high - low),
            "basis": ["source/header global pointer type", "original decoded memory operands",
                      "exact native global identity"],
        }
        if symbol + "#dynamic" in targets:
            unknown.append({"kind": "pointer_extent", "subject": symbol,
                            "accesses": targets[symbol + "#dynamic"],
                            "reason": "Original code uses an index whose bound is not statically established.",
                            "evidence_needed": "A reviewed pointer capacity or loop-bound contract."})
    child_groups = {}
    for key, records in child_access.items():
        if len(key) != 2 or not isinstance(key[0], tuple):
            continue
        parent, child_offset = key
        child_groups.setdefault(parent, []).append((int(child_offset), records))
    for (parent_kind, parent_id, field_offset), members in child_groups.items():
        if parent_kind == "arg":
            parent_type = parameters[int(parent_id)].get("base_type", "").replace("*", "").strip()
            parent_name = _normal_type(parent_type, aliases).removeprefix("struct ").removeprefix("union ")
            parent_layout = layouts.get(parent_name, {})
        else:
            declaration = declaration_by_symbol.get(parent_id) or {}
            parent_type = declaration.get("type", "").split("*", 1)[0].strip()
            parent_name = _normal_type(parent_type, aliases).removeprefix("struct ").removeprefix("union ")
            parent_layout = layouts.get(parent_name, {})
        pointer_field = next((field for field in parent_layout.get("pointer_fields", [])
                              if int(field["offset"]) == int(field_offset)), None)
        if pointer_field is None:
            unknown.append({"kind": "pointer_graph", "subject": str(parent_id),
                            "field_offset": int(field_offset),
                            "reason": "Decoded code dereferences a field that has no matching typed pointer member.",
                            "evidence_needed": "A source/header pointer member declaration."})
            continue
        raw_child_type = pointer_field.get("type", "").split("*", 1)[0].strip()
        child_type = _normal_type(raw_child_type, aliases).removeprefix("struct ").removeprefix("union ")
        declared_size = int(layouts.get(child_type, {}).get("size") or
                            (scalar_domain(child_type, aliases) or {}).get("bits", 0) // 8)
        for child_offset, records in members:
            low = min([0, *(item["offset"] for item in records)])
            high = max([declared_size, *(item["offset"] + item["width"] for item in records)])
            child = {"field_offset": int(field_offset), "type": child_type,
                     "declared_size": declared_size, "accesses": records,
                     "prefix": max(0, -low), "size": max(1, high - low),
                     "basis": ["source/header pointer member", "original decoded memory operands"]}
            if parent_kind == "arg" and int(parent_id) in shapes["arguments"]:
                shapes["arguments"][int(parent_id)].setdefault("children", []).append(child)
            elif parent_kind == "global" and parent_id in shapes["global_targets"]:
                shapes["global_targets"][parent_id].setdefault("children", []).append(child)
    for key, records in child_access.items():
        if len(key) == 3 and key[2] == "dynamic":
            owner, field_offset, _ = key
            unknown.append({"kind": "pointer_extent", "subject": str(owner),
                            "field_offset": int(field_offset), "accesses": records,
                            "reason": "A nested pointer is indexed by a value with no static bound.",
                            "evidence_needed": "A reviewed nested-buffer capacity or loop-bound contract."})
    return shapes


def _arg_objects(function: dict, contract: dict, layouts: dict, unknown: list[dict],
                 inferred_shapes: dict | None = None, aliases: dict | None = None):
    inferred_shapes = inferred_shapes or {}
    aliases = aliases or {}
    objects = {int(k): copy.deepcopy(v) for k, v in contract.get("objects", {}).items()}
    ptrs = [p["index"] for p in function["parameters"] if p["kind"] == "pointer"]
    patterns = contract.get("alias_patterns")
    if patterns is not None:
        patterns = [[int(label) for label in pattern] for pattern in patterns]
        if not patterns or any(len(pattern) != len(ptrs) for pattern in patterns):
            raise FixtureError("alias_patterns must describe every pointer parameter")
    else:
        # Cover the disjoint case and one alias variant for each pair with the
        # same declared pointee type. This is finite evidence, not a contract.
        patterns = [list(range(len(ptrs)))] if ptrs else [[]]
        for left in range(len(ptrs)):
            for right in range(left + 1, len(ptrs)):
                a = function["parameters"][ptrs[left]].get("base_type", "").replace("*", "").strip()
                b = function["parameters"][ptrs[right]].get("base_type", "").replace("*", "").strip()
                if _normal_type(a, aliases) != _normal_type(b, aliases):
                    continue
                pattern = list(range(len(ptrs)))
                pattern[right] = pattern[left]
                patterns.append(pattern)
    for index in ptrs:
        param = function["parameters"][index]
        spec = objects.get(index)
        shape = inferred_shapes.get(index)
        if spec is None:
            base = param.get("base_type", param["type"]).strip()
            if base.startswith("struct "):
                base = base[7:].strip()
            canonical = _normal_type(base, aliases).removeprefix("struct ").removeprefix("union ")
            if canonical in layouts and layouts[canonical].get("size"):
                spec = {"type": canonical}
            elif scalar_domain(canonical, aliases):
                spec = {"element_type": canonical}
            elif shape and shape.get("size"):
                spec = {"type": canonical or "byte_buffer"}
            else:
                unknown.append({
                    "kind": "pointer_shape", "subject": f"arg_{index}", "declared_type": param["type"],
                    "reason": "A pointer type does not establish pointee layout or sequence capacity.",
                    "evidence_needed": "A reviewed pointee type, capacity and nullability contract.",
                })
        if spec is not None:
            type_name = spec.get("type") or spec.get("element_type")
            if type_name not in layouts and not scalar_domain(type_name or "", aliases) and type_name not in {
                "short", "unsigned short", "int", "unsigned int", "long", "unsigned long",
                "char", "unsigned char", "signed char",
            }:
                unknown.append({
                    "kind": "pointee_layout", "subject": f"arg_{index}", "type": type_name,
                    "reason": "No matching source/header layout was resolved.",
                    "evidence_needed": "A type declaration or explicit byte layout.",
                })
            if "count" in spec and not (spec.get("element_type") or spec.get("type")):
                raise FixtureError(f"arg_{index} sequence object requires an element type")
            if shape:
                spec["shape"] = copy.deepcopy(shape)
                spec["size"] = max(int(spec.get("size", 0)), int(shape.get("size", 0)))
                spec["pointer_offset"] = int(shape.get("prefix", 0))
            objects[index] = spec
    return objects, patterns


def _new_region(name: str, size: int, index: int, seed: int) -> dict:
    rng = random.Random(seed ^ (index * 0x9E3779B1))
    data = bytes(rng.getrandbits(8) for _ in range(size))
    return {"name": name, "va": hex(DATA_BASE + index * DATA_STRIDE), "size": size,
            "kind": "buffer", "initial": {"hex": data.hex()}}


def _allocate_objects(function: dict, objects: dict[int, dict], patterns: list[list[int]],
                      layouts: dict, aliases: dict, seed: int, regions: list[dict],
                      unknown: list[dict]):
    ptrs = [p["index"] for p in function["parameters"] if p["kind"] == "pointer"]
    values, pattern_regions = {}, {}
    next_index = len(regions)
    for pattern_index, pattern in enumerate(patterns):
        groups = {}
        for position, arg_index in enumerate(ptrs):
            spec = objects.get(arg_index)
            if spec is None:
                continue
            label = pattern[position]
            if label in groups:
                previous = groups[label]
                other = objects.get(previous, {})
                if (other.get("type"), other.get("element_type")) != (
                    spec.get("type"), spec.get("element_type")
                ):
                    unknown.append({
                        "kind": "incompatible_alias_types", "subject": f"alias_pattern_{pattern_index}",
                        "arguments": [previous, arg_index],
                        "reason": "An alias pattern joins incompatible pointee types.",
                        "evidence_needed": "A reviewed compatible object view.",
                    })
                    continue
                region = pattern_regions[(pattern_index, label)]
            else:
                groups[label] = arg_index
                name = spec.get("name", f"object_{pattern_index}_{label}")
                if any(r["name"] == name for r in regions):
                    name = f"{name}_{pattern_index}_{label}"
                type_name = spec.get("type") or spec.get("element_type")
                if "count" in spec:
                    domain = scalar_domain(spec.get("element_type", type_name), aliases)
                    if domain is None:
                        unknown.append({
                            "kind": "buffer_element_domain", "subject": f"arg_{arg_index}",
                            "declared_type": type_name,
                            "reason": "Sequence element type has no resolved scalar domain.",
                            "evidence_needed": "A typed element domain and reviewed capacity.",
                        })
                        continue
                    size = int(spec["count"]) * (domain["bits"] // 8)
                elif spec.get("size"):
                    size = int(spec["size"])
                else:
                    layout = layouts.get(type_name, {})
                    size = layout.get("size")
                    if not size:
                        unknown.append({
                            "kind": "pointee_layout", "subject": f"arg_{arg_index}", "type": type_name,
                            "reason": "The pointee layout is unresolved.",
                            "evidence_needed": "A reviewed layout or explicit byte size.",
                        })
                        continue
                group_indexes = [ptrs[pos] for pos, group_label in enumerate(pattern)
                                 if group_label == label]
                group_specs = [objects.get(i, {}) for i in group_indexes]
                size = max(int(size or 1), *(int(s.get("size", 0)) for s in group_specs),
                           *(int(s.get("pointer_offset", 0)) for s in group_specs))
                region = _new_region(name, size, next_index, seed + pattern_index)
                next_index += 1
                zero_fields = []
                for member_spec in group_specs:
                    member_layout = layouts.get(member_spec.get("type"), {})
                    prefix = int(member_spec.get("pointer_offset", 0))
                    zero_fields.extend([[field["offset"] + prefix, "u32", 0]
                                        for field in member_layout.get("pointer_fields", [])
                                        if prefix + field["offset"] + 4 <= size])
                if zero_fields:
                    region["writes"] = zero_fields
                child_shapes = {}
                for member_spec in group_specs:
                    for child in member_spec.get("shape", {}).get("children", []):
                        child_shapes.setdefault(int(child["field_offset"]), []).append(child)
                for field_offset, child_rows in child_shapes.items():
                    child_size = max(int(child["size"]) for child in child_rows)
                    child_prefix = max(int(child.get("prefix", 0)) for child in child_rows)
                    child_name = f"{name}_field_{field_offset:x}"
                    child_region = _new_region(child_name, child_size, next_index, seed + pattern_index)
                    child_layout = layouts.get(child_rows[0].get("type"), {})
                    child_region["writes"] = [[field["offset"] + child_prefix, "u32", 0]
                        for field in child_layout.get("pointer_fields", [])
                        if field["offset"] + child_prefix + 4 <= child_size]
                    regions.append(child_region)
                    next_index += 1
                    region.setdefault("writes", []).append(
                        [int(spec.get("pointer_offset", 0)) + field_offset, "u32", int(child_region["va"], 0)]
                    )
                regions.append(region)
                pattern_regions[(pattern_index, label)] = region
            values[(pattern_index, arg_index)] = region["name"]
    return values


def _scalar_object_fields(layout: dict, aliases: dict[str, str], accesses: list[dict] | None = None) -> list[dict]:
    fields = []
    for field in layout.get("fields", []):
        if field["kind"] != "scalar":
            continue
        if accesses and not any(int(item["offset"]) < field["offset"] + field["size"]
                                and field["offset"] < int(item["offset"]) + int(item["width"])
                                for item in accesses):
            continue
        domain = scalar_domain(field["type"], aliases)
        if domain is None:
            continue
        if field["count"] == 1:
            fields.append(field | {"domain": domain})
        elif field["count"] <= 8:
            width = field["element_size"]
            for index in range(field["count"]):
                fields.append(field | {
                    "name": f'{field["name"]}[{index}]',
                    "offset": field["offset"] + index * width,
                    "domain": domain,
                })
    return fields


def _access_object_fields(type_name: str, shape: dict, layout: dict, aliases: dict) -> list[dict]:
    fields = _scalar_object_fields(layout, aliases, shape.get("accesses"))
    if fields or not shape.get("accesses"):
        return fields
    domain = scalar_domain(type_name or "", aliases)
    if domain:
        width = int(domain["bits"]) // 8
        fields = []
        seen = set()
        for item in shape["accesses"]:
            offset, access_width = int(item["offset"]), int(item["width"])
            if access_width == width:
                key = (offset, access_width)
                if key not in seen:
                    seen.add(key)
                    fields.append({"name": f"at_{offset:x}", "type": type_name,
                                   "offset": offset, "size": width, "element_size": width,
                                   "count": 1, "kind": "scalar", "domain": domain})
            else:
                byte_domain = scalar_domain("unsigned char", aliases)
                for byte_offset in range(offset, offset + access_width):
                    key = (byte_offset, 1)
                    if key not in seen:
                        seen.add(key)
                        fields.append({"name": f"byte_{byte_offset:x}", "type": "unsigned char",
                                       "offset": byte_offset, "size": 1, "element_size": 1,
                                       "count": 1, "kind": "scalar", "domain": byte_domain})
        return fields
    byte_domain = scalar_domain("unsigned char", aliases)
    fields, seen = [], set()
    for item in shape["accesses"]:
        for offset in range(int(item["offset"]), int(item["offset"]) + int(item["width"])):
            if offset not in seen:
                seen.add(offset)
                fields.append({"name": f"byte_{offset:x}", "type": "unsigned char",
                               "offset": offset, "size": 1, "element_size": 1,
                               "count": 1, "kind": "scalar", "domain": byte_domain})
    return fields


def _materialize_global_pointer_targets(shapes: dict, bindings: dict, regions: list[dict],
                                        layouts: dict, seed: int, unknown: list[dict]):
    objects = {}
    for symbol, shape in shapes.get("global_targets", {}).items():
        binding = bindings.get(symbol)
        if not isinstance(binding, str) or not binding.startswith("$"):
            unknown.append({"kind": "pointer_shape", "subject": symbol,
                            "reason": "A global pointer target was decoded without an exact bound global region.",
                            "evidence_needed": "An exact native data identity and pointer declaration."})
            continue
        parent_name = binding[1:]
        parent = next((region for region in regions if region.get("name") == parent_name), None)
        if parent is None or int(parent.get("size", 0)) < 4:
            unknown.append({"kind": "pointer_shape", "subject": symbol,
                            "reason": "The exact global identity is too small to hold its declared pointer.",
                            "evidence_needed": "A resolved global pointer extent."})
            continue
        name = "target_" + re.sub(r"[^A-Za-z0-9_]+", "_", symbol.lstrip("_"))
        if any(region.get("name") == name for region in regions):
            name += "_" + str(len(regions))
        target = _new_region(name, int(shape["size"]), len(regions), seed)
        layout = layouts.get(shape.get("type"), {})
        prefix = int(shape.get("prefix", 0))
        target["writes"] = [[field["offset"] + prefix, "u32", 0]
                             for field in layout.get("pointer_fields", [])
                             if field["offset"] + prefix + 4 <= int(shape["size"])]
        regions.append(target)
        parent.setdefault("writes", []).append([0, "u32", int(target["va"], 0)])
        for child in shape.get("children", []):
            child_prefix = int(child.get("prefix", 0))
            child_name = f"{name}_field_{int(child['field_offset']):x}"
            child_layout = layouts.get(child.get("type"), {})
            child_region = _new_region(child_name, int(child["size"]), len(regions), seed)
            child_region["writes"] = [[field["offset"] + child_prefix, "u32", 0]
                for field in child_layout.get("pointer_fields", [])
                if field["offset"] + child_prefix + 4 <= int(child["size"])]
            regions.append(child_region)
            target.setdefault("writes", []).append(
                [int(child["field_offset"]) + prefix, "u32", int(child_region["va"], 0)]
            )
        shape["region"] = name
        shape["parent_region"] = parent_name
        objects[name] = {"type": shape.get("type"), "shape": copy.deepcopy(shape),
                         "pointer_offset": prefix, "size": int(shape["size"])}
    return objects


def _contract_stub(contract: dict, symbol: str):
    stubs = contract.get("stubs", {})
    if symbol in stubs:
        return symbol, copy.deepcopy(stubs[symbol])
    bare = symbol.lstrip("_")
    matches = [(key, policy) for key, policy in stubs.items()
               if key.lstrip("_") == bare or symbol in policy.get("symbols", [])]
    if len(matches) > 1:
        raise FixtureError(f"Ambiguous fixture callee binding: {symbol}")
    if matches:
        key, policy = matches[0]
        return key, copy.deepcopy(policy)
    return None, None


def _data_name(name: str) -> str:
    value = name.lstrip("_")
    return re.sub(r"\$S\d+$", "", value)


def _target_module(row: dict) -> str:
    return Path(row["target"]).name.upper()


def _config_for_target(row: dict) -> tuple[dict, str | None]:
    module = _target_module(row)
    key = {"HERCULES.EXE": "pc", "TITLE.DLL": "title", "ENG1.DLL": "eng1", "ENG3.DLL": "eng3"}.get(module)
    if key is None:
        return {}, None
    path = ROOT / "config" / key / "sources.json"
    if not path.is_file():
        return {}, path.relative_to(ROOT).as_posix()
    return json.loads(path.read_text(encoding="utf-8")), path.relative_to(ROOT).as_posix()


def _binding_evidence_inputs(row: dict) -> dict:
    pinned = {"recovery.json": digest((ROOT / "recovery.json").read_bytes())}
    config, config_path = _config_for_target(row)
    if config_path:
        path = ROOT / config_path
        if path.is_file():
            pinned[config_path] = digest(path.read_bytes())
    if _target_module(row) == "TITLE.DLL":
        path = ROOT / "config/title/data_units.json"
        if path.is_file():
            pinned["config/title/data_units.json"] = digest(path.read_bytes())
    completion_path = ROOT / "work/completion/map.json"
    if completion_path.is_file():
        completion_bytes = completion_path.read_bytes()
        completion = json.loads(completion_bytes.decode("utf-8"))
        pinned["work/completion/map.json"] = digest(completion_bytes)
        if "input_sha256" in completion:
            pinned["work/completion/map.json:input_sha256"] = completion["input_sha256"]
    return pinned


def _identity_evidence(row: dict, symbol: str, coff: COFF | None, global_decls: dict,
                       contract: dict, rows: list[dict]):
    """Resolve one data relocation only when independent evidence yields one exact extent."""
    module = _target_module(row)
    config, config_path = _config_for_target(row)
    map_path = ROOT / "work/completion/map.json"
    completion = json.loads(map_path.read_text(encoding="utf-8")) if map_path.is_file() else {}
    data_rows = [item for item in completion.get("rows", [])
                 if item.get("kind") == "data" and item.get("module", "").upper() == module]
    candidate_names = [symbol]
    alias_evidence = []
    alias_table = config.get("symbol_aliases", {})
    wanted = _data_name(symbol)
    for alias, record in alias_table.items() if isinstance(alias_table, dict) else []:
        if _data_name(alias) != wanted or not isinstance(record, dict):
            continue
        alias_evidence.append({"alias": alias, "record": record, "source": config_path})
        provider = record.get("provider")
        if provider and provider not in candidate_names:
            candidate_names.append(provider)
    for record in contract.get("bindings", {}):
        if _data_name(record) == wanted and record not in candidate_names:
            candidate_names.append(record)

    declarations = []
    for candidate_name in candidate_names:
        declarations.extend(global_decls.get(_data_name(candidate_name), []))
    declared_sizes = sorted({int(item["size"]) for item in declarations if item.get("size") is not None})
    declaration_conflict = len(declared_sizes) > 1
    declared_size = declared_sizes[0] if len(declared_sizes) == 1 else None
    coff_symbols = []
    if coff is not None:
        coff_symbols = [item for item in coff.symbols.values()
                        if item["name"] == symbol or _data_name(item["name"]) == wanted]

    raw_candidates = []

    def add_candidate(name, rva, size, source, evidence, *, tier, section_hint=None):
        try:
            rva = int(rva, 0) if isinstance(rva, str) else int(rva)
            size = int(size) if size is not None else None
        except (TypeError, ValueError):
            return
        if size is None or size <= 0:
            candidate = {"symbol": name, "rva": hex(rva), "size": size,
                         "source": source, "evidence": evidence, "tier": tier,
                         "invalid": "identity extent is unknown"}
            if candidate not in raw_candidates:
                raw_candidates.append(candidate)
            return
        if module not in (_target_module(row), str(row.get("module", "")).upper()):
            return
        candidate = {"symbol": name, "rva": rva, "size": size, "source": source,
                     "evidence": evidence, "tier": tier, "section_hint": section_hint}
        if candidate not in raw_candidates:
            raw_candidates.append(candidate)

    # 1. recovery.json data bindings. The source declaration and final PE section provide extent/class.
    recovery_matches = []
    for owner in rows:
        if owner.get("target") != row.get("target"):
            continue
        value = owner.get("link_symbols", {}).get(symbol)
        if value is not None:
            recovery_matches.append({"rva": value, "owner": owner.get("id")})
    if recovery_matches:
        for item in recovery_matches:
            add_candidate(symbol, item["rva"], declared_size, "recovery.json.link_symbols",
                          {"owner": item["owner"], "symbol": symbol}, tier=1)

    # 2. config selections and symbol_aliases. Only explicit RVAs or bounded data-unit extents count.
    for alias in alias_evidence:
        record = alias["record"]
        address = record.get("native_rva", record.get("original_rva", record.get("rva")))
        size = record.get("size", declared_size)
        if address is not None:
            add_candidate(alias.get("provider", alias["alias"]), address, size,
                          "config/*/sources.json:symbol_aliases",
                          {"config": config_path, "alias": alias["alias"], "record": record}, tier=2)
    data_units_path = ROOT / "config/title/data_units.json"
    if module == "TITLE.DLL" and data_units_path.is_file():
        units_doc = json.loads(data_units_path.read_text(encoding="utf-8"))
        for unit in units_doc.get("units", []):
            if unit.get("first_symbol") not in candidate_names:
                continue
            original = unit.get("original", [])
            if len(original) >= 2:
                begin, end = (int(value, 0) if isinstance(value, str) else int(value)
                              for value in original[:2])
                unit_size = end - begin
                if declared_size == unit_size:
                    add_candidate(unit["first_symbol"], begin, unit_size,
                                  "config/title/data_units.json",
                                  {"source": unit.get("source"), "original": original,
                                   "evidence": unit.get("evidence")}, tier=2)

    # 3. The completion map records exact native data identities, with module, RVA, and size.
    for identity in data_rows:
        names = identity.get("names", [])
        matched = next((name for name in candidate_names
                        if name in names or any(_data_name(existing) == _data_name(name) for existing in names)), None)
        if matched is None:
            continue
        add_candidate(matched, identity.get("rva"), identity.get("size"),
                      "work/completion/map.json:data identity",
                      {"id": identity.get("id"), "module": identity.get("module"),
                       "rva": identity.get("rva"), "size": identity.get("size"),
                       "names": names, "boundary": identity.get("boundary")}, tier=3)

    # Recovery rows occasionally store another independently checked spelling for a provider.
    for candidate_name in candidate_names[1:]:
        for owner in rows:
            if owner.get("target") != row.get("target"):
                continue
            value = owner.get("link_symbols", {}).get(candidate_name)
            if value is not None:
                add_candidate(candidate_name, value, declared_size,
                              "recovery.json.link_symbols via config alias",
                              {"owner": owner.get("id"), "alias_provider": candidate_name,
                               "config": config_path}, tier=2)

    target_path = ROOT / row["target"]
    section_cache = None
    try:
        pe = PE(target_path)
    except (OSError, ValueError):
        pe = None
    identity_groups = {}
    rejected = []
    for item in raw_candidates:
        candidate = dict(item)
        if candidate.get("invalid"):
            rejected.append(candidate)
            continue
        if declared_size is not None and candidate["size"] != declared_size:
            candidate["invalid"] = "declared source extent disagrees with identity size"
            candidate["declared_size"] = declared_size
            rejected.append(candidate)
            continue
        if declaration_conflict:
            candidate["invalid"] = "source declarations disagree on object extent"
            candidate["declared_sizes"] = declared_sizes
            rejected.append(candidate)
            continue
        if pe is None:
            candidate["invalid"] = "pinned target image could not be inspected"
            rejected.append(candidate)
            continue
        end = candidate["rva"] + candidate["size"]
        sections = [section for section in pe.sections
                    if section["virtual_address"] <= candidate["rva"]
                    and end <= section["virtual_address"] + max(section["virtual_size"], section["raw_size"])]
        if len(sections) != 1 or sections[0]["characteristics"] & 0x20000000:
            candidate["invalid"] = "extent does not occupy exactly one non-executable PE section"
            candidate["section_candidates"] = [s["name"] for s in sections]
            rejected.append(candidate)
            continue
        native_section = sections[0]
        native_write = bool(native_section["characteristics"] & 0x80000000)
        defined = [symbol_row for symbol_row in coff_symbols if symbol_row.get("section", 0) > 0]
        if len(defined) > 1 and len({(s["section"], s["value"]) for s in defined}) > 1:
            candidate["invalid"] = "COFF has multiple defined identities for this symbol"
            candidate["coff_candidates"] = [{"section": s["section"], "value": s["value"]} for s in defined]
            rejected.append(candidate)
            continue
        if defined:
            obj_symbol = defined[0]
            obj_section = coff.sections[obj_symbol["section"] - 1]
            obj_exec = bool(obj_section["flags"] & 0x20000000)
            obj_write = bool(obj_section["flags"] & 0x80000000)
            if (obj_exec or obj_write != native_write
                    or obj_symbol["value"] + candidate["size"] > obj_section["size"]):
                candidate["invalid"] = "VC5 COFF section/extent conflicts with native PE section"
                candidate["coff_section"] = {"name": obj_section["name"], "size": obj_section["size"],
                                              "flags": hex(obj_section["flags"]), "value": obj_symbol["value"]}
                candidate["native_section"] = native_section["name"]
                rejected.append(candidate)
                continue
            candidate["coff_section"] = {"name": obj_section["name"], "value": obj_symbol["value"],
                                          "size": obj_section["size"], "flags": hex(obj_section["flags"])}
        candidate["section"] = native_section["name"]
        candidate["section_characteristics"] = hex(native_section["characteristics"])
        identity = (module, candidate["rva"], candidate["size"], native_section["name"], native_write)
        identity_groups.setdefault(identity, []).append(candidate)

    summary = [{"module": key[0], "rva": hex(key[1]), "size": key[2], "section": key[3],
                "writable": key[4], "sources": sorted({c["source"] for c in values}),
                "evidence": [c["evidence"] for c in values]}
               for key, values in identity_groups.items()]
    if len(identity_groups) == 1 and not declaration_conflict:
        key, evidence_rows = next(iter(identity_groups.items()))
        # A conflicting identity from another authoritative tier must remain unresolved.
        invalid_extent_conflict = any(
            item.get("invalid") != "identity extent is unknown" for item in rejected
        )
        unresolved_address_conflict = any(
            item.get("size") is None and int(item.get("rva", "0x0"), 0) != key[1]
            for item in raw_candidates
        )
        if len(summary) == 1 and not invalid_extent_conflict and not unresolved_address_conflict:
            source_names = sorted({item["source"] for item in evidence_rows})
            coff_records = []
            for item in evidence_rows:
                record = item.get("coff_section")
                if record and record not in coff_records:
                    coff_records.append(record)
            return {
                "module": key[0], "rva": key[1], "size": key[2], "section": key[3],
                "writable": key[4], "symbol": symbol, "region": None,
                "source": source_names[0], "sources": source_names,
                "evidence": [item["evidence"] for item in evidence_rows],
                "coff": coff_records,
                "candidate_identities": summary,
            }, None
    reason = "No unique symbol + extent + native section identity was established."
    if declaration_conflict:
        reason = "Source declarations disagree on the global object's extent."
    elif len(identity_groups) > 1:
        reason = "Evidence sources identify conflicting native extents or sections."
    elif rejected:
        reason = "Candidate evidence failed size or section agreement."
    evidence_needed = "An unambiguous recovery/config/completion data identity or matching VC5 COFF data extent."
    reported_candidates = []
    for candidate in raw_candidates:
        richer = next((item for item in rejected
                       if all(item.get(key) == candidate.get(key)
                              for key in ("symbol", "rva", "size", "source", "evidence", "tier"))), None)
        reported_candidates.append(richer or candidate)
    return None, {"kind": "global_binding", "subject": symbol, "reason": reason,
                  "declared_sizes": declared_sizes, "candidate_identities": summary,
                  "candidates": reported_candidates,
                  "evidence_needed": evidence_needed}


def _native_global_region(identity: dict, target: str, used_names: set[str]):
    rva, size = identity["rva"], identity["size"]
    pe = PE(ROOT / target)
    section = next(section for section in pe.sections
                   if section["name"] == identity["section"]
                   and section["virtual_address"] <= rva
                   and rva + size <= section["virtual_address"] + max(section["virtual_size"], section["raw_size"]))
    region_name = "global_" + re.sub(r"[^A-Za-z0-9_]+", "_", identity["symbol"].lstrip("_"))
    if region_name in used_names:
        region_name += "_" + format(rva, "x")
    used_names.add(region_name)
    writable = bool(section["characteristics"] & 0x80000000)
    initial = {"pe_rva": hex(rva)}
    try:
        pe.read_rva(rva, size)
    except ValueError:
        raw_end = section["virtual_address"] + section["raw_size"]
        virtual_end = section["virtual_address"] + section["virtual_size"]
        if not (raw_end <= rva and rva + size <= virtual_end):
            raise FixtureError(f"{identity['symbol']}: native data extent is neither file-backed nor PE zero-fill")
        initial = {"fill": 0}
    return {"name": region_name, "rva": hex(rva), "size": size, "kind": "global",
            "initial": initial, "writable": writable}, region_name


def _resolve_relocations(row: dict, coff: COFF | None, declarations: dict, contract: dict,
                         regions: list[dict], unknown: list[dict], rows: list[dict],
                         global_decls: dict):
    bindings = copy.deepcopy(contract.get("bindings", {}))
    stubs = copy.deepcopy(contract.get("stubs", {}))
    relocations = []
    binding_provenance = [{"symbol": symbol, "source": "explicit_contract",
                           "evidence": contract.get("evidence", [])}
                          for symbol in bindings]
    if coff is None:
        unknown.append({
            "kind": "coff_relocations", "subject": row["symbol"],
            "reason": "COFF metadata was unavailable; referenced globals/callees were not enumerated.",
            "evidence_needed": "A successful pinned-toolchain object inspection.",
        })
        return bindings, stubs, relocations, binding_provenance
    section = coff.function(row["symbol"])
    native_rows = {r["symbol"]: r for r in rows}
    unknown_global_symbols = set()
    region_by_identity = {}
    used_region_names = {r.get("name") for r in regions}
    for reloc in section["relocations"]:
        symbol = reloc["symbol"]
        name = symbol.lstrip("_")
        is_callee = any(s["name"] == symbol and s["type"] & 0x20 for s in coff.symbols.values())
        is_callee = is_callee or name in declarations
        relocations.append({"symbol": symbol, "offset": reloc["offset"], "type": reloc["type"],
                            "class": "callee" if is_callee else "data"})
        if symbol in bindings:
            continue
        if is_callee:
            key, policy = _contract_stub(contract, symbol)
            if policy is None:
                native = native_rows.get(symbol)
                declaration = declarations.get(name)
                if native and native["target"] == row["target"] and declaration:
                    # Stub addresses and call shape are inferred; behavior is still required below.
                    args = ["u32" for _ in declaration["parameters"]]
                    policy = {"rva": native["rva"], "args": args,
                              "pop": 0, "symbols": [symbol]}
                    key = name
            if policy is None:
                unknown.append({
                    "kind": "callee_contract", "subject": symbol,
                    "reason": "No native callee identity and call ABI/response contract was found.",
                    "evidence_needed": "Native address, argument widths, cleanup and response sequence.",
                })
            else:
                policy.setdefault("symbols", [symbol])
                stubs[key] = policy
        else:
            if symbol in unknown_global_symbols:
                continue
            unknown_global_symbols.add(symbol)
            identity, unresolved = _identity_evidence(row, symbol, coff, global_decls, contract, rows)
            if identity is None:
                unknown.append(unresolved)
                continue
            identity_key = (identity["rva"], identity["size"], identity["section"])
            if identity_key in region_by_identity:
                region_name = region_by_identity[identity_key]
            else:
                region, region_name = _native_global_region(identity, row["target"], used_region_names)
                overlap = next((existing for existing in regions
                                if int(existing.get("rva", "-1"), 0) < identity["rva"] + identity["size"]
                                and identity["rva"] < int(existing.get("rva", "-1"), 0) + int(existing.get("size", 0))), None)
                if overlap and not (int(overlap.get("rva", "-1"), 0) == identity["rva"]
                                    and int(overlap.get("size", 0)) == identity["size"]):
                    unknown.append({"kind": "global_binding", "subject": symbol,
                                    "reason": "Resolved identity overlaps a different declared region.",
                                    "candidate_identities": [identity], "overlapping_region": overlap,
                                    "evidence_needed": "A reviewed alias/extent relation."})
                    continue
                if overlap:
                    region_name = overlap["name"]
                    used_region_names.discard(region_name)
                else:
                    regions.append(region)
                region_by_identity[identity_key] = region_name
            bindings[symbol] = "$" + region_name
            identity["region"] = region_name
            binding_provenance.append(identity)
    return bindings, stubs, relocations, binding_provenance


def _case_fixture(row: dict, function: dict, objects: dict[int, dict], patterns: list[list[int]],
                  layouts: dict, aliases: dict[str, str], contract: dict, regions: list[dict],
                  unknown: list[dict], seed: int, random_count: int,
                  global_objects: dict[str, dict] | None = None):
    params = function["parameters"]
    ptrs = [p["index"] for p in params if p["kind"] == "pointer"]
    pointer_values = _allocate_objects(function, objects, patterns, layouts, aliases,
                                       seed, regions, unknown)
    scalar_domains = {}
    for param in params:
        if param["kind"] == "pointer":
            continue
        domain = _domain_for_parameter(param, aliases, contract)
        if domain is None:
            unknown.append({
                "kind": "enum_domain" if param["kind"] == "enum" else "scalar_domain",
                "subject": f'arg_{param["index"]}', "declared_type": param["type"],
                "reason": "The source type does not supply a supported finite scalar domain.",
                "evidence_needed": "A reviewed width and valid-value domain.",
            })
            continue
        if domain.get("bits") not in (None, 8, 16, 32):
            unknown.append({
                "kind": "unsupported_scalar_width", "subject": f'arg_{param["index"]}',
                "declared_type": param["type"], "reason": "The fixture schema supports 8/16/32-bit stack values.",
                "evidence_needed": "A reviewed ABI adapter.",
            })
            continue
        scalar_domains[param["index"]] = domain

    returns = contract.get("returns")
    if returns is None:
        if re.search(r"\bvoid\b", function["return_type"]):
            returns = []
        else:
            domain = scalar_domain(function["return_type"], aliases)
            if domain and domain["bits"] in RETURN_REGS:
                returns = [RETURN_REGS[domain["bits"]]]
            elif "*" in function["return_type"]:
                returns = ["eax:u32"]
            else:
                returns = []
                unknown.append({
                    "kind": "return_abi", "subject": row["id"], "declared_type": function["return_type"],
                    "reason": "The return type cannot be represented in the existing fixture schema.",
                    "evidence_needed": "A reviewed return register/width.",
                })
    args = [f"$arg_{i}" for i in range(len(params))]
    baseline = {f"arg_{i}": min(max(0, d["min"]), d["max"]) for i, d in scalar_domains.items()}
    cases, random_groups = [], []
    pattern_options = patterns if patterns else [None]
    for pattern_index, pattern in enumerate(pattern_options):
        pointer_vars = {}
        object_fields = {}
        for index in (ptrs if pattern is not None else []):
            region_name = pointer_values.get((pattern_index, index))
            if region_name:
                spec = objects.get(index, {})
                prefix = int(spec.get("pointer_offset", 0))
                region = next((r for r in regions if r.get("name") == region_name), None)
                pointer_vars[f"arg_{index}"] = (int(region["va"], 0) + prefix
                                                  if prefix and region else "$" + region_name)
                spec = objects.get(index, {})
                if "count" not in spec and region_name not in object_fields:
                    layout = layouts.get(spec.get("type"), {})
                    shape = spec.get("shape", {})
                    prefix = int(spec.get("pointer_offset", 0))
                    object_fields[region_name] = [field | {"offset": field["offset"] + prefix}
                        for field in _access_object_fields(spec.get("type") or spec.get("element_type"),
                                                          shape, layout, aliases)]
                    for child in shape.get("children", []):
                        child_name = f"{region_name}_field_{int(child['field_offset']):x}"
                        child_layout = layouts.get(child.get("type"), {})
                        child_prefix = int(child.get("prefix", 0))
                        object_fields[child_name] = [field | {"offset": field["offset"] + child_prefix}
                            for field in _access_object_fields(child.get("type"), child,
                                                              child_layout, aliases)]
        for region_name, spec in (global_objects or {}).items():
            shape = spec.get("shape", {})
            prefix = int(spec.get("pointer_offset", 0))
            layout = layouts.get(spec.get("type"), {})
            object_fields[region_name] = [field | {"offset": field["offset"] + prefix}
                for field in _access_object_fields(spec.get("type"), shape, layout, aliases)]
            for child in shape.get("children", []):
                child_name = f"{region_name}_field_{int(child['field_offset']):x}"
                child_layout = layouts.get(child.get("type"), {})
                child_prefix = int(child.get("prefix", 0))
                object_fields[child_name] = [field | {"offset": field["offset"] + child_prefix}
                    for field in _access_object_fields(child.get("type"), child,
                                                      child_layout, aliases)]
        base_vars = baseline | pointer_vars
        pop = 4 * len(params) if function["calling_convention"] == "stdcall" else 0
        if scalar_domains:
            for index, domain in scalar_domains.items():
                for value in _boundaries(domain):
                    cases.append({
                        "name": f"boundary-p{pattern_index}-a{index}-{value & 0xffffffff:08x}",
                        "entry": row["id"], "args": args, "vars": base_vars | {f"arg_{index}": value},
                        "returns": returns, "pop": pop,
                    })
        if not any(s.get("sentinel") is not None for s in objects.values()):
            for region_name, fields in object_fields.items():
                for field in fields:
                    width = field["element_size"]
                    kind = f"u{width * 8}"
                    for value in _boundaries(field["domain"]):
                        cases.append({
                            "name": f"boundary-p{pattern_index}-{region_name}-{field['name']}-{value & 0xffffffff:08x}",
                            "entry": row["id"], "args": args, "vars": base_vars,
                            "writes": {region_name: [[field["offset"], kind, value]]},
                            "returns": returns, "pop": pop,
                        })
        elif not scalar_domains:
            # Sequence cases are constructed below from their explicit sentinel contract.
            pass
        if not scalar_domains and not object_fields and not any(
            s.get("sentinel") is not None for s in objects.values()
        ):
            cases.append({"name": f"base-p{pattern_index}", "entry": row["id"], "args": args,
                          "vars": base_vars, "returns": returns, "pop": pop})
        if (scalar_domains or object_fields) and random_count:
            generate = {
                f"arg_{index}": ({"choices": d["choices"]} if "choices" in d
                                 else {"min": d["min"], "max": d["max"]})
                for index, d in scalar_domains.items()
            }
            random_writes = {}
            for region_name, fields in object_fields.items():
                entries = []
                for field_index, field in enumerate(fields):
                    variable = f"field_{pattern_index}_{region_name}_{field_index}"
                    domain = field["domain"]
                    generate[variable] = ({"choices": domain["choices"]} if "choices" in domain
                                          else {"min": domain["min"], "max": domain["max"]})
                    entries.append([field["offset"], f'u{field["element_size"] * 8}', "$" + variable])
                if entries:
                    random_writes[region_name] = entries
            random_groups.append({
                "name": f"random-p{pattern_index}", "entry": row["id"], "args": args,
                "vars": pointer_vars, "generate": generate, "seed": seed + pattern_index,
                "count": random_count, "returns": returns, "pop": pop, "writes": random_writes,
            })

    sequences = [(index, spec) for index, spec in objects.items() if spec.get("sentinel") is not None]
    for arg_index, spec in sequences:
        element_type = spec.get("element_type", spec.get("type"))
        domain = scalar_domain(element_type, aliases)
        if domain is None:
            unknown.append({
                "kind": "buffer_element_domain", "subject": f"arg_{arg_index}", "declared_type": element_type,
                "reason": "Sequence element type is not a supported scalar.",
                "evidence_needed": "A reviewed sequence element domain.",
            })
            continue
        count = int(spec["count"])
        low, high = int(spec.get("length_min", 0)), int(spec.get("length_max", count - 1))
        if count <= 0 or low < 0 or high >= count or low > high:
            raise FixtureError(f"invalid capacity/length contract for arg_{arg_index}")
        region_name = spec.get("name", f"object_0_0")
        region = next((r for r in regions if r["name"] == region_name), None)
        if region is None:
            candidates = [r for r in regions if r["size"] == count * (domain["bits"] // 8)]
            if len(candidates) == 1:
                region, region_name = candidates[0], candidates[0]["name"]
        if region is None:
            unknown.append({
                "kind": "sequence_region", "subject": f"arg_{arg_index}",
                "reason": "The sequence pointer was not connected to its declared region.",
                "evidence_needed": "An explicit object region name.",
            })
            continue
        width, sentinel = domain["bits"] // 8, int(spec["sentinel"])
        lengths = sorted(set([low, min(low + 1, high), high]))
        if spec.get("all_lengths"):
            lengths = list(range(low, high + 1))
        rng = random.Random(seed ^ 0x53454E54)
        lengths.extend(rng.randint(low, high) for _ in range(int(spec.get("random_count", random_count))))
        for case_index, length in enumerate(lengths):
            values = []
            data_rng = random.Random(seed + case_index * 0x45D9F3B)
            for _ in range(length):
                value = data_rng.randint(domain["min"], domain["max"])
                while value == sentinel:
                    value = data_rng.randint(domain["min"], domain["max"])
                values.append(value)
            writes = [[i * width, f"u{width * 8}", value] for i, value in enumerate(values)]
            writes.append([length * width, f"u{width * 8}", sentinel])
            cases.append({
                "name": f"sequence-length-{length}-{case_index}", "entry": row["id"], "args": args,
                "vars": {f"arg_{arg_index}": "$" + region_name},
                "writes": {region_name: writes}, "returns": returns,
                "pop": 4 * len(params) if function["calling_convention"] == "stdcall" else 0,
            })
    global_domains = []
    for index, item in enumerate(contract.get("global_domains", [])):
        region_name = item["region"]
        region = next((r for r in regions if r["name"] == region_name), None)
        if region is None:
            unknown.append({
                "kind": "global_domain_region", "subject": region_name,
                "reason": "A generated global domain names no declared region.",
                "evidence_needed": "A fixture region tied to the native global owner.",
            })
            continue
        width_name = item.get("kind")
        width = {"u8": 1, "u16": 2, "u32": 4}.get(width_name)
        offset = int(item.get("offset", 0))
        domain = item.get("domain", {})
        if width is None or offset < 0 or offset + width > int(region["size"]):
            raise FixtureError(f"invalid global domain location for {region_name}")
        if "choices" in domain:
            domain_values = {"choices": list(map(int, domain["choices"]))}
        elif "min" in domain and "max" in domain:
            domain_values = {"min": int(domain["min"]), "max": int(domain["max"])}
        else:
            raise FixtureError(f"invalid global scalar domain for {region_name}")
        global_domains.append({
            "name": item.get("name", f"global_{region_name}_{offset:x}"), "region": region_name,
            "offset": offset, "kind": width_name, "width": width, "domain": domain_values,
        })
    if global_domains:
        base_vars = {f"arg_{i}": min(max(0, d["min"]), d["max"]) for i, d in scalar_domains.items()}
        for pattern_index, _ in enumerate(pattern_options):
            pointer_vars = {}
            for index in (ptrs if pattern_index < len(patterns) else []):
                region_name = pointer_values.get((pattern_index, index))
                if region_name:
                    pointer_vars[f"arg_{index}"] = "$" + region_name
            for item in global_domains:
                for value in _boundaries(item["domain"]):
                    cases.append({
                        "name": f"boundary-p{pattern_index}-{item['name']}-{value & 0xffffffff:08x}",
                        "entry": row["id"], "args": args, "vars": base_vars | pointer_vars,
                        "writes": {item["region"]: [[item["offset"], item["kind"], value]]},
                        "returns": returns,
                        "pop": 4 * len(params) if function["calling_convention"] == "stdcall" else 0,
                    })
            if random_count:
                generated = {
                    f"arg_{arg_index}": ({"choices": domain["choices"]}
                                           if "choices" in domain else
                                           {"min": domain["min"], "max": domain["max"]})
                    for arg_index, domain in scalar_domains.items()
                }
                writes = {}
                for item in global_domains:
                    variable = "input_" + item["name"]
                    generated[variable] = ({"choices": item["domain"]["choices"]}
                                           if "choices" in item["domain"] else item["domain"])
                    writes.setdefault(item["region"], []).append(
                        [item["offset"], item["kind"], "$" + variable]
                    )
                random_groups.append({
                    "name": f"global-random-p{pattern_index}", "entry": row["id"], "args": args,
                    "vars": pointer_vars, "generate": generated,
                    "seed": seed + 0x610000 + pattern_index, "count": random_count,
                    "writes": writes, "returns": returns,
                    "pop": 4 * len(params) if function["calling_convention"] == "stdcall" else 0,
                })
    domain_record = {
        "arguments": {f"arg_{i}": domain for i, domain in scalar_domains.items()},
        "pointers": [{"index": i, "object": objects.get(i)} for i in ptrs],
        "object_fields": {
            str(name): [{"name": field["name"], "offset": field["offset"], "domain": field["domain"]}
                        for field in _scalar_object_fields(layouts.get(objects.get(index, {}).get("type"), {}), aliases)]
            for index, name in ((i, objects.get(i, {}).get("name", f"arg_{i}")) for i in ptrs)
        },
        "sequences": {
            str(i): {k: spec[k] for k in ("count", "length_min", "length_max", "sentinel") if k in spec}
            for i, spec in sequences
        },
        "globals": global_domains,
    }
    return cases, random_groups, domain_record


def generate_fixture(recovery_id: str, contract: dict | None = None, *, random_count: int = 32,
                    seed: int = 0xA8F17, compile_relocations: bool = True,
                    scratch: Path | None = None, rows: list[dict] | None = None) -> dict:
    """Create a schema-1 fixture plus explicit unknown_contract obligations."""
    contract = expand_scaffolding(contract or {})
    all_rows = rows if rows is not None else _read_recovery()
    row = _find_row(recovery_id, all_rows)
    source = (ROOT / row["source"]).resolve()
    flags = list(row.get("flags", []))
    context = _source_context(source, flags)
    texts = list(context.values())
    aliases = _typedef_aliases(texts)
    layouts = parse_struct_layouts(texts, aliases)
    global_decls = parse_global_declarations(texts, aliases, layouts)
    function_name = _source_function_name(row["symbol"])
    function = _function_definition(context[source], function_name) if function_name else None
    unknown: list[dict] = []
    if function is None:
        supplied = contract.get("prototype")
        if supplied:
            function = copy.deepcopy(supplied)
            function.setdefault("name", function_name or row["symbol"])
            function.setdefault("declaration", "")
            for index, param in enumerate(function.get("parameters", [])):
                param.setdefault("index", index)
                param.setdefault("name", f"arg{index}")
                param.setdefault("type", "unknown")
                param.setdefault("kind", "unknown")
                if param["kind"] in ("pointer", "scalar", "enum", "aggregate"):
                    param.setdefault("base_type", param["type"].replace("*", "").strip())
        else:
            unknown.append({
                "kind": "prototype", "subject": row["symbol"],
                "reason": "A source-level C definition matching this recovery symbol was not found.",
                "evidence_needed": "A reviewed source declaration or explicit ABI contract.",
            })
            function = {"name": function_name or row["symbol"], "return_type": "unknown",
                        "calling_convention": "unknown", "parameters": []}
    if function["calling_convention"] not in ("cdecl", "stdcall"):
        unknown.append({
            "kind": "entry_calling_convention", "subject": row["id"],
            "calling_convention": function["calling_convention"],
            "reason": "The schema models stack arguments and cdecl/stdcall cleanup only.",
            "evidence_needed": "A reviewed register-argument entry adapter.",
        })
    started = time.perf_counter()
    build_record = coff = None
    if compile_relocations:
        try:
            coff, build_record = _compile_unit(row, scratch or (ROOT / "work/fxg/build"))
            if coff is None:
                unknown.append({
                    "kind": "coff_compile", "subject": row["source"],
                    "reason": "Pinned compiler could not build the recovery source unit.",
                    "evidence_needed": "A successful fresh compile under the row flags.",
                })
        except (FixtureError, OSError, subprocess.SubprocessError) as error:
            unknown.append({
                "kind": "coff_compile", "subject": row["source"], "reason": str(error),
                "evidence_needed": "A successful pinned-toolchain object inspection.",
            })
    codeview_info = {"available": False, "reason": "fresh COFF unavailable"}
    layout_conflicts = []
    if coff is not None:
        codeview_layouts, codeview_info = _codeview_layouts(coff)
        layouts, layout_conflicts = _merge_codeview_layouts(layouts, codeview_layouts)
        global_decls = parse_global_declarations(texts, aliases, layouts)
    regions = copy.deepcopy(contract.get("regions", []))
    region_names = [r.get("name") for r in regions]
    if len(region_names) != len(set(region_names)):
        raise FixtureError("contract contains duplicate region names")
    declarations = _function_declarations(context)
    enum_domains = _enum_domains(texts)
    bindings, stubs, relocations, binding_provenance = _resolve_relocations(
        row, coff, declarations, contract, regions, unknown, all_rows, global_decls,
    )
    pointer_shapes = _decoded_pointer_shapes(
        row, function, bindings, binding_provenance, global_decls, layouts, aliases, unknown,
    )
    for symbol, shape in pointer_shapes.get("global_targets", {}).items():
        shape["owner_extent"] = next(({
            "symbol": item.get("symbol"), "rva": item.get("rva"), "size": item.get("size"),
            "section": item.get("section"), "sources": item.get("sources"),
            "candidates": item.get("candidates"),
        } for item in binding_provenance if item.get("symbol") == symbol), None)
    objects, patterns = _arg_objects(function, contract, layouts, unknown,
                                     pointer_shapes.get("arguments", {}), aliases)
    pointer_shapes["alias_patterns"] = [list(pattern) for pattern in patterns]
    pointer_shapes["alias_modes"] = ["disjoint" if len(set(pattern)) == len(pattern) else "aliased"
                                     for pattern in patterns]
    global_objects = _materialize_global_pointer_targets(
        pointer_shapes, bindings, regions, layouts, seed, unknown,
    )
    region_names = {r.get("name") for r in regions}
    for symbol, value in bindings.items():
        if isinstance(value, str) and value.startswith("$") and value[1:] not in region_names:
            unknown.append({
                "kind": "binding_region", "subject": symbol, "region": value[1:],
                "reason": "The binding points to an undeclared region.",
                "evidence_needed": "A fixture region with an exact owner and extent.",
            })
    assumed_type_domains = []
    caller_body = _function_source_body(context[source], function_name or "")
    for symbol, policy in stubs.items():
        if policy.get("responses") or "default" in policy:
            continue
        callee_name = symbol.lstrip("_")
        declaration = declarations.get(callee_name)
        return_type = declaration.get("return_type", "") if declaration else ""
        return_semantics = policy.get("return_semantics", "")
        reason = None
        if not declaration or not return_type:
            reason = "No source declaration supplied the callee return type."
        elif return_semantics in {"memory_index", "pointer", "address"}:
            reason = "The callee return is explicitly used as a pointer or memory index."
        elif _call_return_indexes_memory(caller_body, callee_name):
            reason = "The source uses the callee return directly or through an assigned scalar as an array index."
        elif "*" in return_type or re.search(r"\b(?:void|struct|union)\b", return_type):
            reason = "Pointer, aggregate, and void return sequences need a reviewed behavior contract."
        domain = _declared_return_domain(return_type, aliases, enum_domains) if not reason else None
        if domain is None and reason is None:
            reason = "The declared return type has no supported integer, enum, or boolean domain."
        if reason:
            unknown.append({
                "kind": "callee_return_sequence", "subject": symbol,
                "declared_type": return_type or None,
                "reason": reason,
                "evidence_needed": "A reviewed return/write sequence or an eligible scalar declaration.",
            })
            continue
        stable_seed = int.from_bytes(hashlib.sha256(symbol.encode("utf-8")).digest()[:4], "little")
        values = _seeded_domain_values(domain, seed ^ stable_seed, random_count)
        mask = (1 << min(int(domain["bits"]), 32)) - 1
        responses = [{"eax": int(value) & mask} for value in values]
        policy["responses"] = responses
        policy["default"] = responses[-1] if responses else {"eax": 0}
        assumed_type_domains.append({
            "subject": symbol, "callee": callee_name, "declared_type": return_type,
            "domain": domain, "values": values, "seed": seed ^ stable_seed,
            "source": declaration.get("declaration", "source/header declaration"),
            "flag": "assumed_type_domain",
            "evidence": "Both Unicorn sides receive the same deterministic finite stub sequence; this is not a full behavioral contract.",
        })
    cases, random_groups, domain_record = _case_fixture(
        row, function, objects, patterns, layouts, aliases, contract, regions,
        unknown, seed, random_count, global_objects,
    )
    if function["calling_convention"] not in ("cdecl", "stdcall"):
        cases, random_groups = [], []
    function_row = {
        "id": row["id"], "status": row["status"], "source": row["source"], "symbol": row["symbol"],
        "target": row["target"], "rva": row["rva"], "size": row["size"], "flags": flags,
        "prototype": function.get("declaration", ""), "return_type": function["return_type"],
        "calling_convention": function["calling_convention"], "parameters": function["parameters"],
    }
    return {
        "schema": 1, "family": contract.get("family", recovery_id.replace(".", "_")),
        "scope": contract.get(
            "scope",
            "Finite generated cases from the recovered source ABI, declared scalar domains and explicit contracts. "
            "Results do not prove universal equivalence or source identity.",
        ),
        "functions": [recovery_id], "regions": regions, "bindings": bindings, "stubs": stubs,
        "fixture_scaffolding": copy.deepcopy(contract.get("fixture_scaffolding", {})),
        "cases": cases, "random_cases": random_groups, "unknown_contract": unknown,
        "_fixture_gen": {
            "generator": "scripts/fixture_gen.py", "generator_sha256": digest(Path(__file__).read_bytes()),
            "recovery_id": recovery_id, "recovery_status": row["status"],
            "source_sha256": digest(source.read_bytes()), "prototype": function_row,
            "domains": domain_record, "relocations": relocations, "build": build_record,
            "binding_provenance": binding_provenance,
            "binding_evidence_inputs": _binding_evidence_inputs(row),
            "assumed_type_domain": assumed_type_domains,
            "codeview_layouts": codeview_info, "layout_conflicts": layout_conflicts,
            "derived_shape": pointer_shapes,
            "global_pointer_objects": global_objects,
            "compiler_calls": 1 if build_record else 0, "generation_seconds": time.perf_counter() - started,
            "seed": seed, "random_count": random_count, "execution_ready": not unknown and bool(cases or random_groups),
            "finite_only": True, "contract_evidence": contract.get("evidence", []),
        },
    }


def parse_z3_model(model_text: str) -> dict[str, object]:
    """Parse scalar assignments printed by Z3Py ModelRef.__str__."""
    text = model_text.strip()
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1]
    pieces, start, depth = [], 0, 0
    for i, char in enumerate(text):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "," and depth == 0:
            pieces.append(text[start:i].strip())
            start = i + 1
    if text[start:].strip():
        pieces.append(text[start:].strip())
    values = {}
    for piece in pieces:
        if " = " not in piece:
            continue
        name, raw = piece.split(" = ", 1)
        name, raw = name.strip().strip("|"), raw.strip()
        if raw in ("True", "False"):
            values[name] = raw == "True"
        elif raw.startswith("#x"):
            values[name] = int(raw[2:], 16)
        elif raw.startswith("#b"):
            values[name] = int(raw[2:], 2)
        else:
            bitvec = re.fullmatch(r"\(_ bv(\d+) \d+\)", raw)
            if bitvec:
                values[name] = int(bitvec.group(1))
            elif re.fullmatch(r"-?\d+", raw):
                values[name] = int(raw)
    return values


def replay_sat_model(recovery_id: str, proof_case: dict, model_text: str,
                     contract: dict | None = None, **generate_options) -> dict:
    """Turn a supported prove_equivalence SAT model into a schema-1 fixture case."""
    fixture = generate_fixture(recovery_id, contract, **generate_options)
    model = parse_z3_model(model_text)
    args, variables = [], {}
    for index, _ in enumerate(proof_case.get("args", [])):
        key = f"arg_{index}"
        if key not in model:
            fixture["unknown_contract"].append({
                "kind": "sat_model_argument", "subject": key,
                "reason": "The model lacks a concrete scalar argument.",
                "evidence_needed": "A concrete SAT value for this argument.",
            })
            continue
        variables[key] = model[key]
        args.append("$" + key)
    registers = {
        reg: model["initial_" + reg] for reg in
        ("eax", "ebx", "ecx", "edx", "esi", "edi", "ebp", "eflags")
        if "initial_" + reg in model
    }
    byte_map = {}
    for cell in proof_case.get("fixed_memory", []):
        address, bits, value = int(cell["address"]), int(cell["bits"]), int(cell["value"])
        if bits not in (8, 16, 32):
            fixture["unknown_contract"].append({
                "kind": "sat_fixed_memory_width", "subject": hex(address), "bits": bits,
                "reason": "The fixture schema supports fixed writes up to 32 bits.",
                "evidence_needed": "A reviewed wider initializer.",
            })
            continue
        for offset in range(bits // 8):
            byte_map[address + offset] = (value >> (offset * 8)) & 0xff
    sat_regions = []
    if byte_map:
        sorted_addresses = sorted(byte_map)
        chunks, chunk = [], [sorted_addresses[0]]
        for address in sorted_addresses[1:]:
            if address == chunk[-1] + 1:
                chunk.append(address)
            else:
                chunks.append(chunk)
                chunk = [address]
        chunks.append(chunk)
        for index, addresses in enumerate(chunks):
            first, last = addresses[0], addresses[-1]
            data = bytes(byte_map[a] for a in range(first, last + 1))
            sat_regions.append({"name": f"sat_memory_{index}", "va": hex(first),
                                "size": len(data), "kind": "buffer", "initial": {"hex": data.hex()}})
    if "input_memory" in model:
        fixture["unknown_contract"].append({
            "kind": "sat_symbolic_memory", "subject": "input_memory",
            "reason": "The model's symbolic array cannot be reconstructed from scalar assignments.",
            "evidence_needed": "Concrete array stores or an explicit memory preimage.",
        })
    returns = fixture.get("cases", [{}])[0].get("returns", [])
    case = {"name": "sat-model-replay", "entry": recovery_id, "args": args, "vars": variables,
            "registers": registers, "returns": returns,
            "pop": 4 * len(args) if fixture["_fixture_gen"]["prototype"]["calling_convention"] == "stdcall" else 0}
    fixture["regions"].extend(sat_regions)
    fixture["cases"] = [case]
    fixture["random_cases"] = []
    fixture["_fixture_gen"]["sat_model_sha256"] = hashlib.sha256(model_text.encode("utf-8")).hexdigest()
    fixture["_fixture_gen"]["sat_model_assignments"] = model
    fixture["_fixture_gen"]["execution_ready"] = not fixture["unknown_contract"]
    return fixture


def _divergence(report: dict):
    divergence = report.get("first_divergence")
    return (divergence.get("kind"), divergence.get("case")) if divergence else (None, None)


def minimize_fixture(fixture: dict, predicate, *, max_replays: int = 200,
                     preserve_kind: bool = True) -> dict:
    """Deterministic domain-preserving delta debugging via a replay predicate."""
    if not 1 <= max_replays <= 200:
        raise FixtureError("minimization replay budget must be 1..200")
    current = copy.deepcopy(fixture)
    initial_report = predicate(current)
    replays = 1
    target_kind, target_case = _divergence(initial_report or {})
    if target_kind is None:
        raise FixtureError("minimizer requires a failing fixture and replay receipt")
    original_case = next((c for c in current.get("cases", []) if c["name"] == target_case), None)
    if original_case is None:
        # Random groups are expanded by differential.run. Its per-case receipt
        # carries the fully materialized schema case, which can be replayed as
        # a single deterministic input.
        expanded = next((item.get("inputs") for item in (initial_report or {}).get("cases", [])
                         if item.get("case") == target_case and isinstance(item.get("inputs"), dict)), None)
        if expanded is not None:
            original_case = copy.deepcopy(expanded)
    if original_case is None:
        raise FixtureError("failing receipt case is absent from the fixture")
    current["cases"] = [original_case]
    current["random_cases"] = []
    if replays < max_replays:
        reduced_report = predicate(current)
        replays += 1
        reduced_kind, _ = _divergence(reduced_report or {})
        if reduced_kind != target_kind:
            raise FixtureError("single-case reduction did not preserve the divergence")
    else:
        minimal = False
    domains = current.get("_fixture_gen", {}).get("domains", {}).get("arguments", {})
    attempts, minimal = 0, True
    for arg_index, ref in enumerate(current["cases"][0].get("args", [])):
        if not (isinstance(ref, str) and ref.startswith("$")):
            continue
        var = ref[1:]
        domain = domains.get(var)
        old = current["cases"][0].get("vars", {}).get(var)
        if not domain or type(old) is not int:
            continue
        if "choices" in domain:
            candidates = sorted(set(int(x) for x in domain["choices"]), key=lambda x: (abs(x), x))
        else:
            low, high = int(domain["min"]), int(domain["max"])
            candidates = sorted(set(x for x in (0, -1, 1, low, high, low + (high - low) // 2)
                                    if low <= x <= high), key=lambda x: (abs(x), x))
        for value in candidates:
            if value == old:
                continue
            if (abs(value), value) >= (abs(old), old):
                continue
            if replays >= max_replays:
                minimal = False
                break
            trial = copy.deepcopy(current)
            trial["cases"][0].setdefault("vars", {})[var] = value
            attempts += 1
            report = predicate(trial)
            replays += 1
            kind, _ = _divergence(report or {})
            if kind is not None and (not preserve_kind or kind == target_kind):
                current, old = trial, value
        if replays >= max_replays:
            minimal = False
            break
    current.setdefault("_fixture_gen", {})["minimization"] = {
        "original_failing_case": original_case, "original_seed": fixture.get("_fixture_gen", {}).get("seed"),
        "divergence_kind": target_kind, "replays": replays, "candidate_attempts": attempts,
        "minimal_within_declared_scalar_domains": minimal,
        "cutoff": not minimal and replays >= max_replays,
    }
    return current


def fixture_status(fixture: dict) -> str:
    if fixture.get("unknown_contract") or not fixture.get("_fixture_gen", {}).get("execution_ready"):
        return "unknown_contract"
    return "ready"


def write_json(path: Path, value: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recovery_id", help="Exact recovery.json function ID")
    parser.add_argument("--contract", type=Path, help="Reviewed JSON contract overrides")
    parser.add_argument("--output", type=Path, required=True, help="Generated schema-1 fixture under work/")
    parser.add_argument("--seed", type=lambda x: int(x, 0), default=0xA8F17)
    parser.add_argument("--random-count", type=int, default=32)
    parser.add_argument("--no-compile", action="store_true", help="Skip pinned COFF relocation inspection")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "work"):
        parser.error("Choose an output under work/")
    contract = json.loads(args.contract.read_text(encoding="utf-8")) if args.contract else {}
    try:
        fixture = generate_fixture(
            args.recovery_id, contract, random_count=args.random_count, seed=args.seed,
            compile_relocations=not args.no_compile, scratch=output.parent / "build",
        )
        write_json(output, fixture)
    except (FixtureError, OSError, KeyError, subprocess.SubprocessError) as error:
        parser.error(str(error))
    print(json.dumps({
        "id": args.recovery_id, "status": fixture_status(fixture),
        "cases": len(fixture.get("cases", [])), "random_groups": len(fixture.get("random_cases", [])),
        "unknown_contracts": len(fixture.get("unknown_contract", [])),
        "compiler_calls": fixture["_fixture_gen"]["compiler_calls"], "output": str(output),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
