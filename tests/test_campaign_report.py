import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import campaign_report as campaign


def row(identity, status, size=32, rva='0x1000', module='TITLE.DLL'):
    return dict(id=identity, status=status, size=size, rva=rva,
                target=f'assets/pc/HERCULES/{module}')


class CampaignReport(unittest.TestCase):
    def test_equal_to_strict_counts_only_as_strict_gain(self):
        delta = campaign.compare_ledgers([row('title.a', 'CODEGEN_SIMILAR')],
                                         [row('title.a', 'FUNCTION_MATCH_RELOCATED')])
        totals = delta['gains']['All modules']
        self.assertEqual(totals['strict_bytes'], 32)
        self.assertEqual(totals['equal_bytes'], 0)
        self.assertEqual(delta['losses'], [])

    def test_reconstructed_to_equal_is_equal_gain(self):
        delta = campaign.compare_ledgers([row('title.a', 'RECONSTRUCTED', 64)],
                                         [row('title.a', 'CODEGEN_SIMILAR', 64)])
        totals = delta['gains']['All modules']
        self.assertEqual((totals['strict_bytes'], totals['equal_bytes']), (0, 64))
        self.assertEqual(delta['losses'], [])

    def test_demotion_and_removal_are_listed_as_losses(self):
        delta = campaign.compare_ledgers([row('title.a', 'FUNCTION_MATCH', 32),
                                           row('title.b', 'CODEGEN_SIMILAR', 20)],
                                          [row('title.a', 'CODEGEN_SIMILAR', 32)])
        self.assertEqual({loss['id']: loss['lost_bytes'] for loss in delta['losses']},
                         {'title.a': 32, 'title.b': 20})
        self.assertEqual(delta['gains']['All modules']['strict_bytes'], 0)
        self.assertEqual(delta['gains']['All modules']['equal_bytes'], 32)

    def test_missing_run_metrics_are_not_zero(self):
        result = campaign.aggregate_runs([dict(path='run.json', document=dict(status='running', steps=[
            dict(name='strict_before', seconds=2.5), dict(name='strict_after', compiler_calls=7)]))])
        self.assertEqual(result['totals']['seconds'], 2.5)
        self.assertEqual(result['totals']['compiler_calls'], 7)
        self.assertEqual(len(result['missing']['seconds']), 1)
        self.assertEqual(len(result['missing']['compiler_calls']), 1)
        self.assertEqual(result['incomplete_runs'], ['run.json'])


if __name__ == '__main__':
    unittest.main()
