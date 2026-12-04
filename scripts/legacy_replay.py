"""Shared, opt-in compiler replay for existing bounded Unicorn fixture runners.

Each runner keeps its own oracle, scenarios, linker and checks. Modern compilation
is fixture-only and never grants matching acceptance. ``--compiler both`` starts
two isolated sequential children and retains both reports, including failures.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MODERN_CL = Path("C:/Program Files/Microsoft Visual Studio/2022/Community/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x86/cl.exe")
MODERN_SHA256 = "462714b433d56b4fa674f99d22afbb0f574721195a2e9963ec2684ca710dd957"
MODERN_LINK_SHA256 = "2098585bbc1c5e6785c35f186cecb85cb6d73924c571356d76be713141db91f4"
MODERN_SDK = Path("C:/Program Files (x86)/Windows Kits/10/Include/10.0.26100.0")
FIXTURE_FLAGS = ["/GS-", "/D_NO_CRT_STDIO_INLINE"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def add_compiler_arguments(parser):
    parser.add_argument("--compiler", choices=("vc5", "modern", "both"), default="vc5",
                        help="Replay the unchanged fixture with VC5, pinned modern MSVC, or both sequentially")


def child_arguments(argv, compiler, output):
    """Replace only this helper's options, preserving every runner-specific input."""
    result, index = [], 0
    while index < len(argv):
        value = argv[index]
        if value in ("--compiler", "--output"):
            if index + 1 == len(argv):
                raise ValueError(f"Missing value after {value}")
            index += 2
        elif value.startswith(("--compiler=", "--output=")):
            index += 1
        else:
            result.append(value)
            index += 1
    return [*result, "--compiler", compiler, "--output", str(output)]


def dispatch_both(args, receipt_name, argv=None):
    """Return None for a single build, otherwise write both results and return status.

    Call immediately after parse_args, before any fixture build or emulation.
    The aggregate is written even when one child fails; a successful sibling can
    never hide a missing, stale or failed compiler result.
    """
    if args.compiler != "both":
        return None
    out = Path(args.output).resolve()
    if not out.is_relative_to((ROOT / "work").resolve()):
        raise ValueError("Replay output must be under repository work/")
    out.mkdir(parents=True, exist_ok=True)
    argv = sys.argv[1:] if argv is None else argv
    results = {}
    for kind in ("vc5", "modern"):
        child = out / kind
        child.mkdir(exist_ok=True)
        receipt = child / receipt_name
        if receipt.exists():
            receipt.unlink()  # A previous success must not satisfy this attempt.
        for stale in child.rglob("compile_attempts.json"):
            stale.unlink()
        command = [sys.executable, str(Path(sys.argv[0]).resolve()),
                   *child_arguments(argv, kind, child)]
        process = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        (child / "replay.stdout.log").write_text(process.stdout, encoding="utf-8")
        (child / "replay.stderr.log").write_text(process.stderr, encoding="utf-8")
        report, error = None, None
        if receipt.is_file():
            try:
                report = json.loads(receipt.read_bytes())
            except (ValueError, OSError) as exc:
                error = str(exc)
        passed = process.returncode == 0 and report is not None and report.get("all_equal") is True
        journals = []
        for path in sorted(child.rglob("compile_attempts.json")):
            try:
                journal = json.loads(path.read_bytes())
                if not isinstance(journal, dict) or not isinstance(journal.get("attempts"), list):
                    raise ValueError("Expected an object with an attempts list")
                journals.append(dict(path=str(path), sha256=sha(path), journal=journal))
            except (ValueError, OSError) as exc:
                passed = False
                error = f"Invalid compiler-attempt journal {path}: {exc}"
        results[kind] = dict(passed=passed, returncode=process.returncode,
                             command=command, receipt=str(receipt),
                             receipt_sha256=sha(receipt) if receipt.is_file() else None,
                             report=report, error=error,
                             compile_journals=journals,
                             compiler_calls=sum(len(row["journal"]["attempts"]) for row in journals),
                             stderr_tail=process.stderr[-4000:] if not passed else None)
    report = dict(scope="Finite original/source replay under both compilers; no matching acceptance or original host execution.",
                  compiler="both", all_equal=all(r["passed"] for r in results.values()),
                  compiler_calls=sum(r["compiler_calls"] for r in results.values()),
                  results=results)
    receipt = out / receipt_name
    receipt.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(compiler="both", all_equal=report["all_equal"], report=str(receipt))))
    return 0 if report["all_equal"] else 1


class ReplayToolchain:
    """Fresh objects in the runner's private output; no canonical build state."""
    def __init__(self, compiler, output):
        if compiler not in ("vc5", "modern"):
            raise ValueError("A child build requires one concrete compiler")
        self.compiler = compiler
        self.output = Path(output).resolve()
        if not self.output.is_relative_to((ROOT / "work").resolve()):
            raise ValueError("Compiler scratch must be under repository work/")
        self.output.mkdir(parents=True, exist_ok=True)
        self.inputs = {str(Path(__file__).resolve()): sha(__file__)}
        self.commands = []
        self.attempts = []
        from match import DEFAULT_TOOLCHAIN, verify_toolchain
        self.historical = DEFAULT_TOOLCHAIN
        if compiler == "vc5":
            identity = verify_toolchain(DEFAULT_TOOLCHAIN)
            self.executable = DEFAULT_TOOLCHAIN / "bin/cl.exe"
            self.linker = DEFAULT_TOOLCHAIN / "bin/link.exe"
            self.metadata = dict(kind="vc5", identity=identity, compiler=str(self.executable),
                                 compiler_sha256=sha(self.executable))
            self.inputs[str(ROOT / "toolchains/manifest.json")] = sha(ROOT / "toolchains/manifest.json")
        else:
            if sha(MODERN_CL) != MODERN_SHA256:
                raise ValueError("Modern compiler differs from the pinned MSVC 19.44.35225.0")
            self.executable = MODERN_CL
            self.linker = MODERN_CL.with_name("link.exe")
            if sha(self.linker) != MODERN_LINK_SHA256:
                raise ValueError("Modern linker differs from the pinned MSVC linker")
            self.metadata = dict(kind="modern-msvc-x86", version="19.44.35225.0",
                                 origin="Installed Visual Studio 2022 Community; existing scripts/differential.py compiler pin",
                                 compiler=str(MODERN_CL), compiler_sha256=MODERN_SHA256,
                                 sdk=str(MODERN_SDK), fixture_flags=FIXTURE_FLAGS)
            for path in [MODERN_CL, self.linker, *sorted(MODERN_CL.parent.glob("*.dll"))]:
                self.inputs[str(path)] = sha(path)
        self.inputs[str(self.executable)] = sha(self.executable)
        self.inputs[str(self.linker)] = sha(self.linker)
        self.metadata.update(linker=str(self.linker), linker_sha256=sha(self.linker))
        self.write_attempts()

    def write_attempts(self):
        """Persist before/after each invocation, even if the runner later raises."""
        report = dict(toolchain=self.metadata, inputs=self.inputs,
                      compiler_calls=len(self.attempts), attempts=self.attempts,
                      matching_acceptance=False)
        path = self.output / "compile_attempts.json"
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)

    def environment(self):
        env = os.environ.copy()
        for key in ("CL", "_CL_", "LINK", "_LINK_", "INCLUDE", "LIB"):
            env.pop(key, None)
        env["PATH"] = str(self.executable.parent) + os.pathsep + env.get("PATH", "")
        if self.compiler == "vc5":
            env["INCLUDE"] = str(self.historical / "include")
            env["LIB"] = str(self.historical / "lib")
        return env

    def compile_source(self, source, flags):
        source = Path(source).resolve()
        scratch = Path(tempfile.mkdtemp(prefix="compile-", dir=self.output))
        obj = scratch / "candidate.obj"
        flags = list(flags)
        command = [str(self.executable), "/nologo", "/c", "/Gy", *flags]
        self.inputs[str(source)] = sha(source)
        if self.compiler == "modern":
            command += [*FIXTURE_FLAGS, "/TP" if source.suffix.lower() == ".cpp" else "/TC"]
            if source.suffix.lower() == ".cpp":
                command.append("/std:c++17")
            vc = MODERN_CL.parents[3]
            if source.is_relative_to(ROOT / "src/title"):
                forced = ROOT / "port/compat/title_context.h"
                command.append("/FI" + str(forced))
                self.inputs[str(forced)] = sha(forced)
            for directory in (vc / "include", vc / "atlmfc/include", MODERN_SDK / "um",
                              MODERN_SDK / "shared", MODERN_SDK / "ucrt", source.parent):
                command.append("/I" + str(directory))
            dependencies = scratch / "dependencies.json"
            command += ["/sourceDependencies", str(dependencies)]
        command += ["/Fo" + str(obj), str(source)]
        self.commands.append(command)
        if not hasattr(self, "attempts"):
            self.attempts = []
        attempt = dict(source=str(source), source_sha256=self.inputs[str(source)],
                       command=command, returncode=None, status="running",
                       include_pins_complete=False, object=str(obj))
        self.attempts.append(attempt)
        self.write_attempts()
        try:
            process = subprocess.run(command, cwd=scratch, env=self.environment(),
                                     capture_output=True, text=True, timeout=90)
        except BaseException as exc:
            attempt.update(status="invocation_failed", error=f"{type(exc).__name__}: {exc}")
            self.write_attempts()
            raise
        (scratch / "compile.log").write_text(process.stdout + process.stderr, encoding="utf-8")
        attempt.update(returncode=process.returncode,
                       status="compiled" if process.returncode == 0 and obj.is_file() else "compile_failed",
                       log=str(scratch / "compile.log"),
                       log_sha256=sha(scratch / "compile.log"),
                       object_sha256=sha(obj) if obj.is_file() else None)
        self.write_attempts()
        failed = process.returncode != 0 or not obj.is_file()
        try:
            if self.compiler == "modern":
                if dependencies.is_file():
                    data = json.loads(dependencies.read_text(encoding="utf-8-sig"))["Data"]
                    if Path(data["Source"]).resolve() != source:
                        raise ValueError("Compiler dependency source mismatch")
                    for item in data["Includes"]:
                        path = Path(item).resolve()
                        value = sha(path)
                        if self.inputs.setdefault(str(path), value) != value:
                            raise ValueError(f"Compile dependency changed: {path}")
                    attempt["include_pins_complete"] = True
                elif not failed:
                    raise ValueError("Successful compilation omitted its dependency report")
            else:
                from match import compile_inputs
                for path, value in compile_inputs(source, flags, self.historical).items():
                    if self.inputs.setdefault(str(path), value) != value:
                        raise ValueError(f"Compile dependency changed: {path}")
                attempt["include_pins_complete"] = True
        except BaseException as exc:
            attempt["dependency_error"] = f"{type(exc).__name__}: {exc}"
            if not failed:
                raise
        finally:
            attempt["inputs"] = dict(self.inputs)
            self.write_attempts()
        if failed:
            raise RuntimeError(f"{self.compiler} compilation failed; see {scratch / 'compile.log'}")
        return obj, command

    def receipt(self):
        if any(sha(p) != value for p, value in self.inputs.items()):
            raise ValueError("Compiler replay input changed")
        return dict(**self.metadata, inputs=self.inputs, compiler_calls=len(self.commands),
                    commands=self.commands, matching_acceptance=False)


def archive_storage_strings(proof):
    """Read immutable pre-migration evidence without rewriting its historical keys."""
    providers = proof["fresh_canonical"]["providers"]
    owners = [row for key, row in providers.items()
              if key in ("src/pc/archive_storage.c", "calibration/archive_storage.c")]
    if len(owners) != 1:
        raise ValueError("Expected one reviewed archive_storage.c provider")
    return owners[0]["strings"]
