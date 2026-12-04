#!/usr/bin/env python3
"""Compare bounded original PE32 functions with freshly compiled VC5, modern MSVC or MinGW x86 contributions."""
from __future__ import annotations

import argparse
from collections import Counter
from contextvars import ContextVar
from datetime import datetime, timezone
from hashlib import file_digest as stream_digest
import json
import os
from pathlib import Path
import random
import re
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
from fixture_scaffolding import (MAX_PRINTF_FORMAT, MAX_PRINTF_STRING,
                                 capture_cdecl_variadic, expand as expand_scaffolding)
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
COMPILE_ATTEMPTS = ContextVar("fixture_compile_attempts", default=None)


def note_compile(command):
    attempts = COMPILE_ATTEMPTS.get()
    if attempts is not None:
        attempts.append({"command": command})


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


MODERN_CL = Path("C:/Program Files/Microsoft Visual Studio/2022/Community/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x86/cl.exe")
MODERN_SDK = Path("C:/Program Files (x86)/Windows Kits/10/Include/10.0.26100.0")
MODERN_SHA256 = "462714b433d56b4fa674f99d22afbb0f574721195a2e9963ec2684ca710dd957"
MSVC_MEMSET_CONTRACT = MODERN_CL.parents[3] / "crt/src/i386/memset.asm"
MSVC_MEMSET_CONTRACT_SHA256 = "cad46c05d2dc3c4e120a18f685e7821514b87c7c70b98cee118256ea564414a3"


def modern_toolchain(pins):
    require(file_digest(MODERN_CL) == MODERN_SHA256, "Modern compiler differs from eo/measure.py pin")
    paths = [MODERN_CL, *sorted(MODERN_CL.parent.glob("*.dll"))]
    for path in paths:
        pins[path] = file_digest(path)
    return {"kind": "modern-msvc-x86", "version": "19.44.35225.0",
            "origin": "Installed Visual Studio 2022 Community; eo/measure.py and n1/build_notes.md",
            "compiler": str(MODERN_CL), "compiler_sha256": MODERN_SHA256,
            "tools_sha256": {str(p): pins[p] for p in paths}, "sdk": str(MODERN_SDK)}


def modern_object(source, canonical, obj, pins):
    # Match the port/audit /O2 language and include context; never inherit CL/_CL_.
    vc = MODERN_CL.parents[3]
    flags = ["/nologo", "/c", "/O2", "/Gy", "/GS-", "/D_NO_CRT_STDIO_INLINE",
             "/TP" if canonical.suffix == ".cpp" else "/TC"]
    if canonical.suffix == ".cpp":
        flags.append("/std:c++17")
    if canonical.is_relative_to(ROOT / "src/title"):
        forced = ROOT / "port/compat/title_context.h"
        pins[forced] = file_digest(forced)
        flags.append("/FI" + str(forced))
    for directory in [vc / "include", vc / "atlmfc/include", MODERN_SDK / "um",
                      MODERN_SDK / "shared", MODERN_SDK / "ucrt", canonical.parent]:
        flags.append("/I" + str(directory))
    deps = obj.with_suffix(".deps.json")
    command = [str(MODERN_CL), *flags, "/sourceDependencies", str(deps), "/Fo" + str(obj), str(source)]
    note_compile(command)
    env = os.environ.copy()
    for name in ("CL", "_CL_", "INCLUDE", "LIB"):
        env.pop(name, None)
    result = subprocess.run(command, cwd=obj.parent, env=env, capture_output=True, timeout=90)
    require(result.returncode == 0 and obj.is_file(),
            "Modern compilation failed: " + (result.stdout + result.stderr).decode(errors="replace"))
    dependencies = json.loads(deps.read_text(encoding="utf-8-sig"))["Data"]
    require(Path(dependencies["Source"]).resolve() == source, "Compiler dependency source mismatch")
    for item in dependencies["Includes"]:
        path = Path(item).resolve()
        value = file_digest(path)
        require(pins.setdefault(path, value) == value, f"Compile input changed: {path}")
    return COFF(obj), command


# Embedded into the standalone harness by extend_mingw.py; not imported at runtime.
MINGW_CC = Path("C:/msys64/mingw32/bin/gcc.exe")
MINGW_SHA256 = "13780adc1d2ab67e19dcf420fce5ee8aba75f2f51d948ed7f6d981451d663074"
MINGW_FLAGS = ["-O2", "-g", "-DNDEBUG", "-std=gnu17", "-fwrapv",
               "-fno-strict-aliasing", "-fsigned-char", "-fcommon",
               "-Wno-error=int-conversion", "-Wno-error=incompatible-pointer-types",
               "-Wno-error=implicit-function-declaration"]


def mingw_toolchain(pins):
    require(file_digest(MINGW_CC) == MINGW_SHA256, "MinGW compiler differs from eoB/mingw_order.json pin")
    cc1 = MINGW_CC.parents[1] / "lib/gcc/i686-w64-mingw32/16.2.0/cc1.exe"
    paths = [MINGW_CC, cc1, MINGW_CC.parent / "as.exe", *sorted(MINGW_CC.parent.glob("*.dll"))]
    for path in paths:
        pins[path] = file_digest(path)
    return {"kind": "modern-mingw", "version": "16.2.0 MSYS2 Rev3", "target": "i686-w64-mingw32",
            "origin": "Installed MSYS2 mingw32; eoB/mingw_order.json and n1/build_notes.md",
            "compiler": str(MINGW_CC), "compiler_sha256": MINGW_SHA256,
            "tools_sha256": {str(p): pins[p] for p in paths},
            "layout_flags": []}


class MingwCOFF(COFF):
    def __init__(self, path):
        super().__init__(path)
        _, _, _, symptr, nsyms, _, _ = struct.unpack_from("<HHIIIHH", self.data)
        strings = symptr + 18 * nsyms
        for section in self.sections:
            name = section["name"]
            if name.startswith("/") and name[1:].isdigit():
                start = strings + int(name[1:])
                require(strings + 4 <= start < len(self.data), "Invalid GCC long section name")
                section["name"] = self.data[start:self.data.index(b"\0", start)].decode("ascii")

    def function(self, name):
        choices = [s for s in self.symbols.values() if s["name"] == name and s["section"] > 0]
        require(len(choices) == 1, f"MinGW: expected one defined symbol {name}")
        symbol = choices[0]
        section = self.sections[symbol["section"] - 1]
        funcs = [s for s in self.symbols.values() if s["section"] == symbol["section"] and s["type"] & 0x20]
        require(symbol["type"] & 0x20 and symbol["value"] == 0 and len(funcs) == 1
                and section["name"].startswith(".text$")
                and section["flags"] & 0x20000020 == 0x20000020,
                f"MinGW: unsupported shared/ambiguous code section for {name}: {section['name']}")
        return section


def mingw_object(source, canonical, obj, pins):
    require(canonical.suffix == ".c", "modern-mingw currently supports GNU C17 units only; C++ ABI is unsupported")
    forced = ROOT / "port/compat/title_context.h"
    pins[forced] = file_digest(forced)
    deps = obj.with_suffix(".d")
    command = [str(MINGW_CC), *MINGW_FLAGS, "-include", str(forced),
               "-I" + str(canonical.parent),
               "-MD", "-MF", str(deps),
               "-c", str(source), "-o", str(obj)]
    env = os.environ.copy()
    for key in ("GCC_EXEC_PREFIX", "COMPILER_PATH", "CPATH", "C_INCLUDE_PATH", "CPLUS_INCLUDE_PATH", "LIBRARY_PATH"):
        env.pop(key, None)
    env["PATH"] = str(MINGW_CC.parent) + os.pathsep + env.get("PATH", "")
    result = subprocess.run(command, cwd=obj.parent, env=env, capture_output=True, timeout=90)
    require(result.returncode == 0 and obj.is_file(),
            "MinGW compilation failed: " + (result.stdout + result.stderr).decode(errors="replace"))
    # -MD includes system headers. The fixed target is a single-letter .obj
    # path followed by ': '; escaped spaces/backslashes remain single tokens.
    text = deps.read_text(encoding="utf-8").replace("\\\n", " ")
    require(": " in text, "Unsupported GCC dependency target syntax")
    words = re.findall(r"(?:\\.|[^\s])+", text.split(": ", 1)[1])
    for word in words:
        path = Path(re.sub(r"\\([\\ #:$])", r"\1", word)).resolve()
        value = file_digest(path)
        require(pins.setdefault(path, value) == value, f"MinGW compile input changed: {path}")
    return MingwCOFF(obj), command


class Contributions(dict):
    def __init__(self):
        super().__init__()
        self.readonly = {}
        self.blocked_sections = []


def relocate_contributions(rows, objects, functions, symbols, compiler, address):
    """Use COFF section identity/offsets; never infer code extents from RET bytes."""
    code = Contributions()
    mapped, pending = {}, []
    for row in rows:
        obj = objects[(row["source"], tuple(row["flags"]))]
        sym = next(s for s in obj.symbols.values() if s["name"] == row["symbol"] and s["section"] > 0)
        mapped[id(obj), sym["section"]] = functions[row["id"]][0] - sym["value"]

    def target_for(obj, symbol, local_section=None, local_entry=None, local_size=None):
        nonlocal address
        if symbol in symbols:
            return symbols[symbol]
        # VC5 and modern MSVC may emit same-contribution local labels such as
        # $LN53. Resolve them in the selected function's COFF section first;
        # equal local spellings in another contribution are unrelated labels.
        if local_section is not None:
            local = [s for s in obj.symbols.values()
                     if s["name"] == symbol and s["section"] == local_section]
            if local:
                require(len(local) == 1, f"Ambiguous same-contribution label {symbol}")
                key = id(obj), local_section
                require(key in mapped, f"Unmapped same-contribution label {symbol}")
                target = mapped[key] + local[0]["value"]
                require(local_entry <= target < local_entry + local_size,
                        f"Local label lies outside its selected contribution: {symbol}")
                return target
        matches = [s for s in obj.symbols.values() if s["name"] == symbol and s["section"] > 0]
        require(len(matches) == 1, f"Missing or ambiguous COFF binding: {symbol}")
        sym = matches[0]
        key = id(obj), sym["section"]
        # An alias may be emitted for a bound static variable in the same
        # contribution. Resolve that one symbol to its declared native storage
        # instead of assuming the whole compiler .bss has native linear layout.
        alias = re.fullmatch(r"(.+)\$S[0-9]+", symbol)
        if alias and alias.group(1) in symbols:
            return symbols[alias.group(1)]
        if key in mapped:
            return mapped[key] + sym["value"]
        section = obj.sections[sym["section"] - 1]
        data_bindings = set()
        for item in obj.symbols.values():
            if item["section"] != sym["section"] or item["type"] & 0x20:
                continue
            binding_name = item["name"]
            if binding_name not in symbols:
                # VC5's /Gy objects can give a data alias a $S<decimal>
                # suffix. Bind only the exact reviewed base symbol.
                alias = re.fullmatch(r"(.+)\$S[0-9]+", binding_name)
                if alias:
                    binding_name = alias.group(1)
            if binding_name in symbols:
                data_bindings.add(symbols[binding_name] - item["value"])
        if not section["flags"] & 0x20000000 and len(data_bindings) == 1:
            mapped[key] = data_bindings.pop()
            return mapped[key] + sym["value"]
        if not section["flags"] & 0x20000000 and len(data_bindings) > 1:
            require(False, f"Conflicting fixture aliases in COFF section {section['name']}")
        # A section-symbol call can denote a fixture-bound defined function.
        bound = [s for s in obj.symbols.values() if s["section"] == sym["section"]
                 and s["type"] & 0x20 and s["value"] == 0 and s["name"] in symbols]
        if section["flags"] & 0x20000000:
            require(compiler == "modern-mingw", f"Unsupported cross-contribution code binding: {symbol}")
            require(len(bound) <= 1, f"Ambiguous bound code section: {section['name']}")
            if bound:
                mapped[key] = symbols[bound[0]["name"]]
            else:
                # Read-only jump tables can reference unselected functions.
                # Reserve identity only: no code/body is loaded or permitted.
                mapped[key] = address
                code.blocked_sections.append({"section": section["name"], "va": address,
                                              "size": section["size"], "policy": "execution forbidden"})
                address += align(max(1, section["size"]))
        else:
            require(section["flags"] & 0x40 and not section["flags"] & 0x80000000
                    and 0 < section["size"] <= MAX_REGION_BYTES and len(section["data"]) == section["size"],
                    f"Unsupported GCC data section {section['name']}: only initialized read-only data is supported")
            mapped[key] = address
            pending.append((obj, sym["section"], address))
            address += align(section["size"])
        return mapped[key] + sym["value"]

    def relocate(obj, section, entry, row=None):
        payload = bytearray(section["data"])
        entry_symbol = None
        if row is not None:
            entry_symbols = [s for s in obj.symbols.values()
                             if s["name"] == row["symbol"] and s["section"] > 0]
            require(len(entry_symbols) == 1, f"Expected one selected COFF contribution for {row['id']}")
            entry_symbol = entry_symbols[0]
        for ref in section["relocations"]:
            symbol, offset, kind = (ref[k] for k in ("symbol", "offset", "type"))
            require(kind in (6, 0x14) and 0 <= offset <= len(payload) - 4,
                    f"Unsupported COFF relocation in {section['name']}: {ref}")
            value = target_for(obj, symbol,
                               entry_symbol["section"] if entry_symbol else None,
                               entry if entry_symbol else None,
                               len(payload) if entry_symbol else None) + struct.unpack_from("<I", payload, offset)[0]
            if kind == 0x14:
                value -= entry + offset + 4
            struct.pack_into("<I", payload, offset, value & 0xffffffff)
        return bytes(payload)

    for row in rows:
        obj = objects[(row["source"], tuple(row["flags"]))]
        entry, section = functions[row["id"]]
        code[row["id"]] = (entry, relocate(obj, section, entry, row))
    cursor = 0
    while cursor < len(pending):
        obj, index, entry = pending[cursor]
        section = obj.sections[index - 1]
        object_index = list(objects.values()).index(obj)
        code.readonly[f"object{object_index}:section{index}:{section['name']}"] = (
            entry, relocate(obj, section, entry))
        cursor += 1
    require(sum(len(data) for _, data in code.readonly.values()) <= MAX_REGION_BYTES,
            "Compiler read-only section closure exceeds 1 MiB")
    return code


"""Embedded full-section MinGW loader: normal port flags, real compiler clones."""
def mingw_candidate_code(rows, bindings, scratch, pins, toolchain_id, overrides):
    code = Contributions()
    code.mapped_code, code.clones, code.stub_aliases, code.writable = {}, {}, {}, {}
    code.unbound_externals = {}
    builds, objects, section_bases, symbol_maps = [], {}, {}, {}
    address = CODE
    for row in rows:
        key = row['source'], tuple(row['flags'])
        if key in objects:
            continue
        canonical = repo_path(ROOT, row['source'])
        source = (overrides or {}).get(row['source'], canonical)
        pins[canonical], pins[source] = file_digest(canonical), file_digest(source)
        obj, command = mingw_object(source, canonical, scratch / f'unit-{len(objects)}.obj', pins)
        objects[key] = obj
        builds.append({'source': row['source'], 'compiled_source': source.relative_to(ROOT).as_posix(),
                       'source_sha256': pins[source], 'compiler': 'modern-mingw', 'command': command,
                       'flags': command[1:], 'object_sha256': digest(obj.data)})
        for index, section in enumerate(obj.sections, 1):
            if section['size'] and section['flags'] & (0x20 | 0x40 | 0x80) and not section['flags'] & 0x02000000:
                require(section['size'] <= MAX_REGION_BYTES, 'Compiler section too large')
                section_bases[id(obj), index] = address
                address += align(section['size'])
    selected_symbols = {row['symbol'] for row in rows}
    for obj in objects.values():
        for index, section in enumerate(obj.sections, 1):
            key = id(obj), index
            if key not in section_bases:
                continue
            base = section_bases[key]
            funcs = sorted([s for s in obj.symbols.values() if s['section'] == index and s['type'] & 0x20], key=lambda s:s['value'])
            for i, sym in enumerate(funcs):
                end = funcs[i+1]['value'] if i+1 < len(funcs) else section['size']
                require(sym['value'] < end, 'Ambiguous compiler function aliases')
                if sym['name'] in bindings:
                    code.stub_aliases[base + sym['value']] = bindings[sym['name']]
                if re.search(r'\.(?:part|isra|constprop)\.\d+', sym['name']):
                    code.clones[sym['name']] = (base + sym['value'], end - sym['value'])
            # Every mutable object section is a declared region. Zero-initialized
            # COFF sections have no file payload. Fixture-bound aliases remain
            # in their existing declared native storage.
            if section['flags'] & 0x80000000 and not section['flags'] & 0x20000000:
                payload = section['data'] or bytes(section['size'])
                require(len(payload) == section['size'], 'Truncated compiler data section')
                code.writable[f'object{list(objects.values()).index(obj)}:{section["name"]}'] = (base, payload)

    def resolve(obj, sym, addend, kind):
        if sym['name'] in bindings:
            return bindings[sym['name']] + addend
        if sym['section'] <= 0:
            if sym['name'] not in code.unbound_externals:
                code.unbound_externals[sym['name']] = 0x78000000 + len(code.unbound_externals) * PAGE
            return code.unbound_externals[sym['name']] + addend
        key = id(obj), sym['section']
        require(key in section_bases, f'Unsupported GCC section for {sym["name"]}')
        section = obj.sections[sym['section']-1]
        offset = sym['value'] + addend
        if not section['flags'] & 0x20000000:
            # GCC emits section-relative relocations for static variables.
            # COFF symbols delimit allocation intervals; bind the actual symbol,
            # preserving an interior addend, rather than assuming linear native layout.
            data = sorted([s for s in obj.symbols.values() if s['section'] == sym['section']
                           and s['storage'] in (2,3) and not s['aux'] and s['name'] != section['name']],
                          key=lambda s:s['value'])
            starts = sorted(set(s['value'] for s in data) | {section['size']})
            choices = [s for s in data if s['name'] in bindings and s['value'] <= offset <
                       next((v for v in starts if v > s['value']),section['size'])]
            require(len(choices) <= 1, 'Ambiguous fixture data allocation')
            if choices:
                return bindings[choices[0]['name']] + offset - choices[0]['value']
        return section_bases[key] + offset

    for obj in objects.values():
        # Use relocation symbol indices recovered directly from the object;
        # duplicate section/local names cannot be resolved by spelling alone.
        _, count, _, _, _, _, _ = struct.unpack_from('<HHIIIHH',obj.data)
        for index in range(1,count+1):
            key = id(obj), index
            if key not in section_bases:
                continue
            section = obj.sections[index-1]
            payload = bytearray(section['data'] or bytes(section['size']))
            _,_,_,_,_,relptr,_,nrel,_,_ = struct.unpack_from('<8sIIIIIIHHI',obj.data,20+40*(index-1))
            for j in range(nrel):
                offset, symbol_index, kind = struct.unpack_from('<IIH',obj.data,relptr+10*j)
                require(kind in (6,0x14) and 0 <= offset <= len(payload)-4, f'Unsupported GCC relocation {kind}')
                addend = struct.unpack_from('<I',payload,offset)[0]
                value = resolve(obj,obj.symbols[symbol_index],addend,kind)
                if kind == 0x14:
                    value -= section_bases[key] + offset + 4
                struct.pack_into('<I',payload,offset,value & 0xffffffff)
            name = f'object{list(objects.values()).index(obj)}:{section["name"]}'
            if section['flags'] & 0x20000000:
                code.mapped_code[name] = (section_bases[key],bytes(payload))
            elif name in code.writable:
                code.writable[name] = (section_bases[key],bytes(payload))
            else:
                code.readonly[name] = (section_bases[key],bytes(payload))
    for row in rows:
        obj = objects[(row['source'],tuple(row['flags']))]
        sym = next(s for s in obj.symbols.values() if s['name'] == row['symbol'] and s['section'] > 0)
        section = obj.sections[sym['section']-1]
        ends = [s['value'] for s in obj.symbols.values() if s['section'] == sym['section'] and
                s['type'] & 0x20 and s['value'] > sym['value']]
        end = min(ends,default=section['size'])
        va = section_bases[id(obj),sym['section']] + sym['value']
        payload = code.mapped_code[f'object{list(objects.values()).index(obj)}:{section["name"]}'][1]
        code[row['id']] = (va,payload[sym['value']:end])
    return code,builds


def source_overrides(items, rows):
    result = {}
    for item in items:
        name, sep, replacement = item.partition("=")
        require(sep and name in {r["source"] for r in rows} and name not in result,
                "Override must name one selected canonical source exactly once")
        path = repo_path(ROOT, replacement)
        require(path.is_relative_to(ROOT / "work") and path.is_file(), "Override must be a file under work/")
        result[name] = path
    return result


def compile_object(source, flags, obj, toolchain_id):
    env = os.environ.copy()
    for key in ("CL", "_CL_"):
        env.pop(key, None)
    toolchain = DEFAULT_TOOLCHAIN
    env.update(PATH=str(toolchain / "bin") + os.pathsep + env.get("PATH", ""),
               INCLUDE=str(toolchain / "include"), LIB=str(toolchain / "lib"))
    command = [str(toolchain / "bin/cl.exe"), "/nologo", "/c", "/Gy", *flags,
               "/Fo" + str(obj), str(source)]
    note_compile(command)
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


def candidate_code(rows, bindings, scratch, pins, toolchain_id, compiler="vc5", overrides=None):
    """Relocate selected /Gy contributions in fixture memory (host warm pattern)."""
    if compiler == "modern-mingw":
        return mingw_candidate_code(rows, bindings, scratch, pins, toolchain_id, overrides)
    objects, functions, symbols = {}, {}, dict(bindings)
    builds = []
    address = CODE
    for row in rows:
        key = row["source"], tuple(row["flags"])
        if key not in objects:
            canonical = repo_path(ROOT, key[0])
            source = (overrides or {}).get(key[0], canonical)
            pins[canonical] = file_digest(canonical)
            pins[source] = file_digest(source)
            obj = scratch / f"unit-{len(objects)}.obj"
            if compiler == "modern-msvc":
                objects[key], command = modern_object(source, canonical, obj, pins)
                flags = command[1:-1]
            elif compiler == "modern-mingw":
                objects[key], command = mingw_object(source, canonical, obj, pins)
                flags = command[1:]
            else:
                flags = [*key[1], "/I" + str(canonical.parent)]
                for path, value in compile_inputs(source, flags, DEFAULT_TOOLCHAIN).items():
                    require(pins.setdefault(path, value) == value, f"Compile input changed between units: {path}")
                objects[key] = compile_object(source, flags, obj, toolchain_id)
                command = [str(DEFAULT_TOOLCHAIN / "bin/cl.exe"), "/nologo", "/c", "/Gy", *flags,
                           "/Fo" + str(obj), str(source)]
            builds.append({"source": key[0], "compiled_source": source.relative_to(ROOT).as_posix(),
                           "source_sha256": pins[source], "compiler": compiler, "command": command,
                           "flags": flags, "object_sha256": digest(objects[key].data)})
        symbol = row["symbol"]
        require(symbol not in symbols, f"Duplicate candidate symbol {symbol}")
        function = objects[key].function(symbol)
        require(0 < function["size"] <= MAX_REGION_BYTES, f"Unsupported contribution size for {symbol}")
        functions[row["id"]] = (address, function)
        symbols[symbol] = address
        address += align(function["size"])
    code = relocate_contributions(rows, objects, functions, symbols, compiler, address)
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
            section = next((section for section in pe.sections
                            if section["virtual_address"] <= rva < section["virtual_address"] +
                            max(section["virtual_size"], section["raw_size"])), None)
            require(section is not None, f"{name}: PE RVA has no mapped section")
            start = section["virtual_address"]
            require(rva + size <= start + max(section["virtual_size"], section["raw_size"]),
                    f"{name}: PE initializer exceeds mapped section")
            file_size = max(0, min(size, start + section["raw_size"] - rva))
            data = (pe.read_rva(rva, file_size) if file_size else b"") + bytes(size - file_size)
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
        for address, payload in [*getattr(code, "mapped_code", code).values(), *getattr(code, "readonly", {}).values()]:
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
    trace, transitions, compiler_checks, scratch_addresses = [], [], [], []
    counts = Counter()
    valid_code = list(entries.values()) if native else [(va, len(data)) for va, data in code.values()] + list(getattr(code,"clones",{}).values())
    target_entry = (entries if native else code)[case["entry"]][0]
    targets_by_va = {va: name for name, (va, _) in (entries if native else code).items()}
    started = False

    def observed_region(name):
        region = regions[name]
        return read(region["va"], region["size"])

    def read_fixture_string(address, precision=None, purpose="string"):
        """Read a bounded NUL-terminated string from declared fixture memory."""
        if precision is not None and precision == 0:
            return b""
        spans = [(region["va"], region["va"] + region["size"])
                 for region in regions.values()]
        spans.append((STACK, STACK + STACK_SIZE))
        if native:
            spans.append((base, base + len(image)))
        else:
            for _name, (start, payload) in [
                    *getattr(code, "mapped_code", code).items(),
                    *getattr(code, "readonly", {}).items()]:
                spans.append((start, start + len(payload)))
        end = next((stop for start, stop in spans if start <= address < stop), None)
        if end is None:
            raise OutsideFixture("string_outside_fixture", purpose=purpose, address=address)
        limit = min(MAX_PRINTF_FORMAT if purpose == "format" else MAX_PRINTF_STRING,
                    end - address)
        if precision is not None:
            limit = min(limit, precision)
        payload = read(address, limit)
        terminator = payload.find(b"\0")
        if terminator >= 0:
            return payload[:terminator + 1]
        if precision is not None and len(payload) == precision:
            return payload
        limit_name = "format" if purpose == "format" else "%s argument"
        raise OutsideFixture("unterminated_string_argument", purpose=limit_name,
                             address=address, limit=limit)

    def access_allowed(address, size, writable):
        function_code_read = not writable and any(
            inside(address, size, start, extent) for start, extent in valid_code)
        compiler_data_read = not native and not writable and any(
            inside(address, size, va, len(data)) for va, data in getattr(code, "readonly", {}).values())
        return function_code_read or compiler_data_read or inside(address, size, STACK, STACK_SIZE) or any(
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
        observed_arguments = list(arguments)
        variadic_record = None
        if policy.get("kind") == "cdecl_variadic":
            format_index = policy["format_arg"]
            format_bytes = read_fixture_string(arguments[format_index], purpose="format")
            first_variadic = esp + stack_offset

            def read_variadic_stack(address, size):
                if not inside(address, size, STACK, STACK_SIZE):
                    raise OutsideFixture("call_frame_outside_stack", stub=name)
                return read(address, size)

            captured = capture_cdecl_variadic(
                format_bytes, first_variadic, read_variadic_stack,
                lambda address, precision=None: read_fixture_string(
                    address, precision=precision, purpose="%s"))
            observed_arguments[format_index] = {"format_bytes": captured["format_bytes"]}
            variadic_record = captured
            observation_budget.consume(32 + len(format_bytes) + captured["stack_bytes"]
                                       + captured["string_bytes"])
        scratch_ranges = []
        for key, extent in policy.get("stack_scratch", {}).items():
            index, extent = int(key), integer(extent)
            require(0 <= index < len(arguments) and policy["args"][index] == "u32"
                    and 0 < extent <= 4096, "Invalid stack scratch declaration")
            pointer = arguments[index]
            if not inside(pointer, extent, STACK, STACK_SIZE) or overlaps((pointer, extent), (esp, 4 + 4 * sum(a in WIDTHS for a in policy["args"]))):
                raise OutsideFixture("invalid_stack_scratch", callee=name, argument=index)
            require(all(not overlaps((pointer, extent), span) for span in scratch_ranges), "Aliased stack scratch")
            scratch_ranges.append((pointer, extent))
            observed_arguments[index] = {"stack_scratch_bytes": extent}
            scratch_addresses.append({"call_index": len(trace), "argument": index, "va": pointer, "size": extent})
        record = {"callee": name, "stubbed": synthetic, "arguments": observed_arguments}
        if variadic_record is not None:
            record.update({key: variadic_record[key] for key in
                           ("format_bytes", "variadic_arguments", "variadic_argument_count")})
        if "recording_target" in policy:
            record["target"] = policy["recording_target"]
        # Declared input scratch is caller-visible data. Output-only scratch
        # has no defined incoming contents and remains covered by responses.
        inputs = policy.get("stack_scratch_inputs", [])
        require(all(str(index) in policy.get("stack_scratch", {}) for index in inputs),
                "Input scratch must have a declared stack extent")
        if inputs:
            record["scratch_inputs"] = {str(index): read(arguments[int(index)],
                integer(policy["stack_scratch"][str(index)])).hex() for index in inputs}
        trace.append(record)
        return esp, arguments, record

    def snapshots(policy):
        if policy.get("observe_sha256", False):
            # Compare complete region contents at the boundary without
            # duplicating megabytes of unchanged bytes in every call record.
            observation_budget.consume(64 * len(policy.get("observe", [])))
            return {name: digest(observed_region(name)) for name in policy.get("observe", [])}
        observation_budget.consume(sum(regions[name]["size"] for name in policy.get("observe", [])))
        return {name: observed_region(name).hex() for name in policy.get("observe", [])}

    def stub_call(name, policy):
        if policy.get("compiler_runtime") == "msvc_memset":
            # Compiler-emitted CRT call replacing an inline fill. This is not
            # a gameplay service boundary. The installed i386 CRT memset.asm
            # supplies the byte-fill / original-destination return contract.
            require(not native and policy["symbols"] == ["_memset"]
                    and policy["args"] == ["u32", "u32", "u32"]
                    and not policy.get("pop", 0), "Unsupported memset boundary")
            esp = reg("esp")
            check_access(esp, 16, False)
            ret, destination, fill, count = struct.unpack("<IIII", read(esp, 16))
            require(count <= MAX_REGION_BYTES, "Compiler fill exceeds fixture budget")
            if count:
                check_access(destination, count, True)
                machine.mem_write(destination, bytes([fill & 255]) * count)
            compiler_checks.append({"check": "msvc_memset", "destination": destination,
                                    "fill": fill & 255, "count": count})
            set_reg("eax", destination)
            set_reg("ecx", 0x87654321)
            set_reg("edx", 0xabcdef01)
            set_reg("esp", esp + 4)
            set_reg("eip", ret)
            return
        if policy.get("compiler_runtime") == "msvc_security_cookie":
            # /GS is enabled as in the modern port. This is compiler scaffolding,
            # not a native gameplay callee. Validate, record separately, then RET.
            require(policy["symbols"] == ["@__security_check_cookie@4"] and policy["args"] == ["ecx"]
                    and not policy.get("pop", 0), "Unsupported compiler runtime boundary")
            cookie = integer(policy["cookie"], variables)
            check_access(cookie, 4, False)
            expected = int.from_bytes(read(cookie, 4), "little")
            compiler_checks.append({"check": "msvc_security_cookie", "actual": reg("ecx"), "expected": expected})
            if native or reg("ecx") != expected:
                raise OutsideFixture("security_cookie_failure")
            esp = reg("esp")
            check_access(esp, 4, False)
            ret = int.from_bytes(read(esp, 4), "little")
            set_reg("esp", esp + 4)
            set_reg("eip", ret)
            return
        require("compiler_runtime" not in policy, "Unknown compiler runtime boundary")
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
            observed_address = address
            for key, extent in policy.get("stack_scratch", {}).items():
                index = int(key)
                if inside(address, len(payload), arguments[index], integer(extent)):
                    observed_address = {"scratch_argument": index, "offset": address - arguments[index]}
                    break
            writes.append({"va": observed_address, "bytes": payload.hex()})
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
        boundary = getattr(code,"stub_aliases",{}).get(address,address) if not native else address
        if boundary in stubs:
            stub_call(*stubs[boundary])
            return
        if not any(inside(address, size, va, extent) for va, extent in valid_code):
            raise OutsideFixture("unexpected_execution", address=address)
        if started and address in targets_by_va:
            name = targets_by_va[address]
            if name not in helpers:
                raise OutsideFixture("untraced_callee", callee=name, address=address)
            policy = helpers[name]
            if policy.get("internal", False):
                return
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
            "state_transitions": transitions, "compiler_checks": compiler_checks, "scratch_addresses": scratch_addresses}, final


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


def run(selector, fixture, scratch, original_root, compiler="vc5", override_items=()):
    if compiler == "both":
        reports = {}
        for mode in ("vc5", "modern-msvc"):
            child = scratch / mode
            child.mkdir(parents=True, exist_ok=True)
            attempts = []
            token = COMPILE_ATTEMPTS.set(attempts)
            try:
                reports[mode] = run(selector, fixture, child, original_root, mode, override_items)
            except (ValueError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as error:
                reports[mode] = {"error": str(error), "first_divergence": {"kind": "build_or_fixture_error"},
                                 "passed": 0, "cases_run": 0}
            finally:
                COMPILE_ATTEMPTS.reset(token)
            reports[mode]["compile_attempts"] = attempts
            reports[mode]["compiler_calls"] = len(attempts)
        return {"schema": 1, "kind": "dual_compiler_bounded_function_differential",
                "selector": selector, "compilers": reports,
                "compiler_calls": sum(r.get("compiler_calls", 0) for r in reports.values()),
                "passed": sum(r["passed"] for r in reports.values()),
                "cases_run": sum(r["cases_run"] for r in reports.values()),
                "first_divergence": next(({"compiler": mode, **r["first_divergence"]}
                                          for mode, r in reports.items() if r["first_divergence"]), None),
                "limit": "Each compiler is independently compared with the pinned original; finite fixture domains only."}
    recovery = ROOT / "recovery.json"
    recovery_bytes, fixture_bytes = recovery.read_bytes(), fixture.read_bytes()
    spec = expand_scaffolding(json.loads(fixture_bytes))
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
    support = ["scripts/coff.py", "scripts/env.py", "scripts/match.py", "scripts/pe.py", "scripts/fixture_scaffolding.py",
               "renderer_contract/tests/oracle_common.py", "toolchains/manifest.json"]
    pins = {ROOT / path: file_digest(ROOT / path) for path in support}
    pins.update({recovery: digest(recovery_bytes), fixture: digest(fixture_bytes),
                 oracle: expected_hash, Path(__file__).resolve(): file_digest(Path(__file__)),
                 Path(runtime["native_dll_path"]): runtime["native_dll_sha256"]})
    require(compiler in ("vc5", "modern-msvc", "modern-mingw"), "Unknown compiler mode")
    toolchain_id = (modern_toolchain(pins) if compiler == "modern-msvc" else
                    mingw_toolchain(pins) if compiler == "modern-mingw" else verify_toolchain(DEFAULT_TOOLCHAIN))
    overrides = source_overrides(override_items, rows)
    regions = region_inputs(spec["regions"], pe, original_root, pins)
    constants = {key: integer(value) for key, value in spec.get("constants", {}).items()}
    require(not (regions.keys() & constants.keys()), "Duplicate region/constant name")
    constants.update({name: row["va"] for name, row in regions.items()})
    stubs, bindings = {}, {symbol: integer(value, constants) for symbol, value in spec.get("bindings", {}).items()}
    for symbol, address in bindings.items():
        require(any(inside(address, 1, r["va"], r["size"]) for r in regions.values()),
                f"{symbol}: data binding is outside declared regions")
    for name, policy in spec.get("stubs", {}).items():
        if policy.get("recording_observe_all"):
            policy["observe"] = list(regions)
        if compiler == "modern-msvc" and policy.get("compiler_runtime") == "msvc_memset":
            require(file_digest(MSVC_MEMSET_CONTRACT) == MSVC_MEMSET_CONTRACT_SHA256,
                    "Installed i386 CRT memset contract changed")
            pins[MSVC_MEMSET_CONTRACT] = MSVC_MEMSET_CONTRACT_SHA256
        require(("va" in policy) != ("rva" in policy), f"{name}: specify one stub address")
        address = pe.image_base + integer(policy["rva"]) if "rva" in policy else integer(policy["va"])
        if name in spec.get("fixture_scaffolding", {}).get("recording_hooks", {}):
            policy["recording_target"] = address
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
        kind = policy.get("kind")
        require(kind in (None, "cdecl_variadic"), f"{name}: unsupported recording hook kind {kind!r}")
        if kind == "cdecl_variadic":
            require(policy["args"] and all(arg in WIDTHS for arg in policy["args"])
                    and type(policy.get("format_arg")) is int
                    and 0 <= policy["format_arg"] < len(policy["args"])
                    and policy["args"][policy["format_arg"]] == "u32"
                    and integer(policy.get("pop", 0)) == 0,
                    f"{name}: invalid cdecl variadic signature")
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
    code, builds = candidate_code(rows, bindings, scratch, pins, toolchain_id, compiler, overrides)
    for address, data in [*getattr(code, "mapped_code", code).values(), *getattr(code, "readonly", {}).values()]:
        require(not overlaps((address, align(len(data))), (pe.image_base, align(len(image))))
                and all(not overlaps((address, align(len(data))), (r["va"], r["size"])) for r in regions.values())
                and all(not inside(p, 1, address, align(len(data))) for p in stubs),
                "Candidate contribution mapping conflicts with fixture")
    for section_name, (va, payload) in getattr(code,"writable",{}).items():
        require(spec.get("compiler_data_regions",False), "Declare compiler_data_regions to permit mutable GCC storage")
        name = "compiler:" + section_name
        require(name not in regions and all(not overlaps((va,len(payload)),(r["va"],r["size"])) for r in regions.values()), "Compiler data region collision")
        regions[name] = {"va":va,"size":len(payload),"kind":"global","initial":{"hex":payload.hex()},
                         "initial_sha256":digest(payload),"data":payload,"writable":True,"trace_writes":False,"writes":[]}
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
                       "support_sha256": {path: pins[ROOT / path] for path in support},
                       "input_sha256": {str(path): value for path, value in pins.items()}},
        "builds": builds, "compiler_calls": len(builds),
        "compiler_readonly": {name: {"va": va, "size": len(data), "sha256": digest(data)}
                              for name, (va, data) in getattr(code, "readonly", {}).items()},
        "compiler_blocked_sections": getattr(code, "blocked_sections", []),
        "compiler_clones": getattr(code,"clones",{}),
        "compiler_unbound_externals": getattr(code,"unbound_externals",{}),
        "compiler_mapped_code": {name:{"va":va,"size":len(data),"sha256":digest(data)} for name,(va,data) in getattr(code,"mapped_code",{}).items()},
        "functions": [{k: row[k] for k in ("id", "status", "rva", "size", "source", "symbol", "flags")} |
                      {"native_extent_sha256": digest(pe.read_rva(integer(row["rva"]), integer(row["size"]))),
                       "candidate_va": code[row["id"]][0], "candidate_size": len(code[row["id"]][1]),
                       "candidate_sha256": digest(code[row["id"]][1])} for row in rows],
        "regions": {name: {k: v for k, v in row.items() if k != "data"} for name, row in regions.items()},
        "entry_defaults": {"registers": ENTRY_REGS, "stack_va": STACK, "stack_size": STACK_SIZE,
                           "esp": SP, "return_sentinel": STOP, "stack_fill": 0},
        "fixture_scaffolding": spec.get("fixture_scaffolding", {}),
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
    parser.add_argument("--compiler", choices=("vc5", "modern-msvc", "modern-mingw", "both"), default="vc5")
    parser.add_argument("--source-override", action="append", default=[], metavar="CANONICAL=WORK_FILE",
                        help="Compile a work/ unit in the canonical include context; both inputs are pinned")
    args = parser.parse_args()
    output = args.output.resolve()
    fixture = args.fixture.resolve()
    if not output.is_relative_to(ROOT / "work") or output == fixture:
        parser.error("Choose a separate receipt under work/")
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="differential-", dir=output.parent) as temp:
            scratch = Path(temp)
            report = run(args.selector, fixture, scratch, args.original_root.resolve(), args.compiler, args.source_override)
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
