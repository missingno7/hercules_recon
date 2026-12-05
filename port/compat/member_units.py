"""Build input for canonical callers that still declare members of a complete owner as separate externs.

The canonical source stays unchanged. This applies the same legacy-extern removal
and declarations-only owner include that scripts/member_storage.py applies to the
production member build, so the port and the member build compile one form.
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from member_storage import _hoisted_member_input, member_macros  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("header")
    parser.add_argument("owner", help="decorated owner symbol, e.g. _g_archive_array_state_5177d0")
    parser.add_argument("output")
    args = parser.parse_args()
    source, header = Path(args.source).resolve(), Path(args.header).resolve()
    macros = member_macros(header, args.owner)
    original = source.read_text(encoding="utf-8")
    legacy = [m.group() for m in re.finditer(r"(?m)^\s*extern\s+[^;{}]+;", original)
              if any(re.search(r"\b" + re.escape(n) + r"\b", m.group()) for n in macros)]
    if not legacy:
        raise SystemExit(f"{source}: no legacy member extern for {args.owner}; drop this adaptation")
    text, _ = _hoisted_member_input(source, header, macros)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists() or output.read_text(encoding="utf-8") != text:
        output.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
