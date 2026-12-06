"""Data-image regression checks; no original module is loaded or executed."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from coff import COFF
from eng1_section_image import Image, ORACLE_SHA256, audit_object, bind, coff_object, externalize, load_image, prepare, project_guards, sha


class SyntheticImage:
    def __init__(self):
        self.data = bytearray(256)
        self.data[32:36] = b'ABCD'
        self.relocations = {}
        self.pe = type('PE', (), {'image_base': 0x10000000})()

    def contains(self, rva, size=1):
        return size > 0 and 0 <= rva < rva+size <= 256


class SectionImageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def object(self, data, definitions, relocations=()):
        raw = bytearray(coff_object(data, definitions, relocations))
        # Independently delimited synthetic source contribution (as /Gw).
        flags = struct.unpack_from('<I', raw, 56)[0]
        struct.pack_into('<I', raw, 56, flags | 0x1000)
        path = self.directory / 'input.obj'
        path.write_bytes(raw)
        return path

    def test_coff_layout_aliases_relocations_and_determinism(self):
        definitions = {'_a': 32, '_b': 36, '_interior': 33}
        data = bytes(64)
        raw = coff_object(data, definitions, [(40, '_code'), (44, '_a')])
        self.assertEqual(raw, coff_object(data, definitions, [(40, '_code'), (44, '_a')]))
        path = self.directory / 'image.obj'
        path.write_bytes(raw)
        coff = COFF(path)
        self.assertFalse(any(s['flags'] & 0x20000000 for s in coff.sections))
        self.assertEqual({s['name']: s['value'] for s in coff.symbols.values() if s['section'] == 1}, definitions)
        self.assertEqual([r['symbol'] for r in coff.sections[0]['relocations']], ['_code', '_a'])

    def test_projection_consumes_every_canonical_alias(self):
        # An empty diagnostic bindings cache must still apply sources.json.
        import importlib.util
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location('eng1_projection', root/'port/cmake/eng1_sources.py')
        projection = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(projection)
        projection.main(root, self.directory/'projection', False, section_image=True)
        aliases = json.loads((root/'config/eng1/sources.json').read_bytes())['symbol_aliases']
        header = (self.directory/'projection/aliases.h').read_text()
        self.assertEqual(header, ''.join(f'#define {old} {value["provider"]}\n' for old, value in aliases.items()))

    def test_separate_oracle_root_keeps_candidate_configuration(self):
        root = self.directory/'candidate'
        (root/'config/eng1').mkdir(parents=True)
        (root/'config/eng1/section_image.json').write_text('{"embedded_data_spans": [{"rva": "0x2100"}]}')
        oracle = self.directory/'read-only-original'
        with self.assertRaisesRegex(ValueError, 'never enter assets'):
            prepare(root, oracle/'assets/build-output', oracle)
        archive = oracle/'assets/checked.lib'
        archive.parent.mkdir(parents=True)
        archive.write_bytes(b'ORACLE INPUT')
        with self.assertRaisesRegex(ValueError, 'never enter assets'):
            bind(root, self.directory/'build', [], archive, original_root=oracle)
        self.assertEqual(archive.read_bytes(), b'ORACLE INPUT')
        with patch('eng1_section_image.Image') as image:
            load_image(root, oracle)
            image.assert_called_once_with(oracle/'assets/pc/HERCULES/ENG1.DLL', [{'rva': '0x2100'}])

    def test_exact_initializer_externalized_and_erased(self):
        path = self.object(b'ABCD', {'_a': 0})
        image = SyntheticImage()
        coff, checks, errors, ranges = audit_object(path, image, {'_a': 32}, {}, {})
        self.assertEqual(errors, [])
        self.assertEqual(checks[0]['size'], 4)
        bound = self.directory / 'bound.obj'
        bound.write_bytes(externalize(path, coff, ranges, {'_a': 32}, {}, 0))
        result = COFF(bound)
        self.assertEqual(result.sections[0]['data'], b'')
        self.assertEqual(result.sections[0]['size'], 0)
        symbol = next(s for s in result.symbols.values() if s['name'] == '_a')
        self.assertEqual((symbol['section'], symbol['value']), (0, 0))

    def test_mismatch_reports_first_native_byte(self):
        path = self.object(b'ABXD', {'_a': 0})
        _, checks, errors, _ = audit_object(path, SyntheticImage(), {'_a': 32}, {}, {})
        self.assertEqual(checks, [])
        self.assertIn('RVA 0x22: source 58, original 43', errors[0]['error'])

    def test_logical_coff_length_excludes_raw_padding(self):
        raw = bytearray(coff_object(b'ABCD\0\0\0\0', {'_a': 0}, []))
        symptr = struct.unpack_from('<I', raw, 8)[0]
        strings = raw[symptr+18:]
        # A section auxiliary length of four, with eight file-backed bytes.
        section_symbol = struct.pack('<8sIhHBB', b'.hdata\0\0', 0, 1, 0, 3, 1)
        auxiliary = struct.pack('<I', 4)+bytes(14)
        raw = raw[:symptr+18]+section_symbol+auxiliary+strings
        struct.pack_into('<I', raw, 12, 3)
        path = self.directory/'padded.obj'
        path.write_bytes(raw)
        _, checks, errors, _ = audit_object(path, SyntheticImage(), {'_a': 32}, {}, {})
        self.assertEqual(errors, [])
        self.assertEqual(checks[0]['size'], 4)

    def test_guard_projection_routes_prefix_failures_through_read_policy(self):
        text = ('void eng1_guard_initial_read(const void *base, unsigned long index, unsigned long stride, '
                'unsigned long width, const char *site)\n{\n    if (outside_prefix())\n'
                '        eng1_incomplete_behavior(0x4fec0UL, site);\n}\n')
        projected = project_guards(text, 'src/eng1/initial_read_guards.c', self.directory/'section_image.h')
        # The measured-prefix check still decides; it no longer short-circuits
        # on image coverage, and its failure reaches the shared read policy.
        self.assertNotIn('eng1_section_readable', projected)
        self.assertIn('eng1_image_guard_access(base, (long long)index, stride, width, site);', projected)
        self.assertIn('if (outside_prefix())\n        eng1_image_guard_failure(0x4fec0UL, site);', projected)
        self.assertIn('#include "read_policy.h"', projected)
        self.assertIn('eng1_unproven_read(object_rva, eng1_image_guard_caller, object_rva', projected)
        self.assertNotIn('eng1_incomplete_behavior(', projected)
        self.assertEqual(project_guards(text, 'src/eng1/actor_control_tail.c', self.directory/'x.h'), text)
        with self.assertRaises(ValueError):
            project_guards(text.replace('eng1_incomplete_behavior', 'other'), 'src/eng1/initial_read_guards.c',
                           self.directory/'section_image.h')

    def test_relocated_initializer_checks_exact_target_and_cells(self):
        image = SyntheticImage()
        image.relocations[32] = 96
        struct.pack_into('<I', image.data, 32, 0x10000060)
        path = self.object(bytes(4), {'_a': 0}, [(0, '_target')])
        _, checks, errors, _ = audit_object(path, image, {'_a': 32, '_target': 96}, {}, {})
        self.assertEqual(errors, [])
        self.assertTrue(checks[0]['exact'])
        _, _, errors, _ = audit_object(path, image, {'_a': 32, '_target': 100}, {}, {})
        self.assertIn('Initializer mismatch', errors[0]['error'])
        image.relocations.clear()
        _, _, errors, _ = audit_object(path, image, {'_a': 32, '_target': 96}, {}, {})
        self.assertIn('Unexpected initializer relocation', errors[0]['error'])

    def test_unresolved_pointer_is_an_error(self):
        image = SyntheticImage()
        image.relocations[32] = 96
        struct.pack_into('<I', image.data, 32, 0x10000060)
        path = self.object(bytes(4), {'_a': 0}, [(0, '_unknown')])
        _, _, errors, _ = audit_object(path, image, {'_a': 32}, {}, {})
        self.assertIn('Unresolved initializer relocation', errors[0]['error'])

    def test_retired_initializer_declaration_is_removed_without_a_dummy(self):
        image = SyntheticImage()
        image.relocations[32] = 96
        struct.pack_into('<I', image.data, 32, 0x10000060)
        path = self.object(bytes(4), {'_a': 0}, [(0, '_target')])
        symbols = {'_a': 32, '_target': 96}
        coff, _, errors, ranges = audit_object(path, image, symbols, {}, {})
        self.assertEqual(errors, [])
        pruned = []
        bound = self.directory/'bound.obj'
        bound.write_bytes(externalize(path, coff, ranges, symbols, {}, 0, pruned))
        self.assertEqual(pruned, ['_target'])
        self.assertNotIn('_target', [s['name'] for s in COFF(bound).symbols.values()])

    def test_live_reference_prevents_declaration_pruning(self):
        image = SyntheticImage()
        image.relocations[32] = 96
        struct.pack_into('<I', image.data, 32, 0x10000060)
        path = self.object(bytes(8), {'_a': 0, '_keep': 4}, [(0, '_target'), (4, '_target')])
        symbols = {'_a': 32, '_target': 96}
        coff, _, errors, ranges = audit_object(path, image, symbols, {}, {})
        self.assertEqual(errors, [])
        pruned = []
        bound = self.directory/'bound.obj'
        bound.write_bytes(externalize(path, coff, ranges, symbols, {}, 0, pruned))
        self.assertEqual(pruned, [])
        self.assertEqual(COFF(bound).sections[0]['relocations'][0]['symbol'], '_target')

    def test_unknown_referenced_data_fails_and_removes_unchecked_archive(self):
        path = self.object(bytes(4), {'_unknown_data': 0}, [(0, '_unknown_data')])
        output = self.directory/'work/out'
        output.mkdir(parents=True)
        archive = output/'unchecked.lib'
        archive.write_bytes(b'UNCHECKED')
        with patch('eng1_section_image.load_image', return_value=SyntheticImage()), \
             patch('eng1_section_image.identities', return_value=({}, {}, {}, {})):
            with self.assertRaisesRegex(ValueError, 'section data findings'):
                bind(self.directory, output, [path], archive)
        self.assertFalse(archive.exists())
        result = json.loads((output/'section_binding.json').read_bytes())
        self.assertIn('no original RVA/image identity', result['errors'][0]['error'])

    def test_allocation_span_is_not_trimmed_to_measured_prefix(self):
        path = self.object(b'ABCD', {'_a': 0, '_b': 2})
        _, checks, errors, _ = audit_object(path, SyntheticImage(), {'_a': 32}, {'_a': 1}, {})
        self.assertEqual(errors, [])
        self.assertEqual(checks[0]['size'], 2)
        self.assertIn('semantic extent unproved', checks[0]['extent_scope'])

    def test_oracle_hash_and_virtual_tail(self):
        root = Path(__file__).resolve().parents[1]
        with self.assertRaisesRegex(ValueError, 'never enter assets'):
            prepare(root, root/'assets')
        with self.assertRaisesRegex(ValueError, 'build tree'):
            prepare(root, root/'src/eng1')
        oracle = root / 'assets/pc/HERCULES/ENG1.DLL'
        if not oracle.exists():
            self.skipTest('local read-only ENG1 oracle unavailable')
        image = Image(oracle)
        self.assertEqual(sha(oracle.read_bytes()), ORACLE_SHA256)
        self.assertEqual(len(image.relocations), 5368)
        for sec in image.sections:
            start = sec['virtual_address']
            raw_size = sec['raw_size']
            self.assertEqual(image.data[start:start+raw_size], image.pe.read_rva(start, raw_size))
            self.assertFalse(any(image.data[start+raw_size:start+sec['virtual_size']]))
        self.assertFalse(any(image.data[:min(s['virtual_address'] for s in image.sections)]))
        first = prepare(root, self.directory)
        configured = load_image(root)
        self.assertTrue(configured.contains(0x2100, 127))
        self.assertFalse(configured.code(0x2100))
        self.assertEqual(configured.data[0x2100:0x217f], image.pe.read_rva(0x2100, 127))
        files = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        self.assertEqual(prepare(root, self.directory), first)
        self.assertEqual({p.name: p.read_bytes() for p in self.directory.iterdir()}, files)
        self.assertEqual(first['zero_fill_bytes'], 24152)
        corrupt = self.directory / 'wrong.dll'
        corrupt.write_bytes(oracle.read_bytes()[:-1]+b'!')
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            Image(corrupt)


if __name__ == '__main__':
    unittest.main()
