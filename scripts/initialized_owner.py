"""Independent placement of complete initializer bytes for a named DLL data owner.

Placement comes from a whole-image search of freshly compiled owner bytes.
The caller's encoded destination is only checked after that search succeeds.
"""
import hashlib
import re
import struct

from coff import COFF
from cv4_sizes import data_sizes
from pe import PE

PROFILE = 'complete-initialized-owner-v1'
POINTER_PAYLOAD = 'literal-child-pointer-payload-v1'
MIN_SIZE, MAX_SIZE = 8, 65536
KEYS = {'kind', 'data_profile', 'owner', 'rva', 'size', 'sha256', 'evidence', 'references'}


def validate_record(record, name):
    pointer = 'pointer_payload' in record
    if (set(record) != (KEYS | {'pointer_payload'} if pointer else KEYS) or
            record['kind'] != 'data' or record['data_profile'] != PROFILE or
            type(record['rva']) is not int or record['rva'] < 0 or
            type(record['size']) is not int or not MIN_SIZE <= record['size'] <= MAX_SIZE or
            not isinstance(record['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', record['sha256'])):
        raise ValueError('Invalid complete initialized owner record')
    owner = record['owner']
    if (not isinstance(owner, dict) or set(owner) != {'source', 'flags', 'symbol'} or
            owner['symbol'] != name or not isinstance(owner['source'], str) or
            not isinstance(owner['flags'], list) or not all(isinstance(f, str) for f in owner['flags'])):
        raise ValueError('Complete initialized owner requires the same external COFF name')
    uses = record['references']
    if not isinstance(uses, list) or not uses or any(
            not isinstance(u, dict) or set(u) != {'offset', 'type', 'addend'} or
            any(type(v) is not int for v in u.values()) or u['offset'] < 0 or u['type'] != 6 or
            not 0 <= u['addend'] < record['size'] for u in uses):
        raise ValueError('Complete initialized owner requires bounded DIR32 uses')
    if pointer:
        pointer_claims(record, name)
    return owner


def owner_profile(record, name, root):
    owner = validate_record(record, name)
    source = (root / owner['source']).resolve()
    if not source.is_relative_to((root / 'src').resolve()) or source.suffix.lower() not in ('.c', '.cpp'):
        raise ValueError('Complete initialized owner requires canonical C or C++ source')
    return source, tuple(owner['flags'])


def unique_symbol(coff, name):
    hits = [sym for sym in coff.symbols.values() if sym['name'] == name]
    if len(hits) != 1 or hits[0]['storage'] != 2 or hits[0]['type'] or hits[0]['aux']:
        raise ValueError('Expected one strong external COFF data symbol: ' + name)
    return hits[0]


def owner_extent(coff, debug, name, extent):
    symbol = unique_symbol(coff, name)
    number, start = symbol['section'], symbol['value']
    if not 1 <= number <= len(coff.sections):
        raise ValueError('Complete initialized owner requires a definition')
    section = coff.sections[number - 1]
    end = start + extent
    sizes = data_sizes(debug, coff)
    if (not section['flags'] & 0x40 or section['flags'] & (0x220010a0) or
            len(section['data']) != section['size'] or end > section['size'] or
            sizes.get(name) != extent):
        raise ValueError('Initialized owner lacks an exact CodeView extent in ordinary initialized storage')
    for other in coff.symbols.values():
        if other is symbol or other['section'] != number or (other['storage'] == 3 and other['aux']):
            continue  # Standard COFF section definition is metadata.
        if (start <= other['value'] < end or
                other['value'] < start < other['value'] + (sizes.get(other['name']) or 0)):
            raise ValueError('Initialized owner overlaps another COFF symbol')
    return section, start


def owner_bytes(coff, debug, name, extent):
    section, start = owner_extent(coff, debug, name, extent)
    if payload_relocations(section, start, extent):
        raise ValueError('Initialized owner contains a relocation')
    payload = section['data'][start:start + extent]
    if len(set(payload)) < 3:
        raise ValueError('Initialized owner has insufficient literal variation')
    return payload


def payload_relocations(section, start, extent):
    return [rel for rel in section['relocations']
            if rel['offset'] < start + extent and start < rel['offset'] + 4]


def native_placement(pe, payload, pointer_offsets=(), fixups=None):
    """Search before consuming the claimed address, including ineligible duplicate locations."""
    from file_data_owner import verify_native_storage, _fixups

    if pe.pe.FILE_HEADER.Machine != 0x14c or pe.pe.OPTIONAL_HEADER.Magic != 0x10b:
        raise ValueError('Initialized owner supports i386 PE32 only')
    hits = []
    for section in pe.sections:
        length = min(section['virtual_size'], section['raw_size'])
        if length < len(payload):
            continue
        rva = section['virtual_address']
        data = pe.read_rva(rva, length)
        first = data.find(payload)
        if first < 0:
            continue
        if hits or data.find(payload, first + 1) >= 0:
            raise ValueError('Complete initializer has multiple native placements')
        hits.append(rva + first)
    if not hits:
        raise ValueError('Complete initializer has no native placement')
    base = hits[0]
    verify_native_storage(pe, base, len(payload))
    end = base + len(payload)
    if sum(s['virtual_address'] < end and base < s['virtual_address'] + max(s['virtual_size'], s['raw_size'])
           for s in pe.sections) != 1:
        raise ValueError('Initialized owner overlaps PE sections')
    if fixups is None:
        fixups = _fixups(pe)
    actual_fixups = sorted((at - base, kind) for at, kind in fixups if base - 3 <= at < end)
    if actual_fixups != [(at, 3) for at in sorted(pointer_offsets)]:
        raise ValueError('Initialized owner overlaps a native base relocation')
    if any(slot.address - pe.image_base < end and base < slot.address - pe.image_base + 4
           for item in getattr(pe.pe, 'DIRECTORY_ENTRY_IMPORT', []) for slot in item.imports):
        raise ValueError('Initialized owner overlaps the import address table')
    return base


def pointer_claims(record, name):
    survey = record['pointer_payload']
    if (not isinstance(survey, dict) or set(survey) != {'profile', 'children'} or
            survey['profile'] != POINTER_PAYLOAD or not isinstance(survey['children'], dict) or
            not survey['children'] or name in survey['children']):
        raise ValueError('Invalid initialized pointer payload proof')
    for child in survey['children'].values():
        if (not isinstance(child, dict) or set(child) != {'rva', 'size', 'sha256'} or
                type(child['rva']) is not int or child['rva'] < 0 or
                type(child['size']) is not int or not MIN_SIZE <= child['size'] <= MAX_SIZE or
                not isinstance(child['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', child['sha256'])):
            raise ValueError('Invalid initialized pointer payload child')
    return survey['children']


def pointer_fixups(pe):
    """Read the exact loader inventory. The PE adapter may discard duplicate entries."""
    directory = pe.pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    data = pe.read_rva(directory.VirtualAddress, directory.Size)
    offset, fixups = 0, []
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError('Truncated initialized pointer payload relocation block')
        page, size = struct.unpack_from('<II', data, offset)
        if page & 0xfff or size < 8 or size % 4 or offset + size > len(data):
            raise ValueError('Invalid initialized pointer payload relocation block')
        for (entry,) in struct.iter_unpack('<H', data[offset + 8:offset + size]):
            kind = entry >> 12
            if kind == 3:
                fixups.append((page + (entry & 0xfff), kind))
            elif kind:
                raise ValueError('Unsupported initialized pointer payload relocation type')
        offset += size
    return fixups


def resolve_pointer_payload(pe, ordinary, debug, name, extent):
    """Reify complete pointer bytes from independently placed, literal same-TU children."""
    section, start = owner_extent(ordinary, debug, name, extent)
    sizes = data_sizes(debug, ordinary)
    payload = bytearray(section['data'][start:start + extent])
    children, fields = {}, set()
    fixups = pointer_fixups(pe)
    rels = payload_relocations(section, start, extent)
    if len(rels) < 2:
        raise ValueError('Initialized pointer payload requires at least two pointer fields')
    for rel in rels:
        off, child = rel['offset'] - start, rel['symbol']
        cell = set(range(off, off + 4))
        if (rel['type'] != 6 or off < 0 or off + 4 > extent or fields & cell or child == name):
            raise ValueError('Invalid, overlapping or recursive initialized pointer field')
        addend = struct.unpack_from('<i', payload, off)[0]
        if child not in children:
            size = sizes.get(child)
            if size is None or not MIN_SIZE <= size <= MAX_SIZE:
                raise ValueError('Pointer child lacks a bounded CodeView literal extent')
            literal = owner_bytes(ordinary, debug, child, size)
            children[child] = dict(rva=native_placement(pe, literal, fixups=fixups), size=size,
                                   sha256=hashlib.sha256(literal).hexdigest())
        bound = children[child]
        if not 0 <= addend < bound['size'] or pe.image_base + bound['rva'] + addend >= 2**32:
            raise ValueError('Initialized pointer child addend exceeds its supported extent')
        struct.pack_into('<I', payload, off, pe.image_base + bound['rva'] + addend)
        fields.update(cell)
    rva = native_placement(pe, payload, [rel['offset'] - start for rel in rels], fixups)
    prior = [(rva, extent)]
    for bound in children.values():
        at, size = bound['rva'], bound['size']
        if any(other < at + size and at < other + length for other, length in prior):
            raise ValueError('Initialized pointer payload overlaps a literal owner')
        prior.append((at, size))
    return bytes(payload), rva, children


def verify_identity(pe, ordinary, debug, name, record):
    validate_record(record, name)
    if 'pointer_payload' in record:
        payload, base, children = resolve_pointer_payload(pe, ordinary, debug, name, record['size'])
        if children != pointer_claims(record, name):
            raise ValueError('Independent initializer child inventory differs from the pointer proof')
    else:
        payload = owner_bytes(ordinary, debug, name, record['size'])
    if hashlib.sha256(payload).hexdigest() != record['sha256']:
        raise ValueError('Initialized owner payload pin is stale')
    if 'pointer_payload' not in record:
        base = native_placement(pe, payload)
    if base != record['rva']:
        raise ValueError('Independent initializer placement differs from the binding')
    receipt = dict(profile=PROFILE, symbol=name, rva=base, bytes=len(payload), sha256=record['sha256'])
    if 'pointer_payload' in record:
        receipt['pointer_payload'] = record['pointer_payload']
    return receipt


def verify_use_fields(section, pe, rva, size, name, record):
    import capstone

    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    # This profile deliberately defers callers with inline data tables.
    instructions = list(decoder.disasm(section['data'], rva))
    if sum(ins.size for ins in instructions) != size:
        raise ValueError('Initialized owner requires a complete caller instruction decode')
    fields = {}
    for ins in instructions:
        for index, op in enumerate(ins.operands):
            if op.type == capstone.x86.X86_OP_MEM and ins.disp_size == 4:
                fields[ins.address - rva + ins.disp_offset] = (ins, op)
            if op.type == capstone.x86.X86_OP_IMM and ins.imm_size == 4:
                fields[ins.address - rva + ins.imm_offset] = (ins, op)
    from file_data_owner import _fixups
    fixups = pointer_fixups(pe) if 'pointer_payload' in record else _fixups(pe)
    for use in record['references']:
        off, addend = use['offset'], use['addend']
        actual = [rel for rel in section['relocations'] if rel['offset'] == off]
        if (len(actual) != 1 or actual[0]['symbol'] != name or actual[0]['type'] != 6 or
                off + 4 > size or struct.unpack_from('<i', section['data'], off)[0] != addend):
            raise ValueError('Initialized owner COFF symbol/type/addend differs')
        if off not in fields:
            raise ValueError('Initialized owner requires a complete absolute operand')
        ins, op = fields[off]
        if op.type == capstone.x86.X86_OP_MEM:
            if (ins.addr_size != 4 or op.mem.segment or
                    (ins.mnemonic != 'lea' and addend + op.size > record['size'])):
                raise ValueError('Initialized owner memory reference exceeds its supported extent')
        elif ins.mnemonic not in ('mov', 'push'):
            raise ValueError('Unsupported initialized owner address materialization')
        at = rva + off
        if ([entry for entry in fixups if at - 3 <= entry[0] < at + 4] != [(at, 3)] or
                struct.unpack('<I', pe.read_rva(at, 4))[0] != pe.image_base + record['rva'] + addend):
            raise ValueError('Native initializer operand/fixup differs')


def verify_disjoint(records):
    """Track physical claims for all supplied rows of one module."""
    storage = {(name, rec['rva'], rec['size']) for name, rec in records if rec.get('kind') in ('data', 'bss', 'import')}
    claims = [(name, rec['rva'], rec['size']) for name, rec in records if rec.get('data_profile') == PROFILE]
    for name, rec in records:
        if rec.get('data_profile') == PROFILE and 'pointer_payload' in rec:
            claims.extend((child, bound['rva'], bound['size'])
                          for child, bound in pointer_claims(rec, name).items())
    storage.update(claims)
    for name, start, extent in claims:
        if any((other, at, span) != (name, start, extent) and
               (other == name or at < start + extent and start < at + span)
               for other, at, span in storage):
            raise ValueError('Initialized owner conflicts with another storage claim: ' + name)


def relocated_compare(obj, symbol, target, rva, size, bindings, storage_owners, storage_aliases, debug_owners):
    """Opt-in extension; preserve the pinned strict comparator's exact comparison."""
    from fixed_disp32 import relocated_compare as compare
    from match import reference_digest
    if bindings.get('tables'):
        raise ValueError('Complete initialized owners with inline tables need separate verification')
    caller, pe = COFF(obj), PE(target)
    section = caller.function(symbol)
    records = bindings['symbols']
    verify_disjoint(list(records.items()))
    checks, stripped = [], dict(records)
    for name, record in records.items():
        if record.get('data_profile') != PROFILE:
            continue
        sym = unique_symbol(caller, name)
        if sym['section'] or sym['value']:
            raise ValueError('Complete initialized owner needs a separate undefined caller symbol')
        if name not in storage_owners or name not in debug_owners:
            raise ValueError('Complete initialized owner requires fresh ordinary and CodeView objects')
        check = verify_identity(pe, COFF(storage_owners[name]), COFF(debug_owners[name]), name, record)
        verify_use_fields(section, pe, rva, size, name, record)
        checks.append(check)
        stripped[name] = {k: v for k, v in record.items() if k not in ('data_profile', 'owner', 'pointer_payload')}
    result = compare(obj, symbol, target, rva, size, dict(bindings, symbols=stripped),
                     storage_owners=storage_owners, storage_aliases=storage_aliases)
    # Publication pins the reviewed document, including the owner proof checked above.
    result['bindings_sha256'] = reference_digest(bindings)
    result.setdefault('data_checks', []).extend(checks)
    return result
