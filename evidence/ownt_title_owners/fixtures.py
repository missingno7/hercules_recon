"""Finite effects at the process-pool and sprite boundaries, not owner proofs."""
import copy
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'work/ownt'
BASE = 0x10000000
POOL = BASE + 0x29e18
CB = 0x10100000


def provider(name, rva, size, symbols):
    return dict(name=name, rva=hex(rva), type='u8', count=size, symbols=symbols,
                initial={'fill': 0}, domain='Explicit finite writable fixture; extent is not an ownership claim')


def case(entry, name, args, writes=None, returns=None):
    return dict(entry='title.' + entry, name=entry + '-' + name, args=args,
                writes=writes or {}, returns=returns or [], pop=0)


def scheduler():
    spec = dict(schema=1, family='ownt_scheduler',
        scope='Original process scans, ordered callback, wake and unlink effects. Sixteen records, 24-byte stride; both compilers. Debug callee is the real original-backed no-op.',
        functions=['title.05db0', 'title.05e90', 'title.05f10', 'title.016e0'],
        regions=[dict(name='debug_formats',rva='0x232ec',size=0x65,kind='resource',initial={'pe_rva':'0x232ec'})], bindings={}, stubs={}, cases=[],
        trace_helpers={'title.016e0':dict(args=['u32'],internal=True)},
        data_providers=[provider('pool', 0x29e18, 0x180, ['_g_29e18']),
                        provider('heads', 0x2cc20, 0x40, ['_g_2cc20']),
                        provider('current_fn', 0x29e10, 4, ['_g_29e10'])],
        recording_hooks={'callback': dict(va=hex(CB), args=['u32'], pop=0,
            responses=[{'eax': 0}], domain='One synchronous no-op process callback; records complete before/after region hashes')})
    literals={0x232ec:['??_C@_0BC@GPPN@?6?5Wake?5Up?5procedd?$AA@','??_C@_0BC@GNNODDBP@?6?5Wake?5Up?5procedd@'],
              0x23300:['??_C@_0BH@ILGF@?6?5proc?5?$CFd?5?3?3?50x?$CFx?50x?$CFx?$AA@','??_C@_0BH@HPMINCMJ@?6?5proc?5?$CFd?5?3?3?50x?$CFx?50x?$CFx@'],
              0x23318:['??_C@_0DJ@HENA@?6?5Error?5specified?5process?5does?5n@','??_C@_0DJ@FOOGIDPL@?6?5Error?5specified?5process?5does?5@']}
    spec['bindings'].update({s:BASE+rva for rva,names in literals.items() for s in names})
    for slot in [0, 7, 15, 16]:
        writes={'pool': [[24*i, 'u32', CB] for i in range(slot)], 'heads': [[12,'u32',POOL+24*5]]}
        spec['cases'].append(case('05db0', f'free-{slot}', [CB, 0x12345678, 3, 0xabcdef01], writes, ['eax:u32']))
    for slot in [0,7,15]:
        writes={'pool': [[24*slot,'u32',CB],[24*slot+12,'u32',0x123],[24*slot+8,'u32',0xffffffff]]}
        spec['cases'].append(case('05e90',f'found-{slot}',[CB,0x123],writes))
    spec['cases'].append(case('05e90','missing',[CB,0x123]))
    for slot in [0,7,15]:
        writes={'pool': [[24*slot,'u32',CB],[24*slot+16,'u32',POOL+24*4]], 'heads': [[12,'u32',POOL+24*slot]]}
        spec['cases'].append(case('05f10', f'head-{slot}', [POOL+24*slot],writes))
        predecessor=(slot+1)%16
        writes={'pool': [[24*slot,'u32',CB],[24*slot+16,'u32',POOL+24*4],[24*predecessor+16,'u32',POOL+24*slot]]}
        spec['cases'].append(case('05f10', f'interior-{slot}', [POOL+24*slot],writes))
    spec['cases'].append(case('05f10','outside',[POOL-24]))
    return spec


def sprites():
    spec=dict(schema=1, family='ownt_sprites',
        scope='Pause gate, tick parity, WORD countdown, wobble table, frame wrap and ordered cleanup calls; synthetic one-actor writable state.',
        functions=['title.0d290','title.0d440','title.0cd00'], bindings={}, stubs={},
        trace_helpers={'title.0cd00':dict(args=['u32'],internal=True)},
        data_providers=[provider('pause',0x29f98,4,['_g_29f98']),provider('interface',0x2bb40,0x10,['_g_engine_interface']),provider('sprite_slots',0x2a288,256,['_g_2a288'])],
        regions=[dict(name='actor',va='0x50000000',size=0x134,initial={'fill':0}),
                 dict(name='context',va='0x50001000',size=0x140,initial={'fill':0})],
        recording_hooks={},cases=[])
    spec['data_providers'][1]['writes']=[[4,'u32',0x50001000]]
    for name,rva in [('release',0x9350)]:
        spec['recording_hooks'][name]=dict(rva=hex(rva), symbols=['_title_'+f'{rva:05x}'], args=['u32'],pop=0,
            default={'eax':0},domain='Modeled cleanup boundary; all arguments and full region hashes observed, no callee implementation claim')
    for entry in ['0d290','0d440']:
        for paused in [0,1,0x80000000]:
            for tick in [0,1]:
                for timer in [0,1,2,3,4,5,0xffff]:
                    writes=dict(pause=[[0,'u32',paused]],context=[[0x38,'u32',tick]],
                        actor=[[0x34,'u16',0xbf],[0x4a,'u16',timer],[4,'u32',0xfffa0000]])
                    spec['cases'].append(case(entry,f'p{paused}-t{tick}-n{timer}',['$actor'],writes))
    return spec


def sequences():
    def frozen(name):
        path=OUT/name
        if not path.is_file():path=Path(__file__).parent/name
        return json.loads(path.read_text())
    diagnostics=frozen('handler_diagnostics.json')
    units=frozen('unit_symbols.json')
    ledger={r['id']:r for r in json.loads((ROOT/'recovery.json').read_text())['functions']}
    state_names=['seq1_state','seq10_phase','seq2_state','s3_state2','s5_screen_phase2',
                 'seq6_phase','s7_state','seq8_phase','s9_screen_phase','seq4_stage']
    arities={'01dd0':0,'01de0':5,'02350':0,'028c0':11,'04b70':2,'04ea0':1,
             '05e90':2,'05f10':1,'09350':1,'0c330':1,'0c3f0':4,'0c450':3,
             '0c4f0':1,'0c6d0':1,'0c8b0':7,'1d790':1,'0c990':2,'0c9c0':2,
             '0c560':2,'054f0':2,'025c0':2,'05bc0':1,'0c920':1,'0c930':1}
    for rec in diagnostics:
        assert rec['masked']['masked_equal']
        unit=units[rec['id']]
        selected=[rec['id']] if rec['id']=='title.0f460' else unit['functions']
        own_symbols={ledger[r]['symbol'] for r in selected}
        bindings={};hooks={}
        for symbol,rva in unit['symbols'].items():
            plain=re.sub(r'\$S\d+$','',symbol)
            if symbol.startswith('_title_') or int(rva,0)<0x21000:
                if symbol in own_symbols:
                    continue
                addr=symbol[-5:];n=arities.get(addr,0)
                hooks[addr]=dict(rva=rva,symbols=[symbol],args=['u32']*n,pop=0,default={'eax':0},
                    domain='Finite original call boundary; no callee implementation or transitive closure claim')
                if addr=='0c450':
                    hooks[addr].update(stack_scratch={'0':4},default={'eax':0x50010000,'writes':[[{'arg':0},0,'u32',0x50010000]]})
                if addr=='17ad0':
                    hooks[addr].update(args=['u32']*5,responses=[{'eax':0x50030000+i*0x200} for i in range(10)])
                    hooks[addr].pop('default')
            else:
                bindings[symbol]=BASE+int(rva,0)
                bindings[plain]=BASE+int(rva,0)
        state=next((n for n in state_names if '_'+n in bindings),'step' if rec['id']=='title.016f0' else 'g_2a394')
        state_offset=bindings['_'+state]-BASE-0x22000
        spec=dict(schema=1,family=rec['id'].replace('.','_')+'_ownt',
            scope='Finite isolated sequence-handler effects: startup with one declared backing allocation, and phase 10 with pause zero/nonzero. All external helpers modeled, not recovered. Flat data image is fixture backing, not owner recovery.',
            functions=selected,bindings=bindings,stubs={},recording_hooks=hooks,
            trace_helpers={r:dict(args=[],internal=True) for r in selected if r!=rec['id']},
            regions=[dict(name='data',rva='0x22000',size=0xd0f8,initial={'pe_rva':'0x22000'},
                          writes=[[0x2bb44-0x22000,'u32',0x50001000]]),
                     dict(name='context',va='0x50001000',size=0x1b40,initial={'fill':0}),
                     dict(name='proc',va='0x50000000',size=24,initial={'fill':0}),
                     dict(name='allocation',va='0x50010000',size=0x15000,initial={'fill':0}),
                     dict(name='created_actors',va='0x50030000',size=0x1400,initial={'fill':0})],cases=[])
        phases=[(0xffff,0),(2,0),(2,1)]
        if rec['id']=='title.0f460':phases=[(1,0),(1,1),(1,0x80000000)]
        if rec['id']=='title.016f0':phases=[(0xffff,0),(1,0),(1,1)]
        for phase,paused in phases:
            spec['cases'].append(dict(name=f'{phase}-{paused}',entry=rec['id'],args=['$proc'],returns=[],pop=0,
                writes={'proc':[[4,'u32',phase]],'data':[[state_offset,'u32',0 if rec['id'] in ['title.016f0','title.0f460'] else 10],[0x29f98-0x22000,'u32',paused]]}))
        if rec['id'] in ['title.016f0','title.0f460']:
            pointer_names=['item'+str(i) for i in range(5)]+['twin'+str(i) for i in range(5)] if rec['id']=='title.016f0' else ['g_2a274','g_2a278','g_2a27c','g_2a280','g_2a264','g_2a38c','g_2a3a4']
            for c in spec['cases']:
                if c['writes']['proc'][0][2]==0xffff:continue
                for i,n in enumerate(pointer_names):
                    c['writes']['data'].append([bindings['_'+n]-BASE-0x22000,'u32',0x50030000+i*0x200])
        if rec['id']=='title.016f0':
            spec['scope']='Menu initialization with ten modeled actor allocations and one backing buffer; warm fade step zero in normal/alternate context menus. Same-unit create, free and layout helpers run as real code.'
            spec['cases'][-1]['writes']['context']=[[0x2e,'u16',1]]
        if rec['id']=='title.0f460':
            spec['scope']='Password-handler phase-zero fade with pause 0/1/high-bit, zero cursors and seven distinct actor buffers; ordered external drawing calls and all state writes observed. Initialization and prefix loading are outside this finite domain.'
            spec['stubs']['compiler_memset']=dict(va='0x10200000',symbols=['_memset'],args=['u32']*3,pop=0,compiler_runtime='msvc_memset')
        yield rec['id'].split('.')[1],spec


if __name__ == '__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for name, spec in [('scheduler',scheduler()),('sprites',sprites())]:
        (OUT/(name+'_fixture.json')).write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(name,len(spec['cases']))
    if (OUT/'handler_diagnostics.json').is_file() or (Path(__file__).parent/'handler_diagnostics.json').is_file():
        for name,spec in sequences():
            (OUT/(name+'_fixture.json')).write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8',newline='\n')
