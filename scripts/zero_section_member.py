"""Opt-in proof of one external object in an ordinary, multi-object .bss.

The COFF neighbours bound the object but do not prove its type size. A fresh
CodeView object with the same layout supplies that independent size, including
when an alignment gap would otherwise look like capacity. Native identity and
relocation checks remain with the relocated comparator. This extension leaves
the evidence-pinned zero_storage.py and masked.py implementations intact.
"""
import struct
from pathlib import Path

from coff import COFF
from zero_storage import owner_profile as ordinary_profile

PROFILE = 'zero-section-member-v1'


def owner_profile(record, name, root):
    if (record.get('owner_storage') != PROFILE or record.get('kind') != 'bss'
            or record.get('owner', {}).get('symbol') != name
            or set(record) & {'source_alias', 'alias_profile', 'member'}):
        raise ValueError('A zero-section member needs an external same-name owner without aliases')
    offset = record.get('section_member', {}).get('offset') if isinstance(record.get('section_member'), dict) else None
    if type(offset) is not int or offset < 0:
        raise ValueError('Invalid reviewed zero-section member offset')
    if type(record.get('size')) is not int or record['size'] <= 0:
        raise ValueError('Invalid reviewed zero-section member size')
    ordinary = {k: v for k, v in record.items() if k != 'owner_storage'}
    return ordinary_profile(ordinary, name, root)


def layout(coff, name):
    """Return the external symbol and the ordered, unique starts of its ordinary .bss."""
    found = [s for s in coff.symbols.values() if s['name'] == name]
    if len(found) != 1:
        raise ValueError('Zero-section member symbol is missing or ambiguous: ' + name)
    sym = found[0]
    number = sym['section']
    if sym['storage'] != 2 or sym['type'] or sym['aux'] or not 1 <= number <= len(coff.sections):
        raise ValueError('Zero-section member must be a strong external data object: ' + name)
    sec = coff.sections[number - 1]
    if (sec['name'] != '.bss' or sec['data'] or sec['relocations']
            or sec['flags'] & 0xc0000080 != 0xc0000080 or sec['flags'] & ~0xc0f00080
            or sec['flags'] & 0xf00000 == 0xf00000
            or sum(s['name'] == '.bss' for s in coff.sections) != 1
            or struct.unpack_from('<I', coff.data, 20 + 40 * (number - 1) + 20)[0]):
        raise ValueError('Zero-section member requires ordinary uninitialized .bss without relocations or COMDAT')
    starts = set()
    definitions = 0
    for symbol in coff.symbols.values():
        if symbol['section'] != number:
            continue
        at = symbol['value']
        if symbol['name'] == '.bss' and symbol['storage'] == 3 and not at and not symbol['type']:
            aux = symbol['aux']
            if (len(aux) != 1 or struct.unpack_from('<I', aux[0])[0] != sec['size'] or any(aux[0][4:])):
                raise ValueError('Invalid ordinary .bss section definition')
            definitions += 1
            continue
        if (symbol['storage'] not in (2, 3) or symbol['type'] or symbol['aux']
                or not 0 <= at < sec['size'] or at in starts):
            raise ValueError('Invalid or overlapping .bss symbol inventory')
        starts.add(at)
    if definitions > 1 or len(starts) < 2:
        raise ValueError('Zero-section member requires multiple objects in one .bss')
    return sym, dict(offset=sym['value'], section_size=sec['size'], offsets=sorted(starts)), sec['flags']


def verify_object(objects, name, record):
    from cv4_sizes import data_sizes
    if not isinstance(objects, tuple) or len(objects) != 2:
        raise ValueError('Zero-section member needs ordinary and fresh CodeView objects')
    ordinary, debug = (COFF(path) for path in objects)
    sym, actual, flags = layout(ordinary, name)
    reviewed = record.get('section_member')
    if (not isinstance(reviewed, dict) or set(reviewed) != set(actual)
            or type(reviewed['offset']) is not int or type(reviewed['section_size']) is not int
            or not isinstance(reviewed['offsets'], list) or any(type(at) is not int for at in reviewed['offsets'])
            or actual != reviewed):
        raise ValueError('Zero-section member offset or complete .bss inventory differs from the review')
    debug_sym, debug_layout, debug_flags = layout(debug, name)
    if debug_layout != actual or debug_flags != flags or debug_sym['type'] != sym['type']:
        raise ValueError('CodeView and ordinary .bss layouts differ')
    extent, start = record['size'], sym['value']
    end = next(at for at in [*actual['offsets'], actual['section_size']] if at > start)
    if type(extent) is not int or not 0 < extent <= end - start:
        raise ValueError('Zero-section member exceeds its .bss object boundary')
    if data_sizes(debug, ordinary).get(name) != extent:
        raise ValueError('Zero-section member size differs from the exact CodeView type, excluding alignment')
    for use in record['references']:
        if use['type'] != 6 or type(use['addend']) is not int or not 0 <= use['addend'] < extent or use.get('one_past'):
            raise ValueError('Zero-section member relocation addend must stay inside its object')
    return sym


def verify_caller(obj, sym, owner, name, record):
    """A same-unit strong caller definition must be the very object just proved."""
    if record.get('owner', {}).get('symbol') != name or set(record) & {'source_alias', 'alias_profile', 'member'}:
        raise ValueError('Zero-section member cannot carry aliases')
    verified = verify_object(owner, name, record)
    if sym['section'] == 0 and not sym['value'] and sym['storage'] == 2 and not sym['type'] and not sym['aux']:
        return
    if Path(obj).resolve() != Path(owner[0]).resolve() or sym != verified:
        raise ValueError('Zero-section member caller must be undefined or the verified strong definition')


def verify_disjoint(records):
    """Reject overlaps and inconsistent same-name claims across a module."""
    from initialized_owner import PROFILE as INITIALIZED, pointer_claims
    claims = [(name, rec) for name, rec in records if rec.get('owner_storage') == PROFILE]
    storage = {(name, rec['rva'], rec['size'], rec['kind']) for name, rec in records
               if rec.get('kind') in ('bss', 'data', 'import')}
    for name, record in records:
        if record.get('owner_storage') == 'complete-owner-member-v1':
            owner = record['member']
            storage.add((record['owner']['symbol'], owner['owner_rva'], owner['owner_size'], 'bss'))
        if record.get('data_profile') == INITIALIZED and 'pointer_payload' in record:
            storage.update((child, bound['rva'], bound['size'], 'data')
                           for child, bound in pointer_claims(record, name).items())
    for name, record in claims:
        start, extent = record['rva'], record['size']
        for other, at, size, _ in storage - {(name, start, extent, 'bss')}:
            if name == other or at < start + extent and start < at + size:
                raise ValueError('Zero-section member overlaps another storage claim: ' + name)
