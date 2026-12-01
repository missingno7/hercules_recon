"""Compiler-free regression tests. Run here or install as tests/test_funcdiff_frame.py."""
import importlib.util
from pathlib import Path
import struct
import sys
import os
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'recovery.json').is_file())
sys.path.insert(0, str(ROOT / 'scripts'))
candidate = HERE / 'funcdiff.py'
spec = importlib.util.spec_from_file_location('frame_candidate', candidate if candidate.is_file() else ROOT / 'scripts/funcdiff.py')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)


def analyze(raw, **kw):
    return f.frame_analyze(bytes.fromhex(raw), **kw)


def compare(a, b, **kw):
    return f.frame_correspondence(bytes.fromhex(a), bytes.fromhex(b), **kw)


class FrameTests(unittest.TestCase):
    def test_pushes_normalize_one_home(self):
        result = analyze('83 ec 08 8b 04 24 51 8b 44 24 04 59 83 c4 08 c3')
        self.assertEqual([r['entry_offset'] for r in result['events']], [-8, -8])
        self.assertEqual(result['slots'][0]['reads'], 2)

    def test_ebp_and_esp_alias(self):
        result = analyze('55 89 e5 83 ec 08 8b 45 fc 8b 44 24 04 c9 c3')
        self.assertTrue(result['ebp_frame'])
        self.assertEqual([r['entry_offset'] for r in result['events']], [-8, -8])

    def test_stdcall_cleanup(self):
        raw = '83 ec 04 51 e8 00 00 00 00 8b 04 24 83 c4 04 c3'
        self.assertIsNone(analyze(raw)['events'][0]['entry_offset'])
        self.assertEqual(analyze(raw, call_cleanup={4: 4})['events'][0]['entry_offset'], -4)

    def test_unknown_call_preserves_established_ebp(self):
        result = analyze('55 89 e5 e8 00 00 00 00 8b 45 fc 8b 04 24 c9 c3')
        self.assertEqual([r['entry_offset'] for r in result['events']], [-8, None])
        self.assertTrue(any('call cleanup unknown' in r['reason'] for r in result['warnings']))

    def test_branch_join_different_depth_is_unknown(self):
        # test eax,eax; je join; push ecx; join: mov eax,[esp]
        result = analyze('85 c0 74 01 51 8b 04 24 c3')
        self.assertIsNone(result['events'][0]['entry_offset'])

    def test_loop_fixed_point(self):
        result = analyze('83 ec 04 8b 04 24 49 75 fa 83 c4 04 c3')
        self.assertEqual(result['events'][0]['entry_offset'], -4)

    def test_dynamic_alignment_and_general_purpose_ebp(self):
        result = analyze('83 e4 f0 8b 04 24 89 c5 8b 45 fc c3')
        self.assertEqual([r['entry_offset'] for r in result['events']], [None])
        self.assertEqual(result['nonframe_ebp_references'], 1)

    def test_indexed_and_segmented_not_fabricated(self):
        result = analyze('8b 04 8c 64 8b 04 24 c3')
        self.assertEqual(len(result['events']), 1)
        self.assertTrue(result['events'][0]['indexed'])
        self.assertIsNone(result['events'][0]['entry_offset'])

    def test_rmw_and_x87(self):
        result = analyze('83 ec 08 ff 04 24 d9 04 24 d9 5c 24 04 83 c4 08 c3')
        self.assertEqual([r['mode'] for r in result['events']], ['RW', 'R', 'W'])
        self.assertEqual(result['slots'][0]['observed_references'], 3)

    def test_multiple_epilogues_do_not_leak_linear_depth(self):
        result = analyze('83 ec 04 85 c0 74 04 83 c4 04 c3 8b 04 24 83 c4 04 c3')
        self.assertEqual(result['events'][0]['entry_offset'], -4)

    def test_unreachable_and_indirect_jump(self):
        result = analyze('ff e0 8b 04 24 c3')
        self.assertIsNone(result['events'][0]['entry_offset'])
        self.assertTrue(result['warnings'])

    def test_subobject_widths_not_merged_as_variable_types(self):
        result = analyze('83 ec 04 8b 04 24 8a 04 24 c3')
        self.assertEqual(result['slots'][0]['widths'], [1, 4])

    def test_frame_size_and_order_diagnosis(self):
        report = compare('83 ec 08 8b 04 24 89 4c 24 04 c3', '83 ec 0c 8b 44 24 08 89 0c 24 c3')
        kinds = {r['kind'] for r in report['diagnoses']}
        self.assertTrue({'frame-size', 'slot-order', 'slot-placement'} <= kinds)

    def test_lifetime_difference_is_machine_candidate(self):
        report = compare('83 ec 04 89 04 24 8b 0c 24 c3', '83 ec 04 8b 04 24 8b 0c 24 c3')
        kinds = {r['kind'] for r in report['diagnoses']}
        self.assertIn('direct-byte-liveness', kinds)

    def test_reuse_many_to_one(self):
        report = compare('83 ec 08 8b 04 24 8b 0c 24 c3', '83 ec 08 8b 04 24 8b 4c 24 04 c3')
        self.assertIn('reuse-or-variable-structure', {r['kind'] for r in report['diagnoses']})

    def test_spill_vs_register_candidate(self):
        report = compare('8b 04 24 c3', '8b c1 c3')
        self.assertIn('spill-vs-register', {r['kind'] for r in report['diagnoses']})

    def test_ebp_movement_votes(self):
        report = compare('55 89 e5 8b 45 fc c9 c3', '55 89 e5 8b 45 f8 c9 c3')
        self.assertEqual(report['slot_votes'], {'-12': {-8: 1}})

    def test_exact_self_no_frame_difference(self):
        report = compare('55 89 e5 83 ec 08 8b 45 fc c9 c3', '55 89 e5 83 ec 08 8b 45 fc c9 c3')
        self.assertFalse(any(r['kind'] in {'frame-size', 'slot-placement', 'direct-byte-liveness'} for r in report['diagnoses']))

    def test_listing_names_and_bytes(self):
        listing = f.frame_listing('_x$ = -4\n_p PROC NEAR\n  00000\t8b 04 24\t mov eax, DWORD PTR _x$[esp+4]\n  00003\tc3\t ret 0\n_p ENDP\n', '_p')
        f._bind_frame_listing(listing, bytes.fromhex('8b 04 24 c3'), [])
        self.assertEqual(f.frame_analyze(bytes.fromhex('8b 04 24 c3'), listing=listing)['events'][0]['name'], '_x$')
        with self.assertRaisesRegex(ValueError, 'disagreement'):
            f._bind_frame_listing(listing, bytes.fromhex('8b 0c 24 c3'), [])

    def test_listing_continuation_and_padding(self):
        listing = f.frame_listing('_p PROC NEAR\n  00000\tc7 04 24 01 00\n\t00 00\t mov DWORD PTR [esp], 1\n  00007\tc3\t ret 0\n_p ENDP\n', '_p')
        f._bind_frame_listing(listing, bytes.fromhex('c7 04 24 01 00 00 00 c3 90'), [])
        with self.assertRaisesRegex(ValueError, 'non-padding'):
            f._bind_frame_listing(listing, bytes.fromhex('c7 04 24 01 00 00 00 c3 40'), [])

    def test_listing_rejects_fas_duplicate_and_gap(self):
        with self.assertRaisesRegex(ValueError, '/FAcs'):
            f.frame_listing('_p PROC NEAR\n mov eax, [esp]\n_p ENDP\n', '_p')
        text = '_p PROC NEAR\n  00001\tc3\t ret 0\n_p ENDP\n'
        listing = f.frame_listing(text, '_p')
        with self.assertRaisesRegex(ValueError, 'gaps'):
            f._bind_frame_listing(listing, bytes.fromhex('90 c3'), [])
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            f.frame_listing(text + text, '_p')

    def test_cv4_locals_and_types_bound_by_relocation(self):
        def rec(kind, payload):
            return struct.pack('<HH', len(payload)+2, kind) + payload
        proc = bytes(35) + b'\x01p'
        local = struct.pack('<iI', -4, 0x74) + b'\x01x'
        symbols = rec(0x100b, proc) + rec(0x1006, local) + rec(6, b'')
        obj = SimpleNamespace(sections=[dict(name='.debug$S', data=symbols,
                              relocations=[dict(offset=32, type=0xb, symbol='_p')])])
        rows = f.frame_cv4_locals(obj, '_p')
        self.assertEqual((rows[0]['name'], rows[0]['displacement'], rows[0]['size']), ('x', -4, 4))
        self.assertEqual(f.frame_cv4_locals(obj, '_other'), [])

    def test_cv4_truncated_fails_closed(self):
        obj = SimpleNamespace(sections=[dict(name='.debug$S', data=b'\x20\x00\x0b\x10', relocations=[])])
        with self.assertRaises(ValueError):
            f.frame_cv4_locals(obj, '_p')

    def test_cleanup_decorations_no_guess(self):
        self.assertEqual(f._frame_cleanup('_f@12'), 12)
        self.assertEqual(f._frame_cleanup('_f'), 0)
        self.assertEqual(f._frame_cleanup('?f@@YAHH@Z'), 0)
        self.assertIsNone(f._frame_cleanup('?f@C@@QAEHXZ'))

    def test_chkstk_explicit_input(self):
        report = analyze('b8 00 20 00 00 e8 00 00 00 00 8b 04 24 c3', call_cleanup={5: -8192})
        self.assertEqual(report['local_allocation'], 8192)
        self.assertEqual(report['events'][0]['entry_offset'], -8192)

    def test_scratch_push_allocation_and_interleaved_saves(self):
        report = analyze('51 8b 44 24 08 53 89 04 24 56 8b 4c 24 08 5e 5b 59 c3')
        self.assertEqual(report['local_allocation'], 4)
        self.assertEqual(report['saved_registers'], ['ebx', 'esi'])

    def test_isolated_commutative_reads_are_not_slot_reuse(self):
        common = '83 ec 08 8b 04 24 8b 54 24 04 8b 04 24 8b 54 24 04 '
        report = compare(common + '8b 44 24 04 8b 14 24 01 d0 c3',
                         common + '8b 04 24 8b 54 24 04 01 d0 c3')
        kinds = {r['kind'] for r in report['diagnoses']}
        self.assertIn('commutative-load-order', kinds)
        self.assertNotIn('reuse-or-variable-structure', kinds)
        self.assertNotIn('slot-placement', kinds)

    def test_compile_mode_preserves_metrics_and_enables_listing_and_sidecar(self):
        invocations = []
        def fake_compile(source, flags, toolchain):
            invocations.append(flags)
            for flag in flags:
                if flag.startswith('/Fa'):
                    Path(flag[3:]).write_text('_p PROC NEAR\n  00000\tc3\tret 0\n_p ENDP\n')
            return Path(source).with_suffix('.obj'), flags
        with tempfile.TemporaryDirectory(dir=HERE) as directory:
            with patch.object(f, 'ROOT', Path(directory)), patch.object(f, 'compile_source', fake_compile), patch.dict(os.environ, {'HERCULES_COMPILE_METRICS_DIR': 'work/campaign_m/compiler_events'}):
                _, objects, errors, calls = f._compile_groups([dict(source='p.c', flags=['/O2'])], frame=True, frame_debug=True)
                self.assertEqual(os.environ['HERCULES_COMPILE_METRICS_DIR'], 'work/campaign_m/compiler_events')
                self.assertFalse(errors)
                self.assertEqual(calls, 2)
                self.assertIn('/FAcs', invocations[0])
                self.assertIn('/Z7', invocations[1])
                self.assertIn('frame_listing', next(iter(objects.values())))

    def test_compile_failure_count_is_one(self):
        with patch.object(f, 'compile_source', side_effect=RuntimeError('failed')):
            _, objects, errors, calls = f._compile_groups([dict(source='p.c', flags=[])])
            self.assertEqual(calls, 1)
            self.assertEqual(len(errors), 1)
            self.assertFalse(objects)

    def test_debug_sidecar_cannot_attach_locations_when_code_differs(self):
        fake = Mock()
        fake.function.return_value = dict(data=b'\x90\xc3', relocations=[])
        section = dict(data=b'\xc3', relocations=[])
        record = dict(frame_listing='_p PROC NEAR\n  00000\tc3\tret 0\n_p ENDP\n', frame_debug_object='unused')
        result = {}
        with patch.object(f, 'COFF', return_value=fake), patch.object(f, 'frame_cv4_locals') as locals_:
            f._add_frame_report(result, dict(symbol='_p', rva='0x1000', target='unused'), record, {'functions': []}, b'\xc3', section)
            locals_.assert_not_called()
        self.assertFalse(result['frame']['debug_sidecar']['code_and_relocations_equal'])
        self.assertEqual(result['frame']['debug_locals'], [])

    def test_unmodeled_implicit_stack_writes_fail_closed(self):
        for raw in ('60 8b 04 24 c3', '94 8b 04 24 c3', '66 89 c4 8b 04 24 c3'):
            with self.subTest(raw=raw):
                report = analyze(raw)
                self.assertIsNone(report['events'][0]['entry_offset'])
                self.assertTrue(report['warnings'])

    def test_fpo_ebp_pointer_is_not_a_stack_home(self):
        result = analyze('8b 6c 24 04 8b 45 fc c3')
        self.assertEqual(len(result['events']), 1)
        self.assertEqual(result['events'][0]['entry_offset'], 4)
        self.assertEqual(result['nonframe_ebp_references'], 1)

    def test_exception_registration_is_separate_from_local_allocation(self):
        report = compare('64 a1 00 00 00 00 50 83 ec 04 c3', '83 ec 04 c3')
        kinds = {r['kind'] for r in report['diagnoses']}
        self.assertIn('exception-frame-structure', kinds)
        self.assertEqual(len(report['native']['seh_chain_operations']), 1)

    def test_zi_external_type_server_keeps_local_names_without_pdb(self):
        def rec(kind, payload):
            return struct.pack('<HH', len(payload)+2, kind) + payload
        data = (rec(0x100b, bytes(35)+b'\x01p') +
                rec(0x1006, struct.pack('<iI', -4, 0x1000)+b'\x01x') + rec(6,b''))
        obj = SimpleNamespace(sections=[dict(name='.debug$S',data=data,
                            relocations=[dict(offset=32,type=0xb,symbol='_p')]),
                            dict(name='.debug$T',data=f.C11+rec(0x16,bytes(8)+b'\x0aunused.pdb'),relocations=[])])
        local = f.frame_cv4_locals(obj,'_p')[0]
        self.assertEqual(local['name'],'x')
        self.assertIsNone(local['size'])
        self.assertIn('external PDB',local['type_scope'])


if __name__ == '__main__':
    unittest.main()
