"""Controls for compiler replay isolation, truthful receipts and historical keys."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import legacy_replay as replay


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.root_patch = patch.object(replay, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.out = self.root / "work/results"

    def test_cli_and_exact_passthrough(self):
        parser = argparse.ArgumentParser()
        replay.add_compiler_arguments(parser)
        self.assertEqual(parser.parse_args([]).compiler, "vc5")
        self.assertEqual(parser.parse_args(["--compiler", "both"]).compiler, "both")
        argv = ["--input", "space and --output text", "--output=old", "--compiler", "both", "--limit", "4"]
        self.assertEqual(replay.child_arguments(argv, "modern", self.out),
                         ["--input", "space and --output text", "--limit", "4",
                          "--compiler", "modern", "--output", str(self.out)])

    def test_dual_runs_sequentially_and_keeps_each_report(self):
        calls = []
        def run(command, **kwargs):
            calls.append(command)
            out = Path(command[command.index("--output") + 1])
            compiler = command[command.index("--compiler") + 1]
            (out / "review.json").write_text(json.dumps(dict(all_equal=True, compiler=compiler)))
            return SimpleNamespace(returncode=0, stdout="ok", stderr="")
        args = SimpleNamespace(compiler="both", output=self.out)
        with patch.object(replay.subprocess, "run", side_effect=run):
            self.assertEqual(replay.dispatch_both(args, "review.json", ["--compiler", "both"]), 0)
        report = json.loads((self.out / "review.json").read_bytes())
        self.assertTrue(report["all_equal"])
        self.assertEqual([x[-3] for x in calls], ["vc5", "modern"])
        self.assertEqual({key: value["report"]["compiler"] for key, value in report["results"].items()},
                         {"vc5": "vc5", "modern": "modern"})

    def test_failed_or_missing_or_invalid_receipt_cannot_reuse_stale_success(self):
        for mode in ("failed", "missing", "invalid", "unequal"):
            with self.subTest(mode=mode):
                for compiler in ("vc5", "modern"):
                    child = self.out / compiler
                    child.mkdir(parents=True, exist_ok=True)
                    (child / "review.json").write_text('{"all_equal":true}')
                def run(command, **kwargs):
                    out = Path(command[-1])
                    if out.name == "vc5":
                        (out / "review.json").write_text('{"all_equal":true}')
                    elif mode == "invalid":
                        (out / "review.json").write_text("invalid json")
                    elif mode == "unequal":
                        (out / "review.json").write_text('{"all_equal":false}')
                    return SimpleNamespace(returncode=1 if mode == "failed" and out.name == "modern" else 0,
                                           stdout="", stderr="failure")
                with patch.object(replay.subprocess, "run", side_effect=run):
                    self.assertEqual(replay.dispatch_both(SimpleNamespace(compiler="both", output=self.out),
                                                          "review.json", []), 1)
                report = json.loads((self.out / "review.json").read_bytes())
                self.assertFalse(report["all_equal"])
                self.assertTrue(report["results"]["vc5"]["passed"])
                self.assertFalse(report["results"]["modern"]["passed"])

    def test_output_must_be_private_workspace(self):
        with self.assertRaises(ValueError):
            replay.dispatch_both(SimpleNamespace(compiler="both", output=self.root / "src"), "report.json")
        with self.assertRaises(ValueError):
            replay.ReplayToolchain("modern", self.root / "src")

    def test_failed_child_keeps_compile_recipe_and_count_without_final_report(self):
        def run(command, **kwargs):
            child = Path(command[-1])
            compiler = command[-3]
            journal = child / "compiler/compile_attempts.json"
            journal.parent.mkdir()
            journal.write_text(json.dumps(dict(toolchain=dict(kind=compiler), inputs={"tool": "pin"},
                                                attempts=[dict(command=["cl.exe", "/c", "fixture.c"],
                                                               source_sha256="source-pin", returncode=2,
                                                               status="compile_failed")])))
            return SimpleNamespace(returncode=1, stdout="", stderr="failed before final report")
        with patch.object(replay.subprocess, "run", side_effect=run):
            self.assertEqual(replay.dispatch_both(SimpleNamespace(compiler="both", output=self.out),
                                                  "review.json", []), 1)
        report = json.loads((self.out / "review.json").read_bytes())
        self.assertEqual(report["compiler_calls"], 2)
        for result in report["results"].values():
            self.assertIsNone(result["report"])
            self.assertEqual(result["compiler_calls"], 1)
            attempt = result["compile_journals"][0]["journal"]["attempts"][0]
            self.assertEqual(attempt["returncode"], 2)
            self.assertEqual(attempt["command"], ["cl.exe", "/c", "fixture.c"])

    def test_modern_pin_mismatch_fails_before_invoking_compiler(self):
        with patch.object(replay, "sha", return_value="wrong"), patch.object(replay.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "pinned MSVC"):
                replay.ReplayToolchain("modern", self.out)
            run.assert_not_called()

    def test_environment_removes_implicit_compiler_and_linker_flags(self):
        tool = replay.ReplayToolchain.__new__(replay.ReplayToolchain)
        tool.compiler, tool.executable = "modern", self.root / "cl.exe"
        with patch.dict(replay.os.environ, {k: "injected" for k in ("CL", "_CL_", "LINK", "_LINK_", "INCLUDE", "LIB")}):
            env = tool.environment()
        self.assertTrue(all(k not in env for k in ("CL", "_CL_", "LINK", "_LINK_", "INCLUDE", "LIB")))

    def test_modern_fixture_command_keeps_source_and_pins_include_dependencies(self):
        source = self.root / "src/title/example.c"
        source.parent.mkdir(parents=True)
        source.write_text("int example(void) { return 7; }\n")
        original = source.read_bytes()
        forced = self.root / "port/compat/title_context.h"
        forced.parent.mkdir(parents=True)
        forced.write_text("/* fixture context */\n")
        tool = replay.ReplayToolchain.__new__(replay.ReplayToolchain)
        tool.compiler, tool.executable, tool.output = "modern", replay.MODERN_CL, self.out
        tool.inputs, tool.commands, tool.metadata = {}, [], {}
        self.out.mkdir(parents=True)
        def run(command, **kwargs):
            obj = Path(next(x[3:] for x in command if x.startswith("/Fo")))
            obj.write_bytes(b"mock object")
            deps = Path(command[command.index("/sourceDependencies") + 1])
            deps.write_text(json.dumps(dict(Data=dict(Source=str(source), Includes=[str(forced)]))))
            self.assertTrue(all(flag in command for flag in ("/GS-", "/D_NO_CRT_STDIO_INLINE", "/TC", "/O2")))
            self.assertIn("/FI" + str(forced), command)
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        with patch.object(replay.subprocess, "run", side_effect=run):
            obj, command = tool.compile_source(source, ["/O2"])
        self.assertTrue(obj.is_relative_to(self.out))
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual(tool.inputs[str(forced)], replay.sha(forced))
        journal = json.loads((self.out / "compile_attempts.json").read_bytes())
        self.assertEqual(journal["compiler_calls"], 1)
        self.assertEqual(journal["attempts"][0]["returncode"], 0)
        self.assertTrue(journal["attempts"][0]["include_pins_complete"])
        forced.write_text("changed\n")
        with self.assertRaisesRegex(ValueError, "input changed"):
            tool.receipt()

    def test_compile_failure_persists_command_pin_exit_and_available_dependencies(self):
        source = self.root / "fixture.c"
        source.write_text("invalid source\n")
        include = self.root / "available.h"
        include.write_text("/* available include */\n")
        for invoke_error in (False, True):
            with self.subTest(invoke_error=invoke_error):
                tool = replay.ReplayToolchain.__new__(replay.ReplayToolchain)
                tool.compiler, tool.executable, tool.output = "modern", replay.MODERN_CL, self.out
                tool.inputs, tool.commands, tool.metadata = {"tool": "tool-pin"}, [], {"kind": "modern-msvc-x86"}
                self.out.mkdir(parents=True, exist_ok=True)
                def run(command, **kwargs):
                    before = json.loads((self.out / "compile_attempts.json").read_bytes())
                    self.assertEqual(before["attempts"][0]["status"], "running")
                    if invoke_error:
                        raise OSError("compiler could not start")
                    deps = Path(command[command.index("/sourceDependencies") + 1])
                    deps.write_text(json.dumps(dict(Data=dict(Source=str(source), Includes=[str(include)]))))
                    return SimpleNamespace(returncode=2, stdout="error", stderr="")
                with patch.object(replay.subprocess, "run", side_effect=run):
                    with self.assertRaises((RuntimeError, OSError)):
                        tool.compile_source(source, ["/O2"])
                journal = json.loads((self.out / "compile_attempts.json").read_bytes())
                self.assertEqual(journal["compiler_calls"], 1)
                attempt = journal["attempts"][0]
                self.assertEqual(attempt["source_sha256"], replay.sha(source))
                self.assertIn("/GS-", attempt["command"])
                self.assertEqual(journal["inputs"]["tool"], "tool-pin")
                self.assertEqual(attempt["returncode"], None if invoke_error else 2)
                if not invoke_error:
                    self.assertEqual(attempt["inputs"][str(include)], replay.sha(include))
                    self.assertTrue(attempt["include_pins_complete"])

    def test_archive_immutable_historical_and_current_keys(self):
        for key in ("calibration/archive_storage.c", "src/pc/archive_storage.c"):
            evidence = dict(fresh_canonical=dict(providers={key: dict(strings=[dict(name="mode")])}))
            before = json.dumps(evidence)
            self.assertEqual(replay.archive_storage_strings(evidence), [dict(name="mode")])
            self.assertEqual(json.dumps(evidence), before)
        for providers in ({}, {key: dict(strings=[]) for key in ("calibration/archive_storage.c", "src/pc/archive_storage.c")}):
            with self.assertRaises(ValueError):
                replay.archive_storage_strings(dict(fresh_canonical=dict(providers=providers)))


if __name__ == "__main__":
    unittest.main()
