"""Classic-vs-enhanced ENG1 coverage check (probe builds only).

Runs the source-built smoke executable headless with the modern renderer and
HERCULES_SCENE_COVERAGE set, then compares, tick by tick, what classic drew
(packets the host consumed, owner-list objects whose 31540 face pass ran,
typed sprite scopes) with what the scene admitted and modern drew.

    python -B port/scene/coverage.py EXE OUT --run training --run password:6 ...
    python -B port/scene/coverage.py --aggregate OUT/run.jsonl ...

A run is `training`, `password:N` or either with `@TAPE` (game input tape),
or `replay@LOG`: a recorded session's stdout+stderr replayed with
`--input-log` (per-poll pad masks and dispatch flags from TITLE onward; give
the session's profile Config with --replay-config). `--from-tick N` counts
only ENG1 ticks >= N.
ENG1 owner-list object face packets (31540: host slot118 address, or the
31540 CLUT form 0x7830+(lvl<<6), lvl 1..29, on an otherwise unattributed
FT4) are owner `object`, compared with modern `object` quads; classic counts
only NCLIP front faces, modern all faces before GPU culling.
Effect-list packets (027A0/02920 POLY_FT3 that the scene captured) are owner
`effect`, compared with modern `effect` triangles. In ENG1 only 02500 calls
the host setPolyFT3 slot, so any other consumed FT3 (commands 0x24-0x27) is
an uncaptured effect packet: `packets:effect unclaimed (027A0 FT3)`. The JSON
`ft3` list keeps the first 24 unattributed FT3 packets of a tick.
When one dispatch submits two frames (an ENG1 restart presents the old
epoch's last frame, then the new epoch's first), classic counts only the last
submit, like the snapshot; the earlier frame's packets are a separate row.
Writes OUT/<run>.jsonl (raw per-tick lines) and OUT/coverage.json, prints a
table. The counts measure only these finite runs; they are not a proof that
an unlisted category is complete.
"""
import argparse, json, os, subprocess, sys, tempfile
from collections import defaultdict
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[2] / "assets/pc/HERCULES"
# Classic packet owner -> modern family that draws the same scene data.
OWNER_FAMILY = {"sprite_notice": "sprite_notice", "submission": "submission",
                "hud": "hud", "backdrop_item": "backdrop_item", "effect": "effect", "object": "object"}


def run_one(exe, out, spec, ticks, replay_config=None):
    route, _, tape = spec.partition("@")
    name = route.replace(":", "") + ("_" + Path(tape).stem if tape else "")
    path = out / f"{name}.jsonl"
    path.unlink(missing_ok=True)
    cmd = [str(exe), "--headless", "--assets", str(ASSETS), "--profile", "PROFILE", "--script-walk",
           "--steps", "10000", "--eng1-training-ticks", str(ticks)]
    if route == "replay":
        if not tape:
            raise SystemExit("replay needs @LOG")
        cmd += ["--input-log", str(Path(tape).resolve())]
    else:
        cmd += ["--eng1-training-idle"] if route == "training" else ["--eng1-password-idle", route.split(":")[1]]
        if tape:
            cmd += ["--game-input-tape", str(Path(tape).resolve())]
    env = dict(os.environ, HERCULES_SCENE_COVERAGE=str(path.resolve()), HERCULES_ENG1_READ_POLICY="playable")
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        cap = Path(tmp) / "modern"; cap.mkdir()
        prof = Path(tmp) / "profile"; prof.mkdir()
        cmd[cmd.index("PROFILE")] = str(prof)
        if route == "replay" and replay_config:
            (prof / "Config").write_bytes(Path(replay_config).read_bytes())
        cmd += ["--renderer", "modern", "--modern-size", "320x240", "--modern-capture", str(cap),
                "--modern-capture-ticks", str(ticks)]
        r = subprocess.run(cmd, capture_output=True, env=env, timeout=3600)
    if r.returncode:
        sys.stderr.write(r.stderr.decode(errors="replace")[-2000:])
        raise SystemExit(f"{name}: rc={r.returncode & 0xffffffff}")
    return name, path


def aggregate(path, from_tick=0):
    classic, modern = {}, {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        if r["tick"] < from_tick:
            continue
        key = (r["epoch"], r["tick"])
        (classic if r["source"] == "classic" else modern)[key] = r
    rows = defaultdict(lambda: {"classic": 0, "enhanced": 0, "refused": 0, "first_gap": None, "unit": ""})

    def add(cat, unit, c, e, ref, tick):
        row = rows[cat]; row["unit"] = unit
        row["classic"] += c; row["enhanced"] += e; row["refused"] += ref
        if row["first_gap"] is None and (c > e or ref):
            row["first_gap"] = tick

    levels = set()
    for key, c in sorted(classic.items()):
        tick = c["tick"]; levels.add(c["level"])
        m = modern.get(key, {}).get("families", {})
        drawn_owner = defaultdict(int)
        for k, n in c["packets"].items():
            owner, cls = k.split("/")
            if cls != "state":
                drawn_owner[owner] += n
        for owner, fam in OWNER_FAMILY.items():
            acc, ref = m.get(fam, [0, 0])
            if fam == "hud":  # zero-extent HUD sprites: classic NO_DRAW too
                acc += modern.get(key, {}).get("hud_empty", 0)
            if drawn_owner.get(owner) or acc or ref:
                add(f"packets:{owner}", "packets vs modern quads", drawn_owner.get(owner, 0), acc, ref, tick)
        # A dispatch that submits more than one frame (ENG1 restart): classic
        # presented the earlier frame, then the last submit replaced it before
        # the snapshot. Listed separately; the scene has one snapshot a tick.
        sup = sum(c.get("superseded", {}).values())
        if sup:
            add("packets:earlier frame in dispatch (superseded, not a snapshot)", "packets", sup, 0, 0, None)
        if drawn_owner.get("unattributed") or drawn_owner.get("overlay_other"):
            add("packets:no scene owner (objects/grid/other)", "packets",
                drawn_owner.get("unattributed", 0) + drawn_owner.get("overlay_other", 0), 0, 0, None)
        effect = 0
        for cmd, n in c.get("unattributed_commands", {}).items():
            if 0x24 <= int(cmd, 16) <= 0x27:
                effect += n  # FT3: only the 027A0 effect list (02500/02920) emits these
            elif int(cmd, 16) >= 0x20:
                add(f"  no-owner command {cmd}", "packets", n, 0, 0, None)
        if effect:  # consumed FT3 the effect capture did not claim
            add("packets:effect unclaimed (027A0 FT3)", "packets", effect, 0, 0, tick)
        # Semi-transparent polygons (command bit1, e.g. 0x2E/0x3E): classic
        # packets per owner vs modern blended quads of the matching family.
        blended = modern.get(key, {}).get("blended", {})
        # ENG1 terrain: 2DF20 packets (observed slot100 -> 117/119) the host
        # consumed. In view = packet XY bbox meets 320x240 (zero-area edge-on
        # faces included); modern counts native-NCLIP front faces in view.
        ct, mt = c.get("terrain"), modern.get(key, {}).get("terrain")
        if ct and mt:
            add("terrain:faces in view", "classic packets vs modern faces", ct["in"], mt["in"], mt.get("refused_in", 0), None)
            add("terrain:faces out of view or back-facing", "classic packets vs modern faces", ct["out"], mt["out"] + mt["back"], 0, None)
            add("terrain:semi faces", "packets vs modern blended quads", ct["in_semi"] + ct["out_semi"], blended.get("terrain", 0), 0,
                tick if ct["in_semi"] + ct["out_semi"] != blended.get("terrain", 0) else None)
        for owner, n in c.get("semi_packets", {}).items():
            fam = OWNER_FAMILY.get(owner)
            if owner == "terrain":
                continue
            if fam:
                # zero-extent blended HUD items (33420 fade passes): no pixels either side
                extra = modern.get(key, {}).get("hud_empty_blended", 0) if fam == "hud" else 0
                add(f"semi:{owner}", "packets vs modern blended quads", n, blended.get(fam, 0) + extra, 0, tick)
            else:
                add(f"semi:{owner} (objects/grid lump)", "packets", n, 0, 0, None)
        # ENG1 31540 object face packets (classic emits NCLIP front faces;
        # modern keeps every face and culls on the GPU, so enhanced >= classic).
        of = c.get("object_faces", {})
        for k, label in (("slot118_clut", "objects:face packets via slot118 (CLUT form agrees)"),
                         ("clut_only", "objects:face packets by CLUT form only (direct-XY faces)"),
                         ("slot118_only", "objects:slot118 packets without the 31540 CLUT form")):
            if of.get(k):
                add(label, "packets", of[k], 0, 0, tick if k == "slot118_only" else None)
        for fam in ("backdrop_grid", "other"):
            if blended.get(fam):
                add(f"modern:{fam} blended", "modern quads", 0, blended[fam], 0, None)
        # Unattributed sprite-class packets by the sprite scope (mode/kind/
        # flags and drop reason) whose primitive span contains them.
        for k, n in c.get("unattributed_scopes", {}).items():
            cmd, _, scope = k.partition("/")
            if scope != "none":
                add(f"  no-owner {cmd} in scope {scope}", "packets", n, 0, 0, None)
        for fam in ("terrain", "object", "backdrop_grid", "backdrop_strip", "actor_sprite", "other"):
            acc, ref = m.get(fam, [0, 0])
            if acc or ref:
                add(f"modern:{fam}", "modern quads", 0, acc, ref, tick)
        mm = modern.get(key, {})
        for k, label in (("object_unknown_faces", "modern:object faces refused (unknown scratch/cache slot)"),
                         ("object_unknown_owners", "modern:object owners without replayable geometry"),
                         ("object_cache_resyncs", "modern:object 70840 cache resyncs (byte_020 mismatch)")):
            if mm.get(k):
                add(label, "count", 0, 0, mm[k], tick)
        if mm.get("object_gated_faces"):  # native 31540 skip while g_6ffbc==0, not a gap
            add("modern:object faces hidden by 31540 g_6ffbc gate", "faces", 0, mm["object_gated_faces"], 0, None)
        for k, (cn, an) in c["objects"].items():
            if k.startswith("refused/"):
                add(f"objects:{k}", "owners", cn, 0, 0, tick)
            else:
                add(f"objects:{k}", "owners", cn, an, 0, tick)
        sp = c.get("sprite_scopes")
        if sp:
            for mode, (b, d) in sp["modes"].items():
                add(f"sprite_scopes:mode{mode}", "scopes", b, b - d, 0, tick)
            add("sprite_parts:consumed", "parts", sp["staged_parts"], sp["consumed_parts"], 0, tick)
        if key not in modern:
            add("modern:missing frame", "ticks", 1, 0, 0, tick)
    return {"ticks": len(classic), "levels": sorted(levels), "rows": dict(sorted(rows.items()))}


def table(name, agg):
    lines = [f"## {name}: {agg['ticks']} ticks, level {agg['levels']}", "",
             "| category | unit | classic | enhanced | modern refused | first gap tick |", "|---|---|---:|---:|---:|---:|"]
    for cat, r in agg["rows"].items():
        gap = "" if r["first_gap"] is None else r["first_gap"]
        lines.append(f"| {cat} | {r['unit']} | {r['classic']} | {r['enhanced']} | {r['refused']} | {gap} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exe", nargs="?", type=Path)
    ap.add_argument("out", nargs="?", type=Path)
    ap.add_argument("--run", action="append", default=[])
    ap.add_argument("--ticks", type=int, default=1200)
    ap.add_argument("--aggregate", action="append", type=Path, default=[])
    ap.add_argument("--replay-config", type=Path, help="profile Config file for replay@LOG runs")
    ap.add_argument("--from-tick", type=int, default=0, help="aggregate only ENG1 ticks >= N")
    a = ap.parse_args()
    results = {}
    for p in a.aggregate:
        results[p.stem] = aggregate(p, a.from_tick)
    if a.exe:
        a.out.mkdir(parents=True, exist_ok=True)
        for spec in a.run or ["training"]:
            name, path = run_one(a.exe.resolve(), a.out, spec, a.ticks, a.replay_config)
            results[name] = aggregate(path, a.from_tick)
        (a.out / "coverage.json").write_text(json.dumps(results, indent=1) + "\n")
    for name, agg in results.items():
        print(table(name, agg)); print()


if __name__ == "__main__":
    main()
