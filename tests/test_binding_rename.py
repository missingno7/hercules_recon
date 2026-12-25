"""reviewed-binding-rename-v1: derivation refusals and an end-to-end repin.apply() transaction.

No compiler and no original image: tiny real COFF objects stand in for the compiled units and a
fake comparator emulates relocated_compare's name/addend/destination checks against fixed native
destinations, so the transaction, descendant manifests, proofs and preservation run unmodified.
"""
import contextlib
import copy
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import binding_rename
import match
import repin
import unit_refresh
from coff import COFF
from test_file_data_owner import owner_file

T = 'assets/pc/HERCULES/ENG1.DLL'
OWNER_SOURCE = b'int owner[8];' + bytes([10])
RELOCATED = 'FUNCTION_MATCH_RELOCATED'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_coff(path, functions, externals, labels=()):
    """functions: [(name, code, [(offset, symbol, type)])]; externals: [(name, coff type)];
    labels: [(name, value, section)] as VC5 compiler labels (storage class 6)."""
    symbols = []
    for number, (name, code, relocations) in enumerate(functions, 1):
        symbols.append(('.text', 0, number, 0, 3, [struct.pack('<IHHIHB3x', len(code), len(relocations), 0, 0, 0, 1)]))
        symbols.append((name, 0, number, 0x20, 2, []))
    symbols += [(name, value, section, 0, 6, []) for name, value, section in labels]
    symbols += [(name, 0, 0, kind, 2, []) for name, kind in externals]
    index, position = {}, 0
    for name, *_rest in symbols:
        if name != '.text':
            index[name] = position
        position += 1 + len(_rest[-1])
    header = 20 + 40 * len(functions)
    raw, data = [], bytearray()
    for name, code, relocations in functions:
        data_ptr = header + len(data)
        data += code
        reloc_ptr = header + len(data)
        for offset, symbol, kind in relocations:
            data += struct.pack('<IIH', offset, index[symbol], kind)
        raw.append((len(code), data_ptr, reloc_ptr if relocations else 0, len(relocations)))
    strings, table = bytearray(), []
    for name, value, section, kind, storage, aux in symbols:
        if len(name) <= 8:
            field = name.encode().ljust(8, b'\0')
        else:
            field = struct.pack('<II', 0, 4 + len(strings))
            strings += name.encode() + b'\0'
        table.append(struct.pack('<8sIhHBB', field, value, section, kind, storage, len(aux)) + b''.join(aux))
    symptr = header + len(data)
    out = struct.pack('<HHIIIHH', 0x14c, len(functions), 0, symptr, position, 0, 0)
    for size, data_ptr, reloc_ptr, count in raw:
        out += struct.pack('<8sIIIIIIHHI', b'.text', 0, 0, size, data_ptr, reloc_ptr, 0, count, 0, 0x60501020)
    out += bytes(data) + b''.join(table) + struct.pack('<I', 4 + len(strings)) + bytes(strings)
    Path(path).write_bytes(out)
    return path


def write_common(path, name, size):
    """One COFF object holding a single exact-size COMMON definition (a loader-zero owner as VC5 emits it)."""
    field = name.encode().ljust(8, b'\0') if len(name) <= 8 else struct.pack('<II', 0, 4)
    strings = b'' if len(name) <= 8 else name.encode() + b'\0'
    table = struct.pack('<8sIhHBB', field, size, 0, 0, 2, 0)
    Path(path).write_bytes(struct.pack('<HHIIIHH', 0x14c, 0, 0, 20, 1, 0, 0) + table +
                           struct.pack('<I', 4 + len(strings)) + strings)
    return path


def function_record(rva, offsets, evidence='recovery.json#functions[m.callee]'):
    return dict(kind='function', rva=rva, size=16, evidence=[evidence],
                references=[dict(offset=o, type=20, addend=0) for o in offsets])


def owner_record(rva, size, offsets_addends, symbol):
    return dict(kind='bss', rva=rva, size=size, evidence=['evidence/owner_review.json'],
                owner=dict(source='src/owner.c', flags=['/O2'], symbol=symbol),
                identity=dict(rva=0x3000, size=6, operand=1, sha256='a' * 64),
                references=[dict(offset=o, type=6, addend=a) for o, a in offsets_addends])


class Fixture:
    """A miniature repository: callee unit, caller unit, owner user, parent manifests, review."""

    CALLER_BEFORE = b'int caller(void) { old_callee(); return cell; }\n'
    CALLER_AFTER = b'int caller(void) { new_callee(); return owner[4]; }\n'
    CALLEE_BEFORE = b'void old_callee(void) {}\n'
    CALLEE_AFTER = b'void new_callee(void) {}\n'
    OTHER = b'int other(void) { return owner[0]; }\n'
    # Native destinations are fixed facts: 0x1000 callee entry; 0x5010 the cell = owner + 0x10.

    def __init__(self, root):
        self.root = root
        for folder in ('src', 'work/cand', 'evidence/repin_snapshots', 'toolchains', 'objects'):
            (root / folder).mkdir(parents=True, exist_ok=True)
        (root / 'toolchains/manifest.json').write_text('{}')
        self.write('src/owner.c', OWNER_SOURCE)
        self.write('src/caller.c', self.CALLER_BEFORE)
        self.write('src/callee.c', self.CALLEE_BEFORE)
        self.write('src/other.c', self.OTHER)
        self.write('work/cand/caller.c', self.CALLER_AFTER)
        self.write('work/cand/callee.c', self.CALLEE_AFTER)
        caller_code = b'\xe8\0\0\0\0\xa1\0\0\0\0\xc3' + b'\x90' * 5
        caller_after = b'\xe8\0\0\0\0\xa1\x10\0\0\0\xc3' + b'\x90' * 5
        self.objects = {
            sha(self.CALLER_BEFORE): write_coff(root / 'objects/caller_before.obj', [
                ('_caller', caller_code, [(1, '_old_callee', 20), (6, '_cell', 6)])], [('_old_callee', 0x20), ('_cell', 0)]),
            sha(self.CALLER_AFTER): write_coff(root / 'objects/caller_after.obj', [
                ('_caller', caller_after, [(1, '_new_callee', 20), (6, '_owner', 6)])], [('_new_callee', 0x20), ('_owner', 0)]),
            sha(self.CALLEE_BEFORE): write_coff(root / 'objects/callee_before.obj', [('_old_callee', b'\xc3' + b'\x90' * 15, [])], []),
            sha(self.CALLEE_AFTER): write_coff(root / 'objects/callee_after.obj', [('_new_callee', b'\xc3' + b'\x90' * 15, [])], []),
            sha(self.OTHER): write_coff(root / 'objects/other.obj', [
                ('_other', b'\x90\x90\xa1\0\0\0\0\xc3' + b'\x90' * 8, [(3, '_owner', 6)])], [('_owner', 0)]),
        }
        self.NATIVE = {('m.caller', 1): 0x1000, ('m.caller', 6): 0x5010, ('m.other', 3): 0x5000}
        self.parent = dict(schema=1, evidence_files={'src/caller.c': sha(self.CALLER_BEFORE)}, functions={
            'm.caller': dict(symbols={'_old_callee': function_record(0x1000, [1]),
                                      '_cell': owner_record(0x5010, 4, [(6, 0)], '_owner')})})
        # (the cell record above is an alias of the owner in the parent manifest)
        self.parent['functions']['m.caller']['symbols']['_cell']['source_alias'] = dict(kind='compile-renaming',
                                                                                         header='src/alias.h')
        self.owner_doc = dict(schema=1, evidence_files={'src/owner.c': sha(OWNER_SOURCE)}, functions={
            'm.other': dict(symbols={'_owner': owner_record(0x5000, 0x20, [(3, 0)], '_owner')})})
        self.write_json('evidence/parent.json', self.parent)
        self.write_json('evidence/owner.json', self.owner_doc)
        self.state = dict(schema_version=1, functions=[
            self.row('m.callee', '_old_callee', 'src/callee.c', 'FUNCTION_MATCH', 0x1000),
            self.row('m.caller', '_caller', 'src/caller.c', RELOCATED, 0x2000, 'evidence/parent.json'),
            self.row('m.other', '_other', 'src/other.c', RELOCATED, 0x2100, 'evidence/owner.json')])

    def write(self, name, data):
        (self.root / name).write_bytes(data)

    def write_json(self, name, document):
        (self.root / name).write_text(json.dumps(document, indent=1) + '\n')

    def row(self, rid, symbol, source, status, rva, bindings=None):
        proof = dict(scope='s', source_sha256=sha((self.root / source).read_bytes()), toolchain='fixture')
        row = dict(id=rid, status=status, symbol=symbol, source=source, target=T, rva=hex(rva), size=16,
                   flags=['/O2'], proof=proof)
        if bindings:
            document = json.loads((self.root / bindings).read_text())
            proof.update(bindings_path=bindings, **binding_rename.proof_fields(document, rid))
        return row

    def verify(self, rows, original_root=None, relocation_candidates=None, **_):
        """Fake comparator: names, addends, destinations and binding digests, never the compiler."""
        results = []
        for row in rows:
            source = (self.root / row['source']).read_bytes()
            if sha(source) != row['proof']['source_sha256']:
                raise ValueError('Canonical source differs from accepted proof: ' + row['id'])
            obj = self.objects[sha(source)]
            section = COFF(obj).function(row['symbol'])
            result = dict(id=row['id'], exact=True, scope='s', compiled_sha256=sha(section['data']), target_sha256='t',
                          object=str(obj), object_sha256=sha(obj.read_bytes()), compile_inputs={}, command=['cl'],
                          source_sha256=sha(source), toolchain='fixture')
            if row['status'] == RELOCATED:
                binding, evidence, _ = match.reference_inputs(row['proof']['bindings_path'], row)
                if (binding_rename.reference_digest(binding) != row['proof']['bindings_sha256'] or
                        binding_rename.reference_digest(evidence) != row['proof']['reference_evidence_sha256']):
                    raise ValueError('Accepted reference bindings changed: ' + row['id'])
                exact = set(binding['symbols']) == {r['symbol'] for r in section['relocations']}
                receipts = []
                for rel in section['relocations']:
                    record = binding['symbols'].get(rel['symbol'], {})
                    addend = struct.unpack_from('<i', section['data'], rel['offset'])[0]
                    uses = [u for u in record.get('references', []) if u['offset'] == rel['offset']]
                    exact &= uses == [dict(offset=rel['offset'], type=rel['type'], addend=addend)]
                    native = self.NATIVE[(row['id'], rel['offset'])]
                    exact &= record.get('rva', -1) + addend == native and 0 <= addend < record.get('size', 0)
                    receipts.append(dict(offset=rel['offset'], type=rel['type'], symbol=rel['symbol'], addend=addend,
                                         kind=record.get('kind'), destination_rva=record.get('rva', 0) + addend,
                                         target_destination_rva=native, evidence=record.get('evidence')))
                # Same provenance fields as match.verify_rows: the manifest path read and its evidence inventory.
                result.update(exact=exact, relocated_equal=exact, references=receipts,
                              bindings_sha256=binding_rename.reference_digest(binding),
                              bindings_path=row['proof']['bindings_path'],
                              reference_evidence_sha256=binding_rename.reference_digest(evidence))
            results.append(result)
        return results, dict(compiler_calls=0, rows=len(rows))

    def review(self, **changes):
        parent_sha = sha((self.root / 'evidence/parent.json').read_bytes())
        owner_sha = sha((self.root / 'evidence/owner.json').read_bytes())
        rebind = {'symbol': '_owner', 'from': dict(row='m.other', bindings_path='evidence/owner.json',
                                                   bindings_sha256=owner_sha)}
        review = dict(schema=1, profile=binding_rename.PROFILE, reason='Callers name the owner and the renamed callee.',
                      definitions={'m.callee': dict(before='_old_callee', after='_new_callee')},
                      bindings={'m.caller': dict(bindings_path='evidence/parent.json', bindings_sha256=parent_sha,
                                                 renames={'_old_callee': '_new_callee'}, rebinds={'_cell': rebind})})
        review.update(changes)
        self.write_json('evidence/review.json', review)
        return dict(path='evidence/review.json', sha256=sha((self.root / 'evidence/review.json').read_bytes()))

    def plan(self, review, caller_candidate=None):
        caller = caller_candidate or self.CALLER_AFTER
        self.write('work/cand/caller.c', caller)
        state = (self.root / 'recovery.json').read_bytes()
        return dict(state_sha256=sha(state), promotions=[], binding_review=review, sources={
            'src/caller.c': dict(candidate='work/cand/caller.c', before_sha256=sha(self.CALLER_BEFORE),
                                 candidate_sha256=sha(caller)),
            'src/callee.c': dict(candidate='work/cand/callee.c', before_sha256=sha(self.CALLEE_BEFORE),
                                 candidate_sha256=sha(self.CALLEE_AFTER))})


@contextlib.contextmanager
def no_lock():
    yield


class EndToEndApplyTests(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[1] / 'work'
        base.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=base)
        self.root = Path(self.tmp.name).resolve()
        self.fx = Fixture(self.root)
        (self.root / 'recovery.json').write_text(json.dumps(self.fx.state, indent=2) + '\n')
        import promote
        self.patches = [patch.object(repin, 'ROOT', self.root), patch.object(binding_rename, 'ROOT', self.root),
                        patch.object(match, 'ROOT', self.root), patch.object(promote, 'lock', no_lock),
                        patch.object(promote, 'JOURNAL', self.root / 'work/promotion-journal.json'),
                        patch.object(promote, 'assert_verified_inputs', lambda *a, **k: None),
                        patch.object(repin, 'frozen_before', lambda *a, **k: None),
                        patch.object(match, 'verify_rows', self.fx.verify)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def before_report(self):
        state = json.loads((self.root / 'recovery.json').read_bytes())
        results, _ = self.fx.verify(match.accepted_rows(state['functions']))
        path = self.root / 'work/before.json'
        path.write_text(json.dumps(dict(results=results, state_sha256=sha((self.root / 'recovery.json').read_bytes()),
                                        historical_evidence={})))
        return path

    def run_apply(self, plan):
        plan_path = self.root / 'work/plan.json'
        plan_path.write_text(json.dumps(plan))
        return repin.apply(plan_path, self.before_report(), self.root, self.root / 'work/repin')

    def test_renamed_callee_and_rebound_member_are_reissued_and_reverified(self):
        receipt = self.run_apply(self.fx.plan(self.fx.review()))
        state = json.loads((self.root / 'recovery.json').read_bytes())
        rows = {r['id']: r for r in state['functions']}
        self.assertEqual(rows['m.callee']['symbol'], '_new_callee')
        self.assertEqual(rows['m.callee']['symbol_history'][0]['before'], '_old_callee')
        caller = rows['m.caller']['proof']
        self.assertTrue(caller['bindings_path'].startswith('evidence/rename_'))
        manifest = json.loads((self.root / caller['bindings_path']).read_bytes())
        binding = manifest['functions']['m.caller']['symbols']
        self.assertEqual(binding['_new_callee'], function_record(0x1000, [1]))  # identical record, new key
        owner = copy.deepcopy(self.fx.owner_doc['functions']['m.other']['symbols']['_owner'])
        owner['references'] = [dict(offset=6, type=6, addend=0x10)]  # same destination 0x5010
        self.assertEqual(binding['_owner'], owner)
        self.assertEqual(manifest['evidence_files']['evidence/parent.json'],
                         sha((self.root / 'evidence/parent.json').read_bytes()))
        self.assertEqual(manifest['evidence_files']['src/owner.c'], sha(OWNER_SOURCE))
        self.assertEqual(json.loads((self.root / 'evidence/parent.json').read_bytes()), self.fx.parent)
        history = rows['m.caller']['reference_rename_history'][0]
        self.assertEqual(history['proof']['bindings_path'], 'evidence/parent.json')
        self.assertEqual(rows['m.other']['proof']['bindings_path'], 'evidence/owner.json')  # untouched
        self.assertEqual((self.root / 'src/caller.c').read_bytes(), Fixture.CALLER_AFTER)
        self.assertEqual(receipt['binding_renames']['rows']['m.caller'],
                         {'_old_callee': ['_new_callee', 0], '_cell': ['_owner', 0x10]})
        caller_section = COFF(self.fx.objects[sha(Fixture.CALLER_AFTER)]).function('_caller')
        self.assertEqual(caller['compiled_sha256'], sha(caller_section['data']))  # only the addend field moved
        # The fresh gate verified the caller against the descendant manifest named by its new proof.
        fresh = next(r for r in receipt['results'] if r['id'] == 'm.caller')
        self.assertEqual({k: fresh[k] for k in binding_rename.PROVENANCE},
                         {k: caller[k] for k in binding_rename.PROVENANCE})

    def test_fresh_result_must_name_the_reissued_manifest(self):
        # A comparator that still reads the parent manifest for the re-issued caller fails closed.
        real = self.fx.verify

        def parent_reader(rows, **kw):
            results, stats = real(rows, **kw)
            for result in results:
                if result['id'] == 'm.caller' and 'bindings_path' in result:
                    result['bindings_path'] = 'evidence/parent.json'
            return results, stats
        before = (self.root / 'recovery.json').read_bytes()
        plan = self.fx.plan(self.fx.review())
        before_report = self.before_report()
        with patch.object(match, 'verify_rows', parent_reader), self.assertRaisesRegex(ValueError, 'all verified findings m.caller'):
            plan_path = self.root / 'work/plan.json'
            plan_path.write_text(json.dumps(plan))
            repin.apply(plan_path, before_report, self.root, self.root / 'work/repin')
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)

    def test_stale_callee_reference_rolls_back_everything(self):
        stale = b'int caller(void) { old_callee(); return owner[4]; }\n'
        self.fx.objects[sha(stale)] = write_coff(self.root / 'objects/caller_stale.obj', [
            ('_caller', b'\xe8\0\0\0\0\xa1\x10\0\0\0\xc3' + b'\x90' * 5, [(1, '_old_callee', 20), (6, '_owner', 6)])],
            [('_old_callee', 0x20), ('_owner', 0)])
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaises(ValueError):
            self.run_apply(self.fx.plan(self.fx.review(), caller_candidate=stale))
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)
        self.assertEqual((self.root / 'src/caller.c').read_bytes(), Fixture.CALLER_BEFORE)
        self.assertEqual((self.root / 'src/callee.c').read_bytes(), Fixture.CALLEE_BEFORE)
        self.assertEqual(list((self.root / 'evidence').glob('rename_*.json')), [])

    def test_unreviewed_rename_of_an_accepted_reference_fails_closed(self):
        review = self.fx.review(bindings={})
        with self.assertRaises(ValueError):
            self.run_apply(self.fx.plan(review))
        self.assertEqual((self.root / 'src/caller.c').read_bytes(), Fixture.CALLER_BEFORE)


class DeriveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.fx = Fixture(self.root)
        self.scope = patch.object(binding_rename, 'ROOT', self.root)
        self.scope.start()

    def tearDown(self):
        self.scope.stop()
        self.tmp.cleanup()

    def set_owner(self, **fields):
        """Change the accepted owner record and keep its accepted row's proof consistent."""
        record = self.fx.owner_doc['functions']['m.other']['symbols']['_owner']
        for key, value in fields.items():
            record[key] = value
        self.fx.write_json('evidence/owner.json', self.fx.owner_doc)
        row = next(r for r in self.fx.state['functions'] if r['id'] == 'm.other')
        row['proof'].update(binding_rename.proof_fields(self.fx.owner_doc, 'm.other'))

    def derive(self, mutate=None, changed=('src/caller.c', 'src/callee.c')):
        review_item = self.fx.review()
        review = json.loads((self.root / review_item['path']).read_bytes())
        if mutate:
            mutate(review)
        documents = binding_rename.parent_documents(review)
        return binding_rename.derive(self.fx.state, review, documents, review_item['path'], 'c' * 64, set(changed))

    def test_owner_proof_must_match_its_manifest(self):
        record = self.fx.owner_doc['functions']['m.other']['symbols']['_owner']
        record['size'] = 0x40
        self.fx.write_json('evidence/owner.json', self.fx.owner_doc)  # proof not updated: not the accepted record
        with self.assertRaisesRegex(ValueError, 'differs from its proof'):
            self.derive()

    def test_valid_review_derives_one_descendant_manifest(self):
        plan = self.derive()
        self.assertEqual(plan.definitions, {'m.callee': '_new_callee'})
        self.assertEqual(plan.rows['m.caller'], {'_old_callee': ('_new_callee', 0), '_cell': ('_owner', 0x10)})
        (path, document), = plan.manifests.values()
        self.assertEqual(document['binding_rename_review'], 'evidence/review.json')

    def test_refusals(self):
        bindings = lambda r: r['bindings']['m.caller']
        cases = {
            'storage rename': lambda r: bindings(r).update(renames={'_cell': '_owner'}, rebinds={}),
            'parent changed': lambda r: bindings(r).update(bindings_sha256='0' * 64),
            'owner outside': None,
            'unchanged source': None,
            'stale definition': lambda r: r['definitions']['m.callee'].update(before='_other_name'),
            'two names': lambda r: bindings(r)['renames'].update({'_old_callee': '_third'}) or
                         r['definitions']['m.callee'].update(after='_new_callee'),
            'empty reason': lambda r: r.update(reason=' '),
            'overlap': lambda r: bindings(r)['renames'].update({'_cell': '_x'}),
            'collision': 'collision',
        }
        for label, mutate in cases.items():
            with self.subTest(label):
                if label == 'owner outside':  # the cell would sit 4 bytes before the owner
                    self.set_owner(rva=0x5014)
                    with self.assertRaisesRegex(ValueError, 'inside its owner'):
                        self.derive()
                    self.set_owner(rva=0x5000)
                    continue
                if label == 'collision':  # two accepted definitions cannot take one name
                    with self.assertRaisesRegex(ValueError, 'Duplicate definition rename'):
                        self.derive(lambda r: r['definitions'].update({'m.other': dict(before='_other', after='_new_callee')}),
                                    changed=('src/caller.c', 'src/callee.c', 'src/other.c'))
                    continue
                if label == 'unchanged source':
                    with self.assertRaises(ValueError):
                        self.derive(changed=('src/callee.c',))
                    continue
                with self.assertRaises(ValueError):
                    self.derive(mutate)

    def test_reissued_findings_compare_descendant_provenance(self):
        # Shape of the first real use (W1, eng3.1a320): only the manifest path, binding digest and
        # evidence inventory move to the descendant; references match after the reviewed rename.
        use = dict(offset=10, type=20, symbol='_old', addend=0, kind='function', destination_rva=0x1000,
                   target_destination_rva=0x1000, evidence=['recovery.json#functions[m.callee]'], one_past=False)
        before = dict(exact=True, scope='s', bindings_path='evidence/parent.json', bindings_sha256='p',
                      reference_evidence_sha256='pe', references=[use])
        provenance = dict(bindings_path='evidence/rename_x.json', bindings_sha256='d', reference_evidence_sha256='de')
        after = dict(before, references=[dict(use, symbol='_new')], **provenance)
        changes = {'_old': ('_new', 0)}
        self.assertEqual(binding_rename.expected_findings(before, changes, None, provenance),
                         binding_rename.observed_findings(after, changes, provenance))
        self.assertNotEqual(binding_rename.expected_findings(before, changes),  # the W1 failure
                            binding_rename.observed_findings(after, changes))
        wrong = dict(provenance, bindings_path='evidence/other.json')
        self.assertNotEqual(binding_rename.expected_findings(before, changes, None, wrong),
                            binding_rename.observed_findings(after, changes, wrong))
        with self.assertRaises(ValueError):
            binding_rename.expected_findings(before, changes, None, dict(bindings_path='evidence/rename_x.json'))

    def test_anchor_inside_the_caller_is_not_independent(self):
        self.set_owner(identity=dict(rva=0x2004, size=6, operand=1, sha256='a' * 64))
        with self.assertRaisesRegex(ValueError, 'anchor lies inside the caller'):
            self.derive()


class LocalLabelRenameTests(unittest.TestCase):
    """VC5 numbers a jump table's own label after the whole unit: reviewed $L renames, nothing else."""

    SOURCE = 'src/table.c'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        (self.root / 'evidence').mkdir()
        self.scope = patch.object(binding_rename, 'ROOT', self.root)
        self.scope.start()
        self.addCleanup(self.scope.stop)
        self.addCleanup(self.tmp.cleanup)
        self.table = dict(kind='local', role='table', rva=0x112c, size=16, evidence=['evidence/review.json#tables.m.a'],
                          references=[dict(offset=87, type=6, addend=0)])
        self.case = dict(kind='local', role='code', rva=0x10ab, size=1, evidence=['evidence/review.json#cases.m.a'],
                         references=[dict(offset=220, type=6, addend=0)])
        self.binding_a = dict(symbols={'$L167': self.table, '$L104': self.case,
                                       '_callee': function_record(0x1000, [66])},
                              tables=[dict(offset=220, size=16, evidence=['evidence/review.json#tables.m.a'])])
        self.binding_b = dict(symbols={'$L167': copy.deepcopy(self.table)})  # another row, the same label number
        self.document = dict(schema=1, evidence_files={})
        self.path = 'evidence/parent.json'
        self.publish()

    def publish(self):
        self.document['functions'] = {'m.a': self.binding_a, 'm.b': self.binding_b}
        (self.root / self.path).write_text(json.dumps(self.document, indent=1) + '\n')
        self.state = dict(functions=[self.row('m.a'), self.row('m.b')])

    def row(self, rid):
        proof = dict(scope='s', bindings_path=self.path,
                     bindings_sha256=binding_rename.reference_digest(self.document['functions'][rid]))
        return dict(id=rid, status=RELOCATED, symbol='_' + rid, source=self.SOURCE, target=T, rva='0x1000', size=16,
                    flags=['/O2'], proof=proof)

    def derive(self, renames, rows=('m.a',), mutate=None):
        sha_ = sha((self.root / self.path).read_bytes())
        items = {rid: dict(bindings_path=self.path, bindings_sha256=sha_,
                           renames=renames[rid] if isinstance(renames, dict) and rid in renames else renames)
                 for rid in rows}
        review = dict(schema=1, profile=binding_rename.PROFILE, reason='Labels renumbered by a larger unit.', bindings=items)
        if mutate:
            mutate(review)
        return binding_rename.derive(self.state, review, binding_rename.parent_documents(review), 'evidence/r.json',
                                     'c' * 64, {self.SOURCE})

    def test_a_table_label_is_renamed_and_nothing_else_changes(self):
        plan = self.derive({'$L167': '$L223'})
        self.assertEqual(plan.rows, {'m.a': {'$L167': ('$L223', 0)}})
        self.assertEqual(plan.callee_names, {})  # labels are never definitions
        (path, document), = plan.manifests.values()
        derived = document['functions']['m.a']
        self.assertEqual(derived['symbols']['$L223'], self.table)  # kind, role, rva, size, evidence and uses
        self.assertEqual(derived['tables'], self.binding_a['tables'])  # tables name offsets, never labels
        self.assertEqual(sorted(derived['symbols']), ['$L104', '$L223', '_callee'])
        self.assertEqual(document['functions']['m.b'], self.binding_b)  # other rows keep their key
        self.assertEqual(json.loads((self.root / self.path).read_bytes()), self.document)  # parent is provenance

    def test_labels_are_scoped_to_their_row(self):
        plan = self.derive({'m.a': {'$L167': '$L223'}, 'm.b': {'$L167': '$L300'}}, rows=('m.a', 'm.b'))
        self.assertEqual((plan.rows['m.a'], plan.rows['m.b']), ({'$L167': ('$L223', 0)}, {'$L167': ('$L300', 0)}))

    def test_a_renumbering_may_shift_several_labels_in_any_order(self):
        for renames in ({'$L104': '$L105', '$L167': '$L104'}, {'$L167': '$L104', '$L104': '$L105'},
                        {'$L167': '$L104', '$L104': '$L167'}):
            with self.subTest(renames=renames):
                plan = self.derive(renames)
                symbols = plan.manifests[self.path][1]['functions']['m.a']['symbols']
                originals = {'$L104': self.case, '$L167': self.table}
                for old, (new, delta) in plan.rows['m.a'].items():
                    self.assertEqual((symbols[new], delta), (originals[old], 0))
                self.assertEqual(len(symbols), len(self.binding_a['symbols']))

    def test_refusals(self):
        self.binding_a['symbols']['$L170'] = dict(self.case, role='section', rva=0x1000, size=16)
        self.binding_a['symbols']['$L171'] = dict(self.case, rva=0x10c0, references=[dict(offset=228, type=6, addend=0)])
        self.publish()
        for label, renames in {
                'new name is not a label': {'$L167': '_table'}, 'unnumbered label': {'$L167': '$Lx'},
                'lowercase': {'$L167': '$l223'}, 'suffix': {'$L167': '$L223a'}, 'prefix': {'$L167': 'x$L223'},
                'same name': {'$L167': '$L167'}, 'old record absent': {'$L999': '$L223'},
                'section role': {'$L170': '$L223'}, 'a function takes a label name': {'_callee': '$L223'},
                'collision with another record': {'$L167': '$L104'}, 'collision with an untouched record': {'$L167': '$L171'},
                'non-injective': {'$L167': '$L223', '$L104': '$L223'}, 'to a local': {'$L167': '_callee'}}.items():
            with self.subTest(label), self.assertRaises(ValueError):
                self.derive(renames)

    def test_a_local_record_renamed_to_a_non_label_name_or_a_non_label_local_is_refused(self):
        self.binding_a['symbols']['_odd'] = dict(self.case, rva=0x10c0, references=[dict(offset=228, type=6, addend=0)])
        self.publish()
        with self.assertRaisesRegex(ValueError, 'compiler labels'):
            self.derive({'_odd': '$L223'})

    def test_a_label_named_by_another_record_or_field_is_refused(self):
        for mutate in (lambda: self.binding_a['tables'][0].update(evidence=['$L167']),
                       lambda: self.binding_a['tables'][0].update(label='$L167'),
                       lambda: self.binding_a['symbols']['_callee']['evidence'].append('$L167'),
                       lambda: self.binding_a.update(coff_identity=dict(symbol='$L167'))):
            self.setUp()
            mutate()
            self.publish()
            with self.assertRaisesRegex(ValueError, 'referenced by name'):
                self.derive({'$L167': '$L223'})

    def declare_table(self, symbol='$L167'):
        self.binding_a['tables'] = [dict(offset=220, size=16, symbol=symbol, profile='coff-local-byte-table-v1',
                                         sha256='b' * 64, evidence=['evidence/review.json#tables.m.a'])]
        self.publish()

    def test_a_table_declaration_follows_its_renamed_label(self):
        self.declare_table()
        plan = self.derive({'$L167': '$L223'})
        derived = plan.manifests[self.path][1]['functions']['m.a']
        self.assertEqual(derived['symbols']['$L223'], self.table)  # the record is copied verbatim
        expected = copy.deepcopy(self.binding_a['tables'])
        expected[0]['symbol'] = '$L223'
        self.assertEqual(derived['tables'], expected)  # only the declared name moves
        self.assertEqual({k: v for k, v in derived.items() if k not in ('symbols', 'tables')},
                         {k: v for k, v in self.binding_a.items() if k not in ('symbols', 'tables')})

    def test_a_shifted_renumbering_renames_declarations_simultaneously(self):
        self.declare_table('$L167')
        plan = self.derive({'$L104': '$L105', '$L167': '$L104'})
        derived = plan.manifests[self.path][1]['functions']['m.a']
        self.assertEqual(derived['tables'][0]['symbol'], '$L104')
        self.assertEqual(derived['symbols']['$L104'], self.table)
        self.assertEqual(derived['symbols']['$L105'], self.case)

    def test_a_declaration_rename_may_not_collide(self):
        self.declare_table('$L167')
        self.binding_a['tables'].append(dict(offset=240, size=4, symbol='$L223', evidence=['x']))
        self.publish()
        with self.assertRaises(ValueError):
            self.derive({'$L167': '$L223'})

    def test_byte_table_receipts_accept_exactly_the_renamed_label(self):
        receipt = dict(symbol='$L167', offset=220, size=16, rva=0x112c, sha256='b' * 64, unique=True)
        use = dict(offset=87, type=6, symbol='$L167', addend=0, kind='local', destination_rva=0x112c,
                   target_destination_rva=0x112c, evidence=['e'], one_past=False)
        before = dict(exact=True, references=[use], byte_table_checks=[receipt])
        changes = {'$L167': ('$L223', 0)}
        after = dict(before, references=[dict(use, symbol='$L223')], byte_table_checks=[dict(receipt, symbol='$L223')])
        expected = binding_rename.expected_findings(before, changes)
        self.assertEqual(expected, binding_rename.observed_findings(after, changes))
        for wrong in (dict(after, byte_table_checks=[receipt]),  # receipt not renamed
                      dict(after, byte_table_checks=[dict(receipt, symbol='$L224')]),
                      dict(after, byte_table_checks=[dict(receipt, symbol='$L223', sha256='c' * 64)])):
            self.assertNotEqual(expected, binding_rename.observed_findings(wrong, changes))

    def test_local_renames_need_an_accepted_unchanged_binding(self):
        with self.assertRaisesRegex(ValueError, 'differs from its proof'):
            self.state['functions'][0]['proof']['bindings_sha256'] = '0' * 64
            self.derive({'$L167': '$L223'})

    def test_repin_findings_accept_exactly_the_renamed_local_symbol(self):
        use = dict(offset=87, type=6, symbol='$L167', addend=0, kind='local', destination_rva=0x112c,
                   target_destination_rva=0x112c, evidence=['evidence/review.json#tables.m.a'], one_past=False)
        other = dict(use, offset=66, symbol='$L104', destination_rva=0x10ab, target_destination_rva=0x10ab)
        before = dict(exact=True, scope='s', references=[use, other])
        changes = {'$L167': ('$L223', 0)}
        after = dict(before, references=[dict(use, symbol='$L223'), other])
        expected = binding_rename.expected_findings(before, changes)
        self.assertEqual(expected, binding_rename.observed_findings(after, changes))
        for wrong in (dict(before, references=[use, other]),  # not renamed
                      dict(after, references=[dict(use, symbol='$L224'), other]),  # another name
                      dict(after, references=[dict(use, symbol='$L223', addend=4), other]),
                      dict(after, references=[dict(use, symbol='$L223', destination_rva=0x1130), other]),
                      dict(after, references=[dict(use, symbol='$L223'), dict(other, symbol='$L105')])):  # unreviewed
            with self.subTest(wrong=wrong['references']):
                self.assertNotEqual(expected, binding_rename.observed_findings(wrong, changes))

    def test_the_gate_needs_the_descendant_key_and_still_checks_role_and_rva(self):
        import masked
        from test_matching import make_pe
        from test_relocated import binding, coff_file
        code = bytes.fromhex('ff248500000000c300000000')
        native = bytes.fromhex('ff2485') + struct.pack('<I', 0x401008) + b'\xc3' + struct.pack('<I', 0x401007)
        parent = dict(symbols={'$L167': binding('local', 0x1008, 4, (3, masked.DIR32, 0), role='table'),
                               '$L168': binding('local', 0x1007, 1, (8, masked.DIR32, 0), role='code')},
                      tables=[dict(offset=8, size=4, evidence=['independent switch table bounds'])])
        self.binding_a = parent
        self.publish()
        plan = self.derive({'$L167': '$L223', '$L168': '$L224'})
        descendant = plan.manifests[self.path][1]['functions']['m.a']

        def compare(bindings, table_value=8, case_value=7):
            obj, target = self.root / 'f.obj', self.root / 'f.dll'
            coff_file(obj, code, [(3, 1, masked.DIR32), (8, 2, masked.DIR32)],
                      [('_sample', 0, 1, 0x20), ('$L223', table_value, 1, 0), ('$L224', case_value, 1, 0)])
            make_pe(target)
            image = bytearray(target.read_bytes())
            image[0x400:0x400 + len(native)] = native
            target.write_bytes(image)
            return masked.relocated_compare(obj, '_sample', target, 0x1000, len(native), bindings)

        with self.assertRaisesRegex(ValueError, 'Binding inventory differs'):
            compare(parent)  # the pre-rename key no longer names the compiled label
        self.assertTrue(compare(descendant)['relocated_equal'])
        # The label moving (rva) or the table becoming a case label (role) is still refused by the gate.
        with self.assertRaises(ValueError):
            compare(descendant, table_value=9)
        wrong_role = copy.deepcopy(descendant)
        wrong_role['symbols']['$L223']['role'] = 'code'
        with self.assertRaises(ValueError):
            compare(wrong_role)


class LabelRefreshTests(unittest.TestCase):
    """unit_refresh admits VC5 label renumbering in place; accepted users still need their reviewed renames."""

    def objects(self, root, after_names):
        code = bytes.fromhex('ff248500000000c3') + bytes([0x90]) * 8
        before = COFF(write_coff(root / 'b.obj', [('_user', code, [(3, '$L10', 6)]), ('_other', code, [(3, '$L12', 6)])],
                                 [], labels=[('$L10', 8, 1), ('$L12', 8, 2)]))
        renamed = dict(zip(('$L10', '$L12'), after_names))
        after = COFF(write_coff(root / 'a.obj', [('_user', code, [(3, renamed['$L10'], 6)]),
                                                 ('_other', code, [(3, renamed['$L12'], 6)])],
                                [], labels=[(renamed['$L10'], 8, 1), (renamed['$L12'], 8, 2)]))
        return before, after

    def declaration(self, before, after, pairs):
        record = lambda coff, name: next(r for r in unit_refresh.symbol_records(coff) if r['name'] == name)
        return dict(profile='reviewed-unit-delta-v2', removed=[], added=[], rebases=[], renames=[],
                    symbol_renames=[dict(before=record(before, a), after=record(after, b)) for a, b in pairs],
                    review='evidence/r.json', review_sha256='0' * 64)

    def test_shifted_labels_are_renamed_in_place(self):
        with tempfile.TemporaryDirectory() as directory:
            before, after = self.objects(Path(directory), ('$L8', '$L10'))  # $L10 -> $L8 while $L12 -> $L10
            declaration = self.declaration(before, after, [('$L10', '$L8'), ('$L12', '$L10')])
            result = unit_refresh.check_delta(before, after, declaration, {'_user': '_user'},
                                              allow_protected_renames=True)
            self.assertEqual(result['symbol_renames'], {'$L10': '$L8', '$L12': '$L10'})
            self.assertEqual([r['function'] for r in result['protected_renamed_references']], ['_user'])
            with self.assertRaises(ValueError):  # an accepted user needs its reviewed binding rename
                unit_refresh.check_delta(before, after, declaration, {'_user': '_user'})
            with self.assertRaises(ValueError):  # an undeclared renumbering stays an undeclared delta
                unit_refresh.check_delta(before, after, self.declaration(before, after, [('$L10', '$L8')]), set())

    def test_labels_rename_only_between_label_names(self):
        with tempfile.TemporaryDirectory() as directory:
            before, after = self.objects(Path(directory), ('_x', '$L12'))
            with self.assertRaises(ValueError):
                unit_refresh.check_delta(before, after, self.declaration(before, after, [('$L10', '_x')]), set())


class ProtectedRenameRefreshTests(unittest.TestCase):
    """unit_refresh admits an accepted definition renamed in place only when it is reviewed."""

    def objects(self, root):
        before = COFF(write_coff(root / 'b.obj', [('_callee', b'\xc3' + b'\x90' * 15, []),
                                                  ('_user', b'\xe8\0\0\0\0\xc3' + b'\x90' * 10, [(1, '_callee', 20)])], []))
        after = COFF(write_coff(root / 'a.obj', [('_renamed', b'\xc3' + b'\x90' * 15, []),
                                                 ('_user', b'\xe8\0\0\0\0\xc3' + b'\x90' * 10, [(1, '_renamed', 20)])], []))
        return before, after

    def test_reviewed_definition_and_reference_rename(self):
        with tempfile.TemporaryDirectory() as directory:
            before, after = self.objects(Path(directory))
            record = lambda coff, name: next(r for r in unit_refresh.symbol_records(coff) if r['name'] == name)
            declaration = dict(profile='reviewed-unit-delta-v2', removed=[], added=[], rebases=[], renames=[],
                               symbol_renames=[dict(before=record(before, '_callee'), after=record(after, '_renamed'))],
                               review='evidence/r.json', review_sha256='0' * 64)
            result = unit_refresh.check_delta(before, after, declaration, {'_callee': '_renamed', '_user': '_user'},
                                              allow_protected_renames=True)
            self.assertEqual(result['protected_renamed_references'][0]['function'], '_user')
            for protected, allow in (({'_callee', '_user'}, True), ({'_callee': '_renamed', '_user': '_user'}, False),
                                     ({'_callee': '_other', '_user': '_user'}, True)):
                with self.assertRaises(ValueError):
                    unit_refresh.check_delta(before, after, declaration, protected, allow_protected_renames=allow)


class OwnerFixture:
    """Four accepted RELOCATED rows over two binding documents; three use the owner src/pipe.c."""

    PIPE_BEFORE = b'ENG1Pipe g_pipe = {0};\n'
    PIPE_AFTER = b'ENG1Pipe g_pipe;\n'
    NATIVE = {('m.p1', 1): 0x6010, ('m.p2', 1): 0x6010, ('m.p3', 1): 0x6010, ('m.p4', 1): 0x1000}

    def __init__(self, root):
        self.root = root
        for folder in ('src', 'work/cand', 'evidence/repin_snapshots', 'toolchains', 'objects'):
            (root / folder).mkdir(parents=True, exist_ok=True)
        (root / 'toolchains/manifest.json').write_text('{}')
        self.write('src/pipe.c', self.PIPE_BEFORE)
        self.write('work/cand/pipe.c', self.PIPE_AFTER)
        self.objects = {}
        # Owner objects by owner-source hash; any other owner source compiles to the same exact COMMON.
        self.owner_objects = {}
        self.owner_default = write_common(root / 'objects/pipe_owner.obj', '_pipe', 0x40)
        for name in ('p1', 'p2', 'p3', 'p4'):
            source = ('int %s(void) { return g_pipe.w[4]; }\n' % name).encode()
            self.write('src/%s.c' % name, source)
            if name == 'p4':
                code, relocation = b'\xe8\0\0\0\0\xc3' + b'\x90' * 10, (1, '_helper', 20)
                externals = [('_helper', 0x20)]
            else:
                code, relocation = b'\xa1\x10\0\0\0\xc3' + b'\x90' * 10, (1, '_pipe', 6)
                externals = [('_pipe', 0)]
            self.objects[sha(source)] = write_coff(root / ('objects/%s.obj' % name), [('_' + name, code, [relocation])],
                                                   externals)
        self.doc_a = dict(schema=1, evidence_files={'src/pipe.c': sha(self.PIPE_BEFORE), 'src/p4.c': sha(self.source('p4'))},
                          functions={'m.p1': dict(symbols={'_pipe': self.owner()}),
                                     'm.p2': dict(symbols={'_pipe': self.owner()}),
                                     'm.p4': dict(symbols={'_helper': function_record(0x1000, [1])})})
        self.doc_b = dict(schema=1, evidence_files={'src/pipe.c': sha(self.PIPE_BEFORE)},
                          functions={'m.p3': dict(symbols={'_pipe': self.owner()})})
        self.write_json('evidence/pipe_a.json', self.doc_a)
        self.write_json('evidence/pipe_b.json', self.doc_b)
        self.state = dict(schema_version=1, functions=[
            self.row('m.p1', 'p1', 'evidence/pipe_a.json', self.doc_a),
            self.row('m.p2', 'p2', 'evidence/pipe_a.json', self.doc_a),
            self.row('m.p3', 'p3', 'evidence/pipe_b.json', self.doc_b),
            self.row('m.p4', 'p4', 'evidence/pipe_a.json', self.doc_a)])

    @staticmethod
    def owner():
        record = owner_record(0x6000, 0x40, [(1, 0x10)], '_pipe')
        record['owner']['source'] = 'src/pipe.c'
        return record

    def source(self, name):
        return (self.root / ('src/%s.c' % name)).read_bytes()

    def write(self, name, data):
        (self.root / name).write_bytes(data)

    def write_json(self, name, document):
        (self.root / name).write_text(json.dumps(document, indent=1) + '\n')

    def row(self, rid, name, bindings, document):
        proof = dict(scope='s', source_sha256=sha(self.source(name)), toolchain='fixture', bindings_path=bindings,
                     **binding_rename.proof_fields(document, rid))
        return dict(id=rid, status=RELOCATED, symbol='_' + name, source='src/%s.c' % name, target=T, rva='0x2000', size=16,
                    flags=['/O2'], proof=proof)

    def verify(self, rows, original_root=None, relocation_candidates=None, **_):
        """Fake comparator: record names, addends, destinations and the loader-zero owner pin (never the compiler)."""
        results = []
        for row in rows:
            source = (self.root / row['source']).read_bytes()
            if sha(source) != row['proof']['source_sha256']:
                raise ValueError('Canonical source differs from accepted proof: ' + row['id'])
            obj = self.objects[sha(source)]
            section = COFF(obj).function(row['symbol'])
            binding, evidence, _ = match.reference_inputs(row['proof']['bindings_path'], row)
            if (binding_rename.reference_digest(binding) != row['proof']['bindings_sha256'] or
                    binding_rename.reference_digest(evidence) != row['proof']['reference_evidence_sha256']):
                raise ValueError('Accepted reference bindings changed: ' + row['id'])
            storage = {}
            for name, record in binding['symbols'].items():
                if 'owner' in record:  # match.verify_rows: the owner context is compiled from the current file
                    owner = record['owner']['source']
                    if evidence['files'].get(owner) != sha((self.root / owner).read_bytes()):
                        raise ValueError('Loader-zero owner source/include context must be independently pinned: ' + name)
                    # match.verify_rows' storage_objects receipt: the owner object and its literal include closure.
                    owner_object = self.owner_objects.get(sha((self.root / owner).read_bytes()), self.owner_default)
                    closure = match.compile_inputs(self.root / owner, record['owner']['flags'], match.DEFAULT_TOOLCHAIN)
                    storage[name] = dict(object=str(owner_object), object_sha256=sha(owner_object.read_bytes()),
                                         command=['cl'], compile_inputs={str(p): h for p, h in closure.items()})
            exact = set(binding['symbols']) == {r['symbol'] for r in section['relocations']}
            for rel in section['relocations']:
                record = binding['symbols'].get(rel['symbol'], {})
                addend = struct.unpack_from('<i', section['data'], rel['offset'])[0]
                exact &= record.get('rva', -1) + addend == self.NATIVE[(row['id'], rel['offset'])]
                exact &= 0 <= addend < record.get('size', 0)
            results.append(dict(id=row['id'], exact=exact, relocated_equal=exact, scope='s',
                                compiled_sha256=sha(section['data']), target_sha256='t', object=str(obj),
                                object_sha256=sha(obj.read_bytes()), compile_inputs={}, command=['cl'],
                                source_sha256=sha(source), toolchain='fixture',
                                bindings_sha256=binding_rename.reference_digest(binding),
                                bindings_path=row['proof']['bindings_path'],
                                reference_evidence_sha256=binding_rename.reference_digest(evidence)))
            if storage:
                results[-1]['storage_objects'] = storage
        return results, dict(compiler_calls=0, rows=len(rows))

    def review(self, **changes):
        sha_a = sha((self.root / 'evidence/pipe_a.json').read_bytes())
        sha_b = sha((self.root / 'evidence/pipe_b.json').read_bytes())
        spec = lambda path, digest: dict(bindings_path=path, bindings_sha256=digest)
        review = dict(schema=1, profile=binding_rename.PROFILE, reason='The pipeline owner becomes uninitialized COMMON.',
                      owner_revisions={'src/pipe.c': dict(
                          before=sha(self.PIPE_BEFORE), after=sha(self.PIPE_AFTER),
                          rows={'m.p1': spec('evidence/pipe_a.json', sha_a), 'm.p2': spec('evidence/pipe_a.json', sha_a),
                                'm.p3': spec('evidence/pipe_b.json', sha_b)})})
        review.update(changes)
        self.write_json('evidence/pipe_review.json', review)
        return dict(path='evidence/pipe_review.json', sha256=sha((self.root / 'evidence/pipe_review.json').read_bytes()))

    def plan(self, review):
        state = (self.root / 'recovery.json').read_bytes()
        return dict(state_sha256=sha(state), promotions=[], binding_review=review, sources={
            'src/pipe.c': dict(candidate='work/cand/pipe.c', before_sha256=sha(self.PIPE_BEFORE),
                               candidate_sha256=sha(self.PIPE_AFTER))})


class OwnerRevisionDeriveTests(unittest.TestCase):
    HASHES = {'src/pipe.c': (sha(OwnerFixture.PIPE_BEFORE), sha(OwnerFixture.PIPE_AFTER))}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.fx = OwnerFixture(self.root)
        self.scope = patch.object(binding_rename, 'ROOT', self.root)
        self.scope.start()

    def tearDown(self):
        self.scope.stop()
        self.tmp.cleanup()

    def derive(self, mutate=None, changed=('src/pipe.c',), hashes='default'):
        item = self.fx.review()
        review = json.loads((self.root / item['path']).read_bytes())
        if mutate:
            mutate(review)
        documents = binding_rename.parent_documents(review)
        return binding_rename.derive(self.fx.state, review, documents, item['path'], 'c' * 64, set(changed),
                                     self.HASHES if hashes == 'default' else hashes)

    def refuses(self, pattern, mutate=None, **kw):
        with self.assertRaisesRegex(ValueError, pattern):
            self.derive(mutate, **kw)

    def reseal(self, name, document, row_id):
        """Rewrite one accepted manifest and keep its accepted row's proof consistent."""
        self.fx.write_json(name, document)
        row = next(r for r in self.fx.state['functions'] if r['id'] == row_id)
        row['proof'].update(binding_rename.proof_fields(document, row_id))
        return sha((self.root / name).read_bytes())

    def test_pins_move_and_nothing_else(self):
        plan = self.derive()
        before, after = self.HASHES['src/pipe.c']
        self.assertEqual(plan.rows, {'m.p1': {}, 'm.p2': {}, 'm.p3': {}})
        self.assertEqual(plan.definitions, {})
        self.assertEqual(plan.owner_revisions(), {'src/pipe.c': dict(before=before, after=after, rows=['m.p1', 'm.p2', 'm.p3'])})
        for path, parent in (('evidence/pipe_a.json', self.fx.doc_a), ('evidence/pipe_b.json', self.fx.doc_b)):
            new_path, document = plan.manifests[path]
            self.assertTrue(new_path.startswith('evidence/rename_'))
            self.assertEqual(document['evidence_files']['src/pipe.c'], after)
            self.assertEqual(document['functions'], parent['functions'])  # every binding verbatim, m.p4 included
            self.assertEqual(document['evidence_files'][path], sha((self.root / path).read_bytes()))
            self.assertEqual(document['evidence_files']['evidence/pipe_review.json'], 'c' * 64)  # derive's review_sha
            rest = {k: v for k, v in document['evidence_files'].items()
                    if k not in ('src/pipe.c', path, 'evidence/pipe_review.json')}
            self.assertEqual(rest, {k: v for k, v in parent['evidence_files'].items() if k != 'src/pipe.c'})
            self.assertEqual(json.loads((self.root / path).read_bytes()), parent)  # the parent stays provenance

    def test_the_derivation_is_the_parent_with_the_pin_undone(self):
        plan = self.derive()
        path = 'evidence/pipe_a.json'
        restored = copy.deepcopy(plan.manifests[path][1])
        restored['evidence_files']['src/pipe.c'] = self.HASHES['src/pipe.c'][0]
        for name in (path, 'evidence/pipe_review.json'):
            del restored['evidence_files'][name]
        del restored['binding_rename_review']
        self.assertEqual(restored, self.fx.doc_a)

    def test_the_undo_check_refuses_every_other_difference(self):
        plan = self.derive()
        path = 'evidence/pipe_a.json'
        documents = binding_rename.parent_documents(dict(bindings={'x': dict(bindings_path=path)}))
        pins = plan.owner_pins[path]
        check = lambda: binding_rename._check_owner_undo(plan, documents, path, pins, 'evidence/pipe_review.json')
        check()
        document = plan.manifests[path][1]
        tampers = {
            'a record': lambda: document['functions']['m.p1']['symbols']['_pipe'].update(size=0x80),
            'a reference': lambda: document['functions']['m.p4']['symbols']['_helper']['references'].append(
                dict(offset=9, type=20, addend=0)),
            'another pin': lambda: document['evidence_files'].update({'src/p4.c': '0' * 64}),
            'the pin is not revised': lambda: document['evidence_files'].update({'src/pipe.c': pins['src/pipe.c'][0]}),
            'identity': lambda: document.update(schema=2),
            'a function is dropped': lambda: document['functions'].pop('m.p4'),
        }
        for label, tamper in tampers.items():
            with self.subTest(label):
                saved = copy.deepcopy(document)
                tamper()
                with self.assertRaises(ValueError):
                    check()
                document.clear()
                document.update(saved)
        check()

    def test_an_owner_revision_combines_with_a_reviewed_rename_of_the_same_row(self):
        self.fx.doc_a['functions']['m.p1']['symbols']['_helper'] = function_record(0x1000, [9])
        self.fx.write_json('evidence/pipe_a.json', self.fx.doc_a)
        for row_id in ('m.p1', 'm.p2', 'm.p4'):  # one document: every row's proof digest follows it
            row = next(r for r in self.fx.state['functions'] if r['id'] == row_id)
            row['proof'].update(binding_rename.proof_fields(self.fx.doc_a, row_id))
        digest = sha((self.root / 'evidence/pipe_a.json').read_bytes())

        def mutate(review):
            for spec in review['owner_revisions']['src/pipe.c']['rows'].values():
                if spec['bindings_path'] == 'evidence/pipe_a.json':
                    spec['bindings_sha256'] = digest
            review['bindings'] = {'m.p1': dict(bindings_path='evidence/pipe_a.json', bindings_sha256=digest,
                                               renames={'_helper': '_helper2'})}
        plan = self.derive(mutate, changed=('src/pipe.c', 'src/p1.c'))
        self.assertEqual(plan.rows['m.p1'], {'_helper': ('_helper2', 0)})
        self.assertEqual(plan.rows['m.p2'], {})
        document = plan.manifests['evidence/pipe_a.json'][1]
        self.assertEqual(document['evidence_files']['src/pipe.c'], self.HASHES['src/pipe.c'][1])
        self.assertEqual(document['functions']['m.p1']['symbols']['_helper2'], function_record(0x1000, [9]))
        self.assertNotIn('_helper', document['functions']['m.p1']['symbols'])
        self.assertEqual(document['functions']['m.p2'], self.fx.doc_a['functions']['m.p2'])

    def test_refusals(self):
        revision = lambda r: r['owner_revisions']['src/pipe.c']
        rows = lambda r: revision(r)['rows']
        move = lambda r, name: r['owner_revisions'].update({name: r['owner_revisions'].pop('src/pipe.c')})
        cases = [
            ('source outside src', 'canonical src', lambda r: move(r, 'recovery.json')),
            ('a header that does not exist', 'canonical src', lambda r: move(r, 'src/pipe.h')),
            ('a path that is not spelled canonically', 'canonical src', lambda r: move(r, 'src/../src/pipe.c')),
            ('a missing source', 'canonical src', lambda r: move(r, 'src/gone.c')),
            ('before is not the pinned hash', 'disagrees', lambda r: revision(r).update(before=sha(b'other'))),
            ('after differs from the plan', 'disagrees', lambda r: revision(r).update(after=sha(b'other'))),
            ('before equals after', 'Invalid owner revision', lambda r: revision(r).update(after=revision(r)['before'])),
            ('not a hash', 'Invalid owner revision', lambda r: revision(r).update(after='ABC')),
            ('no rows', 'Invalid owner revision', lambda r: revision(r).update(rows={})),
            ('extra field', 'Invalid owner revision', lambda r: revision(r).update(note='x')),
            ('extra row field', 'Invalid owner revision row', lambda r: rows(r)['m.p1'].update(renames={})),
            ('unknown review key', 'Invalid binding rename review', lambda r: r.update(non_owner_pins={})),
            ('stale parent manifest', 'Reviewed parent manifest changed', lambda r: rows(r)['m.p1'].update(
                bindings_sha256='0' * 64)),
            ('wrong manifest for a row', 'different current binding', lambda r: rows(r)['m.p3'].update(
                bindings_path='evidence/pipe_a.json')),
            ('a row that is not in the reviewed set', 'not reviewed', lambda r: rows(r).pop('m.p3')),
            ('a row that does not use the owner', 'does not use', lambda r: rows(r).update(
                {'m.p4': dict(bindings_path='evidence/pipe_a.json', bindings_sha256=rows(r)['m.p1']['bindings_sha256'])})),
            ('an unknown row', 'RELOCATED', lambda r: rows(r).update({'m.nope': rows(r)['m.p1']})),
        ]
        changed = ('src/pipe.c', 'recovery.json', 'src/pipe.h', 'src/../src/pipe.c', 'src/gone.c')
        for label, pattern, mutate in cases:
            with self.subTest(label):
                self.refuses(pattern, mutate, changed=changed)
        with self.subTest('before is not the pinned hash, even when the plan agrees'):
            hashes = {'src/pipe.c': (sha(b'other'), self.HASHES['src/pipe.c'][1])}
            self.refuses('before-hash', lambda r: revision(r).update(before=sha(b'other')), hashes=hashes)
        with self.subTest('not a changed source'):
            self.refuses('changed source', changed=())
        with self.subTest('the plan does not declare the hashes'):
            self.refuses('disagrees', hashes=None)
        with self.subTest('a plan that declares other hashes'):
            self.refuses('disagrees', hashes={'src/pipe.c': (sha(b'a'), sha(b'b'))})

    def test_refusals_from_the_ledger_and_the_bindings(self):
        functions = self.fx.state['functions']
        with self.subTest('the revised source is an accepted caller unit'):
            functions[3]['source'] = 'src/pipe.c'
            self.refuses('accepted caller')
            functions[3]['source'] = 'src/p4.c'
        with self.subTest('a row that is not accepted RELOCATED'):
            functions[0]['status'] = 'FUNCTION_MATCH'
            self.refuses('RELOCATED')
            functions[0]['status'] = RELOCATED
        with self.subTest('a row with prior raw proof'):
            functions[0]['prior_raw_proof'] = {'scope': 'raw'}
            self.refuses('RELOCATED')
            del functions[0]['prior_raw_proof']
        with self.subTest('the accepted binding differs from its proof'):
            saved = functions[0]['proof']['bindings_sha256']
            functions[0]['proof']['bindings_sha256'] = '0' * 64
            self.refuses('differs from its proof')
            functions[0]['proof']['bindings_sha256'] = saved
        self.derive()

    def test_the_document_must_pin_the_before_hash(self):
        self.fx.doc_b['evidence_files']['src/pipe.c'] = sha(b'an older owner')
        digest = self.reseal('evidence/pipe_b.json', self.fx.doc_b, 'm.p3')
        self.refuses('before-hash', lambda r: r['owner_revisions']['src/pipe.c']['rows']['m.p3'].update(bindings_sha256=digest))

    def test_only_loader_zero_and_file_data_owners_are_revisable(self):
        record = self.fx.doc_b['functions']['m.p3']['symbols']['_pipe']
        record['kind'] = 'data'  # an owner-shaped record that is neither a bss nor a file-data owner
        digest = self.reseal('evidence/pipe_b.json', self.fx.doc_b, 'm.p3')
        mutate = lambda r: r['owner_revisions']['src/pipe.c']['rows']['m.p3'].update(bindings_sha256=digest)
        self.refuses('only as a loader-zero or file-data owner', mutate)
        record['data_profile'] = 'file-data-owner-v1'  # a file-data owner is revisable too
        digest = self.reseal('evidence/pipe_b.json', self.fx.doc_b, 'm.p3')
        self.assertEqual(sorted(self.derive(mutate).owner_rows), ['m.p1', 'm.p2', 'm.p3'])

    def test_a_complete_initialized_owner_is_revisable_unless_it_holds_pointers(self):
        record = self.fx.doc_b['functions']['m.p3']['symbols']['_pipe']
        record.update(kind='data', data_profile='complete-initialized-owner-v1')
        mutate = lambda r: r['owner_revisions']['src/pipe.c']['rows']['m.p3'].update(bindings_sha256=digest)
        digest = self.reseal('evidence/pipe_b.json', self.fx.doc_b, 'm.p3')
        self.assertEqual(sorted(self.derive(mutate).owner_rows), ['m.p1', 'm.p2', 'm.p3'])
        record['pointer_payload'] = {'profile': 'literal-child-pointer-payload-v1', 'children': {}}
        digest = self.reseal('evidence/pipe_b.json', self.fx.doc_b, 'm.p3')
        self.refuses('only as a loader-zero or file-data owner', mutate)
        del record['pointer_payload']
        record['kind'] = 'bss-like'
        digest = self.reseal('evidence/pipe_b.json', self.fx.doc_b, 'm.p3')
        self.refuses('only as a loader-zero or file-data owner', mutate)

    def test_a_review_with_nothing_to_do_is_refused(self):
        self.refuses('must declare', lambda r: r.pop('owner_revisions'))


class OwnerApplyCase(unittest.TestCase):
    """repin.apply() over the synthetic tree of FIXTURE."""

    FIXTURE = OwnerFixture

    def setUp(self):
        base = Path(__file__).resolve().parents[1] / 'work'
        base.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=base)
        self.root = Path(self.tmp.name).resolve()
        self.fx = self.FIXTURE(self.root)
        (self.root / 'recovery.json').write_text(json.dumps(self.fx.state, indent=2) + '\n')
        import promote
        self.patches = [patch.object(repin, 'ROOT', self.root), patch.object(binding_rename, 'ROOT', self.root),
                        patch.object(match, 'ROOT', self.root), patch.object(promote, 'lock', no_lock),
                        patch.object(promote, 'JOURNAL', self.root / 'work/promotion-journal.json'),
                        patch.object(promote, 'assert_verified_inputs', lambda *a, **k: None),
                        patch.object(repin, 'frozen_before', lambda *a, **k: None),
                        patch.object(match, 'verify_rows', self.fx.verify)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def run_apply(self, plan, after_gate=None):
        state = json.loads((self.root / 'recovery.json').read_bytes())
        results, _ = self.fx.verify(match.accepted_rows(state['functions']))
        before = self.root / 'work/before.json'
        before.write_text(json.dumps(dict(results=results, state_sha256=sha((self.root / 'recovery.json').read_bytes()),
                                          historical_evidence={})))
        plan_path = self.root / 'work/plan.json'
        plan_path.write_text(json.dumps(plan))
        with patch.object(match, 'verify_rows', after_gate or self.fx.verify):
            return repin.apply(plan_path, before, self.root, self.root / 'work/repin')


class OwnerRevisionApplyTests(OwnerApplyCase):
    """repin.apply() with a reviewed owner revision: the pins move, the fresh gate re-verifies every accepted row."""

    def test_owner_revision_reissues_the_users_and_reverifies_everything(self):
        receipt = self.run_apply(self.fx.plan(self.fx.review()))
        rows = {r['id']: r for r in json.loads((self.root / 'recovery.json').read_bytes())['functions']}
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), OwnerFixture.PIPE_AFTER)
        for row_id, parent in (('m.p1', self.fx.doc_a), ('m.p2', self.fx.doc_a), ('m.p3', self.fx.doc_b)):
            proof = rows[row_id]['proof']
            self.assertTrue(proof['bindings_path'].startswith('evidence/rename_'))
            manifest = json.loads((self.root / proof['bindings_path']).read_bytes())
            self.assertEqual(manifest['evidence_files']['src/pipe.c'], sha(OwnerFixture.PIPE_AFTER))
            self.assertEqual(manifest['functions'][row_id], parent['functions'][row_id])  # the record is verbatim
            self.assertNotIn('src/pipe.c', proof.get('reference_snapshots', {}))  # the live file satisfies the pin
            history = rows[row_id]['reference_rename_history'][0]
            self.assertTrue(history['proof']['bindings_path'].startswith('evidence/pipe_'))
            self.assertEqual(proof['bindings_sha256'], history['proof']['bindings_sha256'])  # binding digest unchanged
            self.assertNotEqual(proof['reference_evidence_sha256'], history['proof']['reference_evidence_sha256'])
            fresh = next(r for r in receipt['results'] if r['id'] == row_id)
            self.assertEqual({k: fresh[k] for k in binding_rename.PROVENANCE},
                             {k: proof[k] for k in binding_rename.PROVENANCE})
        # The unreviewed non-user keeps its parent manifest and reads the preserved old owner pin.
        p4 = rows['m.p4']['proof']
        self.assertEqual(p4['bindings_path'], 'evidence/pipe_a.json')
        self.assertEqual(p4['reference_snapshots']['src/pipe.c'],
                         'evidence/repin_snapshots/%s.txt' % sha(OwnerFixture.PIPE_BEFORE))
        self.assertNotIn('reference_rename_history', rows['m.p4'])
        self.assertEqual(receipt['binding_renames']['owner_revisions']['src/pipe.c']['rows'], ['m.p1', 'm.p2', 'm.p3'])
        self.assertEqual(receipt['binding_renames']['rows']['m.p1'], {})
        self.assertEqual(len(receipt['preserved']), 4)

    def test_storage_rename_and_move_apply_before_the_full_gate(self):
        destination = 'src/dest.c'
        before, after = b'/* empty */\n', b'int renamed[16];\n'
        self.fx.write(destination, before)
        self.fx.write('work/cand/dest.c', after)
        new_object = write_common(self.root / 'objects/dest.obj', '_renamed', 0x40)
        self.fx.owner_objects[sha(after)] = new_object
        review_pin = self.fx.review()
        review = json.loads((self.root / review_pin['path']).read_bytes())
        users = review['owner_revisions']['src/pipe.c']['rows']
        review['bindings'] = {rid: dict(pin, storage_renames={'_pipe': dict(symbol='_renamed', owner_source=destination)})
                              for rid, pin in users.items()}
        self.fx.write_json(review_pin['path'], review)
        review_pin['sha256'] = sha((self.root / review_pin['path']).read_bytes())
        plan = self.fx.plan(review_pin)
        plan['sources'][destination] = dict(candidate='work/cand/dest.c', before_sha256=sha(before),
                                            candidate_sha256=sha(after))
        for rid in users:
            short = rid.split('.')[1]
            source = 'src/%s.c' % short
            old = (self.root / source).read_bytes()
            new = old.replace(b'g_pipe', b'renamed')
            candidate = 'work/cand/%s.c' % short
            self.fx.write(candidate, new)
            plan['sources'][source] = dict(candidate=candidate, before_sha256=sha(old), candidate_sha256=sha(new))
            code = COFF(self.fx.objects[sha(old)]).function('_' + short)['data']
            self.fx.objects[sha(new)] = write_coff(self.root / 'objects' / (short + '_new.obj'),
                                                  [('_' + short, code, [(1, '_renamed', 6)])], [('_renamed', 0)])

        def compile_owner(source, flags):
            return self.fx.owner_objects.get(sha(source.read_bytes()), self.fx.owner_default), ['cl']

        with patch.object(match, 'compile_source', compile_owner):
            receipt = self.run_apply(plan)
        self.assertEqual(len(receipt['preserved']), 4)
        self.assertEqual((self.root / destination).read_bytes(), after)
        self.assertEqual(receipt['binding_renames']['rows']['m.p1'], {'_pipe': ['_renamed', 0]})

    def split_plan(self, code_after):
        """Every user of _pipe (0x6000, 0x40 bytes) reads the separate variable _cell at 0x6010 after the change."""
        after = b'int cell;\n'
        self.fx.write('work/cand/pipe.c', after)
        self.fx.owner_objects[sha(after)] = write_common(self.root / 'objects/cell.obj', '_cell', 4)
        review_pin = self.fx.review()
        review = json.loads((self.root / review_pin['path']).read_bytes())
        users = review.pop('owner_revisions')['src/pipe.c']['rows']
        cell = dict(symbol='_cell', offset=0x10, size=4, owner_source='src/pipe.c',
                    identity=dict(rva=0x3100, size=6, operand=1, sha256='b' * 64))
        review['bindings'] = {rid: dict(pin, storage_splits={'_pipe': [cell]}) for rid, pin in users.items()}
        self.fx.write_json(review_pin['path'], review)
        review_pin['sha256'] = sha((self.root / review_pin['path']).read_bytes())
        plan = self.fx.plan(review_pin)
        plan['sources']['src/pipe.c']['candidate_sha256'] = sha(after)
        for rid in users:
            short = rid.split('.')[1]
            old = (self.root / ('src/%s.c' % short)).read_bytes()
            new = old.replace(b'g_pipe.w[4]', b'cell')
            self.fx.write('work/cand/%s.c' % short, new)
            plan['sources']['src/%s.c' % short] = dict(candidate='work/cand/%s.c' % short, before_sha256=sha(old),
                                                       candidate_sha256=sha(new))
            self.fx.objects[sha(new)] = write_coff(self.root / 'objects' / (short + '_new.obj'),
                                                  [('_' + short, code_after, [(1, '_cell', 6)])], [('_cell', 0)])
        return plan

    def apply_split(self, plan):
        def compile_owner(source, flags):
            return self.fx.owner_objects.get(sha(source.read_bytes()), self.fx.owner_default), ['cl']
        with patch.object(match, 'compile_source', compile_owner):
            return self.run_apply(plan)

    def test_a_split_owner_is_reissued_with_reexpressed_addends(self):
        receipt = self.apply_split(self.split_plan(b'\xa1\0\0\0\0\xc3' + b'\x90' * 10))
        self.assertEqual(len(receipt['preserved']), 4)
        self.assertEqual(receipt['binding_renames']['rows']['m.p1'], {'_pipe': [('_cell', 0x10, 4)]})
        rows = {r['id']: r for r in json.loads((self.root / 'recovery.json').read_bytes())['functions']}
        for rid in ('m.p1', 'm.p2', 'm.p3'):
            proof = rows[rid]['proof']
            document = json.loads((self.root / proof['bindings_path']).read_bytes())
            self.assertEqual(set(document['functions'][rid]['symbols']), {'_cell'})
            self.assertEqual(rows[rid]['reference_rename_history'][0]['proof']['bindings_path'][:14], 'evidence/pipe_')
        self.assertEqual(rows['m.p4']['proof']['bindings_path'], 'evidence/pipe_a.json')

    def test_a_split_whose_code_reads_another_place_rolls_back(self):
        plan = self.split_plan(b'\xa1\x02\0\0\0\xc3' + b'\x90' * 10)  # inside the cell, but not the old destination
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaises(ValueError):
            self.apply_split(plan)
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), OwnerFixture.PIPE_BEFORE)
        self.assertEqual(list((self.root / 'evidence').glob('rename_*.json')), [])

    def test_a_user_missing_from_the_review_fails_before_anything_is_written(self):
        review = self.fx.review()
        document = json.loads((self.root / review['path']).read_bytes())
        del document['owner_revisions']['src/pipe.c']['rows']['m.p3']
        self.fx.write_json('evidence/pipe_review.json', document)
        review = dict(path=review['path'], sha256=sha((self.root / review['path']).read_bytes()))
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'not reviewed'):
            self.run_apply(self.fx.plan(review))
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), OwnerFixture.PIPE_BEFORE)
        self.assertEqual(list((self.root / 'evidence').glob('rename_*.json')), [])

    def test_the_gate_still_fails_closed_without_the_review(self):
        # No review: the old pin meets the new owner source, exactly the refusal the gate exists for.
        plan = self.fx.plan(None)
        del plan['binding_review']
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'independently pinned'):
            self.run_apply(plan)
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), OwnerFixture.PIPE_BEFORE)

    def test_a_comparator_that_reads_the_parent_manifest_fails_closed(self):
        real = self.fx.verify

        def parent_reader(rows, **kw):
            results, stats = real(rows, **kw)
            for result in results:
                if result['id'] == 'm.p1':
                    result['bindings_path'] = 'evidence/pipe_a.json'
            return results, stats
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'all verified findings m.p1'):
            self.run_apply(self.fx.plan(self.fx.review()), after_gate=parent_reader)
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), OwnerFixture.PIPE_BEFORE)


class FileDataFixture(OwnerFixture):
    """The three users of src/pipe.c bind the file-data owner _pipe, which the re-pin renames to _renamed."""

    PIPE_BEFORE = b'long pipe[2] = {1, 2};\n'
    PIPE_AFTER = b'long renamed[2] = {1, 2};\n'
    PAYLOAD = struct.pack('<2i', 1, 2)
    NATIVE = {('m.p1', 1): 0x6004, ('m.p2', 1): 0x6004, ('m.p3', 1): 0x6004, ('m.p4', 1): 0x1000}
    USERS = ('m.p1', 'm.p2', 'm.p3')

    def __init__(self, root):
        super().__init__(root)
        self.owner_objects[sha(self.PIPE_BEFORE)] = self.owner_object('before', '_pipe')
        self.owner_objects[sha(self.PIPE_AFTER)] = self.owner_object('after', '_renamed')
        self.sources = {'src/pipe.c': (self.PIPE_BEFORE, self.PIPE_AFTER)}
        for row_id in self.USERS:
            name = row_id.split('.')[1]
            old = self.source(name)
            new = old.replace(b'g_pipe', b'renamed')
            self.write('work/cand/%s.c' % name, new)
            self.sources['src/%s.c' % name] = old, new
            for source, symbol in ((old, '_pipe'), (new, '_renamed')):
                self.objects[sha(source)] = write_coff(root / 'objects' / (sha(source)[:8] + '.obj'),
                                                       [('_' + name, b'\xa1\x04\0\0\0\xc3' + b'\x90' * 10,
                                                         [(1, symbol, 6)])], [(symbol, 0)])

    def owner_object(self, name, symbol, payload=PAYLOAD, **options):
        path = self.root / ('objects/owner_%s.obj' % name)
        options.setdefault('symbols', [(symbol, 0, 2, 0, 2)])
        owner_file(path, payload, **options)
        return path

    @classmethod
    def owner(cls):
        return dict(kind='data', data_profile='file-data-owner-v1', rva=0x6000, size=8, sha256=sha(cls.PAYLOAD),
                    owner=dict(source='src/pipe.c', flags=['/O2'], symbol='_pipe'),
                    file_data=dict(extent_claim='minimum', anchor=dict(rva=0x3100, size=6, operand=1, sha256='a' * 64)),
                    evidence=['synthetic'], references=[dict(offset=1, type=6, addend=4)])

    def verify(self, rows, **options):
        results, statistics = super().verify(rows, **options)
        by_id = {row['id']: row for row in rows}
        for result in results:
            symbols = match.reference_inputs(result['bindings_path'], by_id[result['id']])[0]['symbols']
            checks = [dict(profile=r['data_profile'], symbol=n, rva=r['rva'], bytes=r['size'])
                      for n, r in symbols.items() if 'data_profile' in r]
            if checks:
                result['data_checks'] = checks
        return results, statistics

    def reseal(self):
        """Write both manifests again; the ledger proofs follow."""
        for path, document in (('evidence/pipe_a.json', self.doc_a), ('evidence/pipe_b.json', self.doc_b)):
            self.write_json(path, document)
            for row in self.state['functions']:
                if row['proof']['bindings_path'] == path:
                    row['proof'].update(binding_rename.proof_fields(document, row['id']))

    def record(self, row_id):
        document = self.doc_b if row_id == 'm.p3' else self.doc_a
        return document['functions'][row_id]['symbols']['_pipe']

    def rename_review(self, mutate=None):
        self.write('src/pipe.c', self.sources['src/pipe.c'][0])
        review = json.loads((self.root / self.review()['path']).read_bytes())
        review['reason'] = 'The table is the cell the other module calls renamed.'
        review['bindings'] = {row_id: dict(pin, renames={'_pipe': '_renamed'})
                              for row_id, pin in review['owner_revisions']['src/pipe.c']['rows'].items()}
        if mutate:
            mutate(review)
        self.write_json('evidence/pipe_review.json', review)
        return dict(path='evidence/pipe_review.json', sha256=sha((self.root / 'evidence/pipe_review.json').read_bytes()))

    def rename_plan(self, mutate=None):
        plan = self.plan(self.rename_review(mutate))
        plan['sources'] = {source: dict(candidate='work/cand/' + source.split('/')[1], before_sha256=sha(before),
                                        candidate_sha256=sha(after))
                           for source, (before, after) in self.sources.items()}
        return plan


class FileDataRenameTests(unittest.TestCase):
    """A file-data owner takes a new name: owner.symbol and every record that names it, and nothing else."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.fx = FileDataFixture(self.root)
        self.scope = patch.object(binding_rename, 'ROOT', self.root)
        self.scope.start()

    def tearDown(self):
        self.scope.stop()
        self.tmp.cleanup()

    def derive(self, mutate=None, *, build=True, without=None):
        item = self.fx.rename_review(mutate)
        review = json.loads((self.root / item['path']).read_bytes())
        hashes = {name: (sha(before), sha(after)) for name, (before, after) in self.fx.sources.items()
                  if name != without}

        def owner_build(side, source, flags, *, debug=False):
            self.assertEqual(source, 'src/pipe.c')
            digest = hashes[source][side]
            return self.fx.owner_objects[digest], {source: digest}
        return binding_rename.derive(self.fx.state, review, binding_rename.parent_documents(review), item['path'],
                                     item['sha256'], set(hashes), hashes, owner_build=owner_build if build else None)

    def refuses(self, pattern, mutate=None, **options):
        with self.assertRaisesRegex(ValueError, pattern):
            self.derive(mutate, **options)

    def test_the_key_and_the_owner_name_move_together_and_nothing_else(self):
        plan = self.derive()
        for row_id in self.fx.USERS:
            self.assertEqual(plan.rows[row_id], {'_pipe': ('_renamed', 0)})
            document = plan.manifests[plan.parents[row_id][0]][1]
            expected = copy.deepcopy(self.fx.record(row_id))
            expected['owner']['symbol'] = '_renamed'
            self.assertEqual(document['functions'][row_id]['symbols'], {'_renamed': expected})
            self.assertEqual(document['evidence_files']['src/pipe.c'], sha(FileDataFixture.PIPE_AFTER))
            new, before, after, old_pins, new_pins = plan.storage_renames[row_id]['_pipe']
            self.assertEqual((new, before), ('_renamed', after))
            self.assertEqual((old_pins, new_pins), ({'src/pipe.c': sha(FileDataFixture.PIPE_BEFORE)},
                                                    {'src/pipe.c': sha(FileDataFixture.PIPE_AFTER)}))
        self.assertEqual(plan.manifests['evidence/pipe_a.json'][1]['functions']['m.p4'],
                         self.fx.doc_a['functions']['m.p4'])

    def test_the_owner_objects_are_always_compiled(self):
        self.refuses('require fresh before and after owner builds', build=False)

    def test_a_review_can_name_nothing_but_the_new_name(self):
        for value in (dict(symbol='_renamed', rva=0x6008), ['_renamed'], '_pipe', '$L12', 'two words'):
            with self.subTest(value):
                self.refuses('Invalid reviewed rename|Compiler label names', lambda r: r['bindings']['m.p1'].update(
                    renames={'_pipe': value}))

    def test_users_that_disagree_about_the_cell_are_refused(self):
        other = dict(rva=0x6008, size=4, sha256='b' * 64)
        for field, value in other.items():
            with self.subTest(field):
                record = self.fx.record('m.p3')
                saved, record[field] = record[field], value
                self.fx.reseal()
                self.refuses('another name, address, extent, payload or owner in m.p3')
                record[field] = saved
        self.fx.record('m.p3')['owner']['flags'] = ['/O2', '/Gy']
        self.fx.reseal()
        self.refuses('another name, address, extent, payload or owner in m.p3')

    def test_a_second_owner_of_the_name_is_refused(self):
        self.fx.write('src/second.c', FileDataFixture.PIPE_BEFORE)
        self.fx.sources['src/second.c'] = FileDataFixture.PIPE_BEFORE, FileDataFixture.PIPE_AFTER
        self.fx.record('m.p3')['owner']['source'] = 'src/second.c'
        self.fx.doc_b['evidence_files']['src/second.c'] = sha(FileDataFixture.PIPE_BEFORE)
        self.fx.reseal()
        self.refuses('another name, address, extent, payload or owner in m.p3',
                     lambda r: r['owner_revisions']['src/pipe.c']['rows'].pop('m.p3'))

    def test_the_new_owner_object_must_be_the_old_one_under_the_new_name(self):
        after = sha(FileDataFixture.PIPE_AFTER)
        one, two, three = (struct.pack('<i', n) for n in (1, 2, 3))
        tampers = {
            'another payload': dict(symbol='_renamed', payload=one + three),
            'a longer extent': dict(symbol='_renamed', payload=one + two + three),
            'a shorter extent': dict(symbol='_renamed', payload=one),
            'read-only section': dict(symbol='_renamed', flags=0x40400040),
            'the old name stays': dict(symbol='_pipe'),
            'a third name': dict(symbol='_other'),
            'both names': dict(symbol='', symbols=[('_renamed', 0, 2, 0, 2), ('_pipe', 0, 2, 0, 2)]),
            'a second object before it': dict(symbol='', payload=three + one + two,
                                              symbols=[('_front', 0, 2, 0, 2), ('_renamed', 4, 2, 0, 2)]),
            'a static object': dict(symbol='', symbols=[('_renamed', 0, 2, 0, 3)]),
        }
        for label, options in tampers.items():
            with self.subTest(label):
                self.fx.owner_objects[after] = self.fx.owner_object('tampered', **options)
                self.refuses('changes more than the name in its owner object')

    def test_the_payload_must_be_the_pinned_original_payload(self):
        payload = struct.pack('<2i', 1, 3)     # both sides agree with each other, but not with the original
        self.fx.owner_objects[sha(FileDataFixture.PIPE_BEFORE)] = self.fx.owner_object('b2', '_pipe', payload)
        self.fx.owner_objects[sha(FileDataFixture.PIPE_AFTER)] = self.fx.owner_object('a2', '_renamed', payload)
        self.refuses('differs from the pinned payload hash')

    def test_an_owner_that_defines_another_extent_than_its_record_is_refused(self):
        payload = FileDataFixture.PAYLOAD + b'\0' * 4
        self.fx.owner_objects[sha(FileDataFixture.PIPE_BEFORE)] = self.fx.owner_object('b2', '_pipe', payload)
        self.fx.owner_objects[sha(FileDataFixture.PIPE_AFTER)] = self.fx.owner_object('a2', '_renamed', payload)
        self.refuses('Storage rename owner _pipe')

    def test_a_partial_review_is_refused(self):
        self.refuses('also uses the renamed file data and is not reviewed: m.p3',
                     lambda r: r['bindings'].pop('m.p3'))
        self.refuses('One old name maps to two new names in one module: _pipe',
                     lambda r: r['bindings']['m.p3'].update(renames={'_pipe': '_third'}))

    def test_a_user_that_names_the_cell_in_another_record_is_not_skipped(self):
        self.fx.doc_a['functions']['m.p4']['symbols']['_helper']['identity'] = dict(host='_pipe')
        self.fx.reseal()
        self.refuses('also uses the renamed file data and is not reviewed: m.p4')
        del self.fx.doc_a['functions']['m.p4']['symbols']['_helper']['identity']
        self.fx.doc_a['functions']['m.p1']['tables'] = [dict(symbol='_pipe')]
        self.fx.reseal()
        self.refuses('also referenced by name elsewhere in its binding')

    def test_the_new_name_belongs_to_one_cell_and_the_cell_has_one_name(self):
        symbols = self.fx.doc_a['functions']['m.p4']['symbols']
        plain = dict(kind='data', rva=0x6000, size=8, evidence=['x'], references=[])
        cases = (('_renamed', dict(plain, rva=0x7000), 'already bound at another address: _renamed in m.p4'),
                 ('_renamed', plain, 'another extent, payload or owner: _renamed in m.p4'),
                 ('_elsewhere', plain, 'keeps another name: _elsewhere in m.p4'))
        for name, record, message in cases:
            with self.subTest(message):
                symbols[name] = record
                self.fx.reseal()
                self.refuses(message)
                del symbols[name]
        self.fx.reseal()
        next(r for r in self.fx.state['functions'] if r['id'] == 'm.p4')['symbol'] = '_renamed'
        self.refuses('takes the name of a function: m.p4')

    def test_the_owner_unit_must_be_a_changed_source(self):
        self.refuses('must change the owner unit', lambda r: r.pop('owner_revisions'), without='src/pipe.c')


class FileDataRenameApplyTests(OwnerApplyCase):
    """repin.apply() of the same rename: the fresh gate sees the new name and otherwise the old findings."""

    FIXTURE = FileDataFixture

    def apply(self, mutate=None):
        def compile_owner(source, flags):
            return self.fx.owner_objects[sha(source.read_bytes())], ['cl']
        with patch.object(match, 'compile_source', compile_owner):
            return self.run_apply(self.fx.rename_plan(mutate))

    def test_a_renamed_file_data_owner_passes_the_full_gate(self):
        receipt = self.apply()
        self.assertEqual(len(receipt['preserved']), 4)
        for row_id in FileDataFixture.USERS:
            self.assertEqual(receipt['binding_renames']['rows'][row_id], {'_pipe': ['_renamed', 0]})
            fresh = next(r for r in receipt['results'] if r['id'] == row_id)
            self.assertEqual([c['symbol'] for c in fresh['data_checks']], ['_renamed'])
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), FileDataFixture.PIPE_AFTER)

    def test_a_partial_review_changes_nothing(self):
        state = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'not reviewed: m.p3'):
            self.apply(lambda r: r['bindings'].pop('m.p3'))
        self.assertEqual((self.root / 'recovery.json').read_bytes(), state)
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), FileDataFixture.PIPE_BEFORE)


class HeaderFixture(OwnerFixture):
    """OwnerFixture whose owner src/pipe.c reaches the header src/pipe.h through src/mid.h.

    The header is the revised source: three accepted rows use the owner (and so the header); m.p4 does not.
    """

    PIPE_BEFORE = b'#include "mid.h"\nENG1Pipe g_pipe;\n'
    PIPE_AFTER = PIPE_BEFORE
    MID = b'#include "pipe.h"\n'
    HEADER_BEFORE = b'typedef struct { unsigned long w[8]; } ENG1Pipe;\n'
    HEADER_AFTER = b'typedef union { unsigned long w[8]; struct { unsigned long a, b, c, d, e, f, g, h; } named; } ENG1Pipe;\n'
    OTHER = b'int other_cell;\n'
    OTHER_AFTER = b'#include "pipe.h"\nint other_cell;\n'

    def __init__(self, root):
        super().__init__(root)
        self.write('src/mid.h', self.MID)
        self.write('src/pipe.h', self.HEADER_BEFORE)
        self.write('work/cand/pipe.h', self.HEADER_AFTER)
        self.write('src/unrelated.h', b'int unrelated;\n')
        self.write('src/other_owner.c', self.OTHER)
        for document in (self.doc_a, self.doc_b):
            document['evidence_files'].update({'src/mid.h': sha(self.MID), 'src/pipe.h': sha(self.HEADER_BEFORE)})
        self.write_json('evidence/pipe_a.json', self.doc_a)
        self.write_json('evidence/pipe_b.json', self.doc_b)
        self.rebuild_state()

    def rebuild_state(self):
        docs = {'evidence/pipe_a.json': self.doc_a, 'evidence/pipe_b.json': self.doc_b}
        for row in self.state['functions']:
            document = docs[row['proof']['bindings_path']]
            row['proof'].update(binding_rename.proof_fields(document, row['id']))

    def verify(self, rows, **kw):
        """The OwnerFixture comparator, plus the whole owner include closure must be pinned by the manifest."""
        for row in rows:
            binding, evidence, _ = match.reference_inputs(row['proof']['bindings_path'], row)
            for name, record in binding['symbols'].items():
                if 'owner' in record:
                    closure = match.compile_inputs(self.root / record['owner']['source'], record['owner']['flags'],
                                                   match.DEFAULT_TOOLCHAIN)
                    for path, digest in closure.items():
                        if evidence['files'].get(path.relative_to(self.root).as_posix()) != digest:
                            raise ValueError('Loader-zero owner source/include context must be independently pinned: ' + name)
        return super().verify(rows, **kw)

    def review(self, **changes):
        sha_a = sha((self.root / 'evidence/pipe_a.json').read_bytes())
        sha_b = sha((self.root / 'evidence/pipe_b.json').read_bytes())
        spec = lambda path, digest: dict(bindings_path=path, bindings_sha256=digest)
        review = dict(schema=1, profile=binding_rename.PROFILE, reason='The pipeline storage gains named members.',
                      owner_revisions={'src/pipe.h': dict(
                          before=sha(self.HEADER_BEFORE), after=sha(self.HEADER_AFTER),
                          rows={'m.p1': spec('evidence/pipe_a.json', sha_a), 'm.p2': spec('evidence/pipe_a.json', sha_a),
                                'm.p3': spec('evidence/pipe_b.json', sha_b)})})
        review.update(changes)
        self.write_json('evidence/pipe_review.json', review)
        return dict(path='evidence/pipe_review.json', sha256=sha((self.root / 'evidence/pipe_review.json').read_bytes()))

    def plan(self, review):
        state = (self.root / 'recovery.json').read_bytes()
        return dict(state_sha256=sha(state), promotions=[], binding_review=review, sources={
            'src/pipe.h': dict(candidate='work/cand/pipe.h', before_sha256=sha(self.HEADER_BEFORE),
                               candidate_sha256=sha(self.HEADER_AFTER))})


class HeaderRevisionDeriveTests(unittest.TestCase):
    KEY = 'src/pipe.h'
    HASHES = {KEY: (sha(HeaderFixture.HEADER_BEFORE), sha(HeaderFixture.HEADER_AFTER))}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.fx = HeaderFixture(self.root)
        self.scope = patch.object(binding_rename, 'ROOT', self.root)
        self.scope.start()

    def tearDown(self):
        self.scope.stop()
        self.tmp.cleanup()

    def derive(self, mutate=None, changed=(KEY,), hashes='default'):
        item = self.fx.review()
        review = json.loads((self.root / item['path']).read_bytes())
        if mutate:
            mutate(review)
        return binding_rename.derive(self.fx.state, review, binding_rename.parent_documents(review), item['path'],
                                     'c' * 64, set(changed), self.HASHES if hashes == 'default' else hashes)

    def refuses(self, pattern, mutate=None, **kw):
        with self.assertRaisesRegex(ValueError, pattern):
            self.derive(mutate, **kw)

    def reseal(self, document_name, document):
        self.fx.write_json(document_name, document)
        self.fx.rebuild_state()
        return sha((self.root / document_name).read_bytes())

    def use_digest(self, name, digest, extra=None):
        """A mutate hook re-pointing every listed row of one manifest at its resealed hash."""
        def mutate(review):
            rows = review['owner_revisions'][self.KEY]['rows']
            for spec in rows.values():
                if spec['bindings_path'] == name:
                    spec['bindings_sha256'] = digest
            for row_id in extra or ():
                rows[row_id] = dict(bindings_path=name, bindings_sha256=digest)
        return mutate

    def test_a_header_pin_moves_and_nothing_else(self):
        plan = self.derive()
        before, after = self.HASHES[self.KEY]
        self.assertEqual(plan.owner_revisions(), {self.KEY: dict(before=before, after=after, rows=['m.p1', 'm.p2', 'm.p3'])})
        for path, parent in (('evidence/pipe_a.json', self.fx.doc_a), ('evidence/pipe_b.json', self.fx.doc_b)):
            document = plan.manifests[path][1]
            self.assertEqual(document['evidence_files'][self.KEY], after)
            self.assertEqual(document['evidence_files']['src/pipe.c'], parent['evidence_files']['src/pipe.c'])
            self.assertEqual(document['evidence_files']['src/mid.h'], parent['evidence_files']['src/mid.h'])
            self.assertEqual(document['functions'], parent['functions'])
            restored = copy.deepcopy(document)
            restored['evidence_files'][self.KEY] = before
            for name in (path, 'evidence/pipe_review.json'):
                del restored['evidence_files'][name]
            del restored['binding_rename_review']
            self.assertEqual(restored, parent)

    def test_the_undo_check_is_exact_for_a_header_pin(self):
        plan = self.derive()
        path = 'evidence/pipe_a.json'
        documents = binding_rename.parent_documents(dict(bindings={'x': dict(bindings_path=path)}))
        pins = plan.owner_pins[path]
        check = lambda: binding_rename._check_owner_undo(plan, documents, path, pins, 'evidence/pipe_review.json')
        check()
        document = plan.manifests[path][1]
        tampers = {
            'the pin is not revised': lambda: document['evidence_files'].update({self.KEY: pins[self.KEY][0]}),
            'the owner source pin moves too': lambda: document['evidence_files'].update({'src/pipe.c': '0' * 64}),
            'an intermediate header pin moves': lambda: document['evidence_files'].update({'src/mid.h': '0' * 64}),
            'a record': lambda: document['functions']['m.p1']['symbols']['_pipe'].update(size=0x80),
        }
        for label, tamper in tampers.items():
            with self.subTest(label):
                saved = copy.deepcopy(document)
                tamper()
                with self.assertRaises(ValueError):
                    check()
                document.clear()
                document.update(saved)
        check()

    def test_a_parent_that_is_itself_a_descendant_keeps_its_review_pinned(self):
        document = self.fx.doc_a
        self.fx.write('evidence/old_review.json', b'{}\n')
        document['binding_rename_review'] = 'evidence/old_review.json'
        document['evidence_files']['evidence/old_review.json'] = sha(b'{}\n')
        digest = self.reseal('evidence/pipe_a.json', document)
        plan = self.derive(self.use_digest('evidence/pipe_a.json', digest))
        child = plan.manifests['evidence/pipe_a.json'][1]
        self.assertEqual(child['binding_rename_review'], 'evidence/pipe_review.json')  # the latest review
        self.assertEqual(child['evidence_files']['evidence/old_review.json'], sha(b'{}\n'))  # the earlier one stays pinned
        del document['evidence_files']['evidence/old_review.json']  # a parent that does not pin its own review
        digest = self.reseal('evidence/pipe_a.json', document)
        self.refuses('does not pin its own rename review', self.use_digest('evidence/pipe_a.json', digest))

    def test_refusals_of_the_header_itself(self):
        self.fx.write('src/pipe.txt', b'x\n')
        revision = lambda r: r['owner_revisions'][self.KEY]
        move = lambda r, name: r['owner_revisions'].update({name: r['owner_revisions'].pop(self.KEY)})
        changed = (self.KEY, 'src/pipe.txt', 'src/../src/pipe.h', 'src/gone.h', 'toolchains/manifest.json')
        cases = [
            ('a file that is not C, C++ or a header', 'canonical src', lambda r: move(r, 'src/pipe.txt')),
            ('a header outside src', 'canonical src', lambda r: move(r, 'toolchains/manifest.json')),
            ('an uncanonical spelling', 'canonical src', lambda r: move(r, 'src/../src/pipe.h')),
            ('a missing header', 'canonical src', lambda r: move(r, 'src/gone.h')),
            ('before is not the pinned hash', 'disagrees', lambda r: revision(r).update(before=sha(b'other'))),
            ('after differs from the plan', 'disagrees', lambda r: revision(r).update(after=sha(b'other'))),
            ('no rows', 'Invalid owner revision', lambda r: revision(r).update(rows={})),
        ]
        for label, pattern, mutate in cases:
            with self.subTest(label):
                self.refuses(pattern, mutate, changed=changed)
        with self.subTest('not in the changed set'):
            self.refuses('changed source', changed=())
        with self.subTest('the plan declares other hashes'):
            self.refuses('disagrees', hashes={self.KEY: (sha(b'a'), sha(b'b'))})
        with self.subTest('the plan declares no hashes'):
            self.refuses('disagrees', hashes=None)
        with self.subTest('the file on disk is not the before hash'):
            self.fx.write(self.KEY, b'typedef int edited;\n')
            self.refuses('on disk')
            self.fx.write(self.KEY, HeaderFixture.HEADER_BEFORE)
        self.derive()

    def test_the_header_must_be_in_the_closure_of_every_listed_rows_owner(self):
        unrelated = (sha(b'int unrelated;\n'), sha(b'int unrelated2;\n'))

        def mutate(review):
            review['owner_revisions']['src/unrelated.h'] = review['owner_revisions'].pop(self.KEY)
            review['owner_revisions']['src/unrelated.h'].update(before=unrelated[0], after=unrelated[1])
        with self.subTest('a header the owners never include'):
            for name, document in (('evidence/pipe_a.json', self.fx.doc_a), ('evidence/pipe_b.json', self.fx.doc_b)):
                document['evidence_files']['src/unrelated.h'] = unrelated[0]  # even when the manifests pin it
                self.reseal(name, document)
            self.refuses('does not use', mutate, changed=('src/unrelated.h',), hashes={'src/unrelated.h': unrelated})
            for name, document in (('evidence/pipe_a.json', self.fx.doc_a), ('evidence/pipe_b.json', self.fx.doc_b)):
                del document['evidence_files']['src/unrelated.h']
                self.reseal(name, document)
        with self.subTest('a row without an owner record is not a user'):
            digest = sha((self.root / 'evidence/pipe_a.json').read_bytes())
            self.refuses('does not use', self.use_digest('evidence/pipe_a.json', digest, extra=['m.p4']))
        with self.subTest('the closure is literal: an inactive include is still in it'):
            self.fx.write('src/mid.h', b'#if 0\n#include "pipe.h"\n#endif\n')
            self.derive()
        with self.subTest('the closure is followed through nested includes only'):
            self.fx.write('src/mid.h', b'int mid;\n')
            self.refuses('does not use')
        self.fx.write('src/mid.h', HeaderFixture.MID)

    def test_a_row_using_the_header_through_any_owner_must_be_listed(self):
        document = self.fx.doc_a
        helper = document['functions']['m.p4']['symbols'].pop('_helper')
        # m.p4 has an owner record in an owner unit that does not reach the header: it stays unreviewed.
        record = self.fx.owner()
        record['owner']['source'] = 'src/other_owner.c'
        document['functions']['m.p4']['symbols']['_pipe'] = record
        digest = self.reseal('evidence/pipe_a.json', document)
        self.derive(self.use_digest('evidence/pipe_a.json', digest))
        # The same owner unit reaching the header makes the row a user: refused until it is reviewed.
        self.fx.write('src/other_owner.c', HeaderFixture.OTHER_AFTER)
        self.refuses('not reviewed', self.use_digest('evidence/pipe_a.json', digest))
        plan = self.derive(self.use_digest('evidence/pipe_a.json', digest, extra=['m.p4']))
        self.assertEqual(plan.owner_revisions()[self.KEY]['rows'], ['m.p1', 'm.p2', 'm.p3', 'm.p4'])
        # A record that is neither a bss nor a file-data owner cannot be reviewed away.
        document['functions']['m.p4']['symbols']['_pipe']['kind'] = 'data'
        digest = self.reseal('evidence/pipe_a.json', document)
        self.refuses('only as a loader-zero or file-data owner', self.use_digest('evidence/pipe_a.json', digest, extra=['m.p4']))
        self.assertTrue(helper)

    def test_an_owner_unit_that_cannot_be_placed_fails_closed(self):
        document = self.fx.doc_a
        record = self.fx.owner()
        document['functions']['m.p4']['symbols']['_pipe'] = record
        with self.subTest('flags are not a list'):
            record['owner']['flags'] = '/O2'
            digest = self.reseal('evidence/pipe_a.json', document)
            self.refuses('Invalid owner compile profile', self.use_digest('evidence/pipe_a.json', digest))
        with self.subTest('the owner source has an unresolved include'):
            record['owner'].update(flags=['/O2'], source='src/other_owner.c')
            self.fx.write('src/other_owner.c', b'#include "missing.h"\n')
            digest = self.reseal('evidence/pipe_a.json', document)
            self.refuses('cannot be computed', self.use_digest('evidence/pipe_a.json', digest))
        with self.subTest('the owner flags are unsupported by the verifier'):
            record['owner'].update(flags=['/FIforce.h'])
            self.fx.write('src/other_owner.c', HeaderFixture.OTHER)
            digest = self.reseal('evidence/pipe_a.json', document)
            self.refuses('cannot be computed', self.use_digest('evidence/pipe_a.json', digest))

    def test_the_manifest_must_pin_the_header_before_hash(self):
        self.fx.doc_b['evidence_files'][self.KEY] = sha(b'an older header')
        digest = self.reseal('evidence/pipe_b.json', self.fx.doc_b)
        self.refuses('before-hash', self.use_digest('evidence/pipe_b.json', digest))

    def test_a_header_revision_combines_with_an_owner_unit_revision(self):
        base = self.fx.review
        pipe_after = sha(b'#include "mid.h"\nENG1Pipe g_pipe2;\n')

        def review(**kw):
            item = base(**kw)
            document = json.loads((self.root / item['path']).read_bytes())
            document['owner_revisions']['src/pipe.c'] = dict(
                before=sha(HeaderFixture.PIPE_BEFORE), after=pipe_after,
                rows=dict(document['owner_revisions'][self.KEY]['rows']))
            self.fx.write_json('evidence/pipe_review.json', document)
            return item
        self.fx.review = review
        hashes = dict(self.HASHES, **{'src/pipe.c': (sha(HeaderFixture.PIPE_BEFORE), pipe_after)})
        plan = self.derive(changed=(self.KEY, 'src/pipe.c'), hashes=hashes)
        document = plan.manifests['evidence/pipe_a.json'][1]
        self.assertEqual(document['evidence_files'][self.KEY], self.HASHES[self.KEY][1])
        self.assertEqual(document['evidence_files']['src/pipe.c'], pipe_after)
        self.assertEqual(sorted(plan.owner_revisions()), ['src/pipe.c', self.KEY])


class HeaderRevisionApplyTests(unittest.TestCase):
    """repin.apply() with a reviewed header revision: the fresh gate re-verifies every accepted row."""

    def setUp(self):
        base = Path(__file__).resolve().parents[1] / 'work'
        base.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=base)
        self.root = Path(self.tmp.name).resolve()
        self.fx = HeaderFixture(self.root)
        (self.root / 'recovery.json').write_text(json.dumps(self.fx.state, indent=2) + '\n')
        import promote
        self.patches = [patch.object(repin, 'ROOT', self.root), patch.object(binding_rename, 'ROOT', self.root),
                        patch.object(match, 'ROOT', self.root), patch.object(promote, 'lock', no_lock),
                        patch.object(promote, 'JOURNAL', self.root / 'work/promotion-journal.json'),
                        patch.object(promote, 'assert_verified_inputs', lambda *a, **k: None),
                        patch.object(repin, 'frozen_before', lambda *a, **k: None),
                        patch.object(match, 'verify_rows', self.fx.verify)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    run_apply = OwnerRevisionApplyTests.run_apply

    def test_header_revision_reissues_the_owner_users_and_snapshots_the_rest(self):
        # m.p4 is a caller whose context contains the header; it is not an owner user.
        state = json.loads((self.root / 'recovery.json').read_bytes())
        p4 = next(r for r in state['functions'] if r['id'] == 'm.p4')
        p4['proof']['context_sha256'] = {'src/p4.c': sha((self.root / 'src/p4.c').read_bytes()),
                                         'src/pipe.h': sha(HeaderFixture.HEADER_BEFORE)}
        (self.root / 'recovery.json').write_text(json.dumps(state, indent=2) + '\n')
        self.fx.state = state
        receipt = self.run_apply(self.fx.plan(self.fx.review()))
        rows = {r['id']: r for r in json.loads((self.root / 'recovery.json').read_bytes())['functions']}
        self.assertEqual((self.root / 'src/pipe.h').read_bytes(), HeaderFixture.HEADER_AFTER)
        for row_id in ('m.p1', 'm.p2', 'm.p3'):
            proof = rows[row_id]['proof']
            manifest = json.loads((self.root / proof['bindings_path']).read_bytes())
            self.assertTrue(proof['bindings_path'].startswith('evidence/rename_'))
            self.assertEqual(manifest['evidence_files']['src/pipe.h'], sha(HeaderFixture.HEADER_AFTER))
            self.assertEqual(manifest['evidence_files']['src/pipe.c'], sha(HeaderFixture.PIPE_BEFORE))
            self.assertNotIn('src/pipe.h', proof.get('reference_snapshots', {}))
        proof = rows['m.p4']['proof']
        self.assertEqual(proof['bindings_path'], 'evidence/pipe_a.json')  # not an owner user: parent manifest, snapshot
        self.assertEqual(proof['reference_snapshots']['src/pipe.h'],
                         'evidence/repin_snapshots/%s.txt' % sha(HeaderFixture.HEADER_BEFORE))
        self.assertEqual(proof['context_sha256']['src/pipe.h'], sha(HeaderFixture.HEADER_AFTER))  # caller context follows
        self.assertEqual(receipt['binding_renames']['owner_revisions']['src/pipe.h']['rows'], ['m.p1', 'm.p2', 'm.p3'])
        self.assertEqual(len(receipt['preserved']), 4)

    def test_a_user_missing_from_the_review_fails_before_anything_is_written(self):
        review = self.fx.review()
        document = json.loads((self.root / review['path']).read_bytes())
        del document['owner_revisions']['src/pipe.h']['rows']['m.p3']
        self.fx.write_json('evidence/pipe_review.json', document)
        review = dict(path=review['path'], sha256=sha((self.root / review['path']).read_bytes()))
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'not reviewed'):
            self.run_apply(self.fx.plan(review))
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)
        self.assertEqual((self.root / 'src/pipe.h').read_bytes(), HeaderFixture.HEADER_BEFORE)
        self.assertEqual(list((self.root / 'evidence').glob('rename_*.json')), [])

    def test_the_gate_still_fails_closed_without_the_review(self):
        plan = self.fx.plan(None)
        del plan['binding_review']
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'independently pinned'):
            self.run_apply(plan)
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)
        self.assertEqual((self.root / 'src/pipe.h').read_bytes(), HeaderFixture.HEADER_BEFORE)


class ContextFixture(OwnerFixture):
    """OwnerFixture whose owner unit src/pipe.c gains a reviewed include (the own6 data-owner shape).

    The candidate adds #include "view.h", which includes view_record.h: both headers are new to the owner's
    literal include closure, and the owner still compiles to the same exact COMMON. m.p1..m.p3 use the owner;
    m.p4 shares a manifest pinning the owner unit but does not use it.
    """

    PIPE_BEFORE = b'#include "mid.h"\nENG1Pipe g_pipe;\n'
    PIPE_AFTER = b'#include "view.h"\n#include "mid.h"\nENG1Pipe g_pipe;\n'
    MID = b'typedef struct { unsigned long w[16]; } ENG1Pipe;\n'
    VIEW = b'#include "view_record.h"\ntypedef struct PipeView PipeView;\n'
    VIEW_RECORD = b'struct PipeRecord { unsigned long w; };\n'

    def __init__(self, root):
        super().__init__(root)
        self.write('src/mid.h', self.MID)
        self.write('src/view.h', self.VIEW)
        self.write('src/view_record.h', self.VIEW_RECORD)
        for document in (self.doc_a, self.doc_b):
            document['evidence_files']['src/mid.h'] = sha(self.MID)
        self.write_json('evidence/pipe_a.json', self.doc_a)
        self.write_json('evidence/pipe_b.json', self.doc_b)
        HeaderFixture.rebuild_state(self)

    def additions(self, names=('src/view.h', 'src/view_record.h')):
        return {name: sha((self.root / name).read_bytes()) for name in names}

    def verify(self, rows, **kw):
        """match.verify_rows' loader-zero rule: the whole owner include closure must be pinned at its live bytes."""
        for row in rows:
            binding, evidence, _ = match.reference_inputs(row['proof']['bindings_path'], row)
            for name, record in binding['symbols'].items():
                if 'owner' in record:
                    closure = match.compile_inputs(self.root / record['owner']['source'], record['owner']['flags'],
                                                   match.DEFAULT_TOOLCHAIN)
                    for path, digest in closure.items():
                        if evidence['files'].get(path.relative_to(self.root).as_posix()) != digest:
                            raise ValueError('Loader-zero owner source/include context must be independently pinned: ' + name)
        return super().verify(rows, **kw)

    def review(self, additions='default', after=None, **changes):
        item = super().review(**changes)
        review = json.loads((self.root / item['path']).read_bytes())
        revision = review['owner_revisions']['src/pipe.c']
        revision['after'] = sha(after or self.PIPE_AFTER)
        if additions is not None:
            revision['context_additions'] = self.additions() if additions == 'default' else additions
        self.write_json(item['path'], review)
        return dict(path=item['path'], sha256=sha((self.root / item['path']).read_bytes()))

    def plan(self, review, additions='default', after=None):
        plan = super().plan(review)
        after = after or self.PIPE_AFTER
        self.write('work/cand/pipe.c', after)
        plan['sources']['src/pipe.c']['candidate_sha256'] = sha(after)
        declared = self.additions() if additions == 'default' else additions
        if declared:
            plan['sources']['src/pipe.c']['context_additions'] = {
                str((self.root / name).resolve()): digest for name, digest in declared.items()}
        return plan


class ContextAdditionDeriveTests(unittest.TestCase):
    """Owner revisions with reviewed include-context additions: derivation and the exact undo."""

    HASHES = {'src/pipe.c': (sha(ContextFixture.PIPE_BEFORE), sha(ContextFixture.PIPE_AFTER))}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.fx = ContextFixture(self.root)
        self.scope = patch.object(binding_rename, 'ROOT', self.root)
        self.scope.start()

    def tearDown(self):
        self.scope.stop()
        self.tmp.cleanup()

    def derive(self, mutate=None, declared='default'):
        item = self.fx.review()
        review = json.loads((self.root / item['path']).read_bytes())
        if mutate:
            mutate(review)
        declared = {'src/pipe.c': self.fx.additions()} if declared == 'default' else declared
        return binding_rename.derive(self.fx.state, review, binding_rename.parent_documents(review), item['path'],
                                     'c' * 64, {'src/pipe.c'}, self.HASHES, declared)

    def refuses(self, pattern, mutate=None, **kw):
        with self.assertRaisesRegex(ValueError, pattern):
            self.derive(mutate, **kw)

    def test_additions_are_pinned_in_the_descendants_and_undo_exactly(self):
        plan = self.derive()
        additions = self.fx.additions()
        before, after = self.HASHES['src/pipe.c']
        self.assertEqual(plan.owner_revisions(), {'src/pipe.c': dict(
            before=before, after=after, rows=['m.p1', 'm.p2', 'm.p3'], context_additions=additions)})
        for path, parent in (('evidence/pipe_a.json', self.fx.doc_a), ('evidence/pipe_b.json', self.fx.doc_b)):
            document = plan.manifests[path][1]
            self.assertEqual(plan.context_pins[path], additions)
            for name, digest in additions.items():
                self.assertEqual(document['evidence_files'][name], digest)
            restored = copy.deepcopy(document)
            restored['evidence_files']['src/pipe.c'] = before
            for name in (path, 'evidence/pipe_review.json', *additions):
                del restored['evidence_files'][name]
            del restored['binding_rename_review']
            self.assertEqual(restored, parent)

    def test_the_undo_check_refuses_a_changed_or_unreviewed_pin(self):
        plan = self.derive()
        path = 'evidence/pipe_a.json'
        documents = binding_rename.parent_documents(dict(bindings={'x': dict(bindings_path=path)}))
        pins = plan.owner_pins[path]
        check = lambda: binding_rename._check_owner_undo(plan, documents, path, pins, 'evidence/pipe_review.json')
        check()
        document = plan.manifests[path][1]
        tampers = {
            'an addition with another hash': lambda: document['evidence_files'].update({'src/view.h': '0' * 64}),
            'an addition dropped': lambda: document['evidence_files'].pop('src/view_record.h'),
            'an unreviewed header pin': lambda: document['evidence_files'].update({'src/other.h': '0' * 64}),
        }
        for label, tamper in tampers.items():
            with self.subTest(label):
                saved = copy.deepcopy(document)
                tamper()
                with self.assertRaises(ValueError):
                    check()
                document.clear()
                document.update(saved)
        check()

    def test_refusals(self):
        revision = lambda r: r['owner_revisions']['src/pipe.c']
        additions = lambda r: revision(r)['context_additions']
        self.fx.write('src/p1.h', b'int p1h;\n')
        stale = {'src/view.h': sha(b'an older view'), 'src/view_record.h': self.fx.additions()['src/view_record.h']}
        cases = [
            ('stale header bytes', 'Stale owner context addition',
             lambda r: revision(r).update(context_additions=stale), {'src/pipe.c': stale}),
            ('the plan declares none', 'disagree with the re-pin plan', None, {}),
            ('the plan declares other headers', 'disagree with the re-pin plan', None,
             {'src/pipe.c': self.fx.additions(('src/view.h',))}),
            ('the review omits what the plan declares', 'disagree with the re-pin plan',
             lambda r: revision(r).pop('context_additions'), 'default'),
            ('a C unit', 'canonical src/ headers', lambda r: additions(r).update({'src/p1.c': sha(self.fx.source('p1'))}),
             'default'),
            ('outside src', 'canonical src', lambda r: additions(r).update({'recovery.json': '0' * 64}), 'default'),
            ('a missing header', 'canonical src', lambda r: additions(r).update({'src/none.h': '0' * 64}), 'default'),
            ('a non-canonical spelling', 'canonical src', lambda r: additions(r).update({'src/../src/p1.h': '0' * 64}),
             'default'),
            ('empty', 'Invalid owner context additions', lambda r: revision(r).update(context_additions={}), 'default'),
            ('not a hash', 'Invalid owner context addition hash', lambda r: additions(r).update({'src/p1.h': 'xyz'}),
             'default'),
        ]
        for label, pattern, mutate, declared in cases:
            with self.subTest(label):
                self.refuses(pattern, mutate, declared=declared)

    def test_a_header_the_plan_revises_is_reviewed_at_its_after_hash_only(self):
        now, after = sha(ContextFixture.VIEW), 'e' * 64
        hashes = dict(self.HASHES, **{'src/view.h': (now, after)})
        revised = dict(self.fx.additions(), **{'src/view.h': after})
        def derive(additions, source_hashes):
            item = self.fx.review()
            review = json.loads((self.root / item['path']).read_bytes())
            review['owner_revisions']['src/pipe.c']['context_additions'] = additions
            return binding_rename.derive(self.fx.state, review, binding_rename.parent_documents(review), item['path'],
                                         'c' * 64, {'src/pipe.c', 'src/view.h'}, source_hashes, {'src/pipe.c': additions})
        plan = derive(revised, hashes)
        self.assertEqual(plan.manifests['evidence/pipe_a.json'][1]['evidence_files']['src/view.h'], after)
        for additions, source_hashes in ((self.fx.additions(), hashes), (revised, self.HASHES)):
            with self.assertRaisesRegex(ValueError, 'Stale owner context addition'):
                derive(additions, source_hashes)

    def test_a_parent_pin_of_the_header_must_already_be_the_reviewed_bytes(self):
        self.fx.doc_b['evidence_files']['src/view.h'] = sha(b'an older view')
        self.fx.write_json('evidence/pipe_b.json', self.fx.doc_b)
        HeaderFixture.rebuild_state(self.fx)
        digest = sha((self.root / 'evidence/pipe_b.json').read_bytes())
        mutate = lambda r: r['owner_revisions']['src/pipe.c']['rows']['m.p3'].update(bindings_sha256=digest)
        self.refuses('already pinned with another identity', mutate)
        self.fx.doc_b['evidence_files']['src/view.h'] = sha(ContextFixture.VIEW)  # the same bytes: kept, not re-added
        self.fx.write_json('evidence/pipe_b.json', self.fx.doc_b)
        HeaderFixture.rebuild_state(self.fx)
        digest = sha((self.root / 'evidence/pipe_b.json').read_bytes())
        plan = self.derive(mutate)
        self.assertEqual(plan.context_pins['evidence/pipe_b.json'], self.fx.additions(('src/view_record.h',)))


class ContextAdditionApplyTests(unittest.TestCase):
    """repin.apply() of an owner revision with reviewed context additions, and its negative controls."""

    def setUp(self):
        base = Path(__file__).resolve().parents[1] / 'work'
        base.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=base)
        self.root = Path(self.tmp.name).resolve()
        self.fx = ContextFixture(self.root)
        (self.root / 'recovery.json').write_text(json.dumps(self.fx.state, indent=2) + '\n')
        import promote
        self.patches = [patch.object(repin, 'ROOT', self.root), patch.object(binding_rename, 'ROOT', self.root),
                        patch.object(match, 'ROOT', self.root), patch.object(promote, 'lock', no_lock),
                        patch.object(promote, 'JOURNAL', self.root / 'work/promotion-journal.json'),
                        patch.object(promote, 'assert_verified_inputs', lambda *a, **k: None),
                        patch.object(repin, 'frozen_before', lambda *a, **k: None),
                        patch.object(match, 'verify_rows', self.fx.verify)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    run_apply = OwnerRevisionApplyTests.run_apply

    def assert_nothing_written(self, before):
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), ContextFixture.PIPE_BEFORE)
        self.assertEqual(list((self.root / 'evidence').glob('rename_*.json')), [])

    def refused(self, pattern, plan, after_gate=None):
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, pattern):
            self.run_apply(plan, after_gate)
        self.assert_nothing_written(before)

    def test_reviewed_context_additions_reissue_the_users_and_preserve_the_old_bytes(self):
        receipt = self.run_apply(self.fx.plan(self.fx.review()))
        rows = {r['id']: r for r in json.loads((self.root / 'recovery.json').read_bytes())['functions']}
        additions = self.fx.additions()
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), ContextFixture.PIPE_AFTER)
        for row_id in ('m.p1', 'm.p2', 'm.p3'):
            proof = rows[row_id]['proof']
            manifest = json.loads((self.root / proof['bindings_path']).read_bytes())
            self.assertTrue(proof['bindings_path'].startswith('evidence/rename_'))
            self.assertEqual(manifest['evidence_files']['src/pipe.c'], sha(ContextFixture.PIPE_AFTER))
            self.assertEqual({k: manifest['evidence_files'][k] for k in additions}, additions)
            self.assertNotIn('src/pipe.c', proof.get('reference_snapshots', {}))
        # The old owner bytes stay readable at their content address for the unreviewed non-user.
        snapshot = 'evidence/repin_snapshots/%s.txt' % sha(ContextFixture.PIPE_BEFORE)
        self.assertEqual((self.root / snapshot).read_bytes(), ContextFixture.PIPE_BEFORE)
        self.assertEqual(rows['m.p4']['proof']['reference_snapshots']['src/pipe.c'], snapshot)
        self.assertEqual(rows['m.p4']['proof']['bindings_path'], 'evidence/pipe_a.json')
        self.assertEqual(receipt['binding_renames']['owner_revisions']['src/pipe.c']['context_additions'], additions)
        self.assertEqual(receipt['owner_context_changes'], [
            dict(id=row_id, name='_pipe', symbol='_pipe', added=sorted(additions)) for row_id in ('m.p1', 'm.p2', 'm.p3')])
        self.assertEqual(len(receipt['preserved']), 4)

    def test_without_the_reviewed_additions_the_owner_context_gate_refuses(self):
        self.refused('independently pinned', self.fx.plan(self.fx.review(additions=None), additions={}))

    def test_an_undeclared_transitive_header_is_refused(self):
        partial = self.fx.additions(('src/view.h',))
        self.refused('independently pinned', self.fx.plan(self.fx.review(additions=partial), additions=partial))

    def test_a_declared_header_the_owner_does_not_include_is_refused(self):
        after = b'#include "view_record.h"\n#include "mid.h"\nENG1Pipe g_pipe;\n'
        self.refused('owner context changed beyond the reviewed revision: m.p1',
                     self.fx.plan(self.fx.review(after=after), after=after))

    def test_a_stale_context_addition_is_refused_before_anything_is_written(self):
        plan = self.fx.plan(self.fx.review())
        self.fx.write('src/view.h', ContextFixture.VIEW + b'struct Late;\n')
        self.refused('Context addition hash mismatch|Stale owner context addition', plan)

    def test_a_context_addition_changed_during_verification_is_refused(self):
        real = self.fx.verify

        def late_edit(rows, **kw):
            self.fx.write('src/view_record.h', ContextFixture.VIEW_RECORD + b'struct Late;\n')
            return real(rows, **kw)
        self.refused('Independent reference evidence changed|independently pinned', self.fx.plan(self.fx.review()),
                     after_gate=late_edit)

    def dropping(self, removals, after=b'#include "view.h"\nENG1Pipe g_pipe;\n'):
        """A plan whose owner unit swaps mid.h for view.h, declaring these removals."""
        plan = self.fx.plan(self.fx.review(after=after), after=after)
        plan['sources']['src/pipe.c']['context_removals'] = {
            str((self.root / name).resolve()): digest for name, digest in removals.items()}
        return plan

    def test_a_declared_removal_leaves_the_owner_context_and_nothing_else_may(self):
        gone = {'src/mid.h': sha(ContextFixture.MID)}
        self.refused('owner context changed beyond the reviewed revision', self.dropping({}))
        self.refused('never held a declared removal', self.dropping({'src/mid.h': '0' * 64}))
        self.refused('owner context changed beyond the reviewed revision',
                     self.dropping(gone, ContextFixture.PIPE_AFTER))       # declared, but still included
        self.refused('either added or removed', self.dropping({'src/view.h': sha(ContextFixture.VIEW)}))
        receipt = self.run_apply(self.dropping(gone))
        self.assertEqual(len(receipt['preserved']), 4)

    def test_a_changed_owner_identity_is_refused(self):
        self.fx.owner_objects[sha(ContextFixture.PIPE_AFTER)] = write_common(self.root / 'objects/wide.obj', '_pipe', 0x80)
        self.refused('owner identity m.p1', self.fx.plan(self.fx.review()))

    def test_an_unpreserved_historical_owner_pin_is_refused(self):
        older = sha(b'an older owner')
        self.fx.write_json('evidence/older_pin.json', dict(schema=1, evidence_files={'src/pipe.c': older}, functions={}))
        self.refused('no preserved snapshot', self.fx.plan(self.fx.review()))
        # Positive control: the same historical pin with its preserved bytes passes.
        self.fx.write('evidence/repin_snapshots/%s.txt' % older, b'an older owner')
        receipt = self.run_apply(self.fx.plan(self.fx.review()))
        self.assertIn(dict(document='evidence/older_pin.json', path='src/pipe.c', sha256=older),
                      [{k: pin[k] for k in ('document', 'path', 'sha256')} for pin in receipt['pins']])


class DualFixture(OwnerFixture):
    """OwnerFixture whose owner unit src/pipe.c is also an accepted caller unit (the b40 shape).

    m.p0 (RELOCATED, in pipe.c) uses g_pipe as its own unit's owner: both roles in one row. m.p5 (RELOCATED, in
    pipe.c) shares the parent manifest that pins pipe.c but is not an owner user; m.praw is a RAW row of pipe.c.
    The candidate adds a definition under a preprocessor guard, so the object is unchanged.
    """

    PIPE_BEFORE = (b'ENG1Pipe g_pipe = {0};\nint p0(void) { return g_pipe.w[4]; }\n'
                   b'int praw(void) { return 0; }\nint p5(void) { return helper(); }\n')
    PIPE_AFTER = PIPE_BEFORE + b'#if defined(VARIANT)\nint p6(void) { return 1; }\n#endif\n'
    NATIVE = {**OwnerFixture.NATIVE, ('m.p0', 1): 0x6010, ('m.p5', 1): 0x1000}
    CALLERS = ['m.p0', 'm.p5', 'm.praw']

    def __init__(self, root):
        super().__init__(root)
        unit = write_coff(root / 'objects/pipe.obj', [
            ('_p0', b'\xa1\x10\0\0\0\xc3' + b'\x90' * 10, [(1, '_pipe', 6)]),
            ('_praw', b'\x33\xc0\xc3' + b'\x90' * 13, []),
            ('_p5', b'\xe8\0\0\0\0\xc3' + b'\x90' * 10, [(1, '_helper', 20)])], [('_pipe', 0), ('_helper', 0x20)])
        self.objects[sha(self.PIPE_BEFORE)] = self.objects[sha(self.PIPE_AFTER)] = unit
        self.doc_a['functions'].update({'m.p0': dict(symbols={'_pipe': self.owner()}),
                                        'm.p5': dict(symbols={'_helper': function_record(0x1000, [1])})})
        self.write_json('evidence/pipe_a.json', self.doc_a)
        for row in self.state['functions']:
            if row['proof']['bindings_path'] == 'evidence/pipe_a.json':
                row['proof'].update(binding_rename.proof_fields(self.doc_a, row['id']))
        for rid, name, status in (('m.p0', '_p0', RELOCATED), ('m.praw', '_praw', 'FUNCTION_MATCH'),
                                  ('m.p5', '_p5', RELOCATED)):
            proof = dict(scope='s', source_sha256=sha(self.PIPE_BEFORE), toolchain='fixture')
            if status == RELOCATED:
                proof.update(bindings_path='evidence/pipe_a.json', **binding_rename.proof_fields(self.doc_a, rid))
            self.state['functions'].append(dict(id=rid, status=status, symbol=name, source='src/pipe.c', target=T,
                                                rva='0x2100', size=16, flags=['/O2'], proof=proof))

    def verify(self, rows, original_root=None, relocation_candidates=None, **_):
        raw = [row for row in rows if row['status'] in match.RAW_STATUSES]
        results, _ = super().verify([row for row in rows if row['status'] not in match.RAW_STATUSES])
        for row in raw:
            source = (self.root / row['source']).read_bytes()
            if sha(source) != row['proof']['source_sha256']:
                raise ValueError('Canonical source differs from accepted proof: ' + row['id'])
            obj = self.objects[sha(source)]
            section = COFF(obj).function(row['symbol'])
            results.append(dict(id=row['id'], exact=True, scope='s', compiled_sha256=sha(section['data']),
                                target_sha256='t', object=str(obj), object_sha256=sha(obj.read_bytes()),
                                compile_inputs={}, command=['cl'], source_sha256=sha(source), toolchain='fixture'))
        return results, dict(compiler_calls=0, rows=len(rows))

    def review(self, callers='default', dual=True, **changes):
        item = super().review(**changes)
        review = json.loads((self.root / item['path']).read_bytes())
        revision = review['owner_revisions']['src/pipe.c']
        if dual:
            revision['rows']['m.p0'] = dict(bindings_path='evidence/pipe_a.json',
                                            bindings_sha256=sha((self.root / 'evidence/pipe_a.json').read_bytes()))
        if callers is not None:
            revision['caller_rows'] = list(self.CALLERS if callers == 'default' else callers)
        self.write_json(item['path'], review)
        return dict(path=item['path'], sha256=sha((self.root / item['path']).read_bytes()))


class DualOwnerDeriveTests(unittest.TestCase):
    HASHES = {'src/pipe.c': (sha(DualFixture.PIPE_BEFORE), sha(DualFixture.PIPE_AFTER))}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.fx = DualFixture(self.root)
        self.scope = patch.object(binding_rename, 'ROOT', self.root)
        self.scope.start()

    def tearDown(self):
        self.scope.stop()
        self.tmp.cleanup()

    def derive(self, mutate=None):
        item = self.fx.review()
        document = json.loads((self.root / item['path']).read_bytes())
        if mutate:
            mutate(document)
        return binding_rename.derive(self.fx.state, document, binding_rename.parent_documents(document), item['path'],
                                     'c' * 64, {'src/pipe.c'}, self.HASHES)

    def test_a_dual_role_unit_is_derived_with_its_reviewed_caller_rows(self):
        plan = self.derive()
        before, after = self.HASHES['src/pipe.c']
        self.assertEqual(plan.rows, {'m.p0': {}, 'm.p1': {}, 'm.p2': {}, 'm.p3': {}})
        self.assertEqual(plan.caller_rows, {'src/pipe.c': DualFixture.CALLERS})
        self.assertEqual(plan.owner_revisions(), {'src/pipe.c': dict(
            before=before, after=after, rows=['m.p0', 'm.p1', 'm.p2', 'm.p3'], caller_rows=DualFixture.CALLERS)})
        document = plan.manifests['evidence/pipe_a.json'][1]
        self.assertEqual(document['evidence_files']['src/pipe.c'], after)
        self.assertEqual(document['functions'], self.fx.doc_a['functions'])  # m.p0 and m.p5 verbatim
        # Exact undo: the reviewed pin and provenance reverse to the parent.
        restored = copy.deepcopy(document)
        restored['evidence_files']['src/pipe.c'] = before
        for name in ('evidence/pipe_a.json', 'evidence/pipe_review.json'):
            del restored['evidence_files'][name]
        del restored['binding_rename_review']
        self.assertEqual(restored, self.fx.doc_a)
        documents = binding_rename.parent_documents(dict(bindings={'x': dict(bindings_path='evidence/pipe_a.json')}))
        pins = plan.owner_pins['evidence/pipe_a.json']
        check = lambda: binding_rename._check_owner_undo(plan, documents, 'evidence/pipe_a.json', pins,
                                                         'evidence/pipe_review.json')
        check()
        tampers = {
            'the dual row record': lambda: document['functions']['m.p0']['symbols']['_pipe'].update(size=8),
            'the non-user caller record': lambda: document['functions']['m.p5'].update(tables=[]),
            'the caller unit pinned a second time': lambda: document['evidence_files'].update({'./src/pipe.c': after}),
        }
        for label, tamper in tampers.items():
            with self.subTest(label):
                saved = copy.deepcopy(document)
                tamper()
                with self.assertRaises(ValueError):
                    check()
                document.clear()
                document.update(saved)
        check()

    def test_refusals(self):
        revision = lambda r: r['owner_revisions']['src/pipe.c']
        cases = [
            ('undeclared caller unit', 'accepted caller unit unless', lambda r: revision(r).pop('caller_rows')),
            ('a caller row missing', 'differ from the accepted rows', lambda r: revision(r).update(
                caller_rows=['m.p0', 'm.p5'])),
            ('an extra caller row', 'differ from the accepted rows', lambda r: revision(r).update(
                caller_rows=DualFixture.CALLERS + ['m.p1'])),
            ('an unknown caller row', 'differ from the accepted rows', lambda r: revision(r).update(
                caller_rows=DualFixture.CALLERS + ['m.nope'])),
            ('a duplicate caller row', 'Invalid reviewed caller rows', lambda r: revision(r).update(
                caller_rows=DualFixture.CALLERS + ['m.p0'])),
            ('an empty declaration', 'Invalid reviewed caller rows', lambda r: revision(r).update(caller_rows=[])),
            ('not a list', 'Invalid reviewed caller rows', lambda r: revision(r).update(caller_rows='m.p0')),
            ('not row ids', 'Invalid reviewed caller rows', lambda r: revision(r).update(caller_rows=[1, 2, 3])),
            ('the dual row is not listed as an owner user', 'not reviewed', lambda r: revision(r)['rows'].pop('m.p0')),
            ('a caller row that does not use the owner', 'does not use', lambda r: revision(r)['rows'].update(
                {'m.p5': revision(r)['rows']['m.p0']})),
            ('another unknown key', 'Invalid owner revision', lambda r: revision(r).update(callers=[])),
        ]
        for label, pattern, mutate in cases:
            with self.subTest(label), self.assertRaisesRegex(ValueError, pattern):
                self.derive(mutate)
        with self.subTest('a caller row that is no longer accepted'):
            row = next(r for r in self.fx.state['functions'] if r['id'] == 'm.praw')
            row['status'] = 'CODEGEN_SIMILAR'
            with self.assertRaisesRegex(ValueError, 'differ from the accepted rows'):
                self.derive()
            row['status'] = 'FUNCTION_MATCH'
        self.derive()

    def test_a_pure_owner_unit_cannot_declare_caller_rows(self):
        fixture = OwnerFixture(Path(tempfile.mkdtemp(dir=self.root)))
        with patch.object(binding_rename, 'ROOT', fixture.root):
            item = fixture.review()
            review = json.loads((fixture.root / item['path']).read_bytes())
            review['owner_revisions']['src/pipe.c']['caller_rows'] = ['m.p1']
            with self.assertRaisesRegex(ValueError, 'differ from the accepted rows'):
                binding_rename.derive(fixture.state, review, binding_rename.parent_documents(review), item['path'],
                                      'c' * 64, {'src/pipe.c'}, OwnerRevisionDeriveTests.HASHES)

    def test_a_header_has_no_caller_rows(self):
        fixture = HeaderFixture(Path(tempfile.mkdtemp(dir=self.root)))
        with patch.object(binding_rename, 'ROOT', fixture.root):
            item = fixture.review()
            review = json.loads((fixture.root / item['path']).read_bytes())
            review['owner_revisions']['src/pipe.h']['caller_rows'] = ['m.p1']
            with self.assertRaisesRegex(ValueError, 'A header has no caller rows'):
                binding_rename.derive(fixture.state, review, binding_rename.parent_documents(review), item['path'],
                                      'c' * 64, {'src/pipe.h'}, HeaderRevisionDeriveTests.HASHES)


class DualOwnerApplyTests(unittest.TestCase):
    """repin.apply() on a unit that is both a revised owner and an accepted caller unit."""

    def setUp(self):
        base = Path(__file__).resolve().parents[1] / 'work'
        base.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=base)
        self.root = Path(self.tmp.name).resolve()
        self.fx = DualFixture(self.root)
        (self.root / 'recovery.json').write_text(json.dumps(self.fx.state, indent=2) + '\n')
        import promote
        self.patches = [patch.object(repin, 'ROOT', self.root), patch.object(binding_rename, 'ROOT', self.root),
                        patch.object(match, 'ROOT', self.root), patch.object(promote, 'lock', no_lock),
                        patch.object(promote, 'JOURNAL', self.root / 'work/promotion-journal.json'),
                        patch.object(promote, 'assert_verified_inputs', lambda *a, **k: None),
                        patch.object(repin, 'frozen_before', lambda *a, **k: None),
                        patch.object(match, 'verify_rows', self.fx.verify)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    run_apply = OwnerRevisionApplyTests.run_apply

    def unchanged(self, before):
        self.assertEqual((self.root / 'recovery.json').read_bytes(), before)
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), DualFixture.PIPE_BEFORE)
        self.assertEqual(list((self.root / 'evidence').glob('rename_*.json')), [])

    def test_each_pin_of_the_dual_role_unit_is_written_once_and_reverified(self):
        before, after = sha(DualFixture.PIPE_BEFORE), sha(DualFixture.PIPE_AFTER)
        receipt = self.run_apply(self.fx.plan(self.fx.review()))
        rows = {r['id']: r for r in json.loads((self.root / 'recovery.json').read_bytes())['functions']}
        self.assertEqual((self.root / 'src/pipe.c').read_bytes(), DualFixture.PIPE_AFTER)
        snapshot = 'evidence/repin_snapshots/%s.txt' % before
        self.assertEqual((self.root / snapshot).read_bytes(), DualFixture.PIPE_BEFORE)
        # Caller role (repin's source path): every accepted row of the unit carries the new source hash.
        for row_id in DualFixture.CALLERS:
            self.assertEqual(rows[row_id]['proof']['source_sha256'], after)
        # Owner role (owner revision): the dual row and the other users pin the new bytes in their descendant,
        # are never redirected, and keep their binding records verbatim.
        for row_id in ('m.p0', 'm.p1', 'm.p2', 'm.p3'):
            proof = rows[row_id]['proof']
            manifest = json.loads((self.root / proof['bindings_path']).read_bytes())
            self.assertTrue(proof['bindings_path'].startswith('evidence/rename_'))
            self.assertEqual([k for k, v in manifest['evidence_files'].items() if v in (before, after)], ['src/pipe.c'])
            self.assertEqual(manifest['evidence_files']['src/pipe.c'], after)
            self.assertNotIn('reference_snapshots', proof)
            self.assertEqual(proof['bindings_sha256'],
                             rows[row_id]['reference_rename_history'][0]['proof']['bindings_sha256'])
        history = rows['m.p0']['reference_rename_history'][0]['proof']
        self.assertEqual((history['bindings_path'], history['source_sha256']), ('evidence/pipe_a.json', before))
        # Neither role: the non-user caller row of the unit and m.p4 keep the parent and read the old pin.
        for row_id in ('m.p5', 'm.p4'):
            proof = rows[row_id]['proof']
            self.assertEqual(proof['bindings_path'], 'evidence/pipe_a.json')
            self.assertEqual(proof['reference_snapshots'], {'src/pipe.c': snapshot})
            self.assertNotIn('reference_rename_history', rows[row_id])
        self.assertNotIn('bindings_path', rows['m.praw']['proof'])
        self.assertEqual(receipt['binding_renames']['owner_revisions']['src/pipe.c'], dict(
            before=before, after=after, rows=['m.p0', 'm.p1', 'm.p2', 'm.p3'], caller_rows=DualFixture.CALLERS))
        self.assertEqual(sorted(p['id'] for p in receipt['preserved']), sorted(rows))
        self.assertEqual(sorted(r['id'] for r in receipt['results']), sorted(rows))

    def test_an_undeclared_caller_unit_fails_before_anything_is_written(self):
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'accepted caller unit unless'):
            self.run_apply(self.fx.plan(self.fx.review(callers=None)))
        self.unchanged(before)

    def test_the_gate_still_fails_closed_without_the_review(self):
        plan = self.fx.plan(None)
        del plan['binding_review']
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'independently pinned'):
            self.run_apply(plan)
        self.unchanged(before)

    def test_the_after_gate_still_reverifies_the_dual_row(self):
        real = self.fx.verify

        def inexact(rows, **kw):
            results, stats = real(rows, **kw)
            for result in results:
                if result['id'] == 'm.p0':
                    result['exact'] = False
            return results, stats
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'Fresh after acceptance failed'):
            self.run_apply(self.fx.plan(self.fx.review()), after_gate=inexact)
        self.unchanged(before)

    def retain_raw(self, status, keep=None):
        """rvDUAL reproduction: m.praw keeps its RAW proof under another status (match.accepted_rows counts it)."""
        if keep is not None:
            self.fx.state['functions'] = [r for r in self.fx.state['functions'] if r['id'] not in keep]
        row = next(r for r in self.fx.state['functions'] if r['id'] == 'm.praw')
        if status == 'FUNCTION_MATCH_RAW':
            row['status'] = status
        else:
            row.update(status=status, prior_raw_proof=row['proof'], proof={'legacy': 'not an accepted RAW proof'})
        (self.root / 'recovery.json').write_text(json.dumps(self.fx.state, indent=2) + '\n')
        self.assertIn('m.praw', {r['id'] for r in match.accepted_rows(self.fx.state['functions'])})

    def test_retained_raw_callers_cannot_be_omitted(self):
        # rvDUAL: the caller inventory once used only FUNCTION_MATCH/RELOCATED statuses, so these rows could be left
        # out of an otherwise exact declaration and the re-pin still published.
        for status in ('RECONSTRUCTED', 'FUNCTION_MATCH_RAW'):
            with self.subTest(status):
                self.tearDown()
                self.setUp()
                self.retain_raw(status)
                before = (self.root / 'recovery.json').read_bytes()
                with self.assertRaisesRegex(ValueError, 'differ from the accepted rows'):
                    self.run_apply(self.fx.plan(self.fx.review(callers=['m.p0', 'm.p5'])))
                self.unchanged(before)
        with self.subTest('LINKED_MATCH'):  # the linked gate precedes apply's derivation: refused at derive
            self.tearDown()
            self.setUp()
            self.retain_raw('LINKED_MATCH')
            item = self.fx.review(callers=['m.p0', 'm.p5'])
            review = json.loads((self.root / item['path']).read_bytes())
            with self.assertRaisesRegex(ValueError, 'differ from the accepted rows'):
                binding_rename.derive(self.fx.state, review, binding_rename.parent_documents(review), item['path'],
                                      item['sha256'], {'src/pipe.c'}, DualOwnerDeriveTests.HASHES)

    def test_a_sole_retained_raw_caller_still_needs_the_declaration(self):
        # rvDUAL: with the unit's only accepted caller a retained RAW proof, no caller_rows declaration was needed.
        self.retain_raw('RECONSTRUCTED', keep=('m.p0', 'm.p5'))
        before = (self.root / 'recovery.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'accepted caller unit unless'):
            self.run_apply(self.fx.plan(self.fx.review(callers=None, dual=False)))
        self.unchanged(before)

    def test_a_declared_retained_raw_caller_is_reverified_with_the_new_source(self):
        self.retain_raw('RECONSTRUCTED')
        receipt = self.run_apply(self.fx.plan(self.fx.review()))
        rows = {r['id']: r for r in json.loads((self.root / 'recovery.json').read_bytes())['functions']}
        self.assertEqual(rows['m.praw']['prior_raw_proof']['source_sha256'], sha(DualFixture.PIPE_AFTER))
        self.assertEqual(receipt['binding_renames']['owner_revisions']['src/pipe.c']['caller_rows'], DualFixture.CALLERS)
        self.assertIn('m.praw', [p['id'] for p in receipt['preserved']])


class OwnerPinAccountingTests(unittest.TestCase):
    """repin.check_owner_pins: each pin of a reviewed owner revision has exactly one writer."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.fx = DualFixture(self.root)
        with patch.object(binding_rename, 'ROOT', self.root):
            item = self.fx.review()
            review = json.loads((self.root / item['path']).read_bytes())
            self.plan = binding_rename.derive(self.fx.state, review, binding_rename.parent_documents(review),
                                              item['path'], 'c' * 64, {'src/pipe.c'}, DualOwnerDeriveTests.HASHES)
        self.before, self.after = DualOwnerDeriveTests.HASHES['src/pipe.c']
        docs = {'evidence/pipe_a.json': self.fx.doc_a, 'evidence/pipe_b.json': self.fx.doc_b}
        self.document_of = lambda path: self.plan.binding_document(path) or docs.get(path, {})
        self.rows = copy.deepcopy(self.fx.state['functions'])
        for row in self.rows:  # the per-row update repin.apply performs
            proof = row['proof']
            if row['id'] in self.plan.rows:
                proof['bindings_path'] = self.plan.manifests[self.plan.parents[row['id']][0]][0]
            elif proof.get('bindings_path') == 'evidence/pipe_a.json':
                proof['reference_snapshots'] = {'src/pipe.c': 'evidence/repin_snapshots/%s.txt' % self.before}
            if row['source'] == 'src/pipe.c':
                proof['source_sha256'] = self.after

    def tearDown(self):
        self.tmp.cleanup()

    def check(self):
        repin.check_owner_pins(self.rows, self.plan, self.document_of)

    def test_accounting(self):
        self.check()
        row = lambda rid: next(r for r in self.rows if r['id'] == rid)
        old = 'evidence/repin_snapshots/%s.txt' % self.before
        tampers = {
            'a moved pin is also redirected': lambda: row('m.p0')['proof'].update(reference_snapshots={'src/pipe.c': old}),
            'an old pin is not redirected': lambda: row('m.p5')['proof'].pop('reference_snapshots'),
            'an old pin reads another snapshot': lambda: row('m.p4')['proof'].update(
                reference_snapshots={'src/pipe.c': 'evidence/repin_snapshots/%s.txt' % self.after}),
            'an owner user left on its parent': lambda: row('m.p1')['proof'].update(
                bindings_path='evidence/pipe_a.json', reference_snapshots={'src/pipe.c': old}),
            'a caller row without the new source hash': lambda: row('m.praw')['proof'].update(source_sha256=self.before),
            'the dual row without the new source hash': lambda: row('m.p0')['proof'].update(source_sha256=self.before),
        }
        for label, tamper in tampers.items():
            with self.subTest(label):
                saved = copy.deepcopy(self.rows)
                tamper()
                with self.assertRaisesRegex(ValueError, 'not updated exactly once'):
                    self.check()
                self.rows[:] = saved
        self.check()


class StorageRenameTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.fx = OwnerFixture(self.root)
        self.enterContext(patch.object(binding_rename, 'ROOT', self.root))
        self.fx.write('src/dest.c', b'/* empty before */\n')
        self.fx.write('src/wrong.c', b'/* unrelated */\n')
        self.before = self.fx.owner_default
        self.after = write_common(self.root / 'objects/renamed.obj', '_renamed', 0x40)
        self.after_source = 'src/pipe.c'
        self.hashes = {name: (sha((self.root / name).read_bytes()), sha(('after ' + name).encode()))
                       for name in ('src/pipe.c', 'src/dest.c', 'src/wrong.c', 'src/p1.c', 'src/p2.c', 'src/p3.c')}

    def review(self, move=False, labels=False, revisions=False):
        if move:
            self.after_source = 'src/dest.c'
        if labels:
            row = self.fx.doc_a['functions']['m.p1']
            row['symbols']['$L1'] = dict(kind='local', role='code', rva=0x2001, size=1, references=[])
        bindings, documents = {}, {}
        for letter in ('a', 'b'):
            name, doc = 'evidence/pipe_' + letter + '.json', getattr(self.fx, 'doc_' + letter)
            self.fx.write_json(name, doc)
            raw = (self.root / name).read_bytes()
            documents[name] = raw, doc
            for row in self.fx.state['functions']:
                rid = row['id']
                if rid not in doc['functions']:
                    continue
                row['proof'].update(binding_rename.proof_fields(doc, rid))
                if '_pipe' in doc['functions'][rid]['symbols']:
                    bindings[rid] = dict(bindings_path=name, bindings_sha256=sha(raw),
                                         storage_renames={'_pipe': dict(symbol='_renamed', owner_source=self.after_source)})
        if labels:
            bindings['m.p1']['renames'] = {'$L1': '$L2'}
        review = dict(schema=1, profile=binding_rename.PROFILE, reason='Rename loader-zero cell.', bindings=bindings)
        if revisions:
            before, after = self.hashes['src/pipe.c']
            review['owner_revisions'] = {'src/pipe.c': dict(before=before, after=after, rows={
                rid: {k: item[k] for k in ('bindings_path', 'bindings_sha256')}
                for rid, item in bindings.items()})}
        return review, documents

    def derive(self, review, documents):
        def build(side, source, flags):
            obj = self.before if side == 0 else self.after
            if side == 1 and source != self.after_source:
                obj = write_common(self.root / 'objects/wrong.obj', '_different', 0x40)
            return obj, {source: self.hashes[source][side]}
        return binding_rename.derive(self.fx.state, review, documents, 'evidence/storage_review.json',
                                     'a' * 64, set(self.hashes), self.hashes, owner_build=build)

    def test_in_place_and_move_match_all_fields_and_merge_with_labels_and_revisions(self):
        for move, labels in ((False, False), (True, True)):
            with self.subTest(move=move):
                review, docs = self.review(move=move, labels=labels, revisions=True)
                plan = self.derive(review, docs)
                self.assertEqual(len(plan.manifests), 2)
                for rid, (path, _) in plan.parents.items():
                    parent = docs[path][1]['functions'][rid]
                    derived = plan.manifests[path][1]
                    expected = copy.deepcopy(parent['symbols']['_pipe'])
                    expected['owner'].update(symbol='_renamed', source=self.after_source)
                    self.assertEqual(derived['functions'][rid]['symbols']['_renamed'], expected)
                    self.assertEqual(derived['evidence_files'][self.after_source], self.hashes[self.after_source][1])
                    self.assertEqual(plan.rows[rid]['_pipe'], ('_renamed', 0))
                if labels:
                    self.assertEqual(plan.rows['m.p1']['$L1'], ('$L2', 0))

    def aliased(self, rid='m.p1', size=4, **alias):
        """rid names the cell _pipe through the source alias _view"""
        for letter in ('a', 'b'):
            doc = getattr(self.fx, 'doc_' + letter)
            if rid in doc['functions']:
                symbols = doc['functions'][rid]['symbols']
                symbols['_view'] = dict(symbols.pop('_pipe'), source_alias=dict(dict(
                    kind='owner-compile-renaming', header='src/view_alias.h', renames={'view': 'pipe'},
                    pointer_types={'view': 'void'}), **alias))
        for letter in ('a', 'b'):
            for binding in getattr(self.fx, 'doc_' + letter)['functions'].values():
                for name in ('_pipe', '_view'):
                    if name in binding['symbols']:
                        binding['symbols'][name]['size'] = size
                        for use in binding['symbols'][name]['references']:
                            use['addend'] = 0
        self.before = write_common(self.root / 'objects/pipe4.obj', '_pipe', size)
        self.after = write_common(self.root / 'objects/renamed4.obj', '_renamed', size)
        review, documents = self.review()
        for path, (raw, doc) in documents.items():
            if rid in doc['functions']:
                review['bindings'][rid] = dict(bindings_path=path, bindings_sha256=sha(raw), storage_renames={
                    '_view': dict(symbol='_renamed', owner_source=self.after_source, drop_alias=True)})
        return review, documents

    def test_caller_alias_and_owner_can_take_one_name(self):
        review, docs = self.aliased()
        plan = self.derive(review, docs)
        path, _ = plan.parents['m.p1']
        old, new = docs[path][1]['functions']['m.p1']['symbols'], plan.manifests[path][1]['functions']['m.p1']['symbols']
        expected = {k: v for k, v in old['_view'].items() if k != 'source_alias'}
        expected['owner'] = dict(expected['owner'], symbol='_renamed')
        self.assertEqual(new['_renamed'], expected)
        self.assertNotIn('_view', new)
        self.assertEqual(plan.rows['m.p1']['_view'], ('_renamed', 0))

    def test_an_alias_ends_only_as_reviewed_and_with_its_unchanged_owner(self):
        def spec(review):
            return review['bindings']['m.p1']['storage_renames']['_view']
        for label, change, message in (
                ('undeclared', lambda r: spec(r).pop('drop_alias'), 'Invalid reviewed bss storage rename'),
                ('not true', lambda r: spec(r).update(drop_alias='yes'), 'can be dropped'),
                ('with a transition', lambda r: spec(r).update(section_member={}), 'can be dropped'),
                ('another name than the owner', lambda r: spec(r).update(symbol='_other'), 'collide|identifies|object|symbol|users'),
                ('owner users not reviewed', lambda r: r['bindings'].pop('m.p2'), 'not reviewed'),
                ('no alias there', lambda r: r['bindings']['m.p2']['storage_renames']['_pipe'].update(drop_alias=True),
                 'can be dropped')):
            with self.subTest(label):
                self.setUp()
                review, docs = self.aliased()
                change(review)
                with self.assertRaisesRegex(ValueError, message):
                    self.derive(review, docs)
        with self.subTest('the alias proof names another owner'):
            self.setUp()
            review, docs = self.aliased(renames={'view': 'elsewhere'}, pointer_types={'view': 'void'})
            with self.assertRaisesRegex(ValueError, 'disagree with the exact'):
                self.derive(review, docs)
        with self.subTest('another object'):
            self.setUp()
            review, docs = self.aliased()
            self.after = write_common(self.root / 'objects/longer.obj', '_renamed', 8)
            with self.assertRaises(ValueError):
                self.derive(review, docs)

    def test_a_rooted_callback_follows_its_cell(self):
        call = dict(kind='rooted-callback-v1', offset=9, root_offset=2, root='_pipe', mask=0x1ff, stride=8, identity={}, evidence=['e'])
        self.fx.doc_a['functions']['m.p1']['indirect_calls'] = [call]
        review, docs = self.review()
        plan = self.derive(review, docs)
        path, _ = plan.parents['m.p1']
        self.assertEqual(plan.manifests[path][1]['functions']['m.p1']['indirect_calls'], [dict(call, root='_renamed')])
        changes = plan.rows['m.p1']
        found = binding_rename.expected_findings(dict(indirect_call_checks=[dict(call, root_rva=1)]), changes)
        self.assertEqual(found['indirect_call_checks'], [dict(call, root='_renamed', root_rva=1)])
        other = dict(call, root='_other')
        self.assertEqual(binding_rename.expected_findings(dict(indirect_call_checks=[other]), changes)['indirect_call_checks'], [other])
        for wrong in (dict(call, kind='another-proof'), dict(call, evidence=['_pipe'])):
            self.setUp()
            self.fx.doc_a['functions']['m.p1']['indirect_calls'] = [wrong]
            review, docs = self.review()
            with self.assertRaisesRegex(ValueError, 'referenced by name elsewhere'):
                self.derive(review, docs)

    def test_a_move_may_keep_the_name_but_must_change_something(self):
        def keep(review):
            for item in review['bindings'].values():
                item['storage_renames']['_pipe']['symbol'] = '_pipe'
        review, docs = self.review(move=True, revisions=True)
        keep(review)
        self.after = write_common(self.root / 'objects/kept.obj', '_pipe', 0x40)
        plan = self.derive(review, docs)
        for rid, (path, _) in plan.parents.items():
            parent, derived = docs[path][1]['functions'][rid], plan.manifests[path][1]['functions'][rid]
            expected = copy.deepcopy(parent)
            expected['symbols']['_pipe']['owner']['source'] = 'src/dest.c'
            self.assertEqual(derived, expected)
        self.after = write_common(self.root / 'objects/grown.obj', '_pipe', 0x44)
        with self.assertRaises(ValueError):
            self.derive(review, docs)
        self.after_source = 'src/pipe.c'
        review, docs = self.review(revisions=True)
        keep(review)
        with self.assertRaisesRegex(ValueError, 'changes the name, the owner unit or both'):
            self.derive(review, docs)

    def test_edited_native_fields_are_refused_by_the_inverse(self):
        for field in ('rva', 'references', 'identity', 'evidence'):
            with self.subTest(field=field):
                review, docs = self.review()
                original = binding_rename._renamed_storage

                def tamper(*args):
                    record = original(*args)
                    if field == 'rva':
                        record[field] += 4
                    elif field == 'references':
                        record[field][0]['addend'] += 4
                    elif field == 'identity':
                        record[field]['rva'] += 4
                    else:
                        record[field].append('different native reference')
                    return record

                with patch.object(binding_rename, '_renamed_storage', tamper):
                    with self.assertRaisesRegex(ValueError, 'beyond the reviewed names'):
                        self.derive(review, docs)

    def test_review_cannot_supply_native_fields(self):
        for field, value in (('rva', 0x7000), ('addend', 2), ('size', 1), ('identity', {}), ('evidence', [])):
            with self.subTest(field=field):
                review, docs = self.review()
                review['bindings']['m.p1']['storage_renames']['_pipe'][field] = value
                with self.assertRaisesRegex(ValueError, 'Invalid reviewed bss storage rename'):
                    self.derive(review, docs)

    def test_every_accepted_user_and_one_new_name_per_module(self):
        review, docs = self.review()
        missing = review['bindings'].pop('m.p3')
        with self.assertRaisesRegex(ValueError, 'not reviewed: m.p3'):
            self.derive(review, docs)
        review['bindings']['m.p3'] = missing
        missing['storage_renames']['_pipe']['symbol'] = '_different'
        with self.assertRaisesRegex(ValueError, 'one module'):
            self.derive(review, docs)

    def test_collision_at_another_address_and_collision_in_the_row(self):
        symbols = self.fx.doc_a['functions']['m.p4']['symbols']
        symbols['_renamed'] = symbols.pop('_helper')
        review, docs = self.review()
        with self.assertRaisesRegex(ValueError, 'already bound at another address'):
            self.derive(review, docs)
        self.fx.doc_a['functions']['m.p1']['symbols']['_renamed'] = symbols['_renamed']
        review, docs = self.review()
        with self.assertRaisesRegex(ValueError, 'collides with another bound symbol'):
            self.derive(review, docs)

    def test_two_providers_of_one_cell_may_take_one_name_but_two_cells_may_not(self):
        for rva, message in ((None, None), (0x9000, 'collide at _renamed')):
            with self.subTest(rva=rva):
                self.setUp()
                holder = next(doc for doc in (self.fx.doc_a, self.fx.doc_b) if 'm.p3' in doc['functions'])
                symbols = holder['functions']['m.p3']['symbols']
                symbols['_tube'] = dict(symbols.pop('_pipe'), owner=dict(source='src/dest.c', symbol='_tube', flags=['/O2']))
                holder['evidence_files']['src/dest.c'] = self.hashes['src/dest.c'][0]
                if rva:
                    symbols['_tube']['rva'] = rva
                review, docs = self.review()
                path = next(p for p, (_, doc) in docs.items() if 'm.p3' in doc['functions'])
                review['bindings']['m.p3'] = dict(bindings_path=path, bindings_sha256=sha(docs[path][0]), storage_renames={
                    '_tube': dict(symbol='_renamed', owner_source=self.after_source)})
                tube = write_common(self.root / 'objects/tube.obj', '_tube', 0x40)
                def build(side, source, flags):
                    obj = self.after if side else tube if source == 'src/dest.c' else self.before
                    return obj, {source: self.hashes[source][side]}
                run = lambda: binding_rename.derive(self.fx.state, review, docs, 'evidence/storage_review.json', 'a' * 64,
                                                    set(self.hashes), self.hashes, owner_build=build)
                if message:
                    with self.assertRaisesRegex(ValueError, message):
                        run()
                else:
                    self.assertEqual(run().rows['m.p3'], {'_tube': ('_renamed', 0)})

    def test_wrong_owner_source_and_absent_symbol_refuse(self):
        review, docs = self.review()
        spec = review['bindings']['m.p1']['storage_renames']['_pipe']
        spec['owner_source'] = 'evidence/pipe_a.json'
        with self.assertRaisesRegex(ValueError, 'canonical src/'):
            self.derive(review, docs)
        spec['owner_source'] = 'src/wrong.c'
        with self.assertRaisesRegex(ValueError, 'owner symbol missing or ambiguous: _renamed'):
            self.derive(review, docs)

    def test_bss_only_and_aliases_refuse(self):
        for change in (dict(kind='data'), dict(source_alias={}), dict(alias_profile='typed')):
            with self.subTest(change=change):
                rec = self.fx.owner()
                rec.update(change)
                self.fx.doc_a['functions']['m.p1']['symbols']['_pipe'] = rec
                review, docs = self.review()
                with self.assertRaisesRegex(ValueError, 'Invalid reviewed bss storage rename'):
                    self.derive(review, docs)

    def test_changed_size_and_partial_bss_refuse_before_the_gate(self):
        review, docs = self.review()
        write_common(self.after, '_renamed', 0x41)
        with self.assertRaisesRegex(ValueError, 'complete exact-size COMMON'):
            self.derive(review, docs)
        from test_zero_storage import fixture_zero_section
        fixture_zero_section(self.after, 0x44, symbols=[('_renamed', 0, 1, 0)])
        with self.assertRaisesRegex(ValueError, 'complete exact-size COMMON'):
            self.derive(review, docs)

    def test_exact_zero_section_can_rename_but_cannot_become_common_or_partial(self):
        from test_zero_storage import fixture_zero_section
        for doc in (self.fx.doc_a, self.fx.doc_b):
            for binding in doc['functions'].values():
                if '_pipe' in binding['symbols']:
                    binding['symbols']['_pipe']['owner_storage'] = 'zero-section-v1'
        review, docs = self.review()
        fixture_zero_section(self.before, 0x40, symbols=[('_pipe', 0, 1, 0)])
        fixture_zero_section(self.after, 0x40, symbols=[('_renamed', 0, 1, 0)])
        self.assertEqual(len(self.derive(review, docs).storage_renames), 3)
        fixture_zero_section(self.after, 0x44, symbols=[('_renamed', 0, 1, 0)])
        with self.assertRaisesRegex(ValueError, 'exact uninitialized .bss'):
            self.derive(review, docs)
        write_common(self.after, '_renamed', 0x40)
        with self.assertRaisesRegex(ValueError, 'strong data object'):
            self.derive(review, docs)


class StorageSplitTests(unittest.TestCase):
    """storage_splits: _pipe (0x6000, 0x40 bytes) is several variables; m.p1 uses two of them."""

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.fx = OwnerFixture(self.root)
        self.enterContext(patch.object(binding_rename, 'ROOT', self.root))
        self.fx.write('src/other.c', b'short other;\n')
        self.changed = {'src/pipe.c', 'src/p1.c', 'src/p2.c', 'src/p3.c'}
        self.hashes = {n: (sha((self.root / n).read_bytes()), sha(('after ' + n).encode())) for n in self.changed}
        self.other = sha((self.root / 'src/other.c').read_bytes())  # an owner unit that the re-pin does not change
        self.objects = {'src/pipe.c': write_common(self.root / 'objects/cell.obj', '_cell', 4),
                        'src/other.c': write_common(self.root / 'objects/other.obj', '_other', 2)}
        self.fx.doc_a['functions']['m.p1']['symbols']['_pipe']['references'].append(dict(offset=7, type=6, addend=0x20))
        self.review, self.documents = self.make()

    @staticmethod
    def cell(symbol, offset, size, source='src/pipe.c', rva=0x3100):
        return dict(symbol=symbol, offset=offset, size=size, owner_source=source,
                    identity=dict(rva=rva, size=6, operand=1, sha256='b' * 64))

    def make(self):
        bindings, documents = {}, {}
        for letter in ('a', 'b'):
            name, doc = 'evidence/pipe_%s.json' % letter, getattr(self.fx, 'doc_' + letter)
            self.fx.write_json(name, doc)
            raw = (self.root / name).read_bytes()
            documents[name] = raw, doc
            for row in self.fx.state['functions']:
                if row['id'] not in doc['functions']:
                    continue
                row['proof'].update(binding_rename.proof_fields(doc, row['id']))
                if '_pipe' in doc['functions'][row['id']]['symbols']:
                    cells = [self.cell('_cell', 0x10, 4)]
                    if row['id'] == 'm.p1':
                        cells.append(self.cell('_other', 0x20, 2, 'src/other.c', 0x3200))
                    bindings[row['id']] = dict(bindings_path=name, bindings_sha256=sha(raw), storage_splits={'_pipe': cells})
        return dict(schema=1, profile=binding_rename.PROFILE, reason='Separate variables.', bindings=bindings), documents

    def derive(self):
        def build(side, source, flags):
            if side == 0:
                return self.fx.owner_default, {source: self.hashes[source][0]}
            return self.objects[source], {source: self.hashes[source][1] if source in self.hashes else self.other}
        return binding_rename.derive(self.fx.state, self.review, self.documents, 'evidence/split_review.json', 'a' * 64,
                                     self.changed, self.hashes, owner_build=build)

    def refuses(self, pattern, change):
        self.review, self.documents = self.make()
        change(self.review['bindings'])
        with self.assertRaisesRegex(ValueError, pattern):
            self.derive()

    def cells(self, bindings, row='m.p1'):
        return bindings[row]['storage_splits']['_pipe']

    def test_uses_keep_their_destinations_and_every_cell_has_its_own_record(self):
        plan = self.derive()
        document = plan.manifests['evidence/pipe_a.json'][1]
        symbols = document['functions']['m.p1']['symbols']
        self.assertEqual({n: (r['rva'], r['size'], r['references'], r['owner']['source']) for n, r in symbols.items()}, {
            '_cell': (0x6010, 4, [dict(offset=1, type=6, addend=0)], 'src/pipe.c'),
            '_other': (0x6020, 2, [dict(offset=7, type=6, addend=0)], 'src/other.c')})
        self.assertEqual(symbols['_other']['identity']['rva'], 0x3200)
        self.assertEqual(document['evidence_files']['src/pipe.c'], self.hashes['src/pipe.c'][1])
        self.assertEqual(document['evidence_files']['src/other.c'], self.other)
        self.assertEqual(document['functions']['m.p4'], self.fx.doc_a['functions']['m.p4'])

    def test_findings_and_contribution_follow_each_use(self):
        changes = {'_pipe': binding_rename.Split([('_cell', 0x10, 4), ('_other', 0x20, 2)])}
        result = dict(references=[dict(symbol='_pipe', addend=0x10), dict(symbol='_pipe', addend=0x21)])
        self.assertEqual(binding_rename.expected_findings(result, changes)['references'],
                         [dict(symbol='_cell', addend=0), dict(symbol='_other', addend=1)])
        section = dict(size=8, flags=0, data=struct.pack('<ii', 0x10, 0x21),
                       relocations=[dict(offset=0, type=6, symbol='_pipe'), dict(offset=4, type=6, symbol='_pipe')])
        part = binding_rename.expected_contribution(section, changes, {})
        self.assertEqual(part['sha256'], sha(struct.pack('<ii', 0, 1)))
        self.assertEqual([r['symbol'] for r in part['relocations']], ['_cell', '_other'])
        with self.assertRaisesRegex(ValueError, 'outside every reviewed cell'):
            binding_rename.expected_findings(dict(references=[dict(symbol='_pipe', addend=0x14)]), changes)

    def test_cells_must_cover_the_uses_and_stay_inside_the_object(self):
        self.refuses('outside every reviewed cell', lambda b: self.cells(b).pop())
        self.refuses('does not use', lambda b: self.cells(b).append(self.cell('_third', 0x30, 2)))
        self.refuses('ascending, disjoint', lambda b: self.cells(b).reverse())
        self.refuses('ascending, disjoint', lambda b: self.cells(b)[0].update(size=0x12))
        self.refuses('ascending, disjoint', lambda b: self.cells(b)[1].update(size=0x40))
        self.refuses('storage rename', lambda b: b['m.p2']['storage_splits'].update(_pipe=[self.cell('_cell', 0, 0x40)]))
        self.refuses('distinct names', lambda b: self.cells(b)[1].update(symbol='_cell'))
        self.refuses('Invalid reviewed storage split', lambda b: self.cells(b)[0].update(rva=0x7000))

    def test_every_accepted_user_is_split_the_same_way(self):
        self.refuses('not reviewed: m.p3', lambda b: b.pop('m.p3'))
        self.refuses('reviewed in two ways', lambda b: self.cells(b, 'm.p3')[0].update(size=8))
        self.refuses('overlap', lambda b: self.cells(b, 'm.p3')[0].update(symbol='_wide', offset=0xe, size=4))

    def test_a_cell_needs_an_independent_anchor_and_a_free_name(self):
        self.refuses('inside the caller', lambda b: self.cells(b)[0]['identity'].update(rva=0x2004))
        self.refuses('native anchor|Invalid reviewed storage split', lambda b: self.cells(b)[0]['identity'].pop('sha256'))
        self.refuses('name of a function', lambda b: [self.cells(b, i)[0].update(symbol='_p4') for i in ('m.p1', 'm.p2', 'm.p3')])
        self.refuses('already bound otherwise', lambda b: [self.cells(b, i)[0].update(symbol='_helper') for i in ('m.p1', 'm.p2', 'm.p3')])

    def test_owner_objects_are_complete_and_exact(self):
        self.objects['src/other.c'] = write_common(self.root / 'objects/wide.obj', '_other', 4)
        self.refuses('Storage rename owner _other', lambda b: None)
        self.objects['src/other.c'] = write_common(self.root / 'objects/absent.obj', '_absent', 2)
        self.refuses('missing or ambiguous', lambda b: None)

    def test_only_common_owners_with_plain_uses_are_split(self):
        record = self.fx.doc_a['functions']['m.p1']['symbols']['_pipe']
        record['references'][0]['one_past'] = True
        self.refuses('plain uses', lambda b: None)
        del record['references'][0]['one_past']
        record['owner_storage'] = 'zero-section-v1'
        self.refuses('same-name COMMON', lambda b: None)

    def test_the_inverse_refuses_a_moved_use(self):
        original = binding_rename._split_storage

        def tamper(*args):
            records, change = original(*args)
            records['_cell']['references'][0]['addend'] += 1
            return records, change
        with patch.object(binding_rename, '_split_storage', tamper):
            with self.assertRaisesRegex(ValueError, 'differ from the original uses'):
                self.derive()


if __name__ == '__main__':
    unittest.main()
