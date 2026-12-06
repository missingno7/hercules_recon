"""Wire L2 beside the existing port-owned completed-dispatch observation sites."""
from pathlib import Path
import sys

source, output = map(Path, sys.argv[1:])
t = source.read_text(encoding="utf-8")
if source.name == 'asset_archive.c':
    for old in ['    *transferred = bytes;']:
        if t.count(old)!=1:raise ValueError('review changed complete archive read')
        t=t.replace(old,'    scene_producer_read(destination, bytes);\n'+old)
    t='#include "scene/producer.h"\n#line 1 "'+source.as_posix()+'"\n'+t
    output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(t.encode('utf-8'));sys.exit(0)
if source.name == 'cpu_video.c':
    clear='    graphics_native_06ee0(red, green, blue);'
    if t.count(clear)!=1:raise ValueError('review changed indexed clear observation')
    t=t.replace(clear,clear+chr(10)+'    if (!was_locked) scene_l2_clear(g_host_color_cache_56e418.index);')
    old='    scene_capture_packet(address, wire, length, &packet, &staging);'
    if t.count(old)!=1:raise ValueError('review changed host material observation site')
    t=t.replace(old,old+'\n#endif\n#ifdef HERCULES_SCENE_EXTRACTION\n    scene_l2_material_state(address, &staging);')
    t='#include "scene/capture.h"\n#include "../src/pc/host_color_cache.h"\n#line 1 "'+source.as_posix()+'"\n'+t
    output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(t.encode('utf-8'));sys.exit(0)
replacements = {
    '    scene_capture_install(&host_table);': '    scene_l2_install(&host_table);',
    '    scene_capture_begin(step, engine_active ? (eng3_active ? 3 : 1) : 0,\n                        context->unknown_000[0], context->tick_038);':
    '    scene_l2_begin(step, engine_active ? (eng3_active ? 3 : 1) : 0,\n                        context->unknown_000[0], context->tick_038);',
    '        scene_capture_engine(eng3 ? 3 : 1, context->unknown_000[0]);':
    '        scene_l2_engine(eng3 ? 3 : 1, context->unknown_000[0]);',
    '    scene_capture_end(context->tick_038);': '    scene_l2_end(context->tick_038);',
}
for old, new in replacements.items():
    if t.count(old) != 1:
        raise ValueError(f"review changed port tick observation: {old}")
    t = t.replace(old, old + '\n#endif\n#ifdef HERCULES_SCENE_EXTRACTION\n' + new)
# The old sites are conditional on HERCULES_SCENE_CAPTURE. Leave L1's source
# and definitions untouched; L2 has independent guards and no projection hook.
old='    initialize_pool(arena, arena_bytes, 0);'
if t.count(old)!=1:raise ValueError('review changed pool lifetime reset')
t=t.replace(old,old+'\n    scene_producer_forget();')
lines=t.splitlines(keepends=True)
for indent in ['        ','    ']:
    old=indent+'port_renderer_move_rect(&source, move->destination_x, move->destination_y);'
    matches=[i for i,line in enumerate(lines) if line.rstrip('\r\n')==old]
    if len(matches)!=1:raise ValueError('review changed move seam')
    lines.insert(matches[0],indent+'scene_producer_move(&source, move->destination_x, move->destination_y);\n')
t=''.join(lines)

# The source-module smoke host uses the canonical resolver. Invalidate retained
# history there too; its DLLs are checked by the existing source-marker loader.
old='    host_engine_resolve(); /* canonical 0x5c20, port-restricted Win32 leaves */'
if t.count(old)!=1:raise ValueError('review changed smoke module boundary')
t=t.replace(old,old+chr(10)+'    scene_l2_engine(eng3 ? 3 : eng1 ? 1 : 0, context->unknown_000[0]);')
t = '#include "scene/capture.h"\n#include "scene/producer.h"\n#line 1 "' + source.as_posix() + '"\n' + t
output.parent.mkdir(parents=True, exist_ok=True)
output.write_bytes(t.encode("utf-8"))
