"""Build-only ENG1/ENG3 data image and checked i386 COFF data binding.

No executable oracle bytes are emitted. This is a behavioural build facility,
never a historical matching transformation. All generated files belong in the
build directory; the oracle is read-only and identified by its complete hash.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

from coff import COFF
from pe import PE

ORACLE_SHA256 = '01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757'
ORACLE_HASHES = {'eng1': ORACLE_SHA256,
    'eng3': 'aefa1147deae55c4cb2290282f5142df00baa49a9cd59f671f7a3ce5b8b7fca7'}
# Generic measured-prefix read guards and the access each one checks:
# base, index (as declared: signed or unsigned), stride, width, call-site name.
IMAGE_GUARDS = {
    'src/eng1/read_guard.c': {
        'eng1_guard_program_read': 'program, (long long)index, stride, width, site',
        'eng1_guard_frame_slot': 'frames, (long long)index, sizeof(void *), sizeof(void *), site'},
    'src/eng1/initial_read_guards.c': {'eng1_guard_initial_read': 'base, (long long)index, stride, width, site'},
    'src/eng1/spatial_read_guard.c': {'eng1_guard_spatial_read': 'base, (long long)index, stride, width, site'},
    'src/eng1/worklist_read_guards.c': {
        'eng1_guard_worklist_table_read': 'base, (long long)index, stride, width, site',
        'eng1_guard_worklist_group_owner':
            'eng1_section_image_begin + 0x6fee8UL, (long long)group_index, 8UL, 8UL, (const char *)0'},
}

# Port-only prelude of a projected guard unit. The measured-prefix check keeps
# deciding; only its failure goes through the shared read policy
# (src/eng1/read_policy.h): strict fails exactly as the guard did, playable
# admits a read whose whole byte range lies in the section image and records
# it as unproven. The original caller RVA comes from the call-site name
# ("0x<hex>" anywhere, or a leading "<hex>/"); unnamed sites record caller 0.
GUARD_PRELUDE = r'''#include "read_policy.h"
static const void *eng1_image_guard_base;
static long eng1_image_guard_index;
static unsigned long eng1_image_guard_stride, eng1_image_guard_width;
static unsigned long eng1_image_guard_caller;

static unsigned long eng1_image_guard_site_rva(const char *site)
{
    const char *p = site;
    unsigned long value = 0;
    int digits = 0, prefixed = 0;
    if (!site)
        return 0;
    for (; *p; ++p)
        if (p[0] == '0' && (p[1] == 'x' || p[1] == 'X')) {
            p += 2;
            prefixed = 1;
            break;
        }
    if (!prefixed)
        p = site;
    for (; digits < 8; ++p, ++digits) {
        if (*p >= '0' && *p <= '9') value = value * 16 + (unsigned long)(*p - '0');
        else if (*p >= 'a' && *p <= 'f') value = value * 16 + (unsigned long)(*p - 'a' + 10);
        else if (*p >= 'A' && *p <= 'F') value = value * 16 + (unsigned long)(*p - 'A' + 10);
        else break;
    }
    return digits && (prefixed || *p == '/') ? value : 0;
}

static void eng1_image_guard_access(const void *base, long long index, unsigned long stride,
                                    unsigned long width, const char *site)
{
    /* An index outside the signed 32-bit domain is address overflow: a null
     * base makes eng1_unproven_read fail in every mode. */
    eng1_image_guard_base = index < -2147483647LL - 1 || index > 2147483647LL ? 0 : base;
    eng1_image_guard_index = (long)index;
    eng1_image_guard_stride = stride;
    eng1_image_guard_width = width;
    eng1_image_guard_caller = eng1_image_guard_site_rva(site);
}

static void eng1_image_guard_failure(unsigned long object_rva, const char *reason)
{
    eng1_unproven_read(object_rva, eng1_image_guard_caller, object_rva, eng1_image_guard_base,
                       eng1_image_guard_index, eng1_image_guard_stride, eng1_image_guard_width, reason);
}
'''


def project_guards(text, source, header):
    """Route generic measured-prefix read failures through the read policy."""
    from refinery_forms import function_text, replace_function
    functions = IMAGE_GUARDS.get(source, {})
    if not functions:
        return text
    for name, arguments in functions.items():
        body = function_text(text, name)
        at = body.index('{')+1
        body = body[:at] + f'\n    eng1_image_guard_access({arguments});\n' + body[at:]
        text = replace_function(text, name, body)
    # Every failure in these units is reached only from a guard above, after
    # its access was registered; declarations live in incomplete.h.
    if text.count('eng1_incomplete_behavior(') == 0:
        raise ValueError(f'{source}: no measured-prefix failure to project')
    text = text.replace('eng1_incomplete_behavior(', 'eng1_image_guard_failure(')
    return '#include "'+header.as_posix()+'"\n' + GUARD_PRELUDE + text


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, value):
    path.write_bytes((json.dumps(value, indent=2, sort_keys=True) + '\n').encode())


def build_output(root, output, original_root=None):
    root, output = root.resolve(), output.resolve()
    oracle_root = (original_root or root).resolve()
    if any(output.is_relative_to((base/'assets').resolve()) for base in (root, oracle_root)):
        raise ValueError('Generated image outputs must never enter assets/')
    if output.is_relative_to(root):
        parts = output.relative_to(root).parts
        if not parts or parts[0] not in ('work', 'build'):
            raise ValueError('Generated image outputs require a build tree (work/ or build/)')


def number(value):
    return int(value, 0) if isinstance(value, str) else int(value)


def decorated(name):
    return name if name.startswith(('_', '?', '@')) else '_' + name


def records(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from records(item)
    elif isinstance(value, list):
        for item in value:
            yield from records(item)


class Image:
    def __init__(self, path, embedded=(), module='eng1'):
        self.module = module
        self.pe = PE(path)
        if sha(self.pe.data) != ORACLE_HASHES[module]:
            raise ValueError(f'{module.upper()} oracle SHA-256 mismatch')
        self.sections = [s for s in self.pe.sections if s['name'] in ('.rdata', '.data')]
        if {s['name'] for s in self.sections} != {'.rdata', '.data'}:
            raise ValueError(f'Missing {module.upper()} data sections')
        for span in embedded:
            start, size = number(span['rva']), span['size']
            raw = self.pe.read_rva(start, size)
            if sha(raw) != span['sha256']:
                raise ValueError('Attested embedded data span changed')
            self.sections.append(dict(name=f'.text-data-{start:05x}', virtual_address=start,
                virtual_size=size, raw_size=size, raw_offset=self.pe.rva_to_offset(start),
                characteristics=0x40000040, evidence=span['evidence']))
        self.end = max(s['virtual_address'] + max(s['virtual_size'], s['raw_size']) for s in self.sections)
        # RVA coordinates keep every inter-section distance, including the gap.
        # The leading hole contains zeros, never oracle headers or instructions.
        self.data = bytearray(self.end)
        for s in self.sections:
            start = s['virtual_address']
            size = s['raw_size']
            self.data[start:start+size] = self.pe.read_rva(start, size)
        self.relocations = {}
        for block in getattr(self.pe.pe, 'DIRECTORY_ENTRY_BASERELOC', []):
            for entry in block.entries:
                if not entry.type or not self.contains(entry.rva, 4):
                    continue
                if entry.type != 3 or entry.rva in self.relocations:
                    raise ValueError('Unsupported/duplicate data base relocation')
                self.relocations[entry.rva] = struct.unpack_from('<I', self.data, entry.rva)[0] - self.pe.image_base

    def contains(self, rva, size=1):
        return size > 0 and any(s['virtual_address'] <= rva and
            rva + size <= s['virtual_address'] + max(s['virtual_size'], s['raw_size']) for s in self.sections)

    def code(self, rva):
        return not self.contains(rva) and any(s['characteristics'] & 0x20000000 and s['virtual_address'] <= rva <
                   s['virtual_address'] + s['virtual_size'] for s in self.pe.sections)


def load_image(root, original_root=None, module='eng1'):
    config = root/f'config/{module}/section_image.json'
    spans = json.loads(config.read_bytes()).get('embedded_data_spans', []) if config.exists() else []
    path = (original_root or root)/f'assets/pc/HERCULES/{module.upper()}.DLL'
    return Image(path, spans) if module == 'eng1' else Image(path, spans, module)


def input_hashes(root, module='eng1'):
    paths = ('recovery.json', 'config/eng1/sources.json', 'config/eng1/section_image.json',
             'config/eng1/data_bridge_guards.json', 'evidence/eng1_data_evidence_manifest.json',
             'evidence/eng1_section_image_references_2026_12_03.json',
             'scripts/eng1_section_image.py', 'port/cmake/eng1_sources.py')
    if module != 'eng1':
        paths = ('recovery.json', f'config/{module}/sources.json', f'config/{module}/section_image.json',
                 f'config/{module}/data_bridge_guards.json', f'config/{module}/section_image_projection.json',
                 'scripts/eng1_section_image.py',
                 f'port/cmake/{module}_sources.py')
    return {p: sha((root/p).read_bytes()) for p in paths if (root/p).is_file()}


def identities(root, image):
    """Consume explicit addresses, never infer an address from a symbol suffix."""
    module = getattr(image, 'module', 'eng1')
    config = json.loads((root / f'config/{module}/sources.json').read_bytes())
    state = json.loads((root / 'recovery.json').read_bytes())
    symbols, sizes, evidence, code = {}, {}, {}, defaultdict(list)
    indexed_entries = {number(row['rva']) for row in state['functions'] + config.get('functions', [])
                       if not row.get('target') or Path(row['target']).name.upper() == module.upper()+'.DLL'}

    def add(name, rva, origin, size=None):
        name, rva = decorated(name), number(rva)
        if not image.contains(rva):
            return
        if name in symbols and symbols[name] != rva:
            raise ValueError(f'Conflicting data identity {name}: {hex(symbols[name])}, {hex(rva)} ({origin})')
        symbols[name] = rva
        evidence.setdefault(name, []).append(origin)
        if isinstance(size, int) and size > 0:
            sizes[name] = max(sizes.get(name, 0), size)

    manifest = root / f'evidence/{module}_data_evidence_manifest.json'
    for provider in (json.loads(manifest.read_bytes())['providers'] if manifest.exists() else []):
        for field in provider['fields']:
            add(field['symbol'], field['rva'], manifest.relative_to(root).as_posix(), field['size'])
    # Explicit reviewed supplements only. Arbitrary evidence rows may describe
    # a shifted member view or a consumer rather than a symbol's address.
    supplement = root / f'config/{module}/section_image.json'
    if supplement.is_file():
        supplements = json.loads(supplement.read_bytes())
        for field in supplements.get('data_symbols', []):
            add(field['symbol'], field['rva'], field['evidence'], field.get('size'))
        for field in supplements.get('code_symbols', []):
            rva, cell = number(field['rva']), number(field['original_pointer_cell'])
            if rva not in indexed_entries or not image.code(rva) or image.relocations.get(cell) != rva:
                raise ValueError('Supplemental code identity needs its original HIGHLOW pointer cell')
            code[rva].append(decorated(field['symbol']))
    for row in state['functions'] + config.get('functions', []):
        if row.get('target') and Path(row['target']).name.upper() != module.upper()+'.DLL':
            continue
        # A shared identity does not select another unit into ENG1. It can name
        # a code target only when the current ENG1 graph actually compiled that
        # definition (bind() checks this independently).
        rva = number(row['rva'])
        if image.code(rva) and row['symbol'] not in code[rva]:
            code[rva].append(row['symbol'])
    aliases = config.get('symbol_aliases', {})
    for old, binding in aliases.items():
        address = binding.get('original_rva', binding.get('native_rva'))
        if address is not None:
            rva = number(address)
            add(old, rva, f'config/{module}/sources.json symbol_aliases')
            add(binding['provider'], rva, f'config/{module}/sources.json symbol_aliases')
            if image.code(rva):
                provider = decorated(binding['provider'])
                if provider not in code[rva]:
                    code[rva].append(provider)
    # Aliases without their own RVA inherit an independently recorded identity.
    for _ in range(len(aliases) + 1):
        changed = False
        for old, binding in aliases.items():
            old, new = decorated(old), decorated(binding['provider'])
            if old in symbols and new in symbols and symbols[old] != symbols[new]:
                raise ValueError(f'Alias has conflicting original addresses: {old} -> {new}')
            if old in symbols and new not in symbols:
                add(new, symbols[old], 'config alias of ' + old, sizes.get(old))
                changed = True
            if new in symbols and old not in symbols:
                add(old, symbols[new], 'config alias of ' + new, sizes.get(new))
                changed = True
        if not changed:
            break
    return symbols, sizes, evidence, dict(code)


def coff_object(data, definitions, relocations):
    """One writable data section, no executable section or generated code."""
    names = sorted(set(definitions) | {name for _, name in relocations})
    strings = bytearray(b'\0\0\0\0')
    table = bytearray()
    for name in names:
        encoded = name.encode('ascii')
        if len(encoded) <= 8:
            field = encoded.ljust(8, b'\0')
        else:
            field = struct.pack('<II', 0, len(strings))
            strings += encoded + b'\0'
        table += struct.pack('<8sIhHBB', field, definitions.get(name, 0), 1 if name in definitions else 0, 0, 2, 0)
    struct.pack_into('<I', strings, 0, len(strings))
    indices = {name: i for i, name in enumerate(names)}
    rels = b''.join(struct.pack('<IIH', off, indices[name], 6) for off, name in relocations)
    if len(relocations) >= 65535:
        raise ValueError('COFF relocation overflow')
    header = struct.pack('<HHIIIHH', 0x14c, 1, 0, 60+len(data)+len(rels), len(names), 0, 0)
    section = struct.pack('<8sIIIIIIHHI', b'.hdata\0\0', 0, 0, len(data), 60, 60+len(data), 0,
                          len(relocations), 0, 0xc0500040)
    return header + section + data + rels + table + strings


def prepare(root, output, original_root=None, module='eng1'):
    build_output(root, output, original_root)
    output.mkdir(parents=True, exist_ok=True)
    image = load_image(root, original_root) if module == 'eng1' else load_image(root, original_root, module)
    symbols, sizes, evidence, code = identities(root, image)
    targets = sorted({rva for rva in image.relocations.values() if image.code(rva)})
    # Compile traps as ordinary C. Never emit oracle instruction bytes.
    traps = ['#include "incomplete.h"']
    for rva in targets:
        traps.append(f'void __cdecl eng1_section_missing_{rva:08x}(void) {{\n'
                     f'    eng1_incomplete_behavior(0x{rva:x}UL, "section image: no source code provider");\n}}')
    header = ('#ifndef ENG1_SECTION_IMAGE_H\n#define ENG1_SECTION_IMAGE_H\n'
              'extern unsigned char eng1_section_image_begin[];\n'
              'int eng1_section_readable(const void *, long long, unsigned long, unsigned long);\n#endif\n')
    (output / 'section_image.h').write_bytes(header.replace('eng1', module).replace('ENG1', module.upper()).encode())
    traps.extend(['#include <stdint.h>', '#include "section_image.h"',
        'int eng1_section_readable(const void *base, long long index, unsigned long stride, unsigned long width) {',
        '    uintptr_t p = (uintptr_t)base, begin = (uintptr_t)eng1_section_image_begin;',
        '    long long rva;',
        f'    if (!stride || !width || p < begin || p-begin >= {image.end}UL || index < -{image.end}LL || index > {image.end}LL) return 0;',
        '    rva = (long long)(p-begin) + index*(long long)stride;'])
    for s in image.sections:
        traps.append(f'    if (rva >= {s["virtual_address"]}LL && rva+(long long)width <= {s["virtual_address"]+max(s["virtual_size"], s["raw_size"])}LL) return 1;')
    traps.extend(['    return 0;', '}'])
    (output / 'section_traps.c').write_bytes(('\n'.join(traps) + '\n').replace('eng1', module).encode())
    for s in image.sections:
        start, size = s['virtual_address'], s['raw_size']
        (output / (s['name'][1:] + '.bin')).write_bytes(image.data[start:start+size])
    metadata = dict(oracle_sha256=ORACLE_HASHES[module], sections=image.sections,
        inputs_sha256=input_hashes(root, module),
        original_section_protections_reproduced=False,
        classification='VERIFIED DATA BRIDGE',
        original_bytes_available_via_image=True, semantic_data_ownership_recovered=False,
        zero_fill_bytes=sum(max(0, s['virtual_size']-s['raw_size']) for s in image.sections),
        image_size=len(image.data), data_symbols=symbols, measured_sizes=sizes,
        identity_evidence=evidence, code_providers=code,
        relocation_count=len(image.relocations), code_targets=len(targets))
    dump(output / 'section_image.json', metadata)
    dump(output / 'bss.json', dict(zero_fill_bytes=metadata['zero_fill_bytes'],
        intervals=[dict(rva=hex(s['virtual_address']+s['raw_size']),
                        size=s['virtual_size']-s['raw_size'])
                   for s in image.sections if s['virtual_size'] > s['raw_size']]))
    return metadata


def logical_size(coff, section):
    """COFF auxiliary length excludes GNU raw-file alignment padding."""
    sec = coff.sections[section-1]
    lengths = [struct.unpack_from('<I', s['aux'][0])[0] for s in coff.symbols.values()
               if s['section'] == section and s['storage'] == 3 and s['aux'] and s['value'] == 0]
    if len(lengths) != 1 or not 0 <= lengths[0] <= sec['size']:
        return sec['size']
    return lengths[0]


def defined_size(coff, sym, measured):
    if sym['section'] == 0:
        return sym['value']
    sec = coff.sections[sym['section']-1]
    other = [s for s in coff.symbols.values() if s['section'] == sym['section'] and
             s['storage'] in (2, 3) and not s['aux'] and s['name'] != sym['name']]
    if not other and sym['value'] == 0:
        return logical_size(coff, sym['section'])
    # Conservatively include allocation padding through the next named
    # contribution. Never trim a mismatch to a recorded prefix. This is a
    # compiler allocation span, NOT a recovered semantic object extent.
    following = [s['value'] for s in other if s['value'] > sym['value']]
    end = min(following, default=logical_size(coff, sym['section']))
    if end <= sym['value']:
        raise ValueError('Mapped definition has no positive compiler allocation span')
    return end-sym['value']


def pointer_identity(coff, rel, addend, symbols, code, image, expected):
    name = rel['symbol']
    if name in symbols:
        return symbols[name] + addend
    for rva, names in code.items():
        if name in names:
            return rva + addend
    # These pre-existing generated spellings encode RVA operands. Corroborate
    # with the independently read original HIGHLOW target at this exact cell.
    match = re.fullmatch(r'_eng[13]_(?:(?:frame_target|native_code_target|native_dep|target)_)?([0-9a-fA-F]+)', name)
    if match and int(match[1], 16) + addend == expected:
        return expected
    target = next((s for s in coff.symbols.values() if s['name'] == name and s['section'] > 0), None)
    if target:
        sec = coff.sections[target['section']-1]
        offset = target['value'] + addend
        bases = {symbols[s['name']]-s['value'] for s in coff.symbols.values()
                 if s['section'] == target['section'] and s['name'] in symbols}
        if len(bases) == 1:
            return bases.pop()+offset
        # Compiler strings have no independent native address. Verify the full
        # terminated literal at the original pointer before comparing the cell.
        if not sec['flags'] & 0x20000000 and 0 <= offset < len(sec['data']):
            literal = sec['data'][offset:]
            if b'\0' in literal:
                literal = literal[:literal.index(b'\0')+1]
                if image.contains(expected, len(literal)) and image.data[expected:expected+len(literal)] == literal:
                    return expected
    raise ValueError(f'Unresolved initializer relocation {name}+{addend:#x} at native target {expected:#x}')


def read_coff(path):
    """Resolve GNU long section names before classifying live references."""
    coff = COFF(path)
    symptr, count = struct.unpack_from('<II', coff.data, 8)
    strings = coff.data[symptr+18*count:]
    for sec in coff.sections:
        if re.fullmatch(r'/[0-9]+', sec['name']):
            at = int(sec['name'][1:])
            if not 4 <= at < len(strings) or b'\0' not in strings[at:]:
                raise ValueError('Invalid GNU COFF section name')
            sec['name'] = strings[at:strings.index(b'\0', at)].decode('ascii')
    return coff


def audit_object(path, image, symbols, sizes, code):
    coff = read_coff(path)
    checks, errors, ranges = [], [], []
    if any((s['name'].startswith('.CRT$X') or s['name'] in ('.ctors', '.init_array'))
           and s['size'] for s in coff.sections):
        errors.append(dict(error='Source dynamic initialization requires original order/write evidence before using the data bridge'))
    for sym in coff.symbols.values():
        name = sym['name']
        if name not in symbols or sym['storage'] not in (2, 3) or sym['section'] < 0:
            continue
        if sym['section'] == 0 and not sym['value']:
            continue
        rva = symbols[name]
        try:
            size = defined_size(coff, sym, sizes.get(name))
            if not image.contains(rva, size):
                raise ValueError('Definition extends beyond original data section')
            if sym['section']:
                sec = coff.sections[sym['section']-1]
                if sec['flags'] & 0x20000000:
                    raise ValueError('Data identity names executable storage')
                start = sym['value']
                candidate = bytearray(sec['data'][start:start+size] if sec['data'] else bytes(size))
                rels = [r for r in sec['relocations'] if start <= r['offset'] < start+size]
                for rel in rels:
                    cell = rva + rel['offset'] - start
                    if rel['type'] != 6 or cell not in image.relocations or cell+4 > rva+size:
                        raise ValueError(f'Unexpected initializer relocation at {cell:#x}')
                    offset = rel['offset'] - start
                    addend = struct.unpack_from('<I', candidate, offset)[0]
                    target = pointer_identity(coff, rel, addend, symbols, code, image, image.relocations[cell])
                    struct.pack_into('<I', candidate, offset, (image.pe.image_base+target) & 0xffffffff)
                native_rels = {a for a in image.relocations if rva <= a < rva+size}
                if native_rels != {rva+r['offset']-start for r in rels}:
                    raise ValueError('Source/oracle relocation cells differ')
                ranges.append((sym['section'], start, start+size, rva))
            else:
                candidate = bytes(size)
            original = image.data[rva:rva+size]
            if candidate != original:
                first = next(i for i, (a, b) in enumerate(zip(candidate, original)) if a != b)
                raise ValueError(f'Initializer mismatch at RVA {rva+first:#x}: source {candidate[first]:02x}, original {original[first]:02x}')
            checks.append(dict(symbol=name, rva=hex(rva), size=size, exact=True,
                               extent_scope='compiler allocation span; semantic extent unproved'))
        except ValueError as exc:
            errors.append(dict(symbol=name, rva=hex(rva), error=str(exc)))
    return coff, checks, errors, ranges


def prune_orphan_externals(raw, candidates, receipt):
    """Remove declarations used only by retired initializers, not providers.

    MS LINK diagnoses even an unused undefined COFF symbol. Retaining those
    declarations would manufacture unresolved code dependencies after their
    source tables have been replaced. No address or implementation is supplied.
    """
    _, sections, _, symptr, count, _, _ = struct.unpack_from('<HHIIIHH', raw)
    referenced = set()
    for i in range(sections):
        rel_at = struct.unpack_from('<I', raw, 20+40*i+24)[0]
        nrel = struct.unpack_from('<H', raw, 20+40*i+32)[0]
        referenced.update(struct.unpack_from('<I', raw, rel_at+10*j+4)[0] for j in range(nrel))
    drops = {i for i in candidates if i not in referenced and raw[symptr+18*i+17] == 0}
    if not drops:
        return bytes(raw)
    mapping, entries, index, new_index = {}, [], 0, 0
    while index < count:
        at = symptr+18*index
        aux = raw[at+17]
        if index not in drops:
            mapping[index] = new_index
            entries.append(bytearray(raw[at:at+18*(aux+1)]))
            new_index += aux+1
        index += aux+1
    for entry in entries:
        _, _, section, typ, storage, aux = struct.unpack_from('<8sIhHBB', entry)
        if not aux or storage in (3, 103):
            continue  # section auxiliary records and file-name records
        if storage == 105:
            old = struct.unpack_from('<I', entry, 18)[0]
            if old not in mapping:
                raise ValueError('Retired symbol is still a weak-external fallback')
            struct.pack_into('<I', entry, 18, mapping[old])
        elif typ & 0x20 and section > 0:
            if struct.unpack_from('<I', entry, 18)[0] or struct.unpack_from('<I', entry, 30)[0]:
                raise ValueError('Unsupported indexed function auxiliary record during symbol pruning')
        else:
            raise ValueError('Unsupported auxiliary record during symbol pruning')
    for i in range(sections):
        rel_at = struct.unpack_from('<I', raw, 20+40*i+24)[0]
        nrel = struct.unpack_from('<H', raw, 20+40*i+32)[0]
        for j in range(nrel):
            at = rel_at+10*j+4
            struct.pack_into('<I', raw, at, mapping[struct.unpack_from('<I', raw, at)[0]])
    strings = raw[symptr+18*count:]
    struct.pack_into('<I', raw, 12, new_index)
    receipt.extend(sorted(candidates[i] for i in drops))
    return bytes(raw[:symptr]+b''.join(entries)+strings)


def externalize(path, coff, ranges, symbols, extra_definitions, unit_id, pruned=None):
    """Change symbolic COFF bindings only; executable section bytes stay exact.

    Validated old storage is erased and has no remaining addressable symbol or
    relocation. It is anonymous padding, never a second live game object.
    """
    raw = bytearray(path.read_bytes())
    _, count, _, symptr, nsyms, _, _ = struct.unpack_from('<HHIIIHH', raw)
    string_at = symptr + nsyms * 18
    strings = bytearray(raw[string_at:])
    if len(strings) != struct.unpack_from('<I', strings)[0]:
        raise ValueError('Unexpected trailing COFF data')
    appended = bytearray()
    retired_references = set()

    def field(name):
        encoded = name.encode('ascii')
        if len(encoded) <= 8:
            return encoded.ljust(8, b'\0')
        result = struct.pack('<II', 0, len(strings))
        strings.extend(encoded+b'\0')
        return result

    def new_external(rva):
        name = f'_eng1_section_ref_{unit_id}_{len(appended)//18}'
        extra_definitions[name] = rva
        index = nsyms + len(appended)//18
        appended.extend(struct.pack('<8sIhHBB', field(name), 0, 0, 0, 2, 0))
        return index

    for index, sym in coff.symbols.items():
        if sym['name'] in symbols and sym['section'] >= 0 and (sym['section'] or sym['value']):
            if sym['aux']:
                raise ValueError('Mapped data definition has unsupported auxiliary records')
            struct.pack_into('<IhHBB', raw, symptr+18*index+8, 0, 0, 0, 2, 0)
        elif sym['section'] > 0 and not sym['aux']:
            matches = [(lo, rva) for s, lo, hi, rva in ranges
                       if s == sym['section'] and lo <= sym['value'] < hi]
            if matches:
                lo, rva = matches[0]
                name = f'_eng1_section_local_{unit_id}_{index}'
                extra_definitions[name] = rva+sym['value']-lo
                struct.pack_into('<8sIhHBB', raw, symptr+18*index,
                                 field(name), 0, 0, 0, 2, 0)
    for i, sec in enumerate(coff.sections):
        h = 20 + i*40
        data_at, rel_at = struct.unpack_from('<II', raw, h+20)
        for j, rel in enumerate(sec['relocations']):
            target_index = struct.unpack_from('<I', raw, rel_at+10*j+4)[0]
            target = coff.symbols[target_index]
            if target['name'] in symbols or target['section'] <= 0:
                continue
            # Section-relative/static references retain their original operand
            # addend. Bind a new external base so the linker computes the same
            # interior address without changing any instruction bytes.
            if rel['type'] not in (6, 20):
                continue
            addend = struct.unpack_from('<I', sec['data'], rel['offset'])[0]
            at = target['value'] + addend
            matches = [(lo, hi, rva) for s, lo, hi, rva in ranges if s == target['section'] and lo <= at < hi]
            if matches:
                lo, hi, rva = matches[0]
                base = rva + at - lo - addend
                if not 0 <= base <= 0xffffffff:
                    raise ValueError('Section-relative alias outside RVA coordinates')
                struct.pack_into('<I', raw, rel_at+10*j+4, new_external(base))
        # All validated source data contributions are inaccessible after binding.
        for section, lo, hi, _ in ranges:
            if section == i+1:
                if data_at:
                    raw[data_at+lo:data_at+hi] = bytes(hi-lo)
        # Relocations in removed storage must also disappear (not overwrite zeros).
        kept = [bytes(raw[rel_at+10*j:rel_at+10*(j+1)]) for j, rel in enumerate(sec['relocations'])
                if not any(s == i+1 and lo <= rel['offset'] < hi for s, lo, hi, _ in ranges)]
        for j, rel in enumerate(sec['relocations']):
            if any(s == i+1 and lo <= rel['offset'] < hi for s, lo, hi, _ in ranges):
                retired_references.add(struct.unpack_from('<I', coff.data,
                    struct.unpack_from('<I', coff.data, h+24)[0]+10*j+4)[0])
        if len(kept) != len(sec['relocations']):
            raw[rel_at:rel_at+10*len(kept)] = b''.join(kept)
            struct.pack_into('<H', raw, h+32, len(kept))
        covered = sorted((lo, hi) for s, lo, hi, _ in ranges if s == i+1)
        end = 0
        for lo, hi in covered:
            if lo > end:
                break
            end = max(end, hi)
        if covered and end >= logical_size(coff, i+1):
            # Remove the old storage, including its COMDAT leader. Leaving a
            # COMDAT section whose public key became undefined is invalid COFF.
            struct.pack_into('<II', raw, h+16, 0, 0)
            struct.pack_into('<I', raw, h+36, sec['flags'] & ~0x1000)
            for index, sym in coff.symbols.items():
                if sym['section'] == i+1 and sym['storage'] == 3 and sym['aux']:
                    raw[symptr+18*(index+1):symptr+18*(index+2)] = bytes(18)
        if sec['flags'] & 0x20000000 and data_at:
            if raw[data_at:data_at+len(sec['data'])] != sec['data']:
                raise ValueError('Executable section changed during data binding')
    struct.pack_into('<I', raw, 12, nsyms+len(appended)//18)
    struct.pack_into('<I', strings, 0, len(strings))
    result = raw[:string_at] + appended + strings
    directives = b''.join(s['data'] for s in coff.sections if s['name'] == '.drectve')
    candidates = {index: s['name'] for index, s in coff.symbols.items()
                  if index in retired_references and s['storage'] == 2 and s['section'] == 0 and not s['value']
                  and s['name'].encode() not in directives}
    return prune_orphan_externals(result, candidates, pruned if pruned is not None else [])


def bind(root, output, objects, archive=None, librarian=None, original_root=None, module='eng1'):
    build_output(root, output, original_root)
    # CMake has just created an unchecked raw archive. Never leave it usable
    # when any later validation, relocation, or librarian step fails.
    if archive:
        build_output(root, archive.parent, original_root)
        if archive.suffix.lower() not in ('.a', '.lib'):
            raise ValueError('Expected a build-tree archive destination')
        archive.unlink(missing_ok=True)
    image = load_image(root, original_root) if module == 'eng1' else load_image(root, original_root, module)
    symbols, sizes, evidence, code = identities(root, image)
    output.mkdir(parents=True, exist_ok=True)
    report = dict(oracle_sha256=ORACLE_HASHES[module], objects=[], errors=[], code_provider_bindings={},
                  inputs_sha256=input_hashes(root, module),
                  code_traps=[], data_symbols=len(symbols), instruction_bytes_unchanged=True,
                  classification='VERIFIED DATA BRIDGE', original_bytes_available_via_image=False,
                  semantic_data_ownership_recovered=False, overlapping_data_views=[],
                  initializer_pointer_identities=[])
    report['retired_initializer_only_declarations'] = {}
    # A mapped source table field and the original HIGHLOW cell establish the
    # candidate address of its named data pointee. Check that pointee's full
    # compiled allocation below before accepting any binding. This is data-byte
    # bridge evidence, never function-reference or semantic-ownership acceptance.
    parsed = [(path, read_coff(path)) for path in objects]
    supplement = root / f'config/{module}/section_image.json'
    code_symbols = json.loads(supplement.read_bytes()).get('code_symbols', []) if supplement.is_file() else []
    for field in code_symbols:
        cell, name = number(field['original_pointer_cell']), decorated(field['symbol'])
        witnesses = set()
        for path, coff in parsed:
            for sym in coff.symbols.values():
                if sym['name'] not in symbols or sym['section'] <= 0 or sym['storage'] not in (2, 3):
                    continue
                sec = coff.sections[sym['section']-1]
                offset = cell - symbols[sym['name']] + sym['value']
                size = defined_size(coff, sym, sizes.get(sym['name']))
                if not sym['value'] <= offset <= sym['value'] + size - 4:
                    continue
                if any(rel['offset'] == offset and rel['type'] == 6 and rel['symbol'] == name
                       for rel in sec['relocations']) and struct.unpack_from('<I', sec['data'], offset)[0] == 0:
                    witnesses.add((str(path), sym['section'], offset))
        if len(witnesses) != 1:
            raise ValueError(f'Supplemental code identity needs one compiled initializer witness: {name}')
    for _ in range(len(objects)+1):
        added = False
        for path, coff in parsed:
            for sym in coff.symbols.values():
                if sym['name'] not in symbols or sym['section'] <= 0 or sym['storage'] not in (2, 3):
                    continue
                sec = coff.sections[sym['section']-1]
                size = defined_size(coff, sym, sizes.get(sym['name']))
                for rel in sec['relocations']:
                    if rel['type'] != 6 or not sym['value'] <= rel['offset'] < sym['value']+size:
                        continue
                    cell = symbols[sym['name']]+rel['offset']-sym['value']
                    expected = image.relocations.get(cell)
                    name = rel['symbol']
                    if expected is None or not image.contains(expected):
                        continue
                    addend = struct.unpack_from('<I', sec['data'], rel['offset'])[0]
                    address = expected-addend
                    if not name.startswith('_'):
                        # GNU often relocates against the pointee's private
                        # data-section symbol rather than its public name.
                        target = next((s for s in coff.symbols.values() if s['name'] == name and s['section'] > 0), None)
                        if target is None:
                            continue
                        named = [s for s in coff.symbols.values() if s['section'] == target['section'] and
                                 s['storage'] in (2, 3) and not s['aux'] and s['name'].startswith('_')]
                        if len(named) != 1 or coff.sections[target['section']-1]['flags'] & 0x20000000:
                            continue
                        address += named[0]['value']-target['value']
                        name = named[0]['name']
                    if name not in symbols and image.contains(address):
                        symbols[name] = address
                        report['initializer_pointer_identities'].append(dict(symbol=name,
                            rva=hex(address), original_cell_rva=hex(cell), source_object=str(path)))
                        added = True
        if not added:
            break
    all_references = set()
    for path, coff in parsed:
        for sec in coff.sections:
            if sec['name'].startswith(('.debug', '.chks', '.drectve')):
                continue
            for rel in sec['relocations']:
                all_references.add(rel['symbol'])
                target = next((s for s in coff.symbols.values() if s['name'] == rel['symbol'] and s['section'] > 0), None)
                if target and target['storage'] == 3 and target['aux']:
                    all_references.update(s['name'] for s in coff.symbols.values()
                        if s['section'] == target['section'] and s['storage'] == 2)
    report['source_only_public_data'] = {}
    for path, coff in parsed:
        for sym in coff.symbols.values():
            if sym['storage'] != 2 or sym['name'] in symbols or sym['section'] < 0:
                continue
            is_data = (sym['section'] == 0 and sym['value'] or sym['section'] > 0 and
                       not coff.sections[sym['section']-1]['flags'] & 0x20000000)
            if not is_data:
                continue
            name = sym['name']
            compiler_literal = name.startswith(('??_C@', '__xmm@', '__real@', '?_OptionsStorage@'))
            referenced = name in all_references
            report['source_only_public_data'][name] = dict(referenced=referenced,
                classification='compiler literal/runtime helper' if compiler_literal else
                    'unresolved original data identity' if referenced else 'unreferenced source-only contribution')
            if referenced and not compiler_literal:
                report['errors'].append(dict(object=str(path), symbol=name,
                    error='Referenced source data has no original RVA/image identity'))
    audits = []
    definitions = set()
    for path in objects:
        coff, checks, errors, ranges = audit_object(path, image, symbols, sizes, code)
        definitions.update(s['name'] for s in coff.symbols.values() if s['storage'] == 2 and
                           s['section'] > 0 and s['type'] & 0x20 and
                           coff.sections[s['section']-1]['flags'] & 0x20000000)
        report['objects'].append(dict(path=str(path), sha256=sha(path.read_bytes()), checks=checks, errors=errors))
        report['errors'].extend(dict(object=str(path), **e) for e in errors)
        audits.append((path, coff, ranges))
    spans = sorted((number(c['rva']), number(c['rva'])+c['size'], c['symbol'])
                   for obj in report['objects'] for c in obj['checks'])
    for i, (start, end, name) in enumerate(spans):
        for other_start, other_end, other in spans[i+1:]:
            if other_start >= end:
                break
            report['overlapping_data_views'].append(dict(left=name, right=other,
                left_rva=hex(start), right_rva=hex(other_start),
                left_size=end-start, right_size=other_end-other_start,
                same_extent=(start, end) == (other_start, other_end),
                declared_size_conflict=start == other_start and end-start != other_end-other_start,
                byte_and_relocation_agreement=True, semantic_type_agreement='not established by COFF'))
    if report['errors']:
        dump(output / 'section_binding.json', report)
        if archive:
            archive.unlink(missing_ok=True)
        raise ValueError(f'{len(report["errors"])} section data findings; see {output / "section_binding.json"}')
    bound, extra = [], {}
    for i, (path, coff, ranges) in enumerate(audits):
        destination = output / f'bound_{i:04d}.obj'
        pruned = []
        destination.write_bytes(externalize(path, coff, ranges, symbols, extra, i, pruned))
        if pruned:
            report['retired_initializer_only_declarations'][str(path)] = pruned
        bound.append(destination)
    data = bytearray(image.data)
    rels = []
    for cell, target in sorted(image.relocations.items()):
        if image.contains(target):
            name, addend = f'_{module}_section_image_begin', target
        elif image.code(target):
            providers = [p for p in code.get(target, []) if p in definitions]
            if providers:
                name = providers[0]
                report['code_provider_bindings'][hex(target)] = name
            else:
                name = f'_{module}_section_missing_{target:08x}'
                report['code_traps'].append(hex(target))
                if name not in definitions:
                    raise ValueError('Missing compiled RVA trap: ' + name)
            addend = 0
        else:
            raise ValueError(f'Unclassified image relocation target {target:#x}')
        struct.pack_into('<I', data, cell, addend)
        rels.append((cell, name))
    image_object = output / 'section_image.obj'
    image_object.write_bytes(coff_object(data, {**symbols, **extra, f'_{module}_section_image_begin': 0}, rels))
    bound.append(image_object)
    if archive:
        temporary = output / ('checked.lib' if librarian.name.lower() == 'lib.exe' else 'checked.a')
        if librarian.name.lower() == 'lib.exe':
            args = ['/nologo', '/OUT:'+str(temporary), *map(str, bound)]
        else:
            args = ['qc', str(temporary), *map(str, bound)]
            temporary.unlink(missing_ok=True)
        rsp = output / 'archive.rsp'
        rsp.write_text('\n'.join('"'+a.replace('\\', '/')+'"' for a in args)+'\n')
        result = subprocess.run([str(librarian), '@'+str(rsp)], capture_output=True, text=True)
        (output / 'archive.log').write_text(result.stdout+result.stderr)
        if result.returncode:
            archive.unlink(missing_ok=True)
            raise ValueError('Checked archive creation failed')
        temporary.replace(archive)
    report['bound'] = True
    report['data_symbols'] = len(symbols)
    report['code_traps'] = sorted(set(report['code_traps']), key=lambda s: int(s, 0))
    report['original_bytes_available_via_image'] = True
    report['image_object_sha256'] = sha(image_object.read_bytes())
    dump(output / 'section_binding.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--module', choices=sorted(ORACLE_HASHES), default='eng1')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--original-root', type=Path, help='Read-only oracle checkout; configurations still come from --root')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--objects', type=Path, nargs='+')
    parser.add_argument('--object-list', type=Path, help='UTF-8 build-generated object response list')
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--librarian', type=Path)
    args = parser.parse_args()
    objects = args.objects or ([Path(line) for line in args.object_list.read_text().splitlines() if line] if args.object_list else None)
    if objects:
        bind(args.root.resolve(), args.output.resolve(), objects, args.archive, args.librarian, args.original_root, args.module)
    else:
        prepare(args.root.resolve(), args.output.resolve(), args.original_root, args.module)


if __name__ == '__main__':
    main()
