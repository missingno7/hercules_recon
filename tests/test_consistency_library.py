"""Proved library members as callees of the consistency tier; each test asserts a rule or a refusal."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_consistency_review as fixture  # noqa: E402
from test_consistency_review import addr, pointer  # noqa: E402
from test_consistency import M, c, ref  # noqa: E402

LITERALS = b'ABCDEFGH'
ENTRY = 0x1800


def document(**claims):
    return dict(claims={'_' + name: dict(rva=rva) for name, rva in claims.items()})


class LibraryCallees(unittest.TestCase):
    setUp = fixture.Reproductions.setUp
    row = fixture.Reproductions.row
    define = fixture.Reproductions.define
    grade = fixture.Reproductions.grade

    def call(self, base=ENTRY, rid='caller', name='_sprintf', **more):
        self.row(rid, ref(name, base, use='branch', function=True), **more)

    def prove(self, name='_sprintf', entry=ENTRY):
        self.ev.library[M, name] = entry

    def test_only_the_proved_name_at_the_proved_entry_passes(self):
        self.call()
        result = self.grade('caller', None)
        self.assertEqual(result['reasons']['caller'], ['callee without a row: _sprintf'])
        self.prove('_fprintf')
        self.grade('caller', None)              # another library name does not help
        self.prove()
        self.grade('caller', 'A')

    def test_another_address_is_a_conflict(self):
        self.prove()
        self.call(ENTRY + 0x10)
        result = self.grade('caller', None)
        self.assertIn('X.DLL | _sprintf | several addresses', result['conflicts'])

    def test_accepted_row_at_another_address_is_a_disagreement(self):
        self.prove()
        self.call(ENTRY + 0x10, accepted=True)
        self.assertEqual(c.evaluate(self.ev)['accepted_disagreement'], ['caller'])

    def test_accepted_binding_is_never_overridden(self):
        self.prove()
        self.ev.anchors[M, '_sprintf'] = (ENTRY + 0x10, 0, 'function')
        self.call(ENTRY + 0x10)
        self.call(ENTRY, rid='other', start=0x1100)
        result = self.grade('caller', None)
        self.assertIsNone(result['grades'].get('other'))
        self.assertIn('X.DLL | _sprintf | accepted binding contradicts the library member', result['conflicts'])

    def test_accepted_data_binding_of_the_name_is_a_contradiction(self):
        self.prove()
        self.ev.anchors[M, '_sprintf'] = (ENTRY, 4, 'data')
        self.call()
        self.grade('caller', None)

    def test_conflicting_accepted_bindings_stay_a_conflict(self):
        self.prove()
        self.ev.anchor_conflicts[M, '_sprintf'] = dict(reason='accepted bindings disagree', category='address', alias_of=None,
                                                       records=[])
        self.call()
        self.grade('caller', None)

    def test_a_ledger_row_at_the_entry_is_reported(self):
        self.prove()
        self.ev.starts[M, ENTRY] = 'x.game_function'
        self.call()
        result = self.grade('caller', None)
        self.assertIn('X.DLL | _sprintf | callee recorded under another name', result['conflicts'])

    def test_a_row_of_the_same_name_must_be_equal_and_at_the_entry(self):
        self.prove()
        self.call()
        self.ev.functions[M, '_sprintf'] = [(ENTRY, 'x.sprintf', False)]
        self.grade('caller', None)
        self.ev.functions[M, '_sprintf'] = [(ENTRY + 0x10, 'x.sprintf', True)]
        self.grade('caller', None)

    def test_another_name_at_the_entry_gets_nothing(self):
        self.prove()
        self.call(name='_game_print')
        self.grade('caller', None)

    def test_data_use_of_the_name_is_a_kind_conflict(self):
        self.prove()
        self.row('reader', ref('_sprintf', ENTRY))
        result = self.grade('reader', None)
        self.assertIn('X.DLL | _sprintf | kind conflict', result['conflicts'])

    def test_pointer_in_a_table_needs_the_entry(self):
        self.prove()
        self.define('_good', 0x3010, LITERALS + addr(self.image.base + ENTRY), LITERALS + addr(0),
                    [pointer('_sprintf', 8, function=True)])
        self.define('_bad', 0x3040, LITERALS + addr(self.image.base + ENTRY + 4), LITERALS + addr(0),
                    [pointer('_sprintf', 8, function=True)])
        self.row('good', ref('_good', 0x3010))
        self.row('bad', ref('_bad', 0x3040), start=0x1100)
        self.grade('good', 'A')
        self.grade('bad', None)

    def test_file_local_function_is_another_identity(self):
        self.prove()
        found = ref('_sprintf', ENTRY, use='branch', function=True)
        self.row('caller', dict(found, key=(M, 'src/a.c', ('/O2',), '_sprintf')))
        self.grade('caller', None)

    def test_documents_must_agree(self):
        same = [(M, document(a=1)), (M, document(a=1, b=2)), ('Y.DLL', document(a=3))]
        self.assertEqual(c.library_entries(same), {(M, '_a'): 1, (M, '_b'): 2, ('Y.DLL', '_a'): 3})
        with self.assertRaises(ValueError):
            c.library_entries([(M, document(a=1)), (M, document(a=2))])

    def test_a_definition_in_an_object_is_found(self):
        symbols = dict(enumerate([
            dict(name='_own', storage=2, section=1, type=0x20, value=0), dict(name='_called', storage=2, section=0, type=0x20, value=0),
            dict(name='_local', storage=3, section=1, type=0x20, value=0), dict(name='_cell', storage=2, section=2, type=0, value=0)]))
        self.assertEqual(c.defined_functions(NS(coff=NS(symbols=symbols))), {'_own'})


class RecordedDocuments(unittest.TestCase):
    """A changed document never becomes evidence."""

    def check(self, change, module='ENG1.DLL'):
        source = c.ROOT / 'evidence/library_closure_eng1.json'
        if not (c.ROOT / 'assets/pc/HERCULES/ENG1.DLL').exists() or not c.library_closure.RTM.exists():
            self.skipTest('needs the original module and the pinned toolchain')
        value = json.loads(source.read_bytes())
        change(value)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'document.json'
            path.write_text(json.dumps(value), encoding='utf-8')
            return c.checked_library(path, module)

    def test_unchanged_document(self):
        module, found = self.check(lambda d: None)
        self.assertEqual((module, found['claims']['__allmul']['rva']), ('ENG1.DLL', 0x46580))

    def test_moved_claim(self):
        with self.assertRaisesRegex(ValueError, 'differs from a fresh derivation'):
            self.check(lambda d: d['claims']['__allmul'].update(rva=0x46590))

    def test_added_claim(self):
        with self.assertRaises(ValueError):
            self.check(lambda d: d['claims'].update(_game=dict(rva=0x1000)))

    def test_other_profile_target_and_module(self):
        with self.assertRaises(ValueError):
            self.check(lambda d: d.update(profile='x'))
        with self.assertRaises(ValueError):
            self.check(lambda d: d.update(target='assets/pc/HERCULES/ENG3.DLL'))
        with self.assertRaisesRegex(ValueError, 'does not describe'):
            self.check(lambda d: None, 'ENG3.DLL')


if __name__ == '__main__':
    unittest.main()
