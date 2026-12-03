"""Small independent fixtures for the planning-only completion loop."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import completion as c


class CompletionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = 'src/eng1/unit.c'
        self.put(self.source, b'int unit(void) { return 1; }\n')
        self.row = dict(id='eng1.unit', target='assets/ENG1.DLL', target_sha256='oracle',
                        rva='0x1000', size=16, source=self.source, symbol='_unit', flags=['/O2'],
                        status='CODEGEN_SIMILAR')

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(c.encoded(data) if not isinstance(data, bytes) else data)

    def bare_row(self):
        return dict(id='eng1.unit', address='ENG1:01000', module='ENG1.DLL', rva=4096,
                    source=self.source, source_state='CODEGEN_SIMILAR', kind='function', size=16,
                    universe_evidence=['recovery.json'], dependents=dict(callers=[], data_users=[],
                    waiting_rows=[], unlock_count=0), need=dict(levels=[], production_link=[]),
                    behavior=[], blocking=[], circular_class_a=dict(groups=[]))

    def test_inventory_ledger_extents_hide_interior_diagnostic_starts(self):
        self.row['size'] = 32
        self.put('work/realignment/census/function_map_eng1.dll.json',
                 dict(functions=[dict(rva='0x1000', size=16), dict(rva='0x1010', size=16),
                                 dict(rva='0x1020', size=16)]))
        rows, _, _ = c.universe(c.Inputs(self.root), [self.row])
        self.assertEqual(set(rows), {'ENG1:01000', 'ENG1:01020'})
        self.assertEqual(rows['ENG1:01000']['size'], 32)
        self.assertEqual(rows['ENG1:01020']['source_state'], 'missing')

    def test_data_and_code_at_same_address_remain_separate(self):
        self.put('work/campaign_s/b1/data.json', dict(data={'ENG1.DLL': dict(objects=[
            dict(rva=4096, size=4, names=['_table'], owners=[])])}))
        rows, _, _ = c.universe(c.Inputs(self.root), [self.row])
        self.assertEqual(rows['ENG1:01000']['kind'], 'function')
        self.assertEqual(rows['ENG1:01000:data']['kind'], 'data')

    def test_config_uses_pc_directory_for_executable(self):
        self.put('src/pc/host.c', b'void host(void) {}')
        self.put('config/pc/sources.json', dict(functions=[dict(rva='0x1110', source='src/pc/host.c', symbol='_host')]))
        rows, _, _ = c.universe(c.Inputs(self.root), [])
        self.assertEqual(rows['EXE:01110']['provider']['symbol'], '_host')

    def test_claim_release_only_removes_old_lane(self):
        a = 'work/campaign_s/old/claims.txt'
        b = 'work/campaign_s/new/claims.txt'
        own = 'work/campaign_s/ownership.md'
        self.put(a, b'ENG3 0x33078\nENG3 0x40d20\n')
        self.put(b, b'ENG3 0x33078\n')
        self.put(own, b'## Released claims\n| ENG3 0x33078 | old (inactive) | new | date |\n')
        held = c.claims(c.Inputs(self.root), [a, b, own])
        self.assertEqual(held['ENG3:33078'], {b})
        self.assertEqual(held['ENG3:40d20'], {a})

    def test_inactive_claim_stays_excluded_until_released(self):
        row = self.bare_row()
        row['source_state'] = 'missing'
        q = c.queue(c.Inputs(self.root), {'ENG1:01000': row},
                    {'ENG1:01000': {'work/inactive/claims.txt'}}, [], dict(rows=[]))
        self.assertFalse(q['items'])
        self.assertEqual(q['excluded_claimed'][0]['kind'], 'missing_function')

    def test_strict_wins_over_similarity_and_behavior(self):
        candidates = [dict(path='a', origin='canonical', accepted_status=None,
                           comparison={'masked_similarity': 1.0}, behavior=[]),
                      dict(path='z', origin='package', accepted_status='FUNCTION_MATCH_RELOCATED',
                           comparison={'masked_similarity': 0.1}, behavior=[])]
        self.assertEqual(c.choose(candidates)[0]['path'], 'z')

    def test_unknown_similarity_never_outranks_measured(self):
        proof = dict(outcome='pass', freshness='current_source_and_oracle')
        candidates = [dict(path='a', origin='canonical', accepted_status=None, comparison={}, behavior=[proof]),
                      dict(path='b', origin='package', accepted_status=None,
                           comparison={'masked_similarity': 0.2}, behavior=[])]
        self.assertEqual(c.choose(candidates)[0]['path'], 'b')

    def test_finite_receipt_only_attaches_to_executed_entry(self):
        name = 'work/campaign_s/eqv/differential/case.json'
        self.put(name, dict(cases_run=1, passed=1, functions=[dict(id='eng1.unit'), dict(id='eng1.helper')],
                 cases=[dict(entry='eng1.unit')], builds=[dict(source=self.source, source_sha256='hash')],
                 provenance=dict(target_sha256='oracle', toolchain='msvc5_rtm')))
        r = c.behavior(c.Inputs(self.root), [name])
        self.assertEqual(set(r), {'eng1.unit'})
        self.assertEqual(r['eng1.unit'][0]['outcome'], 'pass')

    def test_vacuous_symbolic_unsat_does_not_count_as_pass(self):
        name = 'evidence/behavior/receipts/test.json'
        self.put(name, dict(id='eng1.unit', result='unsat', query_sha256='query',
                           input_domain_satisfiable='unsat', termination_coverage='unsat'))
        result = c.behavior(c.Inputs(self.root), [name])
        self.assertEqual(result['eng1.unit'][0]['outcome'], 'unknown')

    def test_changed_header_invalidates_receipt(self):
        self.put('src/eng1/types.h', b'changed')
        receipt = dict(sources={self.source: 'sourcehash'}, context={'src/eng1/types.h': 'old'},
                       target_sha256='oracle', outcome='pass')
        r = c.attach_behavior(c.Inputs(self.root), receipt, self.source, 'sourcehash', 'oracle')
        self.assertEqual(r['freshness'], 'stale_or_unpinned')

    def test_overlay_receipt_can_validate_its_source_without_using_main_bytes(self):
        receipt = dict(sources={self.source: 'overlayhash'}, context={self.source: 'overlayhash'},
                       target_sha256='oracle', outcome='pass')
        r = c.attach_behavior(c.Inputs(self.root), receipt, self.source, 'overlayhash', 'oracle')
        self.assertEqual(r['freshness'], 'current_source_and_oracle')

    def test_unobserved_function_is_not_equivalence_gap(self):
        row = self.bare_row()
        q = c.queue(c.Inputs(self.root), {'ENG1:01000': row}, {}, [], dict(rows=[]))
        self.assertFalse(q['items'])

    def test_stale_pass_does_not_close_executed_gap(self):
        row = self.bare_row()
        row['need']['levels'] = [dict(level='forest')]
        row['behavior'] = [dict(freshness='stale_or_unpinned', outcome='pass')]
        q = c.queue(c.Inputs(self.root), {'ENG1:01000': row}, {}, [], dict(rows=[]))
        self.assertEqual(q['items'][0]['kind'], 'equivalence_gap')

    def test_failures_outweigh_fully_sized_discovery_item(self):
        row = self.bare_row()
        row['size'] = 100000
        failure, _ = c.score('equivalence_failure', row)
        other = self.bare_row()
        other['dependents']['data_users'] = [str(x) for x in range(500)]
        discovery, _ = c.score('unknown_type_or_table', other)
        self.assertGreater(failure, discovery)

    def test_stale_link_does_not_enter_unresolved_queue(self):
        row = self.bare_row()
        row['need']['production_link'] = [dict(symbol='_unit', evidence='old.json', current=False)]
        q = c.queue(c.Inputs(self.root), {'ENG1:01000': row}, {}, [], dict(rows=[]))
        self.assertFalse(q['items'])

    def test_stop_resolves_unique_ledger_caller_not_fault_address(self):
        path = 'work/campaign_s/lv1/results.json'
        self.put(path, dict(levels=[dict(level=7, first_stop=dict(address='0x2', caller=dict(name='unit')))]))
        result = c.stops(c.Inputs(self.root), [path], [self.row])
        self.assertEqual(result[0]['address'], 'ENG1:01000')
        self.assertEqual(result[0]['identity_evidence'], 'recovery.json:eng1.unit')

    def test_include_hash_changes_comparison_context(self):
        self.put(self.source, b'#include "types.h"\nint unit(void) { return 1; }')
        self.put('src/eng1/types.h', b'typedef int I;')
        before = c.include_context(c.Inputs(self.root), self.source, self.source)
        self.put('src/eng1/types.h', b'typedef long I;')
        after = c.include_context(c.Inputs(self.root), self.source, self.source)
        self.assertNotEqual(before, after)

    def test_frozen_hash_mismatch_is_not_ranked_candidate(self):
        self.put('recovery.json', dict(functions=[self.row]))
        self.put('work/campaign_s/F1/init/probe_overlay/unit.c', b'different')
        path = 'work/campaign_s/F1/init/probe_overlay/files.json'
        self.put(path, dict(files=[dict(source=self.source,
                 candidate='work/campaign_s/F1/init/probe_overlay/unit.c', sha256='wrong')]))
        registry, calls = c.registry(c.Inputs(self.root), [self.row], {path}, {}, self.root / 'out', 0)
        self.assertFalse(registry['rows'])
        self.assertEqual(registry['unresolved'][0]['reason'], 'frozen hash mismatch')
        self.assertEqual(calls, 0)

    def test_fixture_end_to_end_is_byte_deterministic(self):
        self.put('recovery.json', dict(functions=[self.row]))
        output = self.root / 'work/completion'
        c.build(self.root, output, 0)
        names = ['map.json', 'map.md', 'candidates.json', 'queue.json', 'queue.md']
        before = {n: (output / n).read_bytes() for n in names}
        c.build(self.root, output, 0)
        self.assertEqual(before, {n: (output / n).read_bytes() for n in names})

    def test_profile_cache_cold_hot_determinism_and_compiler_budget(self):
        self.put('assets/ENG1.DLL', b'oracle')
        self.row['target_sha256'] = sha256(b'oracle').hexdigest()
        other = dict(self.row, id='eng1.other', symbol='_other', rva='0x1010')
        overlay = 'work/campaign_s/F1/init/probe_overlay/unit.c'
        self.put(overlay, b'int unit(void) { return 2; }\n')
        manifest = 'work/campaign_s/F1/init/probe_overlay/files.json'
        self.put(manifest, dict(files=[dict(source=self.source, candidate=overlay,
                        sha256=sha256((self.root / overlay).read_bytes()).hexdigest())]))
        output = self.root / 'work/completion'
        counter = []

        def fake_compile(inputs, row, candidate, cache):
            counter.append(candidate['path'])
            obj = cache / 'build/match' / str(len(counter)) / 'candidate.obj'
            obj.parent.mkdir(parents=True, exist_ok=True)
            obj.write_bytes(b'fake object')
            return obj, []

        def fake_measure(inputs, row, candidate, cache, object_path):
            return dict(masked_equal=False, masked_similarity=0.9 if candidate['origin'] == 'probe_overlay' else 0.8,
                        compiler_call_count=1)

        with patch.object(c, 'compile_candidate', side_effect=fake_compile), patch.object(c, 'measure', side_effect=fake_measure):
            before, calls = c.registry(c.Inputs(self.root), [self.row, other], {manifest}, {}, output, 2)
            after, hot_calls = c.registry(c.Inputs(self.root), [self.row, other], {manifest}, {}, output, 2)
        self.assertEqual(calls, 2)
        self.assertEqual(hot_calls, 0)
        self.assertEqual(len(counter), 2)  # two profiles, four function comparisons
        self.assertEqual(c.encoded(before), c.encoded(after))
        self.assertTrue(all(r['drift'] for r in before['rows']))
        other['size'] = 32
        with patch.object(c, 'compile_candidate', side_effect=fake_compile), patch.object(c, 'measure', side_effect=fake_measure):
            _, changed_calls = c.registry(c.Inputs(self.root), [self.row, other], {manifest}, {}, output, 2)
        self.assertEqual(changed_calls, 2)  # unchanged source, revised oracle extent

    def test_instruction_equal_obligation_routes_to_reference_packet(self):
        self.put('assets/ENG1.DLL', b'oracle')
        self.row['target_sha256'] = sha256(b'oracle').hexdigest()
        source_hash = sha256((self.root / self.source).read_bytes()).hexdigest()
        diff = dict(id=self.row['id'], status=self.row['status'], source_sha256=source_hash,
                    target_sha256=self.row['target_sha256'], tu_artifact_key='artifact',
                    preprocessed_input_identity='input-identity', classes={'relocation-operand only': 1},
                    compiled_relocations=[dict(offset=1, type=6, symbol='_target')],
                    obligation=dict(schema_version=1, kind='reference-only', instruction_equal=True,
                                    route='reference_work', basis='instructions equal',
                                    first_divergence=None, decode_coverage={}))
        examples = [dict(id='resolved.one', status='FUNCTION_MATCH', proof_scope='complete contribution',
                         source_sha256=source_hash, target_sha256=self.row['target_sha256'],
                         obligation=diff['obligation']),
                    dict(id='resolved.two', status='FUNCTION_MATCH_RELOCATED', proof_scope='relocated match',
                         source_sha256=source_hash, target_sha256=self.row['target_sha256'],
                         obligation=diff['obligation'])]
        queue_doc = dict(items=[dict(kind='strict_promotion_candidate', id=self.row['id'],
                                     address='ENG1:01000', lane_kind='strict_matching')])
        ledger = [self.row,
                  dict(self.row, id='resolved.one', status='FUNCTION_MATCH', proof=dict(scope='complete contribution')),
                  dict(self.row, id='resolved.two', status='FUNCTION_MATCH_RELOCATED', proof=dict(scope='relocated match'))]
        with patch.object(c, '_native_task_listing', return_value=[dict(offset='0x0', instruction='ret')]):
            c._attach_obligations(c.Inputs(self.root), queue_doc, ledger,
                                  dict(current=True, rows=[diff, *examples]), packet_count=1)
        item = queue_doc['items'][0]
        self.assertEqual(item['lane_kind'], 'reference_work')
        self.assertIn('independent references', item['next_work'])
        self.assertEqual(item['task_packet']['first_obligation']['kind'], 'reference-only')
        self.assertEqual(len(item['task_packet']['resolved_examples']), 2)
        self.assertLessEqual(item['task_packet']['task_token_estimate'], 3000)
        self.assertTrue(item['task_packet']['target_listing_tokens_excluded'])

    def test_unpinned_candidate_cannot_inherit_ledger_acceptance(self):
        self.row['status'] = 'FUNCTION_MATCH'
        self.row['proof'] = dict(source_sha256='different source')
        overlay = 'work/campaign_s/F1/init/probe_overlay/unit.c'
        self.put(overlay, b'int unit(void) { return 2; }\n')
        manifest = 'work/campaign_s/F1/init/probe_overlay/files.json'
        self.put(manifest, dict(files=[dict(source=self.source, candidate=overlay)]))
        registry, _ = c.registry(c.Inputs(self.root), [self.row], {manifest}, {}, self.root / 'out', 0)
        self.assertTrue(all(x['accepted_status'] is None for x in registry['rows'][0]['candidates']))

    def test_latest_capture_per_level_supersedes_historical_stop(self):
        old = 'work/campaign_s/e3up/longrun/runs/319/level10/capture.json'
        new = 'work/campaign_s/e3up/epochs/runs/338/level10/capture.json'
        self.put(old, dict(settings=dict(level=10), stop=dict(kind='runtime_stop', name='old assertion')))
        self.put(new, dict(settings=dict(level=10), stop=None))
        self.assertEqual(c.stops(c.Inputs(self.root), [old, new], [self.row]), [])

    def test_whole_frame_pass_cannot_close_function_equivalence_gap(self):
        row = self.bare_row()
        row['need']['levels'] = [dict(level='gauntlet')]
        row['behavior'] = [dict(kind='frame', freshness='current_source_and_oracle', outcome='pass')]
        q = c.queue(c.Inputs(self.root), {'ENG1:01000': row}, {}, [], dict(rows=[]))
        self.assertEqual(q['items'][0]['kind'], 'equivalence_gap')

    def test_modern_symbolic_receipt_uses_direct_source_and_oracle_pins(self):
        path = 'work/campaign_s/eqv/symbolic/eng1.unit.json'
        source_hash = sha256((self.root / self.source).read_bytes()).hexdigest()
        self.put(path, dict(id='eng1.unit', source=self.source, source_sha256=source_hash,
                           target_sha256='oracle', query_sha256='query', result='unsat',
                           input_domain_satisfiable='sat', termination_coverage='unsat',
                           inputs_sha256={str(self.root / self.source): source_hash}))
        inputs = c.Inputs(self.root)
        receipt = c.behavior(inputs, [path])['eng1.unit'][0]
        attached = c.attach_behavior(inputs, receipt, self.source, source_hash, 'oracle')
        self.assertEqual(attached['freshness'], 'current_source_and_oracle')
        self.assertEqual(attached['outcome'], 'pass')


if __name__ == '__main__':
    unittest.main()
