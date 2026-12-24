"""A link-plan revision preserves cited bytes, touches only proof provenance, and rolls back on any lost match."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import link_plan_revision as revision
import linked
import repin
from match import digest
from reviewed_evidence import snapshot_path

PLAN, UNITS = 'config/title/link_plan.json', 'config/title/data_units.json'


class LinkPlanRevision(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1] / 'work')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for name in ('config/title', 'evidence', 'work'):
            (self.root / name).mkdir(parents=True)
        self.old = json.dumps(dict(module='TITLE.DLL', target='t', target_sha256='x', toolchain='v', objects=[1])).encode()
        self.new = self.old.replace(b'[1]', b'[2]')
        (self.root / PLAN).write_bytes(self.old)
        (self.root / UNITS).write_bytes(b'{"units": 1}')
        self.plan, self.units = self.root / 'work/plan.json', self.root / 'work/units.json'
        self.plan.write_bytes(self.new)
        self.units.write_bytes(b'{"units": 2}')
        self.bindings = 'evidence/b.json'
        self.write_bindings({PLAN: digest(self.old)})
        self.state = dict(functions=[
            dict(id='user', status='FUNCTION_MATCH_RELOCATED', target='a/ENG1.DLL', source='src/a.c',
                 proof=dict(bindings_path=self.bindings, reference_snapshots={'src/x.c': 'evidence/repin_snapshots/' + 'a' * 64 + '.txt'})),
            dict(id='open', status='CODEGEN_SIMILAR', target='a/ENG1.DLL', source='src/a.c', proof=dict(bindings_path=self.bindings)),
            dict(id='linked', status=linked.STATUS, target='a/TITLE.DLL', source='src/t.c', proof=dict(function_bytes_sha256='bytes', old=1))])
        self.ledger = self.root / 'recovery.json'
        self.save()
        self.equal, self.bytes = True, 'bytes'
        for module, name, value in ((revision, 'ROOT', self.root), (revision, 'STATE', self.ledger), (repin, 'ROOT', self.root),
                                    (revision, 'JOURNAL', self.root / 'work/journal.json'), (linked, 'ROOT', self.root),
                                    (linked, 'STATE', self.ledger), (linked, 'build', self.build),
                                    (linked, 'proof', lambda result, report: dict(function_bytes_sha256=result['function_bytes_sha256'], new=1))):
            p = patch.object(module, name, value)
            p.start()
            self.addCleanup(p.stop)

    def save(self):
        self.ledger.write_text(json.dumps(self.state))

    def write_bindings(self, pins):
        (self.root / self.bindings).write_text(json.dumps(dict(schema=1, evidence_files=pins, functions={})))

    def build(self, module, quiet, original_root):
        self.assertEqual((self.root / PLAN).read_bytes(), self.new)
        return dict(state_sha256=digest(self.ledger.read_bytes()),
                    rows=[dict(id='linked', equal=self.equal, function_bytes_sha256=self.bytes)])

    def apply(self):
        return revision.apply('TITLE.DLL', self.plan, self.units)

    def rows(self):
        return {r['id']: r for r in json.loads(self.ledger.read_text())['functions']}

    def refused(self, message):
        before = self.ledger.read_bytes()
        with self.assertRaisesRegex(ValueError, message):
            self.apply()
        self.assertEqual((self.ledger.read_bytes(), (self.root / PLAN).read_bytes(), (self.root / UNITS).read_bytes()),
                         (before, self.old, b'{"units": 1}'))

    def test_only_provenance_changes_and_old_bytes_stay_readable(self):
        result = self.apply()
        self.assertEqual((result['redirected'], result['linked']), (['user'], ['linked']))
        rows, address = self.rows(), 'evidence/repin_snapshots/' + digest(self.old) + '.txt'
        expected = copy.deepcopy(self.state['functions'])
        expected[0]['proof']['reference_snapshots'][PLAN] = address
        expected[2]['proof'] = dict(function_bytes_sha256='bytes', new=1)
        self.assertEqual(list(rows.values()), expected)
        self.assertEqual(snapshot_path(self.root, PLAN, digest(self.old), {PLAN: address}).read_bytes(), self.old)
        self.assertEqual((self.root / PLAN).read_bytes(), self.new)

    def test_a_lost_linked_match_or_changed_function_bytes_restores_everything(self):
        self.equal = False
        self.refused('loses linked matches')
        self.equal, self.bytes = True, 'other bytes'
        self.refused('loses linked matches')

    def test_a_pin_of_other_bytes_refuses(self):
        self.write_bindings({PLAN: 'f' * 64})
        self.refused('pins other bytes')

    def test_target_or_toolchain_cannot_change(self):
        self.plan.write_bytes(self.new.replace(b'"x"', b'"y"'))
        self.refused('keeps module, target and toolchain')

    def test_an_earlier_redirect_keeps_its_own_address(self):
        kept = 'evidence/repin_snapshots/' + 'e' * 64 + '.txt'
        self.write_bindings({PLAN: 'e' * 64})
        self.state['functions'][0]['proof']['reference_snapshots'][PLAN] = kept
        self.save()
        self.assertEqual(self.apply()['redirected'], [])
        self.assertEqual(self.rows()['user']['proof']['reference_snapshots'][PLAN], kept)

    def test_only_link_configuration_joins_the_snapshot_domain(self):
        address = 'evidence/repin_snapshots/' + 'a' * 64 + '.txt'
        for name in ('config/title/sources.json', 'config/x/../title/link_plan.json', 'config/link_plan.json',
                     'config/eng1/link_plan.json.bak', 'scripts/link_plan.json'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                snapshot_path(self.root, name, 'a' * 64, {name: address})


if __name__ == '__main__':
    unittest.main()
