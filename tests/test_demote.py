import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import demote  # noqa: E402
from similar import SCOPE  # noqa: E402


def row(fid, status='FUNCTION_MATCH_RELOCATED', source='src/pc/a.cpp'):
    masked = dict(scope=SCOPE, source_sha256='s' * 64, masked_sha256='m' * 64, toolchain='msvc5_rtm',
                  co_defined_functions=['_old'])
    return dict(id=fid, status=status, source=source, symbol='_' + fid, flags=['/O2'], link_symbols={},
                proof=dict(scope='relocated', source_sha256='s' * 64, compiled_sha256='c' * 64,
                           bindings_path='evidence/b.json', bindings_sha256='b' * 64),
                prior_masked_proof=masked)


def review(**verdicts):
    return json.dumps(dict(rows={k: dict(verdict=v, missing_link='x' if v == 'DEMOTE' else '')
                                 for k, v in verdicts.items()})).encode()


class Withdraw(unittest.TestCase):
    def test_demote_restores_prior_masked_proof_and_keeps_history(self):
        state = dict(functions=[row('a'), row('b')])
        original = copy.deepcopy(state['functions'][0])
        groups = demote.withdraw(state, ['a'], 'evidence/r.json', review(a='DEMOTE'), '2026-10-27')
        a, b = state['functions']
        self.assertEqual(groups, {('src/pc/a.cpp', ('/O2',))})
        self.assertEqual(a['status'], 'CODEGEN_SIMILAR')
        self.assertEqual(a['proof'], original['prior_masked_proof'])
        self.assertNotIn('prior_masked_proof', a)
        history = a['withdrawn_acceptance'][0]
        self.assertEqual(history['proof'], original['proof'])
        self.assertEqual(history['status'], 'FUNCTION_MATCH_RELOCATED')
        self.assertEqual(history['review_path'], 'evidence/r.json')
        self.assertIn('--bindings evidence/b.json', history['restore'])
        self.assertEqual(b['status'], 'FUNCTION_MATCH_RELOCATED')  # unaffected rows untouched

    def test_keep_verdict_or_missing_reason_refuses(self):
        for verdicts in (dict(a='KEEP-STRICT'), dict()):
            state = dict(functions=[row('a')])
            with self.assertRaises(ValueError):
                demote.withdraw(state, ['a'], 'evidence/r.json', review(**verdicts), 'd')

    def test_only_relocated_rows_with_own_masked_proof(self):
        for broken in (row('a', status='FUNCTION_MATCH'), dict(row('a'), prior_masked_proof=None),
                       dict(row('a'), prior_masked_proof=dict(row('a')['prior_masked_proof'], masked_sha256=''))):
            with self.assertRaises(ValueError):
                demote.withdraw(dict(functions=[broken]), ['a'], 'evidence/r.json', review(a='DEMOTE'), 'd')

    def test_masked_proof_follows_a_re_pinned_source(self):
        # The masked identity stays the recorded one: demote() compiles the revised source and must meet it again.
        old = dict(row('a')['prior_masked_proof'], source_sha256='t' * 64)
        state = dict(functions=[dict(row('a'), prior_masked_proof=old)])
        demote.withdraw(state, ['a'], 'evidence/r.json', review(a='DEMOTE'), 'd')
        self.assertEqual(state['functions'][0]['proof'], dict(old, source_sha256='s' * 64))

    def test_symbol_map_takes_only_reviewed_names(self):
        with tempfile.TemporaryDirectory() as d, patch.object(demote, 'ROOT', Path(d)):
            (Path(d) / 'evidence').mkdir()
            (Path(d) / 'evidence/b.json').write_text(json.dumps(dict(functions=dict(a=dict(symbols=dict(_new=dict(rva=0x20)))))))
            r = dict(row('a'), link_symbols=dict(_old='0x20', _f='0x10'),
                     withdrawn_acceptance=[dict(proof=dict(bindings_path='evidence/b.json'))])
            self.assertEqual(demote.current_names(r, dict(r['link_symbols'])), r['link_symbols'])
            renamed = dict(_new='0x20', _f='0x10')
            self.assertEqual(demote.current_names(r, renamed), renamed)
            for bad in (dict(_new='0x24', _f='0x10'),               # another address
                        dict(_other='0x20', _f='0x10'),             # a name the accepted binding does not hold
                        dict(_new='0x10', _f='0x20'),               # exchanged addresses
                        dict(_new='0x20'), dict(renamed, _x='0x20')):
                with self.assertRaises(ValueError):
                    demote.current_names(r, bad)

    def test_unknown_or_duplicate_ids_refuse(self):
        for ids in (['z'], ['a', 'a'], []):
            with self.assertRaises(ValueError):
                demote.withdraw(dict(functions=[row('a')]), ids, 'evidence/r.json', review(a='DEMOTE', z='DEMOTE'), 'd')


if __name__ == '__main__':
    unittest.main()
