"""Fresh pinned VC5 source fixtures for ENG1 entry and host forwarding."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import unit_slice
from match import DEFAULT_TOOLCHAIN, digest, verify_toolchain

def context(source, seen=None):
    seen = set() if seen is None else seen
    source = source.resolve()
    if source in seen:
        return seen
    seen.add(source)
    for include in re.findall(r'^\s*#\s*include\s*"([^\"]+)"', source.read_text(), re.M):
        context(source.parent / include, seen)
    return seen

def run(output, wrapper_fixture):
    toolchain = verify_toolchain(DEFAULT_TOOLCHAIN)
    output = output.resolve()
    if not any(output.is_relative_to(ROOT / folder) for folder in ('work', 'build')):
        raise ValueError('Fixture output must be in ignored work/ or build/')
    env = os.environ.copy()
    for key in ('CL', '_CL_', 'LINK', '_LINK_'):
        env.pop(key, None)
    env.update(PATH=str(DEFAULT_TOOLCHAIN / 'bin') + os.pathsep + env.get('PATH', ''),
               INCLUDE=str(DEFAULT_TOOLCHAIN / 'include'), LIB=str(DEFAULT_TOOLCHAIN / 'lib'))
    fixtures = {
        'attachment_callback_order': ['tests/eng1_attachment_callback_order.c',
                                      'src/eng1/attachment_callback_3e220.c'],
        'owned_spawn_callback_order': ['tests/eng1_owned_spawn_callback_order.c',
                                      'src/eng1/owned_spawn_callback_40e20.c'],
        'forest_actor_child_source': ['tests/eng1_forest_actor_child_source.c',
                                     'src/eng1/forest_actor_callback_3ca80.c',
                                     'tests/eng1_classifier_child_spy_alias.c',
                                     'src/eng1/actor_control_tables.c',
                                     'src/eng1/actor_position_classifier_41fd0.c',
                                     'src/shared/actor_unit.c'],
        'entry': ['tests/eng1_entry_semantics.c', 'src/eng1/entry.c',
                  'src/shared/engine_interface_storage.c'],
        'host_wrappers': [str(wrapper_fixture), 'src/eng1/host_wrappers.c'],
        'camera': ['tests/eng1_camera_semantics.c'],
        'host_wrappers_extra': ['tests/eng1_host_wrappers_extra.c', 'src/eng1/host_wrappers_extra.c'],
        'resource_host_forwarders': ['tests/eng1_resource_host_forwarders.c', 'src/eng1/resource_host_forwarders.c'],
        'startup_host_forwarders': ['tests/eng1_startup_host_forwarders.c', 'src/eng1/startup_host_forwarders.c'],
        'audio_host': ['tests/eng1_audio_host.c', 'src/eng1/audio_host.c'],
        'host_control_wrappers': ['tests/eng1_host_control_wrappers.c', 'src/eng1/host_control_wrappers.c'],
        'host_color_callback': ['tests/eng1_host_color_callback.c', 'src/eng1/host_color_callback.c'],
        'geometry': ['tests/eng1_geometry_semantics.c'],
        'mesh_traversal': ['tests/eng1_mesh_traversal.c'],
        'color': ['tests/eng1_color_semantics.c'],
        'program_interpreters': ['tests/eng1_program_interpreters.c',
                                 'src/eng1/interpreters.c', 'src/shared/actor_unit.c'],
        'raw_rng_callback': ['tests/eng1_raw_rng_callback.c', 'src/eng1/host_control_wrappers.c'],
        'default_callbacks': ['tests/eng1_default_callback_semantics.c',
                              'src/eng1/eng1_default_callbacks.c',
                              'src/eng1/default_storage.c',
                              'src/eng1/actor_pipeline_storage.c'],
        'spatial_effects': ['tests/eng1_spatial_effects.c', 'src/eng1/spatial_effects.c'],
        'frame_token_setup': ['tests/eng1_frame_token_setup.c',
                              'src/eng1/frame_token_setup.c', 'src/eng1/frame_token_storage.c'],
        'frame_data_prefixes': ['tests/eng1_frame_data_prefixes.c',
                                'src/eng1/frame_data_prefixes.c', 'src/eng1/incomplete.c'],
        'resource_completion': ['tests/eng1_resource_completion.c', 'src/eng1/resource_completion.c', 'src/eng1/resource_completion_data.c', 'src/eng1/engine_dependency_bridges.c'],
        'cold_start_32b10': ['tests/eng1_cold_start_32b10.c', 'src/eng1/cold_start_32b10.c', 'src/eng1/viewport_state_data.c', 'src/eng1/engine_file_bridge.c', 'src/eng1/dispatcher_bridges.c', 'src/eng1/frame_lifecycle_bridges.c', 'src/eng1/host_wrappers.c', 'src/shared/engine_interface_storage.c', 'src/eng1/runtime_storage.c', 'src/eng1/actor_control_cells.c'],
        'cold_start_32bd0': ['tests/eng1_cold_start_32bd0.c', 'tests/eng1_cold_frame_fixture_state.c', 'src/eng1/cold_start_32bd0.c', 'src/eng1/cold_start_frame_data.c', 'src/eng1/viewport_state_data.c', 'src/shared/engine_interface_storage.c', 'src/eng1/frame_lifecycle_bridges.c'],
        'setup_source_spies': ['tests/eng1_setup_source_spies.c', 'src/eng1/setup_source.c', 'src/eng1/setup_shared_state.c', 'src/eng1/setup_leaf_dependencies.c', 'src/eng1/script_54558_owner.c', 'src/eng1/simulation_data_owners.c'],
        'pool_startup_spies': ['tests/eng1_pool_startup_spies.c', 'src/shared/actor_pools.cpp'],
        'pool_startup_initializers': ['tests/eng1_pool_startup_initializers.c', 'src/shared/actor_pools.cpp'],
        'resource_rebind': ['tests/resource_rebind_semantics.c'],
        'worklist_factories': ['tests/eng1_worklist_factory_spies.c', 'src/eng1/worklist_factories.c', 'src/eng1/worklist_read_guards.c', 'src/shared/actor_pools.cpp'],
        'command_table': ['tests/eng1_command_table.c', 'src/shared/actor_pools.cpp', 'src/eng1/command_table_storage.c', 'src/eng1/engine_file_bridge.c', 'src/shared/engine_interface_storage.c'],
        'forest_entry': ['tests/eng1_forest_entry.c', 'src/eng1/forest_entry.c', 'src/eng1/forest_entry_state_data.c', 'src/eng1/forest_entry_words_data.c', 'src/eng1/actor_pipeline_storage.c'],
        'context_dispatch': ['tests/eng1_context_dispatch.c', 'src/eng1/context_dispatch.c'],
        'cold_runtime_setup': ['tests/eng1_cold_runtime_setup.c', 'src/eng1/cold_sequence_setup.c', 'src/eng1/cold_sequence_storage.c', 'src/eng1/engine_fx_reset.c', 'src/eng1/audio_stop_wrapper.c', 'src/eng1/runtime_storage.c', 'src/eng1/actor_control_cells.c', 'src/shared/engine_fx_storage.c', 'src/eng1/host_wrappers.c'],
        'startup_frame_helpers': ['tests/eng1_startup_frame_helpers.c',
                                  'src/eng1/startup_frame_helpers.c',
                                  'src/eng1/startup_frame_storage.c'],
    }
    spatial_sources = ['src/eng1/spatial_read_guard.c', 'src/eng1/initial_spatial_roots.c', 'src/eng1/incomplete.c']
    fixtures['default_callbacks'] += spatial_sources
    fixtures['spatial_effects'] += spatial_sources
    fixtures['spatial_read_guard'] = ['tests/eng1_spatial_read_guard.c', *spatial_sources[:-1]]
    initial_sources = ['tests/eng1_initial_guard_owner_spies.c', 'src/eng1/initial_read_guards.c', 'src/eng1/initial_custom_roots.c', 'src/eng1/initial_motion_roots.c', 'src/eng1/initial_unreadable_identities.c', 'src/eng1/forest_entry_words_data.c']
    fixtures['default_callbacks'] += [*initial_sources, 'tests/eng1_custom_data_callback_spies.c']
    fixtures['spatial_effects'] += [*initial_sources, 'tests/eng1_custom_data_callback_spies.c']
    fixtures['frame_token_setup'] += [*initial_sources, 'tests/eng1_custom_data_callback_spies.c', 'src/shared/actor_unit.c', 'src/eng1/incomplete.c']
    fixtures['initial_read_guards'] = ['tests/eng1_initial_read_guards.c', *initial_sources, 'src/eng1/frame_token_setup.c', 'src/shared/actor_unit.c']
    guard_sources = ['src/eng1/frame_data_config_word_pool.c', 'src/eng1/read_guard.c',
                     'src/eng1/flags_word_programs.c',
                     'src/eng1/provisional_frame_pairs.c',
                     'src/eng1/shared_selector_assets.c',
                     'src/eng1/finite_frame_prefixes.c']
    guard_sources += ['src/eng1/initial_zero_word_program.c']
    fixtures['program_interpreters'] += guard_sources
    fixtures['program_interpreters'] += ['src/eng1/incomplete.c']
    fixtures['runtime_read_guard'] = ['tests/eng1_runtime_read_guard.c',
                                    'src/eng1/interpreters.c',
                                    'src/shared/actor_unit.c', *guard_sources]
    fixtures['initial_zero_word_runtime'] = ['tests/eng1_initial_zero_word_runtime.c', 'src/eng1/interpreters.c', 'src/shared/actor_unit.c', *guard_sources]
    fixture_flags = {'worklist_factories': ['/DENG1_WORKLIST_GUARD_FIXTURE']}
    startup = ['initialize_normal_actor_pool', 'initialize_middle_actor_pool', 'initialize_alternate_actor_pool']
    initializers = ['initialize_normal_actor', 'initialize_middle_actor', 'initialize_alternate_actor']
    commands = ['reset_command_table', 'initialize_command_table', 'allocate_command']
    pool_functions = {'pool_startup_spies': startup, 'pool_startup_initializers': startup + initializers,
                      'worklist_factories': initializers, 'command_table': commands}
    frames = ['reset_frame_state', 'advance_frame', 'restart_steps', 'select_frame', 'count_chain', 'append_chain']
    motions = ['apply_frame_motion_2d', 'apply_frame_motion_3d']
    unit_functions = {name: {'src/shared/actor_pools.cpp': functions} for name, functions in pool_functions.items()}
    for name in ('forest_actor_child_source', 'program_interpreters', 'runtime_read_guard', 'initial_zero_word_runtime'):
        unit_functions[name] = {'src/shared/actor_unit.c': frames}
    for name in ('frame_token_setup', 'initial_read_guards'):
        unit_functions[name] = {'src/shared/actor_unit.c': motions}
    reports = []
    for name, names in fixtures.items():
        directory = output / name
        directory.mkdir(parents=True, exist_ok=True)
        compiler_temp = directory / 'compiler_temp'
        compiler_temp.mkdir(exist_ok=True)
        env.update(TMP=str(compiler_temp), TEMP=str(compiler_temp))
        units = [ROOT / p for p in names]
        if len({p.stem.lower() for p in units}) != len(units):
            raise ValueError('Fixture object basenames collide: ' + name)
        slices = unit_functions.get(name, {})
        units = [unit_slice.write(ROOT / p, directory, slices[p]) if p in slices else ROOT / p for p in names]
        inputs = {str(p.relative_to(ROOT)):digest(p.read_bytes())
                  for source in units for p in context(source)}
        executable = directory / 'fixture.exe'
        executable.unlink(missing_ok=True)
        command = [str(DEFAULT_TOOLCHAIN / 'bin/cl.exe'), '/nologo', '/O2', '/Gy', '/MT',
                   *fixture_flags.get(name, []), '/Fo' + str(directory) + os.sep, '/Fe' + str(executable),
                   *map(str, units), '/link', '/INCREMENTAL:NO']
        built = subprocess.run(command, cwd=directory, env=env, capture_output=True, text=True, timeout=60)
        (directory / 'compile.log').write_text(built.stdout + built.stderr)
        report = dict(name=name, toolchain=toolchain, command=command,
                      input_sha256=inputs, compile_exit_code=built.returncode)
        if built.returncode == 0:
            tested = subprocess.run([str(executable)], cwd=directory, env=env,
                                    capture_output=True, text=True, timeout=30)
            report.update(exit_code=tested.returncode, stdout=tested.stdout, stderr=tested.stderr,
                          executable_sha256=digest(executable.read_bytes()))
        else:
            report.update(exit_code=None, stdout='', stderr=built.stderr)
        report['inputs_unchanged'] = all(digest((ROOT / p).read_bytes()) == sha
                                         for p, sha in inputs.items())
        (directory / 'report.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
        reports.append(report)
        print(name + ': ' + ('PASS' if report['exit_code'] == 0 and report['inputs_unchanged'] else 'FAIL'))
    result = dict(scope='Adopted reconstructed source with test-only spies; no original code executed, no game or full DLL validation.', fixtures=reports)
    (output / 'report.json').write_bytes((json.dumps(result, indent=2) + '\n').encode())
    return 0 if all(r['exit_code'] == 0 and r['inputs_unchanged'] for r in reports) else 1

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'work/eng1_behavioral/entry_and_wrappers')
    parser.add_argument('--wrapper-fixture', type=Path, default=Path('tests/eng1_host_wrappers.c'))
    args = parser.parse_args()
    raise SystemExit(run(args.output, args.wrapper_fixture))
