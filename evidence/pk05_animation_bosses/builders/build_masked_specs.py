"""Build explicit synthetic-domain fixtures for the cmp1-05/09 masked rows."""
import json
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "recovery.json").is_file())
LANE = ROOT / "evidence/pk05_animation_bosses"
OUT = LANE / "order2/fixtures"
OVERRIDE = LANE / "fixture_src"
BASE = 0x10000000
ARENA = 0x50010000
POISON = {"eax": 0, "ecx": 0xDEADBEEF, "edx": 0xCAFEBABE}


def region(name, address=None, rva=None, size=1, writable=True):
    value = {"name": name, "size": size, "kind": "buffer" if address is not None else "global",
             "initial": {"fill": 0}, "writable": writable, "writes": []}
    if address is not None:
        value["va"] = hex(address)
    else:
        value["rva"] = hex(rva)
    return value


def put(regions, name, offset, kind, value):
    next(r for r in regions if r["name"] == name)["writes"].append([offset, kind, value])


def data_binding(bindings, symbol, rva):
    bindings[symbol] = hex(BASE + rva)


def stub(name, rva, symbol, args, default=None, *, stack_scratch=None, stack_inputs=None):
    value = {"rva": hex(rva), "symbols": [symbol] if symbol else [], "args": args,
             "observe": [], "observe_sha256": True,
             "default": dict(default if default is not None else POISON)}
    if stack_scratch:
        value["stack_scratch"] = stack_scratch
    if stack_inputs:
        value["stack_scratch_inputs"] = stack_inputs
    return name, value


def make_case(name, entry, args, *, writes=None, responses=None, returns=()):
    value = {"name": name, "entry": entry, "args": args, "returns": list(returns), "pop": 0}
    if writes:
        value["writes"] = writes
    if responses:
        value["responses"] = responses
    return value


def finish(function_id, stem, regions, bindings, stubs, cases, scope, constants=None):
    names = [r["name"] for r in regions]
    for _, policy in stubs:
        policy["observe"] = names
    value = {"schema": 1, "family": "cmp1_masked_" + stem, "scope": scope,
             "functions": [function_id], "regions": regions, "bindings": bindings,
             "stubs": dict(stubs), "cases": cases, "random_cases": [],
             "constants": constants or {}, "instruction_limit": 100000}
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (stem + ".json")
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


def actor_pair_specs():
    actor = region("actor_arena", ARENA, size=0x8000)
    globals_ = region("setup_globals", rva=0x72018, size=0x180)
    regions = [actor, globals_]
    ids = {
        "init_pair": "eng1.native_code_target_001a220",
        "init_single": "eng1.native_code_target_001a3e0",
        "unlink_pair": "eng1.native_code_target_001a410",
        "assign_sprite": "eng1.native_code_target_01a950",
    }
    arena_actor = ARENA + 0x1000
    arena_other = ARENA + 0x2000
    arena_entries = ARENA + 0x3000

    # 0x1a220: two live global actor roots, initialization paths, then two
    # calls to the neighboring helper, all replaced by recording hooks.
    bindings = {}
    for symbol, rva in [("_g_eng1_setup_pointer_72018", 0x72018),
                        ("_g_eng1_setup_pointer_72164", 0x72164)]:
        data_binding(bindings, symbol, rva)
    put(regions, "setup_globals", 0, "u32", arena_actor)
    put(regions, "setup_globals", 0x72164 - 0x72018, "u32", arena_other)
    init_stubs = [stub("initialize_middle_actor", 0x27A50, "_initialize_middle_actor", ["u32"]),
                  stub("eng1_native_code_target_01a2b0", 0x1A2B0,
                       "_eng1_native_code_target_01a2b0", ["u32"])]
    cases = [
        make_case("1a220/initialize-both", ids["init_pair"], [], writes={"actor_arena": [
            [0x1000 + 0x2E, "u16", 0], [0x2000 + 0x2E, "u16", 0]]}),
        make_case("1a220/reuse-initialized", ids["init_pair"], [], writes={"actor_arena": [
            [0x1000 + 0x2E, "u16", 0x4006], [0x2000 + 0x2E, "u16", 0x4006]]}),
    ]
    finish(ids["init_pair"], "masked_001a220", regions, bindings, init_stubs, cases,
           "Finite actor-pair domain with two 0x138-byte actor records and the exact setup-pointer cells at RVAs 0x72018 and 0x72164. Every direct callee, including the same-unit 0x1a2b0 helper, is a recording hook with seeded register outputs. Cases cover the zero-state initialization path and the already-initialized path; claims are limited to these two states and records.",
           {"actor_a": arena_actor, "actor_b": arena_other})

    # 0x1a3e0: state zero/nonzero; 0x1a440 remains a recorded boundary.
    bindings = {}
    data_binding(bindings, "_g_eng1_setup_pointer_72020", 0x72020)
    put(regions, "setup_globals", 0x72020 - 0x72018, "u32", arena_actor)
    stubs = [stub("initialize_middle_actor", 0x27A50, "_initialize_middle_actor", ["u32"]),
             stub("eng1_native_code_target_01a440", 0x1A440,
                  "_eng1_native_code_target_01a440", ["u32"])]
    cases = [make_case("1a3e0/initialize-state-zero", ids["init_single"], [],
                       writes={"actor_arena": [[0x1000 + 0x2E, "u16", 0]]}),
             make_case("1a3e0/reuse-nonzero-state", ids["init_single"], [],
                       writes={"actor_arena": [[0x1000 + 0x2E, "u16", 0x4001]]})]
    finish(ids["init_single"], "masked_001a3e0", regions, bindings, stubs, cases,
           "Finite one-actor domain with a pointer cell at RVA 0x72020. Initialization and 0x1a440 are recording hooks. Cases cover state zero and nonzero; the callee bodies are separately owned.",
           {"actor": arena_actor})

    # 0x1a410: unlink and effect-ID unlink hooks are both recorded.
    bindings = {}
    data_binding(bindings, "_g_eng1_setup_pointer_72020", 0x72020)
    data_binding(bindings, "_g_native_pointer_7217c", 0x7217C)
    put(regions, "setup_globals", 0x72020 - 0x72018, "u32", arena_actor)
    put(regions, "setup_globals", 0x7217C - 0x72018, "u32", arena_other)
    stubs = [stub("remove_actor_variant", 0x27860, "_remove_actor_variant", ["u32"]),
             stub("RemoveFxIdLinks_7f8e", 0x7F8E, "_RemoveFxIdLinks_7f8e", ["u32", "u32"])]
    cases = [make_case("1a410/no-unlink-state-zero", ids["unlink_pair"], [],
                       writes={"actor_arena": [[0x1000 + 0x2E, "u16", 0]]}),
             make_case("1a410/unlink-nonzero-state", ids["unlink_pair"], [],
                       writes={"actor_arena": [[0x1000 + 0x2E, "u16", 1]]})]
    finish(ids["unlink_pair"], "masked_001a410", regions, bindings, stubs, cases,
           "Finite one-actor/two-pointer domain with setup actor cell at RVA 0x72020 and owner cell at 0x7217c. Both external unlink operations are recording hooks. Cases cover zero and nonzero actor state.",
           {"actor": arena_actor, "owner": arena_other})

    # 0x1a950: interpreter and release are hooks; entry writes stay observable.
    bindings = {}
    stubs = [stub("eng1_interpret_word_stream", 0x28820, "_eng1_interpret_word_stream", ["u32"]),
             stub("release_actor", 0x27E20, "_release_actor", ["u32"])]
    entries = [[0x3000 + i * 16 + 6, "u16", 0x100 + i] for i in range(4)]
    cases = [make_case("1a950/write-four-entry-sprites", ids["assign_sprite"], ["$actor"],
                       writes={"actor_arena": [[0x1000 + 0x5C, "u32", arena_entries],
                                                [0x1000 + 0x34, "u16", 9],
                                                [0x1000 + 0x36, "u16", 4], *entries]},
                       returns=[]),
             make_case("1a950/release-null-entry-list", ids["assign_sprite"], ["$actor"],
                       writes={"actor_arena": [[0x1000 + 0x5C, "u32", 0],
                                                [0x1000 + 0x34, "u16", 0],
                                                [0x1000 + 0x36, "u16", 0]]})]
    finish(ids["assign_sprite"], "masked_01a950", regions, bindings, stubs, cases,
           "Finite 0x8000-byte synthetic actor/entry arena with a four-record, 16-byte entry prefix. Word-stream interpretation and release are recording hooks. Cases cover four alternating sprite assignments and the null-entry release path.",
           {"actor": arena_actor, "entries": arena_entries})


def boss_specs():
    # 0x23a50: cluster initialization and optional child mutation.
    actor = region("actor_arena", ARENA, size=0x8000)
    owner_ptr = region("frame_owner_pointer", rva=0x72860, size=4)
    boss_count = region("cluster_boss_count", rva=0x6FDE8, size=4)
    program = region("cluster_program_58d98", rva=0x58D98, size=4, writable=False)
    regions = [actor, owner_ptr, boss_count, program]
    bindings = {}
    data_binding(bindings, "_g_frame_owner_72860", 0x72860)
    data_binding(bindings, "_g_cluster_program_58d98", 0x58D98)
    data_binding(bindings, "_g_cluster_bosses_6fde8", 0x6FDE8)
    a, owner, child = ARENA + 0x1000, ARENA + 0x2000, ARENA + 0x3000
    put(regions, "frame_owner_pointer", 0, "u32", owner)
    put(regions, "cluster_boss_count", 0, "u32", 2)
    stubs = [stub("action_spawn_27d40", 0x27D40, "_action_spawn_27d40", ["u32", "u32"])]
    cases = [
        make_case("23a50/no-child-owner-left", "eng1.native_code_target_023a50", ["$actor"], writes={
            "actor_arena": [[0x1000, "u32", 0x00100000], [0x2000, "u32", 0x00200000],
                            [0x2008, "u32", 0x00300000], [0x2000 + 0xA8, "u32", 0],
                            [0x1000 + 0x60, "u32", 0]]}),
        make_case("23a50/child-mutation-and-high-velocity", "eng1.native_code_target_023a50", ["$actor"], writes={
            "actor_arena": [[0x1000, "u32", 0x00300000], [0x2000, "u32", 0x00100000],
                            [0x2008, "u32", 0x00400000], [0x2000 + 0xA8, "u32", 0x00010000],
                            [0x1000 + 0x60, "u32", child], [0x3000 + 0x54, "u32", 0x10],
                            [0x3000 + 0x50, "u32", 0x20], [0x3000 + 0x4A, "u16", 1],
                            [0x3000 + 0x34, "u16", 2]]}),
    ]
    finish("eng1.native_code_target_023a50", "boss_023a50", regions, bindings, stubs, cases,
           "Finite domain with three 0x134-byte cluster records, the frame-owner pointer at RVA 0x72860, a synthetic boss counter at 0x6fde8, and a one-cell program identity at 0x58d98. Spawn is a seeded recording hook. Cases cover both owner-x orderings, the high-word velocity range branch, and null/non-null child mutation.",
           {"actor": a, "owner": owner, "child": child})

    # Shared 0x23b30 actor and globals. Program identities remain at original
    # symbol RVAs, while the declared array bytes are synthetic and bounded.
    regions = [region("actor_arena", ARENA, size=0x8000),
               region("cluster_program_prefix", rva=0x58D78, size=0x3D0),
               region("cluster_counters", rva=0x6FDE8, size=0x74),
               region("boss_globals", rva=0x72014, size=0x180),
               region("frame_owner_pointer", rva=0x72860, size=4),
               region("security_cookie", address=0x52000000, size=4)]
    bindings = {}
    for name, rva in [("_g_frame_owner_72860", 0x72860), ("_g_cluster_bosses_6fde8", 0x6FDE8),
                      ("_g_cluster_count_6fe20", 0x6FE20), ("_g_cluster_last_6fe58", 0x6FE58),
                      ("_eng1_sim_state_72110", 0x72110), ("_g_native_word_72168", 0x72168),
                      ("_g_eng1_setup_dword_72014", 0x72014), ("_g_collision_context", 0x7217C)]:
        data_binding(bindings, name, rva)
    program_symbols = [("_g_cluster_program_58d78", 0x58D78), ("_g_cluster_program_58d88", 0x58D88),
                       ("_g_cluster_program_58d98", 0x58D98), ("_g_cluster_program_58e68", 0x58E68),
                       ("_g_cluster_program_58eb8", 0x58EB8), ("_g_cluster_program_58ef8", 0x58EF8),
                       ("_g_cluster_program_58f18", 0x58F18), ("_g_cluster_program_58f80", 0x58F80),
                       ("_g_cluster_program_58f98", 0x58F98), ("_g_cluster_program_59008", 0x59008),
                       ("_g_cluster_program_59078", 0x59078), ("_g_cluster_program_590d0", 0x590D0),
                       ("_g_cluster_program_59140", 0x59140)]
    for symbol, rva in program_symbols:
        data_binding(bindings, symbol, rva)
        off = rva - 0x58D78
        put(regions, "cluster_program_prefix", off, "u32", 5)
        put(regions, "cluster_program_prefix", off + 4, "u32", 2)
    bindings["___security_cookie"] = hex(0x52000000)
    put(regions, "security_cookie", 0, "u32", 449396562)
    a, owner, collision = ARENA + 0x1000, ARENA + 0x2000, ARENA + 0x4000
    put(regions, "frame_owner_pointer", 0, "u32", owner)
    put(regions, "cluster_counters", 0, "u32", 2)
    put(regions, "cluster_counters", 0x6FE20 - 0x6FDE8, "u32", 2)
    put(regions, "cluster_counters", 0x6FE58 - 0x6FDE8, "u32", 1)
    put(regions, "boss_globals", 0x72110 - 0x72014, "u32", 0)
    put(regions, "boss_globals", 0x72168 - 0x72014, "u16", 0)
    put(regions, "boss_globals", 0x72014 - 0x72014, "u32", 0)
    put(regions, "boss_globals", 0x7217C - 0x72014, "u32", collision)
    put(regions, "actor_arena", 0x4000 + 0x78, "u16", 0)
    put(regions, "actor_arena", 0x4000 + 0x7A, "u16", 0)
    put(regions, "actor_arena", 0x4000 + 0x7C, "u16", 0)
    put(regions, "actor_arena", 0x4000 + 0x7E, "u16", 10)
    put(regions, "actor_arena", 0x4000 + 0x80, "u16", 10)
    put(regions, "actor_arena", 0x4000 + 0x82, "u16", 10)
    stubs = [
        stub("wrapped_delta", 0x217E0, "_wrapped_delta", ["u32", "u32"]),
        stub("LinkedSoundFx_6da0", 0x6DA0, "_LinkedSoundFx_6da0", ["u32", "u32"]),
        stub("random_limit", 0x2C460, "_random_limit", ["u32"]),
        stub("actor_bounds_2a880", 0x2A880, "_actor_bounds_2a880", ["u32", "u32", "u32"],
             {"eax": 1, "ecx": 0xDEADBEEF, "edx": 0xCAFEBABE,
              "writes": [[{"arg": 1}, 0, "u16", 0], [{"arg": 1}, 2, "u16", 0],
                         [{"arg": 1}, 4, "u16", 0], [{"arg": 1}, 6, "u16", 10],
                         [{"arg": 1}, 8, "u16", 10], [{"arg": 1}, 10, "u16", 10]]},
             stack_scratch={"1": 12}),
        stub("overlap_wrapped_bounds", 0x201B0, "_overlap_wrapped_bounds", ["u32", "u32"],
             {"eax": 1, "ecx": 0xDEADBEEF, "edx": 0xCAFEBABE},
             stack_scratch={"1": 12}, stack_inputs=["1"]),
        stub("eng1_native_code_target_00266a0", 0x266A0, "_eng1_native_code_target_00266a0",
             ["u32", "u32", "u32"]),
        stub("eng1_20250", 0x20250, "_eng1_20250", ["u32"]),
        stub("eng1_19b40", 0x19B40, "_eng1_19b40", ["u32"]),
        stub("eng1_1aba0", 0x1ABA0, "_eng1_1aba0", []),
        stub("eng1_30290", 0x30290, "_eng1_30290", ["u32", "u32"]),
        stub("title_0c4d0", 0x2C4C0, "_title_0c4d0", ["u32"]),
        stub("eng1_24090", 0x24090, "_eng1_24090", []),
        stub("eng1_131c0", 0x131C0, "_eng1_131c0", ["u32", "u32", "u32", "u32"]),
        stub("eng1_24120", 0x24120, "_eng1_24120", ["u32"]),
        stub("remove_actor", 0x27260, "_remove_actor", ["u32"]),
    ]
    stubs.append(("security", {"va": "0x50020000", "symbols": ["@__security_check_cookie@4"],
                                "args": ["ecx"], "compiler_runtime": "msvc_security_cookie",
                                "cookie": "0x52000000", "observe": [], "observe_sha256": True}))
    script = BASE + 0x58F18
    cases = [
        make_case("23b30/active-program-motion-and-bounds", "eng1.native_code_target_023b30", ["$actor"],
                  writes={"actor_arena": [[0x1000, "u32", 0x00100000],
                                           [0x2000, "u32", 0x00100000],
                                           [0x1000 + 0x94, "u8", 1], [0x1000 + 0x3C, "u16", 100],
                                           [0x1000 + 0x2A, "u16", 1], [0x1000 + 0x30, "u16", 2],
                                           [0x1000 + 0xE8, "u8", 5], [0x1000 + 0xEA, "u16", 4],
                                           [0x1000 + 0x64, "u32", script], [0x1000 + 0x10C, "u32", script]]}),
        make_case("23b30/turn-to-owner-and-fetch-delay", "eng1.native_code_target_023b30", ["$actor"],
                  writes={"actor_arena": [[0x1000, "u32", 0x00010000], [0x2000, "u32", 0x00020000],
                                           [0x1000 + 0x94, "u8", 1], [0x1000 + 0x3C, "u16", 0],
                                           [0x1000 + 0x2A, "u16", 0], [0x1000 + 0x30, "u16", 0],
                                           [0x1000 + 0xE8, "u8", 5], [0x1000 + 0xEA, "u16", 4],
                                           [0x1000 + 0x64, "u32", BASE + 0x58F18],
                                           [0x1000 + 0x10C, "u32", BASE + 0x58F18]]},
                  responses={"wrapped_delta": [{"eax": -1}]}),
        make_case("23b30/lifetime-hit-and-death-cleanup", "eng1.native_code_target_023b30", ["$actor"],
                  writes={"actor_arena": [[0x1000, "u32", 0x00100000], [0x2000, "u32", 0x00100000],
                                           [0x1000 + 0x94, "u8", 1], [0x1000 + 0x3C, "u16", 100],
                                           [0x1000 + 0x2A, "u16", 1], [0x1000 + 0x30, "u16", 2],
                                           [0x1000 + 0xE8, "u8", 5], [0x1000 + 0xEA, "u16", 0],
                                           [0x1000 + 0x64, "u32", script], [0x1000 + 0x10C, "u32", script]]}),
    ]
    finish("eng1.native_code_target_023b30", "boss_023b30", regions, bindings, stubs, cases,
           "Finite synthetic domain: one 0x134-byte cluster actor, owner and collision records; bounded program prefixes at original program RVAs 0x58d78..0x59140; three counter cells; and setup/owner globals. Every direct external call, including same-unit 0x24090 and 0x24120, is replaced by a recording hook. The cases cover active animation/movement and bounds, direction/program transition with a seeded script delay, and the lifetime/death cleanup path. Script opcodes and all hook results are explicitly seeded; claims stop at these cases and prefixes.",
           {"actor": ARENA + 0x1000, "owner": ARENA + 0x2000, "collision": ARENA + 0x4000})

    # 0x24090: script cursor cells and bounded synthetic word stream.
    regions = [region("script_prefix", ARENA, size=0x2000),
               region("script_pointers", rva=0x6FCF4, size=8),
               region("script_random_bounds", rva=0x6FE34, size=8)]
    bindings = {}
    for symbol, rva in [("_g_script_cursor_6fcf4", 0x6FCF4), ("_g_script_start_6fcf8", 0x6FCF8),
                        ("_g_script_low_6fe34", 0x6FE34), ("_g_script_high_6fe38", 0x6FE38)]:
        data_binding(bindings, symbol, rva)
    start_a, start_b = ARENA + 0x1000, ARENA + 0x1200
    stubs = [stub("random_limit", 0x2C460, "_random_limit", ["u32"])]
    cases = [
        make_case("24090/ordinary-op-accepted", "eng1.24090", [],
                  writes={"script_prefix": [[0x1000, "u32", 7]],
                          "script_pointers": [[0, "u32", start_a], [4, "u32", start_a]],
                          "script_random_bounds": [[0, "u32", 0], [4, "u32", 0]]},
                  returns=["eax:u32"]),
        make_case("24090/zero-op-loads-range", "eng1.24090", [],
                  writes={"script_prefix": [[0x1000, "u32", 0], [0x1004, "u32", 2],
                                            [0x1008, "u32", 4], [0x100C, "u32", 9]],
                          "script_pointers": [[0, "u32", start_a], [4, "u32", start_a]],
                          "script_random_bounds": [[0, "u32", 0], [4, "u32", 0]]},
                  responses={"random_limit": [{"eax": 2}]}, returns=["eax:u32"]),
        make_case("24090/negative-op-rewinds-to-start", "eng1.24090", [],
                  writes={"script_prefix": [[0x1000, "u32", 0xFFFFFFFF],
                                            [0x1200, "u32", 8]],
                          "script_pointers": [[0, "u32", start_a], [4, "u32", start_b]],
                          "script_random_bounds": [[0, "u32", 0], [4, "u32", 0]]},
                  returns=["eax:u32"]),
        make_case("24090/random-range-rejects-and-restores-cursor", "eng1.24090", [],
                  writes={"script_prefix": [[0x1000, "u32", 9]],
                          "script_pointers": [[0, "u32", start_a], [4, "u32", start_a]],
                          "script_random_bounds": [[0, "u32", 10], [4, "u32", 20]]},
                  responses={"random_limit": [{"eax": 9}]}, returns=["eax:u32"]),
    ]
    finish("eng1.24090", "boss_24090", regions, bindings, stubs, cases,
           "Finite script-reader domain with a 0x2000-byte synthetic word buffer, separate cursor/start pointer cells at RVAs 0x6fcf4/0x6fcf8, and low/high cells at 0x6fe34/0x6fe38. Random-limit is a seeded recording hook. Cases exercise ordinary acceptance, opcode-zero bound loading, negative-op rewind, and random rejection with cursor restoration.",
           {"script_a": start_a, "script_b": start_b})

    # 0x24320: actor rollback, state-8 vertical adjustment and threshold paths.
    regions = [region("actor_arena", ARENA, size=0x10000),
               region("boss_state", rva=0x6FFDA, size=2),
               region("native_word_70832", rva=0x70832, size=2),
               region("engine_globals", rva=0x70F20, size=0x1000),
               region("setup_globals", rva=0x72012, size=0x200)]
    bindings = {}
    bind_list = [("_g_engine_interface", 0x70F20), ("_g_configuration_dword_713bc", 0x713BC),
                 ("_g_actor_pipeline_storage_71440", 0x71440), ("_g_boss_71e28", 0x71E28),
                 ("_g_boss_state_6ffda", 0x6FFDA), ("_g_native_word_70832", 0x70832),
                 ("_g_eng1_setup_word_72012", 0x72012), ("_g_eng1_setup_dword_7201c", 0x7201C),
                 ("_g_native_word_72168", 0x72168), ("_g_collision_context", 0x7217C),
                 ("_g_boss_threshold_72184", 0x72184), ("_g_eng1_setup_dword_72188", 0x72188)]
    for symbol, rva in bind_list:
        data_binding(bindings, symbol, rva)
    actor_a, collision, context, config = ARENA + 0x1000, ARENA + 0x3000, ARENA + 0x5000, ARENA + 0x6000
    put(regions, "engine_globals", 0x70F24 - 0x70F20, "u32", context)
    put(regions, "engine_globals", 0x713BC - 0x70F20, "u32", config)
    put(regions, "engine_globals", 0x71E28 - 0x70F20, "u32", actor_a)
    put(regions, "setup_globals", 0x7217C - 0x72012, "u32", collision)
    # The complete bounded writable backing is observed at every call boundary.
    stubs = [stub("eng1_interpret_signed_pairs", 0x283E0, "_eng1_interpret_signed_pairs", ["u32"]),
             stub("eng1_29c20", 0x29C20, "_eng1_29c20", ["u32"]),
             stub("eng1_24c60", 0x24C60, "_eng1_24c60", ["u32"]),
             stub("eng1_26d50", 0x26D50, "_eng1_26d50", ["u32"], {"eax": 1, "ecx": 0xDEADBEEF, "edx": 0xCAFEBABE}),
             stub("select_frame", 0x292F0, "_select_frame", ["u32", "u32"]),
             stub("eng1_2a710", 0x2A710, "_eng1_2a710", ["u32", "u32"]),
             stub("eng1_native_code_target_00266a0", 0x266A0, "_eng1_native_code_target_00266a0", ["u32", "u32", "u32"]),
             stub("eng1_2a660", 0x2A660, "_eng1_2a660", ["u32", "u32"]),
             stub("eng1_20000", 0x20000, "_eng1_20000", ["u32"]),
             stub("remove_actor", 0x27260, "_remove_actor", ["u32"])]
    common = [[0x1000, "u32", 0x100000], [0x1004, "u32", 0x200000], [0x1008, "u32", 0x300000],
              [0x1000 + 0x9C, "u32", 0x111000], [0x1000 + 0xA0, "u32", 0x222000],
              [0x1000 + 0xA4, "u32", 0x333000], [0x3000 + 0x78, "u16", 1],
              [0x3000 + 0x7A, "u16", 2], [0x3000 + 0x7C, "u16", 3],
              [0x3000 + 0x7E, "u16", 4], [0x3000 + 0x80, "u16", 5], [0x3000 + 0x82, "u16", 6]]
    config_values = [[0x6000 + i * 2, "u16", 0] for i in range(64)]
    cases = [
        make_case("24320/state-eight-rollback", "eng1.24320", ["$actor"], writes={
            "actor_arena": [*common, [0x1000 + 0x2A, "u16", 8], [0x1000 + 8, "u32", 0x400000]],
            "setup_globals": [[0x72188 - 0x72012, "u32", 0], [0x72012 - 0x72012, "u16", 0]],
            "engine_globals": [[0x71A18 - 0x70F20, "u32", 0], [0x713BC - 0x70F20, "u32", config]],
            "actor_arena": [*common, [0x1000 + 0x2A, "u16", 8], [0x1000 + 8, "u32", 0x400000],
                            *config_values]}),
        make_case("24320/boss-threshold-select-1d", "eng1.24320", ["$actor"], writes={
            "actor_arena": [*common, [0x1000 + 0x2A, "u16", 3], [0x1000 + 0xEE, "u16", 3],
                            [0x5000 + 0x0E, "u8", 2], *config_values],
            "setup_globals": [[0x72188 - 0x72012, "u32", 1], [0x72012 - 0x72012, "u16", 0x20],
                              [0x72168 - 0x72012, "u16", 0], [0x72184 - 0x72012, "u32", 0]],
            "engine_globals": [[0x70F24 - 0x70F20, "u32", context],
                                [0x713BC - 0x70F20, "u32", config],
                                [0x71E28 - 0x70F20, "u32", actor_a], [0x71A18 - 0x70F20, "u32", 0]],
            "native_word_70832": [[0, "u16", 0]]})
    ]
    finish("eng1.24320", "boss_24320", regions, bindings, stubs, cases,
           "Finite domain with a 0x130-byte actor, collision/context prefixes, 64 synthetic configuration WORDs, and declared boss/global cells. All 11 direct external calls are recording hooks. Cases cover state-8 rollback and the enabled hit-threshold/selection path under seeded callback results. The health byte and global capacities are explicitly bounded.",
           {"actor": actor_a, "collision": collision, "context": context, "configuration_words": config})

    # 0x24780: state update, boss-follow offset callback, unlink and release.
    regions = [region("actor_arena", ARENA, size=0x8000),
               region("pipeline_counters", rva=0x6FEC4, size=0x124),
               region("pipeline_storage", rva=0x71440, size=0x8C0),
               region("boss_pointer", rva=0x71E28, size=4),
               region("collision_pointer", rva=0x7217C, size=4)]
    bindings = {}
    for symbol, rva in [("_g_pipeline_word_6fec4", 0x6FEC4), ("_g_boss_drop_count_6ffe4", 0x6FFE4),
                        ("_g_actor_pipeline_storage_71440", 0x71440), ("_g_boss_71e28", 0x71E28),
                        ("_g_collision_context", 0x7217C)]:
        data_binding(bindings, symbol, rva)
    p, boss, collision = ARENA + 0x1000, ARENA + 0x2000, ARENA + 0x3000
    put(regions, "pipeline_counters", 0, "u16", 0)
    put(regions, "pipeline_counters", 0x6FFE4 - 0x6FEC4, "u16", 0)
    put(regions, "pipeline_storage", 0x5D8, "u32", 0)
    put(regions, "boss_pointer", 0, "u32", boss)
    put(regions, "collision_pointer", 0, "u32", collision)
    stubs = [stub("eng1_2bd20", 0x2BD20, "_eng1_2bd20", ["u32"]),
             stub("eng1_24980", 0x24980, "_eng1_24980", ["u32"]),
             stub("remove_actor", 0x27260, "_remove_actor", ["u32"]),
             stub("title_18600", 0x31000, "_title_18600", ["u32", "u32"],
                  {"eax": 0, "ecx": 0xDEADBEEF, "edx": 0xCAFEBABE,
                   "writes": [[{"arg": 1}, 0, "u16", 4], [{"arg": 1}, 2, "u16", -3]]},
                  stack_scratch={"1": 4}),
             stub("unlink_12c", 0x294B0, "_unlink_12c", ["u32"]),
             stub("eng1_2a710", 0x2A710, "_eng1_2a710", ["u32", "u32"]),
             stub("eng1_131c0", 0x131C0, "_eng1_131c0", ["u32", "u32", "u32", "u32"]),
             stub("eng1_native_code_target_00266a0", 0x266A0, "_eng1_native_code_target_00266a0", ["u32", "u32", "u32"]),
             stub("eng1_native_code_target_002aa30", 0x2AA30, "_eng1_native_code_target_002aa30", ["u32", "u32", "u32"])]
    common = [[0x1000, "u32", 0x111000], [0x1004, "u32", 0x222000], [0x1008, "u32", 0x333000],
              [0x3000 + 0x78, "u16", 0], [0x3000 + 0x7A, "u16", 0], [0x3000 + 0x7C, "u16", 0],
              [0x3000 + 0x7E, "u16", 10], [0x3000 + 0x80, "u16", 10], [0x3000 + 0x82, "u16", 10]]
    cases = [
        make_case("24780/active-state-angle", "eng1.24780", ["$actor"], writes={
            "actor_arena": [*common, [0x1000 + 0x2A, "u16", 2], [0x1000 + 0x70, "u16", 0x100],
                            [0x2000 + 0x2A, "u16", 2]],
            "pipeline_counters": [[0, "u16", 0], [0x6FFE4 - 0x6FEC4, "u16", 0]],
            "pipeline_storage": [[0x5D8, "u32", 0]]}),
        make_case("24780/follow-boss-offset", "eng1.24780", ["$actor"], writes={
            "actor_arena": [*common, [0x1000 + 0x2A, "u16", 0], [0x1000 + 0x12C, "u32", 1],
                            [0x2000 + 0x2A, "u16", 2], [0x2000, "u32", 0x500000],
                            [0x2000 + 4, "u32", 0x600000], [0x2000 + 0x94, "u8", 0xFF]]}),
        make_case("24780/boss-state-six-unlink", "eng1.24780", ["$actor"], writes={
            "actor_arena": [*common, [0x1000 + 0x2A, "u16", 0], [0x1000 + 0x12C, "u32", 1],
                            [0x1000 + 0xCC, "u32", 0x100000], [0x2000 + 0x2A, "u16", 6],
                            [0x2000 + 0xAC, "u32", 0x600000]]}),
        make_case("24780/zero-marker-release", "eng1.24780", ["$actor"], writes={
            "actor_arena": [*common, [0x1000 + 0x2A, "u16", 0], [0x1000 + 0x12C, "u32", 0],
                            [0x2000 + 0x2A, "u16", 2]]})
    ]
    finish("eng1.24780", "boss_24780", regions, bindings, stubs, cases,
           "Finite domain with actor, boss and collision prefixes, pipeline/drop counters, the 0x8c0-byte actor-pipeline backing, and pointer cells. Every external callee is a recording hook, including same-unit 0x24980. Cases cover active angle update, boss-follow callback output through a four-byte stack scratch record, boss-state-six unlink, and zero-marker release.",
           {"actor": p, "boss": boss, "collision": collision})


def make_modern_overrides():
    OVERRIDE.mkdir(parents=True, exist_ok=True)
    actor_src = (ROOT / "src/eng1/actor_pair_animation.c").read_text(encoding="utf-8")
    actor_src = actor_src.replace("void eng1_native_code_target_01a2b0(PairActor *p)",
                                  "__declspec(noinline) void eng1_native_code_target_01a2b0(PairActor *p)")
    actor_src = actor_src.replace("void __cdecl eng1_native_code_target_01a440(PairActor *p)",
                                  "__declspec(noinline) void __cdecl eng1_native_code_target_01a440(PairActor *p)")
    # Keep 0x1a440 as a true boundary in the 0x1a3e0 fixture. This is a
    # fixture-only exclusion of the callee body; the existing prototype remains
    # and the target call is satisfied by its seeded recording hook.
    actor_src = actor_src.replace("void eng1_native_code_target_01a440(PairActor *p)\n{",
                                  "#if 0 /* fixture: 0x1a440 is an explicit recording hook */\n"
                                  "void eng1_native_code_target_01a440(PairActor *p)\n{")
    actor_src = actor_src.replace("void eng1_native_code_target_01a5a0(PairActor *p)",
                                  "#endif\nvoid eng1_native_code_target_01a5a0(PairActor *p)")
    (OVERRIDE / "actor_pair_animation_modern.c").write_text(actor_src, encoding="utf-8", newline="\n")
    boss_src = (ROOT / "src/eng1/boss_unit_24090.c").read_text(encoding="utf-8")
    for old, new in [("long eng1_24090(void)", "__declspec(noinline) long eng1_24090(void)"),
                     ("void eng1_24120(Actor *p)", "__declspec(noinline) void eng1_24120(Actor *p)"),
                     ("void eng1_24980(Actor *p)", "__declspec(noinline) void eng1_24980(Actor *p)")]:
        boss_src = boss_src.replace(old, new)
    (OVERRIDE / "boss_unit_24090_modern.c").write_text(boss_src, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    actor_pair_specs()
    boss_specs()
    make_modern_overrides()
    print(json.dumps({"fixtures": sorted(p.name for p in OUT.glob("*.json")),
                      "overrides": sorted(p.name for p in OVERRIDE.glob("*_modern.c"))}, indent=2))
