"""Build the diagnostic-only trap object from an actual MSVC all-object link log."""

import argparse
import json
import re
import struct
import subprocess
from collections import defaultdict
from pathlib import Path


DATA_PREFIX = 4096
DATA_TRAILING = 65536
STATUS_BASE = 0xE1010000


def archive_objects(path):
    raw = memoryview(path.read_bytes())
    if bytes(raw[:8]) != b"!<arch>\n":
        raise ValueError(f"not an x86 COFF archive: {path}")
    pos = 8
    while pos < len(raw):
        name, size, marker = bytes(raw[pos:pos + 16]).strip(), int(bytes(raw[pos + 48:pos + 58])), raw[pos + 58:pos + 60]
        if bytes(marker) != b"`\n" or pos + 60 + size > len(raw):
            raise ValueError(f"invalid archive member at {pos}")
        if name not in (b"/", b"//"):
            yield raw[pos + 60:pos + 60 + size]
        pos += 60 + size + size % 2


def symbol_types(path):
    kinds = defaultdict(set)
    functions = set()
    common_data = defaultdict(set)
    for data in archive_objects(path):
        machine, section_count, _, sym_at, count, optional, _ = struct.unpack_from("<HHIIIHH", data)
        if machine != 0x14C or optional:
            raise ValueError("expected ordinary i386 COFF archive members")
        strings = bytes(data[sym_at + count * 18:])
        names = {}
        index = 0
        while index < count:
            name, value, section, typ, storage, aux = struct.unpack_from("<8sIhHBB", data, sym_at + 18 * index)
            if storage == 2 and (section == 0 or section > 0 and typ & 0x20):
                if name.startswith(b"\0" * 4):
                    offset = struct.unpack_from("<I", name, 4)[0]
                    name = strings[offset:strings.index(b"\0", offset)]
                name = name.rstrip(b"\0").decode("ascii")
                if section > 0:
                    functions.add(name)
                elif value:
                    common_data[name].add(value)
                else:
                    names[index] = name
                if section == 0 and not value and typ & 0x20:
                    kinds[name].add("COFF function type")
            index += 1 + aux
        for sec in range(section_count):
            offset = 20 + 40 * sec
            reloc_at = struct.unpack_from("<I", data, offset + 24)[0]
            reloc_count = struct.unpack_from("<H", data, offset + 32)[0]
            for ri in range(reloc_count):
                _, target, typ = struct.unpack_from("<IIH", data, reloc_at + ri * 10)
                if typ == 0x14 and target in names:
                    kinds[names[target]].add("i386 REL32")
    return kinds, functions, common_data


def link_names(log):
    text = log.read_text(encoding="utf-8", errors="replace")
    names = set()
    for line in text.splitlines():
        if line.startswith(" ") or not re.search(r"error LNK20(?:01|19): unresolved external symbol ", line):
            continue
        name = line.partition("unresolved external symbol ")[2].split(" referenced in function ")[0].split(" [")[0]
        if name.startswith('"'):
            name = name.rsplit(" (", 1)[-1].removesuffix(")")
        if not re.fullmatch(r"[_?@A-Za-z0-9.$]+", name):
            raise ValueError(f"unsupported linker spelling {name!r}")
        names.add(name)
    counts = re.findall(r"LNK1120: (\d+) unresolved externals?", text)
    if not names and not counts and "error LNK" not in text and re.search(r"link_audit\.vcxproj -> .*\.dll", text):
        return []  # the audited link succeeded: no unresolved symbol remains
    if not counts or len(names) != int(counts[-1]) or "error LNK2005" in text:
        raise ValueError("expected one complete, duplicate-free diagnostic link failure")
    return sorted(names)


def main(args):
    types, providers, common_data = symbol_types(args.archive)
    historical = json.loads(args.kinds.read_bytes())["unresolved"] if args.kinds else []
    known_functions = {row["name"] for row in historical if row["kind"] == "function"}
    known_data = {row["name"] for row in historical if row["kind"] == "data"}
    inventory = []
    code = [".text"]
    data = [".bss", f".balign {DATA_PREFIX}", ".globl _eng1_gap_data_begin", "_eng1_gap_data_begin:"]
    c_rows = []
    names = link_names(args.log)
    bindings = json.loads(args.bindings.read_bytes()) if args.bindings else {}
    if set(bindings) - set(names):
        raise ValueError("a diagnostic binding names a symbol already resolved by the audited link")
    for index, name in enumerate(names, 1):
        evidence = sorted(types.get(name, ()))
        if not evidence and name in known_functions:
            evidence.append("L1 function inventory")
        if evidence and name in known_data and "COFF function type" not in evidence:
            raise ValueError(f"review conflicting data/function evidence for {name}")
        if args.require_data_rvas and not evidence:
            raise ValueError(f"verified data bridge: unresolved data {name}; an original RVA and image binding are required")
        if name in bindings:
            binding = bindings[name]
            provider = binding["provider"]
            kind = "function" if evidence else "data"
            if kind == "function":
                compatible = provider in providers
            else:
                compatible = common_data.get(provider) == {binding.get("bytes")}
            if not compatible or not binding["evidence"].strip():
                raise ValueError(f"diagnostic binding {name} needs a compiled {kind} provider and matching evidence")
            inventory.append({"name": name, **binding, "kind": f"resolved {kind}"})
            continue
        if evidence:
            code += [f'.globl "{name}"', f'.def "{name}"; .scl 2; .type 32; .endef', f'"{name}":',
                     f"pushl ${index}", "call _eng1_gap_abort_function", "int3"]
            kind = "function"
        else:
            data += [f".space {DATA_PREFIX}", f'.globl "{name}"', f'"{name}":', f".space {DATA_TRAILING}"]
            kind = "data"
            evidence.append("L1 data inventory" if name in known_data else "untyped COFF external without a REL32 use")
        c_rows.append(f'{{"{name}", {index}, {str(kind == "data").lower()}}},')
        inventory.append({"name": name, "kind": kind, "status": STATUS_BASE + index, "evidence": evidence})
    data += [".globl _eng1_gap_data_end", "_eng1_gap_data_end:"]
    args.output.mkdir(parents=True, exist_ok=True)
    asm = args.output / "eng1_gaps.s"
    asm.write_text("\n".join(code + data) + "\n", encoding="ascii")
    subprocess.run([args.assembler, "--32", "-o", args.output / "eng1_gaps.obj", asm], check=True)
    if not c_rows:  # C needs a nonempty initializer; the macro makes GAP_COUNT exclude the sentinel
        c_rows = ["#define HERCULES_ENG1_GAPS_EMPTY 1", "{NULL, 0, false}"]
    (args.output / "eng1_gaps.inc").write_text("\n".join(c_rows) + "\n", encoding="ascii")
    (args.output / "eng1_gap_inventory.json").write_text(json.dumps(inventory, indent=2) + "\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("log", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("assembler")
    parser.add_argument("--kinds", type=Path, help="L1 COFF kind receipt for address-only references")
    parser.add_argument("--bindings", type=Path, help="reviewed aliases for a deeper diagnostic run")
    parser.add_argument("--require-data-rvas", action="store_true",
                        help="Forbid synthetic gap data when using the verified data bridge")
    main(parser.parse_args())
