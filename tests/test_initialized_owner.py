"""Independent owner placement controls over synthetic PE and COFF fixtures."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import struct
import tempfile
import unittest
from unittest.mock import patch

from test_consistency_cv4 import array, name, record
from test_file_data_owner import BASE, CALLER_RVA, DATA_RVA, PAYLOAD, caller_file, coff, image

from cv4_sizes import C11
from initialized_owner import PROFILE, relocated_compare, verify_disjoint, verify_identity
from coff import COFF
from pe import PE


SECOND = bytes(range(20, 32))


class InitializedOwnerTests(unittest.TestCase):
    def setUp(self):
        # The runner can redirect TEMP to a private, writable sandbox directory.
        temp = tempfile.TemporaryDirectory(prefix='initialized-owner-')
        self.addCleanup(temp.cleanup)
        root = self.root = Path(temp.name)
        self.native, self.owner, self.debug, self.caller = (
            root / name_ for name_ in ('native.dll', 'owner.obj', 'debug.obj', 'caller.obj'))
        self.make_owner()
        image(self.native, data=PAYLOAD + bytes(8) + SECOND)
        caller_file(self.caller)
        self.binding = dict(kind='data', data_profile=PROFILE, rva=DATA_RVA, size=8,
                            sha256=sha256(PAYLOAD).hexdigest(),
                            owner=dict(source='src/owner.c', flags=['/O2'], symbol='_table'),
                            evidence=['synthetic owner source'], references=[dict(offset=1, type=6, addend=0)])

    def make_owner(self, second_offset=16, size=8, relocations=()):
        symbols = [('_table', 0, 1, 0, 2), ('_second', second_offset, 1, 0, 2)]
        data = (b'.data', PAYLOAD + bytes(8) + SECOND, 0xc0400040, relocations)
        coff(self.owner, [data], symbols)
        debug_body = struct.pack('<IIH', 0x1000, 0, 0) + name(b'table')
        syms = (b'.debug$S', C11 + record(0x1008, debug_body), 0x42100040, [(12, 0, 11), (16, 0, 10)])
        types = (b'.debug$T', C11 + array(0x20, size), 0x42100040, [])
        coff(self.debug, [data, syms, types], symbols)

    def verify(self, binding=None):
        return verify_identity(PE(self.native), COFF(self.owner), COFF(self.debug), '_table',
                               self.binding if binding is None else binding)

    def compare(self, binding=None):
        return relocated_compare(self.caller, '_sample', self.native, CALLER_RVA, 6,
                                 dict(symbols={'_table': binding or self.binding}),
                                 {'_table': self.owner}, {}, {'_table': self.debug})

    def test_complete_comparator_with_mixed_section_owner(self):
        result = self.compare()
        self.assertTrue(result['relocated_equal'], result['errors'])
        self.assertEqual(result['data_checks'][0]['rva'], DATA_RVA)
        self.assertEqual(result['data_checks'][0]['bytes'], 8)

    def test_publication_digest_covers_full_reviewed_binding(self):
        from match import reference_digest

        binding = dict(symbols={'_table': self.binding})
        self.assertEqual(self.compare()['bindings_sha256'], reference_digest(binding))

    def test_swapped_symbol_is_refused_even_when_payload_pin_is_updated(self):
        swapped = deepcopy(self.binding)
        swapped['owner']['symbol'] = '_second'
        swapped['sha256'] = sha256(SECOND).hexdigest()
        with self.assertRaisesRegex(ValueError, 'same external COFF name'):
            self.verify(swapped)
        caller_file(self.caller)
        raw = self.caller.read_bytes().replace(b'_table\0\0', b'_other\0\0')
        self.caller.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'strong external COFF data symbol'):
            self.compare()

    def test_shifted_addend_even_when_object_and_record_agree(self):
        binding = deepcopy(self.binding)
        binding['references'][0]['addend'] = 1
        with self.assertRaisesRegex(ValueError, 'COFF symbol/type/addend'):
            self.compare(binding)
        caller_file(self.caller, code=b'\xa1' + struct.pack('<i', 1) + b'\xc3')
        with self.assertRaisesRegex(ValueError, 'Native initializer operand/fixup'):
            self.compare(binding)

    def test_distinct_placement_cannot_be_chosen_by_caller(self):
        proof = dict(self.binding, rva=DATA_RVA + 16)
        with self.assertRaisesRegex(ValueError, 'placement differs'):
            self.verify(proof)

    def test_wrong_size_cannot_consume_alignment_padding(self):
        proof = dict(self.binding, size=12, sha256=sha256(PAYLOAD + bytes(4)).hexdigest())
        with self.assertRaisesRegex(ValueError, 'exact CodeView extent'):
            self.verify(proof)

    def test_overlapping_cells_and_same_name_conflicts(self):
        self.make_owner(second_offset=4)
        with self.assertRaisesRegex(ValueError, 'overlaps another COFF symbol'):
            self.verify()
        for other, base, size in (('_other', DATA_RVA + 4, 8), ('_table', DATA_RVA + 32, 8),
                                  ('_table', DATA_RVA, 12)):
            with self.subTest(other=other, base=base, size=size):
                with self.assertRaisesRegex(ValueError, 'conflicts with another storage claim'):
                    verify_disjoint([('_table', self.binding), (other, dict(kind='data', rva=base, size=size))])
        verify_disjoint([('_table', self.binding), ('_table', dict(self.binding))])

    def test_stale_payload_pin(self):
        with self.assertRaisesRegex(ValueError, 'payload pin is stale'):
            self.verify(dict(self.binding, sha256='0' * 64))

    def test_stale_independent_source_pin(self):
        import match

        path = self.root / 'src/owner.c'
        path.parent.mkdir()
        path.write_text('int owner;', encoding='ascii')
        binding = self.root / 'bindings.json'
        binding.write_text(json.dumps(dict(schema=1, evidence_files={'src/owner.c': '0' * 64},
                                           functions={'synthetic': dict(symbols={'_table': self.binding})})),
                           encoding='ascii')
        with patch.object(match, 'ROOT', self.root):
            with self.assertRaisesRegex(ValueError, 'Independent reference evidence changed'):
                match.reference_inputs(binding, {'id': 'synthetic'})

    def test_duplicate_even_in_executable_section(self):
        image(self.native, window=PAYLOAD)
        with self.assertRaisesRegex(ValueError, 'multiple native placements'):
            self.verify()

    def test_native_fixups_required_and_payload_fixups_refused(self):
        image(self.native, relocations=False)
        with self.assertRaisesRegex(ValueError, 'requires original base relocations'):
            self.verify()
        image(self.native, fixups=[CALLER_RVA + 1, DATA_RVA - 1])
        with self.assertRaisesRegex(ValueError, 'native base relocation'):
            self.verify()
        image(self.native, fixups=[CALLER_RVA + 2])
        with self.assertRaisesRegex(ValueError, 'operand/fixup differs'):
            self.compare()

    def test_owner_relocation_refused(self):
        self.make_owner(relocations=[(7, 1, 6)])
        with self.assertRaisesRegex(ValueError, 'owner contains a relocation'):
            self.verify()

    def test_literal_mismatch_still_fails_full_compare(self):
        image(self.native, caller=b'\xa1' + struct.pack('<I', BASE + DATA_RVA) + b'\x90')
        self.assertFalse(self.compare()['relocated_equal'])
