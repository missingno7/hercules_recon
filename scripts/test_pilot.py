"""Compile/run a historical-VC5 harness containing reconstructed source only."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import unit_slice
from env import ROOT
from match import DEFAULT_TOOLCHAIN, compile_source, digest, verify_toolchain
from coff import COFF
from refinery_forms import function_text, replace_function
from unit_parts import part


SUITES = {
    "host_frame_adapters": [part("src/pc/host_frame_adapters.c"), part("src/pc/host_mode_packet.c"), part("src/pc/host_zero_callback.c")],
    "host_mode_packet": [part("src/pc/host_mode_packet.c")],
    "host_frame_protocol": ["src/pc/host_file_prepare.c", "src/pc/host_file_open_close.c", part("src/pc/host_setup.c"), part("src/pc/virtual_file.c"), part("src/pc/host_callback_protocol.c"), "src/pc/host_callback_protocol_externs.h", "src/shared/resource_context.h", "src/shared/engine_interface.h"],
    "frame_configuration": ["src/shared/actor_pools.cpp", "src/eng1/context_defaults.c", "src/eng1/actor_pipeline_storage.h", "src/shared/frame_configuration_row.h", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "frame_lifecycle_bridges": ["src/eng1/frame_lifecycle_bridges.c", "src/shared/frame_lifecycle_bridges.h", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "frame_bootstrap_family": ["src/shared/actor_pools.cpp", "src/eng1/context_defaults.c", "src/eng1/actor_pipeline_storage.h", "src/eng1/engine_file_bridge.c", "src/eng1/frame_bootstrap_family.c", "src/eng1/frame_lifecycle_bridges.c", "src/shared/frame_lifecycle_bridges.h", "src/shared/frame_configuration_row.h", "src/eng1/dispatcher_bridges.c", "src/eng1/frame_chain_bridge.c", part("src/pc/frame_chain_write.c"), "src/shared/engine_dispatch_externs.h", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "frame_chain_pipeline": [part("src/pc/frame_chain_write.c"), "src/eng1/frame_chain_bridge.c", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "frame_chain_writer": [part("src/pc/frame_chain_write.c")],
    "engine_control": ["src/eng1/sound_od.c", "src/eng1/runtime_views.h", "src/shared/engine_interface.h", "src/shared/resource_context.h", "src/shared/resource_record.h"],
    "callback_pipeline": ["src/eng1/dispatcher_bridges.c", part("src/pc/host_callback_protocol.c"), "src/pc/host_callback_protocol_externs.h", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "host_callback_protocol": [part("src/pc/host_callback_protocol.c"), "src/pc/host_callback_protocol_externs.h", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "dispatcher_bridges": ["src/eng1/dispatcher_bridges.c", "src/eng1/engine_file_bridge.c", "src/eng1/engine_dependency_bridges.c", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "engine_dispatch": ["src/shared/engine_dispatch.c", "src/shared/engine_dispatch_externs.h", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "resource_pool_pipeline": ['src/eng1/engine_file_bridge.c', 'src/eng1/engine_dependency_bridges.c', 'src/shared/resource_rebind.c', 'src/pc/host_pool_repaired.c', 'src/pc/host_pool_lifecycle_repaired.c', 'src/pc/host_pool_counts.c', 'src/pc/pool_reverse_copy.c', 'src/pc/host_diagnostic.c', 'src/shared/engine_interface.h', 'src/shared/resource_context.h'],
    "resource_rebind": ["src/shared/resource_rebind.c", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "engine_dependency_bridges": ["src/eng1/engine_dependency_bridges.c", "src/eng1/engine_file_bridge.c", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "host_archive_pipeline": ["src/pc/host_file_prepare.c", "src/pc/host_file_callbacks.c", "src/pc/host_file_open_close.c", "src/pc/archive_array_prefixes.c", part("src/pc/virtual_file.c"), "src/pc/archive_positions.c", "src/pc/archive_backend.c", "src/pc/archive_read.c", "src/pc/archive_lifecycle.c", "src/pc/archive_shutdown.c", "src/pc/archive_names.c", part("src/pc/exe_helpers.c"), part("src/pc/interface_callbacks.c"), "src/pc/host_diagnostic.c", "src/shared/resource_context.h", "src/shared/engine_interface.h"],
    "host_file_service": ["src/pc/host_file_prepare.c", "src/pc/host_file_callbacks.c", "src/pc/host_file_open_close.c", "src/shared/resource_context.h", "src/shared/engine_interface.h"],
    "engine_file_bridge": ["src/eng1/engine_file_bridge.c", "src/shared/engine_interface.h", "src/shared/resource_context.h"],
    "pilot": ["src/title/pilot.c"],
    "shared": ["src/shared/actor_pools.cpp", "src/shared/actor_unit.c", "src/shared/action_unit.c"],
    "engine": ["src/shared/actor_unit.c", "src/shared/action_unit.c"],
    "macro": ["src/shared/actor_unit.c"],
    "frame_state": ["src/shared/actor_unit.c"],
    "refinery_blind": ["prototypes/reconstruction/refinery_blind.c"],
    "effect_state": ["src/shared/effect_state.c"],
    "linked_particle": ["src/shared/linked_particle.c"],
    "actor_continuation": ["src/eng1/actor_continuation.c"],
    "release_actor": ["src/shared/actor_pools.cpp"],
    "clear_actor": ["src/shared/clear_actor.c"],
    "state_helpers": ["src/eng1/cleanup_helpers_writers.c"],
    "remove_actor": ["src/shared/actor_pools.cpp"],
    "resource_cleanup": ["src/eng1/cleanup_helpers_writers.c"],
    "resource_callbacks": ["src/eng1/resource_callbacks.c", "src/shared/resource_context.h"],
    "resource_metadata": ["src/shared/render_unit.cpp", "src/shared/resource_record.h"],
    "resource_destroy": ["src/title/u048a0.c", "src/title/title_slots.h"],
    "resource_readiness": ["src/title/u048a0.c", "src/title/title_engine.h", "src/shared/resource_context.h"],
    "resource_provider": ["src/shared/resource_provider.c", "src/shared/resource_record.h", "src/shared/resource_context.h"],
    "virtual_file": [part("src/pc/virtual_file.c")],
    "archive_positions": ["src/pc/archive_positions.c"],
    "archive_backend": ["src/pc/archive_backend.c", "src/pc/archive_read.c"],
    "archive_lifecycle": ["src/pc/archive_lifecycle.c", "src/pc/archive_shutdown.c"],
    "archive_pipeline": ["src/pc/archive_array_prefixes.c", part("src/pc/virtual_file.c"), "src/pc/archive_positions.c", "src/pc/archive_backend.c", "src/pc/archive_read.c", "src/pc/archive_lifecycle.c", "src/pc/archive_shutdown.c", "src/pc/archive_names.c", part("src/pc/exe_helpers.c")],
    "archive_names": ["src/pc/archive_names.c", part("src/pc/exe_helpers.c")],
    "token_release": ["src/eng1/cleanup_helpers_writers.c"],
    "action_registry": ["src/shared/action_unit.c"],
    "action_registry_writers": ["src/shared/action_unit.c"],
    "registry_allocation": ["src/shared/action_unit.c"],
    "actor_factories": ["src/shared/actor_pools.cpp"],
    "host_pool": ["src/pc/host_pool_repaired.c"],
    "actor_pool_reset_basic": ["src/shared/actor_pools.cpp"],
    "actor_pool_reset": ["src/shared/actor_pools.cpp"],
    "actor_pools": ["src/shared/actor_pools.cpp"],
    "host_pool_lifecycle": ["src/pc/host_pool_lifecycle_repaired.c"],
    "host_arena_reset": ["src/pc/host_arena_reset.c"],
    "host_pool_shrink": ["src/pc/host_pool_shrink.c"],
    "host_pool_counts": ["src/pc/host_pool_counts.c"],
    "host_reverse_boundary": ["tests/host_reverse_boundary_semantics.c"],
    "pool_reverse_copy": ["src/pc/pool_reverse_copy.c"],
}

# Most fixtures include one reconstructed source directly. Integration fixtures
# link actual separate translation units instead of replacing callees.
EXTRA_UNITS = {
    "archive_backend": ["src/pc/archive_read.c"],
    "archive_lifecycle": ["src/pc/archive_shutdown.c"],
    "archive_names": [part("src/pc/exe_helpers.c")],
    "host_frame_adapters": [part("src/pc/host_frame_adapters.c"), part("src/pc/host_mode_packet.c"), part("src/pc/host_zero_callback.c")],
    "host_mode_packet": [part("src/pc/host_mode_packet.c")],
    "host_frame_protocol": ["src/pc/host_file_prepare.c", "src/pc/host_file_open_close.c", part("src/pc/host_setup.c"), part("src/pc/virtual_file.c"), part("src/pc/host_callback_protocol.c")],
    "frame_configuration": ["src/shared/actor_pools.cpp", "src/eng1/context_defaults.c"],
    "frame_lifecycle_bridges": ["src/eng1/frame_lifecycle_bridges.c"],
    "frame_bootstrap_family": ["src/shared/actor_pools.cpp", "src/eng1/context_defaults.c", "src/eng1/engine_file_bridge.c", "src/eng1/frame_bootstrap_family.c", "src/eng1/frame_lifecycle_bridges.c", "src/eng1/dispatcher_bridges.c", "src/eng1/frame_chain_bridge.c", part("src/pc/frame_chain_write.c")],
    "frame_chain_pipeline": [part("src/pc/frame_chain_write.c"), "src/eng1/frame_chain_bridge.c"],
    "frame_chain_writer": [part("src/pc/frame_chain_write.c")],
    "engine_control": ["src/eng1/sound_od.c"],
    "resource_destroy": ["src/title/u048a0.c"],
    "resource_readiness": ["src/title/u048a0.c"],
    "callback_pipeline": ["src/eng1/dispatcher_bridges.c", part("src/pc/host_callback_protocol.c")],
    "host_callback_protocol": [part("src/pc/host_callback_protocol.c")],
    "engine_dispatch": ["src/shared/engine_dispatch.c"],
    "resource_pool_pipeline": [s for s in SUITES["resource_pool_pipeline"] if s.endswith(".c")],
    "host_archive_pipeline": [s for s in SUITES["host_archive_pipeline"] if str(s).endswith(".c") and s != "src/pc/archive_array_prefixes.c"],
    "host_file_service": ["src/pc/host_file_prepare.c", "src/pc/host_file_callbacks.c", "src/pc/host_file_open_close.c"],
    "action_registry_writers": ["src/shared/action_unit.c"],
    "actor_factories": ["src/shared/actor_pools.cpp"],
    "release_actor": ["src/shared/actor_pools.cpp"],
    "remove_actor": ["src/shared/actor_pools.cpp"],
    "actor_pools": ["src/shared/actor_pools.cpp"],
    "actor_pool_reset_basic": ["src/shared/actor_pools.cpp"],
    "actor_pool_reset": ["src/shared/actor_pools.cpp"],
    "archive_pipeline": SUITES["archive_pipeline"],
    "shared": SUITES["shared"],
    "engine": SUITES["engine"],
    "macro": SUITES["macro"],
    "frame_state": SUITES["frame_state"],
    "action_registry": SUITES["action_registry"],
    "registry_allocation": SUITES["registry_allocation"],
    "resource_metadata": ["src/shared/render_unit.cpp"],
}

# The functions of the shared actor units that each fixture tests; it supplies the other ones itself.
UNIT_FUNCTIONS = {
    "frame_configuration": {
        "src/shared/actor_pools.cpp": ["configure_actor_pools"],
    },
    "frame_bootstrap_family": {
        "src/shared/actor_pools.cpp": ["configure_actor_pools"],
    },
    "actor_factories": {
        "src/shared/actor_pools.cpp": ["spawn_normal", "spawn_kind"],
    },
    "release_actor": {
        "src/shared/actor_pools.cpp": ["release_actor"],
    },
    "remove_actor": {
        "src/shared/actor_pools.cpp": ["remove_actor", "remove_actor_variant"],
    },
    "actor_pools": {
        "src/shared/actor_pools.cpp": ["allocate_normal_actor", "allocate_alternate_actor", "initialize_normal_actor", "initialize_middle_actor",
            "initialize_alternate_actor"],
    },
    "actor_pool_reset_basic": {
        "src/shared/actor_pools.cpp": ["reset_normal_actor_pool", "reset_middle_actor_pool", "reset_alternate_actor_pool", "allocate_normal_actor",
            "allocate_middle_actor", "allocate_alternate_actor", "initialize_normal_actor",
            "initialize_middle_actor", "initialize_alternate_actor"],
    },
    "actor_pool_reset": {
        "src/shared/actor_pools.cpp": ["reset_normal_actor_pool", "reset_middle_actor_pool", "reset_alternate_actor_pool",
            "initialize_normal_actor", "initialize_middle_actor", "initialize_alternate_actor"],
    },
    "shared": {
        "src/shared/actor_pools.cpp": ["clear_command_high_bit"],
        "src/shared/actor_unit.c": ["measure_relative_vector", "bounds_overlap"],
        "src/shared/action_unit.c": ["remove_counted_value", "advance_planar_motion", "advance_vertical_motion", "advance_object_motion"],
    },
    "engine": {
        "src/shared/actor_unit.c": ["apply_frame_motion_2d", "apply_frame_motion_3d", "bounds_overlap", "planar_bounds_overlap",
            "measure_relative_vector", "measure_absolute_vector", "measure_xz_vector"],
        "src/shared/action_unit.c": ["advance_target_motion"],
    },
    "macro": {
        "src/shared/actor_unit.c": ["reset_frame_state", "advance_frame", "restart_steps", "select_frame", "change_kind", "create_command",
            "count_chain", "append_chain", "unlink_12c", "detach_attachment", "detach_child",
            "detach_buffer", "insert_scene", "unlink_0e4", "find_tag", "hide_and_unlink"],
    },
    "frame_state": {
        "src/shared/actor_unit.c": ["reset_frame_state", "advance_frame", "restart_steps", "select_frame", "count_chain", "append_chain"],
    },
    "action_registry": {
        "src/shared/action_unit.c": ["acquire_pending_action_group", "release_pending_action"],
    },
    "action_registry_writers": {
        "src/shared/action_unit.c": ["retire_pending_action_group", "append_normal_action", "append_kind_action"],
    },
    "resource_metadata": {
        "src/shared/render_unit.cpp": ["resource_metadata_pointer"],
    },
    "registry_allocation": {
        "src/shared/action_unit.c": ["initialize_pending_action_groups"],
    },
}


def harness(source, output):
    """The harness; a former fragment that it includes is the part of its unit (scripts/unit_parts.py)."""
    text = source.read_text(encoding='utf-8')
    units = {u: part(u) for u in re.findall(r'#include "\.\./(src/[\w/]+\.c(?:pp)?)"', text)}
    if all(p == ROOT / u for u, p in units.items()):
        return source
    text = re.sub(r'#include "\.\./([\w/.]+)"', lambda m: '#include "' + units.get(m[1], ROOT / m[1]).as_posix() + '"', text)
    text = re.sub(r'#include "([\w.]+)"', lambda m: '#include "' + (source.parent / m[1]).as_posix() + '"'
                  if (source.parent / m[1]).is_file() else m[0], text)
    resolved = output / source.name
    resolved.write_text(text, encoding='utf-8', newline='\n')
    return resolved


def notification_fixture(source, output, toolchain):
    """Keep unrelated host setup dependencies out of this bounded fixture.

    Omit other definitions in an ignored projection, then require the complete
    notification contribution to equal its fresh canonical source contribution.
    The game unit and its four-argument interface remain unchanged.
    """
    flags = ['/O2', '/ML']
    original, _ = compile_source(source, flags, toolchain)
    original_coff = COFF(original)
    symbol = '_host_frame_notify_zero'
    text = source.read_text()
    for row in original_coff.symbols.values():
        if row['section'] > 0 and row['type'] & 0x20 and row['name'] != symbol:
            body = function_text(text, row['name'][1:])
            text = replace_function(text, row['name'][1:], body[:body.index('{')].rstrip() + ';')
    projected = output / 'host_setup_notification.c'
    # Resolve the original literal headers from the projection's ignored folder.
    text = text.replace('#include "host_setup_storage.h"',
                        '#include "' + (source.parent / 'host_setup_storage.h').as_posix() + '"')
    projected.write_text(text, newline='\n')
    candidate, _ = compile_source(projected, flags, toolchain)
    left, right = original_coff.function(symbol), COFF(candidate).function(symbol)
    if any(left[k] != right[k] for k in ('data', 'size', 'flags', 'relocations')):
        raise ValueError('Notification fixture changed its complete canonical contribution')
    return projected, dict(source=source.relative_to(ROOT).as_posix(),
                           source_sha256=digest(source.read_bytes()),
                           projection_sha256=digest(projected.read_bytes()),
                           complete_contribution_equal=True, function=symbol,
                           bytes=left['size'])


def engine_control_fixture(source, output):
    text = source.read_text(encoding='utf-8')
    # Locate function definitions only at file scope. A regex over lines also sees
    # nested `if` and `switch` statements as apparent function headers.
    token_re = re.compile(r'(?m)^[ \t]*\#(?:[^\n]*\\\r?\n)*[^\n]*|//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_]\w*|0[xX][\da-fA-F]+[uUlL]*|\d+[uUlL]*|->|\S')
    tokens = [(m.group(), m.start(), m.end()) for m in token_re.finditer(text)
              if not m.group().startswith(('#', '//', '/*', '"', "'"))]
    definitions = []
    braces = 0
    for i, (value, start, _) in enumerate(tokens):
        if braces == 0 and re.fullmatch(r'[A-Za-z_]\w*', value) and i + 1 < len(tokens) and tokens[i + 1][0] == '(':
            depth = 1
            j = i + 2
            while j < len(tokens) and depth:
                depth += (tokens[j][0] == '(') - (tokens[j][0] == ')')
                j += 1
            k = j
            while k < len(tokens) and tokens[k][0] not in ('{', ';', '=') and k < j + 8:
                k += 1
            if k < len(tokens) and tokens[k][0] == '{':
                body_depth = 1
                z = k + 1
                while z < len(tokens) and body_depth:
                    body_depth += (tokens[z][0] == '{') - (tokens[z][0] == '}')
                    z += 1
                if body_depth == 0:
                    line_start = text.rfind('\n', 0, start) + 1
                    definitions.append((value, line_start, tokens[z - 1][2]))
        if value == '{':
            braces += 1
        elif value == '}':
            braces = max(0, braces - 1)
    if not any(symbol == 'game_state_60f9' for symbol, _, _ in definitions):
        raise ValueError('canonical game_state_60f9 body was not found')
    for symbol, start, end in reversed(definitions):
        if symbol == 'game_state_60f9':
            continue
        removed = text[start:end]
        text = text[:start] + ''.join('\n' if ch == '\n' else ' ' for ch in removed) + text[end:]
    macros = '''
#define title_0c2d0 host_cancel
#define title_0c280 host_two_argument
#define title_0c330 host_free_allocation
#define dispatch_local_1f220 resource_cleanup
#define demo_title_646c resource_helper_646c
#define title_0c5c0 host_worker
#define title_0c3d0 host_two_argument_update
#define title_0c6e0 host_register_callback_a
#define dispatch_engine_2cc40 host_register_callback_b
#define title_0c6d0 host_reset_resource
#define dispatch_engine_2cc30 host_clean
#define fx_clear_all_8117 engine_init
#define title_0c2f0 host_poll
#define fx_update_666b resource_test
#define title_0c480 host_busy_callback
#define title_0c270 host_zero_argument
#define g_frame_word_6ee84 g_control_threshold
#define g_dispatch_callback_flag_71ec0 g_control_global_71ec0
'''
    anchor = '#include "../shared/vc5_compat.h"'
    if anchor not in text:
        raise ValueError('sound_od compatibility include moved')
    include = '#include "' + (ROOT / 'src/shared/vc5_compat.h').as_posix() + '"'
    text = text.replace(anchor, include + '\n' + macros, 1)
    marker = '/* 0x60f9 */'
    owner_view = '''extern unsigned char g_actor_resources[];
#undef g_slots_5cef0
#define g_slots_5cef0 ((SlotState *)((unsigned char *)g_actor_resources + 0x10))
'''
    if marker not in text:
        raise ValueError('game_state_60f9 marker moved')
    text = text.replace(marker, owner_view + '\n' + marker, 1)
    projected = output / 'sound_od_engine_control.c'
    projected.write_text(text, encoding='utf-8', newline='\n')
    return projected


def resource_destroy_fixture(source, output):
    text = source.read_text(encoding='utf-8')
    body = function_text(text, 'title_04f00')
    body = re.sub(r'\btitle_04f00\b', 'resource_destroy', body)
    slots = ROOT / 'src/title/title_slots.h'
    projected = output / 'r04d80_resource_destroy.c'
    projected.write_text(
        '#include "' + slots.as_posix() + '"\n'
        'void title_0c330(int a);\n\n' + body + '\n',
        encoding='utf-8', newline='\n')
    return projected


def resource_readiness_fixture(source, output):
    text = source.read_text(encoding='utf-8')
    scan = function_text(text, 'title_04dd0')
    ready = function_text(text, 'title_04d80')
    scan = re.sub(r'\btitle_04dd0\b', 'resource_metadata_scan', scan)
    ready = re.sub(r'\btitle_04dd0\b', 'resource_metadata_scan', ready)
    ready = re.sub(r'\btitle_04b50\b', 'resource_reset', ready)
    slots = '''typedef struct TitleRecord {
    char *path_00;
    unsigned short count_04;
    unsigned short unknown_06;
    void *unknown_08;
    unsigned char *table_0c;
    unsigned short state_10;
    unsigned short state_12;
} TitleRecord;
extern TitleRecord g_actor_resources[81];
'''
    engine = ROOT / 'src/title/title_engine.h'
    projected = output / 'r04d80_resource_readiness.c'
    projected.write_text(
        '#include "' + engine.as_posix() + '"\n' + slots +
        'void resource_reset(int resource_id);\n' + scan + '\n' + ready + '\n',
        encoding='utf-8', newline='\n')
    return projected


def resource_pool_dependency_fixture(source, output):
    """Name the standalone g_resource_root extern as the 70d5c aggregate member.

    The canonical bridge declares the section-image symbol _g_resource_root
    while resource_rebind.c reaches the same storage through the 70d5c state
    object. Link only this fixture's declaration to the aggregate so both
    translation units observe one cell, as they do at the original address.
    """
    text = source.read_text(encoding='utf-8')
    declaration = 'extern unsigned char *g_resource_root;'
    if declaration not in text:
        raise ValueError('engine_dependency_bridges g_resource_root declaration moved')
    header = ROOT / 'src/eng1/resource_runtime_data.h'
    text = text.replace(declaration, '#include "' + header.as_posix() + '"', 1)
    text = text.replace('#include "../shared/engine_interface.h"',
                        '#include "' + (ROOT / 'src/shared/engine_interface.h').as_posix() + '"')
    projected = output / 'engine_dependency_bridges_pool.c'
    projected.write_text(text, encoding='utf-8', newline='\n')
    return projected


def run(toolchain, suite="pilot"):
    identity = verify_toolchain(toolchain)
    parent = ROOT / "build/tests"
    parent.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix=suite+"-", dir=parent))
    source = ROOT / f"tests/{suite}_semantics.c"
    executable = output / "semantics.exe"
    environment = os.environ.copy()
    for key in ("CL", "_CL_", "LINK", "_LINK_"):
        environment.pop(key, None)
    environment["PATH"] = str(toolchain / "bin") + os.pathsep + environment.get("PATH", "")
    environment["INCLUDE"] = str(toolchain / "include")
    environment["LIB"] = str(toolchain / "lib")
    units = [part(s) for s in EXTRA_UNITS.get(suite, [])]
    projections = []
    if suite == 'engine_control':
        owner = ROOT / 'src/eng1/sound_od.c'
        projected = engine_control_fixture(owner, output)
        units[units.index(owner)] = projected
        projections.append(dict(source=owner.relative_to(ROOT).as_posix(),
                                source_sha256=digest(owner.read_bytes()),
                                projection_sha256=digest(projected.read_bytes()),
                                function='game_state_60f9',
                                projection='isolated selected provider with fixture collaborator aliases'))
    for name, functions in UNIT_FUNCTIONS.get(suite, {}).items():
        owner = ROOT / name
        projected = unit_slice.write(owner, output, functions)
        units[units.index(owner)] = projected
        projections.append(dict(source=name, source_sha256=digest(owner.read_bytes()),
                                projection_sha256=digest(projected.read_bytes()), functions=functions,
                                projection='tested definitions of the shared unit; the others are prototypes'))
    if suite == 'resource_destroy':
        owner = ROOT / 'src/title/u048a0.c'
        projected = resource_destroy_fixture(owner, output)
        units[units.index(owner)] = projected
        projections.append(dict(source=owner.relative_to(ROOT).as_posix(),
                                source_sha256=digest(owner.read_bytes()),
                                projection_sha256=digest(projected.read_bytes()),
                                function='title_04f00',
                                projection='canonical donor body selected as resource_destroy'))
    if suite == 'resource_readiness':
        owner = ROOT / 'src/title/u048a0.c'
        projected = resource_readiness_fixture(owner, output)
        units[units.index(owner)] = projected
        projections.append(dict(source=owner.relative_to(ROOT).as_posix(),
                                source_sha256=digest(owner.read_bytes()),
                                projection_sha256=digest(projected.read_bytes()),
                                functions=['title_04d80', 'title_04dd0'],
                                projection='canonical donor bodies selected as readiness providers'))
    if suite == 'resource_pool_pipeline':
        owner = ROOT / 'src/eng1/engine_dependency_bridges.c'
        projected = resource_pool_dependency_fixture(owner, output)
        units[units.index(owner)] = projected
        projections.append(dict(source=owner.relative_to(ROOT).as_posix(),
                                source_sha256=digest(owner.read_bytes()),
                                projection_sha256=digest(projected.read_bytes()),
                                projection='g_resource_root declaration bound to the 70d5c aggregate member'))
    if suite == 'host_frame_protocol':
        owner = part('src/pc/host_setup.c')
        projected, proof = notification_fixture(owner, output, toolchain)
        units[units.index(owner)] = projected
        projections.append(proof)
    object_output = str(output) + os.sep if units else str(output / "semantics.obj")
    # This shared-text control experiment was diagnosed under /Od without /Gy.
    flags = ["/Od", "/Gy"] if suite == "engine_control" else ["/O2", "/Gy"]
    command = [str(toolchain / "bin/cl.exe"), "/nologo", *flags, "/ML",
               "/Fo" + object_output,
               "/Fe" + str(executable), str(harness(source, output)), *map(str, units), "/link", "/INCREMENTAL:NO"]
    if suite == "engine_control":
        command.append("/OPT:REF")
    compiled = subprocess.run(command, cwd=output, env=environment, capture_output=True,
                              text=True, timeout=60)
    (output / "compile.log").write_text(compiled.stdout + compiled.stderr)
    if compiled.returncode or not executable.is_file():
        raise RuntimeError(f"Harness compile failed ({compiled.returncode}); see {output / 'compile.log'}")
    result = subprocess.run([str(executable)], cwd=output, env=environment,
                            capture_output=True, text=True, timeout=30)
    (output / "run.log").write_text(result.stdout + result.stderr)
    report = {"toolchain": identity, "command": command, "exit_code": result.returncode,
              "stdout": result.stdout.strip(), "stderr": result.stderr.strip(),
              "harness_sha256": digest(source.read_bytes()),
              "source_sha256": {str(s): digest(part(s).read_bytes()) for s in SUITES[suite]},
              "fixture_projections": projections,
              "executable_sha256": digest(executable.read_bytes()),
              "output_directory": str(output.relative_to(ROOT)),
              "scope": "semantic tests of reconstructed C source; no original executable or DLL is loaded or run"}
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{suite}: {report['stdout']}; report: {output.relative_to(ROOT) / 'report.json'}")
    if result.returncode:
        raise SystemExit(result.returncode)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolchain", type=Path, default=DEFAULT_TOOLCHAIN)
    parser.add_argument("--suite", choices=["all", *SUITES], default="all")
    args = parser.parse_args()
    for suite in SUITES if args.suite == "all" else [args.suite]:
        run(args.toolchain, suite)
