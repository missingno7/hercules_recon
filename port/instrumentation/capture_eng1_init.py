"""Run the diagnostic twice and record the demonstrated ENG1 prefix."""

import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess

from capture_title import HEIGHT, OUTPUT_ROOT, WIDTH, export_indexed_frame
from replay import state_hash


def capture(probe, assets, steps, windowed, level=None, training_ticks=None):
    args = [str(probe.resolve()), "--windowed" if windowed else "--headless",
            "--assets", str(assets.resolve()), "--script-walk", "--steps", str(steps)]
    if level is not None:
        args.extend(["--eng1-level", str(level)])
    if training_ticks is not None:
        args.extend(["--eng1-training-ticks", str(training_ticks)])
    timeout = steps if windowed else 120 if training_ticks is not None else 30
    run = subprocess.run(args, capture_output=True, timeout=timeout, check=False)
    records = [json.loads(line) for line in run.stdout.splitlines()]
    engine_start = next((index + 1 for index, record in enumerate(records) if "eng1_traps_armed" in record), len(records))
    handoff = next((record for record in records if record.get("boundary") == "eng1_handoff"), None)
    armed = [record["eng1_traps_armed"] for record in records if "eng1_traps_armed" in record]
    missing = [record["eng1_missing"] for record in records if "eng1_missing" in record]
    calls = [record["eng1_host_call"] for record in records if "eng1_host_call" in record]
    returns = [record["eng1_dispatch_return"] for record in records if "eng1_dispatch_return" in record]
    frames = [record for record in records if record.get("frame_boundary") == "eng1_complete_frame"]
    frame_states = [record for record in records if record.get("boundary") == "eng1_frame_state"]
    level_record = next((record["eng1_probe_level"] for record in records if "eng1_probe_level" in record), None)
    reads = []
    for record in records[engine_start:]:
        event = record.get("event", {})
        if event.get("site") == "resource.sync_read":
            path = bytes.fromhex(event["args"][0][1].removeprefix("archive.")).decode("ascii")
            reads.append({"path": path, "requested_bytes": event["args"][1][1], "result": event["results"][0][1]})
    status = run.returncode & 0xFFFFFFFF
    error = run.stderr.decode("utf-8", errors="replace").splitlines()
    if len(armed) != 1 or handoff is None:
        raise ValueError(f"probe did not enter the armed ENG1 path (0x{status:08x}): {error[-5:]}")
    if state_hash(sorted(handoff["state"]), handoff["state"]) != handoff["state_sha256"]:
        raise ValueError("TITLE handoff state is inconsistent with the n4 encoder")
    if level is not None and (level_record is None or level_record["forced"] != level):
        raise ValueError("ENG1 probe did not publish the requested level fixture")
    boundary = None
    if missing:
        if len(missing) != 1 or missing[0]["status"] != status or missing[0]["first_reach_order"] != 1 or frames:
            raise ValueError("missing-symbol trap disagrees with the process status or frame tape")
    elif status == 0 and training_ticks is None:
        if len(frames) != 1 or len(frame_states) != 1 or not returns:
            raise ValueError("probe exited without a completed ENG1 dispatch and publication")
        frame_state = frame_states[0]
        if (frame_state["state"]["engine.module"] != "eng1" or
                state_hash(sorted(frame_state["state"]), frame_state["state"]) != frame_state["state_sha256"]):
            raise ValueError("ENG1 frame state disagrees with n4's state hash encoder")
    elif status != 0:
        final = error[-1] if error else ""
        slot = re.fullmatch(r"TITLE host: unimplemented host slot (\d+) \(\+0x[0-9a-f]+\)", final)
        if slot and calls and calls[-1]["slot"] == int(slot[1]):
            boundary = {"kind": "host_slot", **calls[-1], "message": final}
        else:
            boundary = {"kind": "runtime_stop", "message": final,
                        "last_host_call": calls[-1] if calls else None}
    result = {"title_handoff_state_sha256": handoff["state_sha256"],
              "trap_inventory": armed[0], "engine_host_calls": calls,
              "archive_reads": reads,
              "completed_dispatches": returns, "missing_reaches": missing,
              "process_exit_status": f"0x{status:08x}", "blocked_boundary": boundary,
              "frame": frames[0] if frames else None, "frame_state": frame_states[0] if frame_states else None,
              "level_fixture": level_record}
    if training_ticks is not None:
        states = [record for record in records if record.get("boundary") == "eng1_training_tick"]
        for tick, record in enumerate(states, 1):
            state = record["state"]
            if (state["engine.module"] != "eng1" or state["engine.tick"] != tick or
                    state_hash(sorted(state), state) != record["state_sha256"]):
                raise ValueError(f"invalid ENG1 Training state at tick {tick}")
        if status == 0 and len(states) != training_ticks:
            raise ValueError("ENG1 exited without the complete Training tick sequence")
        # Retain exact call order for the init diagnostic and a compact count
        # plus digest for the much longer gameplay tape. Stops retain their caller.
        del result["engine_host_calls"]
        result["engine_host_call_counts"] = dict(sorted(Counter(call["slot"] for call in calls).items()))
        encoded_calls = json.dumps(calls, sort_keys=True, separators=(",", ":")).encode("ascii")
        result["engine_host_call_sha256"] = hashlib.sha256(encoded_calls).hexdigest()
        result["training_states"] = states
        result["training_frames"] = [record for record in records
                                     if record.get("frame_boundary", "").startswith("eng1_tick_")]
        result["training_windows"] = [record for record in records
                                      if record.get("window_boundary", "").startswith("eng1_tick_")]
        result["training_key_events"] = [record["event"]["args"] for record in records[engine_start:]
                                         if record.get("event", {}).get("site") == "input.script_key"]
        checkpoints = sorted({30, 60, 120, 300, training_ticks} & set(range(1, len(states) + 1)))
        labels = [f"eng1_tick_{tick}" for tick in checkpoints]
        if ([record["frame_boundary"] for record in result["training_frames"]] != labels or
                [record["window_boundary"] for record in result["training_windows"]] != (labels if windowed else [])):
            raise ValueError("ENG1 Training capture checkpoints disagree with the completed tick prefix")
    return result


def compare_window_frames(frames, windows, directory):
    from PIL import Image

    receipts = []
    for frame, window in zip(frames, windows, strict=True):
        palette = bytes.fromhex(frame["palette_rgb"])
        cpu = Image.frombytes("P", (WIDTH, HEIGHT), bytes.fromhex(frame["indexed"]))
        cpu.putpalette(palette)
        png = bytes.fromhex(window["window_png"])
        presented = Image.open(BytesIO(png)).convert("RGB")
        scale = presented.width // WIDTH
        size = (WIDTH * scale, HEIGHT * scale)
        if scale < 1 or presented.size != size:
            raise ValueError(f"unexpected SDL presentation size {presented.size}")
        expected = cpu.convert("RGB").resize(size, Image.Resampling.NEAREST)
        if expected.tobytes() != presented.tobytes():
            raise ValueError(f"SDL pixels differ from the CPU frame at {frame['frame_boundary']}")
        path = directory / f"{frame['frame_boundary']}-window.png"
        path.write_bytes(png)
        receipts.append({"tick": int(frame["frame_boundary"].rsplit("_", 1)[1]), "size": list(size),
                         "file": path.name, "rgb_sha256": hashlib.sha256(presented.tobytes()).hexdigest()})
    return receipts


def capture_pair(probe, assets, steps, windowed, output, level=None, training_ticks=None):
    output = output.resolve()
    if not output.is_relative_to(OUTPUT_ROOT):
        raise ValueError(f"output must be under {OUTPUT_ROOT}")
    runs = [capture(probe, assets, steps, windowed, level, training_ticks) for _ in range(2)]
    if runs[0] != runs[1]:
        raise ValueError("ordered ENG1 prefix differs between runs")
    result = {"mode": "windowed" if windowed else "headless", "identical_runs": len(runs), **runs[0]}
    frame = result.pop("frame")
    frame_state = result.pop("frame_state")
    if frame:
        stem = output.parent / "eng1_first_frame"
        digest = export_indexed_frame(frame, stem)
        result["first_frame"] = {"ordinal": frame["ordinal"], "png": stem.with_suffix(".png").name,
                                 "palette": stem.with_suffix(".rgb").name,
                                 "state": frame_state["state"], "state_sha256": frame_state["state_sha256"],
                                 "indexed_and_palette_sha256": digest}
    if training_ticks is not None:
        windows = result.pop("training_windows")
        frames = result.pop("training_frames")
        states = result.pop("training_states")
        result["training_target_ticks"] = training_ticks
        result["training_checkpoints"] = []
        result["training_ticks"] = len(states)
        hashes = output.with_name("tick_hashes.json")
        tape = [[record["state"]["engine.tick"], record["state_sha256"],
                 record["state"].get("input.packet_buttons_active_low")] for record in states]
        tape_bytes = (json.dumps(tape, indent=2) + "\n").encode("ascii")
        hashes.write_bytes(tape_bytes)
        result["tick_hashes"] = {"file": hashes.name, "sha256": hashlib.sha256(tape_bytes).hexdigest(),
                                 "columns": ["tick", "state_sha256", "input.packet_buttons_active_low"]}
        for record in frames:
            stem = output.parent / record["frame_boundary"]
            index = int(record["frame_boundary"].rsplit("_", 1)[1])
            digest = export_indexed_frame(record, stem)
            result["training_checkpoints"].append({
                "tick": index, "png": stem.with_suffix(".png").name, "palette": stem.with_suffix(".rgb").name,
                "ordinal": record["ordinal"], "indexed_and_palette_sha256": digest, **states[index - 1],
            })
        if windowed:
            result["window_checkpoints"] = compare_window_frames(frames, windows, output.parent)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", type=Path)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--steps", type=int, default=370)
    parser.add_argument("--windowed", action="store_true")
    parser.add_argument("--eng1-level", type=int)
    parser.add_argument("--eng1-training-ticks", type=int)
    args = parser.parse_args()
    steps = max(args.steps, args.eng1_training_ticks + 400) if args.eng1_training_ticks is not None else args.steps
    result = capture_pair(args.probe, args.assets, steps, args.windowed, args.output,
                          args.eng1_level, args.eng1_training_ticks)
    stop = result["missing_reaches"] or result["blocked_boundary"] or result.get("first_frame", {
        "training_ticks": result.get("training_ticks"), "tick_hashes": result.get("tick_hashes")})
    print(result["process_exit_status"], stop)


if __name__ == "__main__":
    main()
