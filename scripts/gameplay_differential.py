#!/usr/bin/env python3
"""Original-differential verification of source-built gameplay functions.

Two read-only measurements of the source-built game-smoke host:

``frequency``  runs the standard routes (Training, password routes, idle and a
               gameplay tape) on an entry-counter probe build
               (HERCULES_BUILD_ENTRY_COUNTS=ON: engine objects with /Gh /Ob0,
               private _penter) and ranks the executed engine functions,
               joined with their recovery.json status.
``run``        samples live calls of one recovery.json function in the regular
               game-smoke build (port/instrumentation/call_capture.c: Win32
               debugger, hardware breakpoints, single steps; nothing patched),
               then executes the ORIGINAL function's instructions from the
               pinned original module image (read as data, bounded Unicorn,
               never a process) from the identical captured entry state, with
               callees answered from the port's recorded transcript, and
               compares return value, ABI, the ordered callee transcript
               (targets, arguments, pointed-to stack data), the caller-visible
               memory at every matched callee boundary and the final memory.

The port side is the actual compiled body executing in the game, not a fresh
compile. The original side is the original instruction stream relocated to the
live section-image origin, so every original absolute data reference lands on
the same live bytes the port body used. Function pointers that the port's
section image binds to compiled providers are bound the same way in the
original's instruction immediates. A finite set of observed inputs proves
only those inputs; see LIMITS.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import time

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "recovery.json").is_file())
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "renderer_contract/tests"),
                r"C:\tools\hercules\renderer-oracle-python", str(ROOT / "port/instrumentation")]
import pefile  # noqa: E402
import differential as dfl  # noqa: E402  (pinned Unicorn runtime, register names, digests)
from differential import ux  # noqa: E402

PAGE = 0x1000
MODULES = {"eng1": dict(original="assets/pc/HERCULES/ENG1.DLL", data_start=0x4c000, map="hercules_eng1_diagnostic.map",
                        port_dll="eng1.dll")}
# Route table mirrors port/instrumentation/capture_eng1_init.py smoke_run.
ENG3_PASSWORDS = (2, 8, 10)
# capture_eng1_init.game_smoke routes; password 4 is not a smoke route (Forest index redirects to Thebes).
ROUTES = ["training"] + [f"password{n}" for n in (1, 2, 3, 5, 6, 7, 8, 9, 10, 11)]
TAPES = ("idle", "mixed")
CALLCONV = {0: "cdecl", 4: "fastcall", 7: "stdcall", 11: "thiscall"}
LIMITS = [
    "Finite: only the captured calls on the chosen routes/ticks are compared; equality proves those inputs only.",
    "Port side is the regular game-smoke build compiled body (modern MSVC), observed live; VC5 compilation is not exercised.",
    "Callees are not verified by a caller's case: their effects are replayed from the port transcript (they need their own run).",
    "Memory covers writable and read-only data sections of host, TITLE and the engine module plus the live stack; heap or "
    "OS memory outside these is reported as outside_capture, never assumed.",
    "Port-only storage (engine module .data beside the section image: source-owned statics, guard records) has no original "
    "address; port writes there are listed, not compared. A source-owned static that shadows an original cell shows up "
    "as a divergence at that cell.",
    "Floating point: x87 return values of callees and float arguments are not replayed (case UNSUPPORTED); body float math "
    "runs on Unicorn's x87 (original) vs SSE2 (port) and can differ in rounding.",
    "Host services (SDL, file, audio, timing) are only seen as callees with their recorded results; their behaviour is not "
    "checked.",
    "Concurrent writes by other host threads between debugger events would appear as port body writes.",
    "Inlining: a callee the port inlined is executed from original instructions (listed as descended); a call the port "
    "makes to a port-only helper (CRT, guards) is transparent and its writes count as body writes.",
    "Uninitialised stack reads by the original body read port residue; they are listed as warnings.",
    "Callee write extents: the capture records only the bytes a port callee CHANGED. Stack out-parameters of callees listed in "
    "FULL_OUT_PARAMS (width shown from port and original code) are replayed over their full width; any other callee's stack "
    "out-parameter is replayed by changed bytes, and a later DIVERGENT in that case is reported UNSUPPORTED "
    "(divergence_after_unproven_out_param_extent) because unchanged-but-written bytes cannot be ruled out.",
]


# Callees whose stack out-parameter is written in FULL regardless of the previous value.
# The capture only records bytes the port callee CHANGED, so an unchanged byte inside a written
# out-parameter (e.g. a zero high byte) would otherwise be left as stale original-frame residue.
# symbol -> {argument index: bytes written}; widths are evidence, not a width heuristic:
#   title_0c800 = host interface slot 19 (g_engine_interface.opaque_174[19], +0x1c0):
#   port host_0b4a0 does `*out = g_host_gte.mac0` (long, src/pc/host_gte_0b2f0.c) and the original
#   HERCULES.EXE 0xb4a0 is `mov eax,[esp+4]; mov ecx,[0xa8e758]; mov [eax],ecx; ret` (one dword store).
FULL_OUT_PARAMS = {"title_0c800": {0: 4}}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha(path) -> str:
    return dfl.file_digest(Path(path))


def rel(path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(Path(path).resolve())


# --------------------------------------------------------------------- symbols

class MapFile:
    """MSVC link map: every public and static code/data symbol with its preferred address."""

    LINE = re.compile(r"\s*[\dA-Fa-f]{4}:[\dA-Fa-f]{8}\s+(\S+)\s+([\dA-Fa-f]{8})\s+(f\s+)?(?:i\s+)?(\S+)")

    def __init__(self, path):
        self.path = Path(path)
        text = self.path.read_text(errors="replace")
        self.preferred = int(re.search(r"Preferred load address is ([0-9a-fA-F]+)", text)[1], 16)
        self.by_name, entries = {}, []
        for line in text.splitlines():
            m = self.LINE.match(line)
            if not m or m[1].startswith("."):
                continue
            address = int(m[2], 16)
            if address <= self.preferred:
                continue
            self.by_name.setdefault(m[1], address)
            entries.append((address, m[1], bool(m[3])))
        entries.sort()
        self.addresses = [e[0] for e in entries]
        self.entries = entries

    def lookup(self, address):
        import bisect
        i = bisect.bisect_right(self.addresses, address) - 1
        if i < 0:
            return None, 0
        return self.entries[i][1], address - self.entries[i][0]


def undecorate(symbol: str) -> str:
    if symbol.startswith("?"):
        return symbol[1:].split("@")[0]
    name = symbol[1:] if symbol[:1] in "_@" else symbol
    return re.sub(r"@\d+$", "", name)


def providers(build: Path, refresh=False):
    """Active provider per ledger row, from the existing provider provenance gate (port_providers.audit)."""
    cache = build / "gameplay_differential_providers.json"
    recovery_sha = file_sha(ROOT / "recovery.json")
    map_sha = file_sha(build / "RelWithDebInfo" / MODULES["eng1"]["map"])
    if cache.is_file() and not refresh:
        data = json.loads(cache.read_text())
        if data.get("recovery_sha256") == recovery_sha and data.get("map_sha256") == map_sha:
            return data
    import port_providers
    state = json.loads((ROOT / "recovery.json").read_bytes())
    report = port_providers.audit(ROOT, build, state, "RelWithDebInfo")
    rows = {r["id"]: dict(status=r["status"], rva=r["rva"], source=r["source"],
                          providers=[p["symbol"] for p in r.get("providers", [])],
                          result=r.get("result")) for r in report["rows"]}
    data = dict(recovery_sha256=recovery_sha, map_sha256=map_sha, provider_failures=report.get("failures"),
                counts=report.get("counts"), rows=rows)
    cache.write_text(json.dumps(data, indent=1) + "\n")
    return data


class Identity:
    """Original RVA <-> port symbol identities for one engine module."""

    def __init__(self, build: Path, module="eng1", provider_data=None):
        self.module = module
        self.ledger = {r["id"]: r for r in json.loads((ROOT / "recovery.json").read_bytes())["functions"]
                       if r["id"].startswith(module + ".")}
        self.by_rva = defaultdict(list)
        for row in self.ledger.values():
            self.by_rva[int(row["rva"], 16)].append(row["id"])
        self.map = MapFile(build / "RelWithDebInfo" / MODULES[module]["map"])
        self.symbol_rva = {}      # decorated port symbol -> original rva
        self.provider = {}        # ledger id -> decorated provider symbol
        provider_data = provider_data or providers(build)
        for ident, row in provider_data["rows"].items():
            if ident.startswith(module + ".") and row["providers"]:
                self.provider[ident] = row["providers"][0]
                for symbol in row["providers"]:
                    self.symbol_rva.setdefault(symbol, int(row["rva"], 16))
        selection = json.loads((ROOT / "config" / module / "sources.json").read_bytes())
        for item in selection.get("functions", []):
            if item.get("rva") is not None and item.get("symbol"):
                self.symbol_rva.setdefault(item["symbol"], int(item["rva"], 16))
        for old, binding in selection.get("symbol_aliases", {}).items():
            value = binding.get("original_rva", binding.get("native_rva"))
            if value is not None and not old.startswith("g_"):
                self.symbol_rva.setdefault("_" + binding["provider"], int(value, 16))
        for unit in selection.get("shared_function_projections", {}).values():
            for binding in unit.get("code_bindings", {}).values():
                self.symbol_rva.setdefault("_" + binding["provider"], int(binding["rva"], 16))
        # port module rva -> original rva via the link map
        self.port_rva = {}
        for symbol, rva in self.symbol_rva.items():
            address = self.map.by_name.get(symbol)
            if address is not None:
                self.port_rva.setdefault(address - self.map.preferred, rva)
        self.original_rvas = set(self.by_rva) | set(self.symbol_rva.values())

    def port_symbol(self, port_rva):
        name, offset = self.map.lookup(self.map.preferred + port_rva)
        return name, offset


# --------------------------------------------------------------------- routes

def route_command(exe: Path, assets: Path, profile: Path, route: str, ticks: int, tape: str):
    command = [str(exe), "--headless", "--assets", str(assets), "--profile", str(profile), "--script-walk",
               "--steps", "10000", "--eng1-training-ticks", str(ticks)]
    if route == "training":
        command.append("--eng1-training-idle")
    else:
        level = int(route.removeprefix("password"))
        command += ["--eng3-password-idle" if level in ENG3_PASSWORDS else "--eng1-password-idle", str(level)]
    if tape != "idle":
        command += ["--game-input-tape", str(ROOT / "port/instrumentation/game_smoke_tapes" / f"{tape}.tape")]
    return command


def route_engine(route):
    return "eng3" if route.startswith("password") and int(route[8:]) in ENG3_PASSWORDS else "eng1"


# --------------------------------------------------------------------- frequency

def frequency(args):
    import capture_eng1_init as runner
    build = args.probe_build.resolve()
    exe = build / "smoke/RelWithDebInfo/hercules_game_smoke.exe"
    gh = [line for line in (build / "CMakeCache.txt").read_text().splitlines() if line.startswith("HERCULES_BUILD_ENTRY_COUNTS")]
    if gh != ["HERCULES_BUILD_ENTRY_COUNTS:BOOL=ON"]:
        raise SystemExit("frequency needs a probe build configured with -DHERCULES_BUILD_ENTRY_COUNTS=ON")
    baseline = json.loads((ROOT / "port/instrumentation/game_smoke_baseline.json").read_text())
    identity = Identity(args.build.resolve(), "eng1")
    probe_map = MapFile(build / "RelWithDebInfo" / MODULES["eng1"]["map"])
    eng3_map = MapFile(build / "RelWithDebInfo" / "hercules_eng3_diagnostic.map")
    totals = defaultdict(Counter)       # (engine, symbol) -> Counter(route/tape)
    runs = []
    work = Path(args.output).resolve().parent / "frequency_runs"
    work.mkdir(parents=True, exist_ok=True)
    for route in args.routes:
        for tape in args.tapes:
            directory = Path(tempfile.mkdtemp(prefix=f"{route}-{tape}-", dir=work))
            os.environ["HERCULES_ENTRY_COUNTS"] = str(directory)
            level = 1 if route == "training" else int(route[8:])
            started = time.monotonic()
            try:
                summary, state_tape, _ = runner.smoke_run(exe, ROOT / "assets/pc/HERCULES", args.ticks, level, False,
                                                          directory / "profile", password=route != "training",
                                                          input_tape=None if tape == "idle" else tape, read_policy="playable")
            except (ValueError, subprocess.SubprocessError) as error:
                summary, state_tape = dict(ticks_reached=0, first_stop=dict(kind="runner_error", message=str(error))), []
            os.environ.pop("HERCULES_ENTRY_COUNTS", None)
            digest = sha256(json.dumps(state_tape, separators=(",", ":")).encode())
            expected = baseline["routes"].get(route, {})
            record = dict(route=route, tape=tape, ticks_reached=summary["ticks_reached"], first_stop=summary["first_stop"],
                          tick_tape_sha256=digest, seconds=round(time.monotonic() - started, 1))
            if tape == "idle" and args.ticks == 3000:
                record["matches_idle_baseline"] = digest == expected.get("tick_tape_sha256")
            files = sorted(directory.glob("*.txt"))
            record["count_files"] = len(files)
            for path in files:
                lines = path.read_text().splitlines()
                engine = lines[0].split()[1]
                for line in lines[1:]:
                    offset, count = line.split()
                    port_rva = int(offset, 16)
                    m = probe_map if engine == "eng1" else eng3_map
                    name, displacement = m.lookup(m.preferred + port_rva)
                    totals[(engine, name if displacement == 0 else f"{name}+0x{displacement:x}")][f"{route}/{tape}"] += int(count)
            runs.append(record)
            print(json.dumps(record), flush=True)
            for path in directory.glob("*.txt"):
                path.unlink()
            directory.rmdir() if not any(directory.iterdir()) else None
    rows = []
    for (engine, symbol), counts in totals.items():
        total = sum(counts.values())
        row = dict(engine=engine, symbol=symbol, total=total, routes=len({k.split("/")[0] for k in counts}),
                   by_route=dict(sorted(counts.items())))
        if engine == "eng1":
            rva = identity.symbol_rva.get(symbol)
            ids = identity.by_rva.get(rva, []) if rva is not None else []
            row.update(original_rva=None if rva is None else f"0x{rva:x}", ids=ids,
                       status=[identity.ledger[i]["status"] for i in ids] or (["NO_LEDGER_ROW"] if rva is not None else ["PORT_ONLY"]))
        rows.append(row)
    rows.sort(key=lambda r: -r["total"])
    executed = {i for r in rows if r["engine"] == "eng1" for i in r.get("ids", [])}
    status_totals = Counter(row["status"] for row in identity.ledger.values())
    status_executed = Counter(identity.ledger[i]["status"] for i in executed)
    report = dict(schema=1, kind="engine_entry_frequency", probe_build=rel(build),
                  probe_exe_sha256=file_sha(exe), eng1_dll_sha256=file_sha(exe.parent / "eng1.dll"),
                  recovery_sha256=file_sha(ROOT / "recovery.json"), ticks=args.ticks, runs=runs,
                  mechanism="MSVC /Gh /Ob0 on engine archive objects; private _penter counts entries by return address; "
                            "dumped at module unload.",
                  accuracy=["Exact per port function entry for these deterministic routes/tapes/ticks (no sampling).",
                            "/Ob0: calls the regular build inlines are still counted as calls; functions are counted as "
                            "the port source calls them, not as the original binary calls them.",
                            "Only engine archive objects are instrumented; host/TITLE callees and the generated gap traps are not counted.",
                            "A function whose port provider has no recorded original RVA appears as NO_LEDGER_ROW (sources.json rva) or PORT_ONLY.",
                            "Counts are summed over the listed routes and tapes; one tick is one completed engine dispatch."],
                  ledger_status_eng1=dict(status_totals), ledger_status_eng1_executed=dict(status_executed), rows=rows)
    Path(args.output).write_text(json.dumps(report, indent=1) + "\n")
    eng1 = [r for r in rows if r["engine"] == "eng1"]
    print(f"{len(rows)} executed functions ({len(eng1)} ENG1); ENG1 ledger executed by status: {dict(status_executed)}")
    return 0


# --------------------------------------------------------------------- capture

def capture(build: Path, target: str, route: str, tape: str, ticks: int, out: Path, tick_plan: str,
            per_tick: int, max_samples: int, stride: int = 1):
    tool = build / "RelWithDebInfo/hercules_call_capture.exe"
    if not tool.is_file():
        cmake = next(line.split("=", 1)[1] for line in (build / "CMakeCache.txt").read_text().splitlines()
                     if line.startswith("CMAKE_COMMAND:INTERNAL="))
        subprocess.run([cmake, "--build", str(build), "--config", "RelWithDebInfo", "--target", "hercules_call_capture",
                        "--parallel", "1"], check=True, capture_output=True)
    exe = build / "smoke/RelWithDebInfo/hercules_game_smoke.exe"
    out.mkdir(parents=True, exist_ok=True)
    (out / "profile").mkdir(exist_ok=True)
    command = route_command(exe, ROOT / "assets/pc/HERCULES", out / "profile", route, ticks, tape)
    cmd = [str(tool), "--out", str(out), "--target", target, "--ticks", tick_plan, "--per-tick", str(per_tick),
           "--stride", str(stride), "--max-samples", str(max_samples), "--"] + command
    env = dict(os.environ, HERCULES_ENG1_READ_POLICY="playable")
    env.pop("HERCULES_ENTRY_COUNTS", None)
    started = time.monotonic()
    run = subprocess.run(cmd, capture_output=True, env=env, timeout=1800)
    summary = json.loads((out / "capture.json").read_text()) if (out / "capture.json").is_file() else {}
    summary.update(route=route, tape=tape, ticks=ticks, tick_plan=tick_plan, per_tick=per_tick,
                   tool_exit=run.returncode, seconds=round(time.monotonic() - started, 1),
                   command=[rel(c) if os.path.exists(c) else c for c in command],
                   tool_stderr=run.stderr.decode(errors="replace").splitlines()[-20:])
    return summary


# --------------------------------------------------------------------- original image

class Original:
    def __init__(self, module="eng1"):
        spec = MODULES[module]
        self.path = ROOT / spec["original"]
        self.data = self.path.read_bytes()
        self.sha256 = sha256(self.data)
        self.pe = pefile.PE(data=self.data)
        self.base = self.pe.OPTIONAL_HEADER.ImageBase
        self.size = self.pe.OPTIONAL_HEADER.SizeOfImage
        self.image = bytearray(self.pe.get_memory_mapped_image().ljust(self.size, b"\0")[:self.size])
        text = next(s for s in self.pe.sections if s.Name.rstrip(b"\0") == b".text")
        self.text = (text.VirtualAddress, text.VirtualAddress + text.Misc_VirtualSize)
        self.data_start = spec["data_start"]
        self.fixups = [e.rva for block in self.pe.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type == 3]

    def in_text(self, rva):
        return self.text[0] <= rva < self.text[1]

    def relocated(self, origin, code_binding):
        """Original image at `origin`; .text HIGHLOW immediates: data -> origin+rva, function entry with a
        bound port provider -> that provider (as the port section image binds code cells)."""
        image = bytearray(self.image)
        redirected = 0
        for cell in self.fixups:
            if not self.in_text(cell):
                continue
            target = struct.unpack_from("<I", self.image, cell)[0] - self.base
            value = code_binding.get(target)
            if value is not None:
                redirected += 1
            else:
                value = origin + target
            struct.pack_into("<I", image, cell, value & 0xffffffff)
        return bytes(image), redirected


# --------------------------------------------------------------------- replay

class Divergence(Exception):
    def __init__(self, kind, **details):
        super().__init__(kind)
        self.details = dict(kind=kind, **details)


class Unsupported(Exception):
    def __init__(self, kind, **details):
        super().__init__(kind)
        self.details = dict(kind=kind, **details)


def u32(data, offset=0):
    return struct.unpack_from("<I", data, offset)[0]


class Sample:
    def __init__(self, prefix: Path):
        self.meta = json.loads(prefix.with_suffix(".json").read_text())
        self.status = self.meta["exit"]["status"]
        self.pre = prefix.with_suffix(".pre.bin").read_bytes() if self.status == "returned" else b""
        self.post = prefix.with_suffix(".post.bin").read_bytes() if self.status == "returned" else b""
        self.regions = self.meta["regions"]

    def region(self, va):
        for r in self.regions:
            if r["va"] <= va < r["va"] + r["size"]:
                return r
        return None


class Replay:
    INSTRUCTION_LIMIT = 3_000_000

    def __init__(self, sample: Sample, row, original: Original, identity: Identity, host_map: MapFile | None):
        self.s, self.row, self.orig, self.ident, self.host_map = sample, row, original, identity, host_map
        m = sample.meta
        self.module_base = m["target_module_base"]
        self.hdata = next(r for r in sample.regions if r["name"].endswith(":.hdata"))
        self.port_data = [r for r in sample.regions if r["name"].startswith(identity.module + ":") and r is not self.hdata]
        self.stack = next(r for r in sample.regions if r["name"] == "stack")
        self.X = self.hdata["va"]
        self.entry = m["entry"]["registers"]
        self.entry_esp = self.entry["esp"]
        sig = m["entry"]["signature"]
        self.own_arg_bytes = sig["arg_bytes"] if sig["known"] else 64
        self.ret_kind = sig
        self.rva = int(row["rva"], 16)
        self.size = row["size"]
        self.events = m["callees"]
        self.warnings = []
        self.unproven_out_write = False
        self.descended = []
        self.port_only_writes = []
        self.compared_pages = 0
        self.boundaries = 0
        self.instructions = 0

    # -- identity of call targets
    def key(self, address):
        if self.X + self.orig.text[0] <= address < self.X + self.orig.text[1]:
            return ("rva", address - self.X)
        port_rva = address - self.module_base
        if 0 <= port_rva < 0x1000000 and port_rva in self.ident.port_rva:
            return ("rva", self.ident.port_rva[port_rva])
        if port_rva in self.cell_binding:
            return ("rva", self.cell_binding[port_rva])
        return ("va", address)

    def port_event_key(self, event):
        return self.key(event["target_va"])

    def transparent(self, event):
        key = self.port_event_key(event)
        return key[0] == "va" and event.get("module") == self.ident.module

    def describe_key(self, key):
        if key[0] == "rva":
            ids = self.ident.by_rva.get(key[1], [])
            return dict(original_rva=f"0x{key[1]:x}", ids=ids)
        return dict(port_va=f"0x{key[1]:08x}")

    # -- setup
    def build_bindings(self):
        """Code targets of the original as the port section image bound them: provider symbols via the link map,
        and every original data HIGHLOW cell whose live value is a port engine address."""
        binding, cells = {}, {}
        for port_rva, rva in self.ident.port_rva.items():
            binding.setdefault(rva, self.module_base + port_rva)
        hd = self.hdata
        pre = self.s.pre
        conflicts = 0
        for cell in self.orig.fixups:
            if cell < self.orig.data_start or cell + 4 > hd["size"]:
                continue
            target = u32(self.orig.image, cell) - self.orig.base
            if not self.orig.in_text(target):
                continue
            live = u32(pre, hd["offset"] + cell)
            port_rva = live - self.module_base
            if 0 < port_rva < self.orig.data_start + 0x1000000 and not (self.X <= live < self.X + self.orig.size):
                if cells.get(port_rva, target) != target:
                    conflicts += 1
                cells.setdefault(port_rva, target)
                if binding.get(target, live) != live:
                    conflicts += 1
                binding[target] = live
        self.cell_binding = cells
        self.binding_conflicts = conflicts
        return binding

    def setup(self):
        uc = ux.Uc(ux.UC_ARCH_X86, ux.UC_MODE_32)
        binding = self.build_bindings()
        image, redirected = self.orig.relocated(self.X, binding)
        self.redirected = redirected
        span = (self.orig.size + PAGE - 1) & -PAGE
        uc.mem_map(self.X, span)
        image = bytearray(image)
        hd = self.hdata
        start, stop = self.orig.data_start, min(hd["size"], len(image))
        image[start:stop] = self.s.pre[hd["offset"] + start:hd["offset"] + stop]
        uc.mem_write(self.X, bytes(image))
        mapped = [(self.X, span)]
        for r in self.s.regions:
            if r is hd:
                continue
            lo, hi = r["va"], r["va"] + r["size"]
            if r is self.stack:
                lo -= 0x10000   # room for the original frame below the captured window
            for a, n in mapped:
                if lo < a + n and a < hi:
                    raise Unsupported("region_overlap", region=r["name"])
            uc.mem_map(lo, hi - lo)
            uc.mem_write(r["va"], self.s.pre[r["offset"]:r["offset"] + r["size"]])
            mapped.append((lo, hi - lo))
        self.stack_low = self.stack["va"] - 0x10000
        for name in ("eax", "ebx", "ecx", "edx", "esi", "edi", "ebp", "esp", "eflags"):
            uc.reg_write(dfl.REGISTERS[name], self.entry[name])
        self.uc = uc

    # -- port state reconstruction
    def port_state_init(self):
        self.port_state = bytearray(self.s.pre)
        self.port_dirty = set()
        self.cursor = 0

    def apply_port_writes(self, writes):
        for w in writes:
            va, data = w["va"], bytes.fromhex(w["after"])
            r = self.s.region(va)
            off = r["offset"] + va - r["va"]
            self.port_state[off:off + len(data)] = data
            for page in range(va & -PAGE, va + len(data), PAGE):
                self.port_dirty.add(page)

    # -- comparison
    def excluded(self, region, va):
        if region is self.hdata:
            return va - self.X < self.orig.data_start
        if region in self.port_data:
            return True
        if region is self.stack:
            return va < self.entry_esp + 4 + self.own_arg_bytes
        return False

    def compare_state(self, port_bytes, extra_pages, where):
        pages = set(self.orig_dirty) | set(extra_pages)
        self.compared_pages += len(pages)
        self.boundaries += 1
        for page in sorted(pages):
            r = self.s.region(page) or self.s.region(page + PAGE - 1)
            if r is None:
                continue
            lo, hi = max(page, r["va"]), min(page + PAGE, r["va"] + r["size"])
            mine = bytes(self.uc.mem_read(lo, hi - lo))
            theirs = port_bytes[r["offset"] + lo - r["va"]:r["offset"] + hi - r["va"]]
            if mine == theirs:
                continue
            for i, (a, b) in enumerate(zip(mine, theirs)):
                va = lo + i
                if a != b and not self.excluded(r, va):
                    if r in self.port_data:
                        continue
                    before = self.s.pre[r["offset"] + va - r["va"]]
                    kind = ("original_wrote_port_did_not" if b == before else
                            "port_wrote_original_did_not" if a == before else "different_values")
                    window_lo = max(r["va"], va - 4)
                    detail = dict(where=where, va=f"0x{va:08x}", region=r["name"], kind_detail=kind,
                                  original=bytes(self.uc.mem_read(window_lo, 12)).hex(),
                                  port=port_bytes[r["offset"] + window_lo - r["va"]:r["offset"] + window_lo - r["va"] + 12].hex(),
                                  before=self.s.pre[r["offset"] + window_lo - r["va"]:r["offset"] + window_lo - r["va"] + 12].hex(),
                                  window_va=f"0x{window_lo:08x}")
                    if r is self.hdata:
                        detail["original_data_rva"] = f"0x{va - self.X:x}"
                    elif self.host_map and r["name"].startswith("host:"):
                        name, off = self.host_map.lookup(self.host_map.preferred + va - self.s.meta["host_base"])
                        detail["port_symbol"] = f"{name}+0x{off:x}" if name else None
                    writer = self.last_writer.get(va)
                    if writer is not None:
                        detail["original_writer_rva"] = f"0x{writer:x}"
                    raise Divergence("memory", **detail)
        return None

    # -- execution
    def run(self):
        self.setup()
        self.port_state_init()
        uc, X = self.uc, self.X
        self.orig_dirty, self.last_writer = set(), {}
        self.stack_written = set()
        self.reads = hashlib.sha256()
        self.uninitialised = []
        state = dict(pending_call=None, fault=None, done=False, pc=0, count=0)
        significant = [i for i, e in enumerate(self.events) if not self.transparent(e)]
        self.significant = significant
        self.next_sig = 0
        text_lo, text_hi = X + self.orig.text[0], X + self.orig.text[1]

        def on_code(uc_, address, size, _):
            state["pc"] = address
            state["count"] += 1
            if state["count"] > self.INSTRUCTION_LIMIT:
                self.hook_error = Unsupported("instruction_limit", limit=self.INSTRUCTION_LIMIT, pc=f"0x{address - X:x}")
                uc_.emu_stop()
                return
            if state["pending_call"] is not None:
                caller = state["pending_call"]
                state["pending_call"] = None
                self.call_entry(address, caller, in_hook=True)
                if uc_.reg_read(dfl.REGISTERS["eip"]) != address:
                    return
            op = bytes(uc_.mem_read(address, 2))
            if op[0] == 0xE8 or (op[0] == 0xFF and (op[1] >> 3) & 7 == 2):
                state["pending_call"] = address

        def on_mem(uc_, access, address, size, value, _):
            if access == ux.UC_MEM_WRITE:
                for a in range(address, address + size):
                    self.last_writer[a] = state["pc"] - X
                    if a < self.entry_esp and a >= self.stack_low:
                        self.stack_written.add(a)
                self.orig_dirty.add(address & -PAGE)
                if (address + size - 1) & -PAGE != address & -PAGE:
                    self.orig_dirty.add((address + size - 1) & -PAGE)
                if X <= address < X + self.orig.data_start and self.hook_error is None:
                    self.hook_error = Unsupported("write_to_original_code", va=f"0x{address:08x}", pc=f"0x{state['pc'] - X:x}")
                    uc_.emu_stop()
            else:
                if self.stack_low <= address < self.entry_esp:
                    if any(a not in self.stack_written for a in range(address, address + size)) and len(self.uninitialised) < 16:
                        self.uninitialised.append(dict(va=f"0x{address:08x}", size=size, pc=f"0x{state['pc'] - X:x}"))
                elif not (text_lo <= address < text_hi):
                    data = bytes(uc_.mem_read(address, size))
                    self.reads.update(struct.pack("<II", address, size) + data)

        def on_unmapped(uc_, access, address, size, value, _):
            state["fault"] = dict(access=access, address=address, size=size, pc=state["pc"])
            return False

        uc.hook_add(ux.UC_HOOK_CODE, on_code, begin=text_lo, end=text_hi - 1)
        uc.hook_add(ux.UC_HOOK_MEM_READ | ux.UC_HOOK_MEM_WRITE, on_mem)
        uc.hook_add(ux.UC_HOOK_MEM_UNMAPPED, on_unmapped)
        self.hook_error = None
        eip = X + self.rva
        return_va = self.s.meta["return_va"]
        fpcw = self.entry.get("fpu_control")
        if fpcw is not None:
            uc.reg_write(ux.x86_const.UC_X86_REG_FPCW, fpcw & 0xffff)
        while True:
            state["fault"] = None
            try:
                uc.emu_start(eip, 0)
                self.instructions = state["count"]
                if self.hook_error:
                    raise self.hook_error
                raise Unsupported("emulation_stopped", pc=f"0x{state['pc'] - X:x}")
            except ux.UcError as error:
                self.instructions = state["count"]
                if self.hook_error:
                    raise self.hook_error
                fault = state["fault"]
                if fault is None:
                    raise Unsupported("emulator_fault", errno=error.errno, pc=f"0x{state['pc'] - X:x}")
                if fault["access"] != ux.UC_MEM_FETCH_UNMAPPED:
                    raise Unsupported("outside_capture", va=f"0x{fault['address']:08x}", size=fault["size"],
                                      access="write" if fault["access"] in (ux.UC_MEM_WRITE_UNMAPPED,) else "read",
                                      pc=f"0x{fault['pc'] - X:x}")
                target = fault["address"]
                esp = uc.reg_read(dfl.REGISTERS["esp"])
                if target == return_va and esp > self.entry_esp and state["pending_call"] is None:
                    return self.finish()
                caller = state["pending_call"]
                state["pending_call"] = None
                if caller is None:
                    raise Unsupported("jump_outside_original", va=f"0x{target:08x}", pc=f"0x{state['pc'] - X:x}")
                self.call_entry(target, caller, in_hook=False)
                eip = uc.reg_read(dfl.REGISTERS["eip"])

    def call_entry(self, target, caller_pc, in_hook):
        """Original is at a callee entry (esp -> return address). Stub from the port transcript or descend."""
        try:
            key = self.key(target)
            index = self.significant[self.next_sig] if self.next_sig < len(self.significant) else None
            event = self.events[index] if index is not None else None
            if event is not None and self.port_event_key(event) == key:
                self.stub(index, event, caller_pc)
                return
            if key[0] == "rva" and self.X + self.orig.text[0] <= target < self.X + self.orig.text[1]:
                if len(self.descended) < 64:
                    self.descended.append(dict(callee=self.describe_key(key), from_rva=f"0x{caller_pc - self.X:x}"))
                return  # execute the original callee instructions
            raise Divergence("call", index=self.next_sig, original=dict(self.describe_key(key), from_rva=f"0x{caller_pc - self.X:x}"),
                             port=None if event is None else dict(self.describe_key(self.port_event_key(event)), symbol=event.get("symbol")))
        except (Divergence, Unsupported) as error:
            if in_hook:
                self.hook_error = error
                self.uc.emu_stop()
            else:
                raise

    def stub(self, index, event, caller_pc):
        uc, R = self.uc, dfl.REGISTERS
        # advance the port state through transparent events, then this event's body writes
        while self.cursor < index:
            e = self.events[self.cursor]
            self.apply_port_writes(e.get("body_writes", []))
            self.apply_port_writes(e.get("writes", []))
            self.cursor += 1
        self.apply_port_writes(event.get("body_writes", []))
        where = dict(boundary="callee_entry", callee_index=self.next_sig, symbol=event.get("symbol"),
                     from_rva=f"0x{caller_pc - self.X:x}")
        self.compare_state(self.port_state, self.port_dirty, where)
        esp = uc.reg_read(R["esp"])
        sig = event["signature"]
        port_stack = bytes.fromhex(event["stack"])
        port_esp = event["registers"]["esp"]
        if not sig["known"]:
            raise Unsupported("callee_signature_unknown", symbol=event.get("symbol"))
        if sig["float_args"] or (sig["ret_tag"] == 16 and sig["ret_base"] == 8):
            raise Unsupported("callee_float_abi", symbol=event.get("symbol"))
        pointer_pairs = []
        shape = sig.get("args", [])
        slots, offset = [], 4
        for i in range(sig["argc"]):
            length = shape[i][0] if i < len(shape) else 4
            slots.append((offset, length))
            offset += max(4, (length + 3) & -4)
        if len(shape) < sig["argc"] or offset - 4 != sig["arg_bytes"]:
            slots = [(4 + 4 * i, 4) for i in range(sig["arg_bytes"] // 4)]
        for i, (slot, length) in enumerate(slots):
            # Only the argument's declared bytes are an input: a char/short argument's upper
            # slot bytes are unspecified in the x86 ABI (the callee reads the declared width).
            width = length if length in (1, 2) else 4
            mask = (1 << (8 * width)) - 1
            for part in range(0, max(length, 4), 4):
                o = u32(bytes(uc.mem_read(esp + slot + part, 4))) & mask
                p = u32(port_stack, slot + part) & mask if slot + part + 4 <= len(port_stack) else None
                if o != p:
                    break
            if o == p:
                continue
            if p is not None and self.stack_low <= o < self.entry_esp and self.stack_low <= p < self.entry_esp:
                extent = shape[i][1] if i < len(shape) else -1
                for off in range(min(max(extent, 0), 4096)):
                    a = o + off
                    if a >= self.entry_esp or p + off - port_esp >= len(port_stack):
                        break
                    if a in self.stack_written and bytes(uc.mem_read(a, 1))[0] != port_stack[p + off - port_esp]:
                        raise Divergence("call_argument_pointee", **where, argument=i, offset=off,
                                         original=bytes(uc.mem_read(a, 1)).hex(), port=f"{port_stack[p + off - port_esp]:02x}")
                pointer_pairs.append((p, o, extent if extent > 0 else 0x1000))
                continue
            if p is not None and (o ^ p) & 0xff == 0:
                # Equal low byte, different upper slot bytes: typical of a byte parameter that the
                # port's callee definition declares wider (e.g. unsigned char vs int, MSVC C4028).
                # Not hidden: the case is EQUAL_WITH_WARNINGS until the callee's read width is
                # shown from original instructions; a full-width consumer would really differ.
                if len(self.warnings) < 16:
                    self.warnings.append(dict(kind="narrow_argument_upper_bytes", **where, argument=i,
                                              original=f"0x{o:08x}", port=f"0x{p:08x}"))
                continue
            raise Divergence("call_argument", **where, argument=i, original=f"0x{o:08x}",
                             port=None if p is None else f"0x{p:08x}")
        cc = CALLCONV.get(sig["callconv"], str(sig["callconv"]))
        for reg in ({"thiscall": ["ecx"], "fastcall": ["ecx", "edx"]}.get(cc, [])):
            if uc.reg_read(R[reg]) != event["registers"][reg]:
                raise Divergence("call_register_argument", **where, register=reg,
                                 original=f"0x{uc.reg_read(R[reg]):08x}", port=f"0x{event['registers'][reg]:08x}")
        # replay the callee's writes
        arg_lo, arg_hi = port_esp + 4, port_esp + 4 + sig["arg_bytes"]
        pointer_pairs.sort(reverse=True)
        applied = []
        full = FULL_OUT_PARAMS.get(undecorate(event.get("symbol") or ""), {})
        known_ranges = []
        for arg, width in full.items():
            pp, oo = u32(port_stack, 4 + 4 * arg), u32(bytes(uc.mem_read(esp + 4 + 4 * arg, 4)))
            if self.stack_low <= pp < self.entry_esp and self.stack_low <= oo < self.entry_esp:
                known_ranges.append((pp, oo, width))
        for w in event.get("writes", []):
            va, data = w["va"], bytes.fromhex(w["after"])
            for k, byte in enumerate(data):
                a = va + k
                if self.stack["va"] <= a < self.entry_esp:
                    if arg_lo <= a < arg_hi:
                        continue
                    pair = next(((p, o) for p, o, n in pointer_pairs if p <= a < p + n), None)
                    if pair is None:
                        continue
                    if not any(pp <= a < pp + wd for pp, _, wd in known_ranges):
                        self.unproven_out_write = True   # extent of this callee's out-parameter is not evidenced
                    a = pair[1] + a - pair[0]
                    self.stack_written.add(a)
                region = self.s.region(a)
                if region in self.port_data:
                    continue
                uc.mem_write(a, bytes([byte]))
                applied.append(a)
        for a in applied:
            self.orig_dirty.add(a & -PAGE)
        self.apply_port_writes(event.get("writes", []))
        # full-width replay of evidenced out-parameters: bytes the port callee left unchanged are
        # still written by the callee, so take the port's post-call bytes for the whole extent
        for pp, oo, width in known_ranges:
            for k in range(width):
                r = self.s.region(pp + k)
                byte = self.port_state[r["offset"] + pp + k - r["va"]]
                uc.mem_write(oo + k, bytes([byte]))
                self.stack_written.add(oo + k)
                applied.append(oo + k)
                self.orig_dirty.add((oo + k) & -PAGE)
        self.cursor = index + 1
        self.reads.update(json.dumps([event.get("symbol"), event["after"]["eax"], event["after"]["edx"],
                                      event.get("writes", [])], sort_keys=True).encode())
        after = event["after"]
        ret = u32(bytes(uc.mem_read(esp, 4)))
        uc.reg_write(R["eax"], after["eax"])
        uc.reg_write(R["edx"], after["edx"])
        uc.reg_write(R["ecx"], after["ecx"])
        uc.reg_write(R["esp"], esp + after["esp"] - port_esp)
        uc.reg_write(R["eip"], ret)
        self.next_sig += 1

    def finish(self):
        uc, R = self.uc, dfl.REGISTERS
        if self.next_sig < len(self.significant):
            event = self.events[self.significant[self.next_sig]]
            raise Divergence("call", index=self.next_sig, original=None,
                             port=dict(self.describe_key(self.port_event_key(event)), symbol=event.get("symbol")))
        exit_regs = self.s.meta["exit"]["registers"]
        esp = uc.reg_read(R["esp"])
        if esp != exit_regs["esp"]:
            raise Divergence("abi", detail="esp after return", original=f"0x{esp:08x}", port=f"0x{exit_regs['esp']:08x}")
        for reg in ("ebx", "esi", "edi", "ebp"):
            if uc.reg_read(R[reg]) != self.entry[reg]:
                raise Divergence("abi", detail=f"{reg} not preserved by original")
        sig = self.ret_kind
        if sig["known"] and not (sig["ret_tag"] == 16 and sig["ret_base"] == 1):
            if sig["ret_tag"] == 16 and sig["ret_base"] == 8:
                raise Unsupported("float_return")
            width = sig["ret_len"] if sig["ret_len"] in (1, 2, 4, 8) else 4
            mask = (1 << (8 * min(width, 4))) - 1
            o, p = uc.reg_read(R["eax"]) & mask, exit_regs["eax"] & mask
            if o != p:
                raise Divergence("return_value", register="eax", width=width, original=f"0x{o:x}", port=f"0x{p:x}")
            if width == 8 and uc.reg_read(R["edx"]) != exit_regs["edx"]:
                raise Divergence("return_value", register="edx", original=f"0x{uc.reg_read(R['edx']):x}",
                                 port=f"0x{exit_regs['edx']:x}")
        # final memory: port post-state against original, on every page either side changed
        post, pre = self.s.post, self.s.pre
        changed = set()
        for r in self.s.regions:
            for off in range(0, r["size"], PAGE):
                a = r["offset"] + off
                if post[a:a + PAGE] != pre[a:a + PAGE]:
                    changed.add(r["va"] + off)
        self.compare_state(post, changed, dict(boundary="return"))
        for r in self.port_data:
            for off in range(0, r["size"], PAGE):
                a = r["offset"] + off
                if post[a:a + PAGE] != pre[a:a + PAGE] and len(self.port_only_writes) < 8:
                    self.port_only_writes.append(dict(region=r["name"], page=f"0x{r['va'] + off:08x}"))
        return True


def port_written_bytes(sample):
    """Bytes the port call changed (pre -> post), all regions; a check that a case is not vacuous."""
    pre, post = sample.pre, sample.post
    if not pre:
        return None
    total = 0
    for off in range(0, len(pre), PAGE):
        a, b = pre[off:off + PAGE], post[off:off + PAGE]
        if a != b:
            total += sum(x != y for x, y in zip(a, b))
    return total


def spread(plan: str, count: int) -> str:
    """Evenly spaced subset of a tick plan (keeps '+' semantics when present)."""
    ticks = plan.split(",")
    if "+" in ticks or count >= len(ticks):
        return plan
    picks = sorted({round(i * (len(ticks) - 1) / max(1, count - 1)) for i in range(count)})
    return ",".join(ticks[i] for i in picks)


def arg0_byte(sample, offset):
    """Byte at [first stack argument + offset] at entry (e.g. a mode field of an object argument), or None."""
    esp = sample.meta["entry"]["registers"]["esp"]
    def read(va, n):
        for r in sample.regions:
            if r["va"] <= va and va + n <= r["va"] + r["size"]:
                return sample.pre[r["offset"] + va - r["va"]:][:n]
    arg = read(esp + 4, 4)
    value = read(u32(arg) + offset, 1) if arg else None
    return value[0] if value else None


def replay_sample(sample, row, original, identity, host_map):
    if sample.status != "returned":
        return dict(verdict="CAPTURE_ABORTED", reason=sample.status), None
    rp = Replay(sample, row, original, identity, host_map)
    result = dict(callees=len(sample.meta["callees"]))
    try:
        rp.run()
        result["verdict"] = "EQUAL"
    except Divergence as d:
        if rp.unproven_out_write:
            # an earlier callee stack out-parameter was replayed by changed bytes only: the original
            # frame may hold stale bytes the callee really overwrote, so this is not a proven divergence
            result.update(verdict="UNSUPPORTED", reason=dict(kind="divergence_after_unproven_out_param_extent",
                                                             divergence=d.details))
        else:
            result.update(verdict="DIVERGENT", divergence=d.details)
    except Unsupported as u:
        result.update(verdict="UNSUPPORTED", reason=u.details)
    if rp.warnings:
        result["warnings"] = rp.warnings[:4]
    result.update(original_instructions=getattr(rp, "instructions", 0), compared_boundaries=rp.boundaries,
                  compared_pages=rp.compared_pages, port_written_bytes=port_written_bytes(sample),
                  descended=rp.descended[:16], transparent=sum(1 for e in rp.events if rp.transparent(e)) if hasattr(rp, "cell_binding") else None,
                  uninitialised_stack_reads=rp.uninitialised[:4], port_only_storage_pages=rp.port_only_writes,
                  code_immediates_bound=getattr(rp, "redirected", None), binding_conflicts=getattr(rp, "binding_conflicts", None))
    signature = None
    if result["verdict"] in ("EQUAL", "DIVERGENT"):
        h = rp.reads.copy()
        h.update(json.dumps(sample.meta["entry"]["registers"]["esp"]).encode())
        stack = sample.pre[rp.stack["offset"] + rp.entry_esp - rp.stack["va"]:][:4 + rp.own_arg_bytes]
        h.update(stack[4:])
        signature = h.hexdigest()
    return result, signature


def run_function(args):
    build = args.build.resolve()
    provider_data = providers(build)
    identity = Identity(build, "eng1", provider_data)
    if args.function not in identity.ledger:
        raise SystemExit(f"{args.function}: not an ENG1 recovery.json row")
    row = identity.ledger[args.function]
    original = Original("eng1")
    if original.sha256 != row["target_sha256"]:
        raise SystemExit("original module differs from the ledger pin")
    provider = identity.provider.get(args.function)
    if not provider:
        raise SystemExit(f"{args.function}: no active port provider in {rel(build)}")
    host_map = MapFile(build / "smoke/RelWithDebInfo/hercules_game_smoke.map")
    target = "eng1!" + undecorate(provider)
    out_root = Path(args.output).resolve().parent / ("raw_" + args.function.replace(".", "_"))
    cases, captures, seen = [], [], {}
    started = time.monotonic()
    eng1_routes = [r for r in args.routes if route_engine(r) == "eng1"]
    # raw samples of one route x tape are replayed and deleted before the next capture: bound that peak
    per_route = min(64, max(1, -(-args.samples // max(1, len(eng1_routes) * len(args.tapes)))))
    for route in args.routes:
        if route_engine(route) != "eng1":
            continue
        for tape in args.tapes:
            out = out_root / f"{route}_{tape}"
            if out.exists():
                for p in out.glob("s*.*"):
                    p.unlink()
            summary = capture(build, target, route, tape, args.ticks, out, spread(args.tick_plan, -(-per_route // args.per_tick)),
                              args.per_tick, per_route, args.stride)
            if summary.get("samples", 0) == 0 and args.fallback:
                summary = capture(build, target, route, tape, args.ticks, out, "0,1,+", 1, per_route)
                summary["fallback"] = True
            captures.append(summary)
            for prefix in sorted(out.glob("s*.json")):
                sample = Sample(prefix.with_suffix(""))
                result, signature = replay_sample(sample, row, original, identity, host_map)
                case = dict(route=route, tape=tape, sample=prefix.stem, tick=sample.meta["tick"],
                            tick_call=sample.meta["tick_call"], **result)
                if args.arg0_byte is not None:
                    case["arg0_byte"] = arg0_byte(sample, args.arg0_byte)
                if signature in seen:
                    case = dict(route=route, tape=tape, sample=prefix.stem, tick=sample.meta["tick"],
                                verdict=result["verdict"], duplicate_of=seen[signature])
                    if args.arg0_byte is not None:
                        case["arg0_byte"] = arg0_byte(sample, args.arg0_byte)
                elif signature:
                    seen[signature] = f"{route}/{tape}/{prefix.stem}"
                    case["input_signature"] = signature[:16]
                cases.append(case)
                if not args.keep_raw:
                    for p in out.glob(prefix.stem + ".*.bin"):
                        p.unlink()
            if not args.keep_raw:
                for p in out.glob("game_stdout.jsonl"):
                    p.unlink()
    unique = [c for c in cases if "duplicate_of" not in c]
    verdicts = Counter(c["verdict"] for c in unique)
    first = next((c for c in unique if c["verdict"] == "DIVERGENT"), None)
    warned = any(c.get("warnings") for c in unique)
    verdict = ("DIVERGENT" if first else ("EQUAL_WITH_WARNINGS" if warned else "EQUAL")
               if verdicts.get("EQUAL") and set(verdicts) <= {"EQUAL", "CAPTURE_ABORTED"}
               else "NO_CASES" if not unique else "PARTIAL" if verdicts.get("EQUAL") else "UNSUPPORTED")
    exe = build / "smoke/RelWithDebInfo/hercules_game_smoke.exe"
    receipt = dict(
        schema=1, kind="gameplay_original_differential", tool=rel(__file__), tool_sha256=file_sha(__file__),
        capture_tool_sha256=file_sha(ROOT / "port/instrumentation/call_capture.c"),
        function=dict(id=row["id"], status=row["status"], rva=row["rva"], size=row["size"], source=row["source"],
                      source_sha256=file_sha(ROOT / row["source"]), provider=provider),
        original=dict(path=MODULES["eng1"]["original"], sha256=original.sha256),
        port=dict(build=rel(build), exe_sha256=file_sha(exe), eng1_dll_sha256=file_sha(exe.parent / "eng1.dll"),
                  provider_check=provider_data.get("counts")),
        recovery_sha256=file_sha(ROOT / "recovery.json"), unicorn=dfl.verify_runtime(ux, dfl.UNICORN_DEPS)["native_dll_sha256"],
        capture=dict(routes=args.routes, tapes=list(args.tapes), ticks=args.ticks, tick_plan=args.tick_plan,
                     per_tick=args.per_tick, runs=[{k: v for k, v in c.items() if k != "tool_stderr" or c.get("samples", 0) == 0}
                                                   for c in captures]),
        cases_captured=len(cases), cases_unique=len(unique), verdicts=dict(verdicts), verdict=verdict,
        first_divergence=None if first is None else {k: first[k] for k in ("route", "tape", "sample", "tick", "divergence", "descended")},
        cases_with_warnings=sum(1 for c in unique if c.get("warnings")),
        first_warning=next((c["warnings"][0] for c in unique if c.get("warnings")), None),
        cases=cases[:args.max_cases], seconds=round(time.monotonic() - started, 1), limits=LIMITS)
    text = json.dumps(receipt, indent=1)
    if len(text) > args.max_receipt_bytes:
        receipt["cases"] = [{k: c.get(k) for k in ("route", "tape", "sample", "tick", "verdict", "duplicate_of")} for c in cases[:args.max_cases]]
        text = json.dumps(receipt, indent=1)
    Path(args.output).write_text(text + "\n")
    if not args.keep_raw:
        # Raw captures are regenerable from the receipt's commands; the receipt keeps the evidence.
        import shutil
        shutil.rmtree(out_root, ignore_errors=True)
    print(json.dumps(dict(function=row["id"], status=row["status"], verdict=verdict, verdicts=dict(verdicts),
                          cases=len(cases), unique=len(unique), first_divergence=receipt["first_divergence"]), indent=None))
    return 1 if verdict == "DIVERGENT" else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("frequency", help="rank executed engine functions on the standard routes")
    f.add_argument("--probe-build", type=Path, required=True, help="build with -DHERCULES_BUILD_ENTRY_COUNTS=ON")
    f.add_argument("--build", type=Path, required=True, help="regular game-smoke build (provider identities)")
    f.add_argument("--routes", nargs="+", default=ROUTES)
    f.add_argument("--tapes", nargs="+", default=list(TAPES))
    f.add_argument("--ticks", type=int, default=3000)
    f.add_argument("--output", type=Path, required=True)
    r = sub.add_parser("run", help="capture live calls of one function and compare with the original")
    r.add_argument("function", help="ENG1 recovery.json id")
    r.add_argument("--build", type=Path, required=True, help="regular game-smoke build")
    r.add_argument("--routes", nargs="+", default=["training", "password3"])
    r.add_argument("--tapes", nargs="+", default=["mixed"])
    r.add_argument("--ticks", type=int, default=3000)
    r.add_argument("--tick-plan", default="0,1,2,5,20,60,150,300,600,1000,1500,2000,2500,2950")
    r.add_argument("--per-tick", type=int, default=1)
    r.add_argument("--stride", type=int, default=1, help="sample every Kth call within a tick (reach later objects of a tick)")
    r.add_argument("--samples", type=int, default=16, help="cap on captured calls per function (split over routes x tapes)")
    r.add_argument("--fallback", action=argparse.BooleanOptionalAction, default=True,
                   help="if no planned tick calls the function, arm every tick from the start")
    r.add_argument("--arg0-byte", type=lambda v: int(v, 0), default=None,
                   help="record the byte at [argument 0 + OFFSET] per case (e.g. 0x23 = ENG1 object mode)")
    r.add_argument("--max-cases", type=int, default=64)
    r.add_argument("--max-receipt-bytes", type=int, default=400_000)
    r.add_argument("--keep-raw", action="store_true")
    r.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "frequency":
        return frequency(args)
    args.samples = max(1, min(args.samples, 1024))
    return run_function(args)


if __name__ == "__main__":
    sys.exit(main())
