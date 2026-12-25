import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fixture_gen


class FixtureGeneratorTests(unittest.TestCase):
    def test_scalar_domains_are_declared_c_widths(self):
        signed = fixture_gen.scalar_domain("int")
        unsigned = fixture_gen.scalar_domain("unsigned short")
        self.assertEqual((signed["min"], signed["max"], signed["bits"]), (-(1 << 31), (1 << 31) - 1, 32))
        self.assertEqual((unsigned["min"], unsigned["max"], unsigned["bits"]), (0, 65535, 16))
        self.assertEqual(fixture_gen.scalar_domain("enum Mode"), None)
        self.assertEqual(fixture_gen.scalar_domain("unsigned long *"), None)

    def test_source_header_struct_layout_and_array_expression(self):
        source = ROOT / "src/eng1/actor_effects_0ef10.c"
        context = fixture_gen._source_context(source, [])
        aliases = fixture_gen._typedef_aliases(list(context.values()))
        layouts = fixture_gen.parse_struct_layouts(list(context.values()), aliases)
        self.assertEqual(layouts["Bounds3D"]["size"], 12)
        self.assertEqual([field["offset"] for field in layouts["Bounds3D"]["fields"]],
                         [0, 2, 4, 6, 8, 10])

    def test_file_scope_globals_keep_braced_initializers_and_callback_layout(self):
        source = """
        typedef void (__cdecl *Callback)(int);
        typedef struct PoolEntry {
            Callback callback;
            unsigned short state;
        } PoolEntry;
        PoolEntry g_pool[2] = {{0}, {0}};
        int *g_links[4] = {0};
        """
        aliases = fixture_gen._typedef_aliases([source])
        layouts = fixture_gen.parse_struct_layouts([source], aliases)
        declarations = fixture_gen.parse_global_declarations([source], aliases, layouts)
        self.assertEqual(layouts["PoolEntry"]["size"], 8)
        self.assertEqual(declarations["g_pool"][0]["size"], 16)
        self.assertEqual(declarations["g_links"][0]["size"], 16)

    def test_enum_return_domain_and_seeded_sequence(self):
        source = "enum Mode { MODE_NEG = -1, MODE_ONE = 1, MODE_NEXT };"
        enum_domains = fixture_gen._enum_domains([source])
        domain = fixture_gen._declared_return_domain("enum Mode", {}, enum_domains)
        self.assertEqual(domain["choices"], [-1, 1, 2])
        self.assertEqual(fixture_gen._seeded_domain_values(domain, 19, 5),
                         fixture_gen._seeded_domain_values(domain, 19, 5))
        self.assertEqual(fixture_gen._seeded_domain_values(domain, 19, 5)[:3], [-1, 1, 2])

    def test_callee_integer_result_used_as_array_index_is_unknown(self):
        self.assertTrue(fixture_gen._call_return_indexes_memory(
            "void entry(void) { int i = next_index(); out[i] = 0; }", "next_index"
        ))
        self.assertTrue(fixture_gen._call_return_indexes_memory(
            "void entry(void) { out[next_index()] = 0; }", "next_index"
        ))
        self.assertFalse(fixture_gen._call_return_indexes_memory(
            "void entry(void) { int value = next_index(); consume(value); }", "next_index"
        ))

    def test_integer_stub_return_sequence_is_flagged_as_type_assumption(self):
        fixture = fixture_gen.generate_fixture("title.066c0", random_count=4)
        assumption = fixture["_fixture_gen"]["assumed_type_domain"][0]
        policy = fixture["stubs"][assumption["callee"]]
        self.assertEqual(assumption["flag"], "assumed_type_domain")
        self.assertEqual(assumption["declared_type"], "int")
        self.assertEqual(len(policy["responses"]), len(assumption["values"]))
        self.assertEqual(policy["default"], policy["responses"][-1])
        self.assertTrue(fixture["_fixture_gen"]["finite_only"])

    def test_global_binding_records_recovery_provenance(self):
        fixture = fixture_gen.generate_fixture("title.05d90", random_count=0)
        provenance = fixture["_fixture_gen"]["binding_provenance"]
        self.assertEqual(len(provenance), 2)
        self.assertTrue(all("recovery.json.link_symbols" in row["sources"] for row in provenance))
        self.assertEqual(sorted(region["size"] for region in fixture["regions"]), [64, 384])

    def test_parser_skips_prototype_and_finds_definition_in_source_unit(self):
        source = ROOT / "src/title/u17cb0.cpp"
        context = fixture_gen._source_context(source, [])
        found = fixture_gen._function_definition(context[source.resolve()], "make_colour")
        self.assertEqual(found["return_type"], "unsigned long")
        self.assertEqual(found["parameters"][0]["kind"], "pointer")

    def test_pointer_alias_variants_are_explicit_and_type_compatible(self):
        fixture = fixture_gen.generate_fixture(
            "eng1.bounds_overlap", compile_relocations=False, random_count=0
        )
        self.assertEqual(fixture["schema"], 1)
        self.assertNotIn("pointer_aliasing", {row["kind"] for row in fixture["unknown_contract"]})
        patterns = fixture["_fixture_gen"]["derived_shape"].get("alias_patterns")
        self.assertEqual(patterns, [[0, 1], [0, 0]])
        self.assertTrue(fixture["_fixture_gen"]["finite_only"])

    def test_scalar_fixture_has_boundary_and_random_cases(self):
        fixture = fixture_gen.generate_fixture(
            "eng1.point_in_box_2a810", compile_relocations=False, random_count=4
        )
        self.assertGreater(len(fixture["cases"]), 0)
        self.assertEqual(len(fixture["random_cases"]), 1)
        self.assertEqual(fixture["regions"][0]["size"], 12)
        self.assertFalse(fixture["_fixture_gen"]["execution_ready"])

    def test_random_case_count_can_meet_followup_evidence_threshold(self):
        fixture = fixture_gen.generate_fixture(
            "eng1.point_in_box_2a810", compile_relocations=False, random_count=32
        )
        self.assertEqual(fixture["random_cases"][0]["count"], 32)

    def test_global_pointer_target_shape_comes_from_decoded_offsets(self):
        row = fixture_gen._find_row("eng3.19100")
        source = (fixture_gen.ROOT / row["source"]).resolve()
        context = fixture_gen._source_context(source, row.get("flags", []))
        texts = list(context.values())
        aliases = fixture_gen._typedef_aliases(texts)
        layouts = fixture_gen.parse_struct_layouts(texts, aliases)
        declarations = fixture_gen.parse_global_declarations(texts, aliases, layouts)
        function = fixture_gen._function_definition(
            context[source], fixture_gen._source_function_name(row["symbol"])
        )
        provenance = [
            {"symbol": "_g_focus", "rva": 0x41d54, "size": 4},
            {"symbol": "_g_eng3_3fb6c", "rva": 0x3fb6c, "size": 4},
        ]
        shapes = fixture_gen._decoded_pointer_shapes(
            row, function, {}, provenance, declarations, layouts, aliases, []
        )
        actor = shapes["global_targets"]["_g_focus"]
        self.assertEqual(actor["type"], "Actor")
        self.assertEqual(actor["declared_size"], 308)
        self.assertEqual({(item["offset"], item["width"]) for item in actor["accesses"]},
                         {(0x4a, 2), (0x54, 4)})
        self.assertIn("original decoded memory operands", actor["basis"])

    def test_global_random_cases_retain_scalar_argument_domains(self):
        fixture = fixture_gen.generate_fixture(
            "eng1.color_rgb_forward_5a30",
            {
                "regions": [{"name": "frame_word", "va": "0x50000000", "size": 2,
                             "kind": "global", "initial": {"fill": 0}}],
                "global_domains": [{"region": "frame_word", "kind": "u16",
                                    "domain": {"min": 0, "max": 65535}}],
            },
            compile_relocations=False, random_count=3,
        )
        random_globals = next(group for group in fixture["random_cases"]
                              if group["name"].startswith("global-random"))
        self.assertEqual(set(random_globals["generate"]), {"arg_0", "arg_1", "arg_2", "input_global_frame_word_0"})

    def test_parse_z3_model_scalar_assignments(self):
        model = fixture_gen.parse_z3_model(
            "[arg_0 = #x00000007, initial_ebx = (_ bv305419896 32), "
            "initial_eflags = 514, input_memory = K(BitVec(32), 0)]"
        )
        self.assertEqual(model["arg_0"], 7)
        self.assertEqual(model["initial_ebx"], 0x12345678)
        self.assertEqual(model["initial_eflags"], 514)
        self.assertNotIn("input_memory", model)

    def test_sat_model_replay_serializes_arguments_and_registers(self):
        contract = {"objects": {"3": {"type": "Bounds3D", "name": "bounds"}}}
        fixture = fixture_gen.replay_sat_model(
            "eng1.point_in_box_2a810",
            {"args": [{}, {}, {}, {}]},
            "[arg_0 = 1, arg_1 = 2, arg_2 = 3, arg_3 = 1342177280, initial_ebx = 9]",
            contract,
            compile_relocations=False,
        )
        self.assertEqual(fixture["cases"][0]["args"], ["$arg_0", "$arg_1", "$arg_2", "$arg_3"])
        self.assertEqual(fixture["cases"][0]["vars"]["arg_3"], 0x50000000)
        self.assertEqual(fixture["cases"][0]["registers"]["ebx"], 9)
        self.assertIn("sat_model_sha256", fixture["_fixture_gen"])

    def test_minimizer_stays_inside_declared_domain_and_preserves_divergence(self):
        fixture = {
            "schema": 1, "functions": ["unit.fn"], "cases": [
                {"name": "failing", "entry": "unit.fn", "args": ["$arg_0"],
                 "vars": {"arg_0": 9}}
            ],
            "_fixture_gen": {"seed": 17, "domains": {"arguments": {
                "arg_0": {"kind": "scalar", "min": 0, "max": 10}
            }}},
        }
        attempted = []

        def replay(candidate):
            value = candidate["cases"][0]["vars"]["arg_0"]
            attempted.append(value)
            return {"first_divergence": {"kind": "return", "case": "failing"}} if value else {
                "first_divergence": None
            }

        minimized = fixture_gen.minimize_fixture(fixture, replay, max_replays=20)
        self.assertEqual(minimized["cases"][0]["vars"]["arg_0"], 1)
        self.assertEqual(minimized["_fixture_gen"]["minimization"]["divergence_kind"], "return")
        self.assertEqual(minimized["_fixture_gen"]["minimization"]["original_seed"], 17)
        self.assertTrue(all(0 <= value <= 10 for value in attempted))

    def test_minimizer_replays_materialized_random_case(self):
        fixture = {
            "schema": 1, "functions": ["unit.fn"], "cases": [], "random_cases": [{"count": 1}],
            "_fixture_gen": {"seed": 21, "domains": {"arguments": {
                "arg_0": {"kind": "scalar", "min": 0, "max": 10}
            }}},
        }
        expanded = {"name": "random-p0-0", "entry": "unit.fn", "args": ["$arg_0"],
                    "vars": {"arg_0": 9}}

        def replay(candidate):
            case = candidate["cases"][0] if candidate.get("cases") else expanded
            return {"first_divergence": {"kind": "returns", "case": case["name"]},
                    "cases": [{"case": case["name"], "inputs": case}]}

        minimized = fixture_gen.minimize_fixture(fixture, replay, max_replays=20)
        self.assertEqual(len(minimized["cases"]), 1)
        self.assertEqual(minimized["cases"][0]["name"], "random-p0-0")
        self.assertEqual(minimized["random_cases"], [])
        self.assertEqual(minimized["cases"][0]["vars"]["arg_0"], 0)


if __name__ == "__main__":
    unittest.main()
