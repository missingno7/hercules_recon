#!/usr/bin/env python3
"""Build Ghidra seed JSON files for reviewed Hercules PE names.

Usage: python make_dll_seeds.py [--root REPO] [--out DIR]
The default output directory is this script's directory.
"""
import argparse
import hashlib
import json
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path

MODULES = ("HERCULES.EXE", "TITLE.DLL", "ENG1.DLL", "ENG3.DLL")
ACCEPTED = {"FUNCTION_MATCH", "FUNCTION_MATCH_RELOCATED", "LINKED_MATCH"}
MECHANICAL = re.compile(r"^(?:title|g)_[0-9a-f]{1,5}$", re.I)


def pe_info(path):
    raw = path.read_bytes()
    peoff = struct.unpack_from("<I", raw, 0x3c)[0]
    if raw[peoff:peoff + 4] != b"PE\0\0":
        raise ValueError(f"not a PE file: {path}")
    nsec = struct.unpack_from("<H", raw, peoff + 6)[0]
    opt_size = struct.unpack_from("<H", raw, peoff + 20)[0]
    opt = peoff + 24
    magic = struct.unpack_from("<H", raw, opt)[0]
    if magic == 0x10b:
        image_base = struct.unpack_from("<I", raw, opt + 28)[0]
    elif magic == 0x20b:
        image_base = struct.unpack_from("<Q", raw, opt + 24)[0]
    else:
        raise ValueError(f"unknown PE optional header: {magic:#x}")
    sec0 = opt + opt_size
    sections = []
    for i in range(nsec):
        entry = sec0 + i * 40
        name = raw[entry:entry + 8].split(b"\0", 1)[0].decode("ascii", "replace")
        vsize, rva = struct.unpack_from("<II", raw, entry + 8)
        chars = struct.unpack_from("<I", raw, entry + 36)[0]
        sections.append({"name": name, "rva": rva, "vsize": vsize, "chars": chars})
    return raw, image_base, sections


def section_for(sections, rva):
    for s in sections:
        if s["rva"] <= rva < s["rva"] + s["vsize"]:
            return s
    return None


def canonical_symbol(symbol):
    return symbol[1:] if symbol.startswith("_") else symbol


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, help="repository root (auto-detected by recovery.json)")
    ap.add_argument("--out", type=Path, help="output directory (default: work/rea_dll_seeds)")
    args = ap.parse_args()
    if args.root:
        root = args.root.resolve()
    else:
        root = next((p for p in Path(__file__).resolve().parents if (p / "recovery.json").is_file()), None)
        if root is None:
            raise SystemExit("cannot locate repository root; pass --root")
    out = (args.out or (root / "work/rea_dll_seeds")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    recovery_path = root / "recovery.json"
    recovery = json.loads(recovery_path.read_text(encoding="utf-8"))
    rows_by_module = {m: [] for m in MODULES}
    for row in recovery["functions"]:
        module = Path(row["target"]).name.upper()
        if module in rows_by_module:
            rows_by_module[module].append(row)

    # The diagnostic table is intentionally read from its output files. It supplies
    # direct symbol/address pairs, while recovery status determines acceptance.
    sym_tables = {}
    for module in MODULES:
        stem = module.split(".", 1)[0].lower()
        candidate = out / f"symbol_table_{stem}.json"
        if not candidate.exists():
            fallback = root / "work" / "symbol_table" / f"{module.lower()}.json"
            candidate = fallback if fallback.exists() else None
        if candidate:
            sym_tables[module] = json.loads(candidate.read_text(encoding="utf-8"))["table"]
        else:
            sys.path.insert(0, str(root / "scripts"))
            from symbol_table import build as build_symbol_table
            evidence = build_symbol_table(module)
            evidence_path = out / f"symbol_table_{stem}.json"
            evidence_path.write_text(json.dumps(evidence, indent=1) + "\n", encoding="utf-8")
            sym_tables[module] = evidence["table"]

    consistency_path = root / "work/consistency/report.json"
    consistency = json.loads(consistency_path.read_text(encoding="utf-8")) if consistency_path.exists() else {}
    binding_conflict_names = set()
    for key in consistency.get("accepted_binding_conflicts", {}):
        binding_conflict_names.add(key.split(" | ", 1)[-1])

    report = {"schema": "hercules-ghidra-seeds-v1", "recovery_sha256": hashlib.sha256(recovery_path.read_bytes()).hexdigest(), "modules": {}}
    for module in MODULES:
        image_path = root / "assets/pc/HERCULES" / module
        image, base, sections = pe_info(image_path)
        candidates = []
        for row in rows_by_module[module]:
            rva = int(row["rva"], 16)
            name = canonical_symbol(row["symbol"])
            candidates.append({"rva": rva, "va": base + rva, "name": name,
                               "kind": "function", "classification": "mechanical" if MECHANICAL.match(name) else "semantic",
                               "id": row["id"], "status": row["status"], "source": row.get("source", "")})

        data_skips = defaultdict(list)
        binding_collisions = []
        table = sym_tables.get(module, {})
        addresses_by_name = defaultdict(set)
        names_by_address = defaultdict(set)
        for addr, names in table.items():
            for name in names:
                addresses_by_name[name].add(int(addr, 16))
                names_by_address[int(addr, 16)].add(name)
        for row in rows_by_module[module]:
            if row["status"] not in ACCEPTED:
                continue
            for symbol in row.get("link_symbols", {}):
                addrset = addresses_by_name.get(symbol, set())
                if symbol in binding_conflict_names:
                    data_skips["consistency binding conflict"].append(symbol)
                    binding_collisions.append({"kind": "accepted binding conflict in consistency report", "name": symbol})
                    continue
                if len(addrset) != 1:
                    data_skips["symbol table lacks one direct address"].append(symbol)
                    if len(addrset) > 1:
                        binding_collisions.append({"kind": "accepted symbol maps to multiple addresses", "name": symbol,
                                                   "addresses": sorted(hex(a) for a in addrset)})
                    continue
                rva = next(iter(addrset))
                sec = section_for(sections, rva)
                if sec is None or sec["chars"] & 0x20000000:
                    continue
                if len(names_by_address[rva]) != 1:
                    data_skips["multiple names share data address"].append(symbol)
                    binding_collisions.append({"kind": "multiple accepted binding names share data address",
                                               "rva": hex(rva), "names": sorted(names_by_address[rva])})
                    continue
                name = canonical_symbol(symbol)
                candidates.append({"rva": rva, "va": base + rva, "name": name,
                                   "kind": "data", "classification": "mechanical" if MECHANICAL.match(name) else "semantic",
                                   "id": row["id"], "status": row["status"], "source": row.get("source", "")})

        by_va, by_name = defaultdict(list), defaultdict(list)
        for item in candidates:
            by_va[item["va"]].append(item)
            by_name[item["name"]].append(item)
        conflicts = list(binding_collisions)
        excluded = set()
        for va, group in by_va.items():
            distinct = {g["name"] for g in group}
            if len(distinct) > 1:
                conflicts.append({"kind": "multiple names at address", "va": hex(va), "names": sorted(distinct),
                                  "rows": sorted({g["id"] for g in group})})
                excluded.update(id(g) for g in group)
        for name, group in by_name.items():
            distinct = {g["va"] for g in group}
            if len(distinct) > 1:
                conflicts.append({"kind": "one name at multiple addresses", "name": name,
                                  "addresses": sorted(hex(a) for a in distinct),
                                  "rows": sorted({g["id"] for g in group})})
                excluded.update(id(g) for g in group)
        conflicts = list({json.dumps(item, sort_keys=True): item for item in conflicts}.values())
        # Collapse exact repeats (same reviewed symbol and address) to one Ghidra label.
        labels, seen = [], set()
        for item in candidates:
            if id(item) in excluded:
                continue
            key = (item["va"], item["name"])
            if key in seen:
                continue
            seen.add(key)
            labels.append(item)
        labels.sort(key=lambda x: (x["va"], x["name"]))
        seed = {"schema": "hercules-ghidra-seeds-v1", "module": module,
                "image_base": hex(base), "image_sha256": hashlib.sha256(image).hexdigest(),
                "labels": labels}
        (out / f"{module.lower().replace('.', '_')}.json").write_text(json.dumps(seed, indent=2) + "\n", encoding="utf-8")
        report["modules"][module] = {
            "image_base": hex(base), "image_sha256": seed["image_sha256"],
            "recovery_rows": len(rows_by_module[module]), "recovery_labels_before_collisions": sum(1 for c in candidates if c["kind"] == "function"),
            "labels_written": len(labels), "function_labels": sum(x["kind"] == "function" for x in labels),
            "data_labels": sum(x["kind"] == "data" for x in labels),
            "mechanical_labels": sum(x["classification"] == "mechanical" for x in labels),
            "semantic_labels": sum(x["classification"] == "semantic" for x in labels),
            "collisions": conflicts,
            "data_skips": {k: sorted(set(v)) for k, v in data_skips.items()},
            "seed_file": f"{module.lower().replace('.', '_')}.json"}
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for module, data in report["modules"].items():
        print(f"{module}: {data['labels_written']} labels ({data['function_labels']} functions, {data['data_labels']} data), {len(data['collisions'])} collision groups")


if __name__ == "__main__":
    main()
