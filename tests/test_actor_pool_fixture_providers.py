import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from actor_pool_allocators_replay import DATA_PROVIDERS, provider_source
from coordinate_factories_replay import effects_equal


class ActorPoolFixtureProviders(unittest.TestCase):
    def test_external_data_has_only_declared_writable_prefixes(self):
        expected = {
            'g_configuration_dword_71370': ('unsigned long', 4),
            'g_configuration_dword_71388': ('unsigned long', 4),
            'g_configuration_dword_7139c': ('unsigned long', 4),
            'g_configuration_dword_713a4': ('unsigned long', 4),
            'g_kind_info': ('unsigned long', 8),
        }
        for symbol, (ctype, size) in expected.items():
            with self.subTest(symbol=symbol):
                self.assertEqual((DATA_PROVIDERS[symbol]['type'], DATA_PROVIDERS[symbol]['size']),
                                 (ctype, size))

    def test_fixture_declarations_are_explicit_and_writable(self):
        source = provider_source()
        for symbol in DATA_PROVIDERS:
            with self.subTest(symbol=symbol):
                suffix = '[%d];' % DATA_PROVIDERS[symbol]['count'] if DATA_PROVIDERS[symbol].get('count') else ';'
                self.assertIn(symbol + suffix, source)
        self.assertIn('Fixture-only writable providers', source)
        self.assertNotIn('const ', source)

    def test_external_callees_use_recording_providers(self):
        source = provider_source(recording_hooks=True)
        self.assertIn('g_fixture_hook_target[n]=1', source)
        self.assertIn('g_fixture_hook_target[n]=2', source)
        self.assertIn('g_fixture_hook_argument[n]=(unsigned long)actor', source)

    def test_modern_comparison_ignores_only_internal_store_schedule(self):
        native = {
            'writes': [['actor', 4, 4, 10], ['normal.71308', 2, 0]],
            'call_boundaries': [{'target': '_initialize_normal_actor', 'args': [0x61001000],
                                 'memory_sha256': 'seed'}],
            'interventions': [], 'pool_sha256': 'final', 'globals': {'cursor': 0},
            'reads': [['kind', 0]], 'hit': 0, 'entered': {'_spawn_normal': 1},
        }
        source = dict(native, writes=[['normal.71308', 2, 0], ['actor', 4, 4, 10]])
        self.assertTrue(effects_equal(native, source, 'modern'))
        self.assertFalse(effects_equal(native, source, 'vc5'))

        changed_boundary = dict(source, call_boundaries=[dict(native['call_boundaries'][0], args=[0x61001004])])
        changed_state = dict(source, pool_sha256='different-final')
        changed_intervention = dict(source, interventions=[['root', 0x61200000]])
        self.assertFalse(effects_equal(native, changed_boundary, 'modern'))
        self.assertFalse(effects_equal(native, changed_state, 'modern'))
        self.assertFalse(effects_equal(native, changed_intervention, 'modern'))


if __name__ == '__main__':
    unittest.main()
