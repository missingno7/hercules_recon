"""The /Gy exception of the natural link: one file, one flag set, evidence repeated on every build."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import linked  # noqa: E402
import sound_section  # noqa: E402
from coff import COFF  # noqa: E402
from match import DEFAULT_TOOLCHAIN, compile_source  # noqa: E402
from pe import PE  # noqa: E402

KEY = ('ENG3.DLL', 'src/eng1/sound_od.c')
KNOWN = sound_section.UNITS[KEY]
TARGET = ROOT / 'assets/pc/HERCULES/ENG3.DLL'
HAVE = (DEFAULT_TOOLCHAIN / 'bin/cl.exe').is_file() and TARGET.is_file()


def item(**change):
    return dict(dict(source=KEY[1], flags=['/Od', '/DENGINE3'], code_sections=sound_section.PROFILE), **change)


class ScopeTests(unittest.TestCase):
    def test_only_one_unit_is_admitted(self):
        self.assertEqual([KEY], list(sound_section.UNITS))
        self.assertIs(KNOWN, sound_section.unit('ENG3.DLL', item()))

    def test_ordinary_objects_keep_gy(self):
        plain = dict(source='src/eng3/x.c', flags=['/O2'])
        self.assertIsNone(sound_section.unit('ENG3.DLL', plain))
        with patch.object(linked, 'compile_source', return_value=('obj', [])) as ordinary, \
                patch.object(sound_section, 'compile_unit') as special:
            linked.compile_object('ENG3.DLL', plain, None)
        ordinary.assert_called_once()
        special.assert_not_called()

    def test_every_other_request_refuses(self):
        for module, request in [('ENG1.DLL', item()), ('TITLE.DLL', item()),
                                ('ENG3.DLL', item(source='src/eng3/x.c')),
                                ('ENG3.DLL', item(flags=['/O2', '/DENGINE3'])),
                                ('ENG3.DLL', item(flags=['/Od'])), ('ENG3.DLL', item(flags=None)),
                                ('ENG3.DLL', item(code_sections='other')), ('ENG3.DLL', item(code_sections=None)),
                                ('ENG3.DLL', item(code_sections=False))]:
            with self.subTest(module=module, request=request), self.assertRaisesRegex(ValueError, 'reviewed sound unit'):
                sound_section.unit(module, request)


@unittest.skipUnless(HAVE, 'pinned toolchain or original image not installed')
class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = PE(TARGET)
        cls.obj, cls.command = sound_section.compile_unit(ROOT / KEY[1], KNOWN['flags'])
        cls.data = cls.obj.read_bytes()
        offset = 20 + struct.unpack_from('<H', cls.data, 16)[0]
        headers = [offset + 40 * i for i in range(struct.unpack_from('<H', cls.data, 2)[0])]
        cls.header = next(h for h in headers if cls.data[h:h + 8].rstrip(b'\0') == b'.text')
        cls.raw, cls.relocs = struct.unpack_from('<II', cls.data, cls.header + 20)
        cls.fields = [r['offset'] for s in COFF(cls.obj).sections if s['name'] == '.text' for r in s['relocations']]

    def refused(self, pattern, at, value):
        changed = bytearray(self.data)
        self.assertNotEqual(bytes(changed[at:at + len(value)]), value)
        changed[at:at + len(value)] = value
        with tempfile.TemporaryDirectory(dir=self.obj.parent) as directory:
            path = Path(directory) / 'changed.obj'
            path.write_bytes(changed)
            with self.assertRaisesRegex(ValueError, pattern):
                sound_section.check(path, KNOWN, self.original)

    def test_current_source_holds_the_evidence(self):
        self.assertNotIn('/Gy', self.command)
        sound_section.check(self.obj, KNOWN, self.original)

    def test_gy_object_refuses(self):
        obj, _ = compile_source(ROOT / KEY[1], KNOWN['flags'])
        with self.assertRaisesRegex(ValueError, 'one ordinary code section'):
            sound_section.check(obj, KNOWN, self.original)

    def test_one_changed_code_byte_refuses(self):
        at = next(i for i in range(KNOWN['size']) if all(not f <= i < f + 4 for f in self.fields))
        self.refused('outside its relocations', self.raw + at, bytes([self.data[self.raw + at] ^ 1]))

    def test_moved_relocation_refuses(self):
        first = struct.unpack_from('<I', self.data, self.relocs)[0]
        self.refused('outside its relocations|other absolute references', self.relocs, struct.pack('<I', first + 1))

    def test_unsupported_relocation_type_refuses(self):
        self.refused('Unsupported relocation', self.relocs + 8, struct.pack('<H', 7))

    def test_absolute_field_turned_relative_refuses(self):
        index = next(i for i in range(len(self.fields))
                     if struct.unpack_from('<H', self.data, self.relocs + 10 * i + 8)[0] == sound_section.DIR32)
        self.refused('other absolute references', self.relocs + 10 * index + 8,
                     struct.pack('<H', sound_section.REL32))

    def test_other_original_extent_refuses(self):
        for change in (dict(size=KNOWN['size'] - 1), dict(rva=KNOWN['rva'] + 16)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                sound_section.check(self.obj, dict(KNOWN, **change), self.original)

    def test_link_gate_reports_failed_evidence(self):
        with patch.object(sound_section, 'check', side_effect=ValueError('no evidence')), \
                self.assertRaisesRegex(linked.LinkRefused, 'no evidence'):
            linked.compile_object('ENG3.DLL', item(), self.original)


if __name__ == '__main__':
    unittest.main()
