import sys, json, hashlib, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from pe import PE
import capstone as cs

OUT=ROOT/'work/own3'
OUT.mkdir(exist_ok=True,parents=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,x):p.write_bytes((json.dumps(x,indent=2)+'\n').encode())
rows=json.loads((ROOT/'recovery.json').read_bytes())['functions']
md=cs.Cs(cs.CS_ARCH_X86,cs.CS_MODE_32);md.detail=True;md.skipdata=True
pe=PE(ROOT/'assets/pc/HERCULES/ENG3.DLL')
cells=[0x42540,0x40b8c,0x41448]
relocs={e.rva for b in pe.pe.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type==3}
ins=[]
for sec in pe.sections:
 if sec['characteristics']&0x20000000:
  ins+=list(md.disasm(pe.read_rva(sec['virtual_address'],sec['virtual_size']),sec['virtual_address']))
def line(i):return dict(rva=hex(i.address),size=i.size,text=i.mnemonic+' '+i.op_str,sha256=sha(i.bytes))
def containing(at):
 return [r['id'] for r in rows if r['target'].endswith('ENG3.DLL') and int(r['rva'],0)<=at<int(r['rva'],0)+r['size']]
records={hex(c):[] for c in cells}
for n,i in enumerate(ins):
 if not i.id:continue
 for op in i.operands:
  addr=op.imm if op.type==cs.x86.X86_OP_IMM else op.mem.disp if op.type==cs.x86.X86_OP_MEM else -1
  if addr-pe.image_base in cells:
   c=addr-pe.image_base
   records[hex(c)].append(dict(**line(i),operand_size=op.size,access=op.access,base=md.reg_name(op.mem.base) if op.type==cs.x86.X86_OP_MEM else None,index=md.reg_name(op.mem.index) if op.type==cs.x86.X86_OP_MEM else None,relocations=[hex(x) for x in sorted(relocs) if i.address<=x<i.address+i.size],functions=containing(i.address),context=[line(j) for j in ins[max(0,n-4):n+5]]))
datarefs=[]
for at in sorted(relocs):
 v=struct.unpack('<I',pe.read_rva(at,4))[0]-pe.image_base
 if v in cells:
  datarefs.append(dict(rva=hex(at),target=hex(v),executable=any(s['characteristics']&0x20000000 and s['virtual_address']<=at<s['virtual_address']+s['virtual_size'] for s in pe.sections)))
mods=[]
cross=[]
for name in ['HERCULES.EXE','TITLE.DLL','ENG1.DLL','ENG3.DLL']:
 p=ROOT/'assets/pc/HERCULES'/name
 if not p.exists():p=ROOT/'work/discs/pc_install'/name
 if not p.exists():
  mods.append(dict(module=name,available=False));continue
 m=PE(p);meta=m.metadata()
 mods.append(dict(module=name,sha256=sha(m.data),image_base=hex(m.image_base),imports=meta['imports'],exports=meta['exports']))
 if name!='ENG3.DLL':
  for sec in m.sections:
   if not sec['characteristics']&0x20000000:continue
   for i in md.disasm(m.read_rva(sec['virtual_address'],sec['virtual_size']),sec['virtual_address']):
    if not i.id:continue
    for op in i.operands:
     v=op.imm if op.type==cs.x86.X86_OP_IMM else op.mem.disp if op.type==cs.x86.X86_OP_MEM else -1
     if v-pe.image_base in cells:
      local=v-m.image_base;zone=next((s['name'] for s in m.sections if s['virtual_address']<=local<s['virtual_address']+s['virtual_size']),None)
      cross.append(dict(module=name,**line(i),numeric_target=hex(v),module_local_rva=hex(local),module_local_section=zone,note='Equal preferred VA is not shared storage. Resolve in the instruction-owning module; first-party DLLs reuse preferred base.'))
host=PE(ROOT/'assets/pc/HERCULES/HERCULES.EXE')
host_refs=[]
for at,size,sites in [(0x4570,288,[0x457a,0x4626,0x463e,0x4667,0x467d]),(0x4750,112,[0x47a3,0x47ad]),(0x47c0,112,[0x47f6,0x47f9]),(0x4690,192,[0x46c7,0x471a]),(0x48a0,336,[0x493d,0x4982,0x4989])]:
 ii=list(md.disasm(host.read_rva(at,size),at))
 host_refs.append(dict(function_rva=hex(at),size=size,sha256=sha(host.read_rva(at,size)),owner_slot_accesses=[line(i) for i in ii if i.address in sites]))
assert struct.unpack('<I',host.read_rva(0x361b8+0x78,4))[0]==host.image_base+0x4570
dump(OUT/'accesses.json',dict(schema=1,target_sha256=sha(pe.data),image_base=hex(pe.image_base),sections=pe.sections,scope='Exhaustive linear executable-section disassembly direct operands exactly naming three cells, with complete HIGHLOW target inventory. Three other modules scanned for equal numeric addresses, resolved only in their own module coordinates. Indirect allocator owner-slot chain reviewed separately; no reachability or full pointee completeness claim.',accesses=records,relocations_to_cells=datarefs,modules=mods,equal_numeric_targets_other_modules=cross,host_owner_slot_chain=dict(target_sha256=sha(host.data),interface_table_rva='0x361b8',allocator_slot_offset='0x78',allocator_value='0x404570',functions=host_refs,interpretation='ENG3 0x1a34d passes &cell42540 through 0x1fa50/interface+0x78 to EXE allocator4570. Allocator reads/writes four bytes in the local cell and retains its address in block header payload-4. Host free4750 clears that owner cell. Shrink4690 and compaction48a0 can rebind generic owner slots; bulk47c0 reads them. ENG3 allocation flag0x10 pins actor/frame blocks, so compaction/bulk-free skip them; explicit free still clears. These are conditional indirect accesses, not imported storage.')))
for c,rr in records.items():
 print(c,len(rr))
 for r in rr:
  if r['access']&2 or r['base'] is None:print(' WRITE/ADDRESS',r['rva'],r['text'],r['functions'])
print('noncode refs',[r for r in datarefs if not r['executable']])
