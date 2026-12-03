"""Read-only TU artifacts, typed residual obligations, and packet primitives.

Artifacts and diagnostics live under ignored work/ caches. They are disposable
planning aids and never participate in recovery-state publication or strict
acceptance. Input identity is deliberately conservative: literal include
closure, ordered flags, compiler files, and relevant search-directory
membership are pinned. It is not a claim to store preprocessor output.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
import threading
import time
import uuid

from env import ROOT


ARTIFACT_SCHEMA = 1
DIAGNOSTIC_SCHEMA = 1
OBLIGATION_SCHEMA = 1
PACKET_SCHEMA = 1
ARTIFACT_DOMAIN = "hercules-tu-artifact-v1"
_LOCK = threading.Lock()
_KEY_LOCKS: dict[str, threading.Lock] = {}
_STATS_LOCK = threading.Lock()
_STATS = {"artifact_hits": 0, "artifact_misses": 0,
          "diagnostic_hits": 0, "diagnostic_misses": 0,
          "invalid_records": 0}


def _encoded(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _bump(name):
    with _STATS_LOCK:
        _STATS[name] += 1


def content_key(domain: str, inputs, *, schema=1) -> str:
    """Return a versioned, domain-separated content address."""
    if not isinstance(domain, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", domain):
        raise ValueError("Cache domain must be a simple lowercase identifier")
    return _sha(_encoded({"schema": int(schema), "domain": domain, "inputs": inputs}))


def _atomic_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", delete=False) as stream:
            name = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if name is not None:
            name.unlink(missing_ok=True)


def _atomic_json(path: Path, value) -> None:
    _atomic_bytes(path, json.dumps(value, indent=2, sort_keys=True).encode("utf-8") + b"\n")


@contextmanager
def _key_lock(cache_root: Path, key: str):
    """Serialize equal builds in this process and publish cross-process atomically."""
    with _LOCK:
        lock = _KEY_LOCKS.setdefault(str(cache_root.resolve()) + ":" + key, threading.Lock())
    with lock:
        lock_path = cache_root / "locks" / (key + ".lock")
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        token = uuid.uuid4().hex
        deadline = time.monotonic() + 120
        while True:
            try:
                with lock_path.open("x", encoding="ascii") as stream:
                    stream.write(token)
                break
            except FileExistsError:
                try:
                    if time.time() - lock_path.stat().st_mtime > 3600:
                        lock_path.unlink(missing_ok=True)
                        continue
                except FileNotFoundError:
                    continue
                if time.monotonic() >= deadline:
                    raise TimeoutError("Timed out waiting for TU artifact cache lock " + key)
                time.sleep(0.05)
        try:
            yield
        finally:
            try:
                if lock_path.read_text(encoding="ascii") == token:
                    lock_path.unlink(missing_ok=True)
            except OSError:
                pass


def _include_dirs(flags, toolchain):
    result = []
    index = 0
    while index < len(flags):
        flag = str(flags[index])
        if flag.startswith(("/I", "-I")):
            value = flag[2:]
            if not value:
                index += 1
                if index == len(flags):
                    raise ValueError("Missing include path")
                value = str(flags[index])
            path = Path(value.strip('"'))
            if not path.is_absolute():
                raise ValueError("TU artifact caching requires absolute include paths")
            result.append(path.resolve())
        index += 1
    result.append((Path(toolchain) / "include").resolve())
    return result


def _membership(path: Path):
    """Capture search-path membership so newly shadowing includes invalidate."""
    path = path.resolve()
    if not path.is_dir():
        return {"path": str(path), "exists": False, "entries": []}
    entries = []
    for base, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if not (Path(base) / d).is_symlink())
        here = Path(base)
        entries.extend((here / name).relative_to(path).as_posix() + "/" for name in dirs)
        entries.extend((here / name).relative_to(path).as_posix() for name in files)
    return {"path": str(path), "exists": True, "entries": sorted(entries)}


def input_identity(source, flags, toolchain=None):
    """Pin ordered compile context, compiler identity and literal include inputs."""
    import match

    source = Path(source).resolve()
    toolchain = Path(toolchain or match.DEFAULT_TOOLCHAIN).resolve()
    flags = [str(flag) for flag in flags]
    context = match.compile_inputs(source, flags, toolchain)
    manifest_path = match.ROOT / "toolchains/manifest.json"
    manifest_data = manifest_path.read_bytes()
    manifest_hash = _sha(manifest_data)
    manifest = json.loads(manifest_data.decode("utf-8"))
    entries = [entry for entry in manifest.get("toolchains", [])
               if entry.get("directory") == toolchain.name]
    if len(entries) != 1:
        raise ValueError("Unpinned toolchain; record and review its provenance first")
    toolchain_id = entries[0]["id"]
    compiler_files = []
    for row in entries[0].get("files", []):
        path = toolchain / row["path"]
        if not path.is_file():
            raise ValueError("Toolchain identity changed: " + str(path))
        actual = _sha(path.read_bytes())
        if actual != row.get("sha256"):
            raise ValueError("Toolchain identity changed: " + str(path))
        compiler_files.append({"path": row["path"], "sha256": actual})
    search_dirs = _include_dirs(flags, toolchain)
    # Quoted includes search each including file's directory before /I paths.
    # Record those directories too, so a newly added earlier candidate is a miss.
    search_dirs.extend(Path(path).parent for path in context)
    ordered_search = []
    seen = set()
    for path in search_dirs:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            ordered_search.append(_membership(resolved))
    closure = [{"path": str(path.resolve()), "sha256": digest}
               for path, digest in sorted(context.items(), key=lambda pair: str(pair[0]).casefold())]
    payload = {"schema": ARTIFACT_SCHEMA, "source": str(source), "flags": flags,
               "compiler": {"id": toolchain_id, "path": str(toolchain),
                            "manifest_sha256": manifest_hash, "files": compiler_files},
               "include_closure": closure, "ordered_include_search": ordered_search}
    return {"identity": content_key("preprocessed-input-identity-v1", payload), "payload": payload}


def inspect_object(object_path):
    """Return complete section/contribution and relocation inventory."""
    from coff import COFF

    coff = COFF(object_path)
    sections = []
    for index, section in enumerate(coff.sections, 1):
        sections.append({"index": index, "name": section["name"], "size": section["size"],
                         "flags": section["flags"], "data_sha256": _sha(section["data"]),
                         "relocations": [dict(r) for r in section["relocations"]]})
    symbols = [{"index": index, "name": symbol["name"], "value": symbol["value"],
                "section": symbol["section"], "type": symbol["type"],
                "storage": symbol["storage"],
                "aux_sha256": _sha(b"".join(symbol.get("aux", ())))}
               for index, symbol in sorted(coff.symbols.items())]
    inventory = {"sections": sections, "symbols": symbols}
    return inventory | {"inventory_sha256": _sha(_encoded(inventory))}


def _valid_bundle(record_path: Path, cache_root: Path, expected_key: str):
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
        if (record.get("schema_version") != ARTIFACT_SCHEMA or record.get("domain") != ARTIFACT_DOMAIN or
                record.get("cache_key") != expected_key or record.get("read_only") is not True):
            raise ValueError("bundle identity mismatch")
        for field in ("object", "listing"):
            path = (cache_root / record[field]).resolve()
            if not path.is_relative_to(cache_root.resolve()) or _sha(path.read_bytes()) != record[field + "_sha256"]:
                raise ValueError("bundle " + field + " hash mismatch")
        object_path = (cache_root / record["object"]).resolve()
        inventory = inspect_object(object_path)
        if inventory != record["inventory"]:
            raise ValueError("bundle COFF inventory mismatch")
        return record | {"object_path": object_path,
                         "listing_path": (cache_root / record["listing"]).resolve()}, True
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        _bump("invalid_records")
        return None, False


def load_bundle(source, flags, *, toolchain=None, cache_root=None,
                backend_id="match.compile_source", listing_schema=1):
    """Load a current bundle without compiling; useful for warm-only preflight."""
    import match

    source = Path(source).resolve()
    flags = [str(flag) for flag in flags]
    toolchain = Path(toolchain or match.DEFAULT_TOOLCHAIN).resolve()
    cache_root = Path(cache_root or ROOT / "work/tu_artifacts").resolve()
    identity = input_identity(source, flags, toolchain)
    key = content_key(ARTIFACT_DOMAIN, {"input_identity": identity["identity"], "flags": flags,
                                        "backend": backend_id, "listing_schema": listing_schema})
    index = cache_root / "bundles" / (key + ".json")
    bundle, valid = _valid_bundle(index, cache_root, key)
    if valid:
        _bump("artifact_hits")
        return bundle
    return None


def build_bundle(source, flags, *, toolchain=None, cache_root=None, compile_fn=None,
                 backend_id="match.compile_source", listing_schema=1):
    """Build/load one immutable object, listing, input identity, and COFF inventory.

    Every bundle includes /FAcs output so listing and object share a single
    compiler invocation. Unsupported include/preprocessor modes fail closed.
    """
    import match

    source = Path(source).resolve()
    flags = [str(flag) for flag in flags]
    toolchain = Path(toolchain or match.DEFAULT_TOOLCHAIN).resolve()
    cache_root = Path(cache_root or ROOT / "work/tu_artifacts").resolve()
    cache_root.mkdir(parents=True, exist_ok=True)
    identity = input_identity(source, flags, toolchain)
    key = content_key(ARTIFACT_DOMAIN, {"input_identity": identity["identity"], "flags": flags,
                                        "backend": backend_id, "listing_schema": listing_schema})
    index = cache_root / "bundles" / (key + ".json")
    with _key_lock(cache_root, key):
        cached, valid = _valid_bundle(index, cache_root, key)
        if valid:
            _bump("artifact_hits")
            return cached, True
        _bump("artifact_misses")
        compile_fn = compile_fn or match.compile_source
        staging_root = cache_root / "staging"
        staging_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=key[:12] + "-", dir=staging_root) as stage_name:
            stage = Path(stage_name)
            listing_path = stage / "listing.asm"
            compile_flags = [*flags, "/FAcs", "/Fa" + str(listing_path)]
            object_path, command = compile_fn(source, compile_flags, toolchain)
            object_path = Path(object_path).resolve()
            after = input_identity(source, flags, toolchain)
            if after != identity:
                raise ValueError("Source, include closure, compiler or include search changed during TU build")
            if not listing_path.is_file():
                raise FileNotFoundError("Compiler did not produce the requested TU listing")
            object_rel = Path("objects") / (key + ".obj")
            listing_rel = Path("listings") / (key + ".asm")
            object_dest, listing_dest = cache_root / object_rel, cache_root / listing_rel
            _atomic_bytes(object_dest, object_path.read_bytes())
            _atomic_bytes(listing_dest, listing_path.read_bytes())
            inventory = inspect_object(object_dest)
            record = {"schema_version": ARTIFACT_SCHEMA, "domain": ARTIFACT_DOMAIN,
                      "cache_key": key, "read_only": True, "source": str(source),
                      "flags": flags, "toolchain": str(toolchain),
                      "preprocessed_input_identity": identity["identity"],
                      "preprocessed_input_basis": "ordered flags, pinned compiler, literal include closure and include-search membership",
                      "input_identity": identity["payload"], "object": object_rel.as_posix(),
                      "object_sha256": _sha(object_dest.read_bytes()), "command": list(command),
                      "inventory": inventory, "listing": listing_rel.as_posix(),
                      "listing_sha256": _sha(listing_dest.read_bytes())}
            _atomic_json(index, record)
        return record | {"object_path": cache_root / object_rel,
                         "listing_path": cache_root / listing_rel}, False


def diagnostic_get(domain: str, inputs, *, cache_root=None):
    """Read a versioned immutable diagnostic; dependency changes produce a miss."""
    cache_root = Path(cache_root or ROOT / "work/tu_artifacts").resolve()
    key = content_key(domain, inputs, schema=DIAGNOSTIC_SCHEMA)
    path = cache_root / "diagnostics" / domain / (key + ".json")
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        value_bytes = _encoded(record["value"])
        if (record.get("schema_version") != DIAGNOSTIC_SCHEMA or record.get("domain") != domain or
                record.get("cache_key") != key or record.get("value_sha256") != _sha(value_bytes)):
            raise ValueError("diagnostic record integrity mismatch")
        _bump("diagnostic_hits")
        return record["value"], key
    except FileNotFoundError:
        _bump("diagnostic_misses")
        return None, key
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        _bump("invalid_records")
        _bump("diagnostic_misses")
        return None, key


def diagnostic_put(domain: str, key: str, value, *, cache_root=None):
    cache_root = Path(cache_root or ROOT / "work/tu_artifacts").resolve()
    content_key(domain, {}, schema=DIAGNOSTIC_SCHEMA)  # validate the domain before using it as a path
    if not re.fullmatch(r"[a-f0-9]{64}", key):
        raise ValueError("Invalid diagnostic cache key")
    _encoded(value)
    path = cache_root / "diagnostics" / domain / (key + ".json")
    record = {"schema_version": DIAGNOSTIC_SCHEMA, "domain": domain,
              "cache_key": key, "value_sha256": _sha(_encoded(value)), "value": value}
    with _key_lock(cache_root, key):
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
            old_value = old["value"]
            if (old.get("schema_version") == DIAGNOSTIC_SCHEMA and old.get("domain") == domain and
                    old.get("cache_key") == key and
                    old.get("value_sha256") == _sha(_encoded(old_value))):
                if old_value != value:
                    raise ValueError("Immutable diagnostic cache key produced a different value")
                return
        except FileNotFoundError:
            pass
        except (OSError, KeyError, TypeError, json.JSONDecodeError):
            pass
        _atomic_json(path, record)


def cache_stats(*, reset=False):
    with _STATS_LOCK:
        result = dict(_STATS)
        if reset:
            for key in _STATS:
                _STATS[key] = 0
    return result


def typed_obligation(result, *, helper_evidence=()):
    """Classify an existing funcdiff alignment without implying semantics."""
    classes = result.get("classes", {})
    listing = result.get("listing", ())
    coverage = {}
    for side, instruction_key, size_key in (
            ("native", "native_instruction_count", "native_size"),
            ("compiled", "compiled_instruction_count", "compiled_size")):
        size = int(result.get(size_key, 0) or 0)
        decoded = sum(len(bytes.fromhex(entry.get(side + "_bytes") or ""))
                      for entry in listing
                      if entry.get(side + "_instruction") and
                      not str(entry.get(side + "_instruction")).startswith("<undecoded:"))
        decoded = min(decoded, size)
        coverage[side] = {"decoded_bytes": decoded, "total_bytes": size,
                          "undecoded_bytes": max(0, size - decoded),
                          "complete": decoded == size,
                          "instructions": int(result.get(instruction_key, 0) or 0)}

    first = result.get("first_real_difference")
    if first is None:
        first = next((entry for entry in listing
                      if entry.get("class") != "identical" or entry.get("moved")), None)
    first_divergence = None if first is None else {
        key: first.get(key) for key in ("class", "native_offset", "compiled_offset",
                                         "native_instruction", "compiled_instruction", "moved")
        if key in first}
    comparable = {key for key, count in classes.items() if count}
    instruction_equal = (bool(result.get("size_equal")) and
                         int(result.get("native_size", 0) or 0) > 0 and
                         int(result.get("compiled_size", 0) or 0) > 0 and
                         coverage["native"]["instructions"] > 0 and
                         comparable <= {"identical", "relocation-operand only"} and
                         coverage["native"]["complete"] and coverage["compiled"]["complete"] and
                         coverage["native"]["instructions"] == coverage["compiled"]["instructions"])
    changed = comparable - {"identical", "relocation-operand only"}
    if instruction_equal:
        kind, basis = "reference-only", "decoded instructions equal; relocation/reference binding remains"
    elif helper_evidence:
        kind, basis = "helper", "explicit known-helper evidence supplied"
    elif changed and changed <= {"stack-offset only"}:
        kind, basis = "frame", "only stack-offset residue"
    elif changed and changed <= {"register only"}:
        kind, basis = "register", "only register-allocation residue"
    elif result.get("same_instruction_multiset") and result.get("reordered"):
        kind, basis = "order", "same decoded instruction multiset in a different order"
    elif changed and changed <= {"immediate only"}:
        kind, basis = "constant", "only immediate-value residue"
    else:
        kind, basis = "unknown", "mixed, branch-target, extent, or undecoded residue"
    return {"schema_version": OBLIGATION_SCHEMA, "kind": kind,
            "instruction_equal": instruction_equal,
            "route": "reference_work" if instruction_equal else "body_residue_review",
            "basis": basis, "first_divergence": first_divergence,
            "decode_coverage": coverage,
            "helper_evidence": list(helper_evidence)}


def evidence_slice(kind, items, *, limit=8):
    """Keep a deterministic role slice and identify every omitted entry."""
    rows = list(items or ())
    return {"kind": kind, "total": len(rows), "entries": rows[:limit],
            "omitted": max(0, len(rows) - limit),
            "all_entries_sha256": _sha(_encoded(rows))}


def compact_task_packet(*, task, target_listing=(), compact_diff=None,
                        referenced_types=(), bindings=(), first_obligation=None,
                        resolved_examples=(), explicit_omissions=(), token_limit=3000):
    """Build a compact task payload; the native target listing is uncounted."""
    examples = list(resolved_examples or ())[:2]
    omissions = list(explicit_omissions or ())
    if len(examples) < 2:
        omissions.append("Fewer than two resolved examples of this obligation kind are available (found " +
                         str(len(examples)) + ").")
    core = {"schema_version": PACKET_SCHEMA, "task": task,
            "compact_diff": compact_diff, "referenced_types": list(referenced_types or ()),
            "bindings": list(bindings or ()), "first_obligation": first_obligation,
            "resolved_examples": examples, "explicit_omissions": list(dict.fromkeys(omissions))}
    # UTF-8 bytes / 3 is a conservative tokenizer-independent estimate for
    # JSON-heavy packets. The listing is deliberately separate and uncounted.
    estimate = math.ceil(len(_encoded(core)) / 3)
    if estimate > token_limit:
        raise ValueError(f"Task packet exceeds {token_limit} estimated task tokens; review evidence slices")
    return core | {"target_listing": list(target_listing or ()),
                   "task_token_estimate": estimate,
                   "target_listing_tokens_excluded": True}
