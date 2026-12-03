"""ENG3 verified data bridge checks; never load the original module."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from eng1_section_image import Image, ORACLE_HASHES, load_image, prepare, sha


class Eng3SectionImageTests(unittest.TestCase):
    root = Path(__file__).resolve().parents[1]

    def test_hash_sections_and_every_relocation(self):
        oracle = self.root / 'assets/pc/HERCULES/ENG3.DLL'
        if not oracle.exists():
            self.skipTest('local ENG3 oracle unavailable')
        image = load_image(self.root, module='eng3')
        self.assertEqual(sha(oracle.read_bytes()), ORACLE_HASHES['eng3'])
        self.assertEqual(len(image.relocations), 2052)
        self.assertEqual(sum(image.contains(t) for t in image.relocations.values()), 613)
        self.assertTrue(all(image.contains(t) or image.code(t) for t in image.relocations.values()))
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            result = prepare(self.root, out, module='eng3')
            self.assertEqual(result['zero_fill_bytes'], 20276)
            self.assertFalse(result['semantic_data_ownership_recovered'])
            traps = (out / 'section_traps.c').read_text()
            self.assertNotIn('eng1_', traps)
            for target in set(image.relocations.values()):
                if image.code(target):
                    self.assertIn(f'eng3_section_missing_{target:08x}', traps)
                    self.assertIn(f'eng3_incomplete_behavior(0x{target:x}UL', traps)
            self.assertEqual(prepare(self.root, out, module='eng3'), result)
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                Image(oracle, module='eng1')

    def test_projection_preserves_existing_guards_and_one_provider(self):
        spec = importlib.util.spec_from_file_location('eng3_projection', self.root/'port/cmake/eng3_sources.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            module.bridge_main(self.root, out)
            header = (out/'aliases.h').read_text()
            self.assertIn('#define title_04b70 eng3_08610', header)
            self.assertIn('#define dispatch_local_02cb0 eng3_08050', header)
            self.assertNotIn('#define eng3_08050 ', header)
            title = (out/'src__title__u02b70.c').read_text()
            self.assertIn('void title_03100', title)
            self.assertNotIn('void title_03100(unsigned char *stream, TitleObject *obj, unsigned char count)\n{', title)
            guards = (out/'src__eng3__incomplete_targets.c').read_text()
            self.assertIn('eng3_incomplete_behavior(0x8610UL', guards)


if __name__ == '__main__':
    unittest.main()
