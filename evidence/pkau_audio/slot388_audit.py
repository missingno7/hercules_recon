"""Focused immutable-PC slot/argument-consumption audit; no host execution."""
import sys, json, hashlib, time
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"recovery.json").is_file())
OUT=ROOT/'work/pkau/lowword'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'scripts'))
import env
import interface_slots as iface
from pe import PE
from capstone import Cs,CS_ARCH_X86,CS_MODE_32
catalog=json.loads((ROOT/iface.CATALOG).read_bytes())
original=Path('D:/Prog/hercules_recon')
images={name:PE(original/path) for name,(path,_) in iface.IMAGES.items()}
for name,(_,expected) in iface.IMAGES.items():
    assert iface.digest(images[name].data)==expected,name
start=time.monotonic()
inventories={name:iface.code_inventory(pe,catalog['code_entries'][name]) for name,pe in images.items()}
modules,loader=iface.loader_chain(images,inventories)
host=images['HERCULES.EXE']
native=iface.NativeABI(host,inventories['HERCULES.EXE'],catalog['call_stack_effects'])
abi=native.measure(0xbf20,0xc0,True)
assert not abi['unresolved'] and not abi['stack_writes'] and not abi['tail_transfers']
arg2=[r for r in abi['stack_reads'] if r['argument_word']==2]
assert len(arg2)==1 and arg2[0]['rva']==0xbf38 and arg2[0]['entry_esp_offset']==8 and arg2[0]['size']==2
assert host.read_rva(0x36540,4)==bytes.fromhex('20bf4000')
decoder=Cs(CS_ARCH_X86,CS_MODE_32)
def disasm(pe,rva,size):
    return [dict(rva=hex(i.address),bytes=i.bytes.hex(),instruction=i.mnemonic+' '+i.op_str) for i in decoder.disasm(pe.read_rva(rva,size),rva)]
wrappers=[]
for row in catalog['wrappers']:
    name=row['target'].split('/')[-1].upper()
    pe=images[name];at=int(row['rva'],0)
    shape=iface.wrapper_shape(pe.read_rva(at,row['size']),at)
    if shape['address']-pe.image_base-iface.ROOTS[name]!=0x388: continue
    wrappers.append(dict(module=name,rva=row['rva'],size=row['size'],shape=shape,instructions=disasm(pe,at,row['size'])))
assert {r['module'] for r in wrappers}=={'ENG1.DLL','ENG3.DLL','TITLE.DLL'}
report=dict(schema=1,question='Can any bit 16..31 of slot_388 argument 2 affect an original installed provider?',
 verdict='NO: all three copied slots resolve to host HERCULES.EXE RVA 0xbf20; its only read of argument 2 is a WORD load.',
 inputs={path:expected for path,expected in iface.IMAGES.values()},
 derivation_inputs={path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in [iface.CATALOG,'scripts/interface_slots.py','scripts/fixed_slot.py','scripts/pe.py']},
 host_table_cell=dict(table_rva='0x361b8',slot_offset='0x388',cell_rva='0x36540',bytes='20bf4000',target_va='0x40bf20',target_rva='0xbf20'),
 loader=loader,modules=modules,wrappers=wrappers,provider=dict(module='HERCULES.EXE',rva='0xbf20',size=0xc0,sha256=iface.digest(host.read_rva(0xbf20,0xc0)),abi=abi,instructions=disasm(host,0xbf20,0xc0)),
 consumption=dict(load='0xbf38 mov ax,word ptr [esp+0x18]; four saved DWORDs make this entry ESP+8',
 checks=['0xbf3d test ax,ax','0xbf46 cmp ax,0x7f'],
 derived_index='0xbf50 movsx ebx,ax replaces all 32 EBX bits from the low WORD; only this derived index reaches +0x144 and +0x44 program tables.',
 outgoing_calls=['0xbfb7 calls 0xf940 with a sample read from the table, not the incoming program DWORD','0xbfc4 calls 0xc160 with returned voice and computed left/right'],
 high_word_paths='No stack alias escapes; no argument-2 DWORD read/store; no indirect transfer; no tail; all exits and both direct callees are covered by NativeABI stack-effect inventory.'),
 limitations='Static installed table and original code only. Existing loader audit excludes additional direct table writers and table-address escapes; arbitrary hostile memory corruption is outside scope. The DLL wrappers forward DWORD slots but install no replacement provider.',
 seconds=time.monotonic()-start,compiler_calls=0,native_processes=0)
(OUT/'slot388_consumption.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
print(json.dumps(dict(verdict=report['verdict'],wrappers=[(r['module'],r['rva']) for r in wrappers],provider='HERCULES.EXE:0xbf20',argument2_reads=arg2,seconds=report['seconds'])))
