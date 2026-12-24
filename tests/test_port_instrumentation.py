"""Reconstruction-only diagnostics: inventoried, free of gameplay, and absent from the historical VC5 objects."""
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'recovery.json').is_file())
sys.path.insert(0, str(ROOT / 'scripts'))
HEADER = 'src/shared/port_diagnostics.h'
DOC = ROOT / 'docs/port_instrumentation.md'
DIAGNOSTICS = re.compile(r'_eng[13]_(unproven_read|incomplete_behavior|guard\w*|set_read_policy|report_read_records)$')
USE = re.compile(r'\bHERC_PORT_(DIAGNOSTICS|INDEX|ONLY)\b')


def users():
    for path in sorted((ROOT / 'src').rglob('*')):
        if path.suffix.lower() in ('.c', '.cpp', '.h', '.inc') and path.is_file():
            name, text = path.relative_to(ROOT).as_posix(), path.read_text(encoding='utf-8', errors='replace')
            if name != HEADER and USE.search(text):
                yield name, text


def table(part):
    """{source: {functions}} of the applied (0) or the retained (1) checks."""
    found = {}
    for line in DOC.read_text(encoding='utf-8').split('## Checks that stay')[part].splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if line.startswith('| `src/'):
            for name in re.findall(r'`([^`]+)`', cells[0]):
                found.setdefault(name, set()).add(cells[1].split(',')[0])
    return found


def inventory():
    return table(0)


def statements(text):
    """The complete argument of every HERC_PORT_ONLY( ... ) in code."""
    code = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    for match in re.finditer(r'\bHERC_PORT_ONLY\(', code):
        depth, at = 1, match.end()
        while depth:
            depth += {'(': 1, ')': -1}.get(code[at], 0)
            at += 1
        yield code[match.end():at - 1]


def regions(text):
    """The bodies of `#if HERC_PORT_DIAGNOSTICS` with every nested directive."""
    lines, open_at, depth = text.splitlines(), None, 0
    for number, line in enumerate(lines):
        directive = re.match(r'\s*#\s*(if|ifdef|ifndef|else|elif|endif)\b(.*)', line)
        if open_at is None:
            if directive and directive[1] in ('if', 'elif') and 'HERC_PORT_DIAGNOSTICS' in line:
                open_at, depth = number, 1
            continue
        if directive and directive[1].startswith('if'):
            depth += 1
        elif directive and directive[1] == 'endif':
            depth -= 1
            if not depth:
                yield lines[open_at:number + 1]
                open_at = None


class PortInstrumentation(unittest.TestCase):
    def test_every_use_is_inventoried_and_every_row_is_used(self):
        self.assertEqual(sorted(n for n, _ in users()), sorted(inventory()))
        for name, text in users():
            self.assertRegex(text, r'#\s*include\s*"[^"]*port_diagnostics\.h"', name)
            for function in inventory()[name]:
                self.assertRegex(text, r'\b%s\b' % re.escape(function), name)

    def test_regions_hold_checks_only(self):
        for name, text in users():
            for body in regions(text):
                self.assertRegex(body[0], r'^\s*#\s*if\s+HERC_PORT_DIAGNOSTICS\s*$', name)
                self.assertFalse([x for x in body if re.match(r'\s*#\s*(else|elif)\b', x)], name)
                # Check code is static or a declaration of the shared diagnostic; it stores into no global.
                heads = [x for x in body[1:-1] if re.match(r'[A-Za-z]', x)]
                includes = [x for x in body if re.match(r'\s*#\s*include\s+"\w*guards\.h"', x)]
                self.assertTrue(heads or includes, name)
                for head in heads:
                    self.assertRegex(head, r'^(static |extern void __cdecl eng1_unproven_read|typedef )', name)
                self.assertNotRegex('\n'.join(body), r'\bg_\w+(\[[^\]]*\]|\.\w+)*\s*([-+*/&|^]|<<|>>)?=(?!=)', name)

    def test_only_statement_checks_call_a_check(self):
        """One call of a check that returns nothing; the arguments change no state."""
        for name, text in users():
            for statement in statements(text):
                call = re.fullmatch(r'\s*(\w+)\((.*)\)\s*;?\s*', statement, re.S)
                self.assertTrue(call, (name, statement))
                self.assertTrue(call[1].startswith('eng1_guard_') or
                                re.search(r'^static void (__cdecl )?%s\(' % call[1], text, re.M), (name, statement))
                self.assertNotRegex(call[2], r'\+\+|--|;|(?<![=!<>])=(?!=)', (name, statement))

    def test_index_checks_return_their_argument(self):
        for name, text in users():
            for check in set(re.findall(r'\bHERC_PORT_INDEX\((\w+),', text)):
                body = re.search(r'(?ms)^static [\w ]+ %s\([\w ]*?(\w+)\)\n\{(.*?)^\}' % check, text)
                self.assertEqual(re.findall(r'\breturn\b\s*(.*?);', body[2]), [body[1]], (name, check))

    def test_historical_objects_keep_only_documented_checks(self):
        import json
        import match
        from coff import COFF
        if not (match.DEFAULT_TOOLCHAIN / 'bin/cl.exe').is_file():
            self.skipTest('pinned toolchain is not installed')
        ledger = json.loads((ROOT / 'recovery.json').read_bytes())['functions']
        for name in inventory():
            # A new unit may have no ledger row yet; the engine units share one profile.
            flags = next((list(r['flags']) for r in ledger if r['source'] == name), ['/O2'])
            text = (ROOT / name).read_text(encoding='utf-8', errors='replace')
            checks = set(re.findall(r'\bHERC_PORT_INDEX\((\w+),', text)) | {
                re.match(r'\s*(\w+)', statement)[1] for statement in statements(text)}
            seen = []
            for extra in ([], ['/DHERC_PORT_DIAGNOSTICS=1']):
                obj, _ = match.compile_source(ROOT / name, flags + extra)
                calls = [r['symbol'] for section in COFF(obj).sections for r in section['relocations']]
                seen.append(sum(bool(DIAGNOSTICS.match(s)) or s.lstrip('_') in checks for s in calls))
            self.assertLess(seen[0], seen[1], name)
            if name not in table(1):
                self.assertEqual(seen[0], 0, name)


if __name__ == '__main__':
    unittest.main()
