"""Read-only original access audit; run from the lane checkout, no host execution."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from pe import PE
import capstone


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def build(original=Path('D:/Prog/hercules_recon')):
    rows = json.loads((ROOT / 'recovery.json').read_bytes())['functions']
    title = [r for r in rows if r['target'].endswith('/TITLE.DLL')]
    target = original / title[0]['target']
    pe = PE(target)
    assert sha(pe.data) == title[0]['target_sha256']
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    cs.detail = True
    cs.skipdata = True
    # Independent entry decodes supplement the linear decode at embedded tables.
    instructions = {}
    for r in title:
        for ins in cs.disasm(pe.read_rva(int(r['rva'], 0), r['size']), int(r['rva'], 0)):
            if ins.id:
                instructions.setdefault(ins.address, ins)
    for sec in pe.sections:
        if sec['characteristics'] & 0x20000000:
            for ins in cs.disasm(pe.read_rva(sec['virtual_address'], sec['virtual_size']), sec['virtual_address']):
                if ins.id:
                    instructions.setdefault(ins.address, ins)
    relocs = [e.rva for b in pe.pe.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type == 3]
    result = dict(schema=1, target=title[0]['target'], target_sha256=sha(pe.data),
                  recovery_sha256=sha((ROOT / 'recovery.json').read_bytes()),
                  method='All HIGHLOW entries, independent recovery-entry decode and supplemental linear decode; raw pointer search across every file-backed section.',
                  limitations=['Computed pointers and arbitrary external writes are not exhausted by a relocation audit.',
                               'Identical preferred VAs in another DLL are not proof of TITLE cross-module identity.'], owners={})
    for root, end in [(0x29128, 0x2912c), (0x29f98, 0x29f9c)]:
        refs = []
        for at in relocs:
            value = struct.unpack('<I', pe.read_rva(at, 4))[0] - pe.image_base
            if not root <= value < end:
                continue
            choices = [i for i in instructions.values() if i.address <= at and at + 4 <= i.address + i.size]
            # Prefer the exact Capstone operand field, never an overlapping false decode.
            choices = [i for i in choices if at - i.address in (i.disp_offset, i.imm_offset)]
            ins = min(choices, key=lambda i: i.size) if choices else None
            row = dict(field_rva=hex(at), target_rva=hex(value))
            if ins is not None:
                row.update(instruction_rva=hex(ins.address), instruction=ins.mnemonic + ' ' + ins.op_str,
                           bytes=bytes(ins.bytes).hex(), instruction_sha256=sha(bytes(ins.bytes)),
                           functions=[r['id'] for r in title if int(r['rva'], 0) <= ins.address < int(r['rva'], 0) + r['size']],
                           operands=[dict(type=o.type, size=o.size, access=o.access) for o in ins.operands])
            else:
                row['kind'] = 'data_pointer' if any(s['virtual_address'] <= at < s['virtual_address'] + s['virtual_size'] and not s['characteristics'] & 0x20000000 for s in pe.sections) else 'UNDECODED'
            refs.append(row)
        raw_fields = []
        for sec in pe.sections:
            raw = pe.data[sec['raw_offset']:sec['raw_offset'] + sec['raw_size']]
            for offset in range(len(raw) - 3):
                val = struct.unpack_from('<I', raw, offset)[0] - pe.image_base
                if root <= val < end:
                    at = sec['virtual_address'] + offset
                    raw_fields.append(dict(rva=hex(at), target_rva=hex(val), highlow=at in relocs))
        initial = bytes(pe.pe.get_memory_mapped_image()[root:end])
        result['owners'][hex(root)] = dict(examined_span=[hex(root), hex(end)],
            initial_hex=initial.hex(), initial_sha256=sha(initial), references=refs,
            raw_pointer_fields=raw_fields,
            neighbour_references=[dict(field_rva=hex(at), target_rva=hex(struct.unpack('<I', pe.read_rva(at,4))[0]-pe.image_base)) for at in relocs
                if root-0x20 <= struct.unpack('<I',pe.read_rva(at,4))[0]-pe.image_base < end+0x20])
    # Follow the copied engine table into the PC host. No DLL preferred-base
    # address is treated as an intermodule identity merely because it matches.
    host_row=next(r for r in rows if r['id']=='exe.host_zero_callback')
    host=PE(original/host_row['target'])
    assert sha(host.data)==host_row['target_sha256']
    image=host.pe.get_memory_mapped_image()
    at=0x361b8
    assert struct.unpack_from('<I',image,at)[0]==0x5ac00cac
    slots={}
    for offset in [0x1c,0x20,0x48,0x64,0x68,0x80]:
        value=struct.unpack_from('<I',image,at+offset)[0]-host.image_base
        slots[hex(offset)]=dict(field_rva=hex(at+offset),callee_rva=hex(value))
    result['prefix_consumers']=dict(host=host_row['target'],host_sha256=sha(host.data),
        host_table_rva=hex(at),slots=slots,format_rva='0x36024',
        format_hex=image[0x36024:image.index(b'\0',0x36024)+1].hex(),
        observations=['TITLE c1f0 copies 250 DWORDs to 2bb40 after the signature check.',
            'TITLE c280/slot1c reaches the host zero callback (a340), which does not read the prefix.',
            'TITLE c2a0/slot20 reaches host async 3d90; c3f0/slot68 reaches sync 3b50.',
            'TITLE c3d0/slot64 reaches host 4040, not open-only 3c50. Slot80 is the independent open-only service.',
            'Host 4040 forwards both path arguments at 40c4 to engine-select 5cd0; its 5cf3..5cff formatting site also reads the same prefix/suffix.',
            'The observed host formatting sites pass prefix/suffix to sprintf with the original %s%s format.',
            'No observed consumer writes through the prefix. This establishes empty-string use, not allocation extent.'],
        spans=[])
    for module,original_pe,start,size in [('TITLE',pe,0xc1f0,0x80),('TITLE',pe,0xc280,0x50),
                ('TITLE',pe,0xc3d0,0x40),('EXE',host,0xa340,16),('EXE',host,0x3b50,0x25),
                ('EXE',host,0x3d90,0x35),('EXE',host,0x3c50,0x30),('EXE',host,0x4040,0x90),('EXE',host,0x5cd0,0x37),('EXE',host,0x40d0,0x20)]:
        raw=original_pe.read_rva(start,size)
        result['prefix_consumers']['spans'].append(dict(module=module,rva=hex(start),size=size,sha256=sha(raw),
            instructions=[dict(rva=hex(i.address),instruction=i.mnemonic+' '+i.op_str) for i in cs.disasm(raw,start) if i.id]))
    return result


if __name__ == '__main__':
    output = ROOT / 'work/ownt/access_audit.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    value = build()
    output.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')
    for owner, facts in value['owners'].items():
        print(owner, len(facts['references']), 'HIGHLOW references;', len(facts['raw_pointer_fields']), 'raw fields')
        for r in facts['references']:
            print(r['field_rva'], r.get('instruction', r.get('kind')))
