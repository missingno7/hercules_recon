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
                with self.assertRaisesRegex(gl.Refusal, 'independent re-verification failed'):
                    gl.verify_certificate_dag([forged], 'fresh', lambda cert, known:
                                              gl._independently_verify_old(
                                                  cert, known, groups_by_id, evidence, ledger,
                                                  units, result, {}, 'fresh'))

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


if __name__ == '__main__':
    unittest.main()
