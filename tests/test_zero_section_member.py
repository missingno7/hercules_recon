"""Synthetic COFF, CodeView and PE controls for external zero-section members."""
import copy
import struct
import unittest
from pathlib import Path
from unittest.mock import patch

from test_binding_rename import OwnerFixture, sha, write_common
from test_consistency_cv4 import name, record
from test_matching import workspace_temporary_directory
from test_zero_storage import fixture_caller, fixture_pe, fixture_zero_section

import binding_rename
import fixed_disp32
import local_byte_tables
import member_compare
import repin
import zero_section_member as member
from cv4_sizes import C11


def owner_object(path, symbol='_cell', *, following=8, extent_type=None, inside=None,
                 duplicate=False, section_reloc=False, comdat=False, storage=2):
    """Write .bss and optionally a real relocated CodeView data record."""
    names = [('_lead', 0, 3), (symbol, 4, storage), ('_next', following, 2)]
    if inside is not None:
        names.append(('_inside', inside, 3))
    if duplicate:
        names.append((symbol, 16, 2))
    debug = extent_type is not None
    header = 20 + 40 * (1 + debug)
    blob = bytearray()
    bss_reloc = struct.pack('<IIH', 0, 1, 6) if section_reloc else b''
    flags = 0xc0300080 | (0x1000 if comdat else 0)
    sections = struct.pack('<8sIIIIIIHHI', b'.bss', 0, 0, 20, 0, header if bss_reloc else 0,
                           0, bool(bss_reloc), 0, flags)
    blob.extend(bss_reloc)
    if debug:
        stream = C11 + record(0x1008, struct.pack('<IIH', extent_type, 0, 0) + name(b'cell'))
        rels = struct.pack('<IIHIIH', 12, 1, 11, 16, 1, 10)
        offset = header + len(blob)
        sections += struct.pack('<8sIIIIIIHHI', b'.debug$S', 0, 0, len(stream), offset, offset + len(stream),
                                0, 2, 0, 0x42100040)
        blob.extend(stream + rels)
    symbols = b''.join(struct.pack('<8sIhHBB', symbol.encode(), value, 1, 0, storage, 0)
                       for symbol, value, storage in names)
    path.write_bytes(struct.pack('<HHIIIHH', 0x14c, 1 + debug, 0, header + len(blob), len(names), 0, 0)
                     + sections + blob + symbols + struct.pack('<I', 4))


class ObjectChecks(unittest.TestCase):
    def setUp(self):
        scratch = workspace_temporary_directory('zero-section-member-')
        self.addCleanup(scratch.cleanup)
        root = Path(scratch.name)
        self.obj, self.debug = root / 'owner.obj', root / 'debug.obj'
        self.caller, self.target = root / 'caller.obj', root / 'native.dll'
        fixture_caller(self.caller)
        identity = fixture_pe(self.target)
        self.record = dict(kind='bss', size=4, rva=0x2200, owner_storage=member.PROFILE,
                           owner=dict(source='src/owner.c', flags=[], symbol='_cell'),
                           section_member=dict(offset=4, section_size=20, offsets=[0, 4, 8]), identity=identity,
                           references=[dict(offset=1, type=6, addend=0)], evidence=['independent fixture'])
        self.write()

    def write(self, extent_type=0x74, **kwargs):
        owner_object(self.obj, **kwargs)
        owner_object(self.debug, extent_type=extent_type, **kwargs)

    def verify(self, comparator=fixed_disp32):
        return comparator.relocated_compare(self.caller, '_sample', self.target, 0x1000, 6,
                                             dict(symbols={'_cell': self.record}),
                                             storage_owners={'_cell': (self.obj, self.debug)})

    def test_strict_comparator_and_native_anchor(self):
        for comparator in (fixed_disp32, local_byte_tables, member_compare):
            with self.subTest(comparator=comparator.__name__):
                self.assertTrue(self.verify(comparator)['relocated_equal'])
        self.record['identity']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'identity instruction hash changed'):
            self.verify()

    def test_grown_and_shrunk_type_and_padding_claim(self):
        for extent_type in (0x41, 0x31):  # eight, two
            with self.subTest(extent_type=extent_type):
                self.write(extent_type=extent_type, following=12)
                self.record['section_member']['offsets'][-1] = 12
                with self.assertRaisesRegex(ValueError, 'exact CodeView type'):
                    self.verify()
        self.write(extent_type=0x74, following=12)
        self.assertTrue(self.verify()['relocated_equal'])  # four bytes followed by a four-byte gap
        self.record['size'] = 8
        with self.assertRaisesRegex(ValueError, 'exact CodeView type'):
            self.verify()

    def test_invalid_coff_and_wrong_reviewed_offset(self):
        cases = ((dict(inside=6), 'inventory differs'), (dict(duplicate=True), 'ambiguous'),
                 (dict(section_reloc=True), 'without relocations'), (dict(comdat=True), 'COMDAT'),
                 (dict(storage=3), 'strong external'))
        for args, reason in cases:
            with self.subTest(args=args):
                self.write(**args)
                with self.assertRaisesRegex(ValueError, reason):
                    self.verify()
        self.write(inside=6)
        self.record['section_member']['offsets'].insert(2, 6)
        with self.assertRaisesRegex(ValueError, 'exceeds its .bss object boundary'):
            self.verify()
        self.write()
        self.record['section_member'].update(offset=0, offsets=[0, 4, 8])
        with self.assertRaisesRegex(ValueError, 'offset or complete'):
            self.verify()

    def test_sidecar_layout_and_addend_into_neighbour(self):
        owner_object(self.debug, following=12, extent_type=0x74)
        with self.assertRaisesRegex(ValueError, 'layouts differ'):
            self.verify()
        self.write()
        self.record['references'][0]['addend'] = 4
        with self.assertRaisesRegex(ValueError, 'stay inside its object'):
            self.verify()

    def test_native_claims_may_not_overlap(self):
        another = dict(self.record, rva=0x2202, owner_storage=None)
        with self.assertRaisesRegex(ValueError, 'overlaps another storage claim'):
            member.verify_disjoint([('_cell', self.record), ('_another', another)])


class ReviewedTransition(unittest.TestCase):
    def setUp(self):
        scratch = workspace_temporary_directory('zero-member-transition-')
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.enterContext(patch.object(binding_rename, 'ROOT', self.root))
        fx = OwnerFixture(self.root)
        self.fx = fx
        self.hashes = {'src/pipe.c': (sha(fx.PIPE_BEFORE), sha(fx.PIPE_AFTER))}
        self.layout = dict(offset=4, section_size=20, offsets=[0, 4, 12])
        self.before = write_common(self.root / 'before.obj', '_pipe', 4)
        self.after, self.debug = self.root / 'after.obj', self.root / 'debug.obj'
        owner_object(self.after, '_pipe', following=12)
        owner_object(self.debug, '_pipe', following=12, extent_type=0x74)
        self.review = dict(schema=1, profile=binding_rename.PROFILE, reason='Reviewed external zero member.', bindings={})
        for row in fx.state['functions'][:3]:
            rid, path = row['id'], row['proof']['bindings_path']
            doc = fx.doc_a if rid != 'm.p3' else fx.doc_b
            rec = doc['functions'][rid]['symbols']['_pipe']
            rec['size'] = 4
            rec['references'][0]['addend'] = 0
            row['proof'].update(binding_rename.proof_fields(doc, rid))
            self.review['bindings'][rid] = dict(bindings_path=path, storage_renames={
                '_pipe': dict(symbol='_pipe', owner_source='src/pipe.c', section_member=self.layout)})
        self.docs = {}
        for path, doc in (('evidence/pipe_a.json', fx.doc_a), ('evidence/pipe_b.json', fx.doc_b)):
            fx.write_json(path, doc)
            self.docs[path] = (self.root / path).read_bytes(), doc
        for item in self.review['bindings'].values():
            item['bindings_sha256'] = sha(self.docs[item['bindings_path']][0])

    def derive(self):
        def build(side, source, flags, debug=False):
            obj = ((self.debug if side else self.before_debug) if debug else (self.after if side else self.before))
            return obj, {source: self.hashes[source][side]}
        return binding_rename.derive(self.fx.state, self.review, self.docs, 'evidence/member_review.json', 'a' * 64,
                                     set(self.hashes), self.hashes, owner_build=build)

    def test_transition_from_common_preserves_the_native_record(self):
        plan = self.derive()
        self.assertEqual(len(plan.storage_renames), 3)
        path, _ = plan.parents['m.p1']
        parent = self.docs[path][1]['functions']['m.p1']['symbols']['_pipe']
        self.assertEqual(plan.manifests[path][1]['functions']['m.p1']['symbols']['_pipe'],
                         dict(parent, owner_storage=member.PROFILE, section_member=self.layout))
        record = dict(parent, owner_storage=member.PROFILE, section_member=self.layout)
        with self.assertRaisesRegex(ValueError, 'must change the owner layout'):
            binding_rename._renamed_storage(record, '_pipe',
                                            self.review['bindings']['m.p1']['storage_renames']['_pipe'], set(self.hashes))

    def test_omitted_accepted_user_is_refused_before_build(self):
        self.review['bindings'].pop('m.p3')
        with patch.object(repin, 'storage_rename_identity', side_effect=AssertionError('unexpected build')):
            with self.assertRaisesRegex(ValueError, 'not reviewed: m.p3'):
                self.derive()

    def test_existing_section_member_can_rename_in_place(self):
        self.before_debug = self.root / 'before-debug.obj'
        owner_object(self.before, '_pipe', following=12)
        owner_object(self.before_debug, '_pipe', following=12, extent_type=0x74)
        owner_object(self.after, '_new', following=12)
        owner_object(self.debug, '_new', following=12, extent_type=0x74)
        for row in self.fx.state['functions'][:3]:
            rid = row['id']
            path = row['proof']['bindings_path']
            _, doc = self.docs[path]
            rec = doc['functions'][rid]['symbols']['_pipe']
            rec.update(owner_storage=member.PROFILE, section_member=self.layout)
            row['proof'].update(binding_rename.proof_fields(doc, rid))
            spec = self.review['bindings'][rid]['storage_renames']['_pipe']
            spec.pop('section_member')
            spec['symbol'] = '_new'
            # A change of relocation name, unlike a same-name transition, names the caller unit.
            h = sha((self.root / row['source']).read_bytes())
            self.hashes[row['source']] = (h, h)
        for path, (_, doc) in self.docs.items():
            self.fx.write_json(path, doc)
            self.docs[path] = (self.root / path).read_bytes(), doc
        for item in self.review['bindings'].values():
            item['bindings_sha256'] = sha(self.docs[item['bindings_path']][0])
        plan = self.derive()
        self.assertEqual(plan.rows['m.p1'], {'_pipe': ('_new', 0)})

    def regroup(self, before_layout=None, symbol='_pipe'):
        """The accepted owner is already a .bss object of src/pipe.c (alone, or beside others); a unit reconstruction puts
        it into src/unit.c, which the same plan creates, at another place among other cells."""
        self.before_debug = self.root / 'before-debug.obj'
        if before_layout:
            owner_object(self.before, '_pipe', following=8)
            owner_object(self.before_debug, '_pipe', following=8, extent_type=0x74)
            storage = dict(owner_storage=member.PROFILE, section_member=before_layout)
        else:
            fixture_zero_section(self.before, 4, [('_pipe', 0, 1, 0)])
            storage = dict(owner_storage='zero-section-v1')
        self.hashes = {'src/pipe.c': (sha(self.fx.PIPE_BEFORE), None), 'src/unit.c': (None, 'c' * 64)}
        for row in self.fx.state['functions'][:3]:
            rid, (_, doc) = row['id'], self.docs[row['proof']['bindings_path']]
            doc['functions'][rid]['symbols']['_pipe'].update(copy.deepcopy(storage))
            row['proof'].update(binding_rename.proof_fields(doc, rid))
            self.review['bindings'][rid]['storage_renames']['_pipe'].update(owner_source='src/unit.c', symbol=symbol)
        for path, (_, doc) in self.docs.items():
            self.fx.write_json(path, doc)
            self.docs[path] = (self.root / path).read_bytes(), doc
        for item in self.review['bindings'].values():
            item['bindings_sha256'] = sha(self.docs[item['bindings_path']][0])
        return storage

    def test_an_owner_moves_into_the_bss_of_a_created_unit(self):
        for layout in (None, dict(offset=4, section_size=20, offsets=[0, 4, 8])):
            with self.subTest(before=layout):
                self.setUp()
                self.regroup(layout)
                plan = self.derive()
                self.assertEqual(len(plan.storage_renames), 3)
                path, _ = plan.parents['m.p1']
                parent = self.docs[path][1]['functions']['m.p1']['symbols']['_pipe']
                self.assertEqual(plan.manifests[path][1]['functions']['m.p1']['symbols']['_pipe'],
                                 dict(parent, owner=dict(parent['owner'], source='src/unit.c'),
                                      owner_storage=member.PROFILE, section_member=self.layout))
                pins = plan.manifests[path][1]['evidence_files']
                self.assertEqual((pins['src/pipe.c'], pins['src/unit.c']), (sha(self.fx.PIPE_BEFORE), 'c' * 64))

    def test_regrouping_refuses_everything_the_two_objects_do_not_prove(self):
        layout = dict(offset=4, section_size=20, offsets=[0, 4, 8])

        def wrong(**change):
            for item in self.review['bindings'].values():
                item['storage_renames']['_pipe']['section_member'] = dict(self.layout, **change)

        def before_is_another_object():
            owner_object(self.before, '_pipe', following=12)

        def after_is_smaller():
            owner_object(self.debug, '_pipe', following=12, extent_type=0x11)

        def after_is_static():
            owner_object(self.after, '_pipe', following=12, storage=3)
            owner_object(self.debug, '_pipe', following=12, extent_type=0x74, storage=3)

        def back_to_common():
            write_common(self.after, '_pipe', 4)

        def not_created():
            self.hashes['src/unit.c'] = ('b' * 64, 'c' * 64)

        def exists_already():
            self.fx.write('src/unit.c', b'int pipe;\n')

        def other_source():
            self.hashes['src/unit.c'] = (None, 'd' * 64)

        def one_row_elsewhere():
            self.review['bindings']['m.p3']['storage_renames']['_pipe']['owner_source'] = 'src/pipe.c'

        def one_row_forgotten():
            del self.review['bindings']['m.p3']

        for message, change in (('differs from the review', lambda: wrong(offset=0)),
                                ('differs from the review', lambda: wrong(offsets=[0, 4, 8])),
                                ('differs from the review', lambda: wrong(section_size=24)),
                                ('differs from the review', before_is_another_object), ('exact CodeView type', after_is_smaller),
                                ('strong external data', after_is_static), ('missing or ambiguous|strong external', back_to_common),
                                ('Only canonical src/', not_created), ('Only canonical src/', exists_already),
                                ('reviewed source hash', other_source), ('owner units', one_row_elsewhere),
                                ('not reviewed: m.p3', one_row_forgotten)):
            with self.subTest(change=getattr(change, '__name__', message), message=message):
                self.setUp()
                self.regroup(layout)
                change()
                build = {'c' * 64: self.hashes['src/unit.c'][1]} if change is other_source else {}
                hashes = dict(self.hashes)
                with self.assertRaisesRegex(ValueError, message):
                    if build:      # the build reads other bytes than the plan declares
                        def owner(side, source, flags, debug=False):
                            return (((self.debug if side else self.before_debug) if debug else (self.after if side else self.before)),
                                    {source: 'c' * 64 if side else hashes[source][0]})
                        binding_rename.derive(self.fx.state, self.review, self.docs, 'evidence/member_review.json', 'a' * 64,
                                              set(hashes), hashes, owner_build=owner)
                    else:
                        self.derive()

    def test_rva_size_and_anchor_cannot_change(self):
        original = binding_rename._renamed_storage
        for field in ('rva', 'size', 'identity'):
            with self.subTest(field=field):
                def tamper(*args):
                    result = copy.deepcopy(original(*args))
                    result[field] = 1 if field != 'identity' else {}
                    return result
                with patch.object(binding_rename, '_renamed_storage', tamper):
                    with self.assertRaisesRegex(ValueError, 'beyond the reviewed names'):
                        self.derive()
