"""Identities of statically linked library functions in HERCULES.EXE and in the engine DLLs.

A *claim* says: the public archive symbol N of the pinned VC5 RTM libraries is at RVA A. It is issued only when

1. PLACEMENT. The complete COFF section that defines N equals the image at exactly the places this module finds by
   scanning all executable bytes with only the relocation fields left out. No game function, ledger row or caller
   operand takes part: names are requested, addresses are found.
2. CLOSURE. Starting from one placement every relocation of every reached section is followed with the linker's
   arithmetic, through code, vtables, RTTI, strings, initialised data, .bss, COMMON and weak externals. Every reached
   section must equal the image byte for byte outside its own relocation fields (a zero section must be loader-zero),
   every symbol and section instance must have one address, sections may not overlap (LINK folds only identical COMDATs),
   imports must be the named (or ordinal) entry of the DLL whose import library defines them, and absolute symbols
   must hold their value. One mismatch refutes the placement.
3. UNIQUENESS BOTH WAYS. Exactly one placement of N survives, and no other public function of the pinned archives
   survives at A (twins such as fread/fwrite or CMapPtrToPtr/CMapPtrToWord differ only in what they reference).

HERCULES.EXE has no base relocations, so the image does not say which words are addresses; the archive does. Each field is
declared by the archive's own COFF relocation table and its value is checked, so a literal cannot pass as an address.
A DLL keeps its base relocations. There the loader fixups that touch a placed section must also be exactly the section's
own DIR32 fields: a missing, extra or shifted fixup refutes the placement.

Open edges. The linker keeps the first copy of a select-any COMDAT, so an inline MFC function that a game object also
emitted may be the game's copy. Such an edge is allowed only for a select-any COMDAT function outside the library block, every edge to that
name must agree, the name is listed in the document, and it can never be claimed. The block plays no other part: it is
never used to choose between placements. The document proves entry identity and extent of library functions, nothing about their callers.
"""
import argparse
import collections
from bisect import bisect_left
import functools
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from library_scan import members, RTM  # noqa: E402

PROFILE = 'vc5-library-closure-v1'
TARGET = 'work/discs/pc_install/HERCULES.EXE'
TARGET_SHA = '587ae2e90fd2d1827dab6a2745340240e500846f974f718278e2a50199769c1d'
BLOCK = (0x10a20, 0x2ddbe)      # import thunks, LIBCMT, NAFXCW, CTL3D32S: everything after the last game object
# module: (original, SHA-256, library block). A document names its module by the original's path.
MODULES = {
    'HERCULES.EXE': (TARGET, TARGET_SHA, BLOCK),
    'ENG1.DLL': ('assets/pc/HERCULES/ENG1.DLL', '01b78ae814892007bb6031b2470f10e09bdd912fdb8d30de9f4cfea7c638f757', (0x464e0, 0x4bedc)),
    'ENG3.DLL': ('assets/pc/HERCULES/ENG3.DLL', 'aefa1147deae55c4cb2290282f5142df00baa49a9cd59f671f7a3ce5b8b7fca7', (0x2a210, 0x31c0c)),
    'TITLE.DLL': ('assets/pc/HERCULES/TITLE.DLL', 'b17a37fb1bd5002c54cedb6dba1509bc1ca2d8483fa9724d8e4ade04fe79188b', (0x1d7b0, 0x20cef)),
}
CODE_LIBS = ('lib/libcmt.lib', 'mfc/lib/nafxcw.lib', 'lib/ctl3d32s.lib')
IMPORT_LIBS = tuple('lib/%s.lib' % n for n in ('kernel32', 'user32', 'gdi32', 'advapi32', 'comdlg32', 'winspool',
                                               'shell32', 'comctl32', 'ddraw', 'dsound', 'winmm'))
DIR32, REL32 = 6, 20
HIGHLOW = 3
CODE, UNINIT, COMDAT, SELECT_ANY = 0x20, 0x80, 0x1000, 2
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


class Refuted(ValueError):
    """The hypothesis contradicts the image."""


class Ambiguous(ValueError):
    """More than one placement or name stays possible."""


Section = collections.namedtuple('Section', 'name data size relocs flags holes any')
Member = collections.namedtuple('Member', 'name symbols sections')


def sample(items, limit=8):
    """Compact receipt of a refutation list: its length, digest and first entries (--check recomputes all of it)."""
    text = json.dumps(items, sort_keys=True, separators=(',', ':'))
    return dict(count=len(items), sha256=sha(text.encode()), first=items[:limit])


def parse(obj):
    """One complete i386 COFF member (None for the archive's non-COFF members); symbols by table index."""
    if obj[:2] != b'\x4c\x01':
        return None
    _, count, _, table, number, optional, _ = struct.unpack_from('<HHIIIHH', obj)
    strings = table + 18 * number

    def text(raw):
        if raw[:4] == b'\0' * 4:
            at = strings + struct.unpack_from('<I', raw, 4)[0]
            return obj[at:obj.index(b'\0', at)].decode('latin1')
        return raw.rstrip(b'\0').decode('latin1')
    symbols, i, selection = {}, 0, {}
    while i < number:
        raw, value, section, kind, storage, aux = struct.unpack_from('<8sIhHBB', obj, table + 18 * i)
        weak = struct.unpack_from('<I', obj, table + 18 * (i + 1))[0] if storage == 105 and aux else None
        symbols[i] = dict(name=text(raw), value=value, section=section, type=kind, storage=storage, weak=weak)
        if storage == 3 and aux and section > 0 and not value:
            selection.setdefault(section, obj[table + 18 * (i + 1) + 14])  # of the section-definition record
        i += 1 + aux
    sections = []
    for k in range(count):
        raw, _, _, size, data, relocs, _, n, _, flags = struct.unpack_from('<8sIIIIIIHHI', obj, 20 + optional + 40 * k)
        entries = [struct.unpack_from('<IIH', obj, relocs + 10 * j) for j in range(n)]
        payload = obj[data:data + size] if data and not flags & UNINIT else b''
        if payload and len(payload) != size:
            raise ValueError('Truncated archive section')
        holes = frozenset(o + j for o, _, _ in entries for j in range(4))
        if payload and holes and max(holes) >= size:
            raise ValueError('Relocation outside its archive section')
        sections.append(Section(text(raw), payload, size, entries, flags, holes,
                                bool(flags & COMDAT) and selection.get(k + 1) == SELECT_ANY))
    return Member(None, symbols, sections)


class Archives:
    """Members and public definitions of the pinned libraries, in link order."""

    def __init__(self, blobs):
        self.members, self.defs, self.imports, self.absolute = {}, collections.defaultdict(list), {}, {}
        self.pins = {name: sha(blob) for name, blob in blobs.items()}
        for lib, blob in blobs.items():
            for i, (name, obj) in enumerate(members(blob)):
                member = parse(obj)
                if member is None:
                    continue
                member = member._replace(name=name)
                self.members[(lib, i)] = member
                for index, s in member.symbols.items():
                    if s['storage'] == 2 and s['section'] == -1 and self.absolute.setdefault(s['name'], s['value']) != s['value']:
                        raise ValueError('Absolute symbol has two values: ' + s['name'])
                    if s['storage'] != 2 or not (s['section'] > 0 or s['section'] == 0 and s['value']):
                        continue
                    if s['name'].startswith('__imp_'):
                        slot = member.sections[s['section'] - 1]
                        word = struct.unpack_from('<I', slot.data, s['value'])[0]
                        self.imports.setdefault(s['name'], set()).add(
                            (name.lower(), word & 0xffff if word & 0x80000000 else self._import_name(member, s)))
                    else:
                        self.defs[s['name']].append((lib, i, index))

    @staticmethod
    def _import_name(member, symbol):
        """IMAGE_IMPORT_BY_NAME that this member's own IAT slot refers to (hint, then the name)."""
        slot = member.sections[symbol['section'] - 1]
        refs = [member.symbols[s] for o, s, _ in slot.relocs if o == symbol['value']]
        if len(refs) != 1 or refs[0]['section'] <= 0:
            raise ValueError('Import library slot has no single name reference')
        data = member.sections[refs[0]['section'] - 1].data
        at = refs[0]['value'] + 2
        return data[at:data.index(b'\0', at)].decode('ascii')

    @classmethod
    def load(cls, root=RTM, names=CODE_LIBS + IMPORT_LIBS):
        return cls({n: (Path(root) / n).read_bytes() for n in names})


class Image:
    """Loaded form of one PE file: file-backed bytes, zero tails, the import table and, if kept, the loader fixups.

    ``fixups`` maps the RVA of every base relocation to its type; None means that the file has none (stripped)."""

    def __init__(self, memory, sections, imports, base, block=BLOCK, fixups=None):
        self.memory, self.sections, self.imports, self.base, self.block = memory, sections, imports, base, block
        self.fixups, self.fixed = fixups, sorted(fixups or ())

    @classmethod
    def load(cls, path, block=BLOCK):
        from pe import PE
        pe = PE(path)
        fixups = None
        if pe.pe.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size:
            fixups = {e.rva: e.type for b in pe.pe.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type}
        memory = bytearray(pe.pe.OPTIONAL_HEADER.SizeOfImage)
        sections = []
        for s in pe.sections:
            at, backed = s['virtual_address'], min(s['virtual_size'], s['raw_size'])
            memory[at:at + backed] = pe.read_rva(at, backed)
            sections.append((at, at + s['virtual_size'], at + backed, bool(s['characteristics'] & 0x20000000)))
        imports = {i.address - pe.image_base: (m.dll.decode().lower(), i.name.decode() if i.name else i.ordinal)
                   for m in pe.pe.DIRECTORY_ENTRY_IMPORT for i in m.imports}
        return cls(bytes(memory), sections, imports, pe.image_base, block, fixups)

    def touching(self, at, size):
        """Loader fixups whose four bytes intersect [at, at + size)."""
        return self.fixed[bisect_left(self.fixed, at - 3):bisect_left(self.fixed, at + size)]

    def fits(self, section, at):
        """Whether one complete archive section can be at RVA ``at``; its relocation fields are not looked at here."""
        end = at + section.size
        home = [s for s in self.sections if s[0] <= at and end <= s[1]]
        if len(home) != 1 or not section.size:
            return False
        _, _, backed, executable = home[0]
        if executable != bool(section.flags & CODE):
            return False
        if not section.data:
            return at >= backed
        if end > backed:
            return False
        native = self.memory[at:end]
        return native == section.data or bool(section.holes) and all(
            a == b for k, (a, b) in enumerate(zip(section.data, native)) if a != b and k not in section.holes)

    def places(self, section):
        """Every RVA of executable code where the section fits."""
        runs, start = [], None
        for k in range(section.size + 1):
            if k < section.size and k not in section.holes:
                start = k if start is None else start
            elif start is not None:
                runs.append((k - start, start))
                start = None
        if not runs:
            raise ValueError('Section without fixed bytes cannot be placed')
        length, start = max(runs)
        key, found = section.data[start:start + length], []
        for lo, _, backed, executable in self.sections:
            if not executable:
                continue
            p = self.memory.find(key, lo, backed)
            while p >= 0:
                if self.fits(section, p - start):
                    found.append(p - start)
                p = self.memory.find(key, p + 1, backed)
        return found


class Closure:
    """All consequences of one set of placements; raises Refuted at the first contradiction."""

    def __init__(self, archives, image):
        self.archives, self.image = archives, image
        self.placed, self.symbols, self.commons, self.open = {}, {}, {}, {}
        self.used_imports, self.fields, self.queue = {}, 0, collections.deque()

    def place(self, key, at, why='placement'):
        lib, i, number = key
        member = self.archives.members[(lib, i)]
        if key in self.placed:
            if self.placed[key] != at:
                raise Refuted('%s section %d is at both %#x and %#x (%s)' % (
                    member.name, number, self.placed[key], at, why))
            return
        if not self.image.fits(member.sections[number - 1], at):
            raise Refuted('%s section %d does not fit at %#x (%s)' % (member.name, number, at, why))
        self.placed[key] = at
        self.queue.append(key)

    def local(self, key, symbol, at, why):
        """A symbol defined in the referring member itself."""
        section = self.archives.members[key[:2]].sections[symbol['section'] - 1]
        base = at - symbol['value']
        if self.replaced(section, symbol, base):
            return self.edge(symbol['name'], at)
        self.place((*key[:2], symbol['section']), base, why)
        if symbol['storage'] == 2:
            self.bind(symbol['name'], at, why)

    def replaced(self, section, symbol, base):
        """The game's own copy of an inline COMDAT function may stand for the archive's copy, outside the block only."""
        lo, hi = self.image.block
        return (section.flags & CODE and section.any and symbol['storage'] == 2 and symbol['type'] & 0x20 and
                symbol['value'] == 0 and not lo <= base < hi and not self.image.fits(section, base) and
                any(s[3] and s[0] <= base < s[2] for s in self.image.sections))

    def edge(self, name, at):
        if self.open.setdefault(name, at) != at:
            raise Refuted('Open COMDAT %s has two addresses' % name)

    def bind(self, name, at, why):
        if self.symbols.setdefault(name, at) != at:
            raise Refuted('%s is at both %#x and %#x (%s)' % (name, self.symbols[name], at, why))

    def external(self, name, at, why):
        if name in self.symbols:
            return self.bind(name, at, why)
        if name in self.open:
            return self.edge(name, at)
        definitions = self.archives.defs.get(name, [])
        if not definitions:
            raise Refuted('No pinned archive defines %s (%s)' % (name, why))
        commons = [d for d in definitions if self.archives.members[d[:2]].symbols[d[2]]['section'] == 0]
        solid = [d for d in definitions if d not in commons]
        for lib, i, index in solid:
            symbol = self.archives.members[(lib, i)].symbols[index]
            section = self.archives.members[(lib, i)].sections[symbol['section'] - 1]
            if self.image.fits(section, at - symbol['value']):
                self.bind(name, at, why)
                return self.place((lib, i, symbol['section']), at - symbol['value'], why)
        for lib, i, index in solid:
            symbol = self.archives.members[(lib, i)].symbols[index]
            if self.replaced(self.archives.members[(lib, i)].sections[symbol['section'] - 1], symbol, at):
                return self.edge(name, at)
        if solid or not commons:
            raise Refuted('No definition of %s fits at %#x (%s)' % (name, at, why))
        size = max(self.archives.members[d[:2]].symbols[d[2]]['value'] for d in commons)
        if not self.image.fits(Section('COMMON', b'', size, [], UNINIT, frozenset(), False), at):
            raise Refuted('COMMON %s is not loader-zero at %#x (%s)' % (name, at, why))
        self.commons[name] = size
        self.bind(name, at, why)

    def run(self):
        memory, base = self.image.memory, self.image.base
        while self.queue:
            key = self.queue.popleft()
            member, at = self.archives.members[key[:2]], self.placed[key]
            section = member.sections[key[2] - 1]
            addresses = set()
            if not section.data:
                self.check_fixups(member, section, at, addresses)
                continue
            for offset, index, kind in section.relocs:
                symbol = member.symbols[index]
                name, why = symbol['name'], '%s+%#x in %s at %#x' % (symbol['name'], offset, member.name, at)
                addend, word = (struct.unpack_from('<I', d, o)[0] for d, o in ((section.data, offset), (memory, at + offset)))
                self.fields += 1
                if symbol['section'] == -1 or symbol['section'] == 0 and name in self.archives.absolute:
                    value = symbol['value'] if symbol['section'] else self.archives.absolute[name]
                    if kind != DIR32 or word != (value + addend) & 0xffffffff:
                        raise Refuted('Absolute symbol value differs: ' + why)
                    continue
                if kind == DIR32:
                    addresses.add(at + offset)
                    dest = (word - addend - base) & 0xffffffff
                elif kind == REL32:
                    dest = (at + offset + 4 + word - addend) & 0xffffffff
                else:
                    raise ValueError('Unsupported archive relocation type')
                if name.startswith('__imp_'):
                    entry = self.image.imports.get(dest)
                    if entry is None or entry not in self.archives.imports.get(name, ()):
                        raise Refuted('Import differs: %s is %s' % (why, entry))
                    self.used_imports[name] = dest
                elif symbol['section'] > 0:
                    self.local(key, symbol, dest, why)
                elif symbol['storage'] == 105:
                    # No library defines the weak vector deleting destructor, so LINK takes the recorded default.
                    default = member.symbols[symbol['weak']]
                    if self.archives.defs.get(name):
                        raise Refuted('Weak external has a real definition: ' + why)
                    if default['section'] > 0:
                        self.local(key, default, dest, why)
                    else:
                        self.external(default['name'], dest, why)
                else:
                    self.external(name, dest, why)
            self.check_fixups(member, section, at, addresses)
        for name, size in self.commons.items():
            if self.image.touching(self.symbols[name], size):
                raise Refuted('COMMON %s carries loader fixups' % name)
        self.disjoint()
        return self

    def check_fixups(self, member, section, at, addresses):
        """In an image that keeps its base relocations they must be exactly the section's own absolute fields."""
        if self.image.fixups is None:
            return
        native = self.image.touching(at, section.size)
        if set(native) != addresses or any(self.image.fixups[f] != HIGHLOW for f in native):
            raise Refuted('Loader fixups of %s at %#x are not its absolute fields' % (member.name, at))

    def disjoint(self):
        spans = [(at, at + self.section(key).size, key) for key, at in self.placed.items()]
        spans += [(self.symbols[n], self.symbols[n] + size, n) for n, size in self.commons.items()]
        spans.sort(key=lambda s: s[:2])
        last = None
        for span in spans:
            if last and span[0] < last[1] and not (span[:2] == last[:2] and self.folded(span[2], last[2])):
                raise Refuted('Placed contributions overlap: %s and %s' % (last[2], span[2]))
            if last is None or span[1] > last[1]:
                last = span

    def folded(self, a, b):
        """Whether LINK may give two complete sections one address: identical COMDATs (repeated or /OPT:ICF), or the
        alternative startup members crt0.obj/wincrt0.obj, whose equal public zero cells are linked only once."""
        if not (isinstance(a, tuple) and isinstance(b, tuple)):
            return False
        x, y = self.section(a), self.section(b)
        if x.data and y.data:
            return bool(x.flags & y.flags & COMDAT) and x.data == y.data and x.holes == y.holes
        return not x.data and not y.data and self.publics(a) == self.publics(b) != set()

    def section(self, key):
        return self.archives.members[key[:2]].sections[key[2] - 1]

    def publics(self, key):
        return {(s['name'], s['value']) for s in self.archives.members[key[:2]].symbols.values()
                if s['section'] == key[2] and s['storage'] == 2}

    def summary(self):
        spots = {(at, self.section(k).size, bool(self.section(k).flags & CODE), bool(self.section(k).data))
                 for k, at in self.placed.items()}
        rows = sorted([self.archives.members[k[:2]].name, k[0], k[1], k[2], at] for k, at in self.placed.items())
        return dict(sections=len(spots), code_bytes=sum(s for _, s, c, _ in spots if c),
                    data_bytes=sum(s for _, s, c, d in spots if d and not c),
                    zero_bytes=sum(s for _, s, _, d in spots if not d) + sum(self.commons.values()),
                    checked_fields=self.fields, imports=len(self.used_imports), open_comdats=sorted(self.open),
                    placements_sha256=sha(json.dumps(rows, separators=(',', ':')).encode()))


class Resolver:
    def __init__(self, archives, image):
        self.archives, self.image = archives, image
        self.code = [(key, member, n) for key, member in archives.members.items()
                     for n, s in enumerate(member.sections, 1) if s.flags & CODE and s.data and len(s.holes) < s.size]
        self.places = functools.lru_cache(None)(lambda key: tuple(
            image.places(archives.members[key[:2]].sections[key[2] - 1])))

    def test(self, key, at):
        """The closure of one placement, or the text of its first contradiction."""
        try:
            closure = Closure(self.archives, self.image)
            closure.place(key, at)
            return closure.run()
        except Refuted as error:
            return str(error)

    def functions(self, member, number):
        return {s['name']: s['value'] for s in member.symbols.values()
                if s['section'] == number and s['storage'] == 2 and s['type'] & 0x20}

    def extent(self, member, number, value):
        """A function ends at the next function of its section, or at the section end."""
        later = [s['value'] for s in member.symbols.values() if s['section'] == number and s['type'] & 0x20 and
                 s['value'] > value]
        return min(later, default=member.sections[number - 1].size) - value

    def resolve(self, name, union=None):
        """One claim. ``union`` (the joint closure of already proved claims) may only break ties between closed
        candidates: it must bind the name itself, and must bind every surviving twin to another address."""
        survivors, refuted, basis = [], [], 'unique closed placement'
        for lib, i, index in self.archives.defs.get(name, []):
            member = self.archives.members[(lib, i)]
            symbol = member.symbols[index]
            if symbol['section'] <= 0 or not member.sections[symbol['section'] - 1].flags & CODE or not symbol['type'] & 0x20:
                continue
            key = (lib, i, symbol['section'])
            for at in self.places(key):
                result = self.test(key, at)
                if isinstance(result, str):
                    refuted.append(dict(rva=at + symbol['value'], member=member.name, reason=result))
                else:
                    survivors.append((key, member, symbol, at, result))
        bound = union.symbols.get(name) if union else None
        if len(survivors) != 1 and bound is not None:
            basis = 'named by a checked relocation of another claimed closure'
            refuted += [dict(rva=x[3] + x[2]['value'], member=x[1].name, reason='bound elsewhere by the joint closure')
                        for x in survivors if x[3] + x[2]['value'] != bound]
            survivors = [x for x in survivors if x[3] + x[2]['value'] == bound]
        if len(survivors) != 1:
            raise Ambiguous('%s has %d closed placements %s' % (name, len(survivors), [x['reason'] for x in refuted][:3]))
        key, member, symbol, at, closure = survivors[0]
        if name in closure.open:
            raise ValueError(name + ' is an open COMDAT and cannot be claimed')
        rva, rivals, aliases = at + symbol['value'], [], []
        for other, omember, number in self.code:
            for oname, value in self.functions(omember, number).items():
                if oname == name:
                    continue
                if (*other, number) == key and value == symbol['value']:
                    aliases.append(oname)
                elif self.image.fits(omember.sections[number - 1], rva - value):
                    result = self.test((*other, number), rva - value)
                    if not isinstance(result, str):
                        if union is None or bound != rva or union.symbols.get(oname, rva) == rva:
                            raise Ambiguous('%s and %s are both closed at %#x' % (name, oname, rva))
                        result = 'bound elsewhere by the joint closure'
                    rivals.append(dict(symbol=oname, member=omember.name, reason=result))
        section = member.sections[key[2] - 1]
        return dict(rva=rva, size=self.extent(member, key[2], symbol['value']), archive=key[0], member=member.name,
                    member_index=key[1], section=key[2], section_rva=at, section_size=section.size,
                    fixed_bytes=section.size - len(section.holes), basis=basis, aliases=sorted(aliases),
                    refuted_placements=sample(refuted), refuted_rivals=sample(rivals), closure=closure.summary()), closure


def certify(archives, image, names):
    """Claims for the requested names plus one closure that holds all of them together."""
    resolver, claims, union, waiting = Resolver(archives, image), {}, Closure(archives, image), []

    def add(name, joint=None):
        claims[name], closure = resolver.resolve(name, joint)
        for key, at in closure.placed.items():
            union.place(key, at, 'claim ' + name)
        union.bind(name, claims[name]['rva'], 'claim')
    for name in sorted(set(names)):
        try:
            add(name)
        except Ambiguous:
            waiting.append(name)
    union.run()
    for name in waiting:
        add(name, union)
    union.fields = 0
    union.queue.extend(union.placed)
    union.run()
    if set(union.open) & set(claims):
        raise ValueError('An open COMDAT cannot be claimed')
    lo, hi = image.block
    covered = set()
    for key, at in union.placed.items():
        if union.section(key).flags & CODE:
            covered.update(range(max(at, lo), min(at + union.section(key).size, hi)))
    return claims, dict(union.summary(), open_comdats={n: a for n, a in sorted(union.open.items())},
                        block=[lo, hi], block_bytes_proved=len(covered))


def document(archives, image, names, target_sha, target=TARGET):
    claims, union = certify(archives, image, names)
    kind = 'relocation-stripped image' if image.fixups is None else 'image, loader fixups included'
    return dict(schema=1, profile=PROFILE, target=target, target_sha256=target_sha,
                archives={'msvc5_rtm/' + n: s for n, s in archives.pins.items()},
                scope='Entry RVA and extent of public library functions in the ' + kind + '; '
                      'see scripts/library_closure.py for the exact rule. No claim about callers or game storage.',
                claims=claims, union=union)


def derive(module, names, root=ROOT, archives=None):
    """A fresh document of one module for exactly these names, from the pinned original and archives."""
    target, digest, block = MODULES[module]
    path = Path(root) / target
    if sha(path.read_bytes()) != digest:
        raise ValueError(module + ' differs from the pinned original')
    return document(archives or Archives.load(), Image.load(path, block), names, digest, target)


def module_of(document):
    module = next((m for m, (target, _, _) in MODULES.items() if target == document.get('target')), None)
    if module is None or document.get('profile') != PROFILE or not document.get('claims'):
        raise ValueError('Not a library closure document')
    return module


def rederived(path, root=ROOT, archives=None):
    """(module, document) of a recorded file after a complete fresh derivation gave the same document."""
    old = json.loads(Path(path).read_bytes())
    module = module_of(old)
    if json.loads(json.dumps(derive(module, list(old['claims']), root, archives))) != old:
        raise ValueError('Library closure document differs from a fresh derivation: %s' % path)
    return module, old


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('names', nargs='*', help='public symbols; with --check the names of the document are used')
    parser.add_argument('--module', choices=sorted(MODULES), default='HERCULES.EXE', help='with --check the document names it')
    parser.add_argument('--check', type=Path, help='recompute this document and require equality')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--original-root', type=Path, default=ROOT)
    args = parser.parse_args()
    old = None
    try:
        if args.check:
            _, old = rederived(args.check, args.original_root)
            print('OK', len(old['claims']), 'claims')
        result = old or derive(args.module, args.names, args.original_root)
    except ValueError as error:
        raise SystemExit(str(error))
    text = json.dumps(result, indent=1, sort_keys=True) + '\n'
    if args.out:
        args.out.write_bytes(text.encode())
    elif old is None:
        print(text)


if __name__ == '__main__':
    main()
