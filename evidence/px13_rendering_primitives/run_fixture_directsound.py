from __future__ import annotations
import runpy
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import differential as diff
_original_run = subprocess.run
def _run(command, *args, **kwargs):
    if isinstance(command, list) and command and str(command[0]) == str(diff.MODERN_CL):
        command.insert(1, "/DDSBCAPS_CTRLDEFAULT=0x000000E0")
    return _original_run(command, *args, **kwargs)
diff.subprocess.run = _run
runner = ROOT / "evidence/pk18_rendering_primitives/unit_fixture_runner.py"
sys.argv = [str(runner), *sys.argv[1:]]
runpy.run_path(str(runner), run_name="__main__")
