"""Run the diagnostic twice and record the demonstrated ENG1 prefix."""

import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import tempfile
import wave

from capture_title import HEIGHT, OUTPUT_ROOT, WIDTH, export_indexed_frame
from replay import state_hash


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
    parser.add_argument("--reference-eng1", type=Path)
    parser.add_argument("--reference-eng3", type=Path)
    args = parser.parse_args()
    if args.game_smoke:
        result = game_smoke(args.probe, args.assets, args.output, args.smoke_ticks,
                            args.windowed, args.reference_eng1, args.reference_eng3)
        print(json.dumps({"routes": len(result["routes"]), "deterministic": sum(r["deterministic"] for r in result["routes"])}))
        return
    steps = max(args.steps, args.eng1_training_ticks + 400) if args.eng1_training_ticks is not None else args.steps
    result = capture_pair(args.probe, args.assets, steps, args.windowed, args.output,
                          args.eng1_level, args.eng1_training_ticks, eng3_idle=args.eng3_password_idle, eng1_idle=args.eng1_password_idle)
    stop = result["missing_reaches"] or result["blocked_boundary"] or result.get("first_frame", {
        "training_ticks": result.get("training_ticks"), "tick_hashes": result.get("tick_hashes")})
    print(result["process_exit_status"], stop)


def smoke_run(probe, assets, ticks, level, windowed, profile, *, password=False):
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
    with tempfile.TemporaryDirectory(prefix=profile.name + "-", dir=profile.parent) as isolated_profile:
        command[command.index("--profile") + 1] = isolated_profile
        run = subprocess.run(command, capture_output=True, timeout=max(180, ticks // 10) if not windowed else ticks * 2 + 180)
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
    if password and 100 <= level <= 103:
        if (endpoint is None or endpoint.get("phase") != 0xe6 or endpoint.get("module") != "title" or
                endpoint.get("engine_ticks") != 0 or selections):
            raise ValueError(f"password{level} did not reach TITLE phase 0xe6 without selecting an engine")
    frames = [{"boundary": r["frame_boundary"], "ordinal": r["ordinal"],
               "sha256": hashlib.sha256(bytes.fromhex(r["indexed"]) + bytes.fromhex(r["palette_rgb"])).hexdigest()}
              for r in records if "frame_boundary" in r and "indexed" in r]
    tape = [[i, r["state_sha256"], r["state"].get("input.packet_buttons_active_low")]
            for i, r in enumerate(states, 1)]
    summary = {"level": level, "route": "training" if level == 1 and not password else f"password{level}", "ticks_requested": ticks, "ticks_reached": len(tape),
               "exit_status": f"0x{status:08x}", "first_stop": stop,
               "title_selections": selections, "module_sequence": [r["smoke_loaded"] for r in loads],
               "engine_returns": [r["smoke_engine_return"] for r in records if "smoke_engine_return" in r],
               "title_reentries": [r["smoke_title_reentry"] for r in records if "smoke_title_reentry" in r],
               "frames": frames, "all_modules_verified": True,
               "texture_uploads": [line for line in errors if "map FNV-1a" in line]}
    return summary, tape


def game_smoke(probe, assets, output, ticks=3000, windowed=False, reference_eng1=None, reference_eng3=None):
    if not 1 <= ticks <= 9600:
        raise ValueError("smoke ticks must be 1 through 9600")
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for level, password in [(1, False)] + [(n, True) for n in (1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 100, 101, 102, 103)]:
        directory = output.parent / ("password1" if level == 1 and password else "training" if level == 1 else f"level{level}")
        directory.mkdir(exist_ok=True)
        runs = []
        for repeat in (1, 2):
            summary, tape = smoke_run(probe, assets, ticks, level, windowed, directory / f"profile{repeat}", password=password)
            (directory / f"run{repeat}.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
            (directory / f"tick_hashes{repeat}.json").write_text(json.dumps(tape, indent=2) + "\n", encoding="ascii")
            runs.append((summary, tape))
        row = {**runs[0][0], "deterministic": runs[0] == runs[1],
               "state_deterministic": runs[0][1] == runs[1][1],
               "frame_deterministic": runs[0][0]["frames"] == runs[1][0]["frames"],
               "texture_uploads_deterministic": runs[0][0]["texture_uploads"] == runs[1][0]["texture_uploads"],
               "tick_tape_sha256": [hashlib.sha256(json.dumps(r[1], separators=(",", ":")).encode()).hexdigest() for r in runs]}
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
        rows.append(row)
        output.write_text(json.dumps({"schema": "hercules-source-game-smoke-v1", "production": False,
                                      "ticks_per_route": ticks, "runs_per_route": 2, "routes": rows}, indent=2) + "\n", encoding="utf-8")
        print(f"level {level}: {row['ticks_reached']} ticks, deterministic={row['deterministic']}, stop={row['first_stop']}", flush=True)
    return json.loads(output.read_bytes())


if __name__ == "__main__":
    main()
