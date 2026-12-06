"""Game-smoke summary of the ENG1 diagnostic read policy (owner ruling 2026-12-06)."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'port/instrumentation'))
import capture_eng1_init as smoke  # noqa: E402


def tick():
    return {'boundary': 'eng1_training_tick'}


def first(kind, index, effective, caller='0x22440', note='cluster'):
    return {'eng1_read_record': {'class': kind, 'caller_rva': caller, 'object_rva': '0x6fd00', 'index': index,
                                 'stride': 28, 'width': 4, 'effective_rva': effective, 'note': note}}


def counts(*rows):
    return {'eng1_read_counts': {'records': [list(row) for row in rows], 'untracked': 0}}


class ReadPolicyRecords(unittest.TestCase):
    def test_first_tick_counts_and_classes(self):
        records = [{'eng1_read_policy': {'requested': 'playable', 'mode': 'playable', 'image_bridge': True}},
                   tick(), tick(), first('reviewed', 8, '0x6fdec'), tick(), first('unproven', 10, '0x6fe24'),
                   counts(('reviewed', '0x22440', '0x6fd00', 8, '0x6fdec', 4, 3),
                          ('unproven', '0x22440', '0x6fd00', 10, '0x6fe24', 4, 1)),
                   {'smoke_loaded': 'eng1'},
                   # A reloaded module reports the same access again; counts are deltas.
                   first('unproven', 10, '0x6fe24'),
                   counts(('unproven', '0x22440', '0x6fd00', 10, '0x6fe24', 4, 2))]
        result = smoke.read_policy_records(records)
        self.assertEqual(result['read_policy'], 'playable')
        self.assertEqual(result['read_status'], smoke.RAN_WITH_UNPROVEN)
        [unproven] = result['unproven_reads']
        self.assertEqual((unproven['first_tick'], unproven['count']), (4, 3))
        [reviewed] = result['reviewed_reads']
        self.assertEqual((reviewed['first_tick'], reviewed['count']), (3, 3))

    def test_strict_route_without_reads_is_not_marked(self):
        result = smoke.read_policy_records([{'eng1_read_policy': {'requested': '', 'mode': 'strict',
                                                                  'image_bridge': True}}, tick()])
        self.assertEqual(result['read_status'], 'no unproven reads observed')
        self.assertEqual(result['unproven_reads'], [])

    def test_count_without_first_record_is_rejected(self):
        with self.assertRaises(ValueError):
            smoke.read_policy_records([counts(('unproven', '0x1', '0x2', 0, '0x2', 4, 1))])


class UnprovenReadReport(unittest.TestCase):
    def rows(self):
        access = smoke.read_policy_records([tick(), first('unproven', 10, '0x6fe24'),
                                            counts(('unproven', '0x22440', '0x6fd00', 10, '0x6fe24', 4, 2))])
        other = smoke.read_policy_records([first('unproven', 9, '0x6fe08'),
                                           counts(('unproven', '0x22440', '0x6fd00', 9, '0x6fe08', 4, 5))])
        clean = smoke.read_policy_records([tick()])
        return [{'route': 'password7', 'input_tape': 'mixed', **other, 'idle_regression': {**access}},
                {'route': 'password3', 'input_tape': 'mixed', **clean, 'idle_regression': {**clean}}]

    def test_root_cause_grouping_and_route_marking(self):
        report = smoke.unproven_read_report(self.rows(), None)
        self.assertEqual(report['routes_ran_with_unproven_reads'], ['password7/idle', 'password7/mixed'])
        [cause] = report['root_causes']
        self.assertEqual((cause['caller_rva'], cause['object_rva']), ('0x22440', '0x6fd00'))
        self.assertEqual((cause['distinct_accesses'], cause['occurrences']), (2, 7))
        self.assertEqual(cause['routes']['password7/idle'], {'first_tick': 2, 'occurrences': 2, 'indices': [10]})
        self.assertEqual(len(report['new_since_baseline']), 2)

    def test_baseline_flags_only_new_accesses(self):
        rows = self.rows()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'baseline.json'
            smoke.write_unproven_baseline(rows[:1], path, 'test')
            baseline = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(set(baseline['routes']), {'password7'})
            baseline['routes']['password7']['mixed'] = []
            path.write_text(json.dumps(baseline), encoding='utf-8')
            report = smoke.unproven_read_report(rows, path)
        self.assertEqual([(n['route'], n['tape'], n['index']) for n in report['new_since_baseline']],
                         [('password7', 'mixed', 9)])
        self.assertFalse(rows[0]['idle_regression']['unproven_reads'][0]['new_since_baseline'])


if __name__ == '__main__':
    unittest.main()
