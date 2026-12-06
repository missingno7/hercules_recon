"""Finite command-interpreter scenarios, using original-backed physical views."""
import copy
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'work/own5'
ROW='eng1.dispatch_local_15d00'


def make():
    s=dict(schema=1,family='own5_commands',functions=[ROW],
        scope='Finite player-command effects and ordered modeled external calls. Synthetic actor/context/program backing and measured scalar views; no allocation endpoints, arbitrary aliases, nested program coverage or whole interpreter equivalence.',
        regions=[],data_providers=[],recording_hooks={},cases=[],instruction_limit=6000)
    for name,va,size in [('actor',0x50000000,0x140),('child',0x50001000,0x140),
                         ('context',0x50002000,0x1b40),('program',0x50004000,128)]:
        s['regions'].append(dict(name=name,va=hex(va),size=size,initial={'fill':0}))
    def data(name,at,symbol,size=4,writes=None,pe=False):
        s['data_providers'].append(dict(name=name,rva=hex(at),type='u8',count=size,
            symbols=[symbol],initial={'pe_rva':hex(at)} if pe else {'fill':0},writes=writes or [],
            domain='Synthetic writable measured prefix; no complete native owner claim.'))
    data('normal',0x72860,'_g_normal_actor_pool',writes=[[0,'u32',0x50000000]])
    data('collision',0x7217c,'_g_collision_context',writes=[[0,'u32',0x50000000]])
    data('interface',0x70f20,'_g_engine_interface',8,[[4,'u32',0x50002000]])
    for name,at,size,symbol in [
        ('stop',0x72110,4,'_eng1_sim_state_72110'),('mode',0x72108,2,'_eng1_sim_state_72108'),
        ('frame',0x7216a,2,'_g_eng1_setup_word_7216a'),('charge_latch',0x7216c,4,'_g_eng1_setup_dword_7216c'),
        ('charge',0x72194,2,'_g_eng1_setup_word_72194'),('silent',0x6ef88,4,'_g_eng1_setup_dword_6ef88'),
        ('sequence',0x6ef90,2,'_g_eng1_setup_word_6ef90'),('child_timer',0x6efa0,4,'_g_eng1_setup_dword_6efa0'),
        ('special',0x7201c,4,'_g_eng1_setup_dword_7201c'),('mask',0x72012,2,'_g_eng1_setup_word_72012'),
        ('key',0x7286c,1,'_g_dispatch_key_7286c'),('setting',0x4d858,2,'_g_dispatch_setting_4d858'),
        ('word_6ee80',0x6ee80,2,'_g_dispatch_word_6ee80'),('weapon',0x6efb4,1,'_g_eng1_setup_byte_6efb4'),
        ('word_6ef7c',0x6ef7c,2,'_g_eng1_setup_word_6ef7c'),('word_6ef84',0x6ef84,2,'_g_eng1_setup_word_6ef84'),
        ('word_6ef98',0x6ef98,2,'_g_eng1_setup_word_6ef98'),('cell_6ef9c',0x6ef9c,4,'_g_eng1_setup_cell_6ef9c'),
        ('splash',0x6efa8,4,'_g_eng1_setup_dword_6efa8')]:
        data(name,at,symbol,size)
    data('pipeline',0x71440,'_g_actor_pipeline_storage_71440',0x4c0)
    # These real data extents only bind address assignments on selected paths;
    # alternate scripts are not executed in this fixture.
    data('lookup',0x537e0,'_g_eng1_simulation_lookup_owner_537e0',0x150,pe=True)
    for at,size,symbol in [(0x53930,316,'_g_eng1_image_53930'),(0x53c40,128,'_g_eng1_program_pair_53c40'),
        (0x53f20,4,'_g_eng1_image_53f20'),(0x54018,4,'_g_eng1_image_54018'),(0x54078,4,'_g_eng1_image_54078'),
        (0x541b0,4,'_g_eng1_image_541b0'),(0x541d8,4,'_g_eng1_image_541d8'),(0x54470,4,'_g_eng1_image_54470'),
        (0x547e8,40,'_g_eng1_image_547e8'),(0x54850,4,'_g_eng1_image_54850'),(0x54890,4,'_g_eng1_image_54890')]:
        data('image_'+format(at,'x'),at,symbol,size,pe=True)
    for name,at,symbol,nargs in [
        ('sound',0x6da0,'_play_sound',2),('unlink_fx',0x7f8e,'_RemoveFxIdLinks_7f8e',2),
        ('reset',0x16790,'_dispatch_local_16790',0),('transition',0x2c4e0,'_title_0c4f0',1),
        ('query',0x30010,'_dispatch_local_30010',4),('rng',0x2c460,'_random_limit',1),
        ('spawn',0x300c0,'_spawn_at_group_300c0',5),('owned',0x30180,'_spawn_actor_with_owner',5),
        ('a220',0x1a220,'_eng1_native_code_target_001a220',0),('a280',0x1a280,'_eng1_native_code_target_001a280',0),
        ('a3e0',0x1a3e0,'_eng1_native_code_target_001a3e0',0),('a410',0x1a410,'_eng1_native_code_target_001a410',0)]:
        s['recording_hooks'][name]=dict(rva=hex(at),symbols=[symbol],args=['u32']*nargs,pop=0,default={'eax':0},
            domain='Original call target and physical stack ABI; modeled response, real callee excluded.')
    # Native 6daa..6dad immediately masks its DWORD stack load to sixteen bits.
    # The spawn services instead forward a DWORD; their upper-half behavior
    # remains a separate downstream obligation and is not normalized here.
    s['recording_hooks']['sound']['args'][0]='u16'
    def case(name,command,operand=0x5aa5,writes=None):
        w={'actor':[[0x30,'u16',0],[0x32,'u16',0xffff],[0x64,'u32',0x50004000],
                    [0x58,'u32',0xfedcba98],[0x94,'u8',0x10]],
           'program':[[0,'u16',command&0xffff],[2,'u16',operand&0xffff],[4,'u16',17],[6,'u16',3]],
           'context':[[0x6c,'u16',0x100],[0x70,'u16',0x200],[0x72,'u16',0x400]],
           'frame':[[0,'u16',9]],'mask':[[0,'u16',0xa55a]]}
        for region,extra in (writes or {}).items(): w.setdefault(region,[]).extend(extra)
        s['cases'].append(dict(name=name,entry=ROW,args=[],returns=['eax:u32'],writes=w))
    for cmd in [-2,-3,-4,-6,-9,-11,-13,-14,-15,-16,-19,-20,-21,-22,-24,-25,-26,-28,-36,-37,-38,-40,-41,-42,-43,-44,-46,-49,-50,-51]:
        for operand in [0,1,0x7fff,0x8000,0xffff]:
            case(f'op{cmd}-arg{operand:x}',cmd,operand)
    for control in [0,1,0xff]:case(f'action-control{control}',-11,writes={'context':[[0xc,'u8',control]]})
    for stop in [0,1,0xffffffff]:
        for held in [0,0x400]:
            for charge in [0,0xef,0xf0,0xff,0x7ff8,0xfff8]:
                for latch in [0,1,0x80000000]:
                    # The release branch redirects to an original program;
                    # cover charging here and retain release as a separate domain.
                    if held and not stop:
                        case(f'charge-{stop:x}-{held:x}-{charge:x}-{latch:x}',-30,
                            writes={'stop':[[0,'u32',stop]],'context':[[0x5c,'u16',held]],
                                    'charge':[[0,'u16',charge]],'charge_latch':[[0,'u32',latch]]})
    for silent in [0,1,0xffffffff]:case(f'sound-silent{silent:x}',-29,0x8123,{'silent':[[0,'u32',silent]]})
    for frame in [0,1,0x7fff]:case(f'frame{frame:x}',-28,writes={'frame':[[0,'u16',frame]]})
    for cmd in [-23,-45,-46]:
        for child in [0,0x50001000]:
            for facing in [0,0x10,0xff]:
                case(f'child-op{cmd}-{child:x}-{facing:x}',cmd,0x1df,{
                    'actor':[[0x60,'u32',child],[0x94,'u8',facing]],
                    'child':[[0x58,'u32',0x12345674]],'child_timer':[[0,'u32',0xffffffff]]})
    for cmd in [-5,-12]:case(f'input-release{cmd}',cmd)
    for cmd in [0,1,0x7fff]:case(f'frame-direct{cmd:x}',cmd,0xffff)
    for ticks in [1,2,0x7fff,0x8000]:
        case(f'ticks{ticks:x}',17,writes={'actor':[[0x30,'u16',ticks]]})
    (OUT/'commands_fixture.json').write_bytes((json.dumps(s,indent=2)+'\n').encode())
    print(len(s['cases']))
    simulation(s)


def simulation(commands):
    s=copy.deepcopy(commands)
    row='eng1.native_code_target_0015780'
    s.update(family='own5_simulation',functions=[row],cases=[],recording_hooks={})
    s['regions']=[r for r in s['regions'] if r['name'] in ('actor','context')]
    next(r for r in s['regions'] if r['name']=='context')['size']=0x100
    used={'normal','collision','interface','stop','mode','silent','sequence','child_timer',
          'special','mask','charge_latch','charge','weapon','pipeline'}
    s['data_providers']=[p for p in s['data_providers'] if p['name'] in used]
    s['scope']='Finite complete per-frame function effects over synthetic actor/context backing, scalar prefixes and real initialized table prefixes. Mode handler and all external services are recorded modeled boundaries. No arbitrary indexed domains, allocation endpoints or real handler behavior.'
    def data(name,at,symbol,size=4,pe=False,writes=None):
        s['data_providers'].append(dict(name=name,rva=hex(at),type='u8',count=size,
            symbols=[symbol],initial={'pe_rva':hex(at)} if pe else {'fill':0},writes=writes or [],
            domain='Synthetic measured prefix, no native allocation endpoint.'))
    # Enlarge only fixture backing for native DWORD overreads at the two WORD
    # counters; high halves are explicit independent sentinel bytes.
    for p in s['data_providers']:
        if p['name']=='sequence':p['count']=4
    for name,at,symbol,size in [
        ('stop2',0x72170,'_eng1_sim_state_72170',4),('sim_word',0x6feb4,'_eng1_sim_state_6feb4',2),
        ('word_6ef8c',0x6ef8c,'_g_eng1_setup_word_6ef8c',2),('word_6ef80',0x6ef80,'_g_eng1_setup_word_6ef80',2),
        ('counters',0x72140,'_g_eng1_setup_clear_72140',24),('alpha_index',0x6ef94,'_g_eng1_setup_word_6ef94',4),
        ('alpha_tick',0x6ef64,'_g_eng1_setup_dword_6ef64',4),('used',0x72168,'_g_native_word_72168',2),
        ('input_latch',0x7211c,'_g_eng1_setup_dword_7211c',4),('small_tick',0x7215c,'_g_eng1_setup_byte_7215c',1),
        ('timer',0x6efa4,'_g_eng1_setup_dword_6efa4',4),('jump_tick',0x72158,'_g_eng1_setup_word_72158',2),
        ('speed',0x72160,'_g_eng1_setup_dword_72160',4),('saved_speed',0x72180,'_g_eng1_setup_dword_72180',4),
        ('hit_result',0x72008,'_g_hit_result_72008',4),('invincible',0x72014,'_g_eng1_setup_dword_72014',4)]:
        data(name,at,symbol,size)
    for name,at,symbol,size in [('sequence_table',0x551e8,'_g_eng1_sequence_551e8',128),
        ('weapon_timers',0x55320,'_g_weapon_timers_55320',10),('alpha_table',0x552a8,'_g_eng1_alpha_552a8',32),
        ('alpha_sequence',0x552d0,'_g_eng1_alpha_552d0',64)]:data(name,at,symbol,size,pe=True)
    data('handlers',0x72040,'_g_eng1_setup_handlers_72040',48*4,writes=[[i*4,'u32',0x50080000] for i in range(48)])
    for name,at,symbol,nargs in [('query',0x2a170,'_dispatch_local_2a170',4),
        ('surface',0x2ff50,'_eng1_2ff50',1),('normal_alpha',0x15670,'_dispatch_local_15670',0),
        ('panel',0x12040,'_eng1_12040',0),('alive',0x18c50,'_eng1_18c50',0),
        ('unlink',0x29620,'_unlink_0e4',1),('jump',0x1a410,'_eng1_native_code_target_001a410',0),
        ('mode_handler',0x40080000,None,0)]:
        s['recording_hooks'][name]=dict(rva=hex(at),symbols=[symbol] if symbol else [],
            args=['u32']*nargs,pop=0,default={'eax':1 if name=='alive' else 0},
            domain='Original physical transfer and ABI; modeled result/effects only.')
    def case(name,extra=None,responses=None):
        w={'actor':[[0,'u32',0x12340000],[4,'u32',0x56780000],[8,'u32',0x200000],
                    [0xa8,'u32',0x80000000]],
           'context':[[0x24,'u16',20],[0x6c,'u16',0x100],[0x6e,'u16',0x200],
                      [0x70,'u16',0x400],[0x72,'u16',0x800]],
           'mode':[[0,'u16',0]],'child_timer':[[0,'u32',5]],'sequence':[[2,'u16',0xa55a]],
           'alpha_index':[[2,'u16',0x5aa5]]}
        for region,extra_writes in (extra or {}).items():w.setdefault(region,[]).extend(extra_writes)
        s['cases'].append(dict(name=name,entry=row,args=[],returns=[],writes=w,responses=responses or {}))
    for level in [0,9]:
        for stop in [0,1,0x80000000]:
            for timer in [0,1,7,8,0xffffffff]:
                case(f'level{level}-stop{stop:x}-timer{timer:x}',{'context':[[0,'u8',level],[0x5c,'u16',0xffff],
                    [0x5e,'u16',0xffff]],'stop':[[0,'u32',stop]],'child_timer':[[0,'u32',timer]]})
    for counter in [0,1,2,7,0xffff]:
        for high in [0,0x1234,0xffff]:
            case(f'sequence{counter:x}-hi{high:x}',{'sequence':[[0,'u16',counter],[2,'u16',high]]})
    for silent in [0,1,0x80000000]:
        for charge in [0,0x80,0x81,0x7fff,0x8000,0xffff]:
            case(f'latch-charge{charge:x}-silent{silent:x}',{'charge_latch':[[0,'u32',0x80000000]],
                'charge':[[0,'u16',charge]],'silent':[[0,'u32',silent]],'sim_word':[[0,'u16',0xabcd]]})
    for weapon in range(5):
        for energy in [0,1,0x8000]:
            case(f'weapon{weapon}-energy{energy:x}',{'weapon':[[0,'u8',weapon]],
                'context':[[0x24+weapon*2,'u16',energy],[0x30,'u32',0x1e0]]})
    for invincible in [0,1,0x80000000]:
        for energy in [0,1,10,11,0x8000,0xffff]:
            case(f'invincible{invincible:x}-energy{energy:x}',{'invincible':[[0,'u32',invincible]],
                'context':[[0x24,'u16',energy]]})
    for ticks in [0,1,0x7f,0x80,0xff]:
        case(f'narrow-ticks{ticks:x}',{'small_tick':[[0,'u8',ticks]],'word_6ef80':[[0,'u16',ticks]],
            'word_6ef8c':[[0,'u16',ticks]],'context':[[0x5c,'u16',0x40]],'timer':[[0,'u32',ticks]]})
    s['regions'].extend([
        dict(name='actor_b',va='0x50010000',size=0x140,initial={'fill':0}),
        dict(name='context_b',va='0x50011000',size=0x100,initial={'fill':0})])
    for boundary in ['query','surface','normal_alpha','panel','alive']:
        for root,address in [(0x10072860,0x50010000),(0x1007217c,0x50010000)]:
            case(f'live-{boundary}-root{root:x}',
                 {'actor_b':[[0,'u32',0x55550000],[8,'u32',0x12340000]],
                  'context_b':[[0x24,'u16',19]]},
                 {boundary:[{'eax':1 if boundary=='alive' else 0,
                    'writes':[[root,0,'u32',address],[0x10070f24,0,'u32',0x50011000]]}]})
    (OUT/'simulation_fixture.json').write_bytes((json.dumps(s,indent=2)+'\n').encode())
    print('simulation',len(s['cases']))

if __name__=='__main__':make()
