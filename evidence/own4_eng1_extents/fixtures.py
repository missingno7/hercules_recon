"""Finite domains measured from original instructions; no allocation certificates."""
import copy
import itertools
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'evidence/own4_eng1_extents'
ROWS = {int(r['rva'], 0): r for r in json.loads((ROOT / 'recovery.json').read_bytes())['functions'] if r['target'].endswith('ENG1.DLL')}


def spec(family, rvas):
    return dict(schema=1, family='own4_' + family, functions=[ROWS[r]['id'] for r in rvas],
                scope='Finite original-backed observable effects over declared synthetic prefixes and recorded external responses. No complete native allocation, arbitrary alias, or real callee implementation claim.',
                regions=[], data_providers=[], recording_hooks={}, cases=[], instruction_limit=4000)


def region(s, name, va, size, fill=0):
    s['regions'].append(dict(name=name, va=hex(va), size=size, initial={'fill': fill}))


def data(s, name, rva, symbol, size=4, fill=0, writes=None, pe=False):
    s['data_providers'].append(dict(name=name, rva=hex(rva), type='u8', count=size,
        symbols=[symbol] if isinstance(symbol, str) else symbol,
        initial={'pe_rva': hex(rva)} if pe else {'fill': fill}, writes=writes or [],
        domain='Declared finite observed memory prefix; size does not assert an original object endpoint.'))


def hook(s, name, rva, symbol, nargs, default=0, **extra):
    s['recording_hooks'][name] = dict(rva=hex(rva), symbols=[symbol] if symbol else [],
        args=['u32'] * nargs, pop=0, default={'eax': default},
        domain='Original transfer address and physical stack arguments; scripted result and effects only.', **extra)


def case(s, name, rva, writes=None, responses=None, args=None, returns=None):
    s['cases'].append(dict(name=name, entry=ROWS[rva]['id'], args=args or [], returns=returns or [],
                           writes=writes or {}, responses=responses or {}))


def save(name, s):
    (OUT / (name + '_fixture.json')).write_bytes((json.dumps(s, indent=2) + '\n').encode())


def effects():
    s = spec('effects', [0x1c720, 0x1cf10, 0x1d170, 0x1d780, 0x1e140, 0x1e600, 0x1ea90])
    s['trace_helpers'] = {ROWS[0x1cf10]['id']: {'args':['u32'], 'internal':True}}
    region(s, 'actor', 0x50000000, 0x140, 0)
    region(s, 'player', 0x50001000, 0x140)
    region(s, 'spawned', 0x50002000, 0x140, 0x5a)
    region(s, 'normal_callbacks', 0x50010000, 0x280)
    region(s, 'alternate_callbacks', 0x50011000, 0x1a0)
    region(s, 'list', 0x50012000, 8)
    region(s, 'program', 0x50013000, 64)
    for r in s['regions']:
        if r['name'].endswith('callbacks'):
            r['writes'] = [[n, 'u32', 0x50080000] for n in range(0, r['size'], 4)]
    data(s, 'normal', 0x71370, '_g_configuration_dword_71370', writes=[[0, 'u32', 0x50010000]])
    data(s, 'alternate', 0x7139c, '_g_configuration_dword_7139c', writes=[[0, 'u32', 0x50011000]])
    data(s, 'pool', 0x72860, '_g_normal_actor_pool', writes=[[0, 'u32', 0x50001000]])
    data(s, 'collision', 0x7217c, '_g_collision_context', writes=[[0, 'u32', 0x50001000]])
    data(s, 'slots', 0x6f188, '_g_6f188', 72 * 8)
    data(s, 'placement', 0x574d8, '_g_574d8', 84 * 8)
    data(s, 'flashes', 0x57b18, '_g_57b18', 40 * 3)
    data(s, 'programs', 0x57498, '_g_57498', 4, writes=[[0, 'u32', 0x50013000]])
    data(s, 'radii', 0x578b8, '_g_578b8', 8 * 16 * 4)
    data(s, 'low', 0x57ab8, '_g_57ab8', 48)
    data(s, 'high', 0x57ae8, '_g_57ae8', 48)
    data(s, 'sine', 0x5a848, '_g_5a848', 2048, pe=True)
    data(s, 'atan', 0x55c28, '_g_55c28', 1024, pe=True)
    for name, at, symbol in [
        ('active', 0x6f3e8, '_g_6f3e8'), ('stop', 0x72110, '_eng1_sim_state_72110'),
        ('enabled', 0x56040, '_g_56040'), ('alive', 0x6efb8, '_g_scene_cell_6efb8'),
        ('ox', 0x6f3f8, '_g_scene_cell_6f3f8'), ('oy', 0x6f444, '_g_scene_cell_6f444'),
        ('oz', 0x6f448, '_g_scene_cell_6f448'), ('flag', 0x6f460, '_g_6f460'),
        ('stage', 0x6f3e4, '_g_scene_cell_6f3e4'), ('timer', 0x6f3d8, '_g_6f3d8'),
        ('flag2', 0x6ffbc, '_g_6ffbc'), ('mode', 0x6f44c, '_g_scene_cell_6f44c'),
        ('wait', 0x6f4a4, '_g_scene_effect_wait_6f4a4'), ('rain', 0x6f180, '_g_scene_cell_6f180'),
        ('tick', 0x6f45c, '_g_scene_countdown_6f45c'), ('shake', 0x6f450, '_g_scene_cell_6f450'),
        ('impact', 0x6f3d0, '_g_scene_cell_6f3d0'), ('camera', 0x70cbc, '_g_camera_offset_y_70cbc'),
        ('count', 0x6f454, '_g_scene_cell_6f454')]: data(s, name, at, symbol)
    for name, at, symbol, n in [
        ('rng', 0x2c460, '_random_limit', 1), ('spawn', 0x271d0, '_spawn_normal', 4),
        ('kind', 0x27db0, '_spawn_kind', 4), ('remove', 0x27260, '_remove_actor', 1),
        ('sound', 0x6da0, '_play_sound', 2),
        ('start', 0x1d070, '_eng1_native_code_target_001d070', 2),
        ('flash', 0x1d910, '_eng1_native_code_target_001d910', 0),
        ('wrap', 0x461a0, '_wrap_delta_461a0', 2), ('angle', 0x1ce80, '_eng1_native_code_target_001ce80', 4),
        ('frame', 0x292f0, '_select_frame', 2), ('hit', 0x2a710, '_eng1_native_code_target_002a710', 2),
        ('resolve', 0x266a0, '_eng1_native_code_target_00266a0', 3),
        ('code', 0x1b760, '_eng1_native_code_target_001b760', 0), ('hitspawn', 0x131c0, '_eng1_131c0', 4),
        ('cull', 0x1c660, '_eng1_native_code_target_001c660', 1),
        ('unlink', 0x7f8e, '_RemoveFxIdLinks_7f8e', 2), ('callback', 0x40080000, None, 1)]:
        hook(s, name, at, symbol, n)
    # Native 1c72d/1c7xx: empty child list, effect-null exit; override writes exercised.
    for override, status in itertools.product([0, 1], [0, 1, 2, 4]):
        case(s, f'chain-empty-override{override}-status{status}', 0x1c720,
             {'actor': [[0x120, 'u32', 0x50012000], [0x2a, 'u16', status]],
              'slots': [[60, 'u32', override]], 'placement': [[24, 'u32', 11], [28, 'u32', 22], [32, 'u32', 33]]}, args=['$actor'])
    for active, stop, delay, timer in [(0,0,0,2),(1,1,0,0),(1,0,2,2),(1,0,0,0),(1,0,0xffffffff,0xffffffff)]:
        case(s, f'trigger-{active}-{stop}-{delay}-{timer}', 0x1d170,
             {'actor': [[0x98, 'u16', 0x7fff]], 'active': [[0,'u32',active]], 'stop': [[0,'u32',stop]],
              'slots': [[44,'u32',delay],[40,'u32',timer]], 'enabled': [[0,'u32',1]], 'alive': [[0,'u32',1]]},
             args=['$actor'])
    for countdown, effect, stage in [(3,0,0),(2,0x50002000,0),(2,0,0),(0,0,1),(0,0x50002000,1)]:
        case(s, f'flash-{countdown}-{effect:x}-{stage}', 0x1d780,
             {'actor': [[0x124,'u16',countdown]], 'slots': [[4,'u32',effect]],
              'timer': [[0,'u32',stage]], 'stage': [[0,'u32',stage]]}, args=['$actor'])
    for alive, wait, rain, tick, impact, velocity, success in [
        (0,0,0,0,0,0,0),(1,2,2,1,0,0,0),(1,1,1,0,2,0,0),(1,1,2,0,0,0x10000,1)]:
        response = 0x50002000 if success else 0
        case(s, f'rain-{alive}-{wait}-{rain}-{tick}-{impact}-{success}', 0x1e140,
             {n:[[0,'u32',v]] for n,v in [('alive',alive),('wait',wait),('rain',rain),('tick',tick),('impact',impact)]} |
             {'player': [[0,'u32',0x8000000],[8,'u32',0x2000000],[0xa8,'u32',velocity]]},
             responses={'spawn':[{'eax':response}] * ((1 if alive and wait <= 1 else 0) + (1 if rain and not tick & 3 else 0)),
                        'kind':[{'eax':response}] * (1 if rain and not tick & 3 else 0),
                        'rng':[{'eax':7}] * ((2 if alive and wait <= 1 else 0) + (4 if rain and not tick & 3 else 0))}, args=['$actor'])
    for y, hit, success in [(0,0,0),(0x3d70000,0,0),(0x3d80000,0,0),(0,1,1)]:
        response = 0x50002000 if success else 0
        case(s, f'fall-{y:x}-{hit}-{success}', 0x1e600,
             {'actor':[[4,'u32',y],[0x70,'u16',0xfff],[0xd8,'u32',3],[0xdc,'u32',5],[0xe0,'u32',7]]},
             responses={'hit':[{'eax':hit}], 'rng':[{'eax':0}]*(3 if hit or y >= 0x3d80000 else 0),
                        'kind':[{'eax':response}]*(2 if hit or y >= 0x3d80000 else 0)}, args=['$actor'])
    for scale, y, speed, count, success in [(1,0,10,0,0),(0,0,10,0,0),(0,10<<16,10,0,1),(0,10<<16,10,1,0),(0,0xffff0000,0xffff,0,0)]:
        case(s, f'land-{scale}-{y:x}-{speed}-{count}', 0x1ea90,
             {'actor':[[0x3c,'u16',scale],[4,'u32',y],[0x30,'u16',speed]], 'count':[[0,'u32',count]]},
             responses={'spawn':[{'eax':0x50002000 if success else 0}] if scale == 0 and (y == 10 << 16 or y == 0xffff0000) and count == 0 else []}, args=['$actor'])
    save('effects', s)


def backdrop():
    s=spec('backdrop',[0x1efe0])
    for name, va, size in [('actor',0x50000000,0x140),('frame',0x50001000,0x90),('packet',0x50002000,24),('packet_b',0x50003000,24)]: region(s,name,va,size,0x5a)
    for name, at, symbol, size, writes in [
        ('camera',0x70ca0,'_g_camera_x_70ca0',4,[]),('pool',0x734e0,'_g_alternate_actor_pool',4,[[0,'u32',0x50000000]]),
        ('frameptr',0x71ec4,'_g_dispatch_frame_current_71ec4',4,[[0,'u32',0x50001000]]),
        ('cursor',0x73484,'_g_frame_global_73484',4,[[0,'u32',0x50002000]]),
        ('texture',0x73480,'_g_frame_global_73480',2,[[0,'u16',0xabcd]]),
        ('color',0x70cf4,'_g_frame_global_70cf4',4,[[0,'u32',0x12345678]])]:data(s,name,at,symbol,size,writes=writes)
    hook(s,'project',0x32300,'_eng1_32300',1)
    hook(s,'xy',0x2c760,'_title_0c810',1,stack_scratch={'0':8})
    for delta, swap in itertools.product([0,1023,1024,2048,3072,3073,4095],[False,True]):
        case(s,f'delta{delta}-reload{int(swap)}',0x1efe0, {'camera':[[0,'u32',64-delta]]},
             {'xy':[{'eax':0,'writes':[[{'arg':0},0,'u16',120],[{'arg':0},2,'u16',34]] + ([[0x10073484,0,'u32',0x50003000]] if swap else [])}]} if 1024 <= delta <= 3072 else {},args=[0])
    save('backdrop',s)


def high():
    s=spec('high',[0x46320])
    region(s,'actor',0x50000000,0x140,0)
    data(s,'remove',0x72014,'_g_eng1_setup_dword_72014')
    data(s,'rows',0x69388,'_g_eng1_animation_rows_69388',6*16,pe=True)
    hook(s,'release',0x27e20,'_release_actor',1)
    hook(s,'reset',0x46230,'_eng1_native_code_target_046230',1)
    hook(s,'rng',0x2c460,'_random_limit',1)
    for state, timer, tick, anim, bits, remove in [
        (0,95,2,0,0,0),(0,96,1,1,1,0),(1,1,1,0,0,1),(1,1,2,4,2,0),
        (2,0,2,1,3,0),(2,0,2,4,0,0),(2,0,2,5,3,0),(2,0,0,0,0,0)]:
        case(s,f'state{state}-timer{timer}-tick{tick}-row{anim}-bits{bits}-remove{remove}',0x46320,
             {'actor':[[0x2a,'u16',state],[0x4a,'u16',timer],[0x30,'u16',tick],[0x36,'u16',anim],
                       [0x4c,'u32',bits],[0x21,'u8',3],[0x3c,'u16',2]],'remove':[[0,'u32',remove]]},args=['$actor'])
    save('high',s)


def player_hit():
    s=spec('player_hit',[0x18c50])
    region(s,'actor',0x50000000,0x140)
    region(s,'collision',0x50001000,0x140,0xa5)
    region(s,'context',0x50002000,0x40)
    for name,at,symbol,size,writes in [
        ('pool',0x72860,'_g_normal_actor_pool',4,[[0,'u32',0x50000000]]),
        ('collisionptr',0x7217c,'_g_collision_context',4,[[0,'u32',0x50001000]]),
        ('interface',0x70f20,'_g_engine_interface',8,[[4,'u32',0x50002000]]),
        ('hit',0x6feb4,'_eng1_sim_state_6feb4',2,[]),('value',0x6febc,'_g_hit_value_6febc',2,[]),
        ('mode',0x72108,'_eng1_sim_state_72108',2,[]),('weapon',0x6efb4,'_g_eng1_setup_byte_6efb4',1,[]),
        ('alternate',0x7201c,'_g_eng1_setup_dword_7201c',4,[]),('direction',0x6feb8,'_g_hit_direction_6feb8',2,[]),
        ('state',0x6ef84,'_g_eng1_setup_word_6ef84',2,[]),('clear',0x6ef7c,'_g_eng1_setup_word_6ef7c',2,[]),
        ('timer',0x72194,'_g_eng1_setup_word_72194',2,[]),('alpha',0x6ef94,'_g_eng1_setup_word_6ef94',2,[])]:data(s,name,at,symbol,size,writes=writes)
    data(s,'damage',0x55348,'_g_damage_table_55348',128,pe=True)
    for at in [0x54718,0x546d8,0x54750,0x54798]: data(s,'image'+hex(at),at,'_g_player_hit_program_'+format(at,'x'),1)
    for name,at,symbol,n in [('dispatch',0x15d00,'_dispatch_local_15d00',0),('clearance',0x196f0,'_eng1_196f0',0),
                             ('query',0x30010,'_dispatch_local_30010',4),('query2',0x2a010,'_eng1_2a010',4)]:hook(s,name,at,symbol,n)
    for mode,hit,flags in itertools.product([0,2,0x11,0x29,0xffff],[0,1,3],[0,2,6]):
        case(s,f'mode{mode:x}-hit{hit}-flags{flags}',0x18c50,
             {'mode':[[0,'u16',mode]],'hit':[[0,'u16',hit]],
              'context':[[0x24,'u16',120],[0x30,'u32',flags]]},returns=['eax:u16'])
    save('player_hit',s)


def scene():
    s=spec('scene',[0x1ae00])
    for name,va,size in [('actor_a',0x50000000,0x140),('actor_b',0x50001000,0x140),
                         ('actor_c',0x50002000,0x140),('player',0x50003000,0x140),
                         ('context',0x50004000,0x60),('callbacks',0x50005000,0x180)]:region(s,name,va,size)
    s['regions'][-1]['writes']=[[n,'u32',0x50080000] for n in range(0,0x180,4)]
    data(s,'interface',0x70f20,'_g_engine_interface',8,writes=[[4,'u32',0x50004000]])
    data(s,'pool',0x72860,'_g_normal_actor_pool',writes=[[0,'u32',0x50003000]])
    data(s,'worklist',0x71440,'_g_actor_pipeline_storage_71440',0x150,writes=[[0x140,'u32',3],[0x144,'u32',0x50000000],[0x148,'u32',0x50001000],[0x14c,'u32',0x50002000]])
    data(s,'alternate',0x7139c,'_g_configuration_dword_7139c',writes=[[0,'u32',0x50005000]])
    for name,at,symbol in [('wait',0x6f458,'_g_scene_wait_6f458'),('countdown',0x6f45c,'_g_scene_countdown_6f45c'),
                          ('flag1',0x6f468,'_g_6f468'),('flag2',0x6f464,'_g_6f464'),('flag3',0x6f460,'_g_6f460'),
                          ('ptr',0x6f3f4,'_g_6f3f4'),('alive',0x6efb8,'_g_scene_cell_6efb8'),('state',0x6f3e0,'_g_scene_state_6f3e0'),
                          ('rain',0x6f180,'_g_scene_cell_6f180'),('actorptr',0x6efbc,'_g_scene_actor_6efbc')]:data(s,name,at,symbol)
    for name,at,symbol,n in [('first',0x1bab0,'_eng1_native_code_target_001bab0',1),('second',0x1e140,'_eng1_native_code_target_001e140',1),
                           ('empty',0x22180,'_eng1_empty_22180',0),('damage',0x1d6c0,'_eng1_native_code_target_001d6c0',1),
                           ('remove',0x1b1d0,'_eng1_native_code_target_001b1d0',1),('spawn',0x27db0,'_spawn_kind',4),
                           ('host',0x2c4c0,'_title_0c4d0',1),('finish',0x19240,'_eng1_19240',0),('callback',0x40080000,None,1)]:hook(s,name,at,symbol,n)
    for stage,wait,alive,debug in [(0,0,1,0),(0,0,0,0),(1,10,0,0),(1,0,0,0),(2,0,0,0),(3,0,0,0),(4,0,0,0),(5,0,0,0),(6,0,0,0),(0,0,1,1)]:
        case(s,f'stage{stage}-wait{wait}-alive{alive}-debug{debug}',0x1ae00,
             {'state':[[0,'u32',stage]],'wait':[[0,'u32',wait]],'alive':[[0,'u32',alive]],
              'actor_a':[[0,'u32',200<<16]],'actor_b':[[0,'u32',20<<16]],'actor_c':[[0,'u32',100<<16]],
              'context':[[0x5e,'u16',0x9000 if debug else 0],[0x30,'u32',0x400000 if debug else 0]]},
             responses={'spawn':[{'eax':0x50000000}]} if stage in [1,2,3,4,5] and wait==0 else {})
    save('scene',s)


def sprites():
    s=spec('sprites',[0x4010,0x4330,0x4650,0x48b0])
    region(s,'actor',0x50000000,0x140,0)
    region(s,'stream',0x50001000,16,0)
    s['regions'][-1]['initial']={'hex':'fe038022fc0580330207800000000000'}
    region(s,'frame',0x50002000,0x1488,0x5a)
    region(s,'packets',0x50004000,128,0xa5)
    data(s,'cursor',0x73484,'_g_frame_global_73484',writes=[[0,'u32',0x50004000]])
    data(s,'frameptr',0x71ec4,'_g_dispatch_frame_current_71ec4',writes=[[0,'u32',0x50002000]])
    data(s,'quadmap',0x5e128,'_g_5e128',16,pe=True)
    data(s,'links',0x72880,'_g_actor_link_rows',12,writes=[[2,'u16',0x120]])
    data(s,'sine',0x5a848,'_g_actor_stage_table_5a848',2048,pe=True)
    hook(s,'texture',0x311a0,'_eng1_311a0',1,default=0x12345678)
    for rva,flags,count in itertools.product([0x4010,0x4330,0x4650,0x48b0],[0,0x10,3],[1,2]):
        case(s,f'emitter{rva:x}-flags{flags}-count{count}',rva,
             {'actor':[[0xc,'u16',100],[0xe,'u16',80],[0x10,'u16',2],[0x54,'u32',flags],
                       [0x74,'u16',100]]},args=['$stream','$actor',count] + ([0x180,0xc0] if rva>=0x4650 else []))
    save('sprites',s)


def default_callback():
    s=spec('default_callback',[0x15e0])
    region(s,'actor',0x50000000,0x134)
    region(s,'player',0x50001000,0x134)
    region(s,'map',0x50002000,2)
    data(s,'pool',0x7217c,'_g_native_pointer_7217c',writes=[[0,'u32',0x50001000]])
    data(s,'map_ptr',0x713bc,'_g_configuration_dword_713bc',writes=[[0,'u32',0x50002000]])
    data(s,'stop',0x72110,'_eng1_sim_state_72110')
    hook(s,'query',0x2a170,'_dispatch_local_2a170',4)
    hook(s,'rng',0x2c460,'_random_limit',1,default=1)
    hook(s,'frame',0x292f0,'_select_frame',2)
    for distance,flags,collision in itertools.product([-86,-20,0,15,33,43,65,86],[0,1],[0,0xc2]):
        case(s,f'distance{distance}-stop{flags}-collision{collision}',0x15e0,
             {'actor':[[0,'u32',(distance<<16)&0xffffffff],[0x94,'u8',0xff],[0x114,'u16',4]],
              'stop':[[0,'u32',flags]],'map':[[0,'u16',collision]]},args=['$actor'])
    save('default_callback',s)


def rubble():
    s=spec('rubble',[0xc940])
    for name,va,size in [('actor',0x50000000,0x134),('player',0x50001000,0x134),
                         ('context',0x50002000,0x40),('map',0x50003000,2),('callbacks',0x50004000,0x380),
                         ('spawned',0x50005000,0x134)]:region(s,name,va,size)
    s['regions'][-2]['writes']=[[n,'u32',0x50080000] for n in range(0,0x380,4)]
    for name,at,symbol,size,writes in [
        ('pool',0x72860,'_g_normal_actor_pool',4,[[0,'u32',0x50001000]]),
        ('interface',0x70f20,'_g_engine_interface',8,[[4,'u32',0x50002000]]),
        ('map_ptr',0x713bc,'_g_configuration_dword_713bc',4,[[0,'u32',0x50003000]]),
        ('normal',0x71370,'_g_configuration_dword_71370',4,[[0,'u32',0x50004000]]),
        ('pipeline',0x71440,'_g_actor_pipeline_storage_71440',0x4a2,[[0x4a0,'u16',100]])]:data(s,name,at,symbol,size,writes=writes)
    for name,at,symbol,n in [('bounds',0x2a880,'_actor_bounds_2a880',3),('query',0x2a170,'_dispatch_local_2a170',4),
                           ('animate',0x28820,'_eng1_interpret_word_stream',1),('ground',0x29e20,'_eng1_29e20',1),
                           ('spawn',0x271d0,'_spawn_normal',4),('remove',0x27860,'_remove_actor_variant',1),
                           ('rng',0x2c460,'_random_limit',1),('cull',0x2aa30,'_eng1_native_code_target_002aa30',3),
                           ('callback',0x40080000,None,1)]:hook(s,name,at,symbol,n)
    s['recording_hooks']['bounds']['stack_scratch']={'1':12}
    for y,state,velocity,ground,cull in [(0,2,0,0,0),(100<<16,2,0,0,0),(100<<16,0,0,0,0),
                                       (100<<16,0x3e,0,0,0),(0,2,0,1,1),(0,2,0x100000,1,0)]:
        case(s,f'y{y}-state{state}-velocity{velocity}-ground{ground}-cull{cull}',0xc940,
             {'actor':[[4,'u32',y],[0x2a,'u16',state],[0x3a,'u16',0x40],[0xb8,'u32',velocity]]},
             responses={'ground':[{'eax':ground}], 'cull':[{'eax':cull}] if not (y==100<<16 and state in [0,0x3e]) else [],
                        'spawn':[{'eax':0x50005000}] if state==0x3e else []},args=['$actor'])
    save('rubble',s)


def inherited():
    for name in ['actor','configuration','commands']:
        s=json.loads((ROOT/'evidence/own1_eng1'/f'{name}_fixture.json').read_bytes())
        s['family']='own4_'+name
        if name=='commands':
            s['functions']=s['functions'][:1]
            s['cases']=[c for c in s['cases'] if c['entry'] in s['functions']]
        save(name,s)


def body(source, signature):
    text=(ROOT/source).read_text()
    begin=text.index(signature); start=text.index('{',begin); end=start+1; depth=1
    while depth:
        depth+=(text[end]=='{')-(text[end]=='}');end+=1
    return text[begin:end]


def panel():
    s=spec('panel',[0x12040])
    region(s,'context',0x50000000,0x78)
    region(s,'tail',0x10072180,0x30)
    s['bindings']={}
    text=body('src/eng1/level_unit_10120.c','void eng1_12040(void)\n{')
    for kind,at in sorted(set(re.findall(r'g_eng1_setup_(word|dword|byte)_([0-9a-f]+)',text))):
        name='g_eng1_setup_'+kind+'_'+at; rva=int(at,16)
        if 0x72180<=rva<0x721b0:s['bindings']['_'+name]=hex(0x10000000+rva)
        else:data(s,name,rva,'_'+name,{'word':2,'dword':4,'byte':1}[kind])
    s['bindings']['_g_boss_threshold_72184']='0x10072184'
    data(s,'interface',0x70f20,'_g_engine_interface',8,writes=[[4,'u32',0x50000000]])
    data(s,'mode',0x72108,'_eng1_sim_state_72108',2)
    data(s,'stop',0x72110,'_eng1_sim_state_72110')
    data(s,'panel',0x70820,'_g_cold_start_state_bytes_70820',0x1c)
    data(s,'tick',0x6ef50,'_g_eng1_word_6ef50',2)
    data(s,'lives',0x55330,'_g_eng1_life_targets_55330',20,pe=True)
    data(s,'weapons',0x55310,'_g_eng1_weapon_targets_55310',10,pe=True)
    s['regions'].append(dict(name='native_switch',rva='0x125f0',size=36,kind='resource',writable=False,initial={'pe_rva':'0x125f0'}))
    hook(s,'sound',0x6da0,'_play_sound',2)
    for stage,timer,held in itertools.product(range(9),[1,0x8000],[0,1,2]):
        case(s,f'stage{stage}-timer{timer}-held{held}',0x12040,
             {'tail':[[8,'u32',stage],[0x26,'u16',timer],[0x14,'u16',0xff]],
              'panel':[[2,'u16',5],[0xc,'u16',32],[0xe,'u16',32],[0x18,'u16',0xd1]],
              'mode':[[0,'u16',0x2a]],
              'context':[[0xc,'u8',12],[0x5c,'u16',held],[0x74,'u16',1],[0x76,'u16',2],
                         [0x24,'u16',100],[0x26,'u16',0],[0x28,'u16',32],[0x2a,'u16',0],[0x2c,'u16',100]]})
    save('panel',s)


def control():
    s=spec('control',[0x2cd30])
    region(s,'actor',0x50000000,0x140)
    region(s,'player',0x50001000,4)
    region(s,'cells',0x10070ed8,0x38)
    text=body('src/eng1/control_unit_2c030.c','void eng1_native_code_target_02cd30(Actor *actor)\n{')
    s['bindings']={'_'+name:hex(0x10000000+int(name.rsplit('_',1)[1],16)) for name in sorted(set(re.findall(r'g_eng1_control_[0-9a-f]+',text)))}
    s['bindings']['_g_eng1_actor_control_state_70ed8']='0x10070ed8'
    data(s,'collision',0x7217c,'_g_collision_context',writes=[[0,'u32',0x50001000]])
    data(s,'stop',0x72110,'_eng1_sim_state_72110')
    data(s,'pipeline',0x71440,'_g_actor_pipeline_storage_71440',16)
    data(s,'special',0x6efa4,'_g_eng1_setup_dword_6efa4')
    data(s,'lookup',0x5c3b8,'_g_eng1_control_lookup_words_5c3b8',96,pe=True)
    for name,at,symbol,n in [('host',0x2c4c0,'_title_0c4d0',1),('step',0x2a290,'_eng1_native_code_target_002a290',1),
                           ('region',0x41fd0,'_eng1_native_code_target_0041fd0',1),('change',0x2d3f0,'_eng1_native_dep_002d3f0',2),
                           ('tail',0x2d440,'_eng1_native_dep_002d440',1),('animate',0x283e0,'_eng1_interpret_signed_pairs',1),
                           ('motion',0x29160,'_apply_frame_motion_2d',1)]:hook(s,name,at,symbol,n)
    for state,stop,cooldown in itertools.product([0,2,7,10,11],[0,1],[0,1]):
        case(s,f'state{state}-stop{stop}-cooldown{cooldown}',0x2cd30,
             {'actor':[[0,'u32',0x4000000],[0x2a,'u16',state],[0x25,'u8',1],[0x94,'u8',0xff]],
              'stop':[[0,'u32',stop]],'cells':[[0x30,'u16',cooldown],[0x34,'u16',1],[0x36,'u16',5]],
              'pipeline':[[12,'u16',251]]},args=['$actor'])
    save('control',s)


def mesh():
    s=spec('mesh',[0x31540])
    for name,va,size in [('actor',0x50000000,0x140),('stream',0x50001000,16),('records',0x50002000,16),
                         ('context',0x50003000,0x44),('vertices',0x50004000,64),('frame',0x50005000,0x1488),
                         ('packets',0x50007000,80),('uv',0x50008000,16),('extra',0x50009000,16)]:region(s,name,va,size)
    for name,at,symbol,size,writes in [
        ('scratch',0x70c44,'_g_70c44',4,[]),('extra_ptr',0x70c40,'_g_70c40',4,[[0,'u32',0x50009000]]),
        ('header',0x70d28,'_g_header_pointer_70d28',4,[[0,'u32',0x50002000]]),
        ('uvptr',0x70d30,'_g_header_pointer_70d30',4,[[0,'u32',0x50008000]]),
        ('interface',0x70f20,'_g_engine_interface',0x14,[[4,'u32',0x50003000],[0x10,'u32',0x50004000]]),
        ('frameptr',0x71ec4,'_g_dispatch_frame_current_71ec4',4,[[0,'u32',0x50005000]]),
        ('cursor',0x73484,'_g_frame_global_73484',4,[[0,'u32',0x50007000]]),
        ('flag',0x6ffbc,'_g_6ffbc',4,[]),('handlers',0x5cec0,'_g_5cec0',32,[[0,'u32',0x50080000]])]:data(s,name,at,symbol,size,writes=writes)
    for name,at,symbol,n in [('transform',0x31d30,'_eng1_31d30',2),('matrix',0x2c720,'_title_0c7e0',1),
                           ('load',0x2c670,'_title_0c740',3),('cross',0x2c6d0,'_title_0c7a0',0),
                           ('clip',0x2c740,'_title_0c800',1),('vertices',0x2c780,'_title_0c830',1),
                           ('handler',0x40080000,None,3)]:hook(s,name,at,symbol,n)
    s['recording_hooks']['clip']['stack_scratch']={'0':4}
    for paused,dbl in itertools.product([0,1],[0,0x40]):
        case(s,f'paused{paused}-double{dbl}',0x31540,
             {'actor':[[0x10,'u16',32],[0x54,'u32',dbl]],'context':[[0x40,'u32',paused]],
              'records':[[0,'u16',1],[4,'u32',0x09000000],[8,'u32',0xff001234]],
              'vertices':[[0x18,'u32',0x0014000a],[0x1c,'u32',100]]},
             args=['$actor','$stream',0x12345678],returns=['eax:u32'])
    save('mesh',s)


def boss_context():
    s=spec('boss_context',[0x44240])
    region(s,'player',0x50000000,12)
    region(s,'other',0x50001000,12)
    region(s,'context',0x50002000,0x1b04)
    text=body('src/eng1/context_sequence_targets.c','void __cdecl eng1_native_code_target_0044240(void)\n{')
    for name in sorted(set(re.findall(r'g_eng1_native_(?:state|actor|dword)_[0-9a-f]+',text))):
        at=int(name.rsplit('_',1)[1],16)
        data(s,name,at,'_'+name,writes=[[0,'u32',0x50001000]] if 'actor' in name else [])
    for name,at,symbol,size,writes in [
        ('interface',0x70f20,'_g_engine_interface',8,[[4,'u32',0x50002000]]),
        ('pool',0x72860,'_g_normal_actor_pool',4,[[0,'u32',0x50000000]]),
        ('x',0x70ca0,'_g_camera_x_70ca0',4,[[0,'u32',200]]),('y',0x70ca4,'_g_camera_y_70ca4',4,[[0,'u32',100]]),
        ('stop',0x72110,'_eng1_sim_state_72110',4,[]),('remove',0x72014,'_g_eng1_setup_dword_72014',4,[]),
        ('adjust',0x71440,'_g_actor_pipeline_storage_71440',0x40a,[])]:data(s,name,at,symbol,size,writes=writes)
    for name,at,symbol,n,default in [('rng',0x2c460,'_random_limit',1,1),('distance',0x2c030,'_eng1_2c030',2,100<<16),
                                   ('host',0x2c4c0,'_title_0c4d0',1,0),('host2',0x2c4d0,'_title_0c4e0',0,0),
                                   ('sound',0x6da0,'_LinkedSoundFx_6da0',2,0),('finish',0x19240,'_eng1_19240',0,0)]:hook(s,name,at,symbol,n,default)
    for prepared,state,stop,remove in itertools.product([0,1],[0,1,2],[0,1],[0,1]):
        case(s,f'prepared{prepared}-state{state}-stop{stop}-remove{remove}',0x44240,
             {'context':[[0x1b00,'u32',prepared]],'g_eng1_native_state_70240':[[0,'u32',state]],
              'stop':[[0,'u32',stop]],'remove':[[0,'u32',remove]],
              'player':[[0,'u32',200<<16],[4,'u32',120<<16]],'other':[[0,'u32',220<<16],[4,'u32',100<<16]]})
    save('boss_context',s)


if __name__ == '__main__':
    effects(); backdrop(); high(); player_hit(); scene(); sprites(); default_callback(); rubble(); inherited(); panel(); control(); mesh(); boss_context()
