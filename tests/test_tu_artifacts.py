"""Contract tests for the shared diagnostic TU/artifact and packet primitives."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import tu_artifacts as tu


ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / 'work' / 'a12b'


class TUArtifactTests(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'unit.c'
        self.source.write_text('int unit(void) { return 1; }\n', encoding='utf-8')

    def test_domain_separation_and_diagnostic_dependency_invalidation(self):
        cache = self.root / 'cache'
        inputs = {'source': 'a', 'header': 'h1', 'parser': 1}
        first = tu.content_key('funcdiff-row-v1', inputs)
        other_domain = tu.content_key('residual-report-v1', inputs)
        self.assertNotEqual(first, other_domain)
        value, key = tu.diagnostic_get('funcdiff-row-v1', inputs, cache_root=cache)
        self.assertIsNone(value)
        self.assertEqual(key, first)
        tu.diagnostic_put('funcdiff-row-v1', key, {'obligation': 'reference-only'}, cache_root=cache)
        self.assertEqual(tu.diagnostic_get('funcdiff-row-v1', inputs, cache_root=cache)[0],
                         {'obligation': 'reference-only'})
        changed = dict(inputs, header='h2')
        self.assertIsNone(tu.diagnostic_get('funcdiff-row-v1', changed, cache_root=cache)[0])

    def test_bundle_builds_object_listing_and_inventory_once(self):
        cache = self.root / 'cache'
        calls = []
        identity = {'identity': hashlib.sha256(b'input').hexdigest(), 'payload': {'flags': ['/O2']}}

        def fake_compile(source, flags, toolchain):
            calls.append((str(source), tuple(flags)))
            listing = Path(next(flag[3:] for flag in flags if flag.startswith('/Fa')))
            listing.write_text('0000 90 nop\n', encoding='ascii')
            obj = listing.parent / 'candidate.obj'
            obj.write_bytes(b'fake object bytes')
            return obj, ['fake compiler', *flags]

        with patch.object(tu, 'input_identity', return_value=identity), \
             patch.object(tu, 'inspect_object', return_value={'sections': [], 'symbols': [],
                 'inventory_sha256': hashlib.sha256(b'inventory').hexdigest()}):
            cold, cold_hit = tu.build_bundle(self.source, ['/O2'], cache_root=cache,
                                             compile_fn=fake_compile)
            hot, hot_hit = tu.build_bundle(self.source, ['/O2'], cache_root=cache,
                                           compile_fn=fake_compile)

        self.assertFalse(cold_hit)
        self.assertTrue(hot_hit)
        self.assertEqual(len(calls), 1)
        self.assertEqual(cold['cache_key'], hot['cache_key'])
        self.assertEqual(cold['object_sha256'], hot['object_sha256'])
        self.assertEqual(cold['listing_sha256'], hot['listing_sha256'])
        self.assertEqual(Path(hot['object_path']).read_bytes(), b'fake object bytes')
        self.assertEqual(Path(hot['listing_path']).read_text(encoding='ascii'), '0000 90 nop\n')
        with patch.object(tu, 'input_identity', return_value=identity), \
             patch.object(tu, 'inspect_object', return_value={'sections': [], 'symbols': [],
                 'inventory_sha256': hashlib.sha256(b'inventory').hexdigest()}):
            Path(hot['object_path']).write_bytes(b'corrupted object')
            repaired, repaired_hit = tu.build_bundle(self.source, ['/O2'], cache_root=cache,
                                                     compile_fn=fake_compile)
        self.assertFalse(repaired_hit)
        self.assertEqual(len(calls), 2)
        self.assertEqual(Path(repaired['object_path']).read_bytes(), b'fake object bytes')

    def test_input_identity_tracks_header_content_and_search_membership(self):
        import match
        headers = self.root / 'include'
        headers.mkdir()
        header = headers / 'types.h'
        header.write_text('typedef int UnitType;\n', encoding='utf-8')
        self.source.write_text('#include "types.h"\nint unit(void) { return sizeof(UnitType); }\n', encoding='utf-8')
        flags = ['/O2', '/I' + str(headers.resolve())]
        first = tu.input_identity(self.source, flags, match.DEFAULT_TOOLCHAIN)
        header.write_text('typedef long UnitType;\n', encoding='utf-8')
        second = tu.input_identity(self.source, flags, match.DEFAULT_TOOLCHAIN)
        self.assertNotEqual(first['identity'], second['identity'])
        (headers / 'shadow.h').write_text('/* membership only */\n', encoding='utf-8')
        third = tu.input_identity(self.source, flags, match.DEFAULT_TOOLCHAIN)
        self.assertNotEqual(second['identity'], third['identity'])

    def test_obligation_classification_and_decode_coverage(self):
        equal = tu.typed_obligation({
            'classes': {'identical': 1, 'relocation-operand only': 1},
            'size_equal': True, 'native_instruction_count': 2, 'compiled_instruction_count': 2,
            'native_size': 2, 'compiled_size': 2,
            'listing': [
                {'class': 'identical', 'native_bytes': '90', 'compiled_bytes': '90',
                 'native_instruction': 'nop', 'compiled_instruction': 'nop'},
                {'class': 'relocation-operand only', 'native_bytes': 'e800000000',
                 'compiled_bytes': 'e800000000', 'native_instruction': 'call 0x5',
                 'compiled_instruction': 'call 0x5'},
            ],
        })
        self.assertEqual(equal['kind'], 'reference-only')
        self.assertTrue(equal['instruction_equal'])
        self.assertEqual(equal['route'], 'reference_work')

        partial = tu.typed_obligation({
            'classes': {'unaligned': 1}, 'size_equal': True,
            'native_instruction_count': 0, 'compiled_instruction_count': 1,
            'native_size': 1, 'compiled_size': 1,
            'listing': [{'class': 'unaligned', 'native_bytes': '0f',
                         'compiled_bytes': '90', 'native_instruction': '<undecoded: 0f>',
                         'compiled_instruction': 'nop'}],
        })
        self.assertEqual(partial['kind'], 'unknown')
        self.assertEqual(partial['decode_coverage']['native']['decoded_bytes'], 0)
        self.assertFalse(partial['decode_coverage']['native']['complete'])

    def test_packet_caps_examples_and_keeps_target_listing_outside_task_budget(self):
        packet = tu.compact_task_packet(
            task={'id': 'fixture.unit', 'status': 'CODEGEN_SIMILAR'},
            target_listing=[{'offset': '0x0', 'instruction': 'ret'}],
            compact_diff={'class': 'relocation-operand only'},
            first_obligation={'kind': 'reference-only', 'instruction_equal': True},
            resolved_examples=[{'id': 'example.one'}, {'id': 'example.two'}, {'id': 'extra'}])
        self.assertEqual(len(packet['resolved_examples']), 2)
        self.assertTrue(packet['target_listing_tokens_excluded'])
        self.assertLessEqual(packet['task_token_estimate'], 3000)
        self.assertEqual(packet['target_listing'][0]['instruction'], 'ret')
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            tu.compact_task_packet(task={'details': 'x' * 10000}, token_limit=20)


if __name__ == '__main__':
    unittest.main()
