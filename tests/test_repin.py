import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import match
import repin
import binding_rename
from original_evidence import original_evidence_path, inventory_with_original_paths
from reviewed_evidence import snapshot_path


class ImpactTests(unittest.TestCase):
    def test_pins_and_consumers_are_not_hidden(self):
        state={'functions':[{'id':'a','status':'FUNCTION_MATCH_RELOCATED','source':'s.c','proof':{'bindings_path':'e/a.json'}},
                            {'id':'b','status':'LINKED_MATCH','source':'s.c','prior_raw_proof':{'scope':'raw'}}]}
        docs={'e/a.json':{'evidence_files':{'s.c':'123'}},'e/unused.json':{'evidence_files':{'s.c':'456'}}}
        result=repin.impact(state,docs,{'s.c'})
        self.assertEqual(result['accepted_source_peers'],['a','b'])
        self.assertEqual(result['direct_pins'][0]['accepted_consumers'],['a'])
        self.assertEqual(result['direct_pins'][1]['accepted_consumers'],[])
        self.assertFalse(result['publication_allowed'])

    def test_unrelated_pin_is_not_reported(self):
        self.assertEqual(repin.impact({'functions':[]},{'e/x':{'evidence_files':{'other':'a'}}},{'x'})['direct_pins'],[])


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'work')
        self.root=Path(self.tmp.name).resolve()
        (self.root/'src').mkdir();(self.root/'evidence/repin_snapshots').mkdir(parents=True)
        (self.root/'toolchains').mkdir();(self.root/'toolchains/manifest.json').write_text('{}')
        self.name='src/unit.c';self.old=b'int g;\n';self.new=b'int g; /* changed */\n'
        self.hash=match.digest(self.old)
        self.snap='evidence/repin_snapshots/'+self.hash+'.txt'
        (self.root/self.name).write_bytes(self.new);(self.root/self.snap).write_bytes(self.old)
        self.doc={'schema':1,'evidence_files':{self.name:self.hash},'functions':{'x':{'symbols':{}}}}
        (self.root/'evidence/b.json').write_text(json.dumps(self.doc))
        self.row={'id':'x','proof':{'reference_snapshots':{self.name:self.snap}}}
        self.scope=patch.object(match,'ROOT',self.root);self.scope.start()

    def tearDown(self):
        self.scope.stop();self.tmp.cleanup()

    def test_inc_is_a_canonical_change_and_live_owner_include(self):
        source = 'src/owner.inc'
        include = self.root / source
        include.write_bytes(b'int g;\n')
        (self.root / self.name).write_bytes(b'#include "owner.inc"\n')
        record = {'owner': {'source': self.name, 'flags': ['/O2']}}
        binding = {'symbols': {'_g': record}}
        with patch.object(repin, 'ROOT', self.root), patch.object(binding_rename, 'ROOT', self.root):
            self.assertEqual(repin.canonical_change(source), include)
            self.assertEqual(binding_rename._canonical_owner_source(source), include)
            self.assertEqual(binding_rename.owner_records(binding, include), {'_g': record})

    def test_new_hash_must_name_the_live_owner_in_any_recorded_spelling(self):
        revisions = {self.name: {'before': self.hash, 'after': match.digest(self.new), 'rows': ['x']}}
        row = {'id': 'x', 'proof': {'bindings_path': 'evidence/b.json'}}
        pins = {self.snap: self.hash, 'src/unrelated.c': match.digest(self.new)}
        document = {'evidence_files': pins}
        with self.assertRaisesRegex(ValueError, 'not updated exactly once'):
            repin.check_owner_pins([row], unittest.mock.Mock(owner_revisions=lambda: revisions), lambda _: document)
        pins['D:/Prog/hercules_recon/' + self.name] = match.digest(self.new)
        repin.check_owner_pins([row], unittest.mock.Mock(owner_revisions=lambda: revisions), lambda _: document)

    def test_old_default_still_rejects_changed_provenance(self):
        with self.assertRaisesRegex(ValueError,'evidence changed'):
            match.ReferenceSnapshot().read('evidence/b.json',{'id':'x','proof':{}})

    def test_snapshot_preserves_digest_and_observes_real_snapshot_only(self):
        binding,context,observed=match.ReferenceSnapshot().read('evidence/b.json',self.row)
        self.assertEqual(context['files'],self.doc['evidence_files'])
        self.assertIn(self.root/self.snap,observed)
        self.assertNotIn(self.root/self.name,observed)
        self.assertEqual(binding,{'symbols':{}})

    def test_wrong_address_rejected(self):
        with self.assertRaisesRegex(ValueError,'content address'):
            snapshot_path(self.root,self.name,self.hash,{self.name:'evidence/other.txt'})

    def test_corrupt_snapshot_rejected(self):
        (self.root/self.snap).write_bytes(self.new)
        with self.assertRaisesRegex(ValueError,'evidence changed'):
            match.ReferenceSnapshot().read('evidence/b.json',self.row)

    def test_mutation_after_read_rejected(self):
        snapshot=match.ReferenceSnapshot();snapshot.read('evidence/b.json',self.row)
        (self.root/self.snap).write_bytes(self.new)
        with self.assertRaisesRegex(ValueError,'changed during verification'):
            snapshot.assert_unchanged()

    def test_scripts_and_state_cannot_be_historical_inputs(self):
        for name in ('scripts/match.py','recovery.json','../src/x'):
            with self.assertRaises(ValueError):
                snapshot_path(self.root,name,self.hash,{name:self.snap})

    def test_snapshot_cannot_satisfy_live_owner_context(self):
        symbol='_g'
        self.doc['functions']['x']['symbols'][symbol]={'kind':'bss','rva':32,'size':4,
          'owner':{'source':self.name,'flags':['/O2'],'symbol':symbol},'identity':{}}
        (self.root/'evidence/b.json').write_text(json.dumps(self.doc))
        (self.root/'target.bin').write_bytes(b'oracle')
        self.row.update(status=match.RELOCATED,source=self.name,target='target.bin',target_sha256=match.digest(b'oracle'),flags=['/O2'],rva='0x100',size=16)
        proof=self.row['proof'];proof.update(source_sha256=match.digest(self.new),bindings_path='evidence/b.json')
        b,e,_=match.ReferenceSnapshot().read('evidence/b.json',self.row)
        proof.update(bindings_sha256=match.reference_digest(b),reference_evidence_sha256=match.reference_digest(e),context_sha256={self.name:match.digest(self.new)})
        with patch.object(match,'verify_toolchain',return_value='fixture'),patch.object(match,'compile_source') as compile_mock:
            with self.assertRaisesRegex(ValueError,'owner source/include context must be independently pinned'):
                match.verify_rows([self.row])
            compile_mock.assert_not_called()

    def test_relocation_and_reference_changes_fail_preservation(self):
        for key in ('relocations','references','data_checks','source_alias_checks','indirect_call_checks'):
            with self.assertRaises(ValueError):
                repin.require_equal(repin.invariant({key:[1]}),repin.invariant({key:[2]}),'fixture')

    def test_journal_failure_restores_exact_source_and_state(self):
        source=self.root/'src/unit.c';state=self.root/'recovery.json';state.write_bytes(b'old state')
        journal=self.root/'journal.json'
        def fail():raise RuntimeError('comparison failed')
        with patch.object(repin,'ROOT',self.root):
            with self.assertRaises(RuntimeError):
                repin.transaction({source:b'candidate',state:b'new state'},journal,fail)
        self.assertEqual(source.read_bytes(),self.new);self.assertEqual(state.read_bytes(),b'old state')
        self.assertFalse(journal.exists())

    def test_unrecorded_absolute_checkout_source_is_refused(self):
        # Only the two recorded checkout spellings alias relative keys (test_absolute_evidence_keys);
        # an arbitrary absolute checkout path is never rebased.
        primary=self.root/'primary'
        for name in (str(primary/'src/x.c'),(primary/'src/x.c').as_posix()):
            with self.assertRaisesRegex(ValueError,'Unsupported absolute'):
                original_evidence_path(self.root,name,primary)
        with self.assertRaises(ValueError):original_evidence_path(self.root,'assets/../escape',primary)

    def test_journal_recovers_intermediate_and_refuses_concurrent_edits(self):
        import base64
        state=self.root/'recovery.json';journal=self.root/'journal.json'
        record=dict(path='recovery.json',before=base64.b64encode(b'old').decode(),
                    before_sha256=repin.sha(b'old'),intermediate_sha256=repin.sha(b'staged'),
                    after_sha256=repin.sha(b'final'))
        journal.write_text(json.dumps([record]));state.write_bytes(b'concurrent')
        with patch.object(repin,'ROOT',self.root):
            with self.assertRaisesRegex(ValueError,'Concurrent edit'):
                repin.recover_transaction(journal)
            state.write_bytes(b'staged');repin.recover_transaction(journal)
        self.assertEqual(state.read_bytes(),b'old');self.assertFalse(journal.exists())

    def test_inventory_rebase_preserves_sections_and_other_aux(self):
        source=self.root/'src/x.c';raw=str(source).encode()+b'\0';raw=raw.ljust((len(raw)+17)//18*18,b'\0')
        class Coff:pass
        c=Coff();c.sections=[{'data':b'code','relocations':[{'offset':1}]}]
        c.symbols={0:{'storage':103,'aux':[raw[i:i+18] for i in range(0,len(raw),18)]},4:{'storage':2,'aux':[b'other']}}
        before=copy.deepcopy(c.symbols)
        result=inventory_with_original_paths(c,self.root,self.root.with_name(self.root.name[:-1]+'X'))
        self.assertEqual(result['sections'],c.sections);self.assertEqual(result['symbols'][4],c.symbols[4])
        self.assertEqual(c.symbols,before)

    def test_inventory_rebase_reindexes_only_file_slots(self):
        from types import SimpleNamespace

        canonical = Path(self.root.anchor) / 'p'
        scratch = canonical / ('s' * 34)
        name = 'x' * (53 - len(str(canonical / 'src')) - 3) + '.c'
        paths = (Path('src') / name, Path('src') / ('y' + name[1:]))
        sections = [
            dict(data=b'code', relocations=[dict(offset=1, type=6, symbol='_data')]),
            dict(data=b'data', relocations=[]),
        ]
        data_symbol = dict(name='_data', section=2, storage=2, value=0, type=0, aux=[b'aux data'])

        def file_record(root, relative):
            payload = str(root / relative).encode('ascii') + b'\0'
            padded = payload.ljust((len(payload) + 17) // 18 * 18, b'\0')
            return dict(name='.file', storage=103, section=-2, value=0, type=0,
                        aux=[padded[i:i+18] for i in range(0, len(padded), 18)])

        def inventory(root):
            first, second = [file_record(root, path) for path in paths]
            stride = 1 + len(first['aux'])
            return SimpleNamespace(sections=copy.deepcopy(sections), symbols={
                0: first, stride: copy.deepcopy(data_symbol), stride + 2: second,
                2 * stride + 2: dict(data_symbol, name='_other', aux=[]),
            })

        short, long = inventory(canonical), inventory(scratch)
        self.assertEqual(len(short.symbols[0]['aux']), 3)
        self.assertEqual(len(long.symbols[0]['aux']), 5)
        for obj, source, target, expected in ((long, scratch, canonical, short),
                                               (short, canonical, scratch, long)):
            before = copy.deepcopy(obj)
            self.assertEqual(inventory_with_original_paths(obj, source, target), vars(expected))
            self.assertEqual(vars(obj), vars(before))
        for key in ('code', 'data', 'relocation', 'aux', 'metadata'):
            with self.subTest(key=key):
                changed = copy.deepcopy(long)
                if key == 'code':
                    changed.sections[0]['data'] = b'CODE'
                elif key == 'data':
                    changed.sections[1]['data'] = b'DATA'
                elif key == 'relocation':
                    changed.sections[0]['relocations'][0]['symbol'] = '_other'
                elif key == 'aux':
                    changed.symbols[6]['aux'] = [b'different aux']
                else:
                    changed.symbols[0]['value'] = 1
                self.assertNotEqual(inventory_with_original_paths(changed, scratch, canonical), vars(short))

    def test_inventory_rebase_refuses_nonpath_file_payload_bytes(self):
        from types import SimpleNamespace

        path = str(self.root / 'src/x.c').encode('ascii') + b'\0'
        padded = path.ljust((len(path) + 17) // 18 * 18, b'\0')
        # A nonzero byte after the NUL is not part of the checkout path.
        bad = padded + b'x'.ljust(18, b'\0')
        obj = SimpleNamespace(sections=[], symbols={0: dict(
            storage=103, aux=[bad[i:i+18] for i in range(0, len(bad), 18)])})
        with self.assertRaisesRegex(ValueError, 'Malformed COFF FILE path payload'):
            inventory_with_original_paths(obj, self.root, self.root)


class ContextAdditionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.toolchain = self.root / 'toolchain'
        (self.toolchain / 'include').mkdir(parents=True)
        self.header = self.toolchain / 'include' / 'windows.h'
        self.header.write_bytes(b'/* sdk */\n')
        self.outside = self.root / 'elsewhere.h'
        self.outside.write_bytes(b'/* not sdk */\n')
        patcher = patch.object(match, 'DEFAULT_TOOLCHAIN', self.toolchain)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_declared_toolchain_header_is_accepted(self):
        declared = {str(self.header): repin.sha(self.header.read_bytes())}
        self.assertEqual(repin.context_additions(dict(context_additions=declared)), declared)
        self.assertEqual(repin.context_additions({}), {})

    def test_canonical_src_header_is_accepted_but_not_other_repository_files(self):
        header = (repin.ROOT / 'src' / 'shared' / 'engine_interface.h').resolve()
        declared = {str(header): repin.sha(header.read_bytes())}
        self.assertEqual(repin.context_additions(dict(context_additions=declared)), declared)
        for path in ((repin.ROOT / 'src' / 'title' / 'u0c1f0.c').resolve(),
                     (repin.ROOT / 'scripts' / 'repin.py').resolve()):
            with self.subTest(path=path.name), self.assertRaises(ValueError):
                repin.context_additions(dict(context_additions={str(path): repin.sha(path.read_bytes())}))

    def test_header_revised_by_the_same_plan_is_declared_at_its_candidate_hash_only(self):
        header = (repin.ROOT / 'src' / 'shared' / 'engine_interface.h').resolve()
        candidate, now = 'c' * 64, repin.sha(header.read_bytes())
        plan = {header: candidate}
        self.assertEqual(repin.context_additions(dict(context_additions={str(header): candidate}), plan),
                         {str(header): candidate})
        for declared, revised in ((now, plan), ('d' * 64, plan), (candidate, None), (candidate, {self.header: candidate})):
            with self.subTest(declared=declared[:4]), self.assertRaisesRegex(ValueError, 'hash mismatch'):
                repin.context_additions(dict(context_additions={str(header): declared}), revised)

    def test_header_created_by_the_same_plan_is_declared_at_its_candidate_hash_only(self):
        header, candidate = (repin.ROOT / 'src' / 'shared').resolve() / 'not_there_yet.h', 'c' * 64
        self.assertFalse(header.exists())
        self.assertEqual(repin.context_additions(dict(context_additions={str(header): candidate}), {header: candidate}),
                         {str(header): candidate})
        source, outside = header.with_suffix('.c'), (repin.ROOT / 'not_there_yet.h').resolve()
        for path, declared, revised, message in (
                (header, 'd' * 64, {header: candidate}, 'hash mismatch'), (header, candidate, None, 'must be existing'),
                (header, candidate, {self.header: candidate}, 'must be existing'),
                (source, candidate, {source: candidate}, 'must be existing'),
                (outside, candidate, {outside: candidate}, 'must be existing')):
            with self.subTest(path=path.name, declared=declared[:4]), self.assertRaisesRegex(ValueError, message):
                repin.context_additions(dict(context_additions={str(path): declared}), revised)

    def test_removals_name_admissible_files_and_exactly_a_pin_the_row_holds(self):
        good = repin.sha(self.header.read_bytes())
        declared = {str(self.header): good}
        self.assertEqual(repin.context_removals(dict(context_removals=declared)), declared)
        self.assertEqual(repin.context_removals({}), {})
        for item in (dict(context_removals={str(self.outside): good}), dict(context_removals={str(self.header): 'x'}),
                     dict(context_removals={'include/windows.h': good}), dict(context_removals=['no']),
                     dict(context_removals={str(self.toolchain / 'include' / 'missing.h'): good}),
                     dict(context_removals=declared, context_additions=declared)):
            with self.subTest(item=item), self.assertRaises(ValueError):
                repin.context_removals(item)
        pinned = {'src/a.c': 'a' * 64, 'src/a.h': 'b' * 64}
        self.assertEqual(repin.without_context(pinned, {'src/a.h': 'b' * 64}, 'm.r'), {'src/a.c': 'a' * 64})
        self.assertEqual(pinned, {'src/a.c': 'a' * 64, 'src/a.h': 'b' * 64})
        for removed in ({'src/a.h': 'c' * 64}, {'src/b.h': 'b' * 64}):
            with self.assertRaisesRegex(ValueError, 'not pinned by the accepted row'):
                repin.without_context(pinned, removed, 'm.r')

    def test_a_removal_may_name_the_included_part_of_a_unit_but_not_a_unit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); (root / 'src').mkdir()
            part, unit = root / 'src' / 'views.inc', root / 'src' / 'unit.c'
            part.write_bytes(b'1'); unit.write_bytes(b'2')
            with patch.object(repin, 'ROOT', root):
                declared = {str(part): repin.sha(b'1')}
                self.assertEqual(repin.context_removals(dict(context_removals=declared)), declared)
                with self.assertRaisesRegex(ValueError, 'canonical src/ headers'):
                    repin.context_removals(dict(context_removals={str(unit): repin.sha(b'2')}))
                with self.assertRaisesRegex(ValueError, 'canonical src/ headers'):
                    repin.context_additions(dict(context_additions=declared))

    def test_outside_toolchain_wrong_hash_missing_or_malformed_refuses(self):
        good = repin.sha(self.header.read_bytes())
        for declared in ({str(self.outside): repin.sha(self.outside.read_bytes())},
                         {str(self.header): '0' * 64},
                         {str(self.toolchain / 'include' / 'missing.h'): good},
                         {'include/windows.h': good},
                         ['not', 'a', 'map']):
            with self.assertRaises(ValueError):
                repin.context_additions(dict(context_additions=declared))


class SecondRepinTests(unittest.TestCase):
    def test_before_check_keeps_redirects_recorded_by_an_earlier_repin(self):
        earlier = {'src/eng3/a.cpp': 'evidence/repin_snapshots/' + 'a' * 64 + '.txt'}
        added = {'evidence/b.json': 'evidence/repin_snapshots/' + 'b' * 64 + '.txt'}
        row = dict(id='m.r', status='FUNCTION_MATCH_RELOCATED', symbol='_f',
                   proof=dict(reference_snapshots=dict(earlier), compiled_sha256='c'))
        result = dict(id='m.r', exact=True, compiled_sha256='c', object='obj')
        seen = {}
        def capture(rows, results, original_root):
            seen.update(rows[0]['proof']['reference_snapshots'])
            raise StopIteration
        with patch('promote.assert_verified_inputs', capture), \
                patch.object(repin, 'accepted_rows', lambda rows: rows):
            with self.assertRaises(StopIteration):
                repin.frozen_before(dict(functions=[row]), [result], None, added)
        self.assertEqual(seen, {**earlier, **added})
        self.assertEqual(row['proof']['reference_snapshots'], earlier)  # the ledger copy is untouched

    def test_pins_of_current_and_preserved_older_versions_resolve_to_their_own_address(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old, current = b'old source\n', b'new source\n'
            stored = root / 'evidence/repin_snapshots' / (repin.sha(old) + '.txt')
            stored.parent.mkdir(parents=True)
            stored.write_bytes(old)
            with patch.object(repin, 'ROOT', root):
                self.assertEqual(repin.pin_snapshot('src/a.c', repin.sha(old), current),
                                 'evidence/repin_snapshots/' + repin.sha(old) + '.txt')
                self.assertEqual(repin.pin_snapshot('src/a.c', repin.sha(current), current),
                                 'evidence/repin_snapshots/' + repin.sha(current) + '.txt')
                with self.assertRaises(ValueError):  # an older pin with no preserved bytes refuses
                    repin.pin_snapshot('src/a.c', repin.sha(b'never preserved\n'), current)
                stored.write_bytes(b'tampered\n')
                with self.assertRaises(ValueError):  # a snapshot whose bytes do not match its address refuses
                    repin.pin_snapshot('src/a.c', repin.sha(old), current)



class DeclaredAdditionTests(unittest.TestCase):
    def test_added_functions_validation(self):
        self.assertEqual(repin.declared_additions({'added_functions': ['_a', '_b']}), ['_a', '_b'])
        self.assertEqual(repin.declared_additions({}), [])
        for bad in (['_a', '_a'], ['a'], '_a', [1]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                repin.declared_additions({'added_functions': bad})

    def test_a_shared_unit_declares_its_functions_per_profile(self):
        one, two = ['/O2'], ['/O2', '/DHERCULES_ENGINE1']
        item = {'added_functions': {'/O2': [], '/O2 /DHERCULES_ENGINE1': ['_a']}}
        self.assertEqual(repin.declared_additions(item, one), [])
        self.assertEqual(repin.declared_additions(item, two), ['_a'])
        self.assertEqual(repin.declared_additions({'added_functions': ['_b']}, two), ['_b'])
        with self.assertRaisesRegex(ValueError, 'does not declare the profile'):
            repin.declared_additions(item, ['/O2', '/DHERCULES_ENGINE3'])
        with self.assertRaisesRegex(ValueError, 'one list for the unit'):
            repin.declared_additions(item)                      # an inventory refresh knows no profiles
        for bad in ({}, {'': ['_a']}, {'/O2  /Gy': []}, {'/O2': ['a']}, {'/O2': ['_a', '_a']}, {'/O2': {'/O2': []}}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                repin.declared_removals({'removed_functions': bad}, one)

    def test_without_alias_receipts_or_additions_findings_are_unchanged(self):
        result = dict(exact=True, source_alias_checks={'_x': dict(functions=2, uses=[1]), '_y': dict(functions=0)})
        self.assertEqual(repin.expected_after(result, [], None), repin.invariant(result))
        self.assertEqual(repin.expected_after(dict(exact=True), ['_a'], None), {'exact': True})

if __name__=='__main__':unittest.main()
