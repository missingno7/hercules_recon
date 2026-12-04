"""Member migration is a reviewed repin descendant, never a protected-pin edit."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'scripts'), str(Path(__file__).resolve().parents[1] / 'tests')]
import binding_rename as br
import unit_refresh
from test_binding_rename import Fixture, sha
from test_matching import workspace_temporary_directory


class MemberMigrationTests(unittest.TestCase):
    def setUp(self):
        temporary=workspace_temporary_directory('member-migration-');self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name);self.h=Fixture(self.root)
        record=self.h.parent['functions']['m.caller']['symbols']['_cell']
        record.pop('source_alias');record['owner']['symbol']='_cell'
        self.h.parent['evidence_files']['src/owner.c']=sha((self.root/'src/owner.c').read_bytes())
        self.h.write_json('evidence/parent.json',self.h.parent)
        row=next(r for r in self.h.state['functions']if r['id']=='m.caller')
        row['proof'].update(br.proof_fields(self.h.parent,'m.caller'))
        self.documents={p:((self.root/p).read_bytes(),json.loads((self.root/p).read_bytes()))
                        for p in ['evidence/parent.json','evidence/owner.json']}
        rows={r['id']:r for r in self.h.state['functions']}
        def pin(rid):
            path=rows[rid]['proof']['bindings_path']
            return dict(bindings_path=path,bindings_sha256=sha(self.documents[path][0]))
        member=dict(header='src/owner.h',type='Complete',path='field',offset=16,
                    owner_size=32,owner_rva=0x5000,
                    identity=dict(rva=0x3100,size=5,operand=0,sha256='f'*64))
        self.after=sha(b'new complete owner\n')
        self.review=dict(schema=1,profile=br.PROFILE,reason='Preserve native member in one allocation.',
                         bindings={'m.caller':dict(pin('m.caller'),members={
                             '_cell':dict(symbol='_cell',owner_symbol='_complete',member=member)})},
                         owner_revisions={'src/owner.c':dict(before=sha((self.root/'src/owner.c').read_bytes()),
                             after=self.after,rows={r:pin(r)for r in ['m.caller','m.other']})})

    def derive(self):
        with patch.object(br,'ROOT',self.root):
            return br.derive(self.h.state,self.review,self.documents,'evidence/review.json','a'*64,
                             {'src/owner.c'}, {'src/owner.c':(sha((self.root/'src/owner.c').read_bytes()),self.after)})

    def test_exact_native_record_carried_into_reviewed_descendant(self):
        plan=self.derive(); document=next(d for _,d in plan.manifests.values()if'm.caller'in d['functions'])
        original=self.h.parent['functions']['m.caller']['symbols']['_cell']
        migrated=document['functions']['m.caller']['symbols']['_cell']
        for key in original:
            if key!='owner':self.assertEqual(original[key],migrated[key])
        self.assertEqual(migrated['owner']['symbol'],'_complete')
        self.assertEqual(migrated['member']['offset'],16)
        self.assertEqual(plan.rows['m.caller'],{'_cell':('_cell',0)})
        self.assertEqual(self.h.parent['functions']['m.caller']['symbols']['_cell'],original)

    def test_member_requires_complete_owner_revision_inventory(self):
        del self.review['owner_revisions']['src/owner.c']['rows']['m.other']
        with self.assertRaisesRegex(ValueError,'not reviewed'):self.derive()

    def test_member_cannot_change_native_destination_or_escape_owner(self):
        spec=self.review['bindings']['m.caller']['members']['_cell']['member']
        for key,value in [('offset',15),('owner_size',16),('owner_rva',0x5010)]:
            old=spec[key];spec[key]=value
            with self.assertRaises(ValueError):self.derive()
            spec[key]=old

    def test_member_cannot_replace_reference_or_identity_fields(self):
        spec=self.review['bindings']['m.caller']['members']['_cell']
        spec['references']=[]
        with self.assertRaisesRegex(ValueError,'Invalid reviewed'):self.derive()

    def test_member_requires_reviewed_changed_owner_not_only_caller(self):
        del self.review['owner_revisions']
        with self.assertRaisesRegex(ValueError,'exact reviewed owner'):self.derive()


class UnitHeaderContextTests(unittest.TestCase):
    def test_exact_reviewed_header_context_only(self):
        temporary=workspace_temporary_directory('member-unit-context-');self.addCleanup(temporary.cleanup)
        root=Path(temporary.name);(root/'evidence').mkdir();(root/'src').mkdir()
        header='src/state.h';source='src/caller.c'
        (root/header).write_text('new header\n')
        review={'units':{source:{'context_changes':{header:{'before':'a'*64,'after':'b'*64}}}}}
        path=root/'evidence/unit.json';path.write_text(json.dumps(review))
        declaration={'review':'evidence/unit.json','review_sha256':sha(path.read_bytes())}
        result=unit_refresh.reviewed_context_changes(source,{header},{header:'a'*64},{header:'b'*64},declaration,root)
        self.assertEqual(set(result),{header})
        for touched,before,after in [({header},{header:'0'*64},{header:'b'*64}),
                                     ({'src/other.h'},{'src/other.h':'a'*64},{'src/other.h':'b'*64})]:
            with self.assertRaises(ValueError):
                unit_refresh.reviewed_context_changes(source,touched,before,after,declaration,root)


if __name__=='__main__':unittest.main()
