import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import readme_progress as progress

LIBRARY = {name: dict(text_bytes=0x300, library_block=['0x1200', '0x1300']) for _, name in progress.MODULES}


def row(rva, size, status, module='TITLE.DLL'):
    return dict(target='assets/pc/HERCULES/' + module, rva=hex(rva), size=size, status=status)


class ReadmeProgress(unittest.TestCase):
    def test_denominator_excludes_library_and_keeps_unrecorded_code(self):
        rows = [row(0x1000, 0x80, 'FUNCTION_MATCH_RELOCATED'), row(0x1100, 0x40, 'CODEGEN_SIMILAR'),
                row(0x1140, 0x20, 'RECONSTRUCTED')]
        title = progress.measure(rows, LIBRARY)[1]
        self.assertEqual((title['total_bytes'], title['strict_bytes'], title['equal_bytes']), (0x200, 0x80, 0x40))
        self.assertEqual((title['strict'], title['functions'], title['recorded_bytes']), (1, 3, 0xe0))

    def test_bad_extents_are_refused(self):
        for rows in ([row(0x1000, 0x80, 'FUNCTION_MATCH'), row(0x1040, 0x80, 'FUNCTION_MATCH')],
                     [row(0x11f0, 0x20, 'FUNCTION_MATCH')]):
            with self.assertRaises(ValueError):
                progress.measure(rows, LIBRARY)

    def test_unfinished_work_never_shows_as_complete(self):
        self.assertEqual(progress.percent(99999, 100000), 99.9)
        self.assertIn('░', progress.bar(99999, 100000))
        self.assertNotIn('░', progress.bar(5, 5))

    def test_readme_table_is_current(self):
        text = progress.README.read_text(encoding='utf-8')
        self.assertEqual(progress.replace(text, progress.section()), text, 'run scripts/readme_progress.py')


if __name__ == '__main__':
    unittest.main()
