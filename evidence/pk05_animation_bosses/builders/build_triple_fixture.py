"""Build a finite synthetic-domain fixture for the active triples interpreter."""
import json
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "recovery.json").is_file())
OUT = ROOT / "evidence/pk05_animation_bosses/animation_triples_observable_fixture.json"

B = 0x10000000
A = 0x50020000
ACTOR = A + 0x1000
COMMAND_HANDLE = A + 0x1800
CONTROL = A + 0x2000
IMAGE0 = A + 0x3000
IMAGE1 = A + 0x3100
IMAGE2 = A + 0x3200
FRAMES = A + 0x4000
POSITION = A + 0x5000
CALLBACKS = A + 0x6000
KIND_INFO_RVA = 0x6FEE8
CALLBACK_GLOBAL_RVA = 0x71384
ID = "eng1.eng1_interpret_animation_triples"

regions = [
    {"name": "actor_arena", "va": hex(A), "size": "0x10000", "kind": "buffer",
     "initial": {"fill": 0}, "writable": True, "writes": []},
    {"name": "kind_info_prefix", "rva": hex(KIND_INFO_RVA), "size": 32, "kind": "global",
     "initial": {"fill": 0}, "writable": True, "writes": []},
    {"name": "callback_pointer", "rva": hex(CALLBACK_GLOBAL_RVA), "size": 4, "kind": "global",
     "initial": {"fill": 0}, "writable": True, "writes": []},
]
R = {item["name"]: item for item in regions}


def wr(region, offset, kind, value):
    R[region]["writes"].append([offset, kind, value])


def actor(offset, kind, value):
    wr("actor_arena", ACTOR - A + offset, kind, value)


def ctrl(offset, kind, value):
    wr("actor_arena", CONTROL - A + offset, kind, value)


def command(image, index, opcode, operand2=0, operand4=0):
    base = image - A + index * 6
    wr("actor_arena", base, "u16", opcode)
    wr("actor_arena", base + 2, "u16", operand2)
    wr("actor_arena", base + 4, "u16", operand4)


def stream(ops, end=(3, 5, 2), image=IMAGE0):
    result = []
    for i, (op, operand2, operand4) in enumerate(ops):
        base = image - A + i * 6
        result.extend([[base, "u16", op], [base + 2, "u16", operand2],
                       [base + 4, "u16", operand4]])
    base = image - A + len(ops) * 6
    result.extend([[base, "u16", end[0]], [base + 2, "u16", end[1]],
                   [base + 4, "u16", end[2]]])
    return result


# Pointer chain: Actor.command -> one-element handle -> AnimationControl.
actor(0x128, "u32", COMMAND_HANDLE)
wr("actor_arena", COMMAND_HANDLE - A, "u32", CONTROL)
actor(0x64, "u32", IMAGE0)
actor(0x110, "u32", FRAMES)
actor(0x58, "u32", POSITION)
actor(0x30, "u16", 0)
actor(0x32, "u16", 0xFFFF)
actor(0x34, "u16", 0)
actor(0x38, "u16", 0)
actor(0x50, "u32", 0x100)
actor(0x54, "u32", 0x20)
actor(0x70, "u16", 0x100)
actor(0x72, "u16", 0x080)
actor(0x74, "u16", 0x040)
actor(0x94, "u8", 0)
actor(0x124, "u16", 1)
ctrl(2, "u16", 20)
ctrl(4, "u16", 40)
ctrl(6, "u16", 2)
ctrl(8, "u16", 180)
ctrl(10, "u16", 0)
ctrl(12, "u16", 270)
ctrl(14, "u16", 0)
ctrl(16, "u16", 360)
ctrl(18, "u16", 0)

# Bounded frame and callback pointer prefixes. Frame images contain positive
# terminators by default; individual cases replace only the consumed records.
for index, image in enumerate((IMAGE0, IMAGE1, IMAGE2)):
    wr("actor_arena", FRAMES - A + index * 4, "u32", image)
    command(image, 0, 3, 5, 2)
for index in range(4):
    wr("actor_arena", CALLBACKS - A + index * 4, "u32", B + 0x29260)
wr("callback_pointer", 0, "u32", CALLBACKS)

# Four KindInfo entries describe only the finite position prefix used by -25.
for index, offset in enumerate((0, 12, 24, 36)):
    wr("kind_info_prefix", index * 8, "u32", offset)
    wr("kind_info_prefix", index * 8 + 4, "u32", 3)
for index, value in enumerate((0x10000, 0x20000, 0x30000,
                               0x410000, 0x420000, 0x430000,
                               -0x120000, 0x520000, 0x530000,
                               0x710000, -0x720000, 0x730000)):
    wr("actor_arena", POSITION - A + index * 4, "u32", value)

observed = [item["name"] for item in regions]
POISON = {"ecx": 0xDEADBEEF, "edx": 0xCAFEBABE}


def service(rva, symbols, args, default=None):
    return {"rva": hex(rva), "symbols": symbols, "args": args,
            "observe": observed, "observe_sha256": True,
            "default": dict(default if default is not None else {"eax": 0} | POISON)}


stubs = {
    "spawn_actor_with_owner": service(0x30180, ["_spawn_actor_with_owner"],
        ["u32", "u32", "u32", "u32", "u16"]),
    "remove_actor": service(0x27260, ["_remove_actor"], ["u32"]),
    "remove_actor_preserving_resource": service(0x27410,
        ["_remove_actor_preserving_resource"], ["u32"]),
    "mark_actor_resource_for_release": service(0x27450,
        ["_mark_actor_resource_for_release"], ["u32"]),
    "advance_frame": service(0x29270, ["_advance_frame"], ["u32"]),
    "actor_callback": service(0x29260, [], ["u32"]),
    "select_frame": service(0x292F0, ["_select_frame"], ["u32", "u32"]),
    "wrapped_ratio": service(0x2C060, ["_wrapped_ratio"], ["u32", "u32", "u32"]),
    "play_sound": service(0x6DA0, ["_play_sound"], ["u16", "u32"]),
    "stop_actor_sounds": service(0x7EF6, ["_stop_actor_sounds"], ["u32"]),
    "random_limit": service(0x2C460, ["_random_limit"], ["u32"]),
}


def case(name, ops=None, *, end=(3, 5, 2), writes=None, responses=None,
         ticks=0, returns=("eax:u32",)):
    value = {
        "name": name, "entry": ID, "args": ["$actor"],
        "returns": list(returns), "pop": 0,
    }
    arena_writes = [[ACTOR - A + 0x30, "u16", ticks]]
    if ops is not None:
        arena_writes.extend(stream(ops, end=end))
    value["writes"] = {"actor_arena": arena_writes}
    if writes:
        for region, fields in writes.items():
            value["writes"].setdefault(region, []).extend(fields)
    if responses:
        value["responses"] = responses
    return value


cases = [
    {"name": "null-command", "entry": ID, "args": ["$actor"],
     "writes": {"actor_arena": [[ACTOR-A+0x128, "u32", 0]]},
     "returns": ["eax:u32"], "pop": 0},
    case("countdown-interpolation", None, ticks=2),
]

direct_ops = [
    (-2, 0, 0), (-3, 0, 0), (-13, 0, 0), (-14, 0, 0), (-15, 0, 0),
    (-16, 0, 7), (-20, 0, 0x21), (-21, 0, 2), (-22, 0, 1), (-23, 0, 1),
    (-24, 4, 6), (-26, 0, 3), (-27, 0, 2), (-28, 0, 1), (-29, 0, 0x200),
    (-30, 0, 0x20), (-32, 0, 9), (-41, 0, 0x1234), (-43, 0, 3),
    (-44, 0, 4), (-45, 0, 5),
]
cases.append(case("movement-flags-and-fields", direct_ops, end=(5, 7, 2), writes={
    "actor_arena": [[ACTOR-A+0x94, "u8", 1], [ACTOR-A+0x11E, "u16", 0xFFFE],
                    [ACTOR-A+0x70, "u16", 100], [ACTOR-A+0x72, "u16", 260],
                    [ACTOR-A+0x74, "u16", 359]],
}))
cases.append(case("spawn-owner", [(-5, 0x4321, 0x20)], responses={
    "spawn_actor_with_owner": [{"eax": 0}]}))
cases.append(case("remove-actor", [(-6, 0, 2)], end=(3, 5, 2), responses={
    "remove_actor": [{"eax": 1}]}))
cases.append(case("remove-preserve-resource", [(-7, 0, 2)], responses={
    "remove_actor_preserving_resource": [{"eax": 0}]}))
cases.append(case("mark-resource-release", [(-8, 0, 2)]))

# Frame-changing helpers receive explicit, identical synthetic responses that
# switch to a second positive command stream, making the loop boundary finite.
advance = {"advance_frame": [{"eax": 0, "ecx": 0xDEADBEEF, "edx": 0xCAFEBABE,
    "writes": [[{"arg": 0}, 0x64, "u32", IMAGE1]]}]}
select = {"select_frame": [{"eax": 0, "ecx": 0xDEADBEEF, "edx": 0xCAFEBABE,
    "writes": [[{"arg": 0}, 0x64, "u32", IMAGE1],
               [{"arg": 0}, 0x32, "u16", 0xFFFF],
               [{"arg": 0}, 0x30, "u16", 0]]}]}
cases.append(case("advance-frame-stream-switch", [(-4, 0, 2)],
    responses=advance))
cases.append(case("select-frame-stream-switch", [(-12, 0, 1)],
    responses=select))
cases.append(case("frame-table-switch", [(-42, 1, 0)], end=(4, 8, 3)))
cases.append(case("indirect-action-index", [(-10, 0, 2), (-11, 0, 1)],
    responses={"actor_callback": [{"eax": 0}, {"eax": 0}]}))

rotation_ops = [(-33, 700, 20), (-34, 400, 18), (-35, 300, 16),
                (-36, 20, 14), (-37, 30, 12), (-38, 40, 10)]
cases.append(case("rotation-step-family", rotation_ops, end=(2, 12, 3),
    writes={"actor_arena": [[CONTROL-A+8, "u16", 900], [CONTROL-A+12, "u16", 10],
                            [CONTROL-A+16, "u16", 1020], [ACTOR-A+0x70, "u16", 50],
                            [ACTOR-A+0x72, "u16", 15], [ACTOR-A+0x74, "u16", 1010]]},
    responses={"wrapped_ratio": [{"eax": 25}, {"eax": -15}, {"eax": 18},
                                  {"eax": -12}, {"eax": 9}, {"eax": -7}]}))
cases.append(case("sound-command-family", [(-39, 0, 0x123), (-40, 0, 0x456), (-46, 0, 0)],
    responses={"play_sound": [{"eax": 0}, {"eax": 0}],
               "stop_actor_sounds": [{"eax": 0}]}))
cases.append(case("kind-position-load", [(-25, 0, 0x10)], end=(1, 2, 3), writes={
    "actor_arena": [[ACTOR-A+0x38, "u16", 2], [ACTOR-A+0x58, "u32", POSITION],
                    [POSITION-A+24, "u32", 0x00123456], [POSITION-A+28, "u32", 0x00234567],
                    [POSITION-A+32, "u32", 0x00345678]],
}))
cases.append(case("random-duration", [(-3, 0, 0)], end=(3, 5, 0x4002),
    responses={"random_limit": [{"eax": 3}]}))

spec = {
    "schema": 1,
    "family": "cmp1-05_animation_triples",
    "scope": (
        "Finite synthetic-domain observable-effect comparison of the active animation-triples interpreter. "
        "The existing Unicorn harness runs the native PE instructions and fresh VC5/modern-MSVC contributions. "
        "Direct and indirect external callees are recording hooks at their native RVAs; each records target, "
        "ordered typed arguments, and before/after SHA-256 digests of the complete writable actor/control, "
        "callback, and KindInfo regions, then returns the same seeded registers and declared writes. The domain "
        "contains one 0x130-byte actor prefix, one 20-byte AnimationControl, 32 command triples per image, "
        "three image pointers, four action callback slots, four KindInfo records, and a 12-long position prefix. "
        "Only listed cases and these bounded prefixes are claimed; helper semantics and unmodeled gameplay data "
        "remain separate."
    ),
    "functions": [ID],
    "regions": regions,
    "bindings": {
        "_g_kind_info": hex(B + KIND_INFO_RVA),
        "_g_configuration_dword_71384": hex(B + CALLBACK_GLOBAL_RVA),
    },
    "stubs": stubs,
    "cases": cases,
    "random_cases": [],
    "constants": {
        "actor": ACTOR, "command_handle": COMMAND_HANDLE, "control": CONTROL,
        "image0": IMAGE0, "image1": IMAGE1, "image2": IMAGE2,
        "position": POSITION, "callbacks": CALLBACKS,
    },
    "instruction_limit": 100000,
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"output": str(OUT), "functions": 1, "cases": len(cases),
                  "region_bytes": sum(int(x["size"], 0) if isinstance(x["size"], str) else x["size"]
                                      for x in regions)}, indent=2))
