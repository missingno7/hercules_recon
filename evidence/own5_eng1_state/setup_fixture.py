"""Build a finite setup contract from existing bridge identities, checking native targets."""
import json
import re
from pathlib import Path
import shutil
import struct
import sys
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'work/own5'
sys.path.insert(0,str(ROOT/'scripts'))
import env
import capstone
from match import compile_source
from coff import COFF
from pe import PE
from audit import sha, save


def run():
    image=json.loads((OUT/'build-msvc-x86/eng1-compat/section-image/section_image.json').read_bytes())
    codes={symbol:int(at) for at,names in image['code_providers'].items() for symbol in names}
    # Current source aliases have independently reviewed original entries.
    aliases=json.loads((ROOT/'config/eng1/sources.json').read_bytes())
    for symbol,binding in aliases.get('symbol_aliases',{}).items():
        if isinstance(binding,dict) and 'original_rva' in binding:codes['_'+symbol]=int(binding['original_rva'],0)
    codes.update({'_dispatch_local_11fc0':0x11fc0,'_dispatch_local_15670':0x15670,
        '_dispatch_local_16790':0x16790,'_dispatch_local_19440':0x19440,
        '_eng1_native_code_target_00374c0':0x374c0})
    md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);md.detail=True
    pe=PE(ROOT/'assets/pc/HERCULES/ENG1.DLL')
    operands=set()
    handler_targets={}
    constants={}
    for i in md.disasm(pe.read_rva(0x15090,1392),pe.image_base+0x15090):
        if i.mnemonic=='mov' and len(i.operands)==2:
            a,b=i.operands
            if a.type==capstone.x86.X86_OP_REG:
                constants[a.reg]=b.imm if b.type==capstone.x86.X86_OP_IMM else None
            if a.type==capstone.x86.X86_OP_MEM and (b.type==capstone.x86.X86_OP_IMM or
                    b.type==capstone.x86.X86_OP_REG and constants.get(b.reg) is not None):
                cell=a.mem.disp-pe.image_base
                if 0x72040<=cell<0x72100:
                    handler_targets[(cell-0x72040)//4]=(b.imm if b.type==capstone.x86.X86_OP_IMM else constants[b.reg])-pe.image_base
        for op in i.operands:
            if op.type==capstone.x86.X86_OP_IMM:operands.add((op.imm-pe.image_base)&0xffffffff)
            if op.type==capstone.x86.X86_OP_MEM:operands.add((op.mem.disp-pe.image_base)&0xffffffff)
    for slot,symbol in re.findall(r'handlers_72040\[(\d+)\] = (\w+);',
            (ROOT/'src/eng1/setup_handler_assignments.inc').read_text()):
        codes['_'+symbol]=handler_targets[int(slot)]
    obj,command=compile_source(ROOT/'src/eng1/setup_source.c',['/O2'])
    try:
        coff=COFF(obj);part=coff.function('_dispatch_local_15090')
        symbols=sorted({r['symbol'] for r in part['relocations']})
        addends={symbol:[struct.unpack_from('<I',part['data'],r['offset'])[0]
            for r in part['relocations'] if r['symbol']==symbol] for symbol in symbols}
        save('setup_compile.json',dict(command=command,compiler_calls=1,object_sha256=sha(obj.read_bytes()),symbols=symbols))
    finally:
        target=obj.parent.resolve();assert target.is_relative_to((ROOT/'build/match').resolve());shutil.rmtree(target)
    s=dict(schema=1,family='own5_setup',functions=['eng1.dispatch_local_15090'],
        scope='Finite setup effects, handler installation, real initialization/category data views and synthetic descriptor records. All real external services and handlers are modeled recording boundaries. No arbitrary level/sublevel, allocation endpoints, nested callee or full engine equivalence claim.',
        regions=[],data_providers=[],recording_hooks={},cases=[],instruction_limit=6000)
    for name,at,size in [('actor',0x50000000,0x140),('middle',0x50001000,0x300),
        ('context',0x50002000,0x100),('descriptor',0x50003000,24),('child',0x50004000,0x140),
        ('actor_b',0x50005000,0x140),('context_b',0x50006000,0x100)]:
        s['regions'].append(dict(name=name,va=hex(at),size=size,initial={'fill':0x5a}))
    nargs={'_initialize_middle_actor':1,'_initialize_normal_actor':1,'_attach_actor':2,
        '_eng1_native_code_target_0027d40':2}
    identities=[]
    for symbol in symbols:
        if symbol in image['data_symbols']:
            at=image['data_symbols'][symbol]
            size=image['measured_sizes'].get(symbol,4)
            # Every binding must have a direct operand in this original function.
            assert all((at+a)&0xffffffff in operands for a in addends[symbol]),(symbol,hex(at),addends[symbol])
            initial={'pe_rva':hex(at)} if at<0x6e800 else {'fill':0x5a}
            s['data_providers'].append(dict(name=symbol,rva=hex(at),type='u8',count=size,
                symbols=[symbol],initial=initial,domain='Existing reviewed bridge identity; synthetic measured prefix, no allocation endpoint.'))
            identities.append(dict(symbol=symbol,rva=hex(at),size=size,source_addends=addends[symbol],
                evidence=image['identity_evidence'].get(symbol)))
        else:
            assert symbol in codes,('unknown code symbol',symbol)
            at=codes[symbol];assert at in operands,(symbol,hex(at))
            s['recording_hooks'][symbol]=dict(rva=hex(at),symbols=[symbol],args=['u32']*nargs.get(symbol,0),pop=0,
                default={'eax':0},domain='Direct original transfer or handler store; modeled callee effects only.')
    p={p['name']:p for p in s['data_providers']}
    p['_g_engine_interface']['count']=8
    p['_g_eng1_setup_categories_55278']['count']=48
    p['_g_active_category_70cfe']['count']=1
    for symbol,at,n in [('_eng1_native_code_target_0015d00',0x15d00,0),
            ('_eng1_native_code_target_002a290',0x2a290,1)]:
        s['recording_hooks'][symbol]=dict(rva=hex(at),symbols=[symbol],args=['u32']*n,pop=0,default={'eax':0},
            domain='19440 nested service; modeled result only.')
    p['_g_engine_interface']['writes']=[[4,'u32',0x50002000]]
    p['_g_normal_actor_pool']['writes']=[[0,'u32',0x50000000]]
    p['_g_middle_actor_pool']['writes']=[[0,'u32',0x50001000]]
    p['_g_collision_context']['writes']=[[0,'u32',0x50000000]]
    p['_eng1_descriptor_rows_5a690']['initial']={'fill':0}
    p['_eng1_descriptor_rows_5a690']['writes']=[[i*24+12,'u32',0x50003000] for i in range(12)]
    # Modern MSVC folds the address-taken local handler into a local clone.
    # Compose its real body on both sides rather than pretending that clone is
    # an intercepted external service.
    del s['recording_hooks']['_dispatch_local_19440']
    s['functions'].append('eng1.dispatch_local_19440')
    s['trace_helpers']={'eng1.dispatch_local_19440':{'args':[],'internal':True}}
    for level in [0,1,3,6,7,9,11]:
        for flags in [0,0x1e00,0xffffffff]:
            s['cases'].append(dict(name=f'level{level}-flags{flags:x}',entry=s['functions'][0],args=[],returns=[],
                writes={'context':[[0,'u8',level],[1,'u8',0],[0x30,'u32',flags]],
                    'descriptor':[[0,'u16',0xfff0],[2,'u16',0xfff8],[4,'u8',0xff]]}))
    save('setup_identity_review.json',dict(native_function_rva='0x15090',native_sha256=sha(pe.read_rva(0x15090,1392)),
        data_bindings=identities,handler_targets={str(k):hex(v) for k,v in handler_targets.items()},
        rule='Every used bridge and code RVA independently occurs in the original function operands; code ABI checked at call sites.'))
    save('setup_fixture.json',s)
    print(len(s['cases']))


if __name__=='__main__':run()
