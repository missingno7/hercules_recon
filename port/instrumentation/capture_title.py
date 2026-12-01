"""Capture two native probe runs and export any published indexed frame."""

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys
import zlib

from replay import compare, parse_json, require, state_hash, validate_event


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = ROOT / "work" / "campaign_s" / "n1"
WIDTH, HEIGHT = 320, 240


def png_chunk(tag, body):
    return (struct.pack(">I", len(body)) + tag + body
            + struct.pack(">I", zlib.crc32(tag + body)))


def export_indexed_frame(frame, stem):
    indexed = bytes.fromhex(frame["indexed"])
    palette = bytes.fromhex(frame["palette_rgb"])
    require(len(indexed) == WIDTH * HEIGHT and len(palette) == 256 * 3,
            "probe frame has invalid indexed or palette extent")
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 3, 0, 0, 0)
    scanlines = b"".join(b"\0" + indexed[i:i + WIDTH] for i in range(0, len(indexed), WIDTH))
    image = (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header) + png_chunk(b"PLTE", palette)
             + png_chunk(b"IDAT", zlib.compress(scanlines)) + png_chunk(b"IEND", b""))
    stem.with_suffix(".png").write_bytes(image)
    stem.with_suffix(".rgb").write_bytes(palette)
    return hashlib.sha256(indexed + palette).hexdigest()


def capture(probe, args, folder, ordinal):
    run = subprocess.run([probe, *args], cwd=folder, capture_output=True, timeout=30)
    (folder / f"run-{ordinal}.stderr.txt").write_bytes(run.stderr)
    states, frames, events, windows = [], [], [], []
    for line in run.stdout.splitlines():
        record = parse_json(line.decode("ascii"))
        if "event" in record:
            validate_event(record["event"])
            events.append(record["event"])
        elif "state" in record:
            require(state_hash(sorted(record["state"]), record["state"]) == record["state_sha256"],
                    "native state digest disagrees with n4 Python encoding")
            states.append({**record, "events": events})
            events = []
        elif "window_png" in record:
            boundary = record["window_boundary"]
            require(boundary in {"interactive_menu", "passwords"}, "unexpected window boundary")
            image = bytes.fromhex(record["window_png"])
            require(image.startswith(b"\x89PNG\r\n\x1a\n"), "invalid window PNG")
            filename = f"run-{ordinal}-window-{boundary}.png"
            (folder / filename).write_bytes(image)
            windows.append({"boundary": boundary, "file": filename,
                            "size": struct.unpack_from(">II", image, 16),
                            "sha256": hashlib.sha256(image).hexdigest()})
        else:
            frame_boundary = record["frame_boundary"]
            require(frame_boundary in {"completed_dispatch", "renderer_fixture", "interactive_menu"},
                    "unexpected frame boundary")
            stem = folder / f"run-{ordinal}-{record['ordinal']}-{frame_boundary}"
            digest = export_indexed_frame(record, stem)
            frames.append({"boundary": frame_boundary, "ordinal": record["ordinal"], "file": stem.name,
                           "indexed_and_palette_sha256": digest})
    return {"exit_code": run.returncode, "states": states, "frames": frames, "windows": windows,
            "tail_events": events}


def native_startup_trace(run, probe_sha):
    """Seal just the first completed export call as the n4 startup boundary."""
    startup = [state for state in run["states"] if state["boundary"] == "startup_handoff"]
    if len(startup) != 1:
        return None
    record = startup[0]
    fields = sorted(record["state"])
    plan = {"boundary": "startup_handoff", "input": "neutral", "engine_flags": 0,
            "fields": fields, "events": ["input.packet_sample", "resource.sync_read"]}
    plan_sha = hashlib.sha256(json.dumps(plan, sort_keys=True).encode("ascii")).hexdigest()
    header = {"kind": "header", "schema": 1, "boundary": "startup_handoff",
              "scenario": "native-title-first-export-return", "plan_sha256": plan_sha,
              "capture": "native", "provenance_sha256": probe_sha, "fields": fields, "epochs": [1]}
    observation = {key: record[key] for key in ("state", "state_sha256", "events")}
    observation.update(kind="observation", epoch=0, step=1, catch_up=None)
    return BytesIO(b"".join(json.dumps(row).encode("ascii") + b"\n"
                           for row in (header, observation, {"kind": "complete", "count": 1})))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--assets", type=Path)
    mode.add_argument("--renderer-fixture", action="store_true")
    parser.add_argument("--steps", type=int, default=2)
    parser.add_argument("--windowed", action="store_true")
    script = parser.add_mutually_exclusive_group()
    script.add_argument("--script-exit", action="store_true")
    script.add_argument("--script-walk", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    try:
        output = options.output.resolve()
        require(output.is_relative_to(OUTPUT_ROOT), f"output must be under {OUTPUT_ROOT}")
        output.mkdir(parents=True, exist_ok=True)
        args = (["--renderer-fixture"] if options.renderer_fixture else
                ["--windowed" if options.windowed else "--headless", "--assets", str(options.assets.resolve()),
                 "--steps", str(options.steps)])
        if options.script_exit:
            require(options.assets is not None, "scripted Exit requires the TITLE boot mode")
            args.append("--script-exit")
        if options.script_walk:
            require(options.assets is not None, "scripted walk requires the TITLE boot mode")
            args.append("--script-walk")
        runs = [capture(options.probe.resolve(), args, output, i) for i in (1, 2)]
        equal = all(runs[0][key] == runs[1][key] for key in ("states", "tail_events"))
        frames_equal = ([{k: v for k, v in f.items() if k != "file"} for f in runs[0]["frames"]]
                        == [{k: v for k, v in f.items() if k != "file"} for f in runs[1]["frames"]])
        probe_sha = hashlib.sha256(options.probe.read_bytes()).hexdigest()
        left, right = [native_startup_trace(run, probe_sha) for run in runs]
        startup = compare(left, right, native_repeat=True) if left and right else None
        menu_exit = all(any(f["boundary"] == "interactive_menu" for f in run["frames"])
                        and any(s["boundary"] == "normal_exit" for s in run["states"])
                        and run["exit_code"] == 0 for run in runs)
        walk = all({"interactive_menu", "passwords", "eng1_handoff"} <= {s["boundary"] for s in run["states"]}
                   and run["exit_code"] == 0 and (not options.windowed or len(run["windows"]) == 2)
                   for run in runs)
        report = {"mode": ("renderer_fixture" if options.renderer_fixture else
                           "windowed_title" if options.windowed else "headless_title"),
                  "equal_observed_states_and_events": equal, "startup_comparison": startup,
                  "equal_observed_frames": frames_equal,
                  "scripted_menu_exit_complete": options.script_exit and equal and frames_equal and menu_exit,
                  "scripted_walk_complete": options.script_walk and equal and frames_equal and walk,
                  "runs": runs}
        (output / "capture.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        for i, run in enumerate(runs, 1):
            print(f"run {i}: exit {run['exit_code']}, {len(run['frames'])} frame(s), {len(run['states'])} state record(s)")
            for row in run["states"]:
                if row["boundary"] != "direct_engine_return" or row == run["states"][-1]:
                    print(f"  {row['boundary']} {row['state_sha256']}")
        return int(not equal or not frames_equal or any(run["exit_code"] for run in runs)
                   or (options.script_exit and not menu_exit) or (options.script_walk and not walk))
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print(f"capture failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
