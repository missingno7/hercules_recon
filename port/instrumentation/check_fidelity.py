"""Check service-family provenance pins or report the impact of named paths."""

import argparse
import hashlib
import re
import sys
from pathlib import Path

from replay import digest_string, keys, parse_json, require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAMILIES = {
    "startup_dispatch", "timing", "input", "rng", "archives_resources",
    "render_submission", "presentation", "audio_media", "profile_save",
}
RECEIPT_KINDS = {"static", "bounded_fixture", "historical_sample"}
WATCH_ROOTS = ("src/", "config/", "renderer_contract/", "dropin_renderer/", "port/")
RECEIPT_ROOTS = ("evidence/", "renderer_contract/evidence/")


def repo_path(path):
    require(isinstance(path, str) and re.fullmatch(r"[a-zA-Z0-9_.\-/]+", path)
            and all(part not in ("", ".", "..") for part in path.split("/")),
            f"invalid repository path {path!r}")
    return path


def text_field(value, label):
    require(isinstance(value, str) and value.strip(), f"empty or invalid {label}")


def reviewed_digest(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def validate(mapping):
    keys(mapping, "schema basis_commit hash_algorithm families reviewed_files", "fidelity map")
    require(type(mapping["schema"]) is int and mapping["schema"] == 1, "unsupported map version")
    require(mapping["hash_algorithm"] == "sha256-lf", "unsupported fidelity hash algorithm")
    require(isinstance(mapping["basis_commit"], str)
            and re.fullmatch(r"[0-9a-f]{40}", mapping["basis_commit"]), "invalid basis commit")
    require(isinstance(mapping["families"], dict) and mapping["families"].keys() == FAMILIES,
            "service-family catalog differs from v1")
    owners = {}
    for family, item in mapping["families"].items():
        keys(item, "owner watch receipts port_gap next_gate", family)
        for field in ("owner", "port_gap", "next_gate"):
            text_field(item[field], f"{family}.{field}")
        require(isinstance(item["watch"], list) and item["watch"], f"{family}: empty watch list")
        for path in item["watch"]:
            require(repo_path(path).startswith(WATCH_ROOTS), f"{family}: invalid watch path {path}")
        require(len(item["watch"]) == len(set(item["watch"])), f"{family}: duplicate watch path")
        require(isinstance(item["receipts"], list) and item["receipts"], f"{family}: empty receipts")
        paths = set(item["watch"])
        for receipt in item["receipts"]:
            keys(receipt, "path kind scope limits", f"{family} receipt")
            path = repo_path(receipt["path"])
            require(path.startswith(RECEIPT_ROOTS) and path.endswith(".json"), f"invalid receipt {path}")
            require(path not in paths, f"{family}: duplicate path {path}")
            paths.add(path)
            require(isinstance(receipt["kind"], str) and receipt["kind"] in RECEIPT_KINDS,
                    f"{family}: invalid receipt kind")
            for field in ("scope", "limits"):
                text_field(receipt[field], f"{family}.{field}")
        for path in paths:
            owners.setdefault(path, set()).add(family)
    reviewed = mapping["reviewed_files"]
    require(isinstance(reviewed, dict) and reviewed.keys() == owners.keys()
            and all(digest_string(value) for value in reviewed.values()),
            "reviewed_files must pin exactly the owned paths with SHA-256")
    return owners


def check(mapping, root):
    owners = validate(mapping)
    errors = []
    root = root.resolve()
    for path in sorted(owners):
        labels = ", ".join(sorted(owners[path]))
        file = (root / path).resolve()
        require(file.is_relative_to(root), f"path escapes repository: {path}")
        if not file.is_file():
            errors.append(f"MISSING {path} ({labels})")
            continue
        actual = reviewed_digest(file.read_bytes())
        if actual != mapping["reviewed_files"][path]:
            errors.append(f"STALE {path} ({labels})")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--changed", nargs="+", metavar="REPO_PATH")
    parser.add_argument("--map", type=Path, default=HERE / "provenance.json")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        mapping = parse_json(args.map.read_text(encoding="utf-8"))
        if args.check:
            errors = check(mapping, args.root)
            for error in errors:
                print(error)
            print(f"{'REVIEW' if errors else 'PASS'}: {len(mapping['families'])} service families, "
                  f"{len(mapping['reviewed_files'])} pins, {len(errors)} missing/stale")
            return int(bool(errors))
        owners = validate(mapping)
        for path in args.changed:
            families = sorted(owners.get(repo_path(path), ()))
            if not families:
                print(f"REVIEW {path}: outside this map's ownership inventory")
            for family in families:
                print(f"REVIEW {path}: {family}: {mapping['families'][family]['next_gate']}")
        return 1
    except (OSError, ValueError, RecursionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
