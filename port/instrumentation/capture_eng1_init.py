"""Run the diagnostic twice and record the demonstrated ENG1 prefix."""

import concurrent.futures
import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import struct
import tempfile
import wave
import zlib

from capture_title import HEIGHT, OUTPUT_ROOT, WIDTH, export_indexed_frame
from replay import state_hash

GAME_SMOKE_TAPES = Path(__file__).with_name("game_smoke_tapes")
GAME_SMOKE_IDLE_BASELINE = Path(__file__).with_name("game_smoke_baseline.json")
GAME_SMOKE_UNPROVEN_BASELINE = Path(__file__).with_name("game_smoke_unproven_baseline.json")
READ_POLICIES = ("playable", "strict")
RAN_WITH_UNPROVEN = "ran with unproven reads"


def read_policy_records(records):
    """ENG1 diagnostic read policy (owner ruling 2026-12-06).

    Each distinct access is printed once per loaded ENG1 image and its counts
    are printed as deltas at engine boundaries. The host prints one
    eng1_training_tick state per completed dispatch on the same stream, so an
    access first seen after N tick records was first observed in tick N + 1.
    """
    modes, accesses, ticks = [], {}, 0
    for record in records:
        if record.get("boundary") == "eng1_training_tick":
            ticks += 1
        elif "eng1_read_policy" in record:
            mode = record["eng1_read_policy"]["mode"]
            if mode not in modes:
                modes.append(mode)
        elif "eng1_read_record" in record:
            r = record["eng1_read_record"]
            key = (r["class"], r["caller_rva"], r["object_rva"], r["index"], r["effective_rva"], r["width"])
            if key not in accesses:
                accesses[key] = {"class": r["class"], "caller_rva": r["caller_rva"], "object_rva": r["object_rva"],
                                 "index": r["index"], "stride": r["stride"], "width": r["width"],
                                 "effective_rva": r["effective_rva"], "note": r["note"],
                                 "first_tick": ticks + 1, "count": None}
        elif "eng1_read_counts" in record:
            for kind, caller, owner, index, effective, width, delta in record["eng1_read_counts"]["records"]:
                access = accesses.get((kind, caller, owner, index, effective, width))
                if access is None:
                    raise ValueError("ENG1 read count without its first-occurrence record")
                access["count"] = (access["count"] or 0) + delta
    ordered = sorted(accesses.values(), key=lambda a: (a["first_tick"], a["caller_rva"], a["effective_rva"]))
    unproven = [a for a in ordered if a["class"] == "unproven"]
    return {"read_policy": modes[0] if len(modes) == 1 else (modes or None),
            "unproven_reads": unproven,
            "reviewed_reads": [a for a in ordered if a["class"] == "reviewed"],
            "read_status": RAN_WITH_UNPROVEN if unproven else "no unproven reads observed"}


def row_tapes(row):
    """(tape, run summary) pairs of a route row: the idle regression and the tape."""
    if row["input_tape"] == "idle" or not row.get("idle_regression"):
        return [(row["input_tape"], row)]
    return [("idle", row["idle_regression"]), (row["input_tape"], row)]


def read_key(access):
    return [access["caller_rva"], access["object_rva"], access["index"], access["effective_rva"], access["width"]]


def unproven_read_report(rows, baseline_path):
    """Group unproven reads by shared root cause (original caller, object)."""
    baseline = None
    if baseline_path and Path(baseline_path).is_file():
        baseline = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
        if baseline.get("schema") != "hercules-source-game-smoke-unproven-baseline-v1":
            raise ValueError("unsupported unproven-read baseline schema")
    causes, new = {}, []
    for row in rows:
        for tape, data in row_tapes(row):
            known = None if baseline is None else baseline.get("routes", {}).get(row["route"], {}).get(tape, [])
            for access in data.get("unproven_reads", []):
                cause = causes.setdefault((access["caller_rva"], access["object_rva"]), {
                    "caller_rva": access["caller_rva"], "object_rva": access["object_rva"],
                    "note": access["note"], "routes": {}, "accesses": set()})
                route = cause["routes"].setdefault(f"{row['route']}/{tape}", {"first_tick": access["first_tick"],
                                                                                "occurrences": 0, "indices": set()})
                route["first_tick"] = min(route["first_tick"], access["first_tick"])
                route["occurrences"] += access["count"] or 0
                route["indices"].add(access["index"])
                cause["accesses"].add(tuple(read_key(access)))
                if known is None or read_key(access) not in known:
                    new.append({"route": row["route"], "tape": tape, **access})
                    access["new_since_baseline"] = True
                else:
                    access["new_since_baseline"] = False
    root_causes = []
    for cause in sorted(causes.values(), key=lambda c: (c["caller_rva"], c["object_rva"])):
        routes = {name: {"first_tick": r["first_tick"], "occurrences": r["occurrences"], "indices": sorted(r["indices"])}
                  for name, r in sorted(cause["routes"].items())}
        root_causes.append({"caller_rva": cause["caller_rva"], "object_rva": cause["object_rva"],
                            "note": cause["note"], "distinct_accesses": len(cause["accesses"]),
                            "occurrences": sum(r["occurrences"] for r in routes.values()), "routes": routes})
    return {"baseline": str(baseline_path) if baseline is not None else None,
            "routes_ran_with_unproven_reads": [f"{row['route']}/{tape}" for row in rows for tape, data in row_tapes(row)
                                               if data.get("read_status") == RAN_WITH_UNPROVEN],
            "root_causes": root_causes, "new_since_baseline": new}


def write_unproven_baseline(rows, path, source):
    routes = {}
    for row in rows:
        tapes = {tape: sorted(read_key(a) for a in data.get("unproven_reads", [])) for tape, data in row_tapes(row)}
        if any(tapes.values()):
            routes[row["route"]] = tapes
    Path(path).write_text(json.dumps({"schema": "hercules-source-game-smoke-unproven-baseline-v1",
                                      "source": source, "routes": routes}, indent=2) + "\n", encoding="utf-8")


def eng3_epoch_records(records, states):
    """Keep publication ordinal, pre-tail counter and post-dispatch state distinct."""
    dispatches = [r["eng3_dispatch_epoch"] for r in records if "eng3_dispatch_epoch" in r]
    publications = [r["eng3_publication"] for r in records if "eng3_publication" in r]
    snapshots = [r for r in records if r.get("boundary") == "eng3_publication_state"]
    frames = [r for r in records if r.get("frame_boundary") == "eng3_publication"]
    if not dispatches and not publications and not snapshots and not frames:
        return None
    if len(dispatches) != len(states) or not len(publications) == len(snapshots) == len(frames):
        raise ValueError("incomplete ENG3 epoch/publication tape")
    epoch, previous = 0, None
    for ordinal, (item, snapshot, frame) in enumerate(zip(publications, snapshots, frames, strict=True), 1):
        raw = item["counter_pre_tail"]
        if previous is not None:
            if raw < previous:
                epoch += 1
                if raw != 0:
                    raise ValueError("ENG3 epoch did not restart at counter zero")
            elif raw != previous + 1:
                raise ValueError("unexpected ENG3 publication counter sequence")
        elif raw != 0:
            raise ValueError("first ENG3 publication counter is not zero")
        state = snapshot["state"]
        if (item["ordinal"] != ordinal or item["epoch"] != epoch or item["completed_counter"] != raw + 1 or
                frame["publication"] != ordinal or frame["ordinal"] != item["cpu_ordinal"] or
                state["engine.module"] != "eng3" or state["engine.tick"] != raw or
                state_hash(sorted(state), state) != snapshot["state_sha256"]):
            raise ValueError("ENG3 publication metadata/state/frame disagree")
        previous = raw
    end = 0
    for number, (item, snapshot) in enumerate(zip(dispatches, states, strict=True), 1):
        first, last = item["publication_first"], item["publication_last"]
        if (item["dispatch"] != number or first != end + 1 or not first <= last <= len(publications) or
                item["publication_count"] != last - first + 1 or
                snapshot["state"]["engine.tick"] != item["counter_after"] or
                publications[last - 1]["completed_counter"] != item["counter_after"] or
                publications[first - 1]["epoch"] != item["epoch_before"] or
                publications[last - 1]["epoch"] != item["epoch_after"] or
                any(p["dispatch"] != number for p in publications[first - 1:last])):
            raise ValueError("ENG3 dispatch/publication map disagrees")
        expected = (1, 0) if item["kind"] == "advance" else (2, 1) if item["kind"] == "life_loss_restart" else None
        if expected != (item["publication_count"], item["epoch_after"] - item["epoch_before"]):
            raise ValueError("unexpected ENG3 epoch boundary shape")
        end = last
    if end != len(publications):
        raise ValueError("orphaned ENG3 publication")
    return dispatches, publications, snapshots, frames


def capture(probe, assets, steps, windowed, level=None, training_ticks=None, *,
            seed=None, password_level=None, advance_from_forest=False, pcm=False, eng3_idle=None, eng1_idle=None):
    args = [str(probe.resolve()), "--windowed" if windowed else "--headless",
            "--assets", str(assets.resolve()), "--script-walk", "--steps", str(steps)]
    if level is not None:
        args.extend(["--eng1-level", str(level)])
    if training_ticks is not None:
        args.extend(["--eng1-training-ticks", str(training_ticks)])
    if seed is not None:
        args.extend(["--eng1-sweep-seed", f"0x{seed:08x}"])
    if password_level is not None:
        args.extend(["--eng1-password-level", str(password_level)])
    if advance_from_forest:
        args.append("--eng1-title-advance-from-forest")
    if pcm:
        args.append("--eng1-pcm")
    if eng1_idle is not None:
        args.extend(["--eng1-password-idle", str(eng1_idle)])
    if eng3_idle is not None:
        args.extend(["--eng3-password-idle", str(eng3_idle)])
    timeout = steps if windowed else 120 if training_ticks is not None else 30
    run = subprocess.run(args, capture_output=True, timeout=timeout, check=False)
    records = [json.loads(line) for line in run.stdout.splitlines()]
    engine_start = next((index + 1 for index, record in enumerate(records) if "eng1_traps_armed" in record), len(records))
    handoff = next((record for record in records if record.get("boundary") in
                    {"eng1_handoff", "eng3_handoff"}), None)
    armed = [record["eng1_traps_armed"] for record in records if "eng1_traps_armed" in record]
    missing = [record["eng1_missing"] for record in records if "eng1_missing" in record]
    calls = [record["eng1_host_call"] for record in records if "eng1_host_call" in record]
    summary = next((record["eng1_host_call_summary"] for record in records if "eng1_host_call_summary" in record), None)
    terminal_call = next((record["eng1_terminal_host_call"] for record in records
                          if "eng1_terminal_host_call" in record), calls[-1] if calls else None)
    returns = [record["eng1_dispatch_return"] for record in records if "eng1_dispatch_return" in record]
    frames = [record for record in records if record.get("frame_boundary") == "eng1_complete_frame"]
    frame_states = [record for record in records if record.get("boundary") == "eng1_frame_state"]
    level_record = next((record["eng1_probe_level"] for record in records if "eng1_probe_level" in record), None)
    selection = next((record["title_level_selection"] for record in records if "title_level_selection" in record), None)
    progression = next((record["title_progression_fixture"] for record in records
                        if "title_progression_fixture" in record), None)
    guard = next((record["eng1_source_guard"] for record in records if "eng1_source_guard" in record), None)
    exception = next((record["eng1_process_exception"] for record in records if "eng1_process_exception" in record), None)
    reads = []
    for record in records[engine_start:]:
        event = record.get("event", {})
        if event.get("site") == "resource.sync_read":
            path = bytes.fromhex(event["args"][0][1].removeprefix("archive.")).decode("ascii")
            reads.append({"path": path, "requested_bytes": event["args"][1][1], "result": event["results"][0][1]})
    status = run.returncode & 0xFFFFFFFF
    error = run.stderr.decode("utf-8", errors="replace").splitlines()
    if (len(armed) != 1 or handoff is None) and (seed is None or status == 0):
        raise ValueError(f"probe did not enter the armed ENG1 path (0x{status:08x}): {error[-5:]}")
    if handoff and state_hash(sorted(handoff["state"]), handoff["state"]) != handoff["state_sha256"]:
        raise ValueError("TITLE handoff state is inconsistent with the n4 encoder")
    if level is not None and (seed is None or armed) and (level_record is None or level_record["forced"] != level):
        raise ValueError("ENG1 probe did not publish the requested level fixture")
    expected_level = 5 if advance_from_forest else eng1_idle or eng3_idle or password_level or 1
    if (seed is not None or eng3_idle is not None or eng1_idle is not None) and armed and not level_record and (
            selection is None or selection["level"] != expected_level):
        raise ValueError("TITLE reached an unexpected level")
    if advance_from_forest and armed and progression != {"phase": 0x29, "previous_level": 3}:
        raise ValueError("TITLE Forest progression fixture was not staged at phase 0x29")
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
        member = re.fullmatch(r"TITLE host: archive: Archive member missing: (.+)", final)
        if guard:
            boundary = {"kind": "source_guard", "name": guard["original_rva"], **guard, "message": final}
        elif exception:
            boundary = {"kind": "process_exception", **exception, "message": final}
        elif slot and terminal_call and terminal_call["slot"] == int(slot[1]):
            boundary = {"kind": "host_slot", **terminal_call, "message": final}
        elif slot:
            boundary = {"kind": "host_slot", "slot": int(slot[1]), "message": final}
        elif seed is not None and member:
            boundary = {"kind": "archive_member", "name": member[1],
                        "caller": terminal_call["caller"] if terminal_call else None, "message": final}
        elif selection and selection["module"] == "eng3":
            boundary = {"kind": "module", "name": "ENG3.DLL!PC_DLLEngineMain", "original_rva": "0x1f830",
                        "caller": {"name": "host_engine_resolve"}, "message": final}
        else:
            boundary = {"kind": "runtime_stop", "message": final,
                        "last_host_call": terminal_call}
    result = {"title_handoff_state_sha256": handoff["state_sha256"] if handoff else None,
              "trap_inventory": armed[0] if armed else {}, "engine_host_calls": calls,
              "archive_reads": reads,
              "completed_dispatches": returns, "missing_reaches": missing,
              "process_exit_status": f"0x{status:08x}", "blocked_boundary": boundary,
              "frame": frames[0] if frames else None, "frame_state": frame_states[0] if frame_states else None,
              "level_fixture": level_record}
    if eng1_idle is not None:
        settings = next((r["eng1_password_idle"] for r in records if "eng1_password_idle" in r), None)
        if settings is None or settings["level"] != eng1_idle or selection["module"] != "eng1":
            raise ValueError("missing real TITLE ENG1 password selection")
        result.update(title_selection=selection, password_idle=settings,
                      counter_semantics="training_ticks counts completed host dispatches; engine.tick is the observed counter and can reset.")
    if eng3_idle is not None:
        settings = next((r["eng3_password_idle"] for r in records if "eng3_password_idle" in r), None)
        if settings is None or settings["level"] != eng3_idle or selection["module"] != "eng3":
            raise ValueError("missing real TITLE ENG3 password selection")
        if eng3_idle == 2 and (settings["difficulty"], settings["initial_lives"], settings["lives"]) != (0, 3, 3):
            raise ValueError("Gauntlet idle reference requires easy difficulty and default three lives")
        result.update(title_selection=selection, password_idle=settings)
    if training_ticks is not None:
        states = [record for record in records if record.get("boundary") == "eng1_training_tick"]
        epoch_tape = eng3_epoch_records(records, states) if eng3_idle is not None else None
        module = selection["module"] if selection else "eng1"
        for tick, record in enumerate(states, 1):
            state = record["state"]
            if (state["engine.module"] != module or (seed is None and eng1_idle is None and epoch_tape is None and state["engine.tick"] != tick) or
                    state_hash(sorted(state), state) != record["state_sha256"]):
                raise ValueError(f"invalid ENG1 Training state at tick {tick}")
            if (eng3_idle is not None or eng1_idle is not None) and (state["input.packet_buttons_active_low"] != 0xffff or
                                         state["input.packet_status"] != 0 or state["input.packet_type"] != 0x40):
                raise ValueError(f"non-neutral or unavailable password-idle input at tick {tick}")
        if status == 0 and len(states) != training_ticks:
            raise ValueError("ENG1 exited without the complete Training tick sequence")
        # Retain exact call order for the init diagnostic and a compact count
        # plus digest for the much longer gameplay tape. Stops retain their caller.
        del result["engine_host_calls"]
        encoded_calls = json.dumps(calls, sort_keys=True, separators=(",", ":")).encode("ascii")
        if summary:
            result["engine_host_call_counts"] = dict(summary["counts"])
            result["engine_host_call_sequence_fnv1a64"] = summary["ordered_slot_fnv1a64"]
            result["engine_host_call_sample_sha256"] = hashlib.sha256(encoded_calls).hexdigest()
        else:
            result["engine_host_call_counts"] = dict(sorted(Counter(call["slot"] for call in calls).items()))
            result["engine_host_call_sha256"] = hashlib.sha256(encoded_calls).hexdigest()
        result["training_states"] = states
        if epoch_tape is not None:
            dispatches, publications, snapshots, publication_frames = epoch_tape
            result.update(eng3_dispatch_epochs=dispatches, eng3_publication_map=publications,
                          eng3_publication_states=snapshots, eng3_publication_frames=publication_frames,
                          completed_engine_ticks=len(publications), epoch_count=publications[-1]["epoch"] + 1 if publications else 0,
                          counter_semantics="training_ticks/tick_hashes count completed host dispatches; engine.tick is the observed post-dispatch counter and can reset. eng3_tick_map counts every publication, records its actual pre-tail counter and epoch, including both frames of one restart dispatch. Publication state is captured at submission, not synthesized post-tick state.")
        result["training_frames"] = [record for record in records
                                     if record.get("frame_boundary", "").startswith("eng1_tick_")]
        result["training_windows"] = [record for record in records
                                      if record.get("window_boundary", "").startswith("eng1_tick_")]
        result["training_key_events"] = [record["event"]["args"] for record in records[engine_start:]
                                         if record.get("event", {}).get("site") == "input.script_key"]
        checkpoints = [] if seed is not None or eng1_idle is not None else sorted(
            {30, 60, 120, 300, training_ticks} & set(range(1, len(states) + 1)))
        if eng1_idle is not None and result["training_key_events"]:
            raise ValueError("gameplay key events in the ENG1 idle reference")
        if eng3_idle is not None:
            checkpoints = list(range(1, len(states) + 1))
            if result["training_key_events"]:
                raise ValueError("gameplay key events in the ENG3 idle reference")
        suppressed = [record["eng1_checkpoint_suppressed"] for record in records
                      if "eng1_checkpoint_suppressed" in record]
        if suppressed and (not windowed or len(suppressed) != len(set(suppressed)) or
                           not set(suppressed).issubset(checkpoints)):
            raise ValueError("unexpected flagged ENG1 checkpoint")
        if windowed:
            result["suppressed_checkpoints"] = suppressed
        labels = [f"eng1_tick_{tick}" for tick in checkpoints if tick not in suppressed]
        if ([record["frame_boundary"] for record in result["training_frames"]] != labels or
                [record["window_boundary"] for record in result["training_windows"]] != (labels if windowed else [])):
            raise ValueError("ENG1 Training capture checkpoints disagree with the completed tick prefix")
        if seed is not None or eng1_idle is not None:
            sampled = 0
            for record in states:
                pad = record["state"].get("input.packet_buttons_active_low", 0xffff)
                sampled |= 0xffff ^ pad
            if seed is not None and status == 0 and training_ticks >= 3000 and sampled & 0xf8f0 != 0xf8f0:
                raise ValueError(f"seeded input did not reach all nine controls: sampled 0x{sampled:04x}")
            if seed is not None:
                result["seed"] = f"0x{seed:08x}"
            result.update(title_selection=selection,
                          title_progression_fixture=progression,
                          sampled_button_mask=f"0x{sampled:04x}",
                          slot_observation="first call per slot with a terminal caller")
            result["last_good_frame"] = next((record for record in records
                                             if record.get("frame_boundary") == "eng1_last_good"), None)
            for record in missing:
                record["tick"] = len(states) + 1
            if boundary:
                boundary["tick"] = len(states) + 1 if armed else None
    if pcm:
        blocks = [bytes.fromhex(record["eng1_pcm_s16le"]) for record in records if "eng1_pcm_s16le" in record]
        if status == 0 and len(blocks) != training_ticks:
            raise ValueError("PCM block count disagrees with the completed tick sequence")
        if any(len(block) != 1584 * 4 for block in blocks):
            raise ValueError("PCM block has an invalid 33 ms sample-frame extent")
        result["pcm"] = b"".join(blocks)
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


def capture_pair(probe, assets, steps, windowed, output, level=None, training_ticks=None, *,
                 seed=None, password_level=None, advance_from_forest=False, pcm=False, eng3_idle=None, eng1_idle=None):
    output = output.resolve()
    if not output.is_relative_to(OUTPUT_ROOT):
        raise ValueError(f"output must be under {OUTPUT_ROOT}")
    runs = [capture(probe, assets, steps, windowed, level, training_ticks,
                    seed=seed, password_level=password_level, advance_from_forest=advance_from_forest,
                    pcm=pcm, eng3_idle=eng3_idle, eng1_idle=eng1_idle) for _ in range(2)]
    identical = runs[0] == runs[1]
    if not identical and not windowed:
        raise ValueError("ordered ENG1 prefix differs between runs")
    result = {"mode": "windowed" if windowed else "headless", "identical_runs": 2 if identical else 1, **runs[0]}
    if eng3_idle is not None or eng1_idle is not None:
        result["run_sha256"] = dict(zip(("A", "B"), (
            hashlib.sha256(json.dumps(run, sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()
            for run in runs), strict=True))
        result["run_hash_scope"] = "Ordered capture records including every completed state and indexed frame with RGB palette; canonical sorted-key JSON before export."
    if not identical:
        # A real-time repeat can catch up on different steps. Verify and
        # retain its own checkpoints and input tape as an independent receipt.
        repeat = output.parent / "repeat" / output.name
        write_capture({"mode": "windowed", "identical_runs": 1, **runs[1]}, repeat, training_ticks, seed, pcm)
        result["repeat_capture"] = repeat.relative_to(output.parent).as_posix()
    return write_capture(result, output, training_ticks, seed, pcm)


def write_capture(result, output, training_ticks, seed, pcm):
    output.parent.mkdir(exist_ok=True, parents=True)
    windowed = result["mode"] == "windowed"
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
        tape = [[tick, record["state_sha256"], record["state"].get("input.packet_buttons_active_low")]
                for tick, record in enumerate(states, 1)]
        tape_bytes = (json.dumps(tape, indent=2) + "\n").encode("ascii")
        hashes.write_bytes(tape_bytes)
        result["tick_hashes"] = {"file": hashes.name, "sha256": hashlib.sha256(tape_bytes).hexdigest(),
                                 "columns": ["tick", "state_sha256", "input.packet_buttons_active_low"]}
        if "eng3_publication_map" in result:
            publications = result.pop("eng3_publication_map")
            snapshots = result.pop("eng3_publication_states")
            publication_frames = result.pop("eng3_publication_frames")
            mapped = []
            for item, snapshot, record in zip(publications, snapshots, publication_frames, strict=True):
                stem = output.parent / f"eng3_publication_{item['ordinal']:04d}"
                digest = export_indexed_frame(record, stem)
                mapped.append({**item, "counter_phase": "pre_tail", "state_phase": "publication_submission",
                               "state_sha256": snapshot["state_sha256"], "state": snapshot["state"],
                               "indexed_and_palette_sha256": digest, "png": stem.with_suffix(".png").name,
                               "palette": stem.with_suffix(".rgb").name})
            tick_map = output.with_name("eng3_tick_map.json")
            encoded = (json.dumps(mapped, indent=2) + "\n").encode("utf-8")
            tick_map.write_bytes(encoded)
            result["eng3_tick_map"] = {"file": tick_map.name, "sha256": hashlib.sha256(encoded).hexdigest(),
                                       "publications": len(mapped), "counter_phase": "pre_tail",
                                       "epoch_rule": "increment on counter decrease; ordinal counts both restart publications"}
            result["tick_hashes"]["scope"] = "completed host dispatch ordinal and actual post-dispatch state; engine.tick is not a monotone global tick"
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
        if seed is not None:
            last = result.pop("last_good_frame")
            if last:
                tick = last["tick"]
                if not 1 <= tick <= len(states):
                    raise ValueError("last-good frame has no completed state")
                stem = output.parent / "eng1_last_good"
                digest = export_indexed_frame(last, stem)
                result["last_good_frame"] = {
                    "tick": tick, "ordinal": last["ordinal"],
                    "png": stem.with_suffix(".png").name, "palette": stem.with_suffix(".rgb").name,
                    "indexed_and_palette_sha256": digest, **states[tick - 1],
                }
    if pcm:
        samples = result.pop("pcm")
        wav = output.with_name("training.wav")
        with wave.open(str(wav), "wb") as stream:
            stream.setparams((2, 2, 48000, 0, "NONE", "not compressed"))
            stream.writeframes(samples)
        result["audio_capture"] = {"file": wav.name, "sample_rate_hz": 48000, "channels": 2,
                                   "sample_frames": len(samples) // 4,
                                   "pcm_sha256": hashlib.sha256(samples).hexdigest(),
                                   "wav_sha256": hashlib.sha256(wav.read_bytes()).hexdigest()}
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
    parser.add_argument("--eng1-password-idle", type=int, choices=(3, 5, 6, 7, 9, 11))
    parser.add_argument("--eng3-password-idle", type=int, choices=(2, 8, 10))
    parser.add_argument("--game-smoke", action="store_true", help="Run all real TITLE routes twice through source DLL switching")
    parser.add_argument("--smoke-ticks", type=int, default=3000)
    parser.add_argument("--input-tape", choices=("walk-right", "walk-left", "jumps", "attacks", "mixed"),
                        help="Run this gameplay tape twice on password routes; also run idle regression once")
    parser.add_argument("--sheets-dir", type=Path, help="Contact sheet directory (default: output sibling named sheets)")
    parser.add_argument("--idle-baseline", type=Path, default=GAME_SMOKE_IDLE_BASELINE,
                        help="Expected route tick tape hashes for scripted idle regression")
    parser.add_argument("--read-policy", choices=READ_POLICIES, default="playable",
                        help="ENG1 out-of-object read policy for --game-smoke (default playable diagnostic; "
                             "strict keeps every per-value guard)")
    parser.add_argument("--unproven-baseline", type=Path, default=GAME_SMOKE_UNPROVEN_BASELINE,
                        help="Known unproven reads per route; new ones are flagged in the summary")
    parser.add_argument("--write-unproven-baseline", type=Path,
                        help="Write the observed unproven reads as a new baseline file")
    parser.add_argument("--reference-eng1", type=Path)
    parser.add_argument("--reference-eng3", type=Path)
    args = parser.parse_args()
    if args.game_smoke:
        if args.input_tape and args.windowed:
            parser.error("--input-tape requires headless --game-smoke")
        result = game_smoke(args.probe, args.assets, args.output, args.smoke_ticks,
                            args.windowed, args.reference_eng1, args.reference_eng3,
                            input_tape=args.input_tape, sheets_dir=args.sheets_dir,
                            idle_baseline=args.idle_baseline, read_policy=args.read_policy,
                            unproven_baseline=args.unproven_baseline,
                            write_unproven_baseline_path=args.write_unproven_baseline)
        print(json.dumps({"routes": len(result["routes"]),
                          "deterministic": sum(r.get("deterministic") is True for r in result["routes"]),
                          "read_policy": result["read_policy"],
                          "routes_ran_with_unproven_reads": result["unproven_reads"]["routes_ran_with_unproven_reads"],
                          "new_unproven_reads": len(result["unproven_reads"]["new_since_baseline"]),
                          "checkpoint_passed": result.get("checkpoint", {}).get("passed")}))
        if result.get("checkpoint") and not result["checkpoint"]["passed"]:
            raise SystemExit(2)
        return
    if (args.input_tape or args.sheets_dir or args.idle_baseline != GAME_SMOKE_IDLE_BASELINE or
            args.read_policy != "playable" or args.unproven_baseline != GAME_SMOKE_UNPROVEN_BASELINE or
            args.write_unproven_baseline):
        parser.error("--input-tape, --sheets-dir, --idle-baseline and read-policy options require --game-smoke")
    steps = max(args.steps, args.eng1_training_ticks + 400) if args.eng1_training_ticks is not None else args.steps
    result = capture_pair(args.probe, args.assets, steps, args.windowed, args.output,
                          args.eng1_level, args.eng1_training_ticks, eng3_idle=args.eng3_password_idle, eng1_idle=args.eng1_password_idle)
    stop = result["missing_reaches"] or result["blocked_boundary"] or result.get("first_frame", {
        "training_ticks": result.get("training_ticks"), "tick_hashes": result.get("tick_hashes")})
    print(result["process_exit_status"], stop)


def smoke_run(probe, assets, ticks, level, windowed, profile, *, password=False, input_tape=None,
              read_policy=None):
    """Use the same script keys, state encoder and diagnostic records as capture()."""
    profile.parent.mkdir(parents=True, exist_ok=True)
    command = [str(probe.resolve()), "--windowed" if windowed else "--headless", "--assets", str(assets.resolve()),
               "--profile", str(profile.resolve()), "--script-walk", "--steps", "10000",
               "--eng1-training-ticks", str(ticks)]
    if level == 1 and not password:
        command.append("--eng1-training-idle")
    elif password and 100 <= level <= 103:
        command.extend(["--eng1-password-level", str(level)])
    else:
        command.extend(["--eng3-password-idle" if level in (2, 8, 10) else "--eng1-password-idle", str(level)])
    if input_tape:
        tape_path = GAME_SMOKE_TAPES / f"{input_tape}.tape"
        if not tape_path.is_file():
            raise ValueError(f"missing game smoke tape: {tape_path}")
        command.extend(["--game-input-tape", str(tape_path.resolve())])
    environment = dict(os.environ)
    environment.pop("HERCULES_ENG1_READ_POLICY", None)
    if read_policy:
        environment["HERCULES_ENG1_READ_POLICY"] = read_policy
    with tempfile.TemporaryDirectory(prefix=profile.name + "-", dir=profile.parent) as isolated_profile:
        command[command.index("--profile") + 1] = isolated_profile
        run = subprocess.run(command, capture_output=True, env=environment,
                             timeout=max(180, ticks // 10) if not windowed else ticks * 2 + 180)
    records = [json.loads(line) for line in run.stdout.splitlines()]
    states = [r for r in records if r.get("boundary") == "eng1_training_tick"]
    for r in states:
        if state_hash(sorted(r["state"]), r["state"]) != r["state_sha256"]:
            raise ValueError("smoke state hash disagrees with existing encoder")
    loads = [r for r in records if "smoke_loaded" in r]
    if not loads or any(not r.get("source_marker_verified") or not r.get("host_directory_verified") for r in loads):
        raise ValueError("missing smoke source-module provenance")
    selections = [r["title_level_selection"] for r in records if "title_level_selection" in r]
    if selections and any(s["level"] != level for s in selections):
        raise ValueError("TITLE did not select the requested route")
    stops = [(key, r[key]) for r in records for key in
             ("eng1_source_guard", "eng1_missing", "eng1_process_exception") if key in r]
    errors = run.stderr.decode("utf-8", errors="replace").splitlines()
    status = run.returncode & 0xffffffff
    stop = {"kind": stops[0][0], **stops[0][1]} if stops else (
        {"kind": "runtime_stop", "message": errors[-1] if errors else "no diagnostic exception record"} if status else None)
    endpoint = next((r["smoke_title_endpoint"] for r in records if "smoke_title_endpoint" in r), None)
    if endpoint:
        stop = {"kind": "title_endpoint", **endpoint}
    frames = []
    frame_pixels = []
    for record in records:
        if "frame_boundary" not in record or "indexed" not in record:
            continue
        boundary = record["frame_boundary"]
        tick = record.get("tick")
        match = re.fullmatch(r"eng1_tick_(\d+)", boundary)
        if match:
            tick = int(match.group(1))
        indexed = bytes.fromhex(record["indexed"])
        palette = bytes.fromhex(record["palette_rgb"])
        digest = hashlib.sha256(indexed + palette).hexdigest()
        frame = {"boundary": boundary, "ordinal": record["ordinal"], "sha256": digest}
        if tick is not None:
            frame["tick"] = tick
        frames.append(frame)
        frame_pixels.append({"boundary": boundary, "ordinal": record["ordinal"], "tick": tick,
                             "indexed": indexed, "palette_rgb": palette})
    tape = [[i, r["state_sha256"], r["state"].get("input.packet_buttons_active_low")]
            for i, r in enumerate(states, 1)]
    summary = {"level": level, "route": "training" if level == 1 and not password else f"password{level}",
               "ticks_requested": ticks, "ticks_reached": len(tape),
               "exit_status": f"0x{status:08x}", "first_stop": stop,
               "title_selections": selections, "module_sequence": [r["smoke_loaded"] for r in loads],
               "engine_returns": [r["smoke_engine_return"] for r in records if "smoke_engine_return" in r],
               "title_reentries": [r["smoke_title_reentry"] for r in records if "smoke_title_reentry" in r],
               "frames": frames, "all_modules_verified": True,
               "texture_uploads": [line for line in errors if "map FNV-1a" in line],
               **read_policy_records(records)}
    return summary, tape, frame_pixels


def game_smoke(probe, assets, output, ticks=3000, windowed=False, reference_eng1=None, reference_eng3=None,
               *, input_tape=None, sheets_dir=None, idle_baseline=GAME_SMOKE_IDLE_BASELINE,
               read_policy="playable", unproven_baseline=GAME_SMOKE_UNPROVEN_BASELINE,
               write_unproven_baseline_path=None, jobs=6):
    if read_policy not in READ_POLICIES:
        raise ValueError("unsupported ENG1 read policy")
    if not 1 <= ticks <= 9600:
        raise ValueError("smoke ticks must be 1 through 9600")
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    sheets_dir = (sheets_dir or output.parent / "sheets").resolve()
    sheets_dir.mkdir(parents=True, exist_ok=True)
    baseline = None
    input_tape_digest = None
    if input_tape:
        tape_path = GAME_SMOKE_TAPES / f"{input_tape}.tape"
        if not tape_path.is_file():
            raise ValueError(f"missing game smoke tape: {tape_path}")
        input_tape_digest = hashlib.sha256(tape_path.read_bytes()).hexdigest()
        baseline_path = Path(idle_baseline).resolve()
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        if baseline.get("schema") != "hercules-source-game-smoke-idle-baseline-v1":
            raise ValueError("unsupported game smoke idle baseline schema")
    rows = []
    checkpoint_failures = []
    order = [(1, False)] + [(n, True) for n in (1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 100, 101, 102, 103)]

    def folder(level, password):
        return output.parent / ("password1" if level == 1 and password else "training" if level == 1 else f"level{level}")

    # Every run is a process of its own with its own profile. Headless runs go side by side; they start in the order in
    # which the loop below reads them, so only a few results wait in memory. Windowed runs stay one at a time.
    pool = concurrent.futures.ThreadPoolExecutor(1 if windowed else jobs)
    planned = {}
    for level, password in order:
        names = ["profile_idle"] + ([f"profile_{input_tape}_1", f"profile_{input_tape}_2"] if input_tape else ["profile2"])
        for name in names:
            planned[level, password, name] = pool.submit(
                smoke_run, probe, assets, ticks, level, windowed, folder(level, password) / name, password=password,
                input_tape=input_tape if name.startswith(f"profile_{input_tape}_") else None, read_policy=read_policy)

    try:
        return _game_smoke_routes(order, folder, planned, rows, checkpoint_failures, baseline, input_tape_digest, output, ticks,
                                  reference_eng1, reference_eng3, input_tape, sheets_dir, idle_baseline, read_policy,
                                  unproven_baseline, write_unproven_baseline_path)
    finally:
        pool.shutdown(cancel_futures=True)


def _game_smoke_routes(order, folder, planned, rows, checkpoint_failures, baseline, input_tape_digest, output, ticks,
                       reference_eng1, reference_eng3, input_tape, sheets_dir, idle_baseline, read_policy,
                       unproven_baseline, write_unproven_baseline_path):
    for level, password in order:
        route = "training" if level == 1 and not password else f"password{level}"
        directory = folder(level, password)
        directory.mkdir(parents=True, exist_ok=True)
        idle_summary, idle_state_tape, idle_frames = planned.pop((level, password, "profile_idle")).result()
        idle_digest = hashlib.sha256(json.dumps(idle_state_tape, separators=(",", ":")).encode()).hexdigest()
        if input_tape:
            (directory / "run_idle.json").write_text(json.dumps(idle_summary, indent=2) + "\n", encoding="utf-8")
            (directory / "tick_hashes_idle.json").write_text(json.dumps(idle_state_tape, indent=2) + "\n", encoding="ascii")
            expected = baseline.get("routes", {}).get(route)
            idle_match = bool(expected and expected.get("ticks_reached") == len(idle_state_tape) and
                              expected.get("tick_tape_sha256") == idle_digest)
            idle_regression = {
                "input_tape": "idle", "ticks_requested": ticks, "ticks_reached": len(idle_state_tape),
                "exit_status": idle_summary["exit_status"], "first_stop": idle_summary["first_stop"],
                "tick_tape_sha256": idle_digest,
                "baseline_tick_tape_sha256": expected.get("tick_tape_sha256") if expected else None,
                "baseline_ticks_reached": expected.get("ticks_reached") if expected else None,
                "matches_current_main": idle_match,
                "read_policy": idle_summary["read_policy"],
                "unproven_reads": idle_summary["unproven_reads"],
                "reviewed_reads": idle_summary["reviewed_reads"],
                "read_status": idle_summary["read_status"],
            }
            if not idle_match:
                checkpoint_failures.append({"route": route, "kind": "idle_tape_mismatch",
                                            "actual": idle_digest,
                                            "expected": idle_regression["baseline_tick_tape_sha256"]})
            if password or route == "training":
                mixed_runs = []
                for repeat in (1, 2):
                    result = planned.pop((level, password, f"profile_{input_tape}_{repeat}")).result()
                    run_summary, state_tape, frames = result
                    (directory / f"run_{input_tape}{repeat}.json").write_text(
                        json.dumps(run_summary, indent=2) + "\n", encoding="utf-8")
                    (directory / f"tick_hashes_{input_tape}{repeat}.json").write_text(
                        json.dumps(state_tape, indent=2) + "\n", encoding="ascii")
                    mixed_runs.append((run_summary, state_tape, frames))
                state_deterministic = mixed_runs[0][1] == mixed_runs[1][1]
                frame_deterministic = mixed_runs[0][0]["frames"] == mixed_runs[1][0]["frames"]
                reads_deterministic = all(mixed_runs[0][0][key] == mixed_runs[1][0][key]
                                          for key in ("unproven_reads", "reviewed_reads"))
                deterministic = state_deterministic and frame_deterministic and reads_deterministic
                compared_ticks = min(len(idle_state_tape), len(mixed_runs[0][1]))
                changed_input_ticks = [index + 1 for index in range(compared_ticks)
                                       if idle_state_tape[index][2] != mixed_runs[0][1][index][2]]
                row = {**mixed_runs[0][0], "input_tape": input_tape,
                       "input_tape_sha256": input_tape_digest,
                       "deterministic": deterministic,
                       "state_deterministic": state_deterministic,
                       "frame_deterministic": frame_deterministic,
                       "reads_deterministic": reads_deterministic,
                       "texture_uploads_deterministic": mixed_runs[0][0]["texture_uploads"] == mixed_runs[1][0]["texture_uploads"],
                       "tick_tape_sha256": [hashlib.sha256(json.dumps(r[1], separators=(",", ":")).encode()).hexdigest()
                                             for r in mixed_runs],
                       "input_delivery": {"compared_idle_ticks": compared_ticks,
                                          "ticks_with_different_packet_buttons": len(changed_input_ticks),
                                          "first_different_tick": changed_input_ticks[0] if changed_input_ticks else None},
                       "idle_regression": idle_regression}
                sheet_frames = mixed_runs[0][2]
                if not deterministic:
                    checkpoint_failures.append({"route": route, "kind": "mixed_state_or_frame_nondeterminism",
                                                "state_deterministic": state_deterministic,
                                                "frame_deterministic": frame_deterministic,
                                                "reads_deterministic": reads_deterministic})
            else:
                row = {**idle_summary, "input_tape": "idle", "deterministic": None,
                       "state_deterministic": None, "frame_deterministic": None,
                       "tick_tape_sha256": [idle_digest], "idle_regression": idle_regression}
                sheet_frames = idle_frames
        else:
            runs = []
            for repeat in (1, 2):
                if repeat == 1:
                    result = idle_summary, idle_state_tape, idle_frames
                else:
                    result = planned.pop((level, password, f"profile{repeat}")).result()
                run_summary, state_tape, frames = result
                (directory / f"run{repeat}.json").write_text(json.dumps(run_summary, indent=2) + "\n", encoding="utf-8")
                (directory / f"tick_hashes{repeat}.json").write_text(json.dumps(state_tape, indent=2) + "\n", encoding="ascii")
                runs.append((run_summary, state_tape, frames))
            state_deterministic = runs[0][1] == runs[1][1]
            frame_deterministic = runs[0][0]["frames"] == runs[1][0]["frames"]
            row = {**runs[0][0], "input_tape": "idle",
                   "deterministic": state_deterministic and frame_deterministic,
                   "state_deterministic": state_deterministic,
                   "frame_deterministic": frame_deterministic,
                   "texture_uploads_deterministic": runs[0][0]["texture_uploads"] == runs[1][0]["texture_uploads"],
                   "tick_tape_sha256": [hashlib.sha256(json.dumps(r[1], separators=(",", ":")).encode()).hexdigest()
                                         for r in runs]}
            sheet_frames = runs[0][2]
        if not input_tape:
            reference = reference_eng3 if level in (2, 8, 10) else reference_eng1
            if reference and not (level == 1 and password):
                path = reference / ("training" if level == 1 else f"level{level}") / "tick_hashes.json"
                if path.exists():
                    original = json.loads(path.read_bytes())
                    compared = min(len(original), len(runs[0][1]))
                    mismatch = next((i + 1 for i in range(compared) if original[i] != runs[0][1][i]), None)
                    row["reference"] = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                        "ticks": len(original), "compared_ticks": compared, "first_mismatch": mismatch,
                                        "equal_prefix": mismatch is None if compared else None}
        sheet_path = sheets_dir / f"{route}.png"
        sheet_count = write_game_smoke_contact_sheet(sheet_frames, sheet_path)
        try:
            row["contact_sheet"] = str(sheet_path.relative_to(output.parent))
        except ValueError:
            row["contact_sheet"] = str(sheet_path)
        row["contact_sheet_frames"] = sheet_count
        rows.append(row)
        reads = unproven_read_report(rows, unproven_baseline)
        result = {"schema": "hercules-source-game-smoke-v1", "production": False,
                  "ticks_per_route": ticks, "runs_per_route": 2,
                  "input_tape": input_tape or "idle", "input_tape_sha256": input_tape_digest,
                  "read_policy": read_policy,
                  "routes": rows, "unproven_reads": reads}
        if input_tape:
            # Unproven reads never pass silently as verified routes; new ones
            # are flagged against the previous baseline but are not failures.
            result.update(idle_regression_runs_per_route=1,
                          idle_baseline=str(Path(idle_baseline)),
                          checkpoint={"passed": not checkpoint_failures, "failures": list(checkpoint_failures),
                                      "routes_ran_with_unproven_reads": reads["routes_ran_with_unproven_reads"],
                                      "new_unproven_reads": len(reads["new_since_baseline"])})
        output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        unproven = sum(len(data.get("unproven_reads", [])) for _, data in row_tapes(row))
        print(f"{route}: {row['ticks_reached']} ticks, deterministic={row['deterministic']}, stop={row['first_stop']}"
              + (f", {RAN_WITH_UNPROVEN} ({unproven} distinct)" if unproven else ""), flush=True)
    if write_unproven_baseline_path:
        write_unproven_baseline(rows, write_unproven_baseline_path,
                                f"{read_policy} game smoke, {ticks} ticks, input tape {input_tape or 'idle'}")
    return json.loads(output.read_bytes())


def png_chunk(tag, body):
    return (struct.pack(">I", len(body)) + tag + body
            + struct.pack(">I", zlib.crc32(tag + body)))


_CONTACT_FONT = {
    "0": ("111", "101", "101", "101", "111"), "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"), "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"), "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"), "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"), "9": ("111", "101", "111", "001", "111"),
    "T": ("111", "010", "010", "010", "010"), "I": ("111", "010", "010", "010", "111"),
    "L": ("100", "100", "100", "100", "111"), "E": ("111", "100", "110", "100", "111"),
    "-": ("000", "000", "111", "000", "000"),
}


def write_game_smoke_contact_sheet(frames, output):
    selected = {}
    for frame in frames:
        tick = frame.get("tick")
        boundary = frame["boundary"]
        if tick is not None and (tick % 250 == 0 or boundary == "eng1_last_good"):
            selected[tick] = frame
    items = [selected[tick] for tick in sorted(selected)]
    if not items and frames:
        last = frames[-1]
        if last["boundary"] == "interactive_menu":
            items = [last]
        else:
            items = [last]
    count = len(items)
    columns = 4
    tile_height = HEIGHT + 16
    rows = max(1, (count + columns - 1) // columns)
    width, height = columns * WIDTH, rows * tile_height
    pixels = bytearray(width * height * 3)

    def set_pixel(x, y, color):
        offset = (y * width + x) * 3
        pixels[offset:offset + 3] = color

    for index, frame in enumerate(items):
        x0, y0 = (index % columns) * WIDTH, (index // columns) * tile_height
        label = "TITLE" if frame.get("tick") is None else str(frame["tick"])
        cursor_x = x0 + 5
        for character in label:
            glyph = _CONTACT_FONT.get(character, _CONTACT_FONT["-"])
            for gy, line in enumerate(glyph):
                for gx, bit in enumerate(line):
                    if bit == "1":
                        set_pixel(cursor_x + gx, y0 + 5 + gy, b"\xff\xff\xff")
            cursor_x += 4
        indexed = frame["indexed"]
        palette = frame["palette_rgb"]
        if len(indexed) != WIDTH * HEIGHT or len(palette) != 256 * 3:
            raise ValueError("game smoke frame has invalid indexed or palette extent")
        colors = [palette[i:i + 3] for i in range(0, len(palette), 3)]
        rgb = b"".join(colors[value] for value in indexed)
        row_bytes = WIDTH * 3
        for y in range(HEIGHT):
            source = y * row_bytes
            target = ((y0 + 16 + y) * width + x0) * 3
            pixels[target:target + row_bytes] = rgb[source:source + row_bytes]
    scanline_bytes = width * 3
    scanlines = b"".join(b"\0" + pixels[y * scanline_bytes:(y + 1) * scanline_bytes]
                         for y in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    image = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header)
    if not items:
        image += png_chunk(b"tEXt", b"Description\x00No classic renderer frame was captured")
    image += png_chunk(b"IDAT", zlib.compress(scanlines)) + png_chunk(b"IEND", b"")
    output.write_bytes(image)
    return count


if __name__ == "__main__":
    main()
