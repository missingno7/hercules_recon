"""Planning-only instruction difference classifier for reconstructed functions.

This tool freshly compiles each recorded source/profile group once, compares
complete /Gy COFF contributions with their native spans, and reports
instruction-level differences. It never updates recovery state or proves
function identity.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import re
from struct import unpack_from

from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_AC_READ, CS_AC_WRITE, CS_GRP_JUMP, CS_GRP_RET
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from env import ROOT
from coff import COFF
from match import DEFAULT_TOOLCHAIN, compile_source
from pe import PE
from cv4_sizes import C11, records as _cv_records, type_sizes as _cv_type_sizes
from tu_artifacts import build_bundle, diagnostic_get, diagnostic_put, typed_obligation


RELOC_WIDTH = {
    0x0001: 2,   # DIR16
    0x0002: 2,   # REL16
    0x0006: 4,   # DIR32
    0x0007: 4,   # DIR32NB
    0x000A: 2,   # SECTION
    0x000B: 4,   # SECREL
    0x000C: 4,   # TOKEN
    0x000D: 1,   # SECREL7
    0x0014: 4,   # REL32
}
STACK_BASES = {"esp", "ebp"}
ALLOCATOR_CLASSES = {"register only", "stack-offset only"}
REAL_CLASSES = {"immediate only", "branch-target only", "different mnemonic/opcode", "unaligned"}


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fmt_offset(value: int | None) -> str | None:
    return None if value is None else f"0x{value:x}"


def _insn_text(insn) -> str:
    return insn.mnemonic + (" " + insn.op_str if insn.op_str else "")


def _relocation_ranges(relocations):
    return [(int(r["offset"]), int(r["offset"]) + RELOC_WIDTH.get(int(r["type"]), 4), r)
            for r in relocations]


def _decode(data: bytes, base: int, relocations=()):
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    reloc_ranges = _relocation_ranges(relocations)
    result = []
    consumed = 0
    for insn in md.disasm(data, base):
        offset = insn.address - base
        item = {
            "insn": insn,
            "offset": offset,
            "size": insn.size,
            "bytes": bytes(insn.bytes),
            "text": _insn_text(insn),
            "relocation_ranges": [
                {"offset": lo, "size": hi - lo, "symbol": r["symbol"], "type": r["type"]}
                for lo, hi, r in reloc_ranges
                if lo < offset + insn.size and offset < hi
            ],
        }
        item["key"] = _alignment_key(item)
        result.append(item)
        consumed = offset + insn.size
    return result, data[consumed:]


def _alignment_key(item):
    """Instruction mnemonic and operand shape, with allocation/value fields masked."""
    insn = item["insn"]
    operands = []
    is_direct_branch = insn.mnemonic in {
        "call", "jmp", "ja", "jae", "jb", "jbe", "jc", "jcxz", "je", "jecxz",
        "jg", "jge", "jl", "jle", "jna", "jnae", "jnb", "jnbe", "jnc", "jne",
        "jng", "jnge", "jnl", "jnle", "jno", "jnp", "jns", "jnz", "jo", "jp",
        "jpe", "jpo", "js", "jz", "loop", "loope", "loopne", "loopnz", "loopz",
    }
    for op in insn.operands:
        if op.type == X86_OP_REG:
            operands.append(("reg", op.size))
        elif op.type == X86_OP_IMM:
            operands.append(("branch-target" if is_direct_branch else "imm", op.size))
        elif op.type == X86_OP_MEM:
            base = insn.reg_name(op.mem.base) if op.mem.base else ""
            index = insn.reg_name(op.mem.index) if op.mem.index else ""
            if base in STACK_BASES:
                disp_shape = "stack-offset"
            else:
                # Displacements are value fields, not operand structure. Keeping
                # their value out of alignment lets us classify them after pairing.
                disp_shape = "disp"
            operands.append(("mem", op.size, bool(base), bool(index), op.mem.scale,
                             bool(op.mem.segment), disp_shape))
        else:
            operands.append(("other", op.size, op.type))
    return insn.mnemonic, tuple(operands)


def _operand_registers(insn):
    """Yield register locations and names in stable operand order."""
    result = []
    for index, op in enumerate(insn.operands):
        if op.type == X86_OP_REG:
            result.append(((index, "reg"), insn.reg_name(op.reg)))
        elif op.type == X86_OP_MEM:
            for field, value in (("base", op.mem.base), ("index", op.mem.index),
                                 ("segment", op.mem.segment)):
                if value:
                    result.append(((index, field), insn.reg_name(value)))
    return result


def _target_offset(item, base):
    insn = item["insn"]
    if not insn.operands or insn.operands[0].type != X86_OP_IMM:
        return None
    return int(insn.operands[0].imm) - base


def _target_index(target, instructions):
    if target is None:
        return None
    for index, item in enumerate(instructions):
        if item["offset"] == target:
            return index
    return None


def _relocation_covers_byte(item, compiled_offset, byte_index):
    absolute = compiled_offset + byte_index
    return any(row["offset"] <= absolute < row["offset"] + row["size"]
               for row in item["relocation_ranges"])


def _pair_class(native, ours, native_base, ours_base, native_instructions,
                ours_instructions, native_to_ours):
    ni, oi = native["insn"], ours["insn"]

    # COFF relocation fields can encode an immediate, moffs address, memory
    # displacement, or relative branch field. Decide from byte coverage before
    # Capstone operand form checks so equivalent encodings are treated alike.
    limit = max(len(native["bytes"]), len(ours["bytes"]))
    changed_bytes = [i for i in range(limit)
                     if (native["bytes"][i] if i < len(native["bytes"]) else None) !=
                     (ours["bytes"][i] if i < len(ours["bytes"]) else None)]
    if (changed_bytes and all(i < len(ours["bytes"])
                              and _relocation_covers_byte(ours, ours["offset"], i)
                              for i in changed_bytes)):
        return "relocation-operand only", []

    if ni.mnemonic != oi.mnemonic:
        return "different mnemonic/opcode", []

    # First identify field differences, retaining enough detail to build maps.
    differences = set()
    register_pairs = []
    slot_pairs = []
    equivalent_branch_ranges = []
    if len(ni.operands) != len(oi.operands):
        return "different mnemonic/opcode", []

    branch_changed = False
    for index, (nop, oop) in enumerate(zip(ni.operands, oi.operands)):
        if nop.type != oop.type or nop.size != oop.size:
            return "different mnemonic/opcode", []
        if nop.type == X86_OP_REG:
            nr, or_ = ni.reg_name(nop.reg), oi.reg_name(oop.reg)
            if nr != or_:
                differences.add("register")
                register_pairs.append((nr, or_))
        elif nop.type == X86_OP_MEM:
            nfields = (nop.mem.scale, bool(nop.mem.segment))
            ofields = (oop.mem.scale, bool(oop.mem.segment))
            if nfields != ofields:
                return "different mnemonic/opcode", []
            nb = ni.reg_name(nop.mem.base) if nop.mem.base else ""
            ob = oi.reg_name(oop.mem.base) if oop.mem.base else ""
            nx = ni.reg_name(nop.mem.index) if nop.mem.index else ""
            ox = oi.reg_name(oop.mem.index) if oop.mem.index else ""
            ns = ni.reg_name(nop.mem.segment) if nop.mem.segment else ""
            os_ = oi.reg_name(oop.mem.segment) if oop.mem.segment else ""
            for nreg, oreg in ((nb, ob), (nx, ox), (ns, os_)):
                if nreg != oreg:
                    differences.add("register")
                    if nreg and oreg:
                        register_pairs.append((nreg, oreg))
            if nop.mem.disp != oop.mem.disp:
                if nb in STACK_BASES or ob in STACK_BASES:
                    differences.add("stack")
                    if nb == ob == "esp":
                        slot_pairs.append((int(nop.mem.disp), int(oop.mem.disp)))
                else:
                    # The listed classes have no separate non-stack displacement
                    # bucket; this is an encoded value-only operand difference.
                    differences.add("immediate")
        elif nop.type == X86_OP_IMM:
            if int(nop.imm) != int(oop.imm):
                direct_branch = ni.mnemonic in {
                    "call", "jmp", "ja", "jae", "jb", "jbe", "jc", "jcxz", "je", "jecxz",
                    "jg", "jge", "jl", "jle", "jna", "jnae", "jnb", "jnbe", "jnc", "jne",
                    "jng", "jnge", "jnl", "jnle", "jno", "jnp", "jns", "jnz", "jo", "jp",
                    "jpe", "jpo", "js", "jz", "loop", "loope", "loopne", "loopnz", "loopz",
                }
                if direct_branch and index == 0:
                    nt = _target_offset(native, native_base)
                    ot = _target_offset(ours, ours_base)
                    nti = _target_index(nt, native_instructions)
                    oti = _target_index(ot, ours_instructions)
                    if nti is not None and oti is not None and native_to_ours.get(nti) == oti:
                        encoding = oi.encoding
                        if encoding.imm_size:
                            equivalent_branch_ranges.append(
                                (encoding.imm_offset, encoding.imm_offset + encoding.imm_size))
                        continue
                    branch_changed = True
                    differences.add("branch")
                else:
                    differences.add("immediate")

    if not differences:
        # Equivalent decoded instructions can use distinct encodings. Preserve
        # unexplained residue as an opcode difference. A relative branch whose
        # target is the same aligned instruction is semantically identical.
        if native["bytes"] != ours["bytes"]:
            changed = {i for i, (nb, ob) in enumerate(zip(native["bytes"], ours["bytes"])) if nb != ob}
            if not (len(native["bytes"]) == len(ours["bytes"]) and equivalent_branch_ranges and
                    all(any(lo <= i < hi for lo, hi in equivalent_branch_ranges) for i in changed)):
                return "different mnemonic/opcode", []
        return "identical", []
    if differences == {"register"}:
        return "register only", register_pairs
    if differences == {"stack"}:
        return "stack-offset only", slot_pairs
    if differences == {"immediate"}:
        return "immediate only", []
    if differences == {"branch"}:
        return "branch-target only", []
    return "different mnemonic/opcode", []


def _entry(native, ours, cls, moved=False, map_pairs=()):
    return {
        "class": cls,
        "native_offset": None if native is None else _fmt_offset(native["offset"]),
        "compiled_offset": None if ours is None else _fmt_offset(ours["offset"]),
        "native_instruction": None if native is None else native["text"],
        "compiled_instruction": None if ours is None else ours["text"],
        "native_bytes": None if native is None else native["bytes"].hex(),
        "compiled_bytes": None if ours is None else ours["bytes"].hex(),
        "moved": bool(moved),
        "map_pairs": list(map_pairs),
    }


def _first_real_difference(listing, reordered):
    return next((row for row in listing
                 if row["class"] in REAL_CLASSES or
                 (reordered and row["moved"] and row["class"] != "relocation-operand only")), None)


def align_and_classify(native_bytes: bytes, compiled_bytes: bytes, *, native_base=0,
                       compiled_base=0, relocations=()):
    """Return an instruction alignment and summary for synthetic or real bytes."""
    native, native_tail = _decode(native_bytes, native_base)
    ours, ours_tail = _decode(compiled_bytes, compiled_base, relocations)
    nkeys = [item["key"] for item in native]
    okeys = [item["key"] for item in ours]
    matcher = difflib.SequenceMatcher(None, nkeys, okeys, autojunk=False)
    pairs = []
    unmatched_native, unmatched_ours = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            pairs.extend((i, j, False) for i, j in zip(range(i1, i2), range(j1, j2)))
        elif tag == "replace":
            count = min(i2 - i1, j2 - j1)
            pairs.extend((i1 + k, j1 + k, False) for k in range(count))
            unmatched_native.extend(range(i1 + count, i2))
            unmatched_ours.extend(range(j1 + count, j2))
        elif tag == "delete":
            unmatched_native.extend(range(i1, i2))
        elif tag == "insert":
            unmatched_ours.extend(range(j1, j2))

    # Pair instructions displaced by code motion using their masked signature.
    # Sorting within each signature preserves duplicate occurrence order.
    n_by_key, o_by_key = defaultdict(list), defaultdict(list)
    for i in unmatched_native:
        n_by_key[nkeys[i]].append(i)
    for j in unmatched_ours:
        o_by_key[okeys[j]].append(j)
    moved_native, moved_ours = set(), set()
    for key in n_by_key.keys() & o_by_key.keys():
        left, right = n_by_key[key], o_by_key[key]
        for i, j in zip(left, right):
            pairs.append((i, j, True))
            moved_native.add(i)
            moved_ours.add(j)

    unmatched_native = [i for i in unmatched_native if i not in moved_native]
    unmatched_ours = [j for j in unmatched_ours if j not in moved_ours]
    # Remaining slots in a SequenceMatcher replace region have already been
    # paired positionally. True residuals are insertions/deletions.
    pairs.sort(key=lambda p: (p[0], p[1]))
    native_to_ours = {i: j for i, j, _ in pairs}

    listing = []
    register_pairs, slot_pairs = [], []
    for i, j, moved in pairs:
        cls, maps = _pair_class(native[i], ours[j], native_base, compiled_base,
                                native, ours, native_to_ours)
        listing.append(_entry(native[i], ours[j], cls, moved, maps))
        if cls == "register only":
            register_pairs.extend(maps)
        elif cls == "stack-offset only":
            slot_pairs.extend(maps)
    for i in unmatched_native:
        listing.append(_entry(native[i], None, "unaligned"))
    for j in unmatched_ours:
        listing.append(_entry(None, ours[j], "unaligned"))
    if native_tail:
        listing.append({"class": "unaligned", "native_offset": _fmt_offset(len(native_bytes)-len(native_tail)),
                        "compiled_offset": None, "native_instruction": "<undecoded: " + native_tail.hex() + ">",
                        "compiled_instruction": None, "native_bytes": native_tail.hex(),
                        "compiled_bytes": None, "moved": False, "map_pairs": []})
    if ours_tail:
        listing.append({"class": "unaligned", "native_offset": None,
                        "compiled_offset": _fmt_offset(len(compiled_bytes)-len(ours_tail)),
                        "native_instruction": None, "compiled_instruction": "<undecoded: " + ours_tail.hex() + ">",
                        "native_bytes": None, "compiled_bytes": ours_tail.hex(),
                        "moved": False, "map_pairs": []})
    listing.sort(key=lambda row: (float("inf") if row["native_offset"] is None else int(row["native_offset"], 16),
                                  float("inf") if row["compiled_offset"] is None else int(row["compiled_offset"], 16)))

    classes = Counter(row["class"] for row in listing)
    mappings = defaultdict(set)
    reverse = defaultdict(set)
    for native_reg, compiled_reg in register_pairs:
        mappings[native_reg].add(compiled_reg)
        reverse[compiled_reg].add(native_reg)
    register_map = {key: sorted(values) for key, values in sorted(mappings.items())}
    register_consistent = all(len(v) == 1 for v in mappings.values()) and all(len(v) == 1 for v in reverse.values())
    slot_mapping = defaultdict(set)
    for native_slot, compiled_slot in slot_pairs:
        slot_mapping[str(native_slot)].add(compiled_slot)
    stack_slot_map = {key: sorted(values) for key, values in sorted(slot_mapping.items(), key=lambda x: int(x[0]))}

    moved_count = sum(1 for row in listing if row["moved"])
    same_multiset = Counter(nkeys) == Counter(okeys)
    reordered = same_multiset and nkeys != okeys
    # This is the requested allocator-only predicate over non-identical pairs
    # and equal byte extents; order changes are separately exposed as scheduling.
    permutation_only = (
        len(native_bytes) == len(compiled_bytes) and
        all(row["class"] == "identical" or row["class"] in ALLOCATOR_CLASSES for row in listing)
    )
    first_real = _first_real_difference(listing, reordered)
    dominant = _dominant_class(classes)
    meaningful_count = sum(classes[c] for c in REAL_CLASSES)
    return {
        "classes": dict(sorted(classes.items())),
        "dominant_class": dominant,
        "first_real_difference": None if first_real is None else {
            "class": first_real["class"],
            "native_offset": first_real["native_offset"],
            "compiled_offset": first_real["compiled_offset"],
            "native_instruction": first_real["native_instruction"],
            "compiled_instruction": first_real["compiled_instruction"],
            "moved": first_real["moved"],
        },
        "permutation_only": permutation_only,
        "register_map": register_map,
        "register_map_consistent": register_consistent,
        "stack_slot_map": stack_slot_map,
        "native_instruction_count": len(native),
        "compiled_instruction_count": len(ours),
        "native_size": len(native_bytes),
        "compiled_size": len(compiled_bytes),
        "size_equal": len(native_bytes) == len(compiled_bytes),
        "same_instruction_multiset": same_multiset,
        "reordered": reordered,
        "moved_pair_count": moved_count,
        "real_difference_count": meaningful_count,
        "listing": listing,
    }


def _dominant_class(counts):
    if not counts:
        return "identical"
    order = ["different mnemonic/opcode", "branch-target only", "immediate only",
             "stack-offset only", "register only", "relocation-operand only", "unaligned", "identical"]
    return sorted(counts, key=lambda key: (-counts[key], order.index(key) if key in order else 99))[0]


def _family(result):
    if not result["size_equal"]:
        return "extent"
    classes = result["classes"]
    changed = {key for key, value in classes.items() if value and key != "identical"}
    if (not result.get("reordered") and changed <= {"relocation-operand only"} and
            "unaligned" not in classes):
        return "reference-only"
    if changed and changed <= ALLOCATOR_CLASSES:
        return "allocator-only"
    if result["same_instruction_multiset"] and result["reordered"]:
        return "scheduling"
    return "real logic"


def _load_rows(ids):
    state = json.loads((ROOT / "recovery.json").read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in state["functions"]}
    missing = [ident for ident in ids if ident not in by_id]
    if missing:
        raise ValueError("Unknown recovery IDs: " + ", ".join(missing))
    return state, [by_id[ident] for ident in ids]


def _compile_groups(rows, frame=False, frame_debug=False, cache_root=None):
    groups = {}
    for row in rows:
        key = (str((ROOT / row["source"]).resolve()), tuple(row["flags"]))
        groups.setdefault(key, []).append(row)
    objects, errors = {}, {}
    calls = 0
    cache_root = Path(cache_root or ROOT / "work/tu_artifacts")
    # The user-specified metrics directory is the default for both CLI modes.
    os.environ.setdefault("HERCULES_COMPILE_METRICS_DIR", "work/velocity_e/compiler_events")
    for key, members in groups.items():
        source, flags = key
        try:
            # Frame analysis has historically required a fresh listing build
            # (and an independent /Z7 sidecar when requested). Keep that path
            # intact: it must honor funcdiff.ROOT, even when tests or callers
            # point ROOT at a temporary checkout that match.py does not know.
            if frame:
                scratch = ROOT / "build/match"
                scratch.mkdir(parents=True, exist_ok=True)
                listing_dir = Path(tempfile.mkdtemp(prefix="frame-", dir=scratch))
                listing_path = listing_dir / "listing.asm"
                try:
                    calls += 1
                    obj, command = compile_source(
                        source, [*flags, "/FAcs", "/Fa" + str(listing_path)], DEFAULT_TOOLCHAIN)
                    objects[key] = {"path": obj, "command": command,
                                    "frame_listing": listing_path.read_text(errors="replace")}
                finally:
                    listing_path.unlink(missing_ok=True)
                    listing_dir.rmdir()
                if frame_debug:
                    calls += 1
                    debug_obj, _ = compile_source(source, [*flags, "/Z7"], DEFAULT_TOOLCHAIN)
                    objects[key]["frame_debug_object"] = debug_obj
                continue

            def counted_compile(compile_source_path, compile_flags, toolchain):
                nonlocal calls
                calls += 1
                return compile_source(compile_source_path, compile_flags, toolchain)
            calls_before_bundle = calls
            try:
                bundle, artifact_hit = build_bundle(source, flags, toolchain=DEFAULT_TOOLCHAIN,
                                                    cache_root=cache_root, compile_fn=counted_compile)
            except Exception:
                # Identity/input discovery runs before the compiler. If it
                # cannot describe a caller's inputs, preserve the old compile
                # attempt and its failure accounting; never retry a compiler
                # invocation that already happened inside build_bundle.
                if calls != calls_before_bundle:
                    raise
                calls += 1
                obj, command = compile_source(source, flags, DEFAULT_TOOLCHAIN)
                objects[key] = {"path": obj, "command": command,
                                "artifact_cache_hit": False}
                continue
            objects[key] = {"path": bundle["object_path"], "command": bundle["command"],
                            "artifact_key": bundle["cache_key"],
                            "input_identity": bundle["preprocessed_input_identity"],
                            "artifact_cache_hit": artifact_hit,
                            "listing_sha256": bundle["listing_sha256"]}
        except Exception as exc:
            # compile_source records failed compiler attempts in the metrics
            # directory too; count the attempted call once and retain the error.
            errors[key] = f"{type(exc).__name__}: {exc}"
    return groups, objects, errors, calls


def _classify_row(row, object_record, state=None, *, keep_listing=False):
    target = (ROOT / row["target"]).resolve()
    target_bytes = target.read_bytes()
    if _digest(target_bytes) != row["target_sha256"]:
        raise ValueError(f"Target hash mismatch for {row['id']}: {target}")
    section = COFF(object_record["path"]).function(row["symbol"])
    native_bytes = PE(target).read_rva(int(row["rva"], 0), int(row["size"]))
    result = align_and_classify(native_bytes, section["data"],
                                native_base=int(row["rva"], 0), compiled_base=0,
                                relocations=section["relocations"])
    result.update({"id": row["id"], "source": row["source"], "symbol": row["symbol"],
                   "target": row["target"], "rva": row["rva"], "status": row["status"],
                   "family": _family(result),
                   "source_sha256": _digest((ROOT / row["source"]).read_bytes()),
                   "target_sha256": row["target_sha256"],
                   "tu_artifact_key": object_record.get("artifact_key"),
                   "preprocessed_input_identity": object_record.get("input_identity"),
                   "object_sha256": _digest(Path(object_record["path"]).read_bytes()),
                   "relocation_count": len(section["relocations"]),
                   "compiled_relocations": [dict(r) for r in section["relocations"]],
                   "target_listing": [dict(offset=item["native_offset"], bytes=item["native_bytes"],
                                            instruction=item["native_instruction"])
                                      for item in result["listing"] if item["native_offset"] is not None]})
    if "frame_listing" in object_record:
        _add_frame_report(result, row, object_record, state, native_bytes, section)
    result["obligation"] = typed_obligation(result)
    if not keep_listing:
        result.pop("listing")
    return result


def _summary(rows, compiler_calls, groups):
    families = Counter(row["family"] for row in rows)
    dominant = Counter(row["dominant_class"] for row in rows)
    return {"row_count": len(rows), "group_count": groups, "compiler_calls": compiler_calls,
            "families": {name: families.get(name, 0) for name in
                         ("reference-only", "allocator-only", "scheduling", "real logic", "extent")},
            "dominant_classes": dict(sorted(dominant.items())),
            "permutation_only_count": sum(bool(row["permutation_only"]) for row in rows),
            "register_map_inconsistent_count": sum(not row["register_map_consistent"] for row in rows)}


def _write_markdown(path, rows, summary):
    lines = ["# Function difference classifier", "",
             "Planning diagnostic only; these comparisons grant no matching acceptance.", "",
             f"Rows: {summary['row_count']}  |  source/flag groups: {summary['group_count']}  |  compiler calls: {summary['compiler_calls']}", "",
             "## Counts by family", "",
             "| Family | Rows |", "|---|---:|"]
    for family in ("reference-only", "allocator-only", "scheduling", "real logic", "extent"):
        lines.append(f"| {family} | {summary['families'].get(family, 0)} |")
    candidates = [row for row in rows if row["family"] in {"allocator-only", "scheduling"}]
    sort_key = lambda row: (row["real_difference_count"],
                            row.get("classes", {}).get("different mnemonic/opcode", 0) +
                            row.get("classes", {}).get("immediate only", 0) +
                            row.get("classes", {}).get("branch-target only", 0),
                            row["id"])
    candidates.sort(key=sort_key)
    selected = candidates[:30]
    if len(selected) < 30:
        remaining = [row for row in rows if row not in candidates and row["family"] != "extent"]
        remaining.sort(key=sort_key)
        selected.extend(remaining[:30 - len(selected)])
    if len(selected) < 30:
        remaining = [row for row in rows if row not in candidates and row["family"] == "extent"]
        remaining.sort(key=sort_key)
        selected.extend(remaining[:30 - len(selected)])
    lines += ["", "## Most promising rows", "",
              (f"Ordered by fewest real instruction differences. {len(candidates)} rows qualify as allocator-only or scheduling; "
               "the table is completed with the closest remaining rows when fewer than 30 qualify."), "",
              "| ID | Family | Real differences | Source |", "|---|---|---:|---|"]
    for row in selected:
        source = row["source"].replace("|", "\\|")
        lines.append(f"| `{row['id']}` | {row['family']} | {row['real_difference_count']} | `{source}` |")
    if not candidates:
        lines.append("| (none) | — | — | — |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _revision():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                              check=True, capture_output=True, text=True).stdout.strip()
    except Exception:
        return None


def _diagnostic_inputs(row, object_record, state):
    target = (ROOT / row["target"]).resolve()
    target_bytes = target.read_bytes()
    if _digest(target_bytes) != row["target_sha256"]:
        raise ValueError(f"Target hash mismatch for {row['id']}: {target}")
    section = COFF(object_record["path"]).function(row["symbol"])
    native = PE(target).read_rva(int(row["rva"], 0), int(row["size"]))
    return {"algorithm": "funcdiff-obligations-v1", "id": row["id"],
            "source_sha256": _digest((ROOT / row["source"]).read_bytes()),
            "target_sha256": _digest(target_bytes), "rva": row["rva"], "size": row["size"],
            "symbol": row["symbol"], "status": row["status"],
            "artifact_key": object_record.get("artifact_key"),
            "input_identity": object_record.get("input_identity"),
            "section_sha256": _digest(section["data"]),
            "relocations_sha256": _digest(json.dumps(section["relocations"], sort_keys=True).encode()),
            "native_span_sha256": _digest(native),
            "frame_listing_sha256": object_record.get("listing_sha256") if "frame_listing" in object_record else None,
            "frame_debug_sha256": _digest(Path(object_record["frame_debug_object"]).read_bytes())
                                  if object_record.get("frame_debug_object") else None,
            "frame": "frame_listing" in object_record,
            "frame_debug": bool(object_record.get("frame_debug_object")),
            "recovery_sha256": _digest((ROOT / "recovery.json").read_bytes()),
            "parser_sha256": _digest(Path(__file__).read_bytes()),
            "obligation_parser_sha256": _digest((ROOT / "scripts/tu_artifacts.py").read_bytes()),
            "cv4_sha256": _digest((ROOT / "scripts/cv4_sizes.py").read_bytes())}


def run_batch(ids, output, frame=False, frame_debug=False, cache_root=None):
    state, rows = _load_rows(ids)
    state_bytes = (ROOT / "recovery.json").read_bytes()
    recovery_sha = _digest(state_bytes)
    cache_root = Path(cache_root or ROOT / "work/tu_artifacts")
    groups, objects, errors, calls = _compile_groups(rows, frame=frame, frame_debug=frame_debug,
                                                     cache_root=cache_root)
    results = []
    diagnostic_hits = diagnostic_misses = 0
    for key, members in groups.items():
        if key in errors:
            for row in members:
                results.append({"id": row["id"], "source": row["source"], "family": "real logic",
                                "error": errors[key], "classes": {}, "first_real_difference": None,
                                "permutation_only": False, "register_map": {},
                                "register_map_consistent": False, "real_difference_count": 0})
            continue
        for row in members:
            try:
                if frame or frame_debug or not objects[key].get("artifact_key"):
                    results.append(_classify_row(row, objects[key], state))
                    continue
                cache_inputs = _diagnostic_inputs(row, objects[key], state)
                saved, cache_key = diagnostic_get("funcdiff-row-v1", cache_inputs, cache_root=cache_root)
                if saved is not None:
                    diagnostic_hits += 1
                    results.append(saved)
                else:
                    diagnostic_misses += 1
                    classified = _classify_row(row, objects[key], state)
                    diagnostic_put("funcdiff-row-v1", cache_key, classified, cache_root=cache_root)
                    results.append(classified)
            except Exception as exc:
                results.append({"id": row["id"], "source": row["source"], "family": "real logic",
                                "error": f"{type(exc).__name__}: {exc}", "classes": {},
                                "first_real_difference": None, "permutation_only": False,
                                "register_map": {}, "register_map_consistent": False,
                                "real_difference_count": 0})
    results.sort(key=lambda result: next(i for i, row in enumerate(rows) if row["id"] == result["id"]))
    if (ROOT / "recovery.json").read_bytes() != state_bytes:
        raise RuntimeError("recovery.json changed during classification")
    # Stable reports describe the uncached compiler-call baseline. Actual calls
    # for this invocation are recorded separately in the .run.json telemetry.
    fresh_calls = len(groups) * (2 if frame_debug else 1)
    summary = _summary(results, fresh_calls, len(groups))
    report = {"schema_version": 1, "diagnostic_only": True, "base_revision": _revision(),
              "recovery_sha256": recovery_sha, "compiler_calls": fresh_calls,
              "compiler_calls_scope": "fresh uncached TU baseline; invocation calls are in .run.json",
              "summary": summary, "rows": results,
              "compile_errors": {"/".join([source, ",".join(flags)]): error
                                 for (source, flags), error in errors.items()}}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_path = output.with_suffix(".md")
    _write_markdown(md_path, results, summary)
    handoff = {
        "task_id": "funcdiff_frame_classifier" if frame else "funcdiff_classifier",
        "function_ids": ids,
        "base_revision": report["base_revision"],
        "recovery_sha256": recovery_sha,
        "owned_files": ["scripts/funcdiff.py", "tests/test_funcdiff.py"],
        "outputs": [str(output), str(md_path)],
        "candidate_paths": [],
        "binding_paths": [],
        "native_review_paths": [],
        "compiler_calls": fresh_calls,
        "compiler_calls_scope": "fresh uncached TU baseline",
        "source_flag_groups": len(groups),
        "verified_result": {
            "batch classification (ordered IDs recorded in function_ids)":
                f"completed: {summary['row_count']} rows; {len(errors)} group compile errors; {sum(bool(r.get('error')) for r in results)} row errors",
            "python -m unittest tests.test_funcdiff -q": "pending",
        },
        "family_counts": summary["families"],
        "ordered_ids_sha256": _digest(json.dumps(ids, separators=(",", ":")).encode("utf-8")),
        "source_hashes": {row["source"]: row["source_sha256"] for row in results if row.get("source_sha256")},
        "target_hashes": {row["target"]: row["target_sha256"] for row in results if row.get("target_sha256")},
        "implementation_sha256": _digest(Path(__file__).read_bytes()),
        "focused_test_sha256": _digest((ROOT / "tests/test_funcdiff.py").read_bytes()),
        "first_blocker": next((row["error"] for row in results if row.get("error")), None),
        "next_evidence": "Planning diagnostic only; review native/source semantics independently before any matching claim.",
    }
    output.with_suffix(".handoff.json").write_text(
        json.dumps(handoff, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    output.with_suffix(".run.json").write_text(json.dumps({
        "actual_compiler_calls": calls,
        "artifact_cache_hits": sum(bool(record.get("artifact_cache_hit")) for record in objects.values()),
        "artifact_cache_misses": sum(not bool(record.get("artifact_cache_hit")) for record in objects.values()),
        "diagnostic_cache_hits": diagnostic_hits,
        "diagnostic_cache_misses": diagnostic_misses,
        "source_flag_groups": len(groups),
        "output_sha256": _digest(output.read_bytes()),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return report


def _load_ids(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("ids", data.get("function_ids"))
    if not isinstance(data, list) or not all(isinstance(item, str) for item in data):
        raise ValueError("ID file must contain a JSON list of function ID strings")
    return data


# Frame diagnostics deliberately do not change instruction classification or gates.
# Independently implemented after studying Mafia-RE methods (no code copied).


def frame_listing(text, symbol):
    """Read VC5 /FAcs. /FAs has names but cannot bind them to code offsets."""
    matches = list(re.finditer(r'^' + re.escape(symbol) + r'\s+PROC\s+NEAR[^\n]*\n(.*?)^' +
                              re.escape(symbol) + r'\s+ENDP', text, re.M | re.S))
    if len(matches) != 1:
        raise ValueError('expected exactly one listing procedure: ' + symbol)
    match = matches[0]
    head = text[:match.start()]
    head = head[max(0, head.rfind(' ENDP'), head.rfind('\tENDS'), head.rfind('\tSEGMENT')):]
    symbols = {name: int(value) for name, value in
               re.findall(r'^(\S+)\s*=\s*(-?\d+)\s*$', head, re.M)}
    instructions, code, current = {}, {}, None
    line_number = None
    for line in match[1].splitlines():
        source = re.match(r';\s*(\d+)\s*:', line)
        if source:
            line_number = int(source[1])
        row = re.match(r'^\s{2}([0-9a-fA-F]{5,8})\s+((?:[0-9a-fA-F]{2}(?:[ \t]+|$))+)(.*)', line)
        continuation = re.match(r'^\t((?:[0-9a-fA-F]{2}(?:[ \t]+|$))+)(.*)', line)
        if row:
            current = int(row[1], 16)
            if current in instructions:
                raise ValueError('duplicate listing offset')
            raw = bytes.fromhex(row[2])
            instructions[current] = {'text': row[3].strip(), 'source_line': line_number}
            code[current] = raw
        elif continuation and current is not None:
            code[current] += bytes.fromhex(continuation[1])
            instructions[current]['text'] += ' ' + continuation[2].strip()
    if not instructions:
        raise ValueError('offsets and bytes required: use /FAcs, not /FAs')
    return {'symbols': symbols, 'instructions': instructions, 'code': code}


def _bind_frame_listing(listing, data, relocations):
    """Never choose a procedure by closest size/bytes. Check the named contribution."""
    covered = set()
    ranges = _relocation_ranges(relocations)
    for offset, raw in listing['code'].items():
        if offset + len(raw) > len(data):
            raise ValueError('listing exceeds compiled function')
        for i, byte in enumerate(raw, offset):
            if i in covered:
                raise ValueError('overlapping listing bytes')
            covered.add(i)
            if byte != data[i] and not any(lo <= i < hi for lo, hi, _ in ranges):
                raise ValueError('listing/code disagreement at ' + hex(i))
    # VC5 omits trailing COMDAT alignment from PROC/ENDP. Only decoded NOP/INT3
    # padding may be absent, and no internal instruction may be absent.
    end = max(covered) + 1
    if covered != set(range(end)):
        raise ValueError('listing contains gaps')
    tail, undecoded = _decode(data[end:], end)
    if undecoded or any(i['insn'].mnemonic not in ('nop', 'int3') for i in tail):
        raise ValueError('listing omits non-padding instructions')
    return True


def frame_cv4_locals(obj, symbol):
    """C11 (VC5's signature 2) locals; records without location are not invented.

    Keep S_BPREL32 raw: optimized FPO records can be stale (observed caller-home
    local disagrees with both the listing and the instruction). They are advisory.
    """
    streams = [s for s in obj.sections if s['name'] == '.debug$T']
    if len(streams) > 1:
        raise ValueError('multiple CodeView type streams')
    type_data = streams[0]['data'] if streams else b''
    external_types = False
    if type_data.startswith(C11):
        type_records = list(_cv_records(type_data, 4))
        external_types = len(type_records) == 1 and type_records[0][0] == 0x16  # LF_TYPESERVER (/Zi)
    # /Zi retains local names/locations in COFF but imports composite type
    # indexes from its PDB. Primitive widths remain available without that PDB.
    size = _cv_type_sizes(b'' if external_types else type_data)
    locals_ = []
    for section in obj.sections:
        if section['name'] != '.debug$S':
            continue
        relocations = {r['offset']: r for r in section['relocations']}
        if len(relocations) != len(section['relocations']):
            raise ValueError('ambiguous CodeView relocation fields')
        active = False
        scope_depth = 0
        for kind, at, payload in _cv_records(section['data'], 4 if section['data'].startswith(C11) else 0):
            if kind in (0x100a, 0x100b):  # LPROC32/GPROC32, 32-bit type index
                if len(payload) < 36:
                    raise ValueError('truncated CodeView procedure')
                ref = relocations.get(at + 28)
                active = bool(ref and ref['type'] == 0xb and ref['symbol'] == symbol)
                scope_depth = 0
            elif kind in (0x207, 0x208) and active:  # BLOCK32 / WITH32
                scope_depth += 1
            elif kind == 6 and active:
                if scope_depth:
                    scope_depth -= 1
                else:
                    active = False
            elif active and kind in (0x1006, 0x1001, 0x100d):
                # BPREL32: off,type,name. REGISTER: type,reg,name.
                # REGREL32: off,type,reg,name.
                name_at = {0x1006: 8, 0x1001: 6, 0x100d: 10}[kind]
                if len(payload) <= name_at or name_at + 1 + payload[name_at] > len(payload):
                    raise ValueError('truncated CodeView local')
                name = payload[name_at+1:name_at+1+payload[name_at]].decode('ascii', errors='replace')
                ty = unpack_from('<I', payload, 0 if kind == 0x1001 else 4)[0]
                row = dict(name=name, type_index=ty, size=size(ty), scope_depth=scope_depth,
                           record_kind=hex(kind), location_kind='frame' if kind == 0x1006 else 'register')
                if external_types:
                    row['type_scope'] = 'external PDB; primitive widths only, composite sizes unavailable'
                if kind != 0x1001:
                    row['displacement'] = unpack_from('<i', payload)[0]
                if kind != 0x1006:
                    row['cv_register'] = unpack_from('<H', payload, 4 if kind == 0x1001 else 8)[0]
                    row['location_kind'] = 'register' if kind == 0x1001 else 'register-relative'
                locals_.append(row)
    return locals_


def _frame_successors(instructions, base):
    by_offset = {r['offset']: i for i, r in enumerate(instructions)}
    successors, warnings = [], []
    for i, item in enumerate(instructions):
        insn = item['insn']
        fall = [i+1] if i+1 < len(instructions) else []
        if insn.group(CS_GRP_RET) or insn.mnemonic in ('int3', 'ud2', 'hlt'):
            succ = []
        elif insn.group(CS_GRP_JUMP) or insn.mnemonic.startswith('loop'):
            target = _target_offset(item, base)
            succ = [by_offset[target]] if target in by_offset else []
            if target is None:
                warnings.append({'offset': item['offset'], 'reason': 'indirect jump: successor set incomplete'})
            elif target not in by_offset and insn.mnemonic != 'jmp':
                warnings.append({'offset': item['offset'], 'reason': 'branch target outside decoded instructions'})
            if insn.mnemonic != 'jmp':
                succ += fall
        else:
            succ = fall
        successors.append(succ)
    return successors, warnings


def _frame_register(insn, op):
    return insn.reg_name(op.reg) if op.type == X86_OP_REG else None


def _frame_step(item, state, cleanup):
    """Entry-ESP affine coordinates, unknown joins stay unknown. Calls need ABI input."""
    insn, offset = item['insn'], item['offset']
    ops, mn = insn.operands, insn.mnemonic
    esp, ebp = state
    handled = False
    def add(value, amount):
        return value + amount if value is not None else None
    if mn in ('push', 'pushfd', 'pushf'):
        handled = True
        esp = add(esp, -2 if insn.prefix[2] == 0x66 else -4)
    elif mn in ('pop', 'popfd', 'popf'):
        handled = True
        esp = add(esp, 2 if insn.prefix[2] == 0x66 else 4)
        if ops and _frame_register(insn, ops[0]) == 'ebp':
            ebp = None
        if ops and _frame_register(insn, ops[0]) == 'esp':
            esp = None
    elif mn == 'leave':
        handled = True
        esp, ebp = add(ebp, 4), None
    elif mn == 'call':
        handled = True
        esp = add(esp, cleanup[offset]) if offset in cleanup else None
    elif ops and _frame_register(insn, ops[0]) in STACK_BASES:
        handled = True
        dest = _frame_register(insn, ops[0])
        value = None
        if len(ops) == 2:
            src = _frame_register(insn, ops[1])
            if mn == 'mov' and src in STACK_BASES:
                value = esp if src == 'esp' else ebp
            elif mn in ('add', 'sub') and ops[1].type == X86_OP_IMM:
                value = add(esp if dest == 'esp' else ebp, int(ops[1].imm) * (1 if mn == 'add' else -1))
            elif mn == 'lea' and ops[1].type == X86_OP_MEM and not ops[1].mem.index:
                reg = insn.reg_name(ops[1].mem.base)
                value = add(esp if reg == 'esp' else ebp if reg == 'ebp' else None, ops[1].mem.disp)
        # cmp/test only read; all other unsupported writes conservatively lose coordinates.
        if mn not in ('cmp', 'test', 'push') and (ops[0].access & CS_AC_WRITE):
            if dest == 'esp':
                esp = value
            else:
                ebp = value
    if not handled:
        _, implicit_writes = insn.regs_access()
        written = {insn.reg_name(r) for r in implicit_writes}
        if written & {'esp', 'sp'}:
            esp = None
        if written & {'ebp', 'bp'}:
            ebp = None
    return esp, ebp


def _frame_states(instructions, base, cleanup):
    successors, warnings = _frame_successors(instructions, base)
    states = [None] * len(instructions)
    if not states:
        return states, successors, warnings
    states[0] = (0, None)
    pending = [0]
    while pending:
        i = pending.pop()
        after = _frame_step(instructions[i], states[i], cleanup)
        for j in successors[i]:
            previous = states[j]
            merged = after if previous is None else tuple(a if a == b else None for a, b in zip(previous, after))
            if merged != previous:
                states[j] = merged
                pending.append(j)
    for item, state in zip(instructions, states):
        if state is not None and item['insn'].mnemonic == 'call' and item['offset'] not in cleanup:
            warnings.append({'offset': item['offset'], 'reason': 'call cleanup unknown; ESP invalidated'})
    return states, successors, warnings


def frame_analyze(data, *, base=0, relocations=(), listing=None, call_cleanup=None):
    """Observed accesses and byte liveness. No inferred source lifetime or C2 weight."""
    instructions, tail = _decode(data, base, relocations)
    cleanup = call_cleanup or {}
    states, successors, warnings = _frame_states(instructions, base, cleanup)
    if listing is not None:
        _bind_frame_listing(listing, data, relocations)
    events = []
    nonframe_ebp_references = 0
    ebp_established = any(state and state[1] is not None for state in states)
    uses, defs = [set() for _ in instructions], [set() for _ in instructions]
    head = instructions[:12]
    allocation = 0
    saved = []
    for item in head:
        insn, ops = item['insn'], item['insn'].operands
        if insn.mnemonic == 'sub' and len(ops) == 2 and _frame_register(insn, ops[0]) == 'esp' and ops[1].type == X86_OP_IMM:
            allocation += int(ops[1].imm)
        elif insn.mnemonic == 'push' and ops and _frame_register(insn, ops[0]) in ('ebx', 'esi', 'edi', 'ebp'):
            saved.append(_frame_register(insn, ops[0]))
        elif insn.mnemonic == 'call' and cleanup.get(item['offset'], 0) < 0:
            allocation += -cleanup[item['offset']]
        elif insn.mnemonic not in ('push', 'mov', 'lea', 'nop'):
            break
    for i, (item, state) in enumerate(zip(instructions, states)):
        insn = item['insn']
        named_text = listing['instructions'].get(item['offset'], {}).get('text', '') if listing else ''
        names = re.findall(r'([A-Za-z_$?][\w$?@]*)\[(?:esp|ebp)', named_text)
        for operand, op in enumerate(insn.operands):
            if op.type != X86_OP_MEM:
                continue
            reg = insn.reg_name(op.mem.base)
            if reg not in STACK_BASES or op.mem.segment:
                continue
            if reg == 'ebp' and not ebp_established:
                # FPO permits EBP as an ordinary pointer. Its operands are not
                # stack references just because the register is called EBP.
                nonframe_ebp_references += 1
                continue
            indexed = bool(op.mem.index)
            origin = None if state is None else state[0 if reg == 'esp' else 1]
            at = None if origin is None or indexed else origin + int(op.mem.disp)
            mode = 'A' if insn.mnemonic == 'lea' else ('R' if op.access & CS_AC_READ else '') + ('W' if op.access & CS_AC_WRITE else '')
            # Capstone 5 marks some x87 stores as reads. These instructions have
            # explicit destination semantics independent of that metadata.
            if insn.mnemonic.startswith(('fst', 'fist', 'fbstp', 'fnst', 'stmxcsr')):
                mode = 'W'
            name = names.pop(0) if names else None
            if name and name not in listing['symbols']:
                name = None
            event = dict(offset=item['offset'], operand=operand, base=reg,
                         displacement=int(op.mem.disp), entry_offset=at, width=op.size,
                         mode=mode or '?', name=name, indexed=indexed,
                         source_line=listing['instructions'].get(item['offset'], {}).get('source_line') if listing else None)
            events.append(event)
            if at is None:
                warnings.append({'offset': item['offset'], 'reason': 'indexed stack expression' if indexed else 'unreachable or unknown frame-base coordinate', 'operand': operand})
            if at is not None and 0 < op.size <= 32:
                cells = set(range(at, at+op.size))
                if 'R' in mode:
                    uses[i] |= cells
                if 'W' in mode:
                    defs[i] |= cells
    live_in, live_out = [set() for _ in instructions], [set() for _ in instructions]
    changed = True
    while changed:
        changed = False
        for i in reversed(range(len(instructions))):
            out = set().union(*(live_in[j] for j in successors[i]))
            incoming = uses[i] | (out - defs[i])
            if incoming != live_in[i] or out != live_out[i]:
                live_in[i], live_out[i] = incoming, out
                changed = True
    slots = []
    grouped = defaultdict(list)
    for event in events:
        if event['entry_offset'] is not None:
            grouped[event['entry_offset']].append(event)
    for at, refs in sorted(grouped.items()):
        width = max(r['width'] for r in refs)
        cells = set(range(at, at+width))
        slots.append(dict(entry_offset=at, region='argument/caller-home' if at >= 4 else 'return-address' if at == 0 else 'below-entry',
                          widths=sorted({r['width'] for r in refs}), names=sorted({r['name'] for r in refs if r['name']}),
                          reads=sum('R' in r['mode'] for r in refs), writes=sum('W' in r['mode'] for r in refs),
                          addresses=sum(r['mode'] == 'A' for r in refs), observed_references=sum(len(r['mode']) for r in refs),
                          first=refs[0]['offset'], last=refs[-1]['offset'],
                          live_at=[r['offset'] for i, r in enumerate(instructions) if cells & (live_in[i] | live_out[i])]))
    # VC5 frequently uses PUSH ECX to reserve a four-byte home. Report that
    # inference only when a leading scratch push has an actually referenced home.
    # Saved-register pushes can be interleaved with ordinary prologue loads.
    saved, written, scratch_push = [], set(), 0
    for i, item in enumerate(head):
        insn, ops, state = item['insn'], item['insn'].operands, states[i]
        if insn.group(CS_GRP_JUMP) or insn.mnemonic in ('call', 'ret'):
            break
        if insn.mnemonic == 'push' and ops:
            reg = _frame_register(insn, ops[0])
            if reg in ('ebx', 'ebp', 'esi', 'edi') and reg not in written:
                saved.append(reg)
            elif (reg in ('eax', 'ecx', 'edx') and i < 4 and state and state[0] is not None
                  and state[0]-4 in grouped):
                scratch_push += 4
        _, writes = insn.regs_access()
        written.update({'bx': 'ebx', 'bp': 'ebp', 'si': 'esi', 'di': 'edi'}.get(insn.reg_name(r), insn.reg_name(r)) for r in writes)
    named_slots = []
    for name in sorted({e['name'] for e in events if e['name']}):
        refs = [e for e in events if e['name'] == name]
        named_slots.append(dict(name=name, listing_equate=listing['symbols'][name],
                                entry_offsets=sorted({e['entry_offset'] for e in refs if e['entry_offset'] is not None}),
                                widths=sorted({e['width'] for e in refs}),
                                reads=sum('R' in e['mode'] for e in refs), writes=sum('W' in e['mode'] for e in refs),
                                addresses=sum(e['mode'] == 'A' for e in refs),
                                observed_window=[refs[0]['offset'], refs[-1]['offset']],
                                generated_suffix=bool(re.search(r'\$\d+$', name))))
    seh_chain = [dict(offset=item['offset'], instruction=item['text']) for item in instructions
                 if any(op.type == X86_OP_MEM and item['insn'].reg_name(op.mem.segment) == 'fs'
                        and not op.mem.base and not op.mem.index and op.mem.disp == 0 for op in item['insn'].operands)]
    first_call = next((i for i, item in enumerate(instructions) if item['insn'].mnemonic == 'call'), None)
    return dict(local_allocation=allocation + scratch_push, explicit_allocation=allocation,
                inferred_scratch_push_allocation=scratch_push,
                allocation_scope='leading sub ESP / identified chkstk plus referenced leading scratch pushes (inferred); saved-register list is a prologue observation', saved_registers=saved,
                ebp_frame=any(r['insn'].mnemonic == 'mov' and r['insn'].op_str == 'ebp, esp' for r in head),
                ebp_entry_origins=sorted({states[i][0] for i, r in enumerate(head)
                                          if states[i] and states[i][0] is not None and r['insn'].mnemonic == 'mov' and r['insn'].op_str == 'ebp, esp'}),
                events=events, slots=slots, named_slots=named_slots, warnings=warnings,
                nonframe_ebp_references=nonframe_ebp_references,
                seh_chain_operations=seh_chain,
                esp_before_first_call=None if first_call is None or states[first_call] is None else states[first_call][0],
                undecoded_tail=tail.hex(), unreachable_offsets=[r['offset'] for r, s in zip(instructions, states) if s is None],
                liveness_scope='direct stack bytes on decoded CFG only; escaped addresses, alias writes and indirect jumps prevent source-lifetime claims')


def frame_correspondence(native_bytes, compiled_bytes, *, native_base=0, compiled_base=0,
                         relocations=(), listing=None, native_call_cleanup=None,
                         compiled_call_cleanup=None, debug_locals=()):
    native = frame_analyze(native_bytes, base=native_base, call_cleanup=native_call_cleanup)
    ours = frame_analyze(compiled_bytes, base=compiled_base, relocations=relocations,
                         listing=listing, call_cleanup=compiled_call_cleanup)
    aligned = align_and_classify(native_bytes, compiled_bytes, native_base=native_base,
                                 compiled_base=compiled_base, relocations=relocations)
    ni, _ = _decode(native_bytes, native_base)
    oi, _ = _decode(compiled_bytes, compiled_base, relocations)
    nins = {r['offset']: r['insn'] for r in ni}
    oins = {r['offset']: r['insn'] for r in oi}
    ne = {(r['offset'], r['operand']): r for r in native['events']}
    oe = {(r['offset'], r['operand']): r for r in ours['events']}
    mappings = defaultdict(Counter)
    names = defaultdict(Counter)
    register_candidates, pairs, offset_pairs = [], [], {}
    for row in aligned['listing']:
        if row['native_offset'] is None or row['compiled_offset'] is None or row['moved']:
            continue
        no, co = int(row['native_offset'], 16), int(row['compiled_offset'], 16)
        a, b = nins.get(no), oins.get(co)
        # Positional replacement pairs aren't correspondences. Require same
        # mnemonic, arity, operand roles and widths; never vote from unmatched code.
        if not a or not b or a.mnemonic != b.mnemonic or len(a.operands) != len(b.operands):
            continue
        offset_pairs[no] = co
        for k, (nop, cop) in enumerate(zip(a.operands, b.operands)):
            n, c = ne.get((no, k)), oe.get((co, k))
            if nop.size != cop.size:
                continue
            if n and c and n['entry_offset'] is not None and c['entry_offset'] is not None:
                mappings[c['entry_offset']][n['entry_offset']] += 1
                if c['name']:
                    names[c['name']][n['entry_offset']] += 1
                pairs.append(dict(native_offset=no, compiled_offset=co, operand=k,
                                  native_entry=n['entry_offset'], compiled_entry=c['entry_offset'], name=c['name']))
            elif ((n and cop.type == X86_OP_REG) or (c and nop.type == X86_OP_REG)):
                register_candidates.append(dict(native_offset=no, compiled_offset=co, operand=k,
                                                native=row['native_instruction'], compiled=row['compiled_instruction']))
    # A local read exchanged with another read of the same commutative result
    # is not evidence that the variable moved. Keep those votes in the report,
    # but explain them separately before suggesting different slot reuse.
    dominant = {c: counts.most_common(1)[0][0] for c, counts in mappings.items()
                if counts.most_common(1)[0][1] > sum(counts.values()) / 2}
    anomalous = [p for p in pairs if p['compiled_entry'] in dominant and p['native_entry'] != dominant[p['compiled_entry']]]
    exchanged, explained = [], set()
    for index, first in enumerate(anomalous):
        for second in anomalous[index+1:]:
            if (first['native_entry'] != dominant.get(second['compiled_entry']) or
                    second['native_entry'] != dominant.get(first['compiled_entry'])):
                continue
            a, b = oins[first['compiled_offset']], oins[second['compiled_offset']]
            if (a.mnemonic != 'mov' or b.mnemonic != 'mov' or len(a.operands) != 2 or len(b.operands) != 2
                    or a.operands[0].type != X86_OP_REG or b.operands[0].type != X86_OP_REG):
                continue
            regs = {a.operands[0].reg, b.operands[0].reg}
            if len(regs) != 2:
                continue
            following = [r for r in oi if r['offset'] > max(first['compiled_offset'], second['compiled_offset'])]
            for item in following[:6]:
                insn = item['insn']
                reads, writes = insn.regs_access()
                if regs & (set(reads) | set(writes)):
                    native_offset = next((n for n, c in offset_pairs.items() if c == item['offset']), -1)
                    native_consumer = nins.get(native_offset)
                    if (insn.mnemonic in ('add', 'and', 'or', 'xor') and len(insn.operands) == 2
                            and all(op.type == X86_OP_REG for op in insn.operands)
                            and {op.reg for op in insn.operands} == regs
                            and native_consumer and insn.mnemonic == native_consumer.mnemonic):
                        exchanged.append(dict(loads=[first, second], consumer_offset=item['offset'], operation=insn.mnemonic))
                        explained.update((first['compiled_offset'], second['compiled_offset']))
                    break
                if insn.group(CS_GRP_JUMP) or insn.mnemonic == 'call':
                    break
    effective_mappings = defaultdict(Counter)
    for pair in pairs:
        if pair['compiled_offset'] not in explained:
            effective_mappings[pair['compiled_entry']][pair['native_entry']] += 1
    diagnoses = []
    explanations = {
        'frame-size': ('The observed prologue reserves different stack storage.', 'Inspect extra homes and temporaries; preserve flags and real variable structure.'),
        'frame-base/saved-registers': ('Frame-pointer use or saved registers differs.', 'Check retained values and register pressure before changing local declarations.'),
        'slot-placement': ('Aligned accesses consistently use different normalized homes.', 'Review reference order and competing lifetimes; raw ESP displacement alone is insufficient.'),
        'slot-order': ('The inferred home mapping reverses at least one slot pair.', 'Use measured RTM home weights and first-reference history; declaration order is not a general rule.'),
        'reuse-or-variable-structure': ('Access votes split or merge homes.', 'Distinguish reuse from subobjects, source copies and bad alignment; inspect the named access windows.'),
        'variable-width/structure': ('Corresponding homes have different observed access widths.', 'Check member types and scalar versus aggregate structure; do not infer object size from adjacent slots.'),
        'direct-byte-liveness': ('Direct stack-byte liveness differs at paired instructions.', 'Find the first changed definition/use; escaped addresses and indirect aliases prevent source-lifetime proof.'),
        'spill-vs-register': ('A paired operand uses stack memory on one side and a register on the other.', 'Review value flow and retained values across calls before inferring an actual spill.'),
        'temporary-or-unnamed-storage': ('The listing identifies temporary names or leaves storage unnamed.', 'Check implicit conversions and inlining; unnamed storage may also be a spill or save.'),
        'incomplete-stack-model': ('Some ESP coordinates or CFG successors cannot be established.', 'Resolve the call ABI or indirect jump first; unknown accesses do not vote in slot correspondence.'),
        'commutative-load-order': ('Mostly stable homes have isolated exchanged reads feeding one commutative operation.', 'Inspect expression/reference order; this is not a global slot permutation or evidence of changed reuse.'),
        'exception-frame-structure': ('Accesses to the x86 exception registration chain differ.', 'Inspect real EH/RAII context and implicit registration storage; equal local-area sizes can still hide different frames.'),
    }
    def add(kind, evidence, certainty='observed'):
        explanation, next_check = explanations[kind]
        diagnoses.append(dict(kind=kind, certainty=certainty, evidence=evidence, explanation=explanation, next_check=next_check))
    if native['local_allocation'] != ours['local_allocation']:
        add('frame-size', {'native': native['local_allocation'], 'compiled': ours['local_allocation']})
    if native['saved_registers'] != ours['saved_registers'] or native['ebp_frame'] != ours['ebp_frame']:
        add('frame-base/saved-registers', {'native': native['saved_registers'], 'compiled': ours['saved_registers']})
    if len(native['seh_chain_operations']) != len(ours['seh_chain_operations']):
        add('exception-frame-structure', {'native': native['seh_chain_operations'], 'compiled': ours['seh_chain_operations']})
    if exchanged:
        add('commutative-load-order', exchanged, 'candidate; inspect consumer value flow')
    stable = {c: next(iter(v)) for c, v in effective_mappings.items() if len(v) == 1}
    if any(c != n for c, n in stable.items()):
        add('slot-placement', [{'compiled_entry': c, 'native_entry': n} for c, n in sorted(stable.items()) if c != n], 'aligned-access inference')
    order = sorted(stable)
    if any(stable[a] > stable[b] for a, b in zip(order, order[1:])):
        add('slot-order', stable, 'aligned-access inference')
    reverse = defaultdict(list)
    for c, n in stable.items():
        reverse[n].append(c)
    reuse = {'one_compiled_to_many_native': {c: dict(v) for c, v in effective_mappings.items() if len(v) > 1},
             'many_compiled_to_one_native': {n: cs for n, cs in reverse.items() if len(cs) > 1}}
    if any(reuse.values()):
        add('reuse-or-variable-structure', reuse, 'candidate; inspect alignment and subobjects')
    nslots = {r['entry_offset']: r for r in native['slots']}
    cslots = {r['entry_offset']: r for r in ours['slots']}
    lifetime = []
    for c, n in stable.items():
        ns, cs = nslots[n], cslots[c]
        if ns['widths'] != cs['widths']:
            add('variable-width/structure', {'native_entry': n, 'compiled_entry': c, 'native_widths': ns['widths'], 'compiled_widths': cs['widths']})
        mapped = {offset_pairs[x] for x in ns['live_at'] if x in offset_pairs}
        observed = set(cs['live_at']) & set(offset_pairs.values())
        if mapped != observed:
            lifetime.append(dict(compiled_entry=c, native_entry=n, native_live_mapped=sorted(mapped), compiled_live=sorted(observed)))
    if lifetime:
        add('direct-byte-liveness', lifetime, 'candidate; machine liveness is not source lifetime')
    if register_candidates:
        add('spill-vs-register', register_candidates, 'candidate; requires value-flow review')
    temporaries = sorted({r['name'] for r in ours['events'] if r['name'] and re.match(r'(?:\$T|tv\d)', r['name'])})
    unnamed = [r for r in ours['slots'] if not r['names'] and r['entry_offset'] < 0]
    if temporaries or unnamed:
        add('temporary-or-unnamed-storage', {'compiler_names': temporaries, 'unnamed_entry_offsets': [r['entry_offset'] for r in unnamed]}, 'names observed; unnamed storage may also be spills')
    if native['warnings'] or ours['warnings']:
        add('incomplete-stack-model', {'native': native['warnings'], 'compiled': ours['warnings']})
    return dict(schema_version=1, diagnostic_only=True, coordinate='signed bytes from entry ESP, before return-address pop',
                native=native, compiled=ours, correspondences=pairs,
                slot_votes={str(c): dict(v) for c, v in sorted(mappings.items())},
                named_native_votes={k: dict(v) for k, v in sorted(names.items())},
                debug_locals=list(debug_locals), diagnoses=diagnoses,
                limits=['Alignment supplies hypotheses, not variable identity.',
                        'Final memory references are not C2 pre-tail-merge weights or dynamic execution counts.',
                        'Listing names can be absent for register, optimized-out and inline locals.',
                        'CodeView block scopes do not describe optimized live ranges or reuse intervals.',
                        'Unknown calls invalidate ESP; EBP survives only under the ordinary x86 callee-save ABI.',
                        'No source fix or match acceptance follows automatically from this report.'])


def _frame_cleanup(symbol):
    # MSVC C decoration, or explicit C++ free-function cdecl only. No guess for
    # thiscall/fastcall, function pointers or import signatures without decoration.
    match = re.fullmatch(r'_[^@]+@(\d+)', symbol)
    if match:
        return int(match[1])
    if re.fullmatch(r'_[^@?]+', symbol) or re.search(r'@@YA', symbol):
        return 0
    return None


def _frame_call_inputs(native, section, row, state):
    compiled = {}
    insns, _ = _decode(section['data'], 0, section['relocations'])
    for index, item in enumerate(insns):
        if item['insn'].mnemonic != 'call':
            continue
        for ref in item['relocation_ranges']:
            cleanup = _frame_cleanup(ref['symbol'])
            if re.search(r'chkstk|alloca_probe', ref['symbol']):
                previous = insns[index-1]['insn'] if index else None
                if previous and previous.mnemonic == 'mov' and previous.op_str.startswith('eax, ') and previous.operands[1].type == X86_OP_IMM:
                    compiled[item['offset']] = -int(previous.operands[1].imm)
            elif cleanup is not None:
                compiled[item['offset']] = cleanup
    symbols = {int(r['rva'], 0): r['symbol'] for r in state['functions'] if r['target'] == row['target']}
    original = {}
    insns, _ = _decode(native, int(row['rva'], 0))
    for item in insns:
        if item['insn'].mnemonic == 'call':
            target = _target_offset(item, 0)
            cleanup = _frame_cleanup(symbols.get(target, ''))
            if cleanup is not None:
                original[item['offset']] = cleanup
    return original, compiled


def _add_frame_report(result, row, object_record, state, native, section):
    listing = frame_listing(object_record['frame_listing'], row['symbol'])
    original, compiled = _frame_call_inputs(native, section, row, state)
    locals_, debug = [], {'requested': bool(object_record.get('frame_debug_object'))}
    if debug['requested']:
        obj = COFF(object_record['frame_debug_object'])
        contribution = obj.function(row['symbol'])
        debug['code_and_relocations_equal'] = (contribution['data'] == section['data'] and
                                               contribution['relocations'] == section['relocations'])
        if debug['code_and_relocations_equal']:
            try:
                locals_ = frame_cv4_locals(obj, row['symbol'])
            except ValueError as exc:
                debug['error'] = str(exc)
    result['frame'] = frame_correspondence(native, section['data'], native_base=int(row['rva'], 0),
                                           relocations=section['relocations'], listing=listing,
                                           native_call_cleanup=original, compiled_call_cleanup=compiled,
                                           debug_locals=locals_)
    result['frame']['debug_sidecar'] = debug
    result['frame']['call_cleanup_inputs'] = {'native': original, 'compiled': compiled,
        'scope': 'ABI inferred from recorded same-target symbol spellings and COFF call relocations; diagnostic input, not independent ABI proof'}
    if locals_:
        result['frame']['debug_sidecar']['location_scope'] = 'advisory raw CodeView coordinates; optimized caller-home records can be stale; instruction/listing coordinates take precedence'
        analysis = result['frame']['compiled']
        for local in locals_:
            observed = [s for s in analysis['named_slots'] if re.sub(r'\$\d*$', '', s['name']).lstrip('_') == local['name']]
            if len(observed) != 1 or local['location_kind'] != 'frame':
                continue
            local['observed_named_entry_offsets'] = observed[0]['entry_offsets']
            bases = analysis['ebp_entry_origins'] if analysis['ebp_frame'] else [0]
            if len(bases) == 1:
                local['advisory_entry_offset'] = local['displacement'] + bases[0]
                local['location_agrees_with_named_accesses'] = local['advisory_entry_offset'] in observed[0]['entry_offsets']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", nargs="?", help="one recovery function ID")
    parser.add_argument("--ids-file", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--frame", action="store_true", help="explain frames with a freshly emitted VC5 /FAcs listing")
    parser.add_argument("--frame-debug", action="store_true", help="with --frame, compile a /Z7 sidecar; attach locals only if code and relocations agree")
    parser.add_argument("--artifact-cache", type=Path, help="diagnostic TU/artifact cache directory (default: work/tu_artifacts)")
    parser.add_argument("--full", action="store_true", help="print each aligned instruction pair")
    args = parser.parse_args(argv)
    if args.frame_debug and not args.frame:
        parser.error("--frame-debug requires --frame")
    if args.ids_file:
        if args.id or not args.output:
            parser.error("batch mode requires --ids-file and --output, with no positional ID")
        run_batch(_load_ids(args.ids_file), args.output.resolve() if args.output.is_absolute() else ROOT / args.output,
                  frame=args.frame, frame_debug=args.frame_debug, cache_root=args.artifact_cache)
        return 0
    if not args.id or args.output:
        parser.error("single-row mode requires one ID; --output is for batch mode")
    state, rows = _load_rows([args.id])
    groups, objects, errors, calls = _compile_groups(rows, frame=args.frame, frame_debug=args.frame_debug,
                                                     cache_root=args.artifact_cache)
    key = next(iter(groups))
    if key in errors:
        raise RuntimeError(errors[key])
    row = rows[0]
    result = _classify_row(row, objects[key], state, keep_listing=args.full)
    if args.full:
        print(json.dumps(result, indent=2))
    else:
        display = {key: value for key, value in result.items() if key != "listing"}
        display.update(id=row["id"], source=row["source"], compiler_calls=calls)
        print(json.dumps(display, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
