"""Structural member inputs preserve real includes and declarators; no compiler padding."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from member_storage import in_place_member_input


class InPlaceMemberInputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.header = self.root / 'owner.h'
        self.header.write_text('typedef union Owner { char bytes[8]; } Owner;\n'
                               'extern signed char first;\nextern unsigned short words[3];\n')
        self.source = self.root / 'caller.c'
        self.source.write_text('extern signed char first;\n'
                               'extern unsigned short words[3];\n'
                               'unsigned long use(void) { return sizeof(words)+first+words[0]; }\n'
                               '#include "owner.h"\n')
        self.interface = dict(header=self.header, type='Owner', symbol='_owner',
                              macros={'first': 'fields.first', 'words': 'fields.words'},
                              layout={'members': {'fields.first': {'offset': 0, 'size': 1},
                                                  'fields.words': {'offset': 2, 'size': 6}}})
        self.context = patch('match.compile_inputs', return_value={self.source: '', self.header: ''})
        self.context.start()
        self.addCleanup(self.context.stop)

    def rewrite(self):
        return in_place_member_input(self.source, ['/O2'], self.interface, self.root)

    def test_header_stays_after_body_and_first_storage_is_owner(self):
        text, receipt = self.rewrite()
        self.assertIn('extern union Owner owner;', text)
        self.assertLess(text.index('extern union Owner owner;'), text.index('extern unsigned short words[3];'))
        self.assertLess(text.index('unsigned long use(void)'), text.index('#include "owner.h"'))
        self.assertEqual(text.count('#include "owner.h"'), 1)
        self.assertNotIn('typedef', text)
        self.assertNotIn('padding', text)
        self.assertEqual(receipt['migrated_declaration'], 'first')

    def test_array_remains_array_lvalue_for_sizeof(self):
        text, receipt = self.rewrite()
        self.assertIn('(*(unsigned short (*)[3])((unsigned char *)&owner+0x2))', text)
        self.assertIn('return sizeof(words)+first+words[0];', text)
        self.assertLess(text.index('#undef words'), text.index('#include "owner.h"'))
        self.assertEqual(receipt['early_views'][1]['size'], 6)

    def test_complete_header_must_supply_migrated_declaration(self):
        self.header.write_text('typedef union Owner { char bytes[8]; } Owner;\n')
        with self.assertRaisesRegex(ValueError, 'supply the migrated'):
            self.rewrite()

    def test_repeated_header_is_refused(self):
        self.source.write_text(self.source.read_text()+'#include "owner.h"\n')
        with self.assertRaisesRegex(ValueError, 'one direct'):
            self.rewrite()

    def test_nonliteral_extent_is_refused(self):
        self.source.write_text(self.source.read_text().replace('words[3]', 'words[CAPACITY]'))
        with self.assertRaisesRegex(ValueError, 'declarator'):
            self.rewrite()

    def test_caller_without_existing_header_uses_legacy_exact_or_fail_path(self):
        self.source.write_text('extern signed char first;\n')
        self.assertIsNone(self.rewrite())


if __name__ == '__main__':
    unittest.main()
