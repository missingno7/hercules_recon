"""Every HERC_VC5 compiler-compatibility region in src/ is inventoried in docs/compiler_exceptions.md."""
from pathlib import Path
import re
import unittest

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'recovery.json').is_file())
HEADER = 'src/shared/vc5_compat.h'
PORT_SWITCH = 'src/shared/port_diagnostics.h'  # docs/port_instrumentation.md, tests/test_port_instrumentation.py
SOURCES = ('.c', '.cpp', '.h', '.inc')


def source_files():
    for path in sorted((ROOT / 'src').rglob('*')):
        if path.suffix.lower() in SOURCES and path.is_file():
            yield path.relative_to(ROOT).as_posix(), path.read_text(encoding='utf-8', errors='replace')


def inventory_files():
    rows = set()
    for line in (ROOT / 'docs/compiler_exceptions.md').read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')] if line.startswith('|') else []
        if len(cells) >= 6 and cells[0].startswith('`'):
            rows.add(cells[0].strip('`').split(':')[0])
    return rows


class CompilerExceptionInventory(unittest.TestCase):
    def test_every_use_is_inventoried_and_every_row_is_used(self):
        users = {rel for rel, text in source_files()
                 if rel != HEADER and re.search(r'\bHERC_VC5\b', text)}
        listed = inventory_files()
        self.assertEqual(sorted(users - listed), [], 'HERC_VC5 used but not in docs/compiler_exceptions.md')
        self.assertEqual(sorted(listed - users), [], 'inventory row names a file without HERC_VC5')

    def test_users_include_the_central_header(self):
        for rel, text in source_files():
            if rel != HEADER and re.search(r'\bHERC_VC5\b', text):
                self.assertRegex(text, r'#\s*include\s*[<"][^>"]*vc5_compat\.h[>"]', rel)

    def test_no_raw_vc5_version_checks(self):
        raw = [rel for rel, text in source_files()
               if rel not in (HEADER, PORT_SWITCH) and re.search(r'_MSC_VER\s*[!=]=\s*1100\b', text)]
        self.assertEqual(raw, [], 'use HERC_VC5 from src/shared/vc5_compat.h instead')


if __name__ == '__main__':
    unittest.main()
