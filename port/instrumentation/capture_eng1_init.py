"""Run the diagnostic twice and record the demonstrated ENG1 prefix."""

import argparse
import json
from pathlib import Path
import re
import subprocess

from capture_title import OUTPUT_ROOT, export_indexed_frame
from replay import state_hash


def capture(probe, assets, steps, windowed, level=None):
    args = [str(probe.resolve()), "--windowed" if windowed else "--headless",
            "--assets", str(assets.resolve()), "--script-walk", "--steps", str(steps)]
    if level is not None:
        args.extend(["--eng1-level", str(level)])
    run = subprocess.run(args, capture_output=True, timeout=steps if windowed else 30, check=False)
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
    elif status == 0:
        if len(frames) != 1 or len(frame_states) != 1 or not returns:
            raise ValueError("probe exited without a completed ENG1 dispatch and publication")
        frame_state = frame_states[0]
        if (frame_state["state"]["engine.module"] != "eng1" or
                state_hash(sorted(frame_state["state"]), frame_state["state"]) != frame_state["state_sha256"]):
            raise ValueError("ENG1 frame state disagrees with n4's state hash encoder")
    else:
        final = error[-1] if error else ""
        slot = re.fullmatch(r"TITLE host: unimplemented host slot (\d+) \(\+0x[0-9a-f]+\)", final)
        if slot and calls and calls[-1]["slot"] == int(slot[1]):
            boundary = {"kind": "host_slot", **calls[-1], "message": final}
        else:
            boundary = {"kind": "runtime_stop", "message": final,
                        "last_host_call": calls[-1] if calls else None}
    return {"title_handoff_state_sha256": handoff["state_sha256"],
            "trap_inventory": armed[0], "engine_host_calls": calls,
            "archive_reads": reads,
            "completed_dispatches": returns, "missing_reaches": missing,
            "process_exit_status": f"0x{status:08x}", "blocked_boundary": boundary,
            "frame": frames[0] if frames else None, "frame_state": frame_states[0] if frame_states else None,
            "level_fixture": level_record}


def capture_pair(probe, assets, steps, windowed, output, level=None):
    output = output.resolve()
    if not output.is_relative_to(OUTPUT_ROOT):
        raise ValueError(f"output must be under {OUTPUT_ROOT}")
    runs = [capture(probe, assets, steps, windowed, level) for _ in range(2)]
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
    args = parser.parse_args()
    result = capture_pair(args.probe, args.assets, args.steps, args.windowed, args.output, args.eng1_level)
    stop = result["missing_reaches"] or result["blocked_boundary"] or result["first_frame"]
    print(result["process_exit_status"], stop)


if __name__ == "__main__":
    main()
