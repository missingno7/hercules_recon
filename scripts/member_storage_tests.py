"""Adversarial complete-owner/member proofs; synthetic PE and COFF only."""
import copy
import hashlib
import inspect
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'scripts'), str(Path(__file__).resolve().parents[1] / 'tests')]
import member_storage as member
import member_compare as fixed_disp32
import fixed_disp32 as standalone_compare
import match
import test_zero_storage as zero_tests
from test_relocated import coff_file
from test_matching import workspace_temporary_directory
from test_zero_storage import fixture_pe


class MemberStorageTests(unittest.TestCase):
    def test_opt_in_comparator_diff_is_only_the_member_dispatch(self):
        expected=inspect.getsource(standalone_compare.relocated_compare)
        expected=expected.replace("            if 'alias_profile' in record:\n                from storage_alias_byte import verify_record",
            "            if record.get('owner_storage') == 'complete-owner-member-v1':\n"
            "                from member_storage import verify_record as verify_member\n"
            "                verify_member(pe, obj, (storage_aliases or {}).get(name), owner, record, name, rva, size)\n"
            "            elif 'alias_profile' in record:\n                from storage_alias_byte import verify_record",1)
        expected=expected.replace("            if representation == 'zero-section-v1':\n                verify_zero_section(owner, owner_name, extent)",
            "            if representation == 'complete-owner-member-v1':\n"
            "                pass  # The opt-in verifier checked the whole owner and fresh layout above.\n"
            "            elif representation == 'zero-section-v1':\n                verify_zero_section(owner, owner_name, extent)",1)
        self.assertEqual(inspect.getsource(fixed_disp32.relocated_compare),expected)

    def setUp(self):
        temp = workspace_temporary_directory('member-storage-'); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name); (self.root / 'src').mkdir()
        self.header = self.root / 'src/owner.h'
        self.header.write_text('typedef struct Owner { long prefix; signed char field; } Owner;\n'
                               'extern Owner owned;\n#define cell (owned.field)\n')
        (self.root / 'src/owner.c').write_text('#include "owner.h"\nOwner owned={0};\n')
        self.caller = self.root / 'caller.obj'; self.adapted = self.root / 'adapted.obj'
        self.owner = self.root / 'owner.obj'; self.target = self.root / 'original.dll'
        anchor = fixture_pe(self.target, 0x2204)
        raw = bytearray(self.target.read_bytes())
        raw[0x400:0x406] = b'\xa0' + struct.pack('<I', 0x402204) + b'\xc3'
        second = b'\x68' + struct.pack('<I', 0x402204)
        raw[0x510:0x515] = second
        struct.pack_into('<I', raw, 0x98 + 96 + 5 * 8 + 4, 16)
        struct.pack_into('<IIHHHH', raw, 0x800, 0x1000, 16, 0x3001, 0x3101, 0x3111, 0)
        self.target.write_bytes(raw)
        self.record = dict(kind='bss', rva=0x2204, size=1, evidence=['independent review'],
                           owner=dict(source='src/owner.c', flags=[], symbol='_owned'),
                           owner_storage=member.PROFILE,
                           member=dict(header='src/owner.h', type='Owner', path='field', offset=4,
                                       owner_size=8, owner_rva=0x2200, identity=anchor),
                           identity=dict(rva=0x1110, size=5, operand=0,
                                         sha256=hashlib.sha256(second).hexdigest()),
                           references=[dict(offset=1, type=6, addend=0)])
        self.write_owner(); self.write_callers()

    def write_owner(self, extent=8, offset=4, width=1, symbols=()):
        coff_file(self.owner, b'', [], [('_owned', 0, 1, 0), ('_layout', 0, 2, 0), *symbols],
                  data=struct.pack('<III', extent, offset, width))
        raw = bytearray(self.owner.read_bytes()); raw[20:28] = b'.bss\0\0\0\0'
        struct.pack_into('<I', raw, 36, extent); struct.pack_into('<I', raw, 40, 0)
        struct.pack_into('<I', raw, 56, 0xc0300080)
        raw[60:68]=b'.rdata\0\0';struct.pack_into('<I',raw,96,0x40300040)
        pointer,count=struct.unpack_from('<II',raw,8)
        raw[pointer+18:pointer+26]=struct.pack('<II',0,4)
        raw[pointer+count*18:]=struct.pack('<I',5+len(member.LAYOUT))+member.LAYOUT.encode()+b'\0'
        self.owner.write_bytes(raw)

    def write_callers(self, original_symbol=('_cell', 0, 0, 0), adapted_addend=4, extra=()):
        coff_file(self.caller, b'\xa0\0\0\0\0\xc3', [(1, 1, 6)],
                  [('_sample', 0, 1, 0x20), original_symbol, *extra])
        coff_file(self.adapted, b'\xa0' + struct.pack('<I', adapted_addend) + b'\xc3', [(1, 1, 6)],
                  [('_sample', 0, 1, 0x20), ('_owned', 0, 0, 0)])

    def compare(self, **kw):
        with patch.object(member, 'ROOT', self.root):
            return fixed_disp32.relocated_compare(self.caller, '_sample', self.target, 0x1000, 6,
                dict(symbols={'_cell': self.record}), storage_owners={'_cell': self.owner},
                storage_aliases={'_cell': kw.get('adapted', self.adapted)})

    def test_interior_byte_member_exact_and_same_single_owner(self):
        self.assertTrue(self.compare()['relocated_equal'])
        result = member.layout(self.owner, self.record, '_cell', self.root)
        self.assertEqual(result['members'], {'field': {'offset': 4, 'size': 1}})

    def test_standalone_route_still_rejects_member(self):
        del self.record['owner_storage']; del self.record['member']
        with self.assertRaises(ValueError): self.compare()

    def test_no_fake_common_member(self):
        self.write_callers(original_symbol=('_cell', 1, 0, 0))
        with self.assertRaisesRegex(ValueError, 'independent COMMON'): self.compare()

    def test_duplicate_member_labels_are_rejected(self):
        self.write_owner(symbols=[('_cell', 4, 1, 0)])
        with self.assertRaisesRegex(ValueError, 'independent member'): self.compare()

    def test_wrong_compiler_offset_size_and_owner_extent_are_rejected(self):
        for change in [dict(offset=3), dict(width=2), dict(extent=12), dict(offset=8)]:
            with self.subTest(change=change):
                self.write_owner(**change)
                with self.assertRaises(ValueError): self.compare()

    def test_wrong_native_member_destination_rejected(self):
        self.record['rva'] += 1
        with self.assertRaisesRegex(ValueError, 'contained'): self.compare()

    def test_owner_anchor_independence_and_fixup_are_mandatory(self):
        for change in [dict(rva=0x1000), dict(sha256='0'*64), dict(size=4)]:
            with self.subTest(change=change):
                old=copy.deepcopy(self.record['member']['identity'])
                self.record['member']['identity'].update(change)
                with self.assertRaises(ValueError): self.compare()
                self.record['member']['identity']=old

    def test_missing_macro_compile_and_changed_addend_rejected(self):
        with self.assertRaisesRegex(ValueError, 'fresh portable'): self.compare(adapted=None)
        self.write_callers(adapted_addend=5)
        with self.assertRaisesRegex(ValueError, 'instructions/data/references'): self.compare()

    def test_same_tu_owner_and_legacy_names_reject_without_qualification(self):
        self.write_callers(extra=[('_owned', 0, 0, 0)])
        with self.assertRaisesRegex(ValueError, 'Same-TU'): self.compare()

    def test_generated_probe_uses_real_sizeof_offsetof_and_checked_type(self):
        path, flags = member.owner_wrapper(self.record, '_cell', self.root)
        text=path.read_text()
        self.assertIn('sizeof(owned)',text);self.assertIn('offsetof(Owner,field)',text)
        self.assertIn('extern Owner owned;',text);self.assertIn('/WX',flags)
        self.assertNotIn('= { 8',text)

    def test_portable_wrapper_keeps_one_owner_and_only_removes_legacy_extern(self):
        source=self.root/'src/caller.c'
        source.write_text('extern signed char cell;\nextern int another;\nint read(void){return cell;}\n')
        text=member.caller_wrapper(source,self.record,'_cell',self.root).read_text()
        self.assertNotIn('extern signed char cell;',text)
        self.assertIn('extern int another;',text);self.assertIn('return cell;',text)
        self.assertNotIn('alternatename',text)

    def test_macro_and_containment_profile_refusals(self):
        for change in [dict(offset=-1),dict(owner_size=4),dict(path='field + 1'),dict(type='Owner *')]:
            old=copy.deepcopy(self.record['member']);self.record['member'].update(change)
            with self.assertRaises(ValueError):member.owner_profile(self.record,'_cell',self.root)
            self.record['member']=old


class MemberDriverTests(unittest.TestCase):
    write_bindings=zero_tests.ZeroStorageAcceptanceTests.write_bindings
    verify=zero_tests.ZeroStorageAcceptanceTests.verify

    def setUp(self):
        zero_tests.ZeroStorageAcceptanceTests.setUp(self)
        patch.object(member,'ROOT',self.root).start()
        self.header.write_text('#ifndef MEMBER_TEST_OWNER\n#define MEMBER_TEST_OWNER\n'
                               'typedef struct Complete { long field; long padding; } Complete;\n'
                               'extern Complete owned;\n#define cell (owned.field)\n#endif\n')
        self.owner_source.write_text('#include "owner.h"\nComplete owned={0};\n')
        self.owner=self.owner_obj
        MemberStorageTests.write_owner(self,offset=0,width=4)
        self.alias_obj=self.root/'objects/member_alias.obj'
        coff_file(self.alias_obj,b'\xa1\0\0\0\0\xc3',[(1,1,6)],
                  [('_sample',0,1,0x20),('_owned',0,0,0)])
        record=self.document['functions']['cell-reader']['symbols']['_cell']
        record['owner']['symbol']='_owned';record['owner_storage']=member.PROFILE
        record['member']=dict(header=self.header.relative_to(self.root).as_posix(),type='Complete',path='field',
                              offset=0,owner_size=8,owner_rva=0x2200,identity=copy.deepcopy(record['identity']))
        self.document['evidence_files'].update({p.relative_to(self.root).as_posix():match.digest(p.read_bytes())
                                               for p in [self.header,self.owner_source]})
        self.write_bindings()

    def compile(self, source, flags, toolchain):
        source=Path(source)
        if source.name.startswith('member-owner-'):obj=self.owner_obj
        elif source.name.startswith('member-caller-'):obj=self.alias_obj
        else:obj=self.obj
        return obj,['synthetic',str(source)]

    def test_driver_fresh_owner_layout_and_portable_caller(self):
        results,stats=self.verify()
        self.assertTrue(results[0]['exact']);self.assertEqual(stats['compiler_calls'],3)
        self.assertEqual(results[0]['storage_objects']['_cell']['member_layout']['owner_size'],8)

    def test_unpinned_member_header_rejected_before_compilation(self):
        del self.document['evidence_files'][self.header.relative_to(self.root).as_posix()]
        self.write_bindings()
        with self.assertRaisesRegex(ValueError,'independently pinned'):self.verify()
        self.assertEqual(self.compiler.call_count,0)

    def test_generated_layout_wrapper_race_rejected(self):
        original=self.compile
        def race(source,flags,toolchain):
            result=original(source,flags,toolchain)
            if Path(source).name.startswith('member-owner-'):Path(source).write_text('/* changed */\n')
            return result
        self.compiler.side_effect=race
        with self.assertRaisesRegex(ValueError,'changed'):self.verify()


class MemberConsistencyTests(unittest.TestCase):
    """One physical owner, qualified offsets, and unchanged overlap enforcement."""

    def setUp(self):
        import consistency
        import json
        self.c, self.json = consistency, json
        temp = workspace_temporary_directory('member-consistency-'); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name); (self.root / 'evidence').mkdir()
        self.record = dict(kind='bss', rva=0x3204, size=1, owner_storage=member.PROFILE,
                           owner=dict(source='src/owner.c', flags=[], symbol='_owned'),
                           member=dict(header='src/owner.h', type='Owner', path='field', offset=4,
                                       owner_size=8, owner_rva=0x3200, identity={}))
        self.layout = {('src/owner.c', (), '_owned'):
                       dict(owner='_owned', owner_size=8, members={'field': dict(offset=4, size=1)})}

    def anchors(self, record=None, layouts=None, names=None):
        binding = dict(symbols={'_cell': self.record if record is None else record})
        document = dict(functions={'row': binding})
        (self.root / 'evidence/binding.json').write_text(self.json.dumps(document))
        digest = hashlib.sha256(self.json.dumps(binding, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        rows = [dict(id='row', status='FUNCTION_MATCH_RELOCATED', target='X.DLL', source='src/caller.c', flags=[],
                     proof=dict(bindings_path='evidence/binding.json', bindings_sha256=digest))]
        with patch.object(self.c, 'ROOT', self.root):
            return self.c.accepted_anchors(rows, lambda row, name: ('X.DLL', name) if names is None or name in names else None,
                                           member_layouts=self.layout if layouts is None else layouts)

    def test_member_pin_reserves_complete_owner_under_owner_name(self):
        anchors, conflicts, unresolved, opaque = self.anchors(names={'_owned'})
        self.assertEqual(anchors, {('X.DLL', '_owned'): dict(rva=0x3200, size=8, kind='data', alias_of=None)})
        self.assertEqual((conflicts, unresolved, opaque), ({}, [], []))

    def test_unresolved_member_reserves_whole_owner_conservatively(self):
        anchors, conflicts, unresolved, opaque = self.anchors(names=set())
        self.assertEqual(anchors, {})
        self.assertEqual(unresolved, [('row', '_cell')])
        self.assertEqual([(a,b) for _,a,b in opaque], [(0x3200,8)])

    def test_no_fresh_layout_is_a_hard_failure(self):
        with self.assertRaisesRegex(ValueError, 'exact fresh owner layout'):
            self.anchors(layouts={})

    def test_forged_offset_or_extent_rejected(self):
        for path in [('member','offset'), ('member','owner_size')]:
            record=copy.deepcopy(self.record);record[path[0]][path[1]]+=1
            with self.assertRaises(ValueError):self.anchors(record=record)
        layout=copy.deepcopy(self.layout);layout['src/owner.c',(), '_owned']['members']['field']['size']=2
        with self.assertRaises(ValueError):self.anchors(layouts=layout)

    def test_member_pins_do_not_allow_unrelated_overlap(self):
        from test_consistency import FakeImage, ref
        ev=self.c.Evidence({'X.DLL':FakeImage()});ev.anchors=self.anchors()[0]
        ev.rows['member']=dict(refs=[ref('_owned',0x3200,width=1,addend=4)],body='member',native='member',
                               start=0x1000,size=16,module='X.DLL',accepted=False)
        self.assertEqual(self.c.evaluate(ev)['conflicts'], [])
        ev.rows['other']=dict(refs=[ref('_other',0x3204,width=1)],body='other',native='other',
                              start=0x1100,size=16,module='X.DLL',accepted=False)
        self.assertIn('X.DLL | _other | shares storage with another name',self.c.evaluate(ev)['conflicts'])

    def identity_fixture(self, value=0, owner_present=False):
        from types import SimpleNamespace
        from test_consistency import ref
        symbols={'_cell':dict(storage=2,section=0,value=value,type=0)}
        if owner_present:symbols['_owned']=dict(storage=2,section=0,value=0,type=0)
        unit=SimpleNamespace(unique=lambda name:symbols.get(name))
        interface=dict(symbol='_owned',macros={'cell':'field'},layout=self.layout['src/owner.c',(), '_owned'],
                       native={'X.DLL':(0x3200,8)})
        found=dict(refs=[ref('_cell',0x3204,width=2,addend=2)])
        return found,unit,[interface]

    def test_reference_equation_keeps_native_destination_and_width(self):
        found,unit,interfaces=self.identity_fixture()
        names=self.c.bind_member_references(found,unit,interfaces,'X.DLL')
        self.assertEqual(names,{'_owned':('X.DLL','_owned')})
        r=found['refs'][0]
        self.assertEqual((r['base'],r['addend'],r['width']),(0x3200,6,2))
        self.assertEqual(found['member_bindings'][0]['native_destination'],0x3206)

    def test_common_and_real_second_allocations_remain_independent(self):
        found,unit,interfaces=self.identity_fixture(value=4);before=copy.deepcopy(found)
        self.assertEqual(self.c.bind_member_references(found,unit,interfaces,'X.DLL'),{})
        self.assertEqual(found,before)

    def test_same_tu_owner_and_legacy_names_are_not_assumed_safe(self):
        found,unit,interfaces=self.identity_fixture(owner_present=True)
        with self.assertRaises(self.c.MemberQualificationError):
            self.c.bind_member_references(found,unit,interfaces,'X.DLL')

    def test_bad_native_member_address_still_fails_consistency(self):
        from test_consistency import FakeImage
        found,unit,interfaces=self.identity_fixture();found['refs'][0]['base']+=1
        self.c.bind_member_references(found,unit,interfaces,'X.DLL')
        ev=self.c.Evidence({'X.DLL':FakeImage()});ev.anchors=self.anchors()[0]
        ev.rows['bad']=dict(found,body='bad',native='bad',start=0x1000,size=16,module='X.DLL',accepted=False)
        self.assertNotIn('bad',self.c.evaluate(ev)['grades'])


if __name__ == '__main__': unittest.main()
