"""Generate diagnostic views of PORT code only. Never transform src/ units."""
from pathlib import Path
import sys

source, output = map(Path, sys.argv[1:])
t = source.read_text(encoding='utf-8')
def replace(old, new):
    global t
    if t.count(old) != 1:
        raise ValueError(f'review changed diagnostic port seam: {old!r}')
    t = t.replace(old, new)

if source.name == 'title_host.c':
    replace('    initialize_pool(arena, arena_bytes, 0);',
            '    initialize_pool(arena, arena_bytes, 0);\n    vd_start(arena, arena_bytes);')
    replace('    return (int)(uintptr_t)result;',
            '    vd_allocate(result, (unsigned long)bytes, (uintptr_t)output, (unsigned long)flags);\n    return (int)(uintptr_t)result;')
    replace('    step = ++dispatch_count;',
            '    step = ++dispatch_count;\n    vd_tick(engine_active ? (eng3_active ? 3 : 1) : 0, context->tick_038);')
    replace('    host_engine_dispatch_5ec0();',
            '    host_engine_dispatch_5ec0();\n    vd_end_tick(engine_active ? (eng3_active ? 3 : 1) : 0, context->tick_038);')
    replace('    return (int)compact_all_wrapper((unsigned long)pool);',
            '    return (int)vd_compact_all((unsigned long)pool);')
    replace('(TitleSlot)compact_pool);', '(TitleSlot)vd_compact_pool);')
    replace('(TitleSlot)shrink_relocate);', '(TitleSlot)vd_shrink_relocate);')
    replace('    host_table.slot_044 = (TitleSlot)bulk_free;', '    host_table.slot_044 = (TitleSlot)vd_bulk_free;')
    replace('    bulk_free(0);', '    vd_bulk_free(0);')
elif source.name == 'asset_archive.c':
    if t.count('SDL_ReadIO(archive, destination, bytes)') != 2:
        raise ValueError('review changed archive read endpoints')
    t = t.replace('SDL_ReadIO(archive, destination, bytes)', 'vd_read_io(archive, destination, bytes)')
elif source.name == 'renderer.c':
    replace('void port_renderer_upload_rect(void *r, unsigned long *p) { active->upload_rect(r, p); }',
            'void port_renderer_upload_rect(void *r, unsigned long *p) { vd_upload(r,p,129); active->upload_rect(r, p); }')
    replace('{ return active->upload_page(p, tp, abr, x, y, w, h); }',
            '{ short r[4]={(short)x,(short)y,(short)w,(short)h}; vd_upload(r,p,130); return active->upload_page(p, tp, abr, x, y, w, h); }')
    replace('int port_renderer_move_rect(void *r, int x, int y) { return active->move_rect(r, x, y); }',
            'int port_renderer_move_rect(void *r, int x, int y) { vd_move(r,x,y); return active->move_rect(r, x, y); }')
elif source.name == 'cpu_video.c':
    replace('        draw_polygon(packet, indexed_vram + offset);\n        return 1;',
            '        vd_draw_begin(packet,offset);\n        draw_polygon(packet, indexed_vram + offset);\n        vd_draw_end();\n        return 1;')
    replace('    return draw_sprite(packet, offset);',
            '    { int ok; vd_draw_begin(packet,offset); ok=draw_sprite(packet, offset); vd_draw_end(); return ok; }')
    replace('    host_invoke_callback_zero();\n    return 1;',
            '    vd_submit_end();\n    host_invoke_callback_zero();\n    return 1;')
else:
    raise ValueError(f'unowned source {source}')

t = '#include "diag/vram_validity.h"\n#line 1 "' + source.as_posix() + '"\n' + t
output.parent.mkdir(parents=True, exist_ok=True)
output.write_bytes(t.encode('utf-8'))
