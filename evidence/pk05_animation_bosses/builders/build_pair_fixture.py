"""Build the cmp1-05 actor-pair synthetic-domain fixture for differential.py."""
import json
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "recovery.json").is_file())
OUT = ROOT / "evidence/pk05_animation_bosses/actor_pair_observable_fixture.json"

B = 0x10000000
A = 0x50010000
P = A + 0x1000
TARGET = A + 0x1400
NORMAL = A + 0x1800
COLLISION = A + 0x1C00
ENGINE = A + 0x2000
CONTEXT = A + 0x2200
CONFIG = A + 0x2800
ENTRIES = A + 0x3000
TRAIL_ACTOR = A + 0x1A00
TRAILS = [A + 0x4000 + i * 0x300 for i in range(4)]

IDS = [
    "eng1.native_code_target_019f50",
    "eng1.native_code_target_01a0f0",
    "eng1.native_code_target_01a1d0",
    "eng1.native_code_target_01a440",
    "eng1.native_code_target_01a5a0",
]

regions = [
    {"name": "weapon_tables", "rva": "0x54c98", "size": "0x900", "kind": "global",
     "initial": {"fill": 0}, "writable": True, "writes": []},
    {"name": "sine_table", "rva": "0x5a848", "size": "0x800", "kind": "global",
     "initial": {"fill": 0}, "writable": True, "writes": []},
    {"name": "setup_data", "rva": "0x6ef78", "size": "0x40", "kind": "global",
     "initial": {"fill": 0}, "writable": True, "writes": []},
    {"name": "runtime_globals", "rva": "0x70d18", "size": "0x1b4c", "kind": "global",
     "initial": {"fill": 0}, "writable": True, "writes": []},
    {"name": "weapon_trail_table", "rva": "0x55c18", "size": 16, "kind": "global",
     "initial": {"fill": 0}, "writable": True, "writes": []},
    {"name": "actor_arena", "va": hex(A), "size": "0x10000", "kind": "buffer",
     "initial": {"fill": 0}, "writable": True, "writes": []},
]

R = {item["name"]: item for item in regions}


def wr(region, offset, kind, value):
    R[region]["writes"].append([offset, kind, value])


def rg(rva):
    return hex(B + rva)


# These binds use the original data coordinates. The bounded regions below
# initialize and observe every global/table byte reachable in this domain.
bindings = {
    "_g_collision_context": rg(0x7217C),
    "_g_eng1_rows_54d60": rg(0x54D60),
    "_g_eng1_setup_word_6ef78": rg(0x6EF78),
    "_g_normal_actor_pool": rg(0x72860),
    "_g_eng1_weapon_velocity_55448": rg(0x55448),
    "_g_eng1_setup_byte_6efb4": rg(0x6EFB4),
    "_g_eng1_setup_clear_72140": rg(0x72140),
    "_g_engine_interface": rg(0x70F20),
    "_g_eng1_rows_54c98": rg(0x54C98),
    "_g_71ee0": rg(0x71EE0),
    "_g_camera_z_offset_70d18": rg(0x70D18),
    "_g_eng1_config_word_pool_55478": rg(0x55478),
    "_g_eng1_setup_pointer_72020": rg(0x72020),
    "_g_eng1_weapon_angle_71fd0": rg(0x71FD0),
    "_g_eng1_weapon_angles_71fe0": rg(0x71FE0),
    "_g_eng1_weapon_entries_55548": rg(0x55548),
    "_g_eng1_weapon_trail_71fd2": rg(0x71FD2),
    "_g_damage_table_55348": rg(0x55348),
    "_g_configuration_dword_713bc": rg(0x713BC),
    "_g_eng1_weapon_trails_55c18": rg(0x55C18),
    "_g_sine_table_5a848": rg(0x5A848),
}


def put_actor(actor, field, kind, value):
    wr("actor_arena", actor - A + field, kind, value)


# Native global pointer cells, all deliberately seeded into the declared arena.
for rva, value in [
    (0x7217C, COLLISION), (0x72860, NORMAL), (0x72020, P),
    (0x70F24, CONTEXT), (0x713BC, CONFIG),
]:
    wr("runtime_globals", rva - 0x70D18, "u32", value)
wr("actor_arena", ENGINE - A + 4, "u32", CONTEXT)
for index, value in enumerate(TRAILS):
    wr("weapon_trail_table", index * 4, "u32", value)

# The 0x54c98 and 0x54d60 views overlap. Seed the common 84-record typed prefix
# once, preserving that physical alias in the native coordinate space.
for index in range(84):
    base = index * 10
    wr("weapon_tables", base + 0, "u16", (index * 4) & 0xFF)
    wr("weapon_tables", base + 2, "u16", 0x20 + index)
    wr("weapon_tables", base + 4, "u16", index - 32)
    wr("weapon_tables", base + 6, "u16", 24 - index)
    wr("weapon_tables", base + 8, "u16", (index * 37) & 0x3FF)

# Seed 64 velocity longs, the 68 accessed damage words, and a deterministic
# 1024-entry signed-word sine domain. These are fixture values, not recovered
# asset or production data definitions.
for index in range(64):
    wr("weapon_tables", 0x55448 - 0x54C98 + index * 4, "u32", (index + 1) * 0x1000)
for index in range(68):
    wr("weapon_tables", 0x55348 - 0x54C98 + index * 2, "u16", 1 + (index % 7))
for index in range(1024):
    value = ((index * 73 + 19) % 511) - 255
    wr("sine_table", index * 2, "u16", value)

# Identity remap for the bounded low-index hit results, and bounded actor data.
for index in range(64):
    wr("actor_arena", CONFIG - A + index * 2, "u16", index)
for actor, values in [
    (P, {0: ("u32", 0x00120000), 4: ("u32", 0xFFE00000), 8: ("u32", 0x00030000),
         16: ("u16", 0x80), 34: ("u8", 1), 35: ("u8", 2), 46: ("u16", 1),
         52: ("u16", 8), 54: ("u16", 3), 56: ("u16", 0x38), 62: ("u16", 0x90),
         74: ("u16", 0xE0), 80: ("u32", 0x100), 84: ("u32", 0x20),
         92: ("u32", ENTRIES), 116: ("u16", 0x100), 148: ("u8", 0), 152: ("u16", 3)}),
    (TARGET, {46: ("u16", 1), 80: ("u32", 0x200)}),
    (NORMAL, {8: ("u32", 0x00400000), 16: ("u16", 0x90), 52: ("u16", 0x20),
              148: ("u8", 0)}),
    (COLLISION, {0: ("u32", 0x00080000), 4: ("u32", 0x00040000),
                 8: ("u32", 0x00500000), 16: ("u16", 0x90), 56: ("u16", 0x40),
                 148: ("u8", 1)}),
    (TRAIL_ACTOR, {52: ("u16", 7), 54: ("u16", 3), 80: ("u32", 0), 84: ("u32", 0)}),
]:
    for offset, (kind, value) in values.items():
        put_actor(actor, offset, kind, value)

for index in range(20):
    entry = ENTRIES - A + index * 16
    wr("actor_arena", entry + 0, "u32", (index - 10) * 0x10000)
    wr("actor_arena", entry + 4, "u32", (index + 4) * 0x10000)
    wr("actor_arena", entry + 8, "u32", (index * 3) & 0x3FF)
    wr("actor_arena", entry + 12, "u16", 5 + (index % 16))
    wr("actor_arena", entry + 14, "u16", 0)
for index in range(20):
    wr("runtime_globals", 0x71FE0 - 0x70D18 + index * 2, "u16", (0x100 + index * 7) & 0x3FF)
for table in range(4):
    for index in range(20):
        slot = TRAILS[table] - A + index * 16
        wr("actor_arena", slot + 0, "u32", 0)
        wr("actor_arena", slot + 8, "u32", 0)
        wr("actor_arena", slot + 12, "u16", 0)

default_regs = {"eax": 0, "ecx": 0xDEADBEEF, "edx": 0xCAFEBABE}
observed = [item["name"] for item in regions]


def service(name, rva, symbols, args, default=None):
    if default is None:
        default = default_regs
    return {"rva": hex(rva), "symbols": symbols, "args": args,
            "observe": observed, "observe_sha256": True, "default": dict(default)}


stubs = {
    "reset_frame_state": service("reset_frame_state", 0x29260, ["_reset_frame_state"], ["u32"]),
    "eng1_interpret_word_stream": service("eng1_interpret_word_stream", 0x28820,
                                           ["_eng1_interpret_word_stream"], ["u32"]),
    "eng1_native_code_target_002aea0": service("eng1_native_code_target_002aea0", 0x2AEA0,
        ["_eng1_native_code_target_002aea0"], ["u32", "u32", "u32"]),
    "LinkedSoundFxAt_75e3": service("LinkedSoundFxAt_75e3", 0x75E3,
        ["_LinkedSoundFxAt_75e3"], ["u16", "u32", "u32"]),
    "eng1_native_code_target_002b5e0": service("eng1_native_code_target_002b5e0", 0x2B5E0,
        ["_eng1_native_code_target_002b5e0"], ["u32", "u32", "u8"]),
    "eng1_29f50": service("eng1_29f50", 0x29F50, ["_eng1_29f50"], ["u32"]),
    "eng1_30290": service("eng1_30290", 0x30290, ["_eng1_30290"], ["u32", "u16"]),
    "dispatch_local_30010": service("dispatch_local_30010", 0x30010,
        ["_dispatch_local_30010"], ["u32", "u32", "u32", "u16"]),
    "eng1_native_code_target_002aa30": service("eng1_native_code_target_002aa30", 0x2AA30,
        ["_eng1_native_code_target_002aa30"], ["u32", "u32", "u32"]),
    "remove_actor_variant": service("remove_actor_variant", 0x27860, ["_remove_actor_variant"], ["u32"]),
    "attach_entries": service("attach_entries", 0x26700, ["_attach_entries"], ["u32", "u32"]),
    "spawn_kind": service("spawn_kind", 0x27DB0, ["_spawn_kind"], ["u32", "u32", "u32", "u16"]),
    "dispatch_local_2a170": service("dispatch_local_2a170", 0x2A170,
        ["_dispatch_local_2a170"], ["u32", "u32", "u32", "u32"]),
    "eng1_129e0": service("eng1_129e0", 0x129E0, ["_eng1_129e0"],
        ["u32", "u32", "u32", "u32", "u32"]),
}


def field_write(actor, offset, kind, value):
    return [actor - A + offset, kind, value]


def case(name, entry, writes=None, responses=None):
    value = {"name": name, "entry": entry, "args": ["$actor"], "returns": [], "pop": 0}
    if writes:
        value["writes"] = writes if isinstance(writes, dict) else {"actor_arena": writes}
    if responses:
        value["responses"] = responses
    return value


cases = []
F = {"19": IDS[0], "a0": IDS[1], "a1": IDS[2], "44": IDS[3], "5a": IDS[4]}

# 019f50: table index and signed category boundaries, clear/consume branches,
# and both null/non-null results from the synthetic allocator hook.
for name, index, category, clear, remaining, spawn in [
    ("angle0-clear", 0, 0, 1, 1, 0),
    ("angle63-consume-to-zero", 63, 1, 0, 5, TARGET),
    ("angle20-consume-positive", 20, 1, 0, 30, 0),
    ("signed-category-minus1", 1, -1, 0, 20, 0),
]:
    writes = {
        "setup_data": [[0, "u16", index], [0x6EFB4 - 0x6EF78, "u8", category & 0xFF]],
        "runtime_globals": [[0x72140 - 0x70D18 + category, "u8", clear]],
        "actor_arena": [[CONTEXT - A + 0x24 + category * 2, "u16", remaining]],
    }
    cases.append(case("019f50/" + name, F["19"], writes,
        {"eng1_native_code_target_002aea0": [{"eax": spawn}]}))

# 01a0f0: null allocation, existing valid/rejected target, and independent
# predicate paths through both service checks.
cases.append(case("01a0f0/new-target", F["a0"], [
    field_write(P, 0x5C, "u32", 0), field_write(P, 0x74, "u16", 0x180),
], {"eng1_native_code_target_002aea0": [{"eax": TARGET}],
    "eng1_29f50": [{"eax": 0}], "dispatch_local_30010": [{"eax": 0}],
    "eng1_native_code_target_002aa30": [{"eax": 0}]}))
cases.append(case("01a0f0/null-target-actions", F["a0"], [
    field_write(P, 0x5C, "u32", 0), field_write(P, 0x74, "u16", 0x180),
], {"eng1_native_code_target_002aea0": [{"eax": 0}],
    "eng1_29f50": [{"eax": 1}], "dispatch_local_30010": [{"eax": 1}],
    "eng1_native_code_target_002aa30": [{"eax": 1}]}))
cases.append(case("01a0f0/valid-existing-target", F["a0"], [
    field_write(P, 0x5C, "u32", TARGET), field_write(TARGET, 0x2E, "u16", 1),
    field_write(TARGET, 0x50, "u32", 0x200),
], {"eng1_29f50": [{"eax": 0}], "dispatch_local_30010": [{"eax": 1}],
    "eng1_native_code_target_002aa30": [{"eax": 1}]}))
cases.append(case("01a0f0/rejected-existing-target", F["a0"], [
    field_write(P, 0x5C, "u32", TARGET), field_write(TARGET, 0x2E, "u16", 0),
    field_write(TARGET, 0x50, "u32", 0),
], {"eng1_29f50": [{"eax": 0}], "dispatch_local_30010": [{"eax": 0}],
    "eng1_native_code_target_002aa30": [{"eax": 0}]}))

# 01a1d0: tick low-bit and WORD subtraction edges; all other fields start with
# typed non-zero seeds so the OR/assignment effects remain observable.
for index, tick, collision_word in [
    ("tick0-zero-collision", 0, 0), ("tick7", 7, 0x10),
    ("tick8", 8, 0xFFFF), ("tick-high-bits", 0xFFFFFFFF, 0x8000),
]:
    cases.append(case("01a1d0/" + index, F["a1"], [
        field_write(CONTEXT, 0x38, "u32", tick),
        field_write(COLLISION, 0x10, "u16", collision_word),
        field_write(P, 0x50, "u32", 0x101), field_write(P, 0x54, "u32", 0x4000),
    ]))

# 01a440: bounded row endpoints, context-byte branch and camera threshold.
for index, row, ctx0, camera, setup_count in [
    ("row0-camera-low", 0, 9, -0x51, 4), ("row1-decrement", 1, 8, -0x4F, 4),
    ("row20-no-decrement", 20, 9, 0x7FFF, 1), ("row63-decrement", 63, 8, 0x7FFF, 3),
]:
    cases.append(case("01a440/" + index, F["44"], {
        "actor_arena": [
            field_write(P, 0x54, "u16", setup_count), field_write(P, 0x36, "u16", setup_count),
            field_write(NORMAL, 0x94, "u8", 0), field_write(CONTEXT, 0x00, "u8", ctx0),
        ],
        "setup_data": [[0, "u16", row]],
        "runtime_globals": [[0, "u32", camera]],
    }))

# 01a5a0: null/regular buffers, spawn success/failure, hit response and the
# stated maximum 20-entry prefixes for all actor/weapon arrays.
cases.append(case("01a5a0/null-entries", F["5a"], [field_write(P, 0x5C, "u32", 0)]))
cases.append(case("01a5a0/unchanged-angle-three", F["5a"], {
    "actor_arena": [field_write(P, 0x5C, "u32", ENTRIES), field_write(P, 0x36, "u16", 3),
                    field_write(P, 0x98, "u16", 3), field_write(P, 0x74, "u16", 0x120),
                    field_write(P, 0x34, "u16", 8)],
    "runtime_globals": [[0x71FD0 - 0x70D18, "u16", 0x120]],
}, {"dispatch_local_2a170": []}))
cases.append(case("01a5a0/spawn-null-hit", F["5a"], {
    "actor_arena": [field_write(P, 0x5C, "u32", ENTRIES), field_write(P, 0x36, "u16", 3),
                    field_write(P, 0x98, "u16", 3), field_write(P, 0x74, "u16", 0x180),
                    field_write(CONTEXT, 0, "u8", 8)],
    "runtime_globals": [[0x71FD0 - 0x70D18, "u16", 0x120]],
}, {"spawn_kind": [{"eax": 0}], "dispatch_local_2a170": [{"eax": 1}]}))
cases.append(case("01a5a0/spawned-trail-wrap", F["5a"], {
    "actor_arena": [field_write(P, 0x5C, "u32", ENTRIES), field_write(P, 0x36, "u16", 2),
                    field_write(P, 0x98, "u16", 2), field_write(P, 0x74, "u16", 0x1A0),
                    field_write(CONTEXT, 0, "u8", 9), field_write(NORMAL, 0x94, "u8", 1)],
    "runtime_globals": [[0x71FD0 - 0x70D18, "u16", 0x120],
                        [0x71FD2 - 0x70D18, "u16", 3]],
}, {"spawn_kind": [{"eax": TRAIL_ACTOR}],
    "dispatch_local_2a170": [{"eax": 0}, {"eax": 1}]}))
cases.append(case("01a5a0/maximum-20-prefix", F["5a"], {
    "actor_arena": [field_write(P, 0x5C, "u32", ENTRIES), field_write(P, 0x36, "u16", 20),
                    field_write(P, 0x98, "u16", 20), field_write(P, 0x74, "u16", 0x120),
                    field_write(P, 0x34, "u16", 20), field_write(P, 0x08, "u32", 0x12340000)],
    "runtime_globals": [[0x71FD0 - 0x70D18, "u16", 0x120]],
}, {"dispatch_local_2a170": [{"eax": 0}] * 20}))

spec = {
    "schema": 1,
    "family": "cmp1-05_actor_pair_animation",
    "scope": (
        "Finite synthetic-domain observable-effect comparison of the five actor-pair animation callbacks. "
        "Native PE instructions and freshly compiled VC5/modern-MSVC contributions run under the existing "
        "Unicorn differential harness. External callees are explicit recording stubs at their native RVAs; "
        "each records ordered arguments and before/after SHA-256 digests for every declared writable region, "
        "then supplies the same seeded register outputs to both implementations. The regions contain bounded "
        "typed actor records, rows [0,84), velocity words [0,64), sine WORDs [0,1024), damage WORDs [0,68), "
        "weapon entry/bounds prefixes [0,20), setup categories [-1,1], and low-index remap results [0,63]. "
        "This proves only the listed finite cases and synthetic backing; callee semantics and real data ownership "
        "are outside this comparison."
    ),
    "functions": IDS,
    "regions": regions,
    "bindings": bindings,
    "stubs": stubs,
    "cases": cases,
    "random_cases": [],
    "constants": {
        "actor": P, "target_actor": TARGET, "normal_actor": NORMAL,
        "collision_actor": COLLISION, "trail_actor": TRAIL_ACTOR,
        "weapon_entries": ENTRIES, "arena": A,
    },
    "instruction_limit": 100000,
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"output": str(OUT), "functions": len(IDS), "cases": len(cases),
                  "region_bytes": sum(int(x["size"], 0) if isinstance(x["size"], str) else x["size"]
                                      for x in regions)}, indent=2))
