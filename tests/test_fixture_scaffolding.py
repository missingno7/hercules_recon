import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fixture_scaffolding as scaffolding
import differential as d
import fixture_gen


class ScaffoldingTests(unittest.TestCase):
    def spec(self):
        return {"data_providers": [{"name": "prefix", "rva": "0x71370", "type": "u32", "count": 4,
                "initial": {"seed": 19}, "symbols": ["_g_title_object_normal_callbacks"],
                "domain": "four writable synthetic DWORD cells"}],
                "recording_hooks": {"allocator": {"rva": "0x1234", "args": ["u32"], "pop": 0,
                "symbols": ["_allocator"], "domain": "one allocation return, external effects modeled",
                "seeded_returns": {"seed": 23, "type": "u32", "count": 1, "choices": [0, 0x50001000]}}}}

    def test_expansion_is_deterministic_idempotent_and_preserves_input(self):
        original = self.spec()
        before = copy.deepcopy(original)
        result = scaffolding.expand(original)
        self.assertEqual(original, before)
        self.assertEqual(result, scaffolding.expand(self.spec()))
        self.assertEqual(result, scaffolding.expand(result))
        self.assertEqual(len(bytes.fromhex(result["regions"][0]["initial"]["hex"])), 16)
        self.assertEqual(result["bindings"]["_g_title_object_normal_callbacks"], "$prefix")
        self.assertEqual(result["stubs"]["allocator"]["observe"], ["prefix"])
        self.assertTrue(result["stubs"]["allocator"]["recording_observe_all"])
        self.assertTrue(result["stubs"]["allocator"]["observe_sha256"])
        self.assertIn("no production", result["fixture_scaffolding"]["limit"])

    def test_collisions_and_missing_domains_fail_closed(self):
        for field in ("bindings", "regions", "stubs"):
            spec = self.spec()
            spec[field] = {"bindings": {"_g_title_object_normal_callbacks": 42},
                           "regions": [{"name": "prefix"}], "stubs": {"allocator": {}}}[field]
            with self.assertRaises(ValueError):
                scaffolding.expand(spec)
        spec = self.spec()
        del spec["data_providers"][0]["domain"]
        with self.assertRaises(ValueError):
            scaffolding.expand(spec)

    def test_pe_seed_is_preserved_for_verified_region_reader(self):
        spec = self.spec()
        spec["data_providers"][0]["initial"] = {"pe_rva": "0x71370"}
        self.assertEqual(scaffolding.expand(spec)["regions"][0]["initial"], {"pe_rva": "0x71370"})

    def test_seed_cannot_fall_back_to_system_entropy(self):
        for value in (None, True, 1.25):
            spec = self.spec()
            spec["data_providers"][0]["initial"]["seed"] = value
            with self.assertRaises(ValueError):
                scaffolding.expand(spec)

    def test_seeded_return_domain_is_bounded_and_not_a_fallback(self):
        result = scaffolding.expand(self.spec())
        policy = result["stubs"]["allocator"]
        self.assertNotIn("default", policy)
        self.assertEqual(len(policy["responses"]), 1)
        for values in ([], [-1], [1 << 32]):
            spec = self.spec()
            spec["recording_hooks"]["allocator"]["seeded_returns"]["choices"] = values
            with self.assertRaises(ValueError):
                scaffolding.expand(spec)

    def test_recording_hook_observes_entry_and_response_memory(self):
        # Enter a synthetic external boundary directly: no original machine code
        # or compiler invocation is needed to exercise the recording contract.
        va, target = 0x50000000, 0x40001000
        regions = {"cell": {"va": va, "size": 4, "writable": True}}
        policy = {"args": ["u32"], "observe": ["cell"], "observe_sha256": True,
                  "recording_target": target, "responses": [{"eax": 17,
                  "writes": [[{"arg": 0}, 0, "u32", 99]]}]}
        result, final = d.execute(bytes(0x2000), 0x40000000, True,
            {"entry": (target, b"\xcc")}, {"entry": (target, 1)}, {}, {target: ("call", policy)},
            regions, {"cell": bytes(4)}, {"entry": "entry", "returns": ["eax:u32"]},
            d.ENTRY_REGS, [va], {}, 20, d.ObservationBudget())
        self.assertEqual(result["outcome"]["kind"], "returned")
        self.assertEqual(result["returns"], {"eax:u32": 17})
        event = result["calls"][0]
        self.assertEqual((event["target"], event["arguments"]), (target, [va]))
        self.assertEqual(event["before"]["cell"], d.digest(bytes(4)))
        self.assertEqual(event["after"]["cell"], d.digest((99).to_bytes(4, "little")))
        self.assertEqual(final["cell"], (99).to_bytes(4, "little"))

    def test_generator_uses_the_same_expansion(self):
        self.assertIs(fixture_gen.expand_scaffolding, scaffolding.expand)
        contract = scaffolding.expand(self.spec())
        key, policy = fixture_gen._contract_stub(contract, "_allocator")
        self.assertEqual(key, "allocator")
        self.assertEqual(len(policy["responses"]), 1)

    def test_generator_resolves_hook_names_through_exact_symbols(self):
        contract = scaffolding.expand(self.spec())
        contract["stubs"]["allocator"]["symbols"] = ["_unrecovered_callee"]
        self.assertEqual(fixture_gen._contract_stub(contract, "_unrecovered_callee")[0], "allocator")
        contract["stubs"]["alias"] = copy.deepcopy(contract["stubs"]["allocator"])
        with self.assertRaises(fixture_gen.FixtureError):
            fixture_gen._contract_stub(contract, "_unrecovered_callee")

    def test_explicit_scaffolding_needs_no_data_owner_or_callee_implementation(self):
        contract = scaffolding.expand(self.spec())
        class Object:
            symbols = {1: {"name": "_allocator", "type": 0x20}}
            def function(self, symbol):
                return {"relocations": [
                    {"symbol": "_g_title_object_normal_callbacks", "offset": 1, "type": 6},
                    {"symbol": "_allocator", "offset": 5, "type": 0x14}]}
        unknown = []
        bindings, stubs, _, _ = fixture_gen._resolve_relocations(
            {"symbol": "_entry"}, Object(), {}, contract, contract["regions"], unknown, [], {})
        self.assertEqual(unknown, [])
        self.assertEqual(bindings["_g_title_object_normal_callbacks"], "$prefix")
        self.assertEqual(stubs["allocator"]["symbols"], ["_allocator"])

    def test_dual_replay_attempts_second_compiler_after_first_error(self):
        # Exercise orchestration, not compilation: a bad fixture must produce
        # both failures in its receipt and must never look like an empty pass.
        with tempfile.TemporaryDirectory() as folder:
            scratch = Path(folder)
            fixture = scratch / "fixture.json"
            fixture.write_text(json.dumps({"schema": 99}))
            report = d.run("x", fixture, scratch, ROOT, "both")
        self.assertEqual(set(report["compilers"]), {"vc5", "modern-msvc"})
        self.assertTrue(all("error" in r for r in report["compilers"].values()))
        self.assertIsNotNone(report["first_divergence"])
        self.assertEqual(report["compiler_calls"], 0)


if __name__ == "__main__":
    unittest.main()
