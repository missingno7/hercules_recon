"""Finite pool/callback domains; synthetic backing is expressly not owner evidence."""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
ROWS = {r['id']: r for r in json.loads((ROOT / 'recovery.json').read_bytes())['functions']}


def build():
    ids = ['eng1.dispatch_local_258e0', 'eng1.dispatch_local_25d00']
    s = dict(schema=1, family='own6_pipeline', functions=ids,
        scope='Finite disjoint four-slot pool backing, configured loop intervals, all81 resource-state bytes, ordered callbacks/removals, finite callback root/count writes and address wrapping. No real callees, arbitrary aliases, original table capacities or allocation endpoints.',
        regions=[], data_providers=[], bindings={}, recording_hooks={}, cases=[], instruction_limit=25000)

    def region(name, va, size, fill=0):
        s['regions'].append(dict(name=name, va=hex(va), size=size, initial={'fill': fill}))

    def data(name, rva, symbol, size=4, writes=None, pe=False, fill=0):
        s['data_providers'].append(dict(name=name, rva=hex(rva), type='u8', count=size,
            symbols=[symbol] if symbol else [], initial={'pe_rva': hex(rva)} if pe else {'fill': fill},
            writes=writes or [], domain='Declared synthetic fixture prefix only; not an original allocation certificate.'))

    def hook(name, rva, symbols, argc, default=0):
        s['recording_hooks'][name] = dict(rva=hex(rva), symbols=symbols,
            args=['u32'] * argc, pop=0, default={'eax': default},
            domain='Original direct transfer or declared synthetic indirect callback; ordered arguments and full region snapshots, modeled result/writes only.')

    for name, va, stride in [('normal', 0x50000000, 0x134), ('middle', 0x50002000, 0xec),
                              ('alternate', 0x50004000, 0x94), ('normal2', 0x50006000, 0x134)]:
        region(name, va, 4 * stride)
    region('context', 0x50008000, 0x100)
    for name, va, stride in [('normal_callbacks', 0x50010000, 12), ('middle_callbacks', 0x50011000, 8),
                              ('alternate_callbacks', 0x50012000, 8)]:
        region(name, va, 4 * stride)
        callback_va = {'normal_callbacks': 0x50080000, 'middle_callbacks': 0x50081000,
                       'alternate_callbacks': 0x50082000}[name]
        s['regions'][-1]['writes'] = [[i, 'u32', callback_va] for i in range(0, 4 * stride, 4)]
        hook(name, callback_va - 0x10000000, [], 1)
    data('config', 0x71370, '_g_configuration_dword_71370', 0x58, writes=[
        [0x00, 'u32', 0x50010000], [0x0c, 'u32', 0x50011000], [0x2c, 'u32', 0x50012000]])
    for name in ['g_configuration_dword_7137c', 'g_configuration_dword_7139c',
                 'g_configuration_word_71378', 'g_configuration_word_7138c', 'g_configuration_word_713a0',
                 'g_configuration_word_713a8', 'g_configuration_word_713aa', 'g_configuration_word_713b4',
                 'g_configuration_word_713b6', 'g_configuration_word_713ba', 'g_pipeline_word_71376']:
        s['bindings']['_' + name] = hex(0x10000000 + int(name.rsplit('_', 1)[1], 16))
    data('pipeline', 0x71440, '_g_actor_pipeline_storage_71440', 0x8c0, fill=0x5a)
    for at in [0x714c0, 0x71580, 0x716c0, 0x71760, 0x717c0, 0x71a20, 0x71b20, 0x71be0]:
        s['bindings'][f'_g_actor_worklist_{at:x}'] = hex(0x10000000 + at)
    data('resources', 0x5cee0, '_g_actor_resources', 81 * 20)
    data('sine', 0x5a848, '_g_sine_table_5a848', 2048, pe=True)
    data('interface', 0x70f20, '_g_engine_interface', 8, writes=[[4, 'u32', 0x50008000]])
    data('normal_cell', 0x72860, '_g_normal_actor_pool', writes=[[0, 'u32', 0x50000000]])
    data('middle_cell', 0x73494, '_g_middle_actor_pool', writes=[[0, 'u32', 0x50002000]])
    data('alternate_cell', 0x734e0, '_g_alternate_actor_pool', writes=[[0, 'u32', 0x50004000]])
    data('collision_cell', 0x7217c, '_g_collision_context', writes=[[0, 'u32', 0x50000000]])
    data('active_cell', 0x7200c, '_g_pipeline_actor_7200c', writes=[[0, 'u32', 0x50000134]])
    data('middle_total', 0x71432, '_g_configuration_word_71432', 2)
    data('collision_result', 0x6fec0, '_g_pipeline_word_6fec0', 2)
    data('collision_count', 0x6fec4, '_g_pipeline_word_6fec4', 2)
    data('profiles', 0x5df08, '_g_level_profiles_5df08', 12 * 28)
    for name, at, symbol, argc in [
        ('prepare', 0x26480, '_eng1_call_26480', 0), ('alternate_remove', 0x27e20, '_release_actor', 1),
        ('middle_remove', 0x27860, '_remove_actor_variant', 1), ('normal_remove', 0x27260, '_remove_actor', 1),
        ('bounds', 0x2a880, '_actor_bounds_2a880', 3), ('mode_update', 0x26730, '_eng1_call_26730', 0)]:
        hook(name, at, [symbol], argc)

    def case(name, entry, writes=None, responses=None):
        s['cases'].append(dict(name=name, entry=entry, args=[], returns=[],
            writes=writes or {}, responses=responses or {}))

    config_all = [[8, 'u16', 1], [0x1c, 'u16', 1], [0x30, 'u16', 3], [0x38, 'u16', 3],
                  [0x3a, 'u16', 1], [0x44, 'u16', 3], [0x46, 'u16', 3], [0x4a, 'u16', 3]]

    def pool_values(stride, flags, category=1, kind=1):
        return [[i * stride + off, ty, val] for i in range(4) for off, ty, val in [
            (0, 'u32', 0x20123456 + 0x10000000 * i), (4, 'u32', 0xfff00000 + i),
            (8, 'u32', 0xffde1234 + i), (0x22, 'u8', category), (0x2e, 'u16', kind if i else 0),
            (0x50, 'u32', flags)]]

    for entry in ids:
        case('empty-' + entry.rsplit('_', 1)[-1], entry,
            {'pipeline': [[0x8a0, 'u32', 0]], 'context': [[0, 'u8', 9]]})
    for flags in [0, 1, 2, 0x10, 0x40, 0x80, 0x200, 0x20000, 0x800, 0x40000, 0x100000,
                  0x400000, 0x800000, 0xffffffdf]:
        for state in [0, 3, 4, 0x104]:
            writes = dict(config=copy.deepcopy(config_all), middle_total=[[0, 'u16', 3]],
                normal=pool_values(0x134, flags), middle=pool_values(0xec, flags),
                alternate=pool_values(0x94, flags, kind=0x201),
                resources=[[i * 20 + 16, 'u16', state if i == 1 else (i * 31) & 0xffff] for i in range(81)],
                context=[[0x38, 'u32', flags & 127]])
            case(f'classify-flags{flags:x}-state{state:x}', ids[0], writes)
    for entry in ids:
        for wrap in [0, 1]:
            for level in [0, 9]:
                writes = dict(config=copy.deepcopy(config_all), middle_total=[[0, 'u16', 3]],
                    normal=pool_values(0x134, 3), middle=pool_values(0xec, 3),
                    alternate=pool_values(0x94, 0x10003, kind=0x201),
                    context=[[0, 'u8', level]], profiles=[[level * 28 + 3, 'u8', wrap]])
                case(f'callbacks-wrap{wrap}-level{level}-' + entry.rsplit('_', 1)[-1], entry, writes)
    writes = dict(config=copy.deepcopy(config_all), normal=pool_values(0x134, 1),
        normal2=pool_values(0x134, 1), middle=pool_values(0xec, 1), alternate=pool_values(0x94, 1),
        context=[[0, 'u8', 9]])
    # First normal callback changes the owning pointer and loop end. The next
    # iteration must reload the pointer; no extra capacity is inferred.
    case('classification-callback-reloads-normal-owner', ids[0], writes,
        {'normal_callbacks': [{'eax': 0, 'writes': [['0x10072860', 0, 'u32', 0x50006000],
                                                  ['0x100713a8', 0, 'u16', 4]]},
                              {'eax': 0}, {'eax': 0}]})
    draw_writes = copy.deepcopy(writes)
    draw_writes['normal'] = pool_values(0x134, 3)
    draw_writes['normal2'] = pool_values(0x134, 3)
    case('draw-callback-reloads-normal-owner', ids[1], draw_writes,
        {'normal_callbacks': [{'eax': 0, 'writes': [['0x10072860', 0, 'u32', 0x50006000],
                                                  ['0x100713a8', 0, 'u16', 4]]},
                              {'eax': 0}, {'eax': 0}, {'eax': 0}]})
    # The next indirect transfer must reload the configuration pointer cell,
    # not retain the old table across a callback. The alternate table has the
    # same8-byte stride; the normal kind1 access stays in the declared32-byte
    # replacement prefix even with its12-byte stride.
    for entry, domain in [(ids[0], writes), (ids[1], draw_writes)]:
        clean = copy.deepcopy(domain)
        clean['config'] = copy.deepcopy(config_all)
        clean['alternate'] = pool_values(0x94, 3)
        case('normal-callback-reloads-table-' + entry.rsplit('_', 1)[-1], entry, clean,
            {'normal_callbacks': [{'eax': 0, 'writes': [['0x10071370', 0, 'u32', 0x50011000]]}]})
        case('alternate-callback-reloads-table-' + entry.rsplit('_', 1)[-1], entry, clean,
            {'alternate_callbacks': [{'eax': 0, 'writes': [['0x1007139c', 0, 'u32', 0x50011000]]}]})
    return s


if __name__ == '__main__':
    fixture = build()
    (OUT / 'pipeline_fixture.json').write_bytes((json.dumps(fixture, indent=2) + '\n').encode())
    print(json.dumps(dict(functions=fixture['functions'], cases=len(fixture['cases']))))
