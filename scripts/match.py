"""Fresh historical compile, full COFF contribution comparison, strict regression."""
import argparse
import copy
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile
import time
from functools import lru_cache
from verification_hashes import HashPool
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from inspect import signature

_INCLUDE_TEXT = ContextVar("include_text", default=None)

from env import ROOT
from evidence_keys import load_json
from pe import PE
from coff import COFF

DEFAULT_TOOLCHAIN = Path(r"C:\tools\hercules\msvc500-8abf95ce980161ad87b0b02402269cce76988953")
RAW_STATUSES = {'FUNCTION_MATCH', 'FUNCTION_MATCH_RAW'}
RELOCATED = 'FUNCTION_MATCH_RELOCATED'
ACCEPTED = RAW_STATUSES | {RELOCATED}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reference_digest(evidence):
    return digest(json.dumps(evidence, sort_keys=True, separators=(',', ':')).encode())


def accepted_rows(rows, raw_only=False):
    """Include retained RAW proofs even when the row also has legacy linked proof."""
    result = []
    for row in rows:
        if row['status'] in (RAW_STATUSES if raw_only else ACCEPTED):
            result.append(row)
        elif row.get('prior_raw_proof'):
            result.append(dict(row, status='FUNCTION_MATCH', proof=row['prior_raw_proof']))
    return result


def unit_inventory(obj, original_root=None):
    """Complete timestamp-independent object identity, not native data equality."""
    coff = COFF(obj)
    content = dict(sections=coff.sections, symbols=coff.symbols)
    if original_root is not None:
        from original_evidence import inventory_with_original_paths
        content = inventory_with_original_paths(coff, ROOT, original_root)
    return digest(json.dumps(content, sort_keys=True, default=lambda value: value.hex()).encode())


def portable_unit_inventory(obj):
    """The complete unit inventory with COFF FILE records made repository-relative.

    The only checkout-dependent bytes of the inventory are the absolute source
    paths in FILE auxiliary records; every section, relocation, other symbol and
    auxiliary record stays in the hash. Symbols are hashed as an ordered list,
    not by table index: a longer FILE path takes more auxiliary records and
    shifts every later index (relocations already name their symbols).
    """
    coff = COFF(obj)
    symbols = [copy.deepcopy(coff.symbols[index]) for index in sorted(coff.symbols)]
    for symbol in symbols:
        if symbol['storage'] != 103:
            continue
        path = Path(b''.join(symbol['aux']).rstrip(b'\0').decode('ascii'))
        if not path.is_absolute() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError('Unit inventory FILE record is outside the repository: ' + str(path))
        symbol['aux'] = [path.resolve().relative_to(ROOT.resolve()).as_posix().encode('ascii')]
    content = dict(sections=coff.sections, symbols=symbols)
    return digest(json.dumps(content, sort_keys=True, default=lambda value: value.hex()).encode())


def context_proof(context):
    return {(p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else str(p)): h
            for p, h in context.items()}


def validate_unit_proof(row, context, obj=None, original_root=None):
    proof = row.get('proof', {})
    if 'unit_inventory_sha256' in proof:
        if not proof.get('context_sha256') or context_proof(context) != proof['context_sha256']:
            raise ValueError('Accepted unit source/header context changed: ' + row['id'])
        if obj is None:
            return
        if 'unit_inventory_portable_sha256' in proof:
            # Recorded by scripts/portable_inventory.py only after the absolute-path
            # inventory reproduced exactly; that original hash stays in the proof.
            if portable_unit_inventory(obj) != proof['unit_inventory_portable_sha256']:
                raise ValueError('Accepted complete unit inventory changed: ' + row['id'])
        elif unit_inventory(obj, original_root) != proof['unit_inventory_sha256']:
            raise ValueError('Accepted complete unit inventory changed: ' + row['id'])


@lru_cache(maxsize=None)
def verify_toolchain(toolchain):
    manifest = json.loads((ROOT / "toolchains/manifest.json").read_text())
    entries = [t for t in manifest["toolchains"] if t["directory"] == toolchain.name]
    if len(entries) != 1:
        raise ValueError("Unpinned toolchain; record and review its provenance first")
    for row in entries[0]["files"]:
        path = toolchain / row["path"]
        if not path.is_file() or path.stat().st_size != row["size"] or digest(path.read_bytes()) != row["sha256"]:
            raise ValueError(f"Toolchain identity changed: {path}")
    return entries[0]["id"]


def compile_source(source, flags, toolchain=DEFAULT_TOOLCHAIN):
    toolchain_id = verify_toolchain(toolchain)
    scratch = ROOT / "build/match"
    scratch.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="compile-", dir=scratch))
    obj = output / "candidate.obj"
    env = os.environ.copy()
    env.pop("CL", None)
    env.pop("_CL_", None)
    env["PATH"] = str(toolchain / "bin") + os.pathsep + env.get("PATH", "")
    env["INCLUDE"] = str(toolchain / "include")
    env["LIB"] = str(toolchain / "lib")
    command = [str(toolchain / "bin/cl.exe"), "/nologo", "/c", "/Gy", *flags,
               "/Fo" + str(obj), str(Path(source).resolve())]
    metrics_dir = None
    metrics = os.environ.get("HERCULES_COMPILE_METRICS_DIR")
    if metrics:
        repo_root = Path(__file__).resolve().parents[1]
        requested = Path(metrics)
        metrics_dir = (requested if requested.is_absolute() else repo_root / requested).resolve()
        roots = [(repo_root / name).resolve() for name in ("work", "build")]
        if not any(root.is_relative_to(repo_root) and metrics_dir.is_relative_to(root) for root in roots):
            raise ValueError("Compile metrics directory must resolve under repository work/ or build/")
        metrics_dir.mkdir(parents=True, exist_ok=True)
        metrics_dir = metrics_dir.resolve()
        if not any(root.is_relative_to(repo_root) and metrics_dir.is_relative_to(root) for root in roots):
            raise ValueError("Compile metrics directory must resolve under repository work/ or build/")
        from datetime import datetime, timezone
        import uuid
        source_path = Path(source).resolve()
        try:
            source_hash = digest(source_path.read_bytes())
        except OSError:
            source_hash = None
        started_utc = datetime.now(timezone.utc)
        started = time.perf_counter()

        def record(returncode, error):
            event = {"command": command, "source_path": str(source_path), "source_sha256": source_hash,
                     "flags": command[4:-2], "toolchain_id": toolchain_id,
                     "started_utc": started_utc.isoformat(), "ended_utc": datetime.now(timezone.utc).isoformat(),
                     "elapsed_seconds": time.perf_counter() - started,
                     "returncode": returncode, "error": error}
            with (metrics_dir / (uuid.uuid4().hex + ".json")).open("x", encoding="utf-8") as stream:
                json.dump(event, stream, sort_keys=True)
                stream.write("\n")

        try:
            result = subprocess.run(command, env=env, cwd=output, capture_output=True, text=True)
        except BaseException as exc:
            record(None, f"{type(exc).__name__}: {exc}")
            raise
        record(result.returncode, f"compiler exited with status {result.returncode}" if result.returncode else None)
    else:
        result = subprocess.run(command, env=env, cwd=output, capture_output=True, text=True)
    (output / "compile.log").write_text(result.stdout + result.stderr)
    if result.returncode != 0 or not obj.is_file():
        raise RuntimeError(f"Historical compiler failed ({result.returncode}); see {output / 'compile.log'}")
    return obj, command


def compare(obj, symbol, target, rva, size):
    contribution = COFF(obj).function(symbol)
    actual = contribution["data"]
    pe = PE(target)
    if size <= 0 or not any(s["characteristics"] & 0x20000000 and
                           s["virtual_address"] <= rva and
                           rva + size <= s["virtual_address"] + min(s["virtual_size"], s["raw_size"])
                           for s in pe.sections):
        raise ValueError("Target interval must be wholly inside file-backed executable code")
    target_relocations = [at - rva for at, kind in pe.relocations_in(rva - 3, rva + size)]
    expected = pe.read_rva(rva, size)
    differences = [i for i in range(max(len(expected), len(actual)))
                   if expected[i:i+1] != actual[i:i+1]]
    regions = []
    for offset in differences:
        if regions and regions[-1][1] == offset:
            regions[-1][1] = offset + 1
        else:
            regions.append([offset, offset + 1])
    relocations = contribution["relocations"]
    exact = expected == actual and not relocations and not target_relocations
    return {"exact": exact, "scope": "complete relocation-free function COFF contribution",
            "target_size": len(expected), "compiled_size": len(actual),
            "target_sha256": digest(expected), "compiled_sha256": digest(actual),
            "different_bytes": len(differences), "mismatch_regions": regions,
            "relocations": relocations, "target_relocations": target_relocations,
            "object": str(obj.resolve())}


def check(row, source=None, toolchain=DEFAULT_TOOLCHAIN, original_root=None):
    from profile_history import history_inputs
    profile_inputs = history_inputs(row, ROOT)
    # Source and acceptance state remain local to this worktree. Only the
    # read location of the hash-pinned original may come from another checkout.
    target = (Path(original_root).resolve() if original_root is not None else ROOT) / row["target"]
    if digest(target.read_bytes()) != row["target_sha256"]:
        raise ValueError(f"Target hash mismatch: {target}")
    canonical = source is None
    source = Path(source) if source else ROOT / row["source"]
    source_before = source.read_bytes()
    if canonical and row["status"] == "FUNCTION_MATCH" and digest(source_before) != row["proof"]["source_sha256"]:
        raise ValueError("Canonical source differs from accepted proof; review and promote it before verification")
    context = compile_inputs(source, row['flags'], toolchain) if row.get('proof', {}).get('unit_inventory_sha256') else {}
    if context:
        validate_unit_proof(row, context)
    obj, command = compile_source(source, row["flags"], toolchain)
    if source.read_bytes() != source_before:
        raise ValueError("Source changed during compilation")
    result = compare(obj, row["symbol"], target, int(row["rva"], 0), row["size"])
    if digest(target.read_bytes()) != row["target_sha256"]:
        raise ValueError("Target changed during verification")
    if context:
        if compile_inputs(source, row['flags'], toolchain) != context:
            raise ValueError('Compile context changed during verification')
        validate_unit_proof(row, context, obj, original_root)
    if history_inputs(row, ROOT) != profile_inputs:
        raise ValueError('Compiler profile reviews changed during verification: ' + row['id'])
    result.update(id=row["id"], source_sha256=digest(source_before), command=command,
                  toolchain=verify_toolchain(toolchain))
    if original_root is not None:
        result["read_only_original_path"] = str(target.resolve())
    return result


def compile_inputs(source, flags, toolchain):
    """Conservative literal-include closure; unsupported input modes fail closed.

    Visit even inactive literal includes. This is not a preprocessor and must not
    silently certify macro includes, forced includes, PCHs or response files.
    """
    include_dirs = []
    index = 0
    while index < len(flags):
        flag = flags[index]
        if flag.startswith(('/I', '-I')):
            value = flag[2:]
            if not value:
                index += 1
                if index == len(flags):
                    raise ValueError('Missing include path')
                value = flags[index]
            path = Path(value.strip('"'))
            if not path.is_absolute():
                raise ValueError('Grouped verification requires absolute include paths')
            include_dirs.append(path)
        elif not re.fullmatch(r'[/-](?:O[12dx]|O[bgistwy][12+-]?|G[3456dryzX]|G[fy][+-]?|W[0-4]|WX|w|Z[ade]|MTd?|MLd?|MDd?|TC|TP|D[^\s]+|U\w+)', flag):
            raise ValueError('Unsupported grouped compile input flag: ' + flag)
        index += 1
    include_dirs.append(toolchain / 'include')
    result, absent, shipped = {}, [], (toolchain / 'include').resolve()

    def visit(path):
        path = path.resolve()
        if path in result:
            return
        data = path.read_bytes()
        sha = digest(data)
        result[path] = sha
        cache = _INCLUDE_TEXT.get()
        if cache is not None and sha in cache:
            directives = cache[sha]
        else:
            text = data.decode('latin1').replace('\\\r\n', '').replace('\\\n', '')
            # Lexical facts depend only on these freshly read bytes. Include
            # search, missing candidates and resolved OS paths are never cached.
            text = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
                          lambda m: ' ' + '\n' * m[0].count('\n') if m[0].startswith('/') else m[0], text, flags=re.S)
            directives = tuple((m[1], m[2], re.fullmatch(r'"([^"\n]+)"|<([^>\n]+)>', m[2].strip()))
                               for m in re.finditer(r'^\s*#\s*(include\w*|import)\b\s*([^\n]*)', text, re.M))
            if cache is not None:
                cache[sha] = directives
        for kind, body, name in directives:
            if kind != 'include' or name is None:
                raise ValueError('Unsupported include directive in ' + str(path))
            roots = ([path.parent] if name[1] else []) + include_dirs
            choices = [root / (name[1] or name[2]) for root in roots]
            found = next((p for p in choices if p.is_file()), None)
            if found is None:
                # A pinned toolchain header may name a file the toolchain never shipped (d3d.h: "d3dcom.h" for
                # non-Windows). An active one is fatal to CL (C1083), so an accepted object proves it was skipped,
                # and a file that appears later is refused below or becomes an unexpected input.
                if path.is_relative_to(shipped) and name[1]:
                    absent.append((path, name[1]))
                    continue
                raise ValueError('Unresolved include in ' + str(path) + ': ' + body)
            visit(found)
    visit(source)
    # CL also searches the folders of the files that include a header.
    for path, name in absent:
        if any((folder / name).is_file() for folder in {p.parent for p in result}):
            raise ValueError('Unresolved include in ' + str(path) + ': "' + name + '"')
    return result


class ReferenceSnapshot:
    """One phase's immutable evidence reads, never a persisted acceptance cache.

    Verification still hashes all frozen inputs at its original guard points.
    Publication starts another snapshot and checks it again before writing.
    """
    def __init__(self, original_root=None, historical_evidence=None):
        self.files = {}
        self.documents = {}
        self.pin_paths = {}
        self.original_root = original_root
        self.historical_evidence = historical_evidence or {}

    def read(self, path, row):
        snapshots = dict(self.historical_evidence)
        snapshots.update(row.get('proof', {}).get('reference_snapshots', {}))
        path = (ROOT / path).resolve()
        if not path.is_relative_to(ROOT.resolve()):
            raise ValueError('Reference bindings must be repository evidence')
        cache_key = (path, reference_digest(snapshots))
        if cache_key not in self.documents:
            content = path.read_bytes()
            actual = digest(content)
            if path in self.files and self.files[path] != actual:
                raise ValueError('Independent reference input changed during verification: ' + str(path))
            self.files[path] = actual
            document = load_json(content)
            if document.get('schema') != 1 or not document.get('evidence_files'):
                raise ValueError('Reference bindings need versioned, pinned independent evidence')
            observed = {path: actual}
            from evidence_keys import canonical_keys
            keys = canonical_keys(document['evidence_files'])
            for name, expected in document['evidence_files'].items():
                if not isinstance(expected, str):
                    # Preserve the legacy pin-mismatch refusal for malformed
                    # JSON values, including unhashable lists/dictionaries.
                    item, original = self._resolve_pin(name, expected, keys[name], snapshots)
                else:
                    redirect = {name: snapshots[name]} if name in snapshots else {}
                    key = (name, expected, reference_digest(redirect))
                    if key not in self.pin_paths:
                        item, original = self._resolve_pin(name, expected, keys[name], snapshots)
                        self.pin_paths[key] = keys[name], item, original, redirect
                    _, item, original, _ = self.pin_paths[key]
                if item not in self.files:
                    self.files[item] = digest(item.read_bytes())
                if self.files[item] != expected:
                    raise ValueError('Independent reference evidence changed: ' + name)
                observed[item] = expected
            identity = {k: v for k, v in document.items() if k not in ('functions', 'evidence_files')}
            context = dict(files=document['evidence_files'], identity_sha256=reference_digest(identity))
            self.documents[cache_key] = document, context, observed
        document, context, observed = self.documents[cache_key]
        from masked import binding_records
        binding_records(document['functions'][row['id']])
        # Callers cannot alter a later row's frozen metadata by mutating a result.
        return copy.deepcopy(document['functions'][row['id']]), copy.deepcopy(context), dict(observed)

    def _resolve_pin(self, name, expected, relative, snapshots):
        from evidence_keys import confined_path, external_parts, key_identity
        from original_evidence import original_evidence_path
        from reviewed_evidence import snapshot_path
        outside = 'Reference evidence must be repository evidence or pinned SDK inputs, independent of recovery state'
        # The pinned provenance itself is confined (OS identity per component) BEFORE any
        # historical redirect may replace it.
        if relative is None:
            parts = external_parts(name, DEFAULT_TOOLCHAIN)
            if parts is None:
                raise ValueError(outside + ': ' + name)
            item, original = confined_path(DEFAULT_TOOLCHAIN, parts), False
        else:
            item, original = original_evidence_path(ROOT, name, self.original_root)
            state = ROOT / 'recovery.json'
            if (key_identity(relative) == 'recovery.json' or
                    (item.exists() and state.exists() and item.samefile(state))):
                raise ValueError(outside)
        if not original and not any(item.is_relative_to(root.resolve()) for root in (ROOT, DEFAULT_TOOLCHAIN)):
            raise ValueError(outside)
        historical = snapshot_path(ROOT, name, expected, snapshots)
        if historical is not None:
            item, original = historical, False
        if (not original and not any(item.is_relative_to(root.resolve()) for root in (ROOT, DEFAULT_TOOLCHAIN)) or
                item == ROOT / 'recovery.json'):
            raise ValueError(outside)
        return item, original

    def assert_paths_unchanged(self):
        # Memoization is confined to this snapshot. Recheck every original
        # provenance and redirect against OS identity at the final guard.
        for (name, expected, _), (relative, item, original, snapshots) in self.pin_paths.items():
            if self._resolve_pin(name, expected, relative, snapshots) != (item, original):
                raise ValueError('Independent reference input changed during verification: ' + str(item))

    def assert_unchanged(self):
        self.assert_paths_unchanged()
        for path, expected in self.files.items():
            if digest(path.read_bytes()) != expected:
                raise ValueError('Independent reference input changed during verification: ' + str(path))


def reference_inputs(path, row, *, snapshot=None):
    """Read reviewed evidence, never infer bindings from the caller's operands."""
    return (snapshot if snapshot is not None else ReferenceSnapshot()).read(path, row)


def _freeze_compile_contexts(keys, toolchain):
    """Independent initial include scans; join before the first hash guard."""
    keys = tuple(keys)
    if len(keys) < 2:
        return {key: compile_inputs(*key, toolchain) for key in keys}
    # The lexical cache contains only freshly hashed byte-derived facts. All
    # filesystem reads, include searches and resolutions still happen per scan.
    cache = _INCLUDE_TEXT.get()
    with ThreadPoolExecutor(max_workers=7, initializer=lambda: _INCLUDE_TEXT.set(cache)) as pool:
        return dict(zip(keys, pool.map(lambda key: compile_inputs(*key, toolchain), keys)))


def verify_rows(rows, toolchain=DEFAULT_TOOLCHAIN, original_root=None, relocation_candidates=None,
                historical_evidence=None):
    # Initial include scans join before any hash worker starts. Compilations,
    # comparisons, cross-row reviews and guard barriers retain their ordering.
    # Context exit joins workers on both success and refusal.
    token = _INCLUDE_TEXT.set({})
    try:
        with HashPool() as guard_pool:
            return _verify_rows(rows, toolchain, original_root, relocation_candidates,
                                historical_evidence, guard_pool)
    finally:
        _INCLUDE_TEXT.reset(token)


def _verify_rows(rows, toolchain=DEFAULT_TOOLCHAIN, original_root=None, relocation_candidates=None,
                historical_evidence=None, guard_pool=None):
    """One fresh compile per immutable source/ordered-profile group, per run only."""
    from profile_history import history_inputs
    profile_inputs = {row['id']: history_inputs(row, ROOT) for row in rows}
    started = time.perf_counter()
    toolchain = toolchain.resolve()
    manifest = ROOT / 'toolchains/manifest.json'
    manifest_before = manifest.read_bytes()
    verify_toolchain.cache_clear()
    toolchain_id = verify_toolchain(toolchain)
    pending = relocation_candidates or {}
    if not set(pending) <= {r['id'] for r in rows}:
        raise ValueError('Relocation candidates must be included in verification')
    groups, targets, references, evidence_inputs = {}, {}, {}, {}
    storage_profiles, storage_evidence, alias_records = {}, {}, {}
    from initialized_owner import PROFILE as INITIALIZED_OWNER
    from zero_section_member import PROFILE as ZERO_MEMBER
    initialized_profiles = {}
    zero_member_profiles = {}
    member_records = {}
    reference_snapshot = ReferenceSnapshot(original_root, historical_evidence)
    for row in rows:
        source, target = (ROOT / row['source']).resolve(), ((original_root or ROOT) / row['target']).resolve()
        if row['status'] not in ACCEPTED and row['id'] not in pending:
            raise ValueError('Strict verification requires accepted rows')
        if digest(source.read_bytes()) != row['proof']['source_sha256']:
            raise ValueError('Canonical source differs from accepted proof: ' + row['id'])
        if target in targets and targets[target] != row['target_sha256']:
            raise ValueError('Conflicting target identities')
        targets[target] = row['target_sha256']
        if row['status'] == RELOCATED or row['id'] in pending:
            path = pending.get(row['id']) or row['proof']['bindings_path']
            binding, evidence, observed = reference_inputs(path, row, snapshot=reference_snapshot)
            references[row['id']] = (binding, evidence, path)
            records = binding.get('symbols', {})
            if not isinstance(records, dict) or any(not isinstance(record, dict) for record in records.values()):
                raise ValueError('Invalid reference symbol records')
            for name, record in records.items():
                if 'access_profile' in record:
                    from fixed_disp32 import access_form
                    access_form(record)
                if record.get('data_profile') == 'file-data-owner-v1':
                    from file_data_owner import owner_profile as file_data_owner, review_inputs as file_data_review
                    storage_profiles[(row['id'], name)] = file_data_owner(record, name, ROOT)
                    storage_evidence[row['id']] = observed
                    file_data_review(record, name, row, rows,
                                     set(pending))
                if record.get('data_profile') == INITIALIZED_OWNER:
                    from initialized_owner import owner_profile as initialized_profile
                    profile = initialized_profile(record, name, ROOT)
                    storage_profiles[(row['id'], name)] = profile
                    initialized_profiles[(row['id'], name)] = (profile[0], (*profile[1], '/Z7'))
                    storage_evidence[row['id']] = observed
                if record.get('kind') == 'bss':
                    if record.get('owner_storage') == 'complete-owner-member-v1':
                        from member_storage import owner_wrapper, profile as member_profile
                        member_profile(record, name)
                        storage_profiles[(row['id'], name)] = owner_wrapper(record, name, ROOT)
                        storage_evidence[row['id']] = observed
                        member_records[(row['id'], name)] = record
                    elif record.get('owner_storage') == ZERO_MEMBER:
                        from zero_section_member import owner_profile
                    elif 'alias_profile' in record:
                        from storage_alias_byte import owner_profile
                    else:
                        from zero_storage import owner_profile
                    if (row['id'], name) not in member_records:
                        storage_profiles[(row['id'], name)] = owner_profile(record, name, ROOT)
                        storage_evidence[row['id']] = observed
                    if record.get('owner_storage') == ZERO_MEMBER:
                        profile = storage_profiles[(row['id'], name)]
                        zero_member_profiles[(row['id'], name)] = (profile[0], (*profile[1], '/Z7'))
                    if (row['id'], name) not in member_records and record['owner']['symbol'] != name:
                        if 'alias_profile' in record:
                            from storage_alias_byte import alias_profile
                        else:
                            from storage_alias import alias_profile
                        alias_records[(row['id'], name)] = alias_profile(record, name, ROOT)
                    if (row['id'], name) in member_records:
                        anchor = record['member']['identity']
                        if not isinstance(anchor, dict):
                            raise ValueError('Invalid complete-owner identity anchor')
                        at, length = anchor.get('rva'), anchor.get('size')
                        if type(at) is int and type(length) is int and any(
                                other['id'] in pending and ((original_root or ROOT) / other['target']).resolve() == target and
                                at < int(other['rva'], 0) + other['size'] and int(other['rva'], 0) < at + length
                                for other in rows):
                            raise ValueError('Complete-owner identity overlaps a selected caller')
                    identity = record.get('identity', {})
                    if not isinstance(identity, dict):
                        raise ValueError('Invalid loader-zero identity anchor')
                    at, length = identity.get('rva'), identity.get('size')
                    if type(at) is int and type(length) is int and any(
                            other['id'] in pending and ((original_root or ROOT) / other['target']).resolve() == target and
                            at < int(other['rva'], 0) + other['size'] and int(other['rva'], 0) < at + length
                            for other in rows):
                        raise ValueError('Loader-zero identity anchor overlaps a selected caller')
                    if record.get('anchor_profile') in ('fixed-i386-disp32-v1', 'fixed-i386-moffs32-v1', 'fixed-i386-regimm-v1'):
                        from fixed_disp32 import review_inputs
                        ledger = load_json((ROOT / 'recovery.json').read_bytes())['functions']
                        review_inputs(record, ledger, row, observed, ROOT)
            callback_calls = binding.get('indirect_calls', [])
            if not isinstance(callback_calls, list):
                raise ValueError('Invalid explicit callback inventory')
            if callback_calls:
                from callback_transfer import identity_span
                for callback in callback_calls:
                    if isinstance(callback, dict) and callback.get('profile') == 'fixed-slot-v1':
                        from fixed_slot import review_inputs
                        _, _, fixed_inputs = review_inputs(callback, target)
                        for item, sha in fixed_inputs.items():
                            if item in observed and observed[item] != sha:
                                raise ValueError('Conflicting fixed-slot input identity')
                            observed[item] = sha
                        continue
                    if isinstance(callback, dict) and callback.get('profile') in ('opaque-indirect-call-v1', 'opaque-tail-jump-v1'):
                        from opaque_call import validate_record
                        validate_record(callback)
                        continue
                    at, length = identity_span(callback)
                    if any(other['id'] in pending and
                           ((original_root or ROOT) / other['target']).resolve() == target and
                           at < int(other['rva'], 0) + other['size'] and
                           int(other['rva'], 0) < at + length for other in rows):
                        raise ValueError('Callback identity witness overlaps a selected caller')
            for item, sha in observed.items():
                if item in evidence_inputs and evidence_inputs[item] != sha:
                    raise ValueError('Conflicting independent evidence identities')
                evidence_inputs[item] = sha
            if row['id'] not in pending:
                if reference_digest(evidence) != row['proof']['reference_evidence_sha256']:
                    raise ValueError('Accepted independent evidence inventory changed: ' + row['id'])
                sha = digest(json.dumps(binding, sort_keys=True, separators=(',', ':')).encode())
                if sha != row['proof']['bindings_sha256']:
                    raise ValueError('Accepted reference bindings changed: ' + row['id'])
        groups.setdefault((source, tuple(row['flags'])), []).append(row)
    contexts = _freeze_compile_contexts(groups, toolchain)
    owner_contexts = _freeze_compile_contexts(dict.fromkeys(storage_profiles.values()), toolchain)
    debug_contexts = {key: owner_contexts[storage_profiles[selection]]
                      for selection, key in (initialized_profiles | zero_member_profiles).items()}

    def compile_context_for(key):
        source, flags = key
        # The verifier appends /Z7 solely to read the owner's compiler type records.
        include_flags = flags[:-1] if key in debug_contexts else flags
        return compile_inputs(source, include_flags, toolchain)

    if initialized_profiles:
        from initialized_owner import verify_disjoint
        by_target = {}
        for row in rows:
            bound = references[row['id']][0].get('symbols', {}) if row['id'] in references else {}
            by_target.setdefault(row['target'], []).extend(bound.items())
        for records in by_target.values():
            verify_disjoint(records)
    if zero_member_profiles:
        from zero_section_member import verify_disjoint
        selected = {rid for rid, _ in zero_member_profiles}
        targets_with_members = {row['target'] for row in rows if row['id'] in selected}
        claims = {target: [] for target in targets_with_members}
        for row in rows:
            if row['target'] in claims and row['id'] in references:
                claims[row['target']].extend(references[row['id']][0].get('symbols', {}).items())
        manifests = {}
        for row in load_json((ROOT / 'recovery.json').read_bytes())['functions']:
            if row['target'] not in claims or row['id'] in references or row['status'] != RELOCATED:
                continue
            path = row['proof']['bindings_path']
            if path not in manifests:
                manifests[path] = load_json((ROOT / path).read_bytes())
            bound = manifests[path]['functions'][row['id']].get('symbols', {})
            claims[row['target']].extend(bound.items())
        for records in claims.values():
            verify_disjoint(records)
    alias_profiles, alias_wrappers, alias_origins, caller_alias_profiles = {}, {}, {}, {}
    row_by_id = {row['id']: row for row in rows}
    for (row_id, name), (header, names) in alias_records.items():
        row = row_by_id[row_id]
        record = references[row_id][0]['symbols'][name]
        alias = record['source_alias']
        owner_alias = alias['kind'] == 'owner-compile-renaming'
        source, flags = storage_profiles[(row_id, name)] if owner_alias else ((ROOT / row['source']).resolve(), tuple(row['flags']))
        alias_origins[(row_id, name)] = (source, flags)
        # /WX makes incompatible pointer declarations/qualifiers hard failures.
        compile_flags = (*flags, '/WX') if owner_alias or 'alias_profile' in record else flags
        types = alias['pointer_types'] if owner_alias else None
        identity = (source, compile_flags, header, tuple(sorted(names.items())), tuple(sorted((types or {}).items())))
        if identity not in alias_wrappers:
            from storage_alias import wrapper_source
            alias_wrappers[identity] = (wrapper_source(source, header, ROOT, pointer_types=types), compile_flags)
        profile = alias_wrappers[identity]
        if not owner_alias and row_id in caller_alias_profiles and caller_alias_profiles[row_id] != profile:
            raise ValueError('One compiler-renaming header/map per source proof is required')
        if not owner_alias:
            caller_alias_profiles[row_id] = profile
        alias_profiles[(row_id, name)] = profile
    for (row_id, name), record in member_records.items():
        if name == record['owner']['symbol']:
            continue
        from member_storage import caller_wrapper
        row = row_by_id[row_id]
        source = (ROOT / row['source']).resolve()
        wrapper = caller_wrapper(source, record, name, ROOT)
        key = (wrapper, (*row['flags'], '/I' + str(source.parent), '/WX'))
        alias_profiles[(row_id, name)] = key
        alias_origins[(row_id, name)] = (source, tuple(row['flags']))
    alias_contexts = _freeze_compile_contexts(dict.fromkeys(alias_profiles.values()), toolchain)
    for (row_id, name), key in alias_profiles.items():
        row = row_by_id[row_id]
        origin = alias_origins[(row_id, name)]
        original_context = owner_contexts[origin] if origin in owner_contexts else contexts[origin]
        for path, expected in alias_contexts[key].items():
            if path == key[0]:
                continue  # Generated wrapper is frozen for this run and rechecked before publication.
            if original_context.get(path) != expected and storage_evidence[row_id].get(path) != expected:
                raise ValueError('Compiler-renaming inputs must be independently pinned: ' + str(path))
    for (row_id, name), key in storage_profiles.items():
        if any(storage_evidence[row_id].get(path) != expected for path, expected in owner_contexts[key].items()
               if not ((row_id, name) in member_records and path == key[0])):
            label = ('Initialized data owner' if (row_id, name) in initialized_profiles else
                     'File data owner' if references[row_id][0]['symbols'][name].get('data_profile') ==
                     'file-data-owner-v1' else 'Loader-zero owner')
            raise ValueError(label + ' source/include context must be independently pinned: ' + name)
    all_contexts = {**contexts, **owner_contexts, **alias_contexts, **debug_contexts}
    for key, members in groups.items():
        if any(contexts[key][key[0]] != row['proof']['source_sha256'] for row in members):
            raise ValueError('Source changed while freezing compile inputs')
        for row in members:
            validate_unit_proof(row, contexts[key])
            if row['status'] == RELOCATED and row['id'] not in pending:
                if context_proof(contexts[key]) != row['proof']['context_sha256']:
                    raise ValueError('Accepted compiler input changed: ' + row['id'])

    frozen_inputs = {}
    for context in all_contexts.values():
        for path, expected in context.items():
            if path in frozen_inputs and frozen_inputs[path] != expected:
                raise ValueError('Conflicting frozen compiler input')
            frozen_inputs[path] = expected

    def stable(resolve_includes=False, resolve_paths=False):
        if manifest.read_bytes() != manifest_before:
            raise ValueError('Toolchain manifest changed during verification')
        # Hashes yield in insertion order, including read exceptions, so the
        # first refusal and category precedence match the serial verifier. Every file
        # is opened and hashed again at every original barrier; no stat cache.
        for inputs, message in (
                (targets, 'Target hash mismatch or mutation: '),
                (evidence_inputs, 'Independent reference input changed during verification: '),
                (frozen_inputs, 'Compile inputs changed during verification: ')):
            for (path, expected), actual in zip(inputs.items(), guard_pool.hashes(inputs)):
                if actual != expected:
                    raise ValueError(message + str(path))
        if resolve_includes or resolve_paths:
            reference_snapshot.assert_paths_unchanged()
        if resolve_includes:
            for key, expected in all_contexts.items():
                if compile_context_for(key) != expected:
                    raise ValueError('Include resolution changed during verification: ' + str(key[0]))

    stable()
    results, objects, compiled = [], {}, {}

    def build_profile(key):
        source, flags = key
        if key in compiled:
            obj, command = compiled[key]
            if digest(obj.read_bytes()) != objects[obj]:
                raise ValueError('Object changed during verification')
            return obj, command
        # Re-resolve the active group around its compile. Hash every unique
        # frozen input between groups; do not reparse every other TU N times.
        if compile_context_for(key) != all_contexts[key]:
            raise ValueError('Include resolution changed before compilation')
        obj, command = compile_source(source, list(flags), toolchain)
        objects[obj] = digest(obj.read_bytes())
        stable()
        if compile_context_for(key) != all_contexts[key]:
            raise ValueError('Include resolution changed during compilation')
        compiled[key] = (obj, command)
        return obj, command

    for key in owner_contexts:
        build_profile(key)
    for key in (*alias_contexts, *debug_contexts):
        build_profile(key)
    for (source, flags), members in groups.items():
        obj, command = build_profile((source, flags))
        # Full object identity guards all sections, symbols, auxiliaries and
        # relocations against mutation; it is not a cross-build identity/cache.
        for row in members:
            validate_unit_proof(row, contexts[(source, flags)], obj, original_root)
            if row['id'] in references:
                from indexed_masked import relocated_compare
                binding, evidence, path = references[row['id']]
                tables = binding.get('tables', [])
                byte_tables = isinstance(tables, list) and any(isinstance(table, dict) and
                    table.get('profile') == 'coff-local-byte-table-v1' for table in tables)
                hub = any(record.get('anchor_profile') in ('fixed-i386-disp32-v1', 'fixed-i386-moffs32-v1', 'fixed-i386-regimm-v1')
                          or 'access_profile' in record or 'alias_profile' in record
                          or record.get('owner_storage') == 'complete-owner-member-v1'
                          or record.get('data_profile') == 'file-data-owner-v1'
                          for record in binding.get('symbols', {}).values())
                hub = hub or any(isinstance(call, dict) and call.get('profile') in ('opaque-indirect-call-v1', 'opaque-tail-jump-v1')
                                 for call in binding.get('indirect_calls', []))
                if any(record.get('owner_storage') == 'complete-owner-member-v1'
                       for record in binding.get('symbols', {}).values()):
                    from member_compare import relocated_compare
                elif hub:
                    from fixed_disp32 import relocated_compare
                elif byte_tables or any(record.get('kind') == 'local' and record.get('role') == 'table'
                                        for record in binding.get('symbols', {}).values()):
                    from local_byte_tables import relocated_compare
                owners = {name: compiled[key][0] for (row_id, name), key in storage_profiles.items() if row_id == row['id']}
                zero_members = {name: compiled[key][0] for (row_id, name), key in zero_member_profiles.items()
                                if row_id == row['id']}
                # The legacy comparator is hash-pinned. Its opt-in successors check the new profile.
                if zero_members and not hub and not byte_tables and not any(
                        record.get('role') == 'table' for record in binding['symbols'].values()):
                    from fixed_disp32 import relocated_compare
                comparison_owners = {**owners, **{name: (owners[name], sidecar) for name, sidecar in zero_members.items()}}
                debug = {name: compiled[key][0] for (row_id, name), key in initialized_profiles.items()
                         if row_id == row['id']}
                if debug:
                    if any(record.get('owner_storage') == 'complete-owner-member-v1'
                           for record in binding.get('symbols', {}).values()):
                        raise ValueError('Initialized data and complete-owner member profiles cannot be combined')
                    from initialized_owner import relocated_compare
                aliases = {name: compiled[alias_profiles[(row['id'], name)]][0]
                           for row_id, name in alias_profiles if row_id == row['id']}
                result = relocated_compare(obj, row['symbol'], (original_root or ROOT) / row['target'],
                                           int(row['rva'], 0), row['size'], binding, storage_owners=comparison_owners,
                                           storage_aliases=aliases, **({'debug_owners': debug} if debug else {}))
                if any(isinstance(check, dict) and check.get('profile') == 'file-data-owner-v1'
                       for check in result.get('data_checks', [])):
                    from file_data_owner import review_host_names
                    review_host_names(result['data_checks'], row, rows, references)
                if owners:
                    result['storage_objects'] = {name: dict(object=str(owner.resolve()), object_sha256=objects[owner],
                        command=compiled[storage_profiles[(row['id'], name)]][1],
                        compile_inputs={str(p): h for p, h in owner_contexts[storage_profiles[(row['id'], name)]].items()})
                        for name, owner in owners.items()}
                for name, debug_object in debug.items():
                    result['storage_objects'][name]['codeview_object_sha256'] = objects[debug_object]
                for name, sidecar in zero_members.items():
                    result['storage_objects'][name].update(codeview_object=str(sidecar.resolve()),
                                                           codeview_object_sha256=objects[sidecar])
                for name, owner_object in owners.items():
                    record = binding.get('symbols', {}).get(name, {})
                    if record.get('owner_storage') == 'complete-owner-member-v1':
                        from member_storage import layout
                        result['storage_objects'][name]['member_layout'] = layout(owner_object, record, name, ROOT)
                if aliases:
                    result['storage_alias_objects'] = {name: dict(object=str(adapted.resolve()), object_sha256=objects[adapted],
                        command=compiled[alias_profiles[(row['id'], name)]][1],
                        compile_inputs={str(p): h for p, h in alias_contexts[alias_profiles[(row['id'], name)]].items()})
                        for name, adapted in aliases.items()}
                result.update(exact=result['relocated_equal'], proof_category=RELOCATED,
                              bindings_path=path, reference_evidence_sha256=reference_digest(evidence),
                              context_sha256=context_proof(contexts[(source, flags)]), object=str(obj.resolve()))
                if row['status'] == RELOCATED and row['id'] not in pending:
                    for field in ('compiled_sha256', 'target_sha256'):
                        if result[field] != row['proof'][field]:
                            raise ValueError('Accepted relocated bytes changed: ' + row['id'])
            else:
                result = compare(obj, row['symbol'], (original_root or ROOT) / row['target'], int(row['rva'], 0), row['size'])
                result['proof_category'] = 'FUNCTION_MATCH_RAW'
            result.update(id=row['id'], source_sha256=contexts[(source, flags)][source],
                          command=command, toolchain=toolchain_id,
                          compile_inputs={str(p): h for p, h in contexts[(source, flags)].items()},
                          object_sha256=objects[obj])
            results.append(result)
        if digest(obj.read_bytes()) != objects[obj]:
            raise ValueError('Object changed during verification')
    stable(resolve_includes=True)
    if any(digest(p.read_bytes()) != h for p, h in objects.items()):
        raise ValueError('Object changed during verification')
    verify_toolchain.cache_clear()
    verify_toolchain(toolchain)
    stable(resolve_paths=True)
    for row in rows:
        if history_inputs(row, ROOT) != profile_inputs[row['id']]:
            raise ValueError('Compiler profile reviews changed during verification: ' + row['id'])
    by_id = {r['id']: r for r in results}
    if len(by_id) != len(rows):
        raise ValueError('Duplicate recovery IDs')
    return [by_id[r['id']] for r in rows], dict(compiler_calls=len(compiled), rows=len(rows),
                                               elapsed_seconds=time.perf_counter() - started)


# Preserve public introspection for source-based routing audits while the small
# run-lifetime wrapper owns and joins workers. Keep the public call signature.
verify_rows.__signature__ = signature(verify_rows)
verify_rows.__wrapped__ = _verify_rows
verify_rows.__doc__ = _verify_rows.__doc__


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["verify", "candidate", "object", "references", "preflight"])
    parser.add_argument("id", nargs="?")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--obj", type=Path)
    parser.add_argument("--toolchain", type=Path, default=DEFAULT_TOOLCHAIN)
    parser.add_argument("--original-root", type=Path,
                        help="Read hash-pinned originals from this checkout; retain local canonical source, recovery state and strict gate")
    parser.add_argument("--report", type=Path)
    parser.add_argument('--raw-only', action='store_true', help='independent legacy raw regression only')
    parser.add_argument('--bindings', type=Path, help='reviewed evidence for references or preflight')
    parser.add_argument('--objects', type=Path, help='recorded object report for compiler-free preflight')
    parser.add_argument('--select', nargs='+', help='explicit recovery IDs for compiler-free preflight')
    parser.add_argument('--raw', action='store_true', help='preflight unchanged-unit RAW eligibility')
    parser.add_argument('--preserve-reconstructed', action='store_true',
                        help='preflight recorded source-only reconstructed peers with --raw')
    args = parser.parse_args()
    state_before = (ROOT / "recovery.json").read_bytes()
    state = load_json(state_before)
    rows = [r for r in state["functions"] if r["id"] == args.id] if args.id else state["functions"]
    if args.id and not rows:
        raise SystemExit(f"Unknown function {args.id}")
    if args.select:
        if args.command != 'preflight' or args.id or len(args.select) != len(set(args.select)):
            parser.error('--select requires preflight, unique IDs and no positional ID')
        selected = set(args.select)
        rows = [row for row in rows if row['id'] in selected]
        if {row['id'] for row in rows} != selected:
            parser.error('--select contains unknown recovery IDs')
    if args.raw and args.command != 'preflight':
        parser.error('--raw is only used by preflight')
    if args.preserve_reconstructed and not (args.command == 'preflight' and args.raw):
        parser.error('--preserve-reconstructed requires preflight --raw')
    if args.objects and args.command != 'preflight':
        parser.error('--objects is only used by preflight')
    if args.command == 'preflight':
        if args.objects is None or args.source or args.obj or args.raw_only:
            parser.error('preflight requires --objects, forbids --source/--obj/--raw-only')
        if args.raw:
            if args.bindings or not (args.id or args.select):
                parser.error('preflight --raw requires explicit IDs and no --bindings')
            from reference_preflight import preflight_raw
            result = preflight_raw(rows, args.objects, args.preserve_reconstructed,
                                   args.toolchain, args.original_root)
        else:
            if args.bindings is None:
                parser.error('reference preflight requires --bindings')
            from reference_preflight import preflight
            ids = set(load_json(args.bindings.read_bytes())['functions'])
            known = {r['id'] for r in state['functions']}
            if ids - known:
                parser.error('Reference bindings contain unknown recovery IDs')
            if (args.id or args.select) and {r['id'] for r in rows} - ids:
                parser.error('Selected functions are missing reviewed bindings')
            rows = [r for r in rows if r['id'] in ids]
            if not rows:
                parser.error('No selected functions have reviewed bindings')
            result = preflight(rows, args.bindings, args.objects, args.toolchain, args.original_root)
        if (ROOT / 'recovery.json').read_bytes() != state_before:
            raise ValueError('Recovery state changed during preflight')
        if args.report:
            if not any(args.report.resolve().is_relative_to((ROOT / directory).resolve())
                       for directory in ('work', 'build')):
                parser.error('Generated reports must go under work/ or build/')
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(f"Diagnostic preflight: {'PASS' if result['ok'] else 'BLOCKED'}; "
              f"{len(result['functions'])} functions; 0 compiler calls; no acceptance proof")
        for message in result['errors']:
            print('  ' + message)
        for item in result['functions']:
            for message in item['errors']:
                print(f"  {item['id']}: {message}")
        for unit in result.get('units', []):
            for message in unit['errors']:
                print(f"  {unit['source']}: {message}")
        if not result['ok']:
            raise SystemExit(1)
        return
    if args.command == 'references':
        if args.bindings is None or args.source or args.obj:
            parser.error('references requires --bindings and canonical source')
        path = args.bindings.resolve().relative_to(ROOT.resolve()).as_posix()
        ids = set(load_json(args.bindings.read_bytes())['functions'])
        rows = [r for r in rows if r['id'] in ids]
        if not rows:
            parser.error('No selected functions have reviewed bindings')
        results, statistics = verify_rows(rows, args.toolchain, args.original_root,
                                          relocation_candidates={r['id']: path for r in rows})
        print('Reference comparison only; recovery state is unchanged.')
    elif args.command == "object":
        if len(rows) != 1 or args.obj is None:
            parser.error("object requires one function id and --obj")
        row = rows[0]
        target = (args.original_root.resolve() if args.original_root else ROOT) / row["target"]
        if digest(target.read_bytes()) != row["target_sha256"]:
            raise ValueError(f"Target hash mismatch: {target}")
        results = [compare(args.obj, row["symbol"], target, int(row["rva"], 0), row["size"])]
    elif args.command == "candidate":
        if len(rows) != 1 or args.source is None:
            parser.error("candidate requires one function id and --source")
        results = [check(rows[0], args.source, args.toolchain, args.original_root)]
    else:
        rows = accepted_rows(rows, args.raw_only)
        if not rows:
            raise SystemExit("No accepted functions to verify")
        results, statistics = verify_rows(rows, args.toolchain, args.original_root)
        print(f"Fresh verification: {statistics['compiler_calls']} compiler calls for {statistics['rows']} rows; "
              f"{statistics['elapsed_seconds']:.3f} seconds")
    if (ROOT / "recovery.json").read_bytes() != state_before:
        raise ValueError('Recovery state changed during verification')
    if args.report:
        if not any(args.report.resolve().is_relative_to((ROOT / directory).resolve()) for directory in ("work", "build")):
            parser.error("Generated reports must go under work/ or build/")
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(results, indent=2) + "\n")
    for result in results:
        if result.get('proof_category') == RELOCATED:
            print(f"{result['id']}: {'RELOCATED EXACT' if result['exact'] else 'MISMATCH'} "
                  f"{result['target_size']} bytes; {len(result['references'])} verified references; "
                  f"{result['differing_nonreference_bytes']} non-reference differences; {result['errors']}")
            continue
        print(f"{result.get('id', args.id)}: {'EXACT' if result['exact'] else 'MISMATCH'} "
              f"{result['compiled_size']}/{result['target_size']} bytes; "
              f"{result['different_bytes']} differing bytes; "
              f"{len(result['relocations'])} object relocations, {len(result['target_relocations'])} target relocations")
        if result["mismatch_regions"]:
            print("  First mismatch intervals: " + str(result["mismatch_regions"][:12]))
    if not all(r["exact"] for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()


