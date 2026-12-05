"""Opt-in complete-owner members, never independent COMMONs or linker aliases.

The trusted driver emits a fresh C layout probe alongside the actual data owner.
The probe uses sizeof/offsetof, not caller addresses, to produce COFF labels.
Legacy callers use the pinned header's portable member macros in a second fresh
compile. Every contribution must retain its instructions and physical references.
Existing standalone storage profiles do not pass through this module.
"""
from pathlib import Path
import re
import struct
import tempfile

from coff import COFF
from env import ROOT

PROFILE = 'complete-owner-member-v1'
LAYOUT = '_herc_complete_owner_member_layout'
IDENT = re.compile(r'[A-Za-z_]\w*', re.ASCII)
PATH = re.compile(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*', re.ASCII)


def profile(record, name):
    if record.get('kind') != 'bss' or record.get('owner_storage') != PROFILE:
        raise ValueError('Expected explicit complete-owner member profile')
    if any(k in record for k in ('source_alias', 'alias_profile')):
        raise ValueError('Member bindings cannot combine scalar alias profiles')
    owner, member = record.get('owner'), record.get('member')
    if not isinstance(owner, dict) or set(owner) != {'source', 'flags', 'symbol'}:
        raise ValueError('Member binding needs an explicit canonical owner profile')
    keys = {'header', 'type', 'path', 'offset', 'owner_size', 'owner_rva', 'identity'}
    if not isinstance(member, dict) or set(member) != keys:
        raise ValueError('Member binding needs exact layout and independent owner identity')
    if (not isinstance(owner['symbol'], str) or not owner['symbol'].startswith('_') or
            not IDENT.fullmatch(owner['symbol'][1:]) or not isinstance(name, str) or
            not name.startswith('_') or not IDENT.fullmatch(name[1:]) or
            not isinstance(member['type'], str) or not IDENT.fullmatch(member['type']) or
            not isinstance(member['path'], str) or not PATH.fullmatch(member['path'])):
        raise ValueError('Member layout uses plain C owner/type/member identifiers only')
    for label, minimum in [('offset', 0), ('owner_size', 1), ('owner_rva', 0)]:
        if type(member[label]) is not int or member[label] < minimum:
            raise ValueError('Invalid member layout integer: ' + label)
    if (type(record.get('size')) is not int or record['size'] <= 0 or
            type(record.get('rva')) is not int or
            member['offset'] + record['size'] > member['owner_size'] or
            record['rva'] != member['owner_rva'] + member['offset'] or
            member['owner_rva'] + member['owner_size'] > 0x100000000):
        raise ValueError('Member must be contained in its exact complete native owner')
    if name == owner['symbol'] and member['offset']:
        raise ValueError('An owner-base reference cannot masquerade as an interior member symbol')
    return owner, member


def member_macros(header, owner_name):
    """Only plain lvalue views rooted in this one allocation; never pointer aliases."""
    owner = owner_name[1:]
    pattern = re.compile(r'^\s*#\s*define\s+([A-Za-z_]\w*)\s+\(' + re.escape(owner) +
                         r'\.([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\)\s*$', re.M | re.ASCII)
    pairs = pattern.findall(header.read_text(encoding='utf-8'))
    if not pairs or len(dict(pairs)) != len(pairs):
        raise ValueError('Member header needs distinct direct whole-owner lvalue macros')
    return dict(pairs)


def owner_profile(record, name, root):
    owner, member = profile(record, name)
    if (not isinstance(owner['source'], str) or not isinstance(owner['flags'], list) or
            any(not isinstance(f, str) for f in owner['flags']) or
            not isinstance(member['header'], str)):
        raise ValueError('Invalid member owner source/header/profile')
    source, header = (root / owner['source']).resolve(), (root / member['header']).resolve()
    for path in (source, header):
        if not path.is_relative_to((root / 'src').resolve()) or not path.is_file():
            raise ValueError('Member source/header must be existing canonical source')
    if source.suffix != '.c' or not (header.suffix == '.h' or header == source) or any(
            f.lower().startswith(('/tp', '-tp')) for f in owner['flags']):
        raise ValueError('Member owner requires a C data-only profile and canonical header')
    macros = member_macros(header, owner['symbol'])
    if name != owner['symbol'] and macros.get(name[1:]) != member['path']:
        raise ValueError('Member name must use the pinned header exact lvalue macro')
    if member['path'] not in macros.values():
        raise ValueError('Member path must be exposed by the pinned owner header')
    return source, tuple(owner['flags'])


def _generated(root, prefix, text, suffix='.c'):
    directory = root / 'build/match'; directory.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                     dir=directory, prefix=prefix, suffix=suffix, delete=False) as out:
        out.write(text)
        return Path(out.name)


def owner_wrapper(record, name, root):
    source, flags = owner_profile(record, name, root)
    owner, member = profile(record, name)
    header = (root / member['header']).resolve()
    return layout_wrapper(source, header, member['type'], owner['symbol'], flags, root)


def layout_wrapper(source, header, typ, owner_symbol, flags, root):
    paths = sorted(set(member_macros(header, owner_symbol).values()))
    variable = owner_symbol[1:]
    text = '#include "' + source.as_posix() + '"\n'
    if header != source:
        text += '#include "' + header.as_posix() + '"\n'
    text += '#ifdef ' + typ + '\n#error owner type cannot be a macro\n#endif\n'
    text += '#undef ' + variable + '\nextern ' + typ + ' ' + variable + ';\n'
    # Do not let a canonical header substitute a numeric offsetof macro.
    text += '#undef offsetof\n#define offsetof(t,m) ((unsigned long)&(((t *)0)->m))\n'
    text += 'const unsigned long ' + LAYOUT[1:] + '[] = { sizeof(' + variable + ')'
    for path in paths:
        text += ', offsetof(' + typ + ',' + path + '), sizeof(((' + typ + ' *)0)->' + path + ')'
    text += ' };\n'
    return _generated(root, 'member-owner-', text), (*flags, '/WX')


def caller_wrapper(source, record, name, root):
    """Activate the source header's #defines after eliminating only legacy externs.

    The canonical source is unchanged. Generated build input declares one real
    owner through the header, never a second member global or /alternatename.
    The fresh whole-object comparison below qualifies this exact adaptation.
    """
    owner, member = profile(record, name)
    header = (root / member['header']).resolve()
    macros = member_macros(header, owner['symbol'])
    text = source.read_text(encoding='utf-8')
    pattern = re.compile(r'(?m)^\s*extern\s+[^;{}]+;')
    def remove(match):
        declaration = match.group()
        found = [n for n in macros if re.search(r'\b' + re.escape(n) + r'\b', declaration)]
        if not found:
            return declaration
        if len(found) != 1 or ',' in declaration or '(' in declaration or '=' in declaration:
            raise ValueError('Unsupported member extern declaration; source needs explicit alias activation')
        return '\n' * declaration.count('\n')
    text = pattern.sub(remove, text)
    text = ('#define HERC_COMPLETE_OWNER_DECLARATIONS_ONLY 1\n#include "' + header.as_posix() +
            '"\n#undef HERC_COMPLETE_OWNER_DECLARATIONS_ONLY\n#line 1 "' + source.as_posix() + '"\n' + text)
    return _generated(root, 'member-caller-', text, source.suffix)


def layout(obj, record, name, root=None):
    """Inspect the actual complete owner and fresh compiler layout labels."""
    owner, member = profile(record, name)
    root = Path(root) if root is not None else ROOT
    result = compiled_layout(obj, owner['symbol'], root / member['header'])
    if result['owner_size'] != member['owner_size']:
        raise ValueError('Complete member owner must occupy its whole exact zero section')
    if result['members'][member['path']] != {'offset': member['offset'], 'size': record['size']}:
        raise ValueError('Fresh compiler member offset/size differs from reviewed binding')
    return result


def compiled_layout(obj, owner_symbol, header):
    """Shared structural check; production discovery grants no native binding."""
    coff = COFF(obj)
    if any(s['size'] and s['flags'] & 0x20000020 for s in coff.sections):
        raise ValueError('Member owner must contain no executable storage')
    def unique(n):
        choices = [s for s in coff.symbols.values() if s['name'] == n]
        if len(choices) != 1:
            raise ValueError('Member owner/layout label missing or ambiguous: ' + n)
        return choices[0]
    sym = unique(owner_symbol)
    if (sym['storage'] != 2 or sym['type'] or sym['value'] or sym.get('aux') or
            not 1 <= sym['section'] <= len(coff.sections)):
        raise ValueError('Complete member owner must be one strong object at section offset zero')
    section = coff.sections[sym['section'] - 1]
    if (section['name'] != '.bss' or section['size'] <= 0 or
            section['data'] or section['relocations'] or
            section['flags'] & 0xc0000080 != 0xc0000080 or
            section['flags'] & ~0xc0f00080 or
            section['flags'] & 0xf00000 == 0xf00000 or
            sum(s['name'] == '.bss' for s in coff.sections) != 1):
        raise ValueError('Complete member owner must occupy its whole exact zero section')
    if any(s is not sym and s['section'] == sym['section'] and s['storage'] != 3
           for s in coff.symbols.values()):
        raise ValueError('Complete owner cannot contain independent member labels/globals')
    if any(s['storage'] == 105 for s in coff.symbols.values()):
        raise ValueError('Member owner cannot contain weak aliases')
    if any(s['name'] == '.drectve' and b'alternatename' in s['data'].lower() for s in coff.sections):
        raise ValueError('Member owner cannot contain linker aliases')
    paths = sorted(set(member_macros(header, owner_symbol).values()))
    label = unique(LAYOUT)
    if label['storage'] != 2 or label['type'] or not 1 <= label['section'] <= len(coff.sections):
        raise ValueError('Fresh member layout must be a strong compiler data label')
    sec = coff.sections[label['section'] - 1]; at = label['value']; width = 4 + len(paths) * 8
    if (sec['name'] != '.rdata' or sec['flags'] & 0x20000020 or
            at + width > len(sec['data']) or any(r['offset'] < at + width and at < r['offset'] + 4
                                               for r in sec['relocations'])):
        raise ValueError('Fresh member layout label must cover complete relocation-free constants')
    values = struct.unpack_from('<' + 'I' * (1 + len(paths) * 2), sec['data'], at)
    members = {path: {'offset': values[1 + i * 2], 'size': values[2 + i * 2]}
               for i, path in enumerate(paths)}
    if values[0] != section['size'] or any(v['size'] <= 0 or v['offset'] + v['size'] > values[0]
                                         for v in members.values()):
        raise ValueError('Fresh compiler member metadata exceeds or contradicts its complete owner')
    return {'profile': PROFILE, 'owner': owner_symbol, 'owner_size': values[0], 'members': members}


def verify_record(pe, caller, adapted, owner_obj, record, name, caller_rva, caller_size, root=None):
    owner, member = profile(record, name)
    receipt = layout(owner_obj, record, name, root)
    from zero_storage import verify_native
    verify_native(pe, member['owner_rva'], receipt['owner_size'], member['identity'], caller_rva, caller_size)
    coff = COFF(caller)
    symbols = [s for s in coff.symbols.values() if s['name'] == name]
    if len(symbols) != 1 or symbols[0]['section'] or symbols[0]['value'] or symbols[0]['storage'] != 2:
        raise ValueError('A member reference must be undefined strong data, never independent COMMON')
    if name != owner['symbol']:
        if adapted is None:
            raise ValueError('Legacy member references require a fresh portable macro compile')
        verify_caller(caller, adapted, record, receipt['members'], root)
    return receipt


def verify_caller(original, adapted, record, layout_values, root=None, *, compiler_provenance=()):
    """Exact whole COFF contributions after only member references and local label names.

    Relocation addends are re-expressed to the one real owner; instruction bytes,
    all other addends, widths, section order and local label locations stay exact.
    An existing owner reference alongside legacy members is rejected rather than
    assuming same-TU alias semantics.
    """
    owner, member = record['owner'], record['member']
    root = Path(root) if root else ROOT
    left, right = COFF(original), COFF(adapted)
    if compiler_provenance and set(compiler_provenance) != {'.debug$S', '.chks64'}:
        raise ValueError('Only explicit modern compiler path/checksum provenance can be separated')
    macros = member_macros(root / member['header'], owner['symbol'])
    # Values come from verify_record's fresh owner object, never the binding.
    mapping = {'_' + n: (owner['symbol'], layout_values[path]['offset']) for n, path in macros.items()}
    if any(s['name'] == owner['symbol'] for s in left.symbols.values()):
        raise ValueError('Same-TU legacy/owner aliasing requires separate qualification')
    if len(left.sections) != len(right.sections):
        raise ValueError('Member macro compilation changed the complete section inventory')
    def symbol_key(obj, symbol):
        name = symbol['name']
        if (name.startswith('$L') or re.search(r'\$S\d+$', name)) and symbol['section'] > 0:
            return ('local', symbol['section'], symbol['value'], symbol['storage'], symbol['type'])
        return name
    def normalized(obj, sec, before):
        raw = bytearray(sec['data']); rels = []
        if sec['name'] in compiler_provenance:
            expected = {'.debug$S': 0x42100040, '.chks64': 0xa00}[sec['name']]
            number = obj.sections.index(sec) + 1
            names = {s['name'] for s in obj.symbols.values() if s['section'] == number}
            if (sec['flags'] != expected or sec['relocations'] or
                    any(r['symbol'] in names for other in obj.sections for r in other['relocations']) or
                    any(s['storage'] != 3 or s['name'] != sec['name'] for s in obj.symbols.values()
                        if s['section'] == number) or
                    sec['name'] == '.debug$S' and not raw.startswith(b'\x04\0\0\0') or
                    sec['name'] == '.chks64' and len(raw) != 8 * len(obj.sections)):
                raise ValueError('Modern provenance section is executable, referenced or malformed')
            return sec['name'], sec['size'], sec['flags'], b'<compiler provenance>', []
        for rel in sec['relocations']:
            choices = [s for s in obj.symbols.values() if s['name'] == rel['symbol']]
            if len(choices) != 1:
                raise ValueError('Member macro relocation symbol missing or ambiguous')
            symbol = choices[0]
            name, delta = mapping.get(rel['symbol'], (symbol_key(obj, symbol), 0)) if before else (symbol_key(obj, symbol), 0)
            if delta:
                if rel['type'] != 6:
                    raise ValueError('Member address must use an ordinary DIR32 relocation')
                struct.pack_into('<I', raw, rel['offset'], (struct.unpack_from('<I', raw, rel['offset'])[0] + delta) & 0xffffffff)
            rels.append((rel['offset'], rel['type'], name))
        return sec['name'], sec['size'], sec['flags'], bytes(raw), rels
    if [normalized(left, s, True) for s in left.sections] != [normalized(right, s, False) for s in right.sections]:
        raise ValueError('Member macro compilation changed complete instructions/data/references')
    def inventory(obj, before):
        result = set()
        for s in obj.symbols.values():
            if s['storage'] == 103 or s['storage'] == 3:
                continue
            n = mapping.get(s['name'], (symbol_key(obj, s), 0))[0] if before else symbol_key(obj, s)
            if before and s['name'] in mapping and (s['section'] or s['value'] or s['storage'] != 2 or s['type']):
                raise ValueError('Legacy member cannot be a defined/COMMON/function object')
            result.add((n, s['section'], s['value'], s['type'], s['storage']))
        return result
    if inventory(left, True) != inventory(right, False):
        raise ValueError('Member macro compilation changed the non-FILE symbol inventory')
    return {'scope': 'Exact whole COFF contributions and physical member references; no linker aliases.'}


def discover_interfaces(sources, root):
    """Find explicit zero aggregate definitions with direct portable view macros.

    This source-build discovery is not acceptance, native identity or a capacity
    inference. A fresh compiled layout and whole-object macro proof are mandatory
    before the generated input can be used by a source linker.
    """
    interfaces = []
    for relative, flags in sources.items():
        source = (root / relative).resolve()
        text = re.sub(r'/\*.*?\*/', '', source.read_text(encoding='utf-8'), flags=re.S)
        definitions = re.findall(r'^\s*([A-Za-z_]\w*)\s+([A-Za-z_]\w*)\s*=\s*\{\s*0\s*\}\s*;', text, re.M)
        includes = re.findall(r'^\s*#\s*include\s+"([^"\n]+)"', text, re.M)
        for typ, variable in definitions:
            for header in [source, *((source.parent / n).resolve() for n in includes)]:
                if not header.is_relative_to((root / 'src').resolve()) or not header.is_file():
                    continue
                try:
                    macros = member_macros(header, '_' + variable)
                except ValueError:
                    continue
                interfaces.append(dict(source=source, header=header, type=typ, symbol='_' + variable,
                                       flags=tuple(flags), macros=macros))
    return interfaces


def build_interfaces(sources, root, compile_source):
    result = []
    for interface in discover_interfaces(sources, root):
        probe, flags = layout_wrapper(interface['source'], interface['header'], interface['type'],
                                      interface['symbol'], interface['flags'], root)
        obj, command = compile_source(probe, list(flags))
        interface['layout'] = compiled_layout(obj, interface['symbol'], interface['header'])
        interface['layout_command'] = command
        result.append(interface)
    return result


def in_place_member_input(source, flags, interface, root):
    """Keep a caller's real header in place; migrate its first member declaration.

    Before the complete type's existing include, an incomplete owner declaration
    and typed character-address views suffice. The first legacy declaration
    becomes the real owner declaration; that legacy declaration is supplied by
    the complete header at its original include. Other externs stay in place.
    Offsets come only from the freshly compiled owner layout. No storage,
    fabricated declarations, function movement or declaration padding is added.
    """
    header, typ = interface['header'], interface['type']
    text = source.read_text(encoding='utf-8')
    include = re.compile(r'^[ \t]*#\s*include\s+"' + re.escape(header.name) + r'"[^\n]*', re.M)
    includes = list(include.finditer(text))
    if not includes:
        return None
    if len(includes) != 1:
        raise ValueError('In-place member input needs one direct complete-owner header include')
    from match import compile_inputs, DEFAULT_TOOLCHAIN
    if header.resolve() not in compile_inputs(source, flags, DEFAULT_TOOLCHAIN):
        raise ValueError('In-place member include does not resolve to the reviewed owner header')
    point = includes[0]
    tag = re.search(r'^\s*typedef\s+(union|struct)\s+' + re.escape(typ) + r'\s*\{',
                    header.read_text(encoding='utf-8'), re.M)
    if tag is None:
        raise ValueError('In-place member input needs the canonical tagged owner type')
    declarations = []
    for declaration in re.finditer(r'(?m)^\s*extern\s+[^;{}]+;', text[:point.start()]):
        names = [n for n in interface['macros'] if re.search(r'\b' + re.escape(n) + r'\b', declaration.group())]
        if not names:
            continue
        if len(names) != 1:
            raise ValueError('In-place member input needs one name per legacy declaration')
        name = names[0]
        shape = re.fullmatch(r'\s*extern\s+([A-Za-z_][\w\s*]*?)\b' + re.escape(name) +
                             r'\s*((?:\[\s*(?:0[xX][0-9a-fA-F]+|[0-9]+)\s*\])*)\s*;', declaration.group())
        if shape is None:
            raise ValueError('Unsupported in-place legacy member declarator')
        base, dimensions = shape.groups()
        path = interface['macros'][name]
        layout = interface['layout']['members'][path]
        cast = base.strip() + (' (*)' + dimensions if dimensions else ' *')
        address = '(unsigned char *)&' + interface['symbol'][1:] + '+' + hex(layout['offset'])
        view = '(*(' + cast + ')(' + address + '))'
        declarations.append(dict(name=name, path=path, declaration=declaration.group().strip(),
                                 start=declaration.start(), end=declaration.end(), expression=view, **layout))
    if not declarations:
        raise ValueError('In-place member input has no early legacy member declarations')
    # Replace storage identity, not declaration count. The first legacy extern
    # still exists in the complete header, and must have the same declarator.
    first = declarations[0]
    if re.sub(r'\s+', '', first['declaration']) not in re.sub(r'\s+', '', header.read_text(encoding='utf-8')):
        raise ValueError('The complete header must supply the migrated legacy declaration')
    forward = '\nextern ' + tag[1] + ' ' + typ + ' ' + interface['symbol'][1:] + ';'
    activation = ''.join('#define ' + d['name'] + ' ' + d['expression'] + '\n' for d in declarations)
    undef = ''.join('#undef ' + d['name'] + '\n' for d in declarations)
    at = declarations[-1]['end']
    text = text[:point.start()] + undef + text[point.start():]
    text = text[:at] + '\n' + activation + text[at:]
    text = text[:first['start']] + forward + text[first['end']:]
    return text, dict(form='in-place-forward-owner-v1',
                      migrated_declaration=first['name'],
                      early_views=[{k: v for k, v in d.items() if k not in ('start', 'end')} for d in declarations])


def compile_member_input(source, flags, original_object, interfaces, root, compile_source, *, compiler_provenance=()):
    """Production compile-renaming, with exact fresh whole-object qualification."""
    original = COFF(original_object)
    undefined = {s['name'] for s in original.symbols.values() if s['storage'] == 2 and not s['section'] and not s['value']}
    active = [i for i in interfaces if undefined & {'_' + n for n in i['macros']}]
    if not active:
        return original_object, None, []
    if len(active) != 1:
        raise ValueError('A source using multiple complete-owner interfaces needs explicit qualification')
    interface = active[0]
    view = {'owner': {'symbol': interface['symbol']},
            'member': {'header': interface['header'].relative_to(root).as_posix()}}
    # caller_wrapper's schema checks use a real member descriptor in strict
    # proofs; source-build adaptation below shares its exact extern removal.
    header = interface['header']
    in_place = in_place_member_input(source, flags, interface, root)
    if in_place is not None:
        text, rewrite = in_place
    else:
        text, rewrite = _hoisted_member_input(source, header, interface['macros'])
    wrapper = _generated(root, 'member-production-', text, source.suffix)
    obj, command = compile_source(wrapper, [*flags, '/I' + str(source.parent), '/WX'])
    check = verify_caller(original_object, obj, view, interface['layout']['members'], root,
                          compiler_provenance=compiler_provenance)
    return obj, command, [dict(header=view['member']['header'], owner=interface['symbol'], check=check,
                               layout=interface['layout'], layout_command=interface['layout_command'],
                               declaration_rewrite=rewrite, compiler_provenance=list(compiler_provenance))]


def _hoisted_member_input(source, header, macros):
    """Legacy input for callers without an existing owner include; exact or fail."""
    text = source.read_text(encoding='utf-8')
    pattern = re.compile(r'(?m)^\s*extern\s+[^;{}]+;')
    def remove(match):
        found = [n for n in macros if re.search(r'\b' + re.escape(n) + r'\b', match.group())]
        if not found:
            return match.group()
        if len(found) != 1 or any(c in match.group() for c in ',(='):
            raise ValueError('Unsupported production member declaration')
        return '\n' * match.group().count('\n')
    text = pattern.sub(remove, text)
    text = ('#define HERC_COMPLETE_OWNER_DECLARATIONS_ONLY 1\n#include "' + header.as_posix() +
            '"\n#undef HERC_COMPLETE_OWNER_DECLARATIONS_ONLY\n#line 1 "' + source.as_posix() + '"\n' + text)
    return text, dict(form='hoisted-header-v1')
