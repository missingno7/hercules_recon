"""Synthetic provider/projection regressions; no compiler or oracle execution."""
import json
import os
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))
import census
import port_providers as providers
from test_matching import make_coff, workspace_temporary_directory


class PortProviderTests(unittest.TestCase):
    def setUp(self):
        self.directory = workspace_temporary_directory('port-providers-')
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.build = self.root / 'work/build'
        self.build.mkdir(parents=True)
        self.source = self.root / 'src/eng1/sample.c'
        self.source.parent.mkdir(parents=True)
        self.source.write_text('int sample(void) { return 0; }\n')
        self.row = dict(id='eng1.sample', source='src/eng1/sample.c', symbol='_sample',
                        target='ENG1.DLL', rva='0x1000', status='FUNCTION_MATCH',
                        flags=['/O2'], proof={'source_sha256': providers.sha(self.source)}, link_symbols={})
        self.rows = [self.row]
        self.selection = {'functions': [], 'symbol_aliases': {}}
        self.units = []

    def add_unit(self, path=None, text=None, symbol='_sample', definitions='', forced=''):
        path = path or self.source
        path.parent.mkdir(parents=True, exist_ok=True)
        if text is not None:
            path.write_text(text)
        obj = self.build / 'hercules_eng1_objects.dir/RelWithDebInfo' / (path.stem + '.obj')
        obj.parent.mkdir(parents=True, exist_ok=True)
        make_coff(obj)
        if symbol != '_sample':
            data = bytearray(obj.read_bytes())
            offset = struct.unpack_from('<I', data, 8)[0]
            self.assertLessEqual(len(symbol), 8)
            data[offset:offset + 8] = symbol.encode().ljust(8, b'\0')
            obj.write_bytes(data)
        self.units.append((path, definitions, forced))
        return obj

    def audit(self):
        config = self.root / 'config/eng1/sources.json'
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps(self.selection))
        state = {'functions': self.rows}
        (self.root / 'recovery.json').write_text(json.dumps(state))
        content = '<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003"><ItemGroup>'
        for path, definitions, forced in self.units:
            content += f'<ClCompile Include="{path.as_posix()}"><PreprocessorDefinitions>{definitions}</PreprocessorDefinitions><ForcedIncludeFiles>{forced}</ForcedIncludeFiles></ClCompile>'
        content += '</ItemGroup></Project>'
        (self.build / 'hercules_eng1_objects.vcxproj').write_text(content)
        return providers.audit(self.root, self.build, state)

    def result(self, report):
        return report['rows'][0]['result']

    def test_exact_canonical_body_passes_without_compilation(self):
        self.add_unit()
        with patch.object(census, 'compile_source', side_effect=AssertionError('compiler forbidden')):
            report = self.audit()
        self.assertTrue(report['passed'])
        self.assertEqual(self.result(report), 'provider_equal')

    def test_line_marker_does_not_authorize_added_accessor(self):
        generated = self.build / 'projected.c'
        self.add_unit(generated, f'#line 1 "{self.source.as_posix()}"\nint sample(void) {{ return guarded_script_value(0); }}\n')
        report = self.audit()
        self.assertFalse(report['passed'])
        self.assertEqual(self.result(report), 'body_mismatch')

    def write_adapter_exception(self):
        path = self.root / 'config/port_provider_exceptions.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({'schema': 1, 'projection_rules': [
            {'kind': 'adapter_alias', 'ids': ['eng1.sample'], 'before': 'fread', 'after': 'scene_fread',
             'reason': 'probe-only edge adapter'}]}))

    def test_inactive_edge_adapter_checks_unadapted_body(self):
        self.source.write_text('int sample(void) { return fread(0); }\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        self.write_adapter_exception()
        self.add_unit()
        self.assertEqual(self.result(self.audit()), 'provider_equal')

    def test_active_edge_adapter_with_other_binding_fails(self):
        self.source.write_text('int sample(void) { return fread(0); }\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        self.write_adapter_exception()
        self.add_unit(definitions='fread=other_fread')
        report = self.audit()
        self.assertFalse(report['passed'])
        self.assertNotEqual(self.result(report), 'provider_equal')

    def test_wrong_provider_even_equal_body_fails(self):
        self.add_unit(self.root / 'src/eng1/other.c', 'int sample(void) { return 0; }\n')
        self.assertEqual(self.result(self.audit()), 'source_mismatch')

    def test_documented_alias_resolves_core_body(self):
        self.selection['symbol_aliases']['sample'] = dict(provider='other', original_rva='0x1000', evidence='fixture')
        self.add_unit(self.build / 'projection.c', f'#line 1 "{self.source.as_posix()}"\nint other(void) {{ return 0; }}\n', '_other')
        self.assertEqual(self.result(self.audit()), 'provider_equal')

    def test_documented_alias_chain_remains_one_provider(self):
        self.selection['symbol_aliases'] = dict(sample=dict(provider='middle', original_rva='0x1000', evidence='fixture'),
                                              middle=dict(provider='other', original_rva='0x1000', evidence='fixture'))
        self.add_unit(self.build / 'projection.c', f'#line 1 "{self.source.as_posix()}"\nint other(void) {{ return 0; }}\n', '_other')
        self.assertEqual(self.result(self.audit()), 'provider_equal')

    def test_distinct_symbols_at_same_native_entry_are_ambiguous(self):
        self.add_unit()
        self.selection['functions'] = [dict(symbol='_other', rva='0x1000', source='src/eng1/other.c')]
        self.add_unit(self.root / 'src/eng1/other.c', 'int other(void) { return 0; }\n', '_other')
        self.assertEqual(self.result(self.audit()), 'ambiguous_provider')

    def test_same_offset_public_aliases_are_one_physical_provider(self):
        obj = self.add_unit()
        data = bytearray(obj.read_bytes())
        offset = struct.unpack_from('<I', data, 8)[0]
        symbol = struct.pack('<8sIhHBB', b'_other\0\0', 0, 1, 0x20, 2, 0)
        data[offset + 18:offset + 18] = symbol
        struct.pack_into('<I', data, 12, 2)
        obj.write_bytes(data)
        self.selection['functions'] = [dict(symbol='_other', rva='0x1000', source='src/eng1/sample.c')]
        report = self.audit()
        self.assertTrue(report['passed'])
        self.assertEqual(set(report['rows'][0]['providers'][0]['symbols']), {'_sample', '_other'})

    def test_link_map_selects_actual_member_not_static_library_duplicate(self):
        self.add_unit()
        self.add_unit(self.root / 'src/eng1/copy.c', 'int sample(void) { return 0; }\n')
        maps = self.build / 'RelWithDebInfo'
        maps.mkdir()
        (maps / 'hercules_eng1_diagnostic.map').write_text(' 0001:00000000 _sample 10001000 f sample.obj\n')
        report = self.audit()
        self.assertTrue(report['passed'])
        self.assertEqual(len(report['rows'][0]['unselected_definitions']), 1)

    def test_newer_local_include_rejects_stale_object(self):
        header = self.source.parent / 'value.h'
        header.write_text('#define VALUE 0\n')
        self.source.write_text('#include "value.h"\nint sample(void) { return VALUE; }\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        obj = self.add_unit()
        future = obj.stat().st_mtime_ns + 1_000_000
        os.utime(header, ns=(future, future))
        self.assertEqual(self.result(self.audit()), 'stale_object')

    def test_global_alias_cannot_hide_a_different_known_code_entry(self):
        self.source.write_text('int sample(void) { return original(); }\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        self.row['link_symbols'] = {'_original': '0x1100'}
        self.selection['functions'] = [dict(symbol='_original', rva='0x1100', source='src/eng1/sample.c'),
                                      dict(symbol='_changed', rva='0x1200', source='src/eng1/sample.c')]
        self.selection['symbol_aliases']['original'] = dict(provider='changed', original_rva='0x1100', evidence='fixture')
        self.add_unit(self.build / 'projected.c', f'#line 1 "{self.source.as_posix()}"\nint sample(void) {{ return changed(); }}\n')
        report = self.audit()
        self.assertFalse(report['passed'])
        self.assertIn('code alias changes recorded entry', report['rows'][0]['reason'])

    def test_unselected_sliced_function_does_not_fail(self):
        report = self.audit()
        self.assertTrue(report['passed'])
        self.assertEqual(self.result(report), 'absent_unselected')

    def test_map_public_without_its_compiled_provider_is_not_sliced_absence(self):
        obj = self.add_unit()
        obj.unlink()
        maps = self.build / 'RelWithDebInfo'
        maps.mkdir()
        (maps / 'hercules_eng1_diagnostic.map').write_text(' 0001:00000000 _sample 10001000 f sample.obj\n')
        report = self.audit()
        self.assertFalse(report['passed'])
        self.assertEqual(self.result(report), 'unaccounted_linked_provider')

    def test_explicit_project_exclusion_ignores_leftover_object(self):
        self.add_unit()
        self.audit()
        project = self.build / 'hercules_eng1_objects.vcxproj'
        text = project.read_text().replace('</ClCompile>', '<ExcludedFromBuild>true</ExcludedFromBuild></ClCompile>')
        project.write_text(text)
        report = providers.audit(self.root, self.build, {'functions': self.rows})
        self.assertTrue(report['passed'])
        self.assertEqual(self.result(report), 'absent_unselected')

    def test_host_rows_without_any_built_host_profile_fail_incomplete(self):
        self.row['id'] = 'exe.sample'
        report = self.audit()
        self.assertFalse(report['passed'])
        self.assertEqual(report['host_profile'], 'unbuilt')
        self.assertIn('no built compiler objects', report['errors'][0]['reason'])

    def test_included_body_is_attributed_to_canonical_donor(self):
        probe = self.build / 'probe.c'
        self.add_unit(probe, f'#include "{self.source.as_posix()}"\n')
        report = self.audit()
        self.assertEqual(self.result(report), 'provider_equal')
        self.assertEqual(report['rows'][0]['body']['body_file'], 'src/eng1/sample.c')

    def test_selected_project_condition_excludes_wrong_include(self):
        wrong = self.source.parent / 'wrong.c'
        wrong.write_text('int sample(void) { return guarded(); }\n')
        self.source.write_text('#if GAME_SMOKE\n#include "wrong.c"\n#else\nint sample(void) { return 0; }\n#endif\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        self.add_unit(definitions='GAME_SMOKE=0')
        self.assertEqual(self.result(self.audit()), 'provider_equal')

    def test_unreviewed_object_macro_accessor_fails(self):
        self.source.write_text('int sample(void) { return VALUE; }\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        generated = self.build / 'projected.c'
        self.add_unit(generated, f'#define VALUE guarded(0)\n#line 1 "{self.source.as_posix()}"\nint sample(void) {{ return VALUE; }}\n')
        self.assertEqual(self.result(self.audit()), 'body_mismatch')

    def test_rogue_forced_header_cannot_redirect_unchanged_source(self):
        self.source.write_text('int sample(void) { return original_helper(); }\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        forced = self.root / 'forced.h'
        forced.write_text('#define original_helper alternate_helper\n')
        self.add_unit(forced=str(forced))
        settings = {'ForcedIncludeFiles': [str(forced)]}
        canonical = providers.project_context(self.root, self.source, settings, canonical=True)
        actual = providers.project_context(self.root, self.source, settings)
        _, _, left, lm = providers.find_body(canonical, {'sample'})
        _, _, right, rm = providers.find_body(actual, {'sample'})
        self.assertNotEqual(providers.expand_objects(left, lm), providers.expand_objects(right, rm))
        self.assertEqual(self.result(self.audit()), 'body_mismatch')

    def test_rogue_nested_function_macro_is_not_hidden(self):
        self.source.write_text('#define READ(x) helper(x)\nint sample(void) { return READ(0); }\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        forced = self.root / 'forced.h'
        forced.write_text('#define helper(x) guarded(x)\n')
        self.add_unit(forced=str(forced))
        report = self.audit()
        self.assertEqual(self.result(report), 'body_mismatch')
        self.assertIn('helper', report['rows'][0]['body']['changed_function_macros'])

    def test_forced_historical_switch_on_modern_compiler_fails(self):
        self.source.write_text('int sample(void) {\n#if HERC_VC5\nreturn 1;\n#else\nreturn 0;\n#endif\n}\n')
        forced = self.root / 'forced.h'
        forced.write_text('#define HERC_VC5 1\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        self.add_unit(forced=str(forced))
        actual = providers.project_context(self.root, self.source, {'ForcedIncludeFiles': [str(forced)]})
        self.assertTrue(actual.errors)
        with self.assertRaisesRegex(ValueError, 'compatibility switch'):
            providers.project_context(self.root, self.source, {'PreprocessorDefinitions': ['HERC_VC5=1']})
        self.assertFalse(self.audit()['passed'])

    def test_changed_proof_context_is_not_hidden_by_equal_live_contexts(self):
        header = self.source.parent / 'value.h'
        header.write_text('#define VALUE 0\n')
        self.row['proof']['context_sha256'] = {'src/eng1/value.h': providers.sha(header)}
        header.write_text('#define VALUE 1\n')
        self.source.write_text('#include "value.h"\nint sample(void) { return VALUE; }\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        self.add_unit()
        self.assertEqual(self.result(self.audit()), 'stale_ledger_source')

    def test_local_macro_definition_is_checked_at_its_use(self):
        self.source.write_text('int sample(void) {\n#define V(x) ((x)+1)\nreturn V(0);\n#undef V\n}\n')
        self.row['proof']['source_sha256'] = providers.sha(self.source)
        self.add_unit()
        self.assertEqual(self.result(self.audit()), 'provider_equal')

    def test_stale_strict_pin_fails_but_reconstructed_pin_is_diagnostic(self):
        self.add_unit()
        self.row['proof']['source_sha256'] = '0' * 64
        self.assertEqual(self.result(self.audit()), 'stale_ledger_source')
        self.row['status'] = 'RECONSTRUCTED'
        report = self.audit()
        self.assertEqual(self.result(report), 'provider_equal')
        self.assertEqual(report['rows'][0]['recorded_source_pin']['classification'], 'historical_reconstructed_diagnostic')

    def test_census_port_route_never_calls_historical_compiler(self):
        self.add_unit()
        self.audit()
        with patch.object(census, 'ROOT', self.root), patch.object(census, 'compile_source', side_effect=AssertionError('compiler forbidden')), \
             patch.object(sys, 'argv', ['census.py', '--port-build', str(self.build), '--output', 'work/receipt.json']):
            with self.assertRaises(SystemExit) as result:
                census.main()
        self.assertEqual(result.exception.code, 0)
        self.assertTrue(json.loads((self.root / 'work/receipt.json').read_text())['passed'])


class SharedStorageProjectionTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / 'port/cmake'))
        from eng1_sources import shared_views
        self.project = shared_views
        self.directory = workspace_temporary_directory('shared-storage-')
        self.addCleanup(self.directory.cleanup)
        self.output = Path(self.directory.name).resolve()

    def test_title_projection_selects_original_cells_without_neighbor_storage(self):
        config = json.loads((ROOT / 'config/eng1/sources.json').read_bytes())
        selection = {'shared_storage_projections': config['shared_storage_projections']}
        paths, omissions = self.project(ROOT, self.output, selection, {'functions': []})
        self.assertEqual(len(paths), 1)
        view, donor = paths[0]
        self.assertEqual(donor, ROOT / 'src/title/r17ad0.c')
        text = view.read_text(encoding='utf-8')
        self.assertIn('TitlePair8 *g_render_pair_cursor;', text)
        self.assertIn('int *g_2bb28;', text)
        self.assertNotIn('g_2bb24', text)
        self.assertNotIn('g_2b720', text)
        self.assertEqual(omissions, {})

    def test_storage_projection_rejects_missing_or_ambiguous_definition(self):
        source = self.output / 'owner.c'
        selection = {'shared_storage_projections': {'owner.c': {'storage': ['cell']}}}
        for text in ('extern int cell;\n', 'int cell;\nint cell;\n'):
            with self.subTest(source=text):
                source.write_text(text, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'review shared storage owner'):
                    self.project(self.output, self.output, selection, {'functions': []})


if __name__ == '__main__':
    unittest.main()
