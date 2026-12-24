"""Compiler-backed acceptance-path regressions for A4 soundness guards."""
import copy
import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import consistency as c  # noqa: E402
import group_linked as gl  # noqa: E402
import match  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'work/a4/test_inputs/group_linked_soundness.c'
FLAGS = ('/O2',)
MODULE = 'SOUNDNESS.DLL'


class Image:
    base = 0x10000000
    relocated = True

    def __init__(self):
        self.data = bytearray(0x7000)
        self.fixups = set()
        self.highlow = set()
        self.fixup_types = {}
        self.imports = {}
        self.import_identities = {}
        self.pe = SimpleNamespace(
            image_base=self.base, read_rva=self.read,
            pe=SimpleNamespace(OPTIONAL_HEADER=SimpleNamespace(
                DATA_DIRECTORY=[None] * 5 + [SimpleNamespace(Size=1)]),
                DIRECTORY_ENTRY_BASERELOC=[]))

    def read(self, rva, size):
        return bytes(self.data[rva:rva + size])

    def zone(self, rva, size):
        if 0x1000 <= rva and rva + size <= 0x2000:
            return 'code'
        if 0x3000 <= rva and rva + size <= 0x5000:
            return 'file'
        if 0x5000 <= rva and rva + size <= 0x6000:
            return 'zero'
        return None

    def put_code(self, unit, name, rva, targets):
        section = unit.coff.function(name)
        number = unit.coff.sections.index(section) + 1
        buffer = bytearray(section['data'])
        for relocation in section['relocations']:
            offset, symbol_name, kind = relocation['offset'], relocation['symbol'], relocation['type']
            addend = struct.unpack_from('<i', buffer, offset)[0]
            symbol = unit.unique(symbol_name)
            target = targets.get(symbol_name)
            if target is None and symbol and symbol['section'] == number:
                target = rva + symbol['value']
            if target is None:
                raise AssertionError('missing native placement for ' + symbol_name)
            value = (self.base + target + addend if kind == c.DIR32
                     else target + addend - (rva + offset + 4)) & 0xffffffff
            struct.pack_into('<I', buffer, offset, value)
            if kind == c.DIR32:
                self._add_fixup(rva + offset, c.HIGHLOW)
        self.data[rva:rva + len(buffer)] = buffer

    def put_data_symbol(self, key, definition, rva):
        if definition['payload'] is None:
            self.data[rva:rva + definition['size']] = bytes(definition['size'])
            return
        buffer = bytearray(definition['payload'])
        for reference in definition['refs'] or ():
            symbol = reference['name']
            addend = struct.unpack_from('<i', definition['payload'], reference['offset'])[0]
            target = 0x1100 if symbol in ('_target', '_leaf') else 0x1180
            struct.pack_into('<I', buffer, reference['offset'], (self.base + target + addend) & 0xffffffff)
            self._add_fixup(rva + reference['offset'], c.HIGHLOW)
        self.data[rva:rva + definition['size']] = buffer

    def _add_fixup(self, rva, kind):
        self.fixups.add(rva)
        self.fixup_types[rva] = kind
        if kind == c.HIGHLOW:
            self.highlow.add(rva)
        self.sync_fixups()

    def sync_fixups(self):
        entries = [SimpleNamespace(rva=rva, type=self.fixup_types[rva])
                   for rva in sorted(self.fixups)]
        self.pe.pe.DIRECTORY_ENTRY_BASERELOC = [SimpleNamespace(entries=entries)]


class CompileRoot:
    def __init__(self, repository, scratch):
        self.repository, self.scratch = repository, scratch

    def __truediv__(self, value):
        if str(value).replace('\\', '/').strip('/') == 'build/match':
            return self.scratch
        return self.repository / value


class LinkedAnchorMutationTests(unittest.TestCase):
    """Exercise the real natural-link gate through GROUP_LINKED's anchor path."""

    def test_linked_drift_and_invalid_anchor_controls(self):
        import linked
        from tests.test_linked import Fixture, A, B

        fixture = Fixture(self)
        rows = fixture.oracle_from_build()
        selected = rows['_fix_twice']
        linked.promote('FIX.DLL', [selected['id']])
        state = json.loads(linked.STATE.read_bytes())
        selected = next(row for row in state['functions'] if row['id'] == selected['id'])
        # An unrelated data initializer changes the image but leaves the anchor,
        # its source, symbol, RVA and complete instructions unchanged.
        fixture.write('b.c', B.replace('{1, 2, 3, 4}', '{1, 2, 3, 5}'))
        output = fixture.root / 'work/group'

        def verify():
            with patch.object(gl, '_original_evidence_root', return_value=fixture.root):
                return gl.verify_linked_anchor_rows([selected], output)

        verified, _, failures, _ = verify()
        self.assertEqual(verified, {selected['id']})
        self.assertEqual(failures, {})
        # The opt-in whole-image audit retains its original strict meaning.
        with self.assertRaises(SystemExit):
            linked.verify('FIX.DLL', strict_provenance=True)

        # Inject each fault into freshly linked candidate memory before check_row;
        # production output and the immutable oracle are never patched.
        real_check = linked.check_row
        section = linked.COFF(output / 'linked-anchors/fix/objects/00_a.obj').function('_fix_twice')
        relocation_offset = section['relocations'][0]['offset']

        def fault_at(offset):
            def check(row, plan, symbols, by_object, image, original):
                if row['id'] != selected['id']:
                    return real_check(row, plan, symbols, by_object, image, original)
                real_read = image.read_rva

                def read(rva, size):
                    data = bytearray(real_read(rva, size))
                    address = int(selected['rva'], 16) + offset
                    if rva <= address < rva + size:
                        data[address - rva] ^= 1
                    return bytes(data)

                with patch.object(image, 'read_rva', side_effect=read):
                    return real_check(row, plan, symbols, by_object, image, original)
            return check

        for label, offset in (('code byte', 0), ('relocation target', relocation_offset)):
            with self.subTest(control=label), patch.object(linked, 'check_row', side_effect=fault_at(offset)):
                verified, _, failures, _ = verify()
                self.assertEqual(verified, set())
                self.assertIn(selected['id'], failures)

        # Same raw-equal build, forged defining identity: the existing gate must
        # reject an anchor whose symbol is attributed to another source object.
        def wrong_identity(row, plan, symbols, by_object, image, original):
            if row['id'] == selected['id']:
                symbols = copy.deepcopy(symbols)
                symbols[row['symbol']]['object'] = '01_b.obj'
            return real_check(row, plan, symbols, by_object, image, original)

        with patch.object(linked, 'check_row', side_effect=wrong_identity):
            verified, _, failures, _ = verify()
            self.assertEqual(verified, set())
            self.assertIn(selected['id'], failures)

        # A stale function proof is not an unrelated-image provenance drift.
        state['functions'][next(i for i, row in enumerate(state['functions'])
                                if row['id'] == selected['id'])]['proof']['function_bytes_sha256'] = '0' * 64
        linked.STATE.write_text(json.dumps(state), encoding='utf-8')
        verified, _, failures, _ = verify()
        self.assertEqual(verified, set())
        self.assertIn(selected['id'], failures)


class GroupLinkedSoundnessTests(unittest.TestCase):
    def setUp(self):
        # Explicit synthetic anchor context isolates existing native replay
        # controls; ProofLocalWitnessTests exercise production selection itself.
        real_verify = gl.verify_group
        self.real_verify_group = real_verify
        def focused(group, evidence, ledger, units, result, anchors, predecessors, fingerprint,
                    predecessor_certificates=(), accepted_anchor_failures=None):
            evidence.binding_witnesses = {r['id']: dict(symbols={}) for r in ledger
                                         if r['status'] == 'FUNCTION_MATCH_RELOCATED'}
            evidence.witness_units = units
            evidence.strict_verified_ids, evidence.strict_verification_errors = set(), {}
            closure = gl.proof_reference_closure(group, evidence, ledger, predecessors)
            with patch.object(gl, 'proof_local_anchors', return_value=(
                    evidence, result, anchors, accepted_anchor_failures or {}, closure)):
                return real_verify(group, evidence, ledger, units, result, anchors, predecessors, fingerprint,
                                   predecessor_certificates, accepted_anchor_failures)
        self.addCleanup(patch.stopall)
        patch.object(gl, 'verify_group', side_effect=focused).start()

    @classmethod
    def setUpClass(cls):
        cls.build_root = ROOT / 'work' / 'a4' / 'test_inputs'
        cls.build_root.mkdir(parents=True, exist_ok=True)
        cls.source_path = ROOT / SOURCE
        cls.source_path.write_text(
            'int a=1; int gap=9; int b=2;\n'
            'int sum(void){return a+b;}\n'
            'extern void ext(void); void caller(void){ext();}\n'
            'extern void missing(void); void target(void){missing();}\n'
            'void badcaller(void){target();} void leaf(void){}\n'
            'void (*p)(void)=leaf; void datacaller(void){p();}\n'
            'int table[2]={0,0}; int tablecaller(void){return table[0];}\n'
            'typedef void (__stdcall *FN)(unsigned long,unsigned long);\n'
            '__declspec(dllimport) void __stdcall Sleep(unsigned long,unsigned long);\n'
            'FN get_sleep(void){return Sleep;}\n', encoding='ascii')
        scratch = ROOT / 'work' / 'a4' / 'soundness_compiler'
        old_root, old_consistency_root = match.ROOT, c.ROOT
        match.ROOT = CompileRoot(ROOT, scratch)
        c.ROOT = ROOT
        cls.compiler_calls = 0
        old_run = match.subprocess.run

        def count_run(*args, **kwargs):
            cls.compiler_calls += 1
            return old_run(*args, **kwargs)

        match.subprocess.run = count_run
        try:
            cls.unit = c.compile_unit(SOURCE, list(FLAGS))
        finally:
            match.subprocess.run = old_run
            match.ROOT, c.ROOT = old_root, old_consistency_root
        if not isinstance(cls.unit, c.Unit):
            raise RuntimeError('soundness fixture compile failed: ' + str(cls.unit))
        cls.definitions = gl._group_linked_unit_definitions(MODULE, SOURCE, FLAGS, cls.unit)
        cls.decoder = cls.make_decoder()

    @staticmethod
    def make_decoder():
        import capstone
        decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        decoder.detail = True
        return decoder

    def row_case(self, symbol, rva=0x1000, targets=None, row_id=None, status='CODEGEN_SIMILAR'):
        image = Image()
        image.put_code(self.unit, symbol, rva, targets or {})
        section = self.unit.coff.function(symbol)
        rid = row_id or symbol.lstrip('_')
        row = dict(id=rid, symbol=symbol, source=SOURCE, flags=list(FLAGS), target=MODULE,
                   rva=hex(rva), size=len(section['data']), status=status)
        data = c.collect_row(row, self.unit, image, self.decoder)
        self.assertIn('refs', data, data)
        own_symbol = self.unit.unique(symbol)
        data.update(own=c.key_of(MODULE, SOURCE, FLAGS, own_symbol), accepted=status in c.ACCEPTED)
        evidence = c.Evidence({MODULE: image})
        evidence.rows[rid] = data
        evidence.functions[data['own']].append((rva, rid, True))
        evidence.starts[MODULE, rva] = rid
        evidence.definitions.update(self.definitions)
        group = dict(module=MODULE, members=[rid], data_keys=[], cyclic=False,
                     group_id=gl.group_id(MODULE, [rid], []))
        units = {(SOURCE, FLAGS): self.unit}
        return row, data, evidence, group, units, image

    def add_function_row(self, evidence, ledger, symbol, rva, rid, status='FUNCTION_MATCH'):
        section = self.unit.coff.function(symbol)
        row = dict(id=rid, symbol=symbol, source=SOURCE, flags=list(FLAGS), target=MODULE,
                   rva=hex(rva), size=len(section['data']), status=status,
                   target_sha256='0' * 64,
                   proof={'source_sha256': '0' * 64})
        image = evidence.images[MODULE]
        data = c.collect_row(row, self.unit, image, self.decoder)
        self.assertIn('refs', data, data)
        key = c.key_of(MODULE, SOURCE, FLAGS, self.unit.unique(symbol))
        data.update(own=key, accepted=True)
        evidence.rows[rid] = data
        evidence.functions[key].append((rva, rid, True))
        evidence.starts[MODULE, rva] = rid
        ledger.append(row)
        return key

    def proof(self, row, evidence, group, units, ledger, accepted_functions=None,
              group_anchors=None, consistency_result=None, accepted_anchor_failures=None):
        result = consistency_result or c.evaluate(evidence)
        return gl.verify_group(group, evidence, ledger, units, result,
                               accepted_functions or {}, group_anchors or {}, 'fresh',
                               accepted_anchor_failures=accepted_anchor_failures)

    def setup_sum(self, second_rva):
        symbol_a, symbol_b = self.unit.unique('_a'), self.unit.unique('_b')
        self.assertEqual(symbol_a['section'], symbol_b['section'])
        offset_a, offset_b = symbol_a['value'], symbol_b['value']
        base_a, rva_a, rva_b = 0x3000, 0x3000, second_rva
        image = Image()
        image.put_code(self.unit, '_sum', 0x1000, {'_a': rva_a, '_b': rva_b})
        key_a = c.key_of(MODULE, SOURCE, FLAGS, symbol_a)
        key_b = c.key_of(MODULE, SOURCE, FLAGS, symbol_b)
        image.put_data_symbol(key_a, self.definitions[key_a][0], rva_a)
        image.put_data_symbol(key_b, self.definitions[key_b][0], rva_b)
        row, data = self.make_row_with_image('_sum', 0x1000, image)
        evidence = c.Evidence({MODULE: image})
        own = c.key_of(MODULE, SOURCE, FLAGS, self.unit.unique('_sum'))
        data.update(own=own, accepted=False)
        evidence.rows[row['id']] = data
        evidence.functions[own].append((0x1000, row['id'], True))
        evidence.starts[MODULE, 0x1000] = row['id']
        evidence.definitions.update(self.definitions)
        evidence.anchors = {
            key_a: dict(rva=rva_a, size=self.definitions[key_a][0]['size'], kind='data', alias_of=None),
            key_b: dict(rva=rva_b, size=self.definitions[key_b][0]['size'], kind='data', alias_of=None)}
        group = dict(module=MODULE, members=[row['id']], data_keys=[], cyclic=False,
                     group_id=gl.group_id(MODULE, [row['id']], []))
        return row, evidence, group, {(SOURCE, FLAGS): self.unit}, [row], offset_a, offset_b

    def make_row_with_image(self, symbol, rva, image):
        section = self.unit.coff.function(symbol)
        rid = symbol.lstrip('_')
        row = dict(id=rid, symbol=symbol, source=SOURCE, flags=list(FLAGS), target=MODULE,
                   rva=hex(rva), size=len(section['data']), status='CODEGEN_SIMILAR')
        data = c.collect_row(row, self.unit, image, self.decoder)
        self.assertIn('refs', data, data)
        return row, data

    def test_incompatible_data_symbols_in_one_coff_contribution_refuse_but_valid_offsets_pass(self):
        _, bad_evidence, bad_group, bad_units, bad_ledger, off_a, off_b = self.setup_sum(0x3010)
        self.assertNotEqual(0x3010 - 0x3000, off_b - off_a)
        bad_result = c.evaluate(bad_evidence)
        with self.assertRaisesRegex(gl.Refusal, 'inconsistent COFF data contribution base'):
            gl.verify_group(bad_group, bad_evidence, bad_ledger, bad_units, bad_result, {}, {}, 'fresh')

        valid_rva_b = 0x3000 + (off_b - off_a)
        _, good_evidence, good_group, good_units, good_ledger, _, _ = self.setup_sum(valid_rva_b)
        proof = gl.verify_group(good_group, good_evidence, good_ledger, good_units,
                                 c.evaluate(good_evidence), {}, {}, 'fresh')
        self.assertEqual(proof['code'][0]['native_sha256'], proof['code'][0]['candidate_sha256'])

    def test_wrong_accepted_data_identity_rejects_unchanged_instructions(self):
        delta = self.unit.unique('_b')['value'] - self.unit.unique('_a')['value']
        row, evidence, group, units, ledger, _, _ = self.setup_sum(0x3000 + delta)
        self.proof(row, evidence, group, units, ledger)
        key = c.key_of(MODULE, SOURCE, FLAGS, self.unit.unique('_a'))
        # Leave native instructions, candidate and payload intact; move only the
        # accepted identity of _a to the neighbouring, different object.
        evidence.anchors[key]['rva'] += 4
        with self.assertRaises(gl.Refusal):
            self.proof(row, evidence, group, units, ledger)

    def test_certificate_exports_only_the_complete_rederived_payload(self):
        row, data, evidence, group, units, _ = self.row_case('_leaf')
        ledger = [row]
        evidence.rows[row['id']] = data
        result = c.evaluate(evidence)
        proof = gl.verify_group(group, evidence, ledger, units, result, {}, {}, 'fresh')
        pristine = gl._certificate_from_proof(proof, {})
        groups_by_id = {group['group_id']: group}
        mutations = [
            ('key', lambda cert: cert['members'][0].__setitem__('key', '[]')),
            ('rva', lambda cert: cert['members'][0].__setitem__('rva', cert['members'][0]['rva'] + 0x100)),
            ('size', lambda cert: cert['members'][0].__setitem__('size', cert['members'][0]['size'] + 1)),
            ('symbol', lambda cert: cert['members'][0].__setitem__('symbol', '_invented')),
            ('anchor_data', lambda cert: cert['anchor_data'].append(dict(key='[]', rva=0x3000, size=4))),
            ('selected_closure', lambda cert: cert['reference_closure']['selected_pending_rows'].append('invented')),
            ('witness_inputs', lambda cert: cert['reference_closure']['witnesses'].append({'record_sha256': '0' * 64})),
            ('closure_fingerprint', lambda cert: cert['reference_closure'].__setitem__('sha256', '0' * 64)),
            ('policy', lambda cert: cert.__setitem__('witness_policy', 'old-policy')),
        ]
        self.assertTrue(gl._independently_verify_old(pristine, {}, groups_by_id, evidence,
                                                     ledger, units, result, {}, 'fresh'))
        for label, mutate in mutations:
            with self.subTest(field=label):
                forged = copy.deepcopy(pristine)
                mutate(forged)
                forged = gl.seal_certificate(forged)
                self.assertTrue(gl.certificate_hash_valid(forged))
                self.assertFalse(gl._independently_verify_old(forged, {}, groups_by_id,
                                                               evidence, ledger, units,
                                                               result, {}, 'fresh'))
                with self.assertRaisesRegex(gl.Refusal, 'independent re-verification failed|hash/schema'):
                    gl.verify_certificate_dag([forged], 'fresh', lambda cert, known:
                                              gl._independently_verify_old(
                                                  cert, known, groups_by_id, evidence, ledger,
                                                  units, result, {}, 'fresh'))

    def test_fresh_witness_owner_rows_are_hashed_and_independently_reverified(self):
        second = 0x3000 + (self.unit.unique('_b')['value'] - self.unit.unique('_a')['value'])
        _, evidence, group, units, ledger, _, _ = self.setup_sum(second)
        evidence.images[MODULE].put_code(self.unit, '_leaf', 0x1100, {})
        self.add_function_row(evidence, ledger, '_leaf', 0x1100, 'owner', 'FUNCTION_MATCH_RELOCATED')
        evidence.binding_witnesses = {'owner': dict(symbols={
            name: dict(kind='data', rva=rva, size=4)
            for name, rva in [('_a', 0x3000), ('_b', second)]})}
        evidence.witness_units = units
        evidence.strict_verified_ids, evidence.strict_verification_errors = {'owner'}, {}
        result = c.evaluate(evidence)
        with patch.object(gl, 'verify_group', side_effect=self.real_verify_group):
            proof = gl.verify_group(group, evidence, ledger, units, result, {}, {}, 'fresh')
            self.assertEqual(proof['strict_verified_witness_owner_rows'], ['owner'])
            certificate = gl._certificate_from_proof(proof, {})
            args = ({group['group_id']: group}, evidence, ledger, units, result, {}, 'fresh')
            self.assertTrue(gl._independently_verify_old(certificate, {}, *args))
            for owners in (None, [], ['invented'], ['owner', 'invented']):
                with self.subTest(owners=owners):
                    forged = copy.deepcopy(certificate)
                    if owners is None:
                        del forged['proof']['strict_verified_witness_owner_rows']
                    else:
                        forged['proof']['strict_verified_witness_owner_rows'] = owners
                    forged['proof'].pop('proof_sha256')
                    forged['proof']['proof_sha256'] = gl.digest(gl.canonical(forged['proof']))
                    forged['proof_sha256'] = forged['proof']['proof_sha256']
                    forged = gl.seal_certificate(forged)
                    self.assertTrue(gl.certificate_hash_valid(forged))
                    self.assertFalse(gl._independently_verify_old(forged, {}, *args))
            for malformed in (None, [], 'not a proof object'):
                forged = copy.deepcopy(certificate)
                forged['proof'] = malformed
                self.assertFalse(gl._independently_verify_old(gl.seal_certificate(forged), {}, *args))
            evidence.strict_verified_ids.clear()
            self.assertFalse(gl._independently_verify_old(certificate, {}, *args))

    def test_function_binding_pin_does_not_anchor_unaccepted_implementation(self):
        row, _, evidence, group, units, image = self.row_case('_caller', targets={'_ext': 0x1100})
        key = (MODULE, '_ext')
        evidence.anchors[key] = dict(rva=0x1100, size=0, kind='function', alias_of=None)
        with self.assertRaisesRegex(gl.Refusal, 'unanchored external function'):
            self.proof(row, evidence, group, units, [row])

    def test_failing_accepted_anchor_is_removed_from_closure(self):
        row, _, evidence, group, units, image = self.row_case('_badcaller', targets={'_target': 0x1100})
        ledger = [row]
        image.put_code(self.unit, '_target', 0x1100, {'_missing': 0x1180})
        target_key = self.add_function_row(evidence, ledger, '_target', 0x1100, 'accepted_bad',
                                           status='FUNCTION_MATCH_RELOCATED')
        evidence.rows['accepted_bad']['refs'][0]['base'] = 0x1180
        evidence.rows['accepted_bad']['refs'][0]['key'] = (MODULE, '_missing')
        consistency_result = c.evaluate(evidence)
        self.assertIn('accepted_bad', consistency_result['accepted_failing'])
        anchors, failures = gl.accepted_anchor_closure(evidence, ledger, {'accepted_bad'},
                                                       consistency_result)
        with self.assertRaisesRegex(gl.Refusal, 'accepted anchor closure cannot be verified fresh'):
            gl.verify_group(group, evidence, ledger, units, consistency_result,
                            anchors, {}, 'fresh', accepted_anchor_failures=failures)
        self.assertNotIn(target_key, anchors)
        self.assertIn(target_key, failures)

    def test_strict_match_verifier_rejects_stale_source_hash(self):
        row = dict(id='stale-source', source=SOURCE, flags=list(FLAGS), target='unused.dll',
                   target_sha256='0' * 64, rva='0x1000', size=5, symbol='_leaf',
                   status='FUNCTION_MATCH', proof={'source_sha256': '0' * 64})
        with self.assertRaisesRegex(ValueError, 'Canonical source differs from accepted proof'):
            match.verify_rows([row])

    def test_strict_anchor_path_matches_match_verify_and_rejects_changed_include(self):
        ledger = json.loads((ROOT / 'recovery.json').read_text(encoding='utf-8'))['functions']
        row = next(item for item in ledger if item['id'] == 'eng1.02400')
        self.assertEqual(row['status'], 'FUNCTION_MATCH_RELOCATED')
        original_match_root = match.ROOT
        verified, calls, failures = gl.verify_accepted_anchor_rows([row])
        self.assertIs(match.ROOT, original_match_root)
        self.assertIn(row['id'], verified)
        self.assertGreater(calls, 0)
        self.assertEqual(failures, {})

        with tempfile.TemporaryDirectory(prefix='changed-include-', dir=ROOT / 'work' / 'a4') as directory:
            include_dir = Path(directory).resolve()
            changed_header = include_dir / 'string.h'
            changed_header.write_text('/* changed include for strict-anchor regression */\n',
                                      encoding='ascii')
            changed = copy.deepcopy(row)
            changed['flags'] = ['/I' + str(include_dir), *row['flags']]
            context = match.compile_inputs(ROOT / row['source'], changed['flags'], match.DEFAULT_TOOLCHAIN)
            self.assertIn(changed_header, context)
            changed_verified, _, changed_failures = gl.verify_accepted_anchor_rows([changed])
            self.assertNotIn(row['id'], changed_verified)
            self.assertRegex(changed_failures[row['id']], 'Accepted compiler input changed')

    def test_freshness_snapshot_covers_target_evidence_and_verifier_code(self):
        root = ROOT / 'work' / 'a4' / 'snapshot_fixture'
        (root / 'scripts').mkdir(parents=True, exist_ok=True)
        (root / 'evidence').mkdir(exist_ok=True)
        (root / 'toolchains').mkdir(exist_ok=True)
        (root / 'toolchains' / 'manifest.json').write_bytes((ROOT / 'toolchains' / 'manifest.json').read_bytes())
        (root / 'source.c').write_text('int x;\n', encoding='ascii')
        module = root / 'module.bin'
        module.write_bytes(b'pinned image')
        native_evidence = root / 'evidence' / 'anchor.txt'
        native_evidence.write_text('reviewed original evidence\n', encoding='ascii')
        (root / 'scripts' / 'pe.py').write_text('# original parser\n', encoding='ascii')
        binding_path = root / 'evidence' / 'binding.json'
        record = dict(schema=1, evidence_files={'evidence/anchor.txt': gl.file_hash(native_evidence)},
                      functions={'anchor': {'symbols': {}}})
        binding_path.write_text(json.dumps(record, sort_keys=True), encoding='utf-8')
        ledger = [dict(id='anchor', source='source.c', flags=[], target='module.bin',
                       target_sha256=gl.file_hash(module), status='FUNCTION_MATCH_RELOCATED',
                       proof={'bindings_path': 'evidence/binding.json'})]
        ledger_bytes = json.dumps({'functions': ledger}, sort_keys=True).encode()
        old_roots = gl.ROOT, c.ROOT, match.ROOT
        gl.ROOT = c.ROOT = match.ROOT = root
        try:
            before = gl._input_snapshot(ledger_bytes, ledger)
            native_evidence.write_text('replaced evidence\n', encoding='ascii')
            with self.assertRaisesRegex(gl.Refusal, 'reference-evidence closure'):
                gl._input_snapshot(ledger_bytes, ledger)
            native_evidence.write_text('reviewed original evidence\n', encoding='ascii')
            restored = gl._input_snapshot(ledger_bytes, ledger)
            self.assertEqual(before, restored)
            with patch.object(gl, 'WITNESS_POLICY', 'changed-policy'):
                changed_policy = gl._input_snapshot(ledger_bytes, ledger)
            self.assertNotEqual(before['input_fingerprint'], changed_policy['input_fingerprint'])
            (root / 'source.c').write_text('int x; int y;\n', encoding='ascii')
            changed_source = gl._input_snapshot(ledger_bytes, ledger)
            self.assertNotEqual(before['input_fingerprint'], changed_source['input_fingerprint'])
            (root / 'source.c').write_text('int x;\n', encoding='ascii')
            graph_ledger = [dict(ledger[0], rva='0x2000', size=4),
                            dict(id='member', source='source.c', flags=[], target='module.bin',
                                 target_sha256=gl.file_hash(module), status='CODEGEN_SIMILAR', rva='0x1000', size=4)]
            graph_bytes=json.dumps({'functions':graph_ledger},sort_keys=True).encode()
            graph=c.Evidence({})
            graph.binding_witnesses,graph.witness_units={'anchor':dict(symbols={})},{}
            graph.rows={'member':dict(refs=[]),'anchor':dict(refs=[])}
            graph.functions[('module.bin','_anchor')]=[(0x2000,'anchor',True)]
            groups=[dict(group_id='g',members=['member'],data_keys=[])]
            before_graph=gl._input_snapshot(graph_bytes,graph_ledger,evidence=graph,groups=groups)
            self.assertTrue(before_graph['reference_closures'])
            graph.rows['member']['refs'].append(dict(key=('module.bin','_anchor'),name='_anchor',function=True))
            after_graph=gl._input_snapshot(graph_bytes,graph_ledger,evidence=graph,groups=groups)
            self.assertNotEqual(before_graph['reference_closures'],after_graph['reference_closures'])
            self.assertNotEqual(before_graph['input_fingerprint'],after_graph['input_fingerprint'])
            (root / 'scripts' / 'pe.py').write_text('# changed native parser\n', encoding='ascii')
            changed_parser = gl._input_snapshot(ledger_bytes, ledger)
            self.assertNotEqual(before['checker'], changed_parser['checker'])
            module.write_bytes(b'replacement image')
            with self.assertRaisesRegex(gl.Refusal, 'oracle target hash mismatch'):
                gl._input_snapshot(ledger_bytes, ledger)
        finally:
            gl.ROOT, c.ROOT, match.ROOT = old_roots

    def test_import_identity_includes_stdcall_decoration_dll_and_pinned_library(self):
        image = Image()
        image.imports = {0x3080: 'Sleep'}
        image.import_identities = {0x3080: dict(dll='KERNEL32.dll', name='Sleep', ordinal=None)}
        image.put_code(self.unit, '_get_sleep', 0x1000, {'__imp__Sleep@8': 0x3080})
        row, data = self.make_row_with_image('_get_sleep', 0x1000, image)
        data.update(own=c.key_of(MODULE, SOURCE, FLAGS, self.unit.unique('_get_sleep')), accepted=False)
        evidence = c.Evidence({MODULE: image})
        evidence.rows[row['id']] = data
        evidence.functions[data['own']].append((0x1000, row['id'], True))
        evidence.definitions.update(self.definitions)
        group = dict(module=MODULE, members=[row['id']], data_keys=[], cyclic=False,
                     group_id=gl.group_id(MODULE, [row['id']], []))
        units = {(SOURCE, FLAGS): self.unit}
        _, records = gl._import_library_symbol_members('KERNEL32.dll')
        self.assertTrue(records.get('__imp__Sleep@4'))
        self.assertFalse(records.get('__imp__Sleep@8'))
        with self.assertRaisesRegex(gl.Refusal, 'COFF import identity absent from pinned import library'):
            self.proof(row, evidence, group, units, [row])
        resolved = gl._resolve_function((MODULE, '__imp__Sleep@4'), MODULE, {}, evidence, {}, {})
        self.assertEqual(resolved['rva'], 0x3080)
        self.assertEqual(resolved['authority'], 'pinned import-library COFF symbol')

    def test_initialized_data_rejects_high_fixup_where_dir32_requires_highlow(self):
        p_key = c.key_of(MODULE, SOURCE, FLAGS, self.unit.unique('_p'))
        definition = self.definitions[p_key][0]
        p_rva = 0x3000 + definition['offset']
        row, _, evidence, group, units, image = self.row_case('_datacaller', targets={'_p': p_rva})
        evidence.anchors[p_key] = dict(rva=p_rva, size=definition['size'], kind='data', alias_of=None)
        image.put_data_symbol(p_key, definition, p_rva)
        image.fixup_types[p_rva] = 1  # Native HIGH at a DIR32 field.
        image.highlow.discard(p_rva)
        target_key = c.key_of(MODULE, SOURCE, FLAGS, self.unit.unique('_leaf'))
        accepted = {target_key: dict(rva=0x1100, size=8, kind='function', authority='accepted strict row')}
        evidence.anchors[target_key] = dict(rva=0x1100, size=0, kind='function', alias_of=None)
        with self.assertRaisesRegex(gl.Refusal, 'payload fixup relocation kind differs'):
            self.proof(row, evidence, group, units, [row], accepted_functions=accepted)

    def test_overlap_guard_refuses_at_the_named_group_data_site_with_valid_native_fixups(self):
        key = c.key_of(MODULE, SOURCE, FLAGS, self.unit.unique('_table'))
        original = self.definitions[key][0]
        offset, size, section_size = (original['offset'], original['size'], original['contribution_size'])
        anchor_rva = 0x3000 + offset
        row, _, evidence, group, units, image = self.row_case('_tablecaller', targets={'_table': anchor_rva})
        definition = dict(size=8, payload=b'\0' * 8,
                          refs=[dict(offset=0, name='_target', key=(MODULE, '_target'), function=True),
                                dict(offset=2, name='_target', key=(MODULE, '_target'), function=True)],
                          contribution=original['contribution'], offset=offset,
                          contribution_size=section_size)
        evidence.definitions[key] = [definition]
        evidence.anchors[key] = dict(rva=anchor_rva, size=8, kind='data', alias_of=None)
        image.data[anchor_rva:anchor_rva + 8] = b'\0' * 8
        image._add_fixup(anchor_rva, c.HIGHLOW)
        image._add_fixup(anchor_rva + 2, c.HIGHLOW)
        accepted = {c.key_of(MODULE, SOURCE, FLAGS, self.unit.unique('_target')):
                    dict(rva=0x1100, size=8, kind='function', authority='accepted strict row')}
        evidence.anchors[(MODULE, '_target')] = dict(rva=0x1100, size=0, kind='function', alias_of=None)
        result = c.evaluate(evidence)
        with self.assertRaisesRegex(gl.Refusal, '^fixup overlap in data definition$'):
            gl.verify_group(group, evidence, [row], units, result, accepted, {}, 'fresh')



class ProofLocalWitnessTests(unittest.TestCase):
    """The real selection/pruning path, with narrow graph fixtures for cycles."""

    def fixture(self):
        evidence = c.Evidence({})
        ledger = [dict(id=rid, symbol='_' + rid, target='M.DLL', source='unit.c', flags=[],
                       rva=hex(at), size=16, status=status)
                  for rid, at, status in [('a', 0x1000, 'CODEGEN_SIMILAR'),
                                         ('b', 0x1100, 'CODEGEN_SIMILAR'),
                                         ('x', 0x2000, 'FUNCTION_MATCH_RELOCATED'),
                                         ('y', 0x2100, 'FUNCTION_MATCH_RELOCATED')]]
        for row in ledger:
            evidence.functions[('M.DLL', row['symbol'])].append((int(row['rva'], 0), row['id'], True))
            evidence.rows[row['id']] = dict(refs=[])
        evidence.rows['a']['refs'] = [self.ref('_x', True)]
        evidence.rows['x']['refs'] = [self.ref('_cell')]
        record = dict(kind='bss', rva=0x5000, size=4,
                      identity=dict(rva=0x1100, size=5, operand=1, sha256='1' * 64))
        evidence.binding_witnesses = {'x': dict(symbols={'_cell': record}), 'y': dict(symbols={})}
        evidence.anchors[('M.DLL', '_cell')] = dict(rva=0x5000, size=4, kind='data')
        unit = SimpleNamespace(unique=lambda name: dict(name=name, storage=c.EXTERNAL, type=0, section=0, value=4))
        units = {('unit.c', ()): unit}
        evidence.witness_units = units
        evidence.strict_verified_ids, evidence.strict_verification_errors = {'x', 'y'}, {}
        evidence.proof_local_cache = {}
        group = dict(group_id='g', members=['a'], data_keys=[])
        return evidence, ledger, units, group

    @staticmethod
    def ref(name, function=False):
        return dict(key=('M.DLL', name), name=name, function=function)

    def selected(self, e, ledger, group, predecessors=None):
        return gl.proof_reference_closure(group, e, ledger, predecessors)

    def prune(self, e, ledger, units, closure):
        gl.prune_dependent_binding_anchors(e, ledger, units, closure['selected_pending_rows'])
        return e.scope['independence_failed_rows']

    def test_outside_closure_pending_witness_remains_an_anchor(self):
        e, ledger, units, group = self.fixture()
        closure = self.selected(e, ledger, group)
        self.assertEqual(closure['selected_pending_rows'], ['a'])
        self.assertNotIn('x', self.prune(e, ledger, units, closure))
        self.assertIn(('M.DLL', '_cell'), e.anchors)

    def test_two_caller_witness_cycle_is_refused(self):
        e, ledger, units, group = self.fixture()
        e.rows['b']['refs'] = [self.ref('_y', True)]
        e.rows['y']['refs'] = [self.ref('_other')]
        record = copy.deepcopy(e.binding_witnesses['x']['symbols']['_cell'])
        record['identity']['rva'] = 0x1000
        e.binding_witnesses['y']['symbols']['_other'] = record
        closure = self.selected(e, ledger, group)
        self.assertEqual(closure['selected_pending_rows'], ['a', 'b'])
        self.assertIn('x', self.prune(e, ledger, units, closure))

    def test_transitive_pending_dependency_witness_is_refused(self):
        e, ledger, units, group = self.fixture()
        e.rows['a']['refs'] = [self.ref('_b', True)]
        e.rows['b']['refs'] = [self.ref('_x', True)]
        closure = self.selected(e, ledger, group)
        self.assertEqual(closure['selected_pending_rows'], ['a', 'b'])
        self.assertIn('x', self.prune(e, ledger, units, closure))

    def test_indirect_witness_cycle_through_call_and_pointer_payload(self):
        for payload in (False, True):
            with self.subTest(payload=payload):
                e, ledger, units, group = self.fixture()
                e.rows['b']['refs'] = [self.ref('_a', True)]
                e.rows['x']['refs'] = [self.ref('_table') if payload else self.ref('_y', True)]
                if payload:
                    e.definitions[('M.DLL', '_table')] = [dict(refs=[self.ref('_y', True)])]
                e.rows['y']['refs'] = [self.ref('_cell')]
                e.binding_witnesses['y'] = e.binding_witnesses.pop('x')
                e.binding_witnesses['x'] = dict(symbols={})
                closure = self.selected(e, ledger, group)
                self.assertIn('b', closure['witness_cycle_rows'])
                self.assertIn('y', self.prune(e, ledger, units, closure))

    def test_predecessor_certificate_closure_excludes_its_pending_witness(self):
        e, ledger, units, group = self.fixture()
        predecessor = self.selected(e, ledger, dict(members=['b'], data_keys=[]))
        anchors = {('M.DLL', '_x'): dict(predecessor='prior', reference_closure=predecessor)}
        closure = self.selected(e, ledger, group, anchors)
        self.assertIn('b', closure['selected_pending_rows'])
        self.assertIn('prior', closure['predecessors'])
        self.assertIn('x', self.prune(e, ledger, units, closure))
        del e.reference_closure_inventory
        anchors[('M.DLL', '_x')]['reference_closure']['rows'] = []
        with self.assertRaisesRegex(gl.Refusal, 'changed witness closure'):
            self.selected(e, ledger, group, anchors)

    def test_transitive_predecessor_is_listed_so_reverification_rederives_the_same_closure(self):
        # Chain: group G uses key _x of predecessor B; B's closure reaches key _y of predecessor A, which G's own
        # references never name. Generation sees every run anchor; independent re-verification only the anchors of
        # the listed certificates. Listing only the direct predecessor made the two closures (and proof hashes) differ.
        e, ledger, units, group = self.fixture()
        a_closure = self.selected(e, ledger, dict(members=['b'], data_keys=[]))
        b_closure = dict(a_closure, rows=['b'], data_keys=[gl.key_text(('M.DLL', '_y'))], predecessors={'A': 'x'})
        b_closure['sha256'] = gl.digest(gl.canonical({k: v for k, v in b_closure.items() if k != 'sha256'}))
        run_anchors = {('M.DLL', '_x'): dict(predecessor='B', reference_closure=b_closure),
                       ('M.DLL', '_y'): dict(predecessor='A', reference_closure=a_closure)}
        generated = self.selected(e, ledger, group, run_anchors)
        reverified = self.selected(e, ledger, group, {k: v for k, v in run_anchors.items() if v['predecessor'] == 'B'})
        self.assertEqual(sorted(generated['predecessors']), ['A', 'B'])
        self.assertNotEqual(generated, reverified)   # the hazard: direct-only anchors re-derive a different closure
        self.assertEqual(gl._proof_predecessors(['B'], generated), ['A', 'B'])
        self.assertEqual(gl._proof_predecessors([], dict(predecessors={})), [])

    def test_predecessor_cannot_launder_witness_valid_only_for_its_own_selection(self):
        e, ledger, units, group = self.fixture()
        # Prior proof for b can borrow x: its native witness is in a, outside b.
        e.rows['b']['refs'] = [self.ref('_x', True)]
        e.binding_witnesses['x']['symbols']['_cell']['identity']['rva'] = 0x1000
        prior = self.selected(e, ledger, dict(members=['b'], data_keys=[]))
        self.assertEqual(prior['selected_pending_rows'], ['b'])
        # Consumer a borrows b. The SAME witness is now inside consumer a.
        e.rows['a']['refs'] = [self.ref('_b', True)]
        del e.reference_closure_inventory
        e.proof_local_cache = {}
        e.strict_verified_ids = {'x', 'y'}
        e.strict_verification_errors = {}
        anchor = {('M.DLL', '_b'): dict(predecessor='prior-b', reference_closure=prior)}
        empty_result = dict(accepted_failing=[], accepted_disagreement=[])
        with patch.object(c, 'evaluate', return_value=empty_result):
            with self.assertRaisesRegex(gl.Refusal, 'non-independent witness in consumer closure'):
                gl.proof_local_anchors(group, e, ledger, units, anchor)

    def test_policy_and_reference_closure_changes_invalidate_certificates(self):
        e, ledger, _, group = self.fixture()
        original = self.selected(e, ledger, group)
        e.rows['a']['refs'].append(self.ref('_b', True))
        self.assertNotEqual(original['sha256'], self.selected(e, ledger, group)['sha256'])
        from tests.test_group_linked import cert
        parent = cert('parent')
        parent['witness_policy'] = 'old-policy'
        parent = gl.seal_certificate(parent)
        with self.assertRaisesRegex(gl.Refusal, 'hash/schema'):
            gl.verify_certificate_dag([parent], 'fresh', lambda *_: True)

    def test_minimum_extent_is_not_promoted_by_local_selection(self):
        e, ledger, units, group = self.fixture()
        e.binding_witnesses['x']['symbols']['_cell'] = dict(
            kind='data', data_profile='file-data-owner-v1',
            file_data=dict(extent_claim='minimum', anchor=dict(rva=0x1100, size=5)))
        closure = self.selected(e, ledger, group)
        failed = self.prune(e, ledger, units, closure)
        self.assertIn('minimum native extent', failed['x'])
        self.assertNotIn(('M.DLL', '_cell'), e.anchors)


    def test_base_then_scoped_preserves_minimum_and_unsupported_transitive_exclusions(self):
        for malformed in (False, True):
            with self.subTest(unsupported=malformed):
                e, ledger, units, group = self.fixture()
                if malformed:
                    e.binding_witnesses['x']['symbols']['_cell']['identity'] = {}
                else:
                    e.binding_witnesses['x']['symbols']['_cell'] = dict(kind='data',
                        data_profile='file-data-owner-v1', file_data=dict(extent_claim='minimum',
                            anchor=dict(rva=0x1100, size=5)))
                for rid, at, refs in [('z', 0x2200, [self.ref('_cell')]),
                                      ('w', 0x2300, [self.ref('_z', True)])]:
                    ledger.append(dict(id=rid, symbol='_'+rid, target='M.DLL', source='unit.c',
                                       flags=[], rva=hex(at), size=16, status='FUNCTION_MATCH'))
                    e.rows[rid] = dict(refs=refs)
                    e.functions[('M.DLL', '_'+rid)].append((at, rid, True))
                e.rows['a']['refs'] = [self.ref('_w', True)]
                e.strict_verified_ids.update({'w','z'})
                gl.prune_dependent_binding_anchors(e, ledger, units)
                self.assertEqual(set(e.scope['independence_failed_rows']), {'x','z','w'})
                with patch.object(c, 'evaluate', return_value=dict(accepted_failing=[], accepted_disagreement=[])):
                    scoped, _, anchors, _, _ = gl.proof_local_anchors(group, e, ledger, units, {})
                self.assertTrue({'x','z','w'} <= set(scoped.scope['independence_failed_rows']))
                self.assertNotIn(('M.DLL','_w'), anchors)
                self.assertIn(gl.key_text(('M.DLL','_cell')), scoped.scope['excluded_binding_anchors'])

    def test_unverified_data_witness_owner_refuses_and_is_required_for_fresh_verification(self):
        e, ledger, units, group = self.fixture()
        e.rows['a']['refs'] = [self.ref('_cell')]
        e.strict_verified_ids.remove('x')
        self.assertIn('x', {r['id'] for r in gl.required_accepted_anchor_rows(e, ledger)})
        with self.assertRaisesRegex(gl.Refusal, 'owner not freshly strict-verified: x'):
            gl.proof_local_anchors(group, e, ledger, units, {})

    def test_pure_data_cycle_keeps_owner_witness_without_collected_or_originally_named_ref(self):
        for absent in (True, False):
            with self.subTest(owner_absent=absent):
                e, ledger, units, group = self.fixture()
                e.rows['a']['refs'] = [self.ref('_cell')]
                e.rows['b']['refs'] = [self.ref('_other')]
                other = copy.deepcopy(e.binding_witnesses['x']['symbols']['_cell'])
                other['identity']['rva'] = 0x1000
                e.binding_witnesses['y']['symbols']['_other'] = other
                e.anchors[('M.DLL','_other')] = dict(rva=0x5000,size=4,kind='data')
                if absent:
                    del e.rows['x']
                    del e.rows['y']
                else:
                    e.rows['x']['refs'] = [self.ref('_member_rewritten_owner')]
                    e.rows['y']['refs'] = [self.ref('_other_rewritten_owner')]
                closure = self.selected(e, ledger, group)
                self.assertEqual(closure['selected_pending_rows'], ['a','b'])
                self.assertTrue(any(w['row']=='x' and w['data_key']==gl.key_text(('M.DLL','_cell'))
                                    for w in closure['witnesses']))
                self.assertTrue({'x','y'} <= set(self.prune(e, ledger, units, closure)))

    def test_unresolved_record_refuses_only_dependent_proofs_and_propagates(self):
        e, ledger, _, group = self.fixture()
        e.anchors.clear()  # A failed COFF resolution need not have collected any anchor.
        units = {('unit.c', ()): c.Unit(SimpleNamespace(symbols={}, sections=[]))}
        e.witness_units = units
        for rid, refs in [('z', [self.ref('_cell')]), ('w', [self.ref('_z', True)])]:
            ledger.append(dict(id=rid, symbol='_'+rid, target='M.DLL', source='unit.c',
                               flags=[], rva='0x2200', size=16, status='FUNCTION_MATCH'))
            e.rows[rid] = dict(refs=refs)
            e.functions[('M.DLL','_'+rid)].append((0x2200, rid, True))
        e.rows['a']['refs'] = [self.ref('_w', True)]
        e.strict_verified_ids.update({'w','z'})
        gl.prune_dependent_binding_anchors(e, ledger, units)
        self.assertTrue({'x','z','w'} <= set(e.scope['independence_failed_rows']))
        self.assertNotIn(('M.DLL','_cell'), e.anchors)
        self.assertIn(gl.key_text(('M.DLL','_cell')), e.scope['excluded_binding_anchors'])
        closure = self.selected(e, ledger, group)  # inventory itself must not abort
        self.assertTrue(any(w.get('resolution_error') for w in closure['witnesses']))
        with self.assertRaisesRegex(gl.Refusal, 'binding key unresolved: x: _cell'):
            gl.proof_local_anchors(group, e, ledger, units, {})
        e.rows['a']['refs'] = [self.ref('_cell')]
        with self.assertRaisesRegex(gl.Refusal, 'binding key unresolved: x: _cell'):
            gl.proof_local_anchors(group, e, ledger, units, {})
        unrelated = dict(group_id='unrelated', members=['b'], data_keys=[])
        with patch.object(c, 'evaluate', return_value=dict(accepted_failing=[], accepted_disagreement=[])):
            _, _, anchors, _, closure = gl.proof_local_anchors(unrelated, e, ledger, units, {})
        self.assertEqual(closure['witnesses'], [])
        self.assertNotIn(('M.DLL','_w'), anchors)

    def test_missing_preparation_or_strict_context_refuses_without_caching_empty_inventory(self):
        e, ledger, units, group = self.fixture()
        bindings = e.binding_witnesses
        del e.binding_witnesses
        with self.assertRaisesRegex(gl.Refusal, 'witnesses and COFF units are not prepared'):
            self.selected(e, ledger, group)
        self.assertFalse(hasattr(e, 'reference_closure_inventory'))
        e.binding_witnesses = bindings
        self.assertTrue(self.selected(e, ledger, group)['witnesses'])
        del e.strict_verified_ids
        with self.assertRaisesRegex(gl.Refusal, 'fresh strict anchor verification context required'):
            gl.verify_group(group, e, ledger, units, {}, {}, {}, 'fresh')

    def test_actual_binding_record_change_invalidates_closure_and_certificate(self):
        e, ledger, _, group = self.fixture()
        before = self.selected(e, ledger, group)
        def proof(closure):
            value=dict(group_id='g',module='M.DLL',members=[],data=[],predecessors=[],
                       input_fingerprint='fresh',witness_policy=gl.WITNESS_POLICY,reference_closure=closure)
            value['proof_sha256']=gl.digest(gl.canonical(value))
            return value
        certificate=gl._certificate_from_proof(proof(before), {})
        old_record=before['witnesses'][0]['record_sha256']
        e.binding_witnesses['x']['symbols']['_cell']['identity']['sha256']='2'*64
        after=self.selected(e, ledger, group)  # no manual cache deletion
        self.assertNotEqual(before['sha256'],after['sha256'])
        self.assertNotEqual(old_record,after['witnesses'][0]['record_sha256'])
        self.assertFalse(gl._certificate_envelope_matches_proof(certificate,proof(after),{}))

    def test_same_module_identity_for_prune_and_inventory(self):
        e, ledger, units, group = self.fixture()
        next(r for r in ledger if r['id']=='b')['target']='other/path/M.DLL'
        e.rows['a']['refs']=[self.ref('_b',True)]
        e.rows['b']['refs']=[self.ref('_x',True)]
        closure=self.selected(e,ledger,group)
        self.assertIn('b',closure['witnesses'][0]['pending_hosts'])
        self.assertIn('x',self.prune(e,ledger,units,closure))


class OriginalNativeWitnessTests(unittest.TestCase):
    """Original binaries and accepted records; no fixture stands in for native fact."""
    @classmethod
    def setUpClass(cls):
        cls.ledger = json.loads((ROOT / 'recovery.json').read_bytes())['functions']
        cls.rows = {row['id']: row for row in cls.ledger}

    def binding(self, rid):
        row = self.rows[rid]
        with gl._group_linked_sdk_key_paths():
            snapshot = match.ReferenceSnapshot(gl._original_evidence_root())
            binding, _, _ = match.reference_inputs(row['proof']['bindings_path'], row, snapshot=snapshot)
            snapshot.assert_unchanged()
        return row, binding

    def test_real_member_owner_key_pins_both_identities_and_requires_fresh_owner(self):
        row, binding = self.binding('eng1.dispatch_local_02f30')
        name = '_g_root_count_70ed2'
        record = binding['symbols'][name]
        owner, member = record['owner'], record['member']
        self.assertNotEqual(name, owner['symbol'])
        # Actual caller COFF and the existing fresh member qualification, not an
        # accept-any-name unique() stub. The caller has the legacy undefined
        # symbol; consistency's qualified interface supplies the owner key.
        unit = c.compile_unit(row['source'], row['flags'])
        self.assertIsNotNone(unit.unique(name))
        self.assertIsNone(unit.unique(owner['symbol']))
        interfaces = c.member_interfaces([row])
        layouts = {(i['source'].relative_to(ROOT).as_posix(), i['flags'], i['symbol']): i['layout']
                   for i in interfaces}
        module = Path(row['target']).name
        ref = dict(name=name, key=(module,name), base=record['rva'], addend=0, function=False)
        rewritten = c.bind_member_references(dict(refs=[ref]), unit, interfaces, module)
        key = (module, owner['symbol'])
        self.assertEqual(ref['key'], key)
        anchors, _, _, _ = c.accepted_anchors([row], lambda r,n: rewritten.get(n), member_layouts=layouts)
        self.assertIn(key, anchors)
        e = c.Evidence({})
        e.binding_witnesses = {row['id']: dict(symbols={name: record})}
        units = {(row['source'], tuple(row['flags'])): unit}
        e.witness_units = units
        e.anchors[key] = anchors[key]
        pending = dict(row, id='member-owner-pending', status='CODEGEN_SIMILAR',
                       rva=hex(record['identity']['rva']), size=record['identity']['size'])
        e.rows[pending['id']] = dict(refs=[ref])
        group = dict(group_id='member-owner', members=[pending['id']], data_keys=[])
        ledger = [row,pending]
        closure = gl.proof_reference_closure(group,e,ledger)
        witness = closure['witnesses'][0]
        self.assertEqual(witness['data_key'], gl.key_text(key))
        self.assertEqual(witness['spans'], [[record['identity']['rva'],record['identity']['size']],
                                           [member['identity']['rva'],member['identity']['size']]])
        self.assertEqual({r['id'] for r in gl.required_accepted_anchor_rows(e,ledger)}, {row['id']})
        e.strict_verified_ids, e.strict_verification_errors = set(), {}
        with self.assertRaisesRegex(gl.Refusal,'owner not freshly strict-verified'):
            gl.proof_local_anchors(group,e,ledger,units,{})
        gl.prune_dependent_binding_anchors(e,ledger,units,closure['selected_pending_rows'])
        self.assertNotIn(key,e.anchors)
        self.assertIn(row['id'],e.scope['independence_failed_rows'])

    @staticmethod
    def native_verify(pe, record, row):
        args = (pe, record['rva'], record['size'], record['identity'], int(row['rva'], 0), row['size'])
        profile = record.get('anchor_profile')
        if profile == 'cmp-test-absolute-v1':
            from zero_compare_anchor import verify_native
        elif profile == 'loader-zero-paired-v1':
            from loader_zero_paired import verify_native
        elif profile in ('fixed-i386-moffs32-v1', 'fixed-i386-regimm-v1'):
            from fixed_anchor_forms import verify_native
            return verify_native(*args, record['fixed_disp32'], profile)
        elif profile == 'fixed-i386-disp32-v1':
            from fixed_disp32 import verify_native
            return verify_native(*args, record['fixed_disp32'])
        else:
            from zero_storage import verify_native
        return verify_native(*args)

    def test_five_original_member_overlaps_and_outside_witness_positive(self):
        cases = [('eng1.41820', 'eng1.26640', '_g_kind_info'),
                 ('eng1.shared_2c180', 'eng1.engine_pool_save_arena', '_g_engine_interface'),
                 ('eng3.shared_1f830', 'eng3.slot_050', '_g_engine_interface'),
                 ('title.0c1f0', 'title.0c390', '_g_engine_interface'),
                 ('title.02b70', 'title.04470', '_g_2dfa4')]
        from pe import PE
        for member, accepted, name in cases:
            with self.subTest(member=member):
                row, binding = self.binding(accepted)
                record = binding['symbols'][name]
                pe = PE(ROOT / row['target'])
                self.native_verify(pe, record, row)  # real outside-caller positive
                host = dict(self.rows[member], status='CODEGEN_SIMILAR')  # a pending member, whatever it is by now
                with self.assertRaisesRegex(ValueError, 'independent|overlaps'):
                    self.native_verify(pe, record, host)
                module = Path(row['target']).name
                e = c.Evidence({})
                e.binding_witnesses = {accepted: binding}
                e.rows[member] = dict(refs=[dict(key=(module, row['symbol']), name=row['symbol'], function=True)])
                e.rows[accepted] = dict(refs=[dict(key=(module, name), name=name, function=False)])
                e.functions[(module, row['symbol'])].append((int(row['rva'], 0), accepted, True))
                symbol = dict(name=name, storage=c.EXTERNAL, type=0, section=0, value=record['size'])
                units = {(row['source'], tuple(row['flags'])): SimpleNamespace(unique=lambda n: dict(name=n, storage=c.EXTERNAL, type=0, section=0, value=binding['symbols'][n].get('size', 0)) if n in binding['symbols'] else None)}
                e.witness_units = units
                closure = gl.proof_reference_closure(dict(members=[member], data_keys=[]), e, [host, row])
                self.assertEqual(closure, json.loads(gl.canonical(closure)))
                gl.prune_dependent_binding_anchors(e, [host, row], units, closure['selected_pending_rows'])
                self.assertIn('overlaps selected caller ' + member, e.scope['independence_failed_rows'][accepted])

    def test_original_native_byte_target_type_and_adjacent_cell_mutations(self):
        from pe import PE
        row, binding = self.binding('eng1.engine_pool_save_arena')
        record = binding['symbols']['_g_engine_interface']
        pe = PE(ROOT / row['target'])
        self.native_verify(pe, record, row)
        real_read = pe.read_rva
        at = record['identity']['rva']
        field = at + 1  # original BF imm32, independently decoded by the real gate
        for offset in (at, field):
            def read(rva, size, offset=offset):
                raw = bytearray(real_read(rva, size))
                if rva <= offset < rva + size:
                    raw[offset - rva] ^= 1
                return bytes(raw)
            with self.subTest(offset=offset), patch.object(pe, 'read_rva', side_effect=read):
                with self.assertRaisesRegex(ValueError, 'hash changed'):
                    self.native_verify(pe, record, row)
        changed = copy.deepcopy(record)
        changed['rva'] += 4
        with self.assertRaisesRegex(ValueError, 'another storage cell'):
            self.native_verify(pe, changed, row)  # correct instruction hash, wrong zero cell
        wrong = bytearray(real_read(at, record['identity']['size']))
        struct.pack_into('<I', wrong, 1, struct.unpack_from('<I', wrong, 1)[0] + 4)
        changed = copy.deepcopy(record)
        changed['identity']['sha256'] = hashlib.sha256(wrong).hexdigest()
        with patch.object(pe, 'read_rva', return_value=bytes(wrong)):
            with self.assertRaisesRegex(ValueError, 'another storage cell'):
                self.native_verify(pe, changed, row)  # rehashed, wrong HIGHLOW target
        changed = copy.deepcopy(record)
        changed['identity']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'hash changed'):
            self.native_verify(pe, changed, row)
        metadata = SimpleNamespace(**{name: getattr(pe.pe, name) for name in ('OPTIONAL_HEADER',)})
        metadata.DIRECTORY_ENTRY_BASERELOC = [SimpleNamespace(entries=[
            SimpleNamespace(rva=e.rva, type=2 if e.rva == field else e.type) for e in block.entries])
            for block in pe.pe.DIRECTORY_ENTRY_BASERELOC]
        with patch.object(pe, 'pe', metadata), self.assertRaisesRegex(ValueError, 'HIGHLOW'):
            self.native_verify(pe, record, row)

    def test_fixed_base_exclusions_and_boundary_drift_remain_refused(self):
        from pe import PE
        import fixed_disp32
        row, binding = self.binding('exe.cleanup_native_4b00')
        record = binding['symbols']['_g_registry_config']
        pe = PE(ROOT / row['target'])
        self.native_verify(pe, record, row)
        changed = copy.deepcopy(record)
        boundary = changed['fixed_disp32']['boundary']
        changed['fixed_disp32']['excluded'].append(dict(id='selected', rva=boundary['rva'], size=boundary['size']))
        changed['fixed_disp32']['excluded_sha256'] = fixed_disp32.fingerprint(changed['fixed_disp32']['excluded'])
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            self.native_verify(pe, changed, row)
        changed = copy.deepcopy(record)
        changed['fixed_disp32']['boundary']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'context hash'):
            self.native_verify(pe, changed, row)
        read = pe.read_rva
        at = record['fixed_disp32']['boundary']['rva']
        def changed_boundary(rva, size):
            raw = bytearray(read(rva, size))
            if rva <= at < rva + size:
                raw[at - rva] ^= 1
            return bytes(raw)
        with patch.object(pe, 'read_rva', side_effect=changed_boundary):
            with self.assertRaisesRegex(ValueError, 'context hash'):
                self.native_verify(pe, record, row)

if __name__ == '__main__':
    unittest.main()
