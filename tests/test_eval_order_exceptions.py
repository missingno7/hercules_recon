"""Original-backed regressions for VC5 evaluation-order compatibility regions."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "recovery.json").is_file())
FIXTURES = ROOT / "tests/fixtures/eval_order"
RUNNER = ROOT / "scripts/differential.py"
RECEIPTS = ROOT / "work/eoR/test_receipts"


def _original_root():
    # Isolated worktrees can expose assets/ through a junction to the shared
    # repository root. Select the nearest root that contains the resolved PE.
    for candidate in (ROOT, *ROOT.parents):
        try:
            if all((path := (candidate / f"assets/pc/HERCULES/{name}").resolve()).is_file()
                   and path.is_relative_to(candidate.resolve())
                   for name in ("ENG3.DLL", "TITLE.DLL")):
                return candidate
        except OSError:
            pass
    return ROOT


ORIGINAL_ROOT = _original_root()
sys.path.insert(0, str(ROOT / "scripts"))
try:
    from match import DEFAULT_TOOLCHAIN, verify_toolchain
except Exception as error:  # preflight turns missing pinned support into a clean unittest skip
    DEFAULT_TOOLCHAIN = None
    _MATCH_IMPORT_ERROR = str(error)
else:
    _MATCH_IMPORT_ERROR = None

MODERN_CL = Path(r"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x86\cl.exe")
MODERN_SHA256 = "462714b433d56b4fa674f99d22afbb0f574721195a2e9963ec2684ca710dd957"
MODERN_SDK = Path(r"C:\Program Files (x86)\Windows Kits\10\Include\10.0.26100.0")

# One fixture exercises all sites in each containing function. The 0x25040
# single-form function's two corrected expressions are also included as
# portable controls, outside the HERC exception inventory.
FIXTURE_RUNS = (
    ("eng3.02ac0", "eng3_02ac0.json"),
    ("eng3.eng3_042a0", "eng3_042a0.json"),
    ("eng3.0f650", "eng3_0f650.json"),
    ("eng3.27370", "eng3_27370.json"),
    ("eng3.28ae0", "eng3_28ae0.json"),
    ("eng3.297d0", "eng3_297d0.json"),
    ("eng3.29ea0", "eng3_29ea0.json"),
    ("eng3.eng3_10df0", "eng3_10df0.json"),
    ("eng3.0d3d0", "eng3_0d3d0.json"),
    ("eng3.26550", "eng3_26550.json"),
    ("eng3.eng3_26770", "eng3_26770.json"),
    ("title.19c90", "title_19c90.json"),
    ("title.1ac90", "title_1ac90.json"),
    ("title.1b150", "title_1b150.json"),
    ("title.1beb0", "title_1beb0.json"),
    ("eng3.133b0", "eng3_133b0.json"),
    ("eng1.native_code_target_001e140", "eng1_1e140.json"),
    ("eng3.eng3_0eeb0", "eng3_0eeb0.json"),
    ("eng3.06ca0", "eng3_06ca0.json"),
    ("eng3.0dc20", "eng3_dc20.json"),
)

# Evidence strings and fixture names are mirrored in docs/compiler_exceptions.md
# so every narrow HERC_VC5 source region has a durable original-backed case.
SITE_COVERAGE = (
    ("src/eng3/handlers_28ae0.c", "eng3_28ae0", "ENG3.DLL 0x28d05, 0x28d14, 0x28d29", "eng3_28ae0.json"),
    ("src/eng3/handlers_28ae0.c", "eng3_297d0", "ENG3.DLL 0x2983a, 0x2984c", "eng3_297d0.json"),
    ("src/eng3/handlers_28ae0.c", "eng3_29ea0", "ENG3.DLL 0x29f02, 0x29f14, 0x29f29", "eng3_29ea0.json"),
    ("src/eng3/handlers_26b40.c", "eng3_27370 spawn 1", "ENG3.DLL 0x273c1, 0x273cf, 0x273e7", "eng3_27370.json"),
    ("src/eng3/handlers_26b40.c", "eng3_27370 spawn 2", "ENG3.DLL 0x27433, 0x27441, 0x27459", "eng3_27370.json"),
    ("src/eng3/handlers_26b40.c", "eng3_27370 spawn 3", "ENG3.DLL 0x274a0, 0x274ae, 0x274c6", "eng3_27370.json"),
    ("src/eng3/handlers_26b40.c", "eng3_27370 spawn 4", "ENG3.DLL 0x2750e, 0x2751d, 0x27535", "eng3_27370.json"),
    ("src/eng3/handlers_023a0.c", "eng3_042a0", "ENG3.DLL 0x4461, 0x4471", "eng3_042a0.json"),
    ("src/eng3/handlers_0e020.cpp", "eng3_0f650", "ENG3.DLL 0xf713, 0xf723", "eng3_0f650.json"),
    ("src/eng3/handlers_023a0.c", "eng3_02ac0", "ENG3.DLL 0x2d8c, 0x2d9d", "eng3_02ac0.json"),
    ("src/eng3/handlers_10370.c", "eng3_10df0", "ENG3.DLL 0x11041, 0x11050, 0x11068", "eng3_10df0.json"),
    ("src/eng3/handlers_0dae0.c", "eng3_0d3d0", "ENG3.DLL 0xd3e0, 0xd3ef", "eng3_0d3d0.json"),
    ("src/title/u197f0.c", "title_19c90", "TITLE.DLL+0x19dad, +0x19db9, +0x19dd5", "title_19c90.json"),
    ("src/title/u197f0.c", "title_1ac90", "TITLE.DLL+0x1b08e, +0x1b09a, +0x1b0b7", "title_1ac90.json"),
    ("src/title/u197f0.c", "title_1b150", "TITLE.DLL+0x1b5d4, +0x1b5ea, +0x1b604", "title_1b150.json"),
    ("src/title/u197f0.c", "title_1beb0 state 2", "TITLE.DLL+0x1bf97, +0x1bfa4, +0x1bfc3", "title_1beb0.json"),
    ("src/title/u197f0.c", "title_1beb0 state 3", "TITLE.DLL+0x1c051, +0x1c05e, +0x1c080", "title_1beb0.json"),
    ("src/title/u197f0.c", "title_1beb0 state 4", "TITLE.DLL+0x1c1ad, +0x1c1ba, +0x1c1dc", "title_1beb0.json"),
    ("src/eng3/handlers_121c0.c", "eng3.133b0", "ENG3.DLL 0x1360c, 0x1361b, 0x13633", "eng3_133b0.json"),
    ("src/eng1/effect_handlers.c", "eng1_001e140 spawn 1", "ENG1.DLL 0x1e225, 0x1e237, 0x1e253", "eng1_1e140.json"),
    ("src/eng1/effect_handlers.c", "eng1_001e140 spawn 2", "ENG1.DLL 0x1e271, 0x1e283, 0x1e2a2", "eng1_1e140.json"),
    ("src/eng3/handlers_0e020.cpp", "eng3_0eeb0", "ENG3.DLL 0xf16e, 0xf17d, 0xf195", "eng3_0eeb0.json"),
    ("src/eng3/handlers_023a0.c", "eng3.06ca0", "ENG3.DLL 0x6dbd..0x6e26", "eng3_06ca0.json"),
    ("src/eng3/pending_group_dc20.c", "eng3_dc20", "ENG3.DLL 0xdede, 0xdef1, 0xdf02", "eng3_dc20.json"),
    ("src/eng3/handlers_25040.c", "eng3_26770", "ENG3.DLL 0x26841, 0x26850", "eng3_26770.json"),
)


def _vc5_unavailable_reason():
    if _MATCH_IMPORT_ERROR:
        return "pinned VC5 metadata unavailable: " + _MATCH_IMPORT_ERROR
    if DEFAULT_TOOLCHAIN is None or not (DEFAULT_TOOLCHAIN / "bin/cl.exe").is_file():
        return "pinned VC5 compiler is not installed"
    try:
        verify_toolchain(DEFAULT_TOOLCHAIN)
    except Exception as error:
        return "pinned VC5 toolchain unavailable: " + str(error)
    return None


def _modern_unavailable_reason():
    if not MODERN_CL.is_file():
        return "pinned modern MSVC x86 compiler is not installed"
    try:
        actual = hashlib.sha256(MODERN_CL.read_bytes()).hexdigest()
    except OSError as error:
        return "cannot read pinned modern MSVC x86 compiler: " + str(error)
    if actual != MODERN_SHA256:
        return "installed modern MSVC x86 compiler differs from the reviewed pin"
    if not all((MODERN_SDK / part).is_dir() for part in ("um", "shared", "ucrt")):
        return "pinned Windows SDK headers are not installed"
    return None


VC5_UNAVAILABLE = _vc5_unavailable_reason()
MODERN_UNAVAILABLE = _modern_unavailable_reason()


class EvaluationOrderExceptions(unittest.TestCase):
    def _run_profile(self, compiler):
        total_compiler_calls = 0
        started = time.perf_counter()
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env.pop("HERCULES_COMPILE_METRICS_DIR", None)
        RECEIPTS.mkdir(parents=True, exist_ok=True)
        for selector, fixture_name in FIXTURE_RUNS:
            fixture = FIXTURES / fixture_name
            self.assertTrue(fixture.is_file(), f"missing fixture {fixture_name}")
            output = RECEIPTS / f"{fixture.stem}_{compiler}.json"
            command = [sys.executable, "-B", str(RUNNER), selector, str(fixture),
                       "--compiler", compiler, "--original-root", str(ORIGINAL_ROOT),
                       "--output", str(output)]
            result = subprocess.run(command, cwd=ROOT, env=env, text=True,
                                    encoding="utf-8", stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=180)
            self.assertTrue(output.is_file(), f"{fixture_name}/{compiler}: no receipt; {result.stdout[-3000:]}")
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result.returncode, 0, f"{fixture_name}/{compiler}: {result.stdout[-3000:]}")
            self.assertGreater(report["cases_run"], 0, fixture_name)
            self.assertEqual(report["passed"], report["cases_run"], fixture_name)
            self.assertIsNone(report["first_divergence"], fixture_name)
            self.assertEqual(report["selector"], selector)
            total_compiler_calls += report["compiler_calls"]
        self.addCleanup(lambda: None)
        self.profile_result = {
            "compiler": compiler,
            "fixture_runs": len(FIXTURE_RUNS),
            "compiler_calls": total_compiler_calls,
            "elapsed_seconds": round(time.perf_counter() - started, 3),
        }

    @unittest.skipIf(VC5_UNAVAILABLE, VC5_UNAVAILABLE or "")
    def test_vc5_builds_of_current_source_pass(self):
        self._run_profile("vc5")

    @unittest.skipIf(MODERN_UNAVAILABLE, MODERN_UNAVAILABLE or "")
    def test_modern_msvc_x86_builds_of_current_source_pass(self):
        self._run_profile("modern-msvc")

    def test_every_inventoried_site_has_an_original_fixture(self):
        fixture_names = {name for _, name in FIXTURE_RUNS}
        self.assertIn("eng3_26550.json", fixture_names, "portable eoB 0x25040 fixture is missing")
        self.assertIn("eng3_26770.json", fixture_names, "second portable eoB 0x25040 fixture is missing")
        rows = []
        for line in (ROOT / "docs/compiler_exceptions.md").read_text(encoding="utf-8").splitlines():
            if not line.startswith("|"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) == 6 and cells[0].startswith("`") and "tests/test_eval_order_exceptions.py" in cells[4]:
                rows.append(cells)
        self.assertEqual(len(rows), len(SITE_COVERAGE), "inventory needs one row per evaluation-order HERC_VC5 site")
        actual = {(row[0].strip("`"), row[1], row[2]) for row in rows}
        expected = {(source, function, evidence) for source, function, evidence, _ in SITE_COVERAGE}
        self.assertEqual(actual, expected)
        for row, (_, _, _, fixture_name) in zip(rows, SITE_COVERAGE):
            self.assertIn(fixture_name, fixture_names)
            self.assertIn(fixture_name, row[4], f"inventory row lacks its fixture link: {row[1]}")


if __name__ == "__main__":
    unittest.main()
