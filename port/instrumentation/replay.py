"""Hercules v1 state projection and ordered replay comparison."""

import argparse
import hashlib
import json
import re
import struct
import sys

MAGIC = b"HERCULES-STATE\0\x01"
TYPES = {
    "u8": (1, "B"), "u16": (2, "H"), "u32": (3, "I"),
    "i16": (4, "h"), "i32": (5, "i"), "bool": (6, "?"), "id": (7, None),
}
STATE_TYPES = {
    "engine.module": "id",
    "engine.tick": "u32",
    "clock.accumulator_ms": "i32",
    "clock.reset_request": "i32",
    "input.last_state_first": "u32",
    "input.last_state_second": "u32",
    "input.gate": "u8",
    "input.pending_release": "u32",
    "input.packet_status": "u8",
    "input.packet_type": "u8",
    "input.packet_buttons_active_low": "u16",
    "rng.host.shared_first": "u32",
    "rng.host.shared_second": "u32",
    "rng.host.main_crt": "u32",
    "rng.title.main_crt": "u32",
    "rng.eng3.local_low": "u32",
    "rng.eng3.local_high": "u32",
    "resource.mode": "u16",
    "resource.remaining_sectors": "i16",
    "resource.total_sectors": "i16",
    "resource.countdown": "u32",
    "resource.transfer_result": "i32",
    "resource.transfer_status": "u16",
    "resource.blocked": "u8",
    "eng1.player.x": "i32",
    "eng1.player.y": "i32",
    "eng1.player.z": "i32",
    "eng1.player.mode": "u8",
    "eng1.player.state": "u16",
    "eng1.player.sprite": "u16",
    "eng1.player.hits": "i16",
    "eng1.player.cruise": "i32",
    "eng1.camera.x": "i32",
    "title.menu.highlight": "u32",
    "title.menu.idle_ticks": "i32",
    "title.menu.phase": "i32",
    "title.menu.subphase": "i32",
}
BOUNDARIES = {"fixture_return", "startup_handoff", "simulation_step"}
CAPTURES = {"original_fixture", "rebuilt_fixture", "native_fixture", "native", "original_live"}
INPUT_SITES = {"input.packet_sample", "input.direct_poll"}
IDENTIFIER = re.compile(r"[a-z][a-z0-9_-]*(?:[./:][a-z0-9_-]+)*\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
MAX_LINE = 4 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def parse_json(raw):
    def reject_constant(token):
        raise ValueError(f"invalid JSON constant {token}")

    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)


def keys(value, expected, label):
    require(type(value) is dict and value.keys() == set(expected.split()),
            f"{label}: expected keys {expected}")


def identifier(value):
    return isinstance(value, str) and len(value) <= 255 and IDENTIFIER.fullmatch(value) is not None


def digest_string(value):
    return isinstance(value, str) and HASH.fullmatch(value) is not None


def packed_value(type_name, value):
    require(isinstance(type_name, str) and type_name in TYPES, f"unknown type {type_name!r}")
    tag, layout = TYPES[type_name]
    if type_name == "id":
        require(identifier(value), f"invalid semantic identifier {value!r}")
        encoded = value.encode("ascii")
        return bytes((tag, len(encoded))) + encoded
    expected_type = bool if type_name == "bool" else int
    require(type(value) is expected_type, f"{value!r} must have type {type_name}")
    try:
        return bytes((tag,)) + struct.pack("<" + layout, value)
    except struct.error as error:
        raise ValueError(f"{value!r} is outside {type_name}") from error


def validate_fields(fields):
    require(isinstance(fields, list) and fields and all(
        isinstance(name, str) and name in STATE_TYPES for name in fields),
        "state projection must list known fields")
    require(fields == sorted(set(fields)), "state fields must be unique and sorted")


def state_bytes(fields, state):
    """Encode an exact named projection using the v1 byte format."""
    validate_fields(fields)
    require(type(state) is dict and state.keys() == set(fields),
            "state keys differ from declared projection")
    result = bytearray(MAGIC)
    for name in fields:
        encoded = name.encode("ascii")
        try:
            result.extend(bytes((len(encoded),)) + encoded + packed_value(STATE_TYPES[name], state[name]))
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from error
    return bytes(result)


def state_hash(fields, state):
    return hashlib.sha256(state_bytes(fields, state)).hexdigest()


def stream_hash(stream):
    sha = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        sha.update(block)
    return sha.hexdigest()


def validate_header(header):
    keys(header, "kind schema boundary scenario plan_sha256 capture provenance_sha256 fields epochs", "header")
    require(header["kind"] == "header" and type(header["schema"]) is int and header["schema"] == 1,
            "expected replay v1 header")
    require(identifier(header["scenario"]), "invalid scenario identifier")
    require(isinstance(header["boundary"], str) and header["boundary"] in BOUNDARIES, "unknown boundary")
    require(isinstance(header["capture"], str) and header["capture"] in CAPTURES, "unknown capture")
    for name in ("plan_sha256", "provenance_sha256"):
        require(digest_string(header[name]), f"invalid {name}")
    validate_fields(header["fields"])
    counts = header["epochs"]
    require(isinstance(counts, list) and counts and all(
        type(count) is int and 0 < count <= 0xffffffff for count in counts),
        "expected nonempty epochs with positive record counts")
    fixture = header["capture"].endswith("_fixture")
    if not fixture:
        require(header["boundary"] != "fixture_return", "live capture has a fixture boundary")


def validate_event(event):
    require(isinstance(event, dict) and identifier(event.get("site")), "invalid event site")
    if event.get("kind") == "input":
        keys(event, "kind site depth mask", "input")
        require(event["site"] in INPUT_SITES, "unknown input sampling site")
        packed_value("u32", event["mask"])
    else:
        keys(event, "kind site depth args results", "call")
        require(event["kind"] == "call", "unknown event kind")
        for name in ("args", "results"):
            require(isinstance(event[name], list), f"call {name} must be a list")
            for value in event[name]:
                require(isinstance(value, list) and len(value) == 2, "expected [type, value]")
                packed_value(*value)
    packed_value("u16", event["depth"])


class Trace:
    """Validate a binary JSONL stream as it is consumed."""

    def __init__(self, stream, label):
        self.stream = stream
        self.label = label
        self.line = 0
        try:
            self.header = self.read()
            validate_header(self.header)
        except ValueError as error:
            raise ValueError(f"{self.label} line {self.line}: {error}") from error

    def read(self):
        self.line += 1
        raw = self.stream.readline(MAX_LINE + 1)
        require(raw, "incomplete trace")
        require(len(raw) <= MAX_LINE and raw.endswith(b"\n"), "oversized or unterminated record")
        return parse_json(raw.decode("utf-8"))

    def __iter__(self):
        try:
            for epoch, count in enumerate(self.header["epochs"]):
                for step in range(1, count + 1):
                    row = self.read()
                    keys(row, "kind epoch step catch_up state state_sha256 events", "observation")
                    require(row["kind"] == "observation" and type(row["epoch"]) is int
                            and type(row["step"]) is int and (row["epoch"], row["step"]) == (epoch, step),
                            f"expected observation ({epoch}, {step})")
                    if self.header["boundary"] == "simulation_step":
                        require(type(row["catch_up"]) is bool, "timed dispatch requires a catch-up flag")
                    else:
                        require(row["catch_up"] is None, "non-step boundary requires null catch_up")
                    require(row["state_sha256"] == state_hash(self.header["fields"], row["state"]),
                            "state digest disagrees with named fields")
                    require(isinstance(row["events"], list), "events must be ordered in a list")
                    for event in row["events"]:
                        validate_event(event)
                    yield row
            end = self.read()
            keys(end, "kind count", "terminal record")
            require(end["kind"] == "complete" and type(end["count"]) is int
                    and end["count"] == sum(self.header["epochs"]), "invalid completion record")
            require(not self.stream.read(1), "data follows completion record")
        except ValueError as error:
            raise ValueError(f"{self.label} line {self.line}: {error}") from error


def first_event_difference(reference, candidate):
    for index in range(max(len(reference), len(candidate))):
        left = reference[index] if index < len(reference) else None
        right = candidate[index] if index < len(candidate) else None
        if left == right:
            continue
        if left is None or right is None or any(left[k] != right[k] for k in ("kind", "site", "depth")):
            reason = "event_order"
        elif left["kind"] == "input":
            reason = "input_sample"
        elif left["args"] != right["args"]:
            reason = "different_operands"
        else:
            reason = "equal_operands_different_results"
        return {"index": index, "reason": reason, "reference": left, "candidate": right,
                "previous": reference[index - 1] if index else None}
    return None


def compare(reference, candidate, *, native_repeat=False):
    """Return the earliest observed difference after validating both complete streams."""
    left = Trace(reference, "reference")
    right = Trace(candidate, "candidate")
    for name in ("boundary", "scenario", "plan_sha256", "fields", "epochs"):
        require(left.header[name] == right.header[name], f"incomparable traces: {name}")
    capture_pair = (left.header["capture"], right.header["capture"])
    allowed = {
        ("original_fixture", "rebuilt_fixture"), ("original_fixture", "native_fixture"),
        ("original_live", "native"),
    }
    if native_repeat:
        allowed.add(("native", "native"))
    require(capture_pair in allowed, "incompatible reference/candidate capture roles")

    previous = None
    first = None
    agreed = 0
    # strict exhausts both generators, including the completion records.
    for original, new in zip(left, right, strict=True):
        if first is not None:
            continue
        event = first_event_difference(original["events"], new["events"])
        fields = {name: {"reference": original["state"][name], "candidate": new["state"][name]}
                  for name in left.header["fields"] if original["state"][name] != new["state"][name]}
        flag = None
        if original["catch_up"] != new["catch_up"]:
            flag = {"reference": original["catch_up"], "candidate": new["catch_up"]}
        if fields or flag or event:
            first = {"epoch": original["epoch"], "step": original["step"], "previous_agreed": previous,
                     "catch_up": flag, "event": event, "fields": fields,
                     "state_sha256": {"reference": original["state_sha256"], "candidate": new["state_sha256"]}}
        else:
            agreed += 1
            previous = {key: original[key] for key in ("epoch", "step", "state_sha256")}
    return {"status": "DIFFERENT" if first else "PASS", "boundary": left.header["boundary"],
            "scenario": left.header["scenario"], "plan_sha256": left.header["plan_sha256"],
            "reference_provenance_sha256": left.header["provenance_sha256"],
            "candidate_provenance_sha256": right.header["provenance_sha256"],
            "records": sum(left.header["epochs"]), "compared_fields": left.header["fields"],
            "agreed_prefix": agreed, "first_divergence": first}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference")
    parser.add_argument("candidate")
    parser.add_argument("--reference-sha256", required=True, help="exact trace digest from the reference seal")
    args = parser.parse_args()
    try:
        with open(args.reference, "rb") as reference, open(args.candidate, "rb") as candidate:
            require(stream_hash(reference) == args.reference_sha256, "reference digest differs from seal")
            reference.seek(0)
            report = compare(reference, candidate)
        print(json.dumps(report, indent=2))
        return int(report["status"] != "PASS")
    except (OSError, ValueError, RecursionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
