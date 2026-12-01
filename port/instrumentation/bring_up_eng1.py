"""Freeze a published F1 drop, audit its link and update the ENG1 reach list."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess

from capture_eng1_init import capture_pair
from capture_title import OUTPUT_ROOT, ROOT
from eng1_gap_object import link_names


F1 = ROOT / "work/campaign_s/F1/init/probe_overlay"
L1 = ROOT / "work/campaign_s/L1"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def save(path, data):
    if not path.is_file() or path.read_bytes() != data:
        path.write_bytes(data)


def save_json(path, value):
    save(path, (json.dumps(value, indent=2) + "\n").encode("utf-8"))


def snapshot(overlay, canonical_units, views_path, providers_path):
    published = overlay / "files.json"
    if not published.is_file():
        return None
    manifest = published.read_bytes()
    release = json.loads(manifest)
    if release["schema"] != 1:
        raise ValueError("unsupported F1 overlay schema")
    overlay_sha = sha256(manifest)
    extra = {}
    for source in canonical_units:
        if not source.is_relative_to("src/eng1") or ".." in source.parts or source.suffix not in {".c", ".cpp"}:
            raise ValueError(f"invalid existing ENG1 source unit {source}")
        extra[source.as_posix()] = (ROOT / source).read_bytes()
    files = {}
    diffs = {}
    for row in release["files"]:
        source = Path(row["source"])
        candidate = (ROOT / row["candidate"]).resolve()
        diff = (ROOT / row["diff"]).resolve()
        if (source.is_absolute() or ".." in source.parts or len(source.parts) < 3 or
                source.parts[0] != "src" or source.suffix not in {".c", ".cpp", ".h"} or
                not candidate.is_relative_to(overlay) or not diff.is_relative_to(overlay)):
            raise ValueError(f"invalid F1 candidate path for {source}")
        payload = candidate.read_bytes()
        if sha256(payload) != row["sha256"]:
            raise ValueError(f"F1 publication changed while reading {source}")
        source_file = ROOT / source
        original = source_file.read_bytes() if source_file.is_file() else b""
        verified_bases = {sha256(original), sha256(original.replace(b"\r\n", b"\n"))}
        if not source_file.is_file():
            verified_bases.add(None)
        if original.replace(b"\r\n", b"\n") != payload and row["base_sha256"] not in verified_bases:
            raise ValueError(f"F1 overlay has a changed canonical preimage for {source}")
        files[source.as_posix()] = payload
        diffs[source.as_posix()] = sha256(diff.read_bytes())
    if published.read_bytes() != manifest:
        raise ValueError("F1 updated files.json while it was being frozen")
    files = extra | files
    providers = json.loads(providers_path.read_bytes()) if providers_path.is_file() else []
    for provider in providers:
        source = Path(provider["source"])
        candidate = (ROOT / provider["candidate"]).resolve()
        if (not source.is_relative_to("src/eng1") or ".." in source.parts or
                source.suffix not in {".c", ".cpp", ".h"} or
                not candidate.is_relative_to(ROOT / "work/campaign_s")):
            raise ValueError(f"invalid reviewed ENG1 provider: {source}")
        payload = candidate.read_bytes()
        if sha256(payload) != provider["sha256"]:
            raise ValueError(f"reviewed ENG1 provider changed: {candidate}")
        name = source.as_posix()
        if name in files and files[name].replace(b"\r\n", b"\n") != payload:
            raise ValueError(f"published ENG1 providers conflict for {source}")
        source_file = ROOT / source
        if source_file.is_file():
            canonical = source_file.read_bytes().replace(b"\r\n", b"\n")
            if canonical != payload and sha256(canonical) != provider.get("base_sha256"):
                raise ValueError(f"canonical ENG1 provider differs from the reviewed inputs: {source}")
        files[name] = payload
    views = []
    for view in json.loads(views_path.read_bytes()) if views_path.is_file() else []:
        if "owner" in view:
            owner = view["owner"]
            owner_data = files.get(owner["source"])
            if owner_data is None:
                owner_data = (ROOT / owner["source"]).read_bytes()
            if owner["defined"].encode() in owner_data:
                continue
            if owner["view"].encode() not in owner_data:
                raise ValueError(f"verified view owner changed: {view['symbol']} in {owner['source']}")
        source = Path(view["source"])
        if not source.is_relative_to("src/eng1") or ".." in source.parts or source.suffix not in {".c", ".cpp"}:
            raise ValueError(f"invalid verified ENG1 view source {source}")
        source = source.as_posix()
        payload = files[source] if source in files else (ROOT / source).read_bytes()
        payload = payload.replace(b"\r\n", b"\n")
        before, after = view["before"].encode(), view["after"].encode()
        count = view.get("count", 1)
        if payload.count(before) == count and not payload.count(after):
            payload = payload.replace(before, after, count)
        elif payload.count(before) or payload.count(after) != count:
            raise ValueError(f"verified view no longer has the expected references: {view['symbol']} in {source}")
        files[source] = payload
        views.append(view)
    hashes = {source: sha256(data) for source, data in sorted(files.items())}
    fingerprint = sha256(manifest + json.dumps([hashes, views, providers]).encode("ascii"))
    folder = OUTPUT_ROOT / "eng1-overlay-inputs" / fingerprint[:16]
    folder.mkdir(parents=True, exist_ok=True)
    for source, payload in files.items():
        out = folder / source
        out.parent.mkdir(parents=True, exist_ok=True)
        save(out, payload)
    save(folder / "files.json", manifest)
    projection = folder / "projection.json"
    save_json(projection, {"files": {source: source for source in files if Path(source).suffix != ".h"},
                           "headers": {source: source for source in files if Path(source).suffix == ".h"},
                           "overlay_sha256": overlay_sha,
                           "input_sha256": fingerprint, "diff_sha256": diffs, "file_sha256": hashes,
                           "verified_views": views, "reviewed_providers": providers})
    return overlay_sha, fingerprint, projection


def invoke(command, log, *, allow_missing=False):
    env = dict(os.environ, VSLANG="1033",
               HERCULES_COMPILE_METRICS_DIR=str(OUTPUT_ROOT.parent / "compiler_events"))
    with log.open("wb") as stream:
        run = subprocess.run(command, cwd=ROOT / "port", env=env, stdout=stream, stderr=subprocess.STDOUT)
    if run.returncode and not allow_missing:
        raise RuntimeError(f"build failed ({run.returncode}); see {log}")


def append_reach(report, result, folder, fingerprint, projection, names, scenario):
    if "seed" not in result and result["title_handoff_state_sha256"] != report["title_handoff_state_sha256"]:
        raise ValueError("TITLE handoff hash changed during ENG1 bring-up")
    pass_name = folder.name
    reached = report["missing_reaches"]
    boundary = result.get("first_frame") or result["blocked_boundary"]
    if "training_ticks" in result and result["process_exit_status"] == "0x00000000":
        boundary = {"kind": "sweep_complete" if "seed" in result else "training_complete",
                    "tick": result["training_ticks"], "tick_hashes": result["tick_hashes"]}
    if boundary is not None:
        boundary = {**boundary, "probe": pass_name}
    for record in result["missing_reaches"]:
        prior = next((item for item in reached if item["name"] == record["name"]), None)
        if prior is None:
            prior = {**record, "first_reach_order": len(reached) + 1, "probe": pass_name, "scenario": scenario,
                     "first_observed_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            if "training_ticks" in result:
                prior["completed_training_ticks"] = result["training_ticks"]
            reached.append(prior)
        elif record.get("access") == "execute" and prior["kind"] == "data":
            prior.update(kind=record["kind"], caller=record["caller"], confirmed_probe=pass_name)
        boundary = {**record, "first_reach_order": prior["first_reach_order"], "probe": pass_name}
    key = "current_boundary" if scenario == "primary" else "parallel_boundary"
    report[key] = boundary
    if scenario != "primary":
        report.setdefault("parallel_boundaries", {})[scenario] = boundary
    report["probe_passes"].append({
        "name": pass_name, "overlay_sha256": fingerprint, "projection": str(projection.relative_to(OUTPUT_ROOT)),
        "scenario": scenario,
        "captures": str((folder / "capture.json").relative_to(OUTPUT_ROOT)),
        "ordinary_unresolved_names": len(names), "symbols_armed": sum(result["trap_inventory"].values()),
        "process_exit_status": result["process_exit_status"],
        "matching_runs": result["identical_runs"], "completed_dispatches": len(result["completed_dispatches"]),
    })
    if "training_ticks" in result:
        report["probe_passes"][-1]["training_ticks"] = result["training_ticks"]
        if boundary is not None:
            boundary["completed_training_ticks"] = result["training_ticks"]


def main(args):
    published = snapshot(args.overlay.resolve(), args.canonical_unit, args.verified_views, args.reviewed_providers)
    if published is None:
        print("F1 overlay has no published files.json.")
        return
    overlay_sha, fingerprint, projection = published
    path = OUTPUT_ROOT / "eng1_init_path.json"
    report = json.loads(path.read_bytes())
    passes = report["probe_passes"]
    scenario_prefix = "alternate_panel" if args.alternate_panel else "primary"
    levels = args.eng1_level or [None]
    if args.include_training:
        levels = [None, *levels]
    cases = {scenario_prefix if level is None else f"{scenario_prefix}_level_{level}": level
             for level in levels}
    if args.training_ticks is not None:
        cases = {"training_replay": None}
    if args.sweep_seed is not None:
        cases = {f"sweep_level_{row:02d}": row for row in (args.eng1_level or range(12))}
    basis = {path: sha256((ROOT / path).read_bytes()) for path in ("recovery.json", "config/eng1/sources.json")}
    binding_data = (OUTPUT_ROOT / "eng1_init_bindings.json").read_bytes()
    basis["eng1_init_bindings.json"] = sha256(binding_data)
    if args.training_ticks is not None:
        basis.update(training_target_ticks=args.training_ticks, compare_window=args.compare_window)
    if args.sweep_seed is not None:
        basis.update(sweep_seed=args.sweep_seed, sweep_target_ticks=args.sweep_ticks)
        basis["config/eng3/sources.json"] = sha256((ROOT / "config/eng3/sources.json").read_bytes())
        basis["port/instrumentation/startup_probe.c"] = sha256((ROOT / "port/instrumentation/startup_probe.c").read_bytes())
        basis["port/title_host.c"] = sha256((ROOT / "port/title_host.c").read_bytes())
    if args.training_pcm:
        basis["training_pcm"] = True
    if not args.force:
        complete = {p.get("scenario", "primary") for p in passes
                    if p.get("projection_sha256", p.get("overlay_sha256")) == fingerprint
                    and p.get("input_basis") == basis
                    and (not args.compare_window or p.get("window_comparison"))}
        cases = {scenario: level for scenario, level in cases.items() if scenario not in complete}
    if not cases:
        print(f"F1 overlay {fingerprint[:16]} already probed.")
        return
    if args.sweep_seed is not None or args.training_pcm:
        captures = OUTPUT_ROOT / "eng1-round9"
    else:
        captures = OUTPUT_ROOT / ("eng1-round8" if args.training_ticks is not None else "eng1-round5")
    folder = captures / f"{len(passes) + 1:02d}-{fingerprint[:12]}"
    folder.mkdir(parents=True, exist_ok=True)
    build = OUTPUT_ROOT / "build-eng1-loop"
    audit = folder / "link.log"
    eng3_audit = folder / "eng3-link.log" if args.sweep_seed is not None and {2, 8, 10}.intersection(cases.values()) else None
    configure = [args.cmake, "--preset", "msvc-x86", "-B", str(build), "-DHERCULES_BUILD_ENG1_INIT_PROBE=ON",
                 f"-DHERCULES_ENG1_PROBE_OVERLAY={projection}", f"-DHERCULES_ENG1_GAP_LINK_LOG={audit}",
                 f"-DHERCULES_ENG1_PROBE_ALTERNATE_PANEL={'ON' if args.alternate_panel else 'OFF'}",
                 f"-DHERCULES_ENG1_L1_SELECTION={L1 / 'inputs/sources.json'}",
                 f"-DHERCULES_ENG1_GAP_KINDS={L1 / 'link_baseline.json'}", "-DHERCULES_ENG1_GAP_BINDINGS=",
                 f"-DHERCULES_ENG3_SWEEP_LINK_LOG={eng3_audit or ''}"]
    compile_target = [args.cmake, "--build", str(build), "--config", "RelWithDebInfo", "--target"]
    invoke(configure, folder / "configure.log")
    invoke([*compile_target, "hercules_eng1_probe_link_audit"], audit, allow_missing=True)
    names = link_names(audit)
    bindings = json.loads(binding_data)
    bindings = {name: binding for name, binding in bindings.items() if name in names}
    if bindings:
        bind_path = folder / "bindings.json"
        save_json(bind_path, bindings)
        invoke([*configure, f"-DHERCULES_ENG1_GAP_BINDINGS={bind_path}"], folder / "configure-bindings.log")
    invoke([*compile_target, "hercules_eng1_probe"], folder / "build.log")
    if eng3_audit:
        invoke([*compile_target, "hercules_eng3_sweep_link_audit"], eng3_audit, allow_missing=True)
        eng3_names = link_names(eng3_audit)
        invoke([*compile_target, "hercules_eng3_diagnostic"], folder / "eng3-build.log")
    probe = build / "RelWithDebInfo/hercules_eng1_probe.exe"
    for scenario, row in cases.items():
        folder = captures / f"{len(passes) + 1:02d}-{fingerprint[:12]}"
        folder.mkdir(parents=True, exist_ok=True)
        if args.sweep_seed is not None:
            # TITLE's dispatch skips Playroom (0) and routes case 4 to 5.
            # Probe these retained table entries separately via the existing
            # ENG1 context fixture. All other entries use TITLE's own choice.
            level = row if row in (0, 4) else None
            password = None if row in (0, 1, 4) else row
            steps = min(10000, max(args.steps, args.sweep_ticks + 2500))
            result = capture_pair(probe, args.assets, steps, False, folder / "capture.json",
                                  level, args.sweep_ticks, seed=args.sweep_seed, password_level=password)
        else:
            level = row
            steps = max(args.steps, args.training_ticks + 400) if args.training_ticks is not None else args.steps
            result = capture_pair(probe, args.assets, steps, False, folder / "capture.json", level,
                                  args.training_ticks, pcm=args.training_pcm)
        eng3 = args.sweep_seed is not None and row in (2, 8, 10) and eng3_audit is not None
        append_reach(report, result, folder, overlay_sha, projection, eng3_names if eng3 else names, scenario)
        passes[-1].update(projection_sha256=fingerprint, input_basis=basis,
                          diagnostic_bindings={} if eng3 else bindings,
                          link_audit=str((eng3_audit if eng3 else audit).relative_to(OUTPUT_ROOT)))
        boundary = report["parallel_boundaries"][scenario] if scenario != "primary" else report["current_boundary"]
        if args.sweep_seed is not None:
            by_seed = report.setdefault("level_sweeps", {}).setdefault(result["seed"], {})
            by_seed[str(row)] = {
                "level": row, "selection_path": ("eng1_context_fixture" if level is not None else
                                                 "title_password" if password is not None else "title_start_game"),
                "title_selection": result["title_selection"], "ticks": result["training_ticks"],
                "target_ticks": result["training_target_ticks"], "matching_runs": result["identical_runs"],
                "sampled_button_mask": result["sampled_button_mask"],
                "first_stop": None if result["process_exit_status"] == "0x00000000" else boundary,
                "last_good_frame": result.get("last_good_frame"),
                "capture": (folder / "capture.json").relative_to(OUTPUT_ROOT).as_posix(),
            }
        save_json(path, report)
        print(scenario, result["process_exit_status"], boundary, flush=True)
        if args.compare_window:
            window_dir = folder / "window"
            window_dir.mkdir(exist_ok=True)
            presented = capture_pair(probe, args.assets, steps, True, window_dir / "capture.json", level,
                                     args.training_ticks)
            compare_fields = ("training_ticks", "tick_hashes", "training_checkpoints", "training_key_events",
                              "missing_reaches", "process_exit_status", "blocked_boundary")
            for field in compare_fields:
                if presented[field] != result[field]:
                    raise ValueError(f"windowed and headless Training disagree at {field}")
            result["window_comparison"] = {
                "capture": "window/capture.json", "identical_tick_hashes": True,
                "identical_cpu_frames": True, "presented_frames": len(presented["window_checkpoints"]),
            }
            save_json(folder / "capture.json", result)
            passes[-1]["window_comparison"] = result["window_comparison"]
            save_json(path, report)
            print("SDL presentation", result["window_comparison"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cmake", default="cmake")
    parser.add_argument("--overlay", type=Path, default=F1)
    parser.add_argument("--assets", type=Path, default=ROOT / "assets/pc/HERCULES")
    parser.add_argument("--canonical-unit", type=Path, action="append", default=[],
                        help="select an already reconstructed ENG1 provider for this diagnostic")
    parser.add_argument("--verified-views", type=Path, default=OUTPUT_ROOT / "eng1_init_views.json",
                        help="apply exact original-backed provider references to the diagnostic source view")
    parser.add_argument("--reviewed-providers", type=Path, default=OUTPUT_ROOT / "eng1_init_units.json",
                        help="include hash-pinned source units from reviewed packages in the diagnostic projection")
    parser.add_argument("--alternate-panel", action="store_true", help="exercise the measured parallel panel provider")
    parser.add_argument("--eng1-level", type=int, action="append",
                        help="exercise an ENG1 context-level fixture; repeat to share one probe build")
    parser.add_argument("--include-training", action="store_true",
                        help="also run the normal TITLE Start Game path before the explicit levels")
    parser.add_argument("--steps", type=int, default=370)
    parser.add_argument("--training-ticks", type=int,
                        help="run the normal TITLE Start Game path through this many ENG1 simulation ticks")
    parser.add_argument("--compare-window", action="store_true", help="repeat Training with SDL presentation")
    parser.add_argument("--training-pcm", action="store_true", help="export the paired 600-tick Training mix as WAV")
    parser.add_argument("--sweep-seed", type=lambda value: int(value, 0),
                        help="run the TITLE level table twice per level with this nonzero 32-bit seed")
    parser.add_argument("--sweep-ticks", type=int, default=3000)
    parser.add_argument("--force", action="store_true", help="repeat the current drop after a host change")
    args = parser.parse_args()
    if args.training_ticks is not None and (not 1 <= args.training_ticks <= 9600 or
                                           args.eng1_level or args.include_training or args.alternate_panel):
        parser.error("--training-ticks requires 1 through 9600 ticks on the normal Training path")
    if args.compare_window and args.training_ticks is None:
        parser.error("--compare-window requires --training-ticks")
    if args.training_pcm and (args.training_ticks != 600 or args.compare_window):
        parser.error("--training-pcm requires the headless --training-ticks 600 capture")
    if args.sweep_seed is not None and (
            not 1 <= args.sweep_seed <= 0xffffffff or not 1 <= args.sweep_ticks <= 8800 or
            args.training_ticks is not None or args.include_training or args.alternate_panel or
            any(level not in range(12) for level in args.eng1_level or [])):
        parser.error("--sweep-seed requires a nonzero 32-bit seed, up to 8800 ticks, and optional TITLE level indices")
    main(args)
