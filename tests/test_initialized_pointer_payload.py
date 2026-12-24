"""Controls for content-placed pointer payloads over synthetic PE and COFF."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import struct
import tempfile
import unittest

from test_consistency_cv4 import array, name, record
from test_file_data_owner import BASE, CALLER_RVA, DATA_RVA, caller_file, coff, image

from cv4_sizes import C11
from initialized_owner import POINTER_PAYLOAD, PROFILE, relocated_compare, verify_disjoint


FIRST = bytes(range(30, 42))
SECOND = bytes(range(60, 72))
FIRST_RVA = DATA_RVA + 16
SECOND_RVA = DATA_RVA + 32
POINTERS = struct.pack('<II', BASE + FIRST_RVA, BASE + SECOND_RVA + 2)


class InitializedPointerPayloadTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='initialized-pointer-payload-')
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.native, self.owner, self.debug, self.caller = (
            root / filename for filename in ('native.dll', 'owner.obj', 'debug.obj', 'caller.obj'))
        self.make_owner()
        self.make_image()
        caller_file(self.caller)
        children = {
            '_first': dict(rva=FIRST_RVA, size=len(FIRST), sha256=sha256(FIRST).hexdigest()),
            '_second': dict(rva=SECOND_RVA, size=len(SECOND), sha256=sha256(SECOND).hexdigest()),
        }
        self.binding = dict(kind='data', data_profile=PROFILE, rva=DATA_RVA, size=8,
                            sha256=sha256(POINTERS).hexdigest(),
                            owner=dict(source='src/owner.c', flags=['/O2'], symbol='_table'),
                            evidence=['synthetic complete pointer owner'],
                            references=[dict(offset=1, type=6, addend=0)],
                            pointer_payload=dict(profile=POINTER_PAYLOAD, children=children))

    def make_owner(self, rels=((0, 1, 6), (4, 2, 6)), addend=2):
        symbols = [('_table', 0, 1, 0, 2), ('_first', 16, 1, 0, 2), ('_second', 32, 1, 0, 2)]
        raw = struct.pack('<ii', 0, addend).ljust(16, b'\0') + FIRST.ljust(16, b'\0') + SECOND
        data = (b'.data', raw, 0xc0400040, rels)
        stream, uses = bytearray(C11), []
        for sym, display in enumerate((b'table', b'first', b'second')):
            at = len(stream)
            stream += record(0x1008, struct.pack('<IIH', 0x1000 + bool(sym), 0, 0) + name(display))
            uses.extend([(at + 8, sym, 11), (at + 12, sym, 10)])
        coff(self.owner, [data], symbols)
        coff(self.debug, [data, (b'.debug$S', stream, 0x42100040, uses),
                          (b'.debug$T', C11 + array(0x20, 8) + array(0x20, 12), 0x42100040, [])], symbols)

    def make_image(self, pointers=POINTERS, *, window=None, offsets=(0, 4), tail=b''):
        raw = pointers.ljust(16, b'\0') + FIRST.ljust(16, b'\0') + SECOND + tail
        image(self.native, data=raw, fixups=[CALLER_RVA + 1, *(DATA_RVA + off for off in offsets)], window=window)

    def compare(self, binding=None):
        return relocated_compare(self.caller, '_sample', self.native, CALLER_RVA, 6,
                                 dict(symbols={'_table': binding or self.binding}),
                                 {'_table': self.owner}, {}, {'_table': self.debug})

    def test_complete_comparison_and_independently_located_children(self):
        from match import reference_digest

        result = self.compare()
        self.assertTrue(result['relocated_equal'], result['errors'])
        self.assertEqual(result['data_checks'][0]['pointer_payload'], self.binding['pointer_payload'])
        self.assertEqual(result['bindings_sha256'], reference_digest(dict(symbols={'_table': self.binding})))

    def test_swapping_native_pointers_and_updating_hash_cannot_bind(self):
        swapping = POINTERS[4:] + POINTERS[:4]
        self.make_image(swapping)
        with self.assertRaisesRegex(ValueError, 'no native placement'):
            self.compare(dict(self.binding, sha256=sha256(swapping).hexdigest()))

    def test_wrong_addend_even_if_native_bytes_agree(self):
        self.make_owner(addend=len(SECOND))
        bad = struct.pack('<II', BASE + FIRST_RVA, BASE + SECOND_RVA + len(SECOND))
        self.make_image(bad)
        with self.assertRaisesRegex(ValueError, 'addend exceeds'):
            self.compare(dict(self.binding, sha256=sha256(bad).hexdigest()))

    def test_missing_extra_shifted_or_duplicate_loader_relocation(self):
        for offsets in ((0,), (0, 4, 6), (0, 3), (0, 4, 4)):
            with self.subTest(offsets=offsets):
                self.make_image(offsets=offsets)
                with self.assertRaisesRegex(ValueError, 'native base relocation'):
                    self.compare()

    def test_duplicate_parent_or_duplicate_child_outside_native_data(self):
        for duplicate in (POINTERS, FIRST):
            with self.subTest(duplicate=duplicate):
                self.make_image(window=duplicate)
                with self.assertRaisesRegex(ValueError, 'multiple native placements'):
                    self.compare()

    def test_recursive_relocated_child_and_unaligned_partial_field(self):
        for rels, error in (
                (((0, 0, 6), (4, 2, 6)), 'recursive'),
                (((0, 1, 6), (4, 2, 6), (16, 2, 6)), 'owner contains a relocation'),
                (((0, 1, 6), (6, 2, 6)), 'overlapping or recursive'),
                (((0, 1, 6), (3, 2, 6)), 'overlapping or recursive'),
                (((0, 1, 6), (4, 2, 20)), 'overlapping or recursive')):
            with self.subTest(rels=rels):
                self.make_owner(rels=rels)
                with self.assertRaisesRegex(ValueError, error):
                    self.compare()

    def test_child_pin_and_shared_claim_must_agree(self):
        changed = deepcopy(self.binding)
        changed['pointer_payload']['children']['_first']['rva'] += 1
        with self.assertRaisesRegex(ValueError, 'child inventory differs'):
            self.compare(changed)
        with self.assertRaisesRegex(ValueError, 'conflicts with another storage claim'):
            verify_disjoint([('_table', self.binding),
                             ('_other', dict(kind='data', rva=FIRST_RVA + 4, size=8))])

    def test_caller_cannot_move_independently_located_parent(self):
        shifted = DATA_RVA + 8
        code = b'\xa1' + struct.pack('<I', BASE + shifted) + b'\xc3'
        image(self.native, data=POINTERS.ljust(16, b'\0') + FIRST.ljust(16, b'\0') + SECOND,
              caller=code, fixups=[CALLER_RVA + 1, DATA_RVA, DATA_RVA + 4])
        with self.assertRaisesRegex(ValueError, 'placement differs'):
            self.compare(dict(self.binding, rva=shifted))
