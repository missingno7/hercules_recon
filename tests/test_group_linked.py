"""Compiler-free adversarial contract tests for the GROUP_LINKED checker."""
import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import consistency as c  # noqa: E402
import group_linked as gl  # noqa: E402


class Image:
    base = 0x10000000
    relocated = True

    def __init__(self):
        self.data = bytearray(0x5000)
        self.fixups = set()
        self.imports = {0x3080: 'Sleep'}

    def read(self, rva, size):
        return bytes(self.data[rva:rva + size])

    def zone(self, rva, size):
        if 0x1000 <= rva and rva + size <= 0x2000:
            return 'code'
        if 0x3000 <= rva and rva + size <= 0x3100:
            return 'file'
        if 0x3100 <= rva and rva + size <= 0x4000:
            return 'zero'
        return None


def cert(ident, fingerprint='fresh', predecessors=()):
    return gl.seal_certificate(dict(schema=gl.SCHEMA, group_id=ident,
                                    input_fingerprint=fingerprint,
                                    predecessors=[dict(group_id=item, certificate_sha256='0' * 64
                                                       if isinstance(item, str) else item['certificate_sha256'],
                                                       ) if isinstance(item, str) else dict(
                                                           group_id=item['group_id'],
                                                           certificate_sha256=item['certificate_sha256'])
                                                  for item in predecessors]))


class CertificateDagTests(unittest.TestCase):
    def test_scoped_static_key_round_trips_certificate_json(self):
        key = ('M.DLL', 'src/unit.c', ('/O2',), '_static_table')
        self.assertEqual(gl.key_from_text(gl.key_text(key)), key)

    def test_cyclic_predecessor_certificate_anchor_refuses(self):
        a = cert('a', predecessors=('b',))
        b = cert('b', predecessors=('a',))
        with self.assertRaisesRegex(gl.Refusal, 'cyclic predecessor-certificate anchor'):
            gl.verify_certificate_dag([a, b], 'fresh', lambda _item, _known: True)

    def test_stale_inputs_refuse(self):
        with self.assertRaisesRegex(gl.Refusal, 'inputs changed'):
            gl.verify_certificate_dag([cert('a', fingerprint='old')], 'fresh', lambda _item, _known: True)

    def test_all_mode_discards_stale_certificates_before_dependency_rederivation(self):
        stale_parent = cert('parent', fingerprint='pilot-fingerprint')
        stale_child = cert('child', fingerprint='pilot-fingerprint', predecessors=(stale_parent,))
        current, discarded = gl._partition_certificates_by_fingerprint(
            [stale_child, stale_parent], 'current-fingerprint')
        self.assertEqual(current, [])
        self.assertEqual({item['group_id'] for item in discarded}, {'parent', 'child'})
        self.assertEqual(gl.verify_certificate_dag(current, 'current-fingerprint', lambda *_: True), {})
        groups = [
            dict(group_id='child', module='ENG1.DLL', members=['caller'], dependencies=['parent']),
            dict(group_id='parent', module='ENG1.DLL', members=['owner'], dependencies=[]),
        ]
        self.assertEqual([item['group_id'] for item in gl.dependency_order(groups)],
                         ['parent', 'child'])

    def test_certificate_dag_requires_independent_verification_callback(self):
        with self.assertRaisesRegex(gl.Refusal, 'callback required'):
            gl.verify_certificate_dag([cert('a')], 'fresh')

    def test_stale_predecessor_certificate_invalidates_dependent(self):
        parent = cert('parent')
        child = cert('child', predecessors=(parent,))

        def verify_one(item, _valid):
            return item['group_id'] != 'parent'

        with self.assertRaisesRegex(gl.Refusal, 'independent re-verification failed for parent'):
            gl.verify_certificate_dag([child, parent], 'fresh', verify_one)

    def test_late_dependency_conflict_propagates_transitively(self):
        parent = cert('parent')
        child = cert('child', predecessors=(parent,))
        grandchild = cert('grandchild', predecessors=(child,))
        calls = []

        def verify_one(item, _valid):
            calls.append(item['group_id'])
            return item['group_id'] != 'parent'

        with self.assertRaises(gl.Refusal):
            gl.verify_certificate_dag([grandchild, child, parent], 'fresh', verify_one)
        self.assertEqual(calls, ['parent'])

    def test_valid_predecessor_is_independently_reverified_first(self):
        parent = cert('parent')
        child = cert('child', predecessors=(parent,))
        calls = []
        valid = gl.verify_certificate_dag([child, parent], 'fresh',
                                          lambda item, _known: calls.append(item['group_id']) or True)
        self.assertEqual(calls, ['parent', 'child'])
        self.assertEqual(set(valid), {'parent', 'child'})

    def test_all_mode_orders_and_records_predecessor_anchor(self):
        owner = dict(group_id='owner', module='ENG1.DLL', members=['b'], dependencies=[])
        caller = dict(group_id='caller', module='ENG1.DLL', members=['a'], dependencies=['owner'])
        ordered = gl.dependency_order([caller, owner])
        self.assertEqual([item['group_id'] for item in ordered], ['owner', 'caller'])
        key = ('ENG1.DLL', '_b')
        group_anchors = {key: dict(rva=0x2000, size=0, kind='function',
                                   authority='GROUP_LINKED predecessor', predecessor='owner')}
        predecessors = gl.predecessor_certificates_for({key}, group_anchors)
        self.assertEqual(predecessors, ['owner'])
        owner_cert = cert('owner')
        caller_cert = gl.seal_certificate(dict(
            schema=gl.SCHEMA, group_id='caller', input_fingerprint='fresh',
            predecessors=[dict(group_id='owner', certificate_sha256=owner_cert['certificate_sha256'])]))
        valid = gl.verify_certificate_dag([caller_cert, owner_cert], 'fresh',
                                          lambda _item, _parents: True)
        self.assertEqual(set(valid), {'owner', 'caller'})


class GroupMutationTests(unittest.TestCase):
    def fixture(self, members=('a',), refs=None):
        image = Image()
        keys = {rid: ('M.DLL', '_' + rid) for rid in members}
        rows = {}
        ledger = []
        for i, rid in enumerate(members):
            row_refs = (refs or {}).get(rid, [])
            rows[rid] = dict(refs=list(row_refs), own=keys[rid], module='M.DLL',
                             start=0x1000 + i * 0x20, size=4)
            ledger.append(dict(id=rid, source=rid + '.c', flags=[], target='M.DLL',
                               rva=hex(0x1000 + i * 0x20), size=4, symbol='_' + rid,
                               status='CODEGEN_SIMILAR'))
        evidence = SimpleNamespace(rows=rows, refused={}, images={'M.DLL': image},
                                   definitions={}, anchors={}, anchor_conflicts={},
                                   opaque_pins=[], functions={})
        units = {(rid + '.c', ()): c.Unit(SimpleNamespace(symbols={}, sections=[])) for rid in members}
        group = dict(module='M.DLL', members=list(members), data_keys=[], group_id='test',
                     cyclic=len(members) > 1)
        return evidence, ledger, units, group, image

    def check(self, evidence, ledger, units, group, accepted_functions=None, group_anchors=None):
        evidence.binding_witnesses, evidence.witness_units = {}, units
        evidence.strict_verified_ids, evidence.strict_verification_errors = set(), {}
        closure = gl.proof_reference_closure(group, evidence, ledger, group_anchors)
        context = (evidence, {'reasons': {}}, accepted_functions or {}, {}, closure)
        # These tests isolate the native replay/constraint guard with explicitly
        # modeled anchors. The real selection path is tested in soundness.py.
        with patch.object(gl, 'proof_local_anchors', return_value=context), patch.object(
                gl, '_replay_code', return_value=dict(row='synthetic', rva=0x1000,
                size=4, candidate_sha256='same', native_sha256='same', relocation_fields=0, switch_cells=0)):
            return gl.verify_group(group, evidence, ledger, units, {'reasons': {}},
                                   accepted_functions or {}, group_anchors or {}, 'fresh')

    def test_anchored_control_group_verifies(self):
        anchor_key = ('M.DLL', '_external')
        evidence, ledger, units, group, _ = self.fixture()
        evidence.rows['a']['refs'] = [dict(key=anchor_key, name='_external', base=0x1100,
                                           addend=0, function=True, use='branch', width=4)]
        proof = self.check(evidence, ledger, units, group,
                           accepted_functions={anchor_key: dict(rva=0x1100, size=4,
                                                               kind='function', authority='accepted strict row')})
        self.assertEqual(proof['members'][0]['id'], 'a')

    def test_unanchored_cycle_refuses(self):
        evidence, ledger, units, group, _ = self.fixture(('a', 'b'))
        evidence.rows['a']['refs'] = [dict(key=('M.DLL', '_b'), name='_b', base=0x1020,
                                           addend=0, function=True, use='branch', width=4)]
        evidence.rows['b']['refs'] = [dict(key=('M.DLL', '_a'), name='_a', base=0x1000,
                                           addend=0, function=True, use='branch', width=4)]
        with self.assertRaisesRegex(gl.Refusal, 'unanchored cycle'):
            self.check(evidence, ledger, units, group)

    def test_wrong_callee_entry_refuses(self):
        key = ('M.DLL', '_external')
        evidence, ledger, units, group, _ = self.fixture()
        evidence.rows['a']['refs'] = [dict(key=key, name='_external', base=0x1104,
                                           addend=0, function=True, use='branch', width=4)]
        with self.assertRaisesRegex(gl.Refusal, 'wrong callee entry'):
            self.check(evidence, ledger, units, group,
                       accepted_functions={key: dict(rva=0x1100, size=4, kind='function',
                                                    authority='accepted strict row')})

    def test_nonzero_function_addend_refuses(self):
        key = ('M.DLL', '_external')
        evidence, ledger, units, group, _ = self.fixture()
        evidence.rows['a']['refs'] = [dict(key=key, name='_external', base=0x1100,
                                           addend=4, function=True, use='branch', width=4)]
        with self.assertRaisesRegex(gl.Refusal, 'nonzero addend'):
            self.check(evidence, ledger, units, group,
                       accepted_functions={key: dict(rva=0x1100, size=4, kind='function',
                                                    authority='accepted strict row')})

    def test_shifted_data_base_refuses(self):
        key = ('M.DLL', '_datum')
        evidence, ledger, units, group, _ = self.fixture()
        evidence.anchors[key] = dict(rva=0x3000, size=4, kind='data', alias_of=None)
        evidence.definitions[key] = [dict(size=4, payload=b'\0' * 4, refs=[],
                                          contribution=('M.DLL', 'datum.c', (), 2), offset=0,
                                          contribution_size=4)]
        evidence.rows['a']['refs'] = [dict(key=key, name='_datum', base=0x3010,
                                           addend=0, function=False, use='direct', width=4)]
        with self.assertRaisesRegex(gl.Refusal, 'shifted data base'):
            self.check(evidence, ledger, units, group)

    def test_wrong_and_truncated_payloads_refuse(self):
        image = Image()
        image.data[0x3000:0x3004] = b'\x08\0\0\0'
        anchor = dict(rva=0x3000, size=4, kind='data')
        with self.assertRaisesRegex(gl.Refusal, 'payload'):
            gl._replay_data(('M.DLL', '_d'), anchor,
                            dict(size=4, payload=b'\x07\0\0\0', refs=[]), 'M.DLL', {},
                            SimpleNamespace(images={'M.DLL': image}, anchors={}, anchor_conflicts={}), {}, {})
        with self.assertRaisesRegex(gl.Refusal, 'unsupported definition'):
            gl._replay_data(('M.DLL', '_d'), anchor,
                            dict(size=4, payload=b'\x07\0', refs=[]), 'M.DLL', {},
                            SimpleNamespace(images={'M.DLL': image}, anchors={}, anchor_conflicts={}), {}, {})

    def test_wrong_bss_extent_refuses(self):
        image = Image()
        anchor = dict(rva=0x3100, size=4, kind='data')
        with self.assertRaisesRegex(gl.Refusal, 'extent'):
            gl._replay_data(('M.DLL', '_bss'), anchor,
                            dict(size=8, payload=None, refs=[]), 'M.DLL', {},
                            SimpleNamespace(images={'M.DLL': image}, anchors={}, anchor_conflicts={}), {}, {})

    def test_fixup_overlap_refuses(self):
        image = Image()
        image.data[0x3000:0x3008] = b'\0' * 8
        image.fixups = {0x3000, 0x3002}
        image.fixup_types = {0x3000: c.HIGHLOW, 0x3002: c.HIGHLOW}
        image.highlow = set(image.fixups)
        definition = dict(size=8, payload=b'\0' * 8,
                          refs=[dict(offset=0, name='_x', key=('M.DLL', '_x'), function=False),
                                dict(offset=2, name='_y', key=('M.DLL', '_y'), function=False)])
        anchor = dict(rva=0x3000, size=8, kind='data')
        with self.assertRaisesRegex(gl.Refusal, 'data payload: unsupported definition'):
            gl._replay_data(('M.DLL', '_d'), anchor, definition, 'M.DLL', {},
                            SimpleNamespace(images={'M.DLL': image}, anchors={}, anchor_conflicts={}), {}, {})

    def test_wrong_pointer_cell_refuses(self):
        image = Image()
        image.fixups = {0x3000}
        image.fixup_types = {0x3000: c.HIGHLOW}
        image.highlow = {0x3000}
        image.data[0x3000:0x3004] = struct.pack('<I', image.base + 0x1120)
        key = ('M.DLL', '_callee')
        definition = dict(size=4, payload=b'\0' * 4,
                          refs=[dict(offset=0, name='_callee', key=key, function=True)])
        with self.assertRaisesRegex(gl.Refusal, 'reconstructed data differs'):
            gl._replay_data(('M.DLL', '_table'), dict(rva=0x3000, size=4, kind='data'),
                            definition, 'M.DLL', {},
                            SimpleNamespace(images={'M.DLL': image}, anchors={}, anchor_conflicts={}),
                            {key: dict(rva=0x1100, size=4, kind='function', authority='accepted strict row')}, {})

    def test_private_table_scan_uses_the_relocated_pointer_value(self):
        image = Image()
        rva = 0x1000
        image.fixups = {rva}
        image.data[rva:rva + 4] = struct.pack('<I', image.base + rva + 2)
        section = dict(data=b'\0' * 4,
                       relocations=[dict(offset=0, type=c.DIR32, symbol='_local_label')])
        symbol = dict(name='_local_label', section=1, storage=c.STATIC, type=0, value=2)

        class FakeCoff:
            sections = [section]

            def function(self, _name):
                return section

        class FakeUnit:
            coff = FakeCoff()

            def unique(self, _name):
                return symbol

        with patch.object(c, 'switch_cells', return_value=set()) as scan:
            self.assertEqual(gl._row_cells(dict(symbol='_f', rva=hex(rva), size=4),
                                           FakeUnit(), image, object()), set())
        self.assertEqual(scan.call_args.args[3], {0: 2})

    def test_unreviewed_alias_refuses(self):
        key_a, key_b = ('M.DLL', '_a'), ('M.DLL', '_b')
        evidence = SimpleNamespace(images={'M.DLL': Image()}, opaque_pins=[], anchors={
            key_a: dict(rva=0x3000, size=8, kind='data', alias_of=None),
            key_b: dict(rva=0x3000, size=8, kind='data', alias_of=None)})
        with self.assertRaisesRegex(gl.Refusal, 'unreviewed alias'):
            gl._check_data_intervals('M.DLL', evidence, {key_a})

    def test_static_name_collision_and_tu_scoping(self):
        left = c.key_of('M.DLL', 'src/a.c', ['/O2'],
                        dict(name='_static_table', storage=c.STATIC))
        right = c.key_of('M.DLL', 'src/b.c', ['/O2'],
                         dict(name='_static_table', storage=c.STATIC))
        self.assertNotEqual(left, right)
        evidence, ledger, units, group, _ = self.fixture()
        data_key = ('M.DLL', '_external_data')
        evidence.anchors[data_key] = dict(rva=0x3000, size=4, kind='data', alias_of=None)
        evidence.definitions[data_key] = [dict(size=4, payload=b'\0' * 4, refs=[],
                                                 contribution=('M.DLL', 'a.c', (), 2), offset=0,
                                                 contribution_size=4),
                                          dict(size=8, payload=b'\0' * 8, refs=[],
                                               contribution=('M.DLL', 'b.c', (), 2), offset=0,
                                               contribution_size=8)]
        evidence.rows['a']['refs'] = [dict(key=data_key, name='_external_data', base=0x3000,
                                           addend=0, function=False, use='direct', width=4)]
        with self.assertRaisesRegex(gl.Refusal, 'conflicting'):
            self.check(evidence, ledger, units, group)


class ImageEnrichmentTests(unittest.TestCase):
    def test_pinned_original_adapter_import_and_relocation_inventories(self):
        import json
        ledger = json.loads((gl.ROOT / 'recovery.json').read_bytes())['functions']
        rows = {Path(row['target']).name: row for row in ledger}
        for module in gl.MODULES:
            row = rows[module]
            self.assertEqual(gl.file_hash(gl.ROOT / row['target']), row['target_sha256'])
            image = c.Image(gl.ROOT / row['target'])
            gl._enrich_group_linked_images(SimpleNamespace(images={module: image}))
            self.assertEqual(set(image.fixup_types), image.fixups)
            self.assertEqual(set(image.import_identities), set(image.imports))
        image = c.Image(gl.ROOT / rows['HERCULES.EXE']['target'])
        evidence = SimpleNamespace(images={'HERCULES.EXE': image})
        gl._enrich_group_linked_images(evidence)
        target = gl._resolve_import(('HERCULES.EXE', '__imp__CloseHandle@4'), 'HERCULES.EXE', evidence)
        self.assertEqual(image.imports[target['rva']], 'CloseHandle')

    def wrapped(self, entries=None):
        raw = SimpleNamespace(
            DIRECTORY_ENTRY_BASERELOC=[SimpleNamespace(entries=entries or [
                SimpleNamespace(rva=0x1004, type=c.HIGHLOW)])],
            DIRECTORY_ENTRY_IMPORT=[SimpleNamespace(dll=b'KERNEL32.dll', imports=[
                SimpleNamespace(address=0x10003080, name=b'Sleep', ordinal=None)])])
        return SimpleNamespace(base=0x10000000, pe=SimpleNamespace(pe=raw))

    def test_reads_real_adapter_layer_and_preserves_exact_import_identity(self):
        image = self.wrapped()
        evidence = SimpleNamespace(images={'M.DLL': image})
        gl._enrich_group_linked_images(evidence)
        self.assertEqual(image.fixup_types, {0x1004: c.HIGHLOW})
        self.assertEqual(image.import_identities, {
            0x3080: dict(dll='KERNEL32.dll', name='Sleep', ordinal=None)})
        def library(dll):
            return None, {'__imp__Sleep@4': {1}} if dll == 'KERNEL32.dll' else {}
        with patch.object(gl, '_import_library_symbol_members', side_effect=library):
            key = ('M.DLL', '__imp__Sleep@4')
            self.assertEqual(gl._resolve_import(key, 'M.DLL', evidence)['rva'], 0x3080)
            with self.assertRaises(gl.Refusal):
                gl._resolve_import(('M.DLL', '__imp__Sleep@8'), 'M.DLL', evidence)
            image.import_identities[0x3080]['dll'] = 'USER32.dll'
            with self.assertRaises(gl.Refusal):
                gl._resolve_import(key, 'M.DLL', evidence)
            image.import_identities[0x3080] = dict(dll='KERNEL32.dll', name=None, ordinal=1)
            with self.assertRaises(gl.Refusal):
                gl._resolve_import(key, 'M.DLL', evidence)

    def test_duplicate_native_fields_still_refuse(self):
        image = self.wrapped([SimpleNamespace(rva=0x1004, type=c.HIGHLOW),
                              SimpleNamespace(rva=0x1004, type=c.HIGHLOW)])
        with self.assertRaisesRegex(gl.Refusal, 'duplicate native relocation'):
            gl._enrich_group_linked_images(SimpleNamespace(images={'M.DLL': image}))

    def test_wrong_native_kind_is_not_silently_discarded(self):
        image = self.wrapped([SimpleNamespace(rva=0x3000, type=1)])
        image.relocated = True
        image.fixups = {0x3000}
        gl._enrich_group_linked_images(SimpleNamespace(images={'M.DLL': image}))
        with patch.object(c, 'payload_local', return_value=None):
            self.assertEqual(gl._group_linked_payload_local(
                image, 0x3000, dict(size=4, refs=[dict(offset=0)])),
                'payload fixup relocation kind differs')


class ObligationDiagnosticsTests(unittest.TestCase):
    def test_all_independent_references_and_owners_are_collected_without_proof(self):
        evidence = c.Evidence({'M.DLL': Image()})
        own = ('M.DLL', '_caller')
        refs = [dict(key=('M.DLL', name), name=name, function=function,
                     base=0x1100 if function else 0x3000, addend=0, width=4)
                for name, function in [('_missing1', True), ('_missing2', True),
                                       ('_data1', False), ('_data2', False)]]
        evidence.rows['caller'] = dict(own=own, refs=refs, module='M.DLL')
        row = dict(id='caller', rva='0x1000', size=16, status='CODEGEN_SIMILAR', target='M.DLL')
        group = dict(group_id='g', module='M.DLL', members=['caller'], data_keys=[], dependencies=[])
        evidence.strict_verified_ids, evidence.strict_verification_errors = set(), {}
        scoped = evidence, {}, {}, {}, {}
        with patch.object(gl, 'proof_local_anchors', return_value=scoped):
            before = dict(evidence.anchors)
            result = gl.diagnose_group(group, evidence, [row], {}, {})
            again = gl.diagnose_group(group, evidence, [row], {}, {})
        self.assertEqual(result, again)
        self.assertEqual(evidence.anchors, before)
        self.assertEqual(len(result['references']), 4)
        self.assertEqual({f['key'] for f in result['failures'] if f['stage'] == 'reference'},
                         {gl.key_text(r['key']) for r in refs})
        self.assertEqual(len([f for f in result['failures'] if f['stage'] == 'data-owner']), 2)
        self.assertNotIn('proof_sha256', result)
        self.assertNotIn('certificate_sha256', result)
        self.assertTrue(result['deferred'])


if __name__ == '__main__':
    unittest.main()
