"""Finite original-backed observations; synthetic providers do not recover owners."""
import itertools
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'evidence/own1_eng1'


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')


def actor():
    rid = 'eng1.native_code_target_0461f0'
    cases = []
    for tick, sprite, remove in itertools.product([0x8000, 0xffff, 0, 1, 2, 0x7fff], [0x1ce, 0x1cf, 0xffff], [0, 1, 0x80000000]):
        cases.append(dict(name=f'tick{tick:x}-sprite{sprite:x}-remove{remove:x}', entry=rid,
                          args=['$actor'], returns=[],
                          writes={'actor': [[0x30, 'u16', tick], [0x34, 'u16', sprite]],
                                  'remove': [[0, 'u32', remove]]}))
    write('actor_fixture.json', dict(schema=1, family='own1_actor', functions=[rid],
          scope='54 disjoint synthetic actor cases: native461fa decrements WORD+30,46207 increments WORD+34,4620b compares unsigned1d0; ordered release_actor boundary only. No callee, arbitrary-alias, or owner-extent claim.',
          regions=[dict(name='actor', va='0x50000000', size=0x40, initial={'fill': 0x5a})],
          data_providers=[dict(name='remove', rva='0x72014', type='u32', count=1,
                              symbols=['_g_eng1_setup_dword_72014'], initial={'fill': 0},
                              domain='One observed DWORD cell at native461f4; allocation grouping provisional.')],
          recording_hooks={'release': dict(rva='0x27e20', symbols=['_release_actor'], args=['u32'], pop=0,
                             responses=[{'eax': 0}], domain='cdecl call at46223 with actor argument; real release semantics excluded.')},
          cases=cases, instruction_limit=200))


def commands():
    initialize, lookup = 'eng1.initialize_command_table', 'eng1.allocate_command'
    table, backing = 0x10071320, 0x50010000
    cases = []

    def base(name, rid, args, tw=(), rw=(), responses=None):
        c = dict(name=name, entry=rid, args=args, returns=['eax:u32'],
                 writes={'slots': list(tw), 'records': list(rw)})
        if responses is not None:
            c['responses'] = {'allocate': responses}
        cases.append(c)

    base('lookup-empty', lookup, [7])
    for slot in [0, 10, 19]:
        for opcode in [0, 0xffff, 0xffffffff]:
            base(f'lookup-slot{slot}-opcode{opcode:x}', lookup, [opcode],
                 [[slot * 4, 'u32', backing]], [[0, 'u16', 0xffff]])
    base('lookup-duplicate-first', lookup, [0xffff],
         [[0, 'u32', backing], [76, 'u32', backing + 4]], [[0, 'u16', 0xffff], [4, 'u16', 0xffff]])
    base('lookup-middle-exact', lookup, [0x1234], [[40, 'u32', backing]], [[0, 'u16', 0x1234]])

    def response(n):
        return {'eax': backing + 4 * n, 'writes': [[{'arg': 0}, 0, 'u32', backing + 4 * n]]}

    base('initialize-one', initialize, [8, 0x12345678, 1], responses=[response(0)])
    base('initialize-three', initialize, [8, 0xabcd, 3], responses=[response(i) for i in range(3)])
    base('initialize-immediate-failure', initialize, [8, 7, 1], responses=[{'eax': 0}])
    base('initialize-partial-failure', initialize, [8, 0xffff, 2], responses=[response(0), {'eax': 0}])
    full = [[i * 4, 'u32', backing + i * 4] for i in range(20)]
    base('initialize-full', initialize, [8, 7, 1], tw=full, responses=[])
    base('initialize-last-then-full', initialize, [8, 0xabcdef01, 2], tw=full[:-1], responses=[response(19)])
    base('initialize-zero-count-failure', initialize, [8, 7, 0], responses=[{'eax': 0}])
    write('commands_fixture.json', dict(schema=1, family='own1_commands', functions=[initialize, lookup],
          scope='19 finite cases over exact20-slot native282e0/28320/28380 span71320..71370. 71370 is an exclusive bound, never a read of the callback-pointer cell. Modeled allocator returns/writes; no allocator implementation claim.',
          regions=[dict(name='records', va=hex(backing), size=80, initial={'fill': 0xa5})],
          data_providers=[dict(name='slots', rva='0x71320', type='u32', count=20,
                              symbols=['_g_command_slot_storage_71320'], initial={'fill': 0},
                              domain='Native reset282e0 clears20 DWORDs; comparisons28320/28380 use71370 as one-past bound.')],
          recording_hooks={'allocate': dict(rva='0x2c3c0', symbols=['_title_0c450'], args=['u32', 'u32', 'u32'], pop=0,
                               responses=[], domain='cdecl call28334 with outputslot, bytes, flags; scripted writes only to the supplied slot.')},
          cases=cases, instruction_limit=2000))


def mode():
    rid = 'eng1.19160'
    providers = []
    def provider(name, rva, typ, count, symbol, fill=0):
        providers.append(dict(name=name, rva=hex(rva), type=typ, count=count,
                              symbols=[symbol], initial={'fill': fill},
                              domain='Finite native19160 observed storage prefix; no allocation or complete owner claim.'))
    provider('resources', 0x5cee0, 'u32', 30, '_g_actor_resources')
    provider('pool', 0x72860, 'u32', 1, '_g_normal_actor_pool')
    provider('mode', 0x72108, 'u16', 1, '_eng1_sim_state_72108', 0xa5)
    provider('interface', 0x70f20, 'u32', 2, '_g_engine_interface')
    provider('frame', 0x70c54, 'u32', 1, '_g_frame_global_70c54')
    provider('image_a', 0x54b50, 'u8', 1, '_g_eng1_image_54b50')
    provider('image_b', 0x54c30, 'u8', 1, '_g_eng1_image_54c30')
    cases = []
    for state, initial_mode, swap in itertools.product([0, 3, 0xffff], [0, 0xffff], [False, True]):
        c = dict(name=f'residency{state:x}-mode{initial_mode:x}-reload{int(swap)}', entry=rid, args=[], returns=[],
                 writes={'resources': [[116, 'u16', state]], 'pool': [[0, 'u32', 0x50000000]],
                         'interface': [[4, 'u32', 0x50020000]], 'mode': [[0, 'u16', initial_mode]]},
                 responses={'dispatch': [{'eax': 0x1234, 'writes': [[0x10070f24, 0, 'u32', 0x50030000]]}]})
        if state != 3:
            c['responses']['reset'] = [{'eax': 0, 'writes': [[0x10072860, 0, 'u32', 0x50010000]] if swap else []}]
        cases.append(c)
    write('mode_fixture.json', dict(schema=1, family='own1_mode', functions=[rid],
          scope='12 synthetic cases native19160: WORD residency !=3/==3, full WORD state store, image pointer choice, live actor-root reload after modeled resource_reset and context-root reload after modeled dispatch. Payloads referenced by address only; their real execution excluded.',
          regions=[dict(name='actor_a', va='0x50000000', size=0x68, initial={'fill': 0xa5}),
                   dict(name='actor_b', va='0x50010000', size=0x68, initial={'fill': 0x5a}),
                   dict(name='context_a', va='0x50020000', size=3, initial={'hex': '102030'}),
                   dict(name='context_b', va='0x50030000', size=3, initial={'hex': '405060'})],
          data_providers=providers,
          recording_hooks={'reset': dict(rva='0x3520', symbols=['_resource_reset'], args=['u32'], pop=0,
                               responses=[], domain='call1916c cdecl argument5; real resource behaviour excluded.'),
                           'dispatch': dict(rva='0x15d00', symbols=['_dispatch_local_15d00'], args=[], pop=0,
                               responses=[], domain='call191b7 no physical args; model changes interface context pointer. Real scripting excluded.')},
          cases=cases, instruction_limit=300))


def configuration():
    rid = 'eng1.frame_configuration_280f0'
    source = (ROOT / 'src/shared/frame_configuration.c').read_text()
    providers = []
    for kind, name, suffix in re.findall(r'extern unsigned (short|long) (g_configuration_(?:word|dword)_([0-9a-f]+));', source):
        providers.append(dict(name=name, rva='0x' + suffix, type='u16' if kind == 'short' else 'u32', count=1,
                              symbols=['_' + name], initial={'fill': 0xa5},
                              domain='Observed destination scalar in native280f0; no original aggregate boundary claim.'))
    providers.extend([
        dict(name='rows', rva='0x68af0', type='u8', count=9 * 72, symbols=['_g_configuration_rows_68af0'],
             initial={'pe_rva': '0x68af0'}, domain='Eight native72-byte configuration rows plus the complete999 terminator, observed by28116..28127; immutable input fixture copy.'),
        dict(name='pipeline_prefix', rva='0x71440', type='u8', count=0x421, symbols=['_g_actor_pipeline_storage_71440'],
             initial={'fill': 0x5a}, domain='Synthetic writable prefix through the sole selected-byte store71860; not an owner capacity proof.'),
        dict(name='interface', rva='0x70f20', type='u32', count=2, symbols=['_g_engine_interface'],
             initial={'fill': 0}, writes=[[4, 'u32', 0x50000000]], domain='Synthetic prefix including context pointer at+4.')])
    cases = [dict(name=f'level-byte-{n:02x}', entry=rid, args=[], returns=[],
                  writes={'context': [[0, 'u8', n]]}) for n in range(256)]
    write('configuration_fixture.json', dict(schema=1, family='own1_configuration', functions=[rid],
          scope='All256 context level BYTE values against eight PE-backed rows and999 terminator. Full scalar write effects and pipeline prefix; native selector is signed BYTE. Callback targets are copied as data and never executed.',
          regions=[dict(name='context', va='0x50000000', size=1, initial={'fill': 0})],
          data_providers=providers, cases=cases, instruction_limit=500))


def startup():
    rid = 'eng1.dispatch_local_16790'
    providers = []
    for name, at, typ, size, symbol in [
        ('stop', 0x72110, 'u32', 1, '_eng1_sim_state_72110'),
        ('phase', 0x72170, 'u32', 1, '_eng1_sim_state_72170'),
        ('alternate', 0x7201c, 'u32', 1, '_g_eng1_setup_dword_7201c'),
        ('mode', 0x72108, 'u16', 1, '_eng1_sim_state_72108'),
        ('pool', 0x72860, 'u32', 1, '_g_normal_actor_pool'),
        ('program_a', 0x537e0, 'u8', 0x41, '_g_eng1_simulation_lookup_owner_537e0'),
        ('program_b', 0x54558, 'u8', 1, '_g_eng1_setup_program_54558')]:
        providers.append(dict(name=name, rva=hex(at), type=typ, count=size, symbols=[symbol],
                              initial={'fill': 0xa5 if typ == 'u8' else 0},
                              domain='Synthetic native16790 observed cell/pointer prefix; no complete-owner or payload execution claim.'))
    cases = []
    for phase, stop, alternate, swap in itertools.product([0, 1, 0x80000000], [0, 1, 0x80000000], [0, 4], [False, True]):
        hook = 'mode19' if phase else ('mode18' if stop and not alternate else 'dispatch')
        writes = [[0x10072860, 0, 'u32', 0x50010000]] if swap else []
        cases.append(dict(name=f'phase{phase:x}-stop{stop:x}-alt{alternate:x}-swap{int(swap)}', entry=rid, args=[], returns=[],
                          writes={'phase': [[0, 'u32', phase]], 'stop': [[0, 'u32', stop]],
                                  'alternate': [[0, 'u32', alternate]], 'pool': [[0, 'u32', 0x50000000]]},
                          responses={hook: [{'eax': 0x1357, 'writes': writes}]}))
    write('startup_fixture.json', dict(schema=1, family='own1_startup', functions=[rid],
          scope='36 cases through all native16790 branches, including noncanonical nonzero DWORD flags and actor-root mutation at each modeled boundary; validates root reload after dispatch16812 before stores+4c/+96.',
          regions=[dict(name='actor_a', va='0x50000000', size=0x98, initial={'fill': 0xa5}),
                   dict(name='actor_b', va='0x50010000', size=0x98, initial={'fill': 0x5a})],
          data_providers=providers,
          recording_hooks={name: dict(rva=hex(at), symbols=[symbol], args=[], pop=0, responses=[],
                                      domain='Native16790 direct no-argument cdecl transfer; real callee implementation excluded.')
                           for name, at, symbol in [('mode19', 0x19160, '_eng1_19160'),
                                                    ('mode18', 0x18f60, '_eng1_18f60'),
                                                    ('dispatch', 0x15d00, '_eng1_native_code_target_0015d00')]},
          cases=cases, instruction_limit=250))


if __name__ == '__main__':
    actor()
    commands()
    mode()
    configuration()
    startup()
