"""Adversarial tests of scripts/library_closure.py on synthetic archives and images, plus the recorded document."""
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import library_closure as lc  # noqa: E402

BASE = 0x400000
CODE, ANY, NODUP, DATA, BSS = 0x60000020, 0x60001020, 0x60001021, 0xc0000040, 0xc0000080


def coff(sections, symbols):
    """sections: (name, bytes|size, flags, [(offset, symbol index, type)]); NODUP is code with selection 1.
    symbols: (name, value, section, type, storage[, weak default])."""
    body, heads, at = b'', b'', 20 + 40 * len(sections)
    for name, data, flags, relocs in sections:
        flags &= ~1
        raw = b'' if isinstance(data, int) else data
        size = data if isinstance(data, int) else len(data)
        table = b''.join(struct.pack('<IIH', *r) for r in relocs)
        heads += struct.pack('<8sIIIIIIHHI', name, 0, 0, size, at + len(body) if raw else 0,
                             at + len(body) + len(raw) if relocs else 0, 0, len(relocs), 0, flags)
        body += raw + table
    table, strings = b'', b''
    rows = [(n.decode(), 0, k, 0, 3, None) for k, (n, _, _, _) in enumerate(sections, 1)]
    for k, row in enumerate(rows, 1):
        size = sections[k - 1][1] if isinstance(sections[k - 1][1], int) else len(sections[k - 1][1])
        selection = 1 if sections[k - 1][2] & 1 else 2 if sections[k - 1][2] & 0x1000 else 0
        table += struct.pack('<8sIhHBB', row[0].encode(), 0, k, 0, 3, 1) + struct.pack('<IHHIHBxxx', size, 0, 0, 0, 0, selection)
    for s in symbols:
        long = struct.pack('<II', 0, 4 + len(strings))
        strings += s[0].encode() + b'\0'
        weak = s[5] if len(s) > 5 else None
        table += long + struct.pack('<IhHBB', s[1], s[2], s[3], s[4], 1 if weak is not None else 0)
        if weak is not None:
            table += struct.pack('<IIxxxxxxxxxx', weak, 1)
    return (struct.pack('<HHIIIHH', 0x14c, len(sections), 0, at + len(body), len(table) // 18, 0, 0) + heads + body +
            table + struct.pack('<I', 4 + len(strings)) + strings)


def archive(*objects):
    out = b'!<arch>\n'
    for name, obj in objects:
        out += name.encode().ljust(16) + b'0'.ljust(32) + str(len(obj)).encode().ljust(10) + b'`\n' + obj + b'\n' * (len(obj) & 1)
    return out


def first(sections):
    """Index of the first user symbol: every section symbol has one auxiliary record."""
    return 2 * len(sections)


def member(name, code, relocs=(), externals=(), flags=CODE, extra=(), symbols=()):
    """One function ``name`` in section 1; relocs are (offset, k, type) with k counting name, externals, symbols."""
    sections = [(b'.text', code, flags, [])] + list(extra)
    f = first(sections)
    sections[0] = (b'.text', code, flags, [(o, f + k, t) for o, k, t in relocs])
    table = [(name, 0, 1, 0x20, 2)] + [(e, 0, 0, 0x20, 2) for e in externals] + list(symbols)
    return coff(sections, table)


CALLER = bytes.fromhex('5589e5e8000000008be55dc3')            # call rel32 at 4
LEAF_A = bytes.fromhex('b801000000c39090')
LEAF_B = bytes.fromhex('b802000000c39090')
LOAD = bytes.fromhex('5356a1000000005e5bc39090')              # mov eax, [abs] at 3


class Build:
    """A tiny image: .text 0x1000..0x2000, .data 0x2000..0x2100 file-backed and zero up to 0x3000."""

    def __init__(self, block=(0x1100, 0x2000)):
        self.memory, self.imports, self.block = bytearray(b'\xcc' * 0x1000 + b'\xcc' * 0x1000 + b'\x11' * 0x100 + bytes(0xf00)), {}, block
        self.fixups = None      # a stripped image; a dict {rva: type} stands for a DLL

    def put(self, at, code, *fields):
        self.memory[at:at + len(code)] = code
        for offset, dest, kind in fields:
            word = dest - (at + offset + 4) if kind == 20 else BASE + dest
            struct.pack_into('<I', self.memory, at + offset, word & 0xffffffff)
        return self

    def image(self):
        return lc.Image(bytes(self.memory), [(0x1000, 0x2000, 0x2000, True), (0x2000, 0x3000, 0x2100, False)],
                        self.imports, BASE, self.block, self.fixups)

    def certify(self, blobs, *names):
        return lc.certify(lc.Archives(blobs), self.image(), names)


def pair():
    """caller -> leaf, with a caller twin that only differs in its callee."""
    return {'l': archive(('one', member('_one', CALLER, [(4, 1, 20)], ['_a'])), ('two', member('_two', CALLER, [(4, 1, 20)], ['_b'])),
                         ('a', member('_a', LEAF_A)), ('b', member('_b', LEAF_B)))}


class ClosureTests(unittest.TestCase):
    def test_twins_are_separated_by_what_they_call(self):
        build = Build().put(0x1100, CALLER, (4, 0x1200, 20)).put(0x1200, LEAF_A).put(0x1300, LEAF_B)
        claims, union = build.certify(pair(), '_one', '_a')
        self.assertEqual((claims['_one']['rva'], claims['_one']['size']), (0x1100, 12))
        self.assertEqual(claims['_one']['refuted_rivals']['first'][0]['symbol'], '_two')
        self.assertEqual((union['sections'], union['checked_fields']), (2, 1))
        with self.assertRaises(lc.Ambiguous):
            build.certify(pair(), '_two')

    def test_one_changed_callee_byte_refutes_the_caller(self):
        build = Build().put(0x1100, CALLER, (4, 0x1200, 20)).put(0x1200, LEAF_A)
        build.memory[0x1201] ^= 0xff
        with self.assertRaises(ValueError):
            build.certify(pair(), '_one')

    def test_field_that_points_into_the_callee_is_refuted(self):
        with self.assertRaises(ValueError):
            Build().put(0x1100, CALLER, (4, 0x1201, 20)).put(0x1200, LEAF_A).certify(pair(), '_one')

    def test_changed_opcode_is_not_a_placement(self):
        code = b'\x56' + CALLER[1:]
        with self.assertRaises(ValueError):
            Build().put(0x1100, code, (4, 0x1200, 20)).put(0x1200, LEAF_A).certify(pair(), '_one')

    def test_two_closed_placements_are_refused(self):
        build = Build().put(0x1100, LEAF_A).put(0x1200, LEAF_A)
        with self.assertRaises(lc.Ambiguous):
            build.certify(pair(), '_a')

    def test_two_names_with_equal_closures_are_refused(self):
        blobs = {'l': archive(('a', member('_a', LEAF_A)), ('c', member('_c', LEAF_A)))}
        with self.assertRaises(lc.Ambiguous):
            Build().put(0x1100, LEAF_A).certify(blobs, '_a')

    def test_joint_closure_breaks_a_tie_only_when_it_names_both(self):
        other = bytes.fromhex('e80000000031c0c3')
        blobs = {'l': archive(('m', member('_move', LEAF_A)), ('c', member('_copy', LEAF_A)),
                              ('x', member('_x', CALLER, [(4, 1, 20)], ['_move'])),
                              ('y', member('_y', other, [(1, 1, 20)], ['_copy'])))}
        build = Build().put(0x1100, LEAF_A).put(0x1180, LEAF_A).put(0x1200, CALLER, (4, 0x1100, 20)).put(
            0x1300, other, (1, 0x1180, 20))
        claims, _ = build.certify(blobs, '_x', '_y', '_move')
        self.assertEqual(claims['_move']['rva'], 0x1100)
        self.assertTrue(claims['_move']['basis'].startswith('named by'))
        with self.assertRaises(lc.Ambiguous):
            build.certify(blobs, '_x', '_move')      # nothing says where the twin is
        with self.assertRaises(lc.Ambiguous):
            build.certify(blobs, '_move')

    def test_undefined_symbol_is_refused(self):
        blobs = {'l': archive(('one', member('_one', CALLER, [(4, 1, 20)], ['_missing'])))}
        with self.assertRaises(ValueError):
            Build().put(0x1100, CALLER, (4, 0x1200, 20)).put(0x1200, LEAF_A).certify(blobs, '_one')

    def test_absolute_symbol_value_is_checked(self):
        blobs = {'l': archive(('f', member('_f', LOAD, [(3, 1, 6)], ['_abs'])),
                              ('v', coff([(b'.text', LEAF_B, CODE, [])], [('_abs', 0, -1, 0, 2)])))}
        good = Build().put(0x1100, LOAD)
        self.assertEqual(good.certify(blobs, '_f')[0]['_f']['rva'], 0x1100)
        with self.assertRaises(ValueError):
            Build().put(0x1100, LOAD, (3, 0x2000, 6)).certify(blobs, '_f')

    def test_common_must_be_loader_zero_and_disjoint(self):
        blobs = {'l': archive(('f', coff([(b'.text', LOAD, CODE, [(3, 3, 6)])],
                                         [('_f', 0, 1, 0x20, 2), ('_cell', 4, 0, 0, 2)])))}
        self.assertEqual(Build().put(0x1100, LOAD, (3, 0x2200, 6)).certify(blobs, '_f')[1]['zero_bytes'], 4)
        for bad in (0x20fe, 0x2ffe, 0x1200):       # file-backed, past the section, executable
            with self.assertRaises(ValueError):
                Build().put(0x1100, LOAD, (3, bad, 6)).certify(blobs, '_f')

    def test_initialised_data_is_compared(self):
        def blobs(value):
            return {'l': archive(('f', coff([(b'.text', LOAD, CODE, [(3, 5, 6)]), (b'.data', value, DATA, [])],
                                            [('_f', 0, 1, 0x20, 2), ('_v', 0, 2, 0, 2)])))}
        build = Build().put(0x2010, b'12345678').put(0x1100, LOAD, (3, 0x2010, 6))
        self.assertEqual(build.certify(blobs(b'12345678'), '_f')[1]['data_bytes'], 8)
        with self.assertRaises(ValueError):
            build.certify(blobs(b'12345679'), '_f')

    def test_one_section_has_one_address(self):
        code = bytes.fromhex('a100000000a10000000090c3')
        blobs = {'l': archive(('f', coff([(b'.text', code, CODE, [(1, 5, 6), (6, 5, 6)]), (b'.bss', 8, BSS, [])],
                                         [('_f', 0, 1, 0x20, 2), ('_v', 0, 2, 0, 3)])))}
        Build().put(0x1100, code, (1, 0x2200, 6), (6, 0x2200, 6)).certify(blobs, '_f')
        with self.assertRaises(ValueError):
            Build().put(0x1100, code, (1, 0x2200, 6), (6, 0x2210, 6)).certify(blobs, '_f')

    def test_overlapping_cells_are_refused(self):
        code = bytes.fromhex('a100000000a10000000090c3')
        blobs = {'l': archive(('f', coff([(b'.text', code, CODE, [(1, 5, 6), (6, 6, 6)]), (b'.bss', 8, BSS, [])],
                                         [('_f', 0, 1, 0x20, 2), ('_v', 0, 2, 0, 3), ('_c', 8, 0, 0, 2)])))}
        Build().put(0x1100, code, (1, 0x2200, 6), (6, 0x2208, 6)).certify(blobs, '_f')
        with self.assertRaises(ValueError):
            Build().put(0x1100, code, (1, 0x2200, 6), (6, 0x2204, 6)).certify(blobs, '_f')

    def open_blobs(self, flags):
        return {'l': archive(('f', member('_f', CALLER, [(4, 1, 20)], ['_inline'])), ('i', member('_inline', LEAF_A, flags=flags)))}

    def test_open_comdat_only_outside_the_block_and_never_claimed(self):
        build = Build().put(0x1100, CALLER, (4, 0x1010, 20)).put(0x1010, LEAF_B)
        _, union = build.certify(self.open_blobs(ANY), '_f')
        self.assertEqual(union['open_comdats'], {'_inline': 0x1010})
        with self.assertRaises(ValueError):
            build.certify(self.open_blobs(ANY), '_inline')
        with self.assertRaises(ValueError):
            build.certify(self.open_blobs(CODE), '_f')           # an ordinary section cannot be replaced
        with self.assertRaises(ValueError):
            build.certify(self.open_blobs(NODUP), '_f')          # nor a no-duplicates COMDAT
        inside = Build().put(0x1100, CALLER, (4, 0x1200, 20)).put(0x1200, LEAF_B)
        with self.assertRaises(ValueError):
            inside.certify(self.open_blobs(ANY), '_f')

    def test_only_identical_comdats_fold(self):
        code = bytes.fromhex('e800000000e800000000c390')

        def blobs(second, flags):
            return {'l': archive(('f', member('_f', code, [(1, 1, 20), (6, 2, 20)], ['_a', '_b'])),
                                 ('a', member('_a', LEAF_A, flags=flags)), ('b', member('_b', second, flags=flags)))}
        build = Build().put(0x1100, code, (1, 0x1200, 20), (6, 0x1200, 20)).put(0x1200, LEAF_A)
        build.certify(blobs(LEAF_A, ANY), '_f')
        for bad in (blobs(LEAF_A, CODE), blobs(LEAF_B, ANY)):
            with self.assertRaises(ValueError):
                build.certify(bad, '_f')

    def test_weak_external_takes_its_recorded_default(self):
        def blobs(*more):
            return {'l': archive(('f', coff([(b'.text', CALLER, CODE, [(4, 4, 20)])],
                                            [('_f', 0, 1, 0x20, 2), ('_g', 0, 0, 0x20, 2), ('_weak', 0, 0, 0x20, 105, 3)])),
                                 ('g', member('_g', LEAF_A)), *more)}
        build = Build().put(0x1100, CALLER, (4, 0x1200, 20)).put(0x1200, LEAF_A)
        build.certify(blobs(), '_f')
        with self.assertRaises(ValueError):
            build.certify(blobs(('w', member('_weak', LEAF_B))), '_f')

    def test_import_name_and_dll_must_agree(self):
        call = bytes.fromhex('5650ff150000000090905ec3')         # call [abs] at 4
        slot = coff([(b'.idata$5', bytes(4), DATA, [(0, 5, 7)]), (b'.idata$6', b'\x05\0Beep\0\0', DATA, [])],
                    [('__imp__Beep@8', 0, 1, 0, 2), ('hint', 0, 2, 0, 3)])
        ordinal = coff([(b'.idata$5', struct.pack('<I', 0x80000001), DATA, [])], [('__imp__Beep@8', 0, 1, 0, 2)])
        caller = member('_f', call, [(4, 1, 6)], ['__imp__Beep@8'])
        for stub, entry, good in ((slot, ('kernel32.dll', 'Beep'), True), (slot, ('kernel32.dll', 'Sleep'), False),
                                  (slot, ('user32.dll', 'Beep'), False), (ordinal, ('kernel32.dll', 1), True),
                                  (ordinal, ('kernel32.dll', 2), False), (slot, None, False)):
            build = Build().put(0x1100, call, (4, 0x2080, 6))
            if entry:
                build.imports[0x2080] = entry
            blobs = {'l': archive(('f', caller), ('KERNEL32.dll', stub))}
            if good:
                self.assertEqual(build.certify(blobs, '_f')[1]['imports'], 1)
            else:
                with self.assertRaises(ValueError):
                    build.certify(blobs, '_f')

    def test_function_extent_ends_at_the_next_function(self):
        obj = coff([(b'.text', LEAF_A + LEAF_B, CODE, [])], [('_a', 0, 1, 0x20, 2), ('_b', 8, 1, 0x20, 2)])
        claims, _ = Build().put(0x1100, LEAF_A + LEAF_B).certify({'l': archive(('ab', obj))}, '_a', '_b')
        self.assertEqual([(claims[n]['rva'], claims[n]['size']) for n in ('_a', '_b')], [(0x1100, 8), (0x1108, 8)])

    def test_kept_loader_fixups_must_be_the_absolute_fields(self):
        blobs = {'l': archive(('r', member('_r', LOAD, [(3, 1, 6)], ['_v'])),
                              ('v', coff([(b'.bss', 8, 0xc0000080, [])], [('_v', 0, 1, 0, 2)])))}

        def build(fixups):
            made = Build().put(0x1100, LOAD, (3, 0x2200, 6))
            made.fixups = fixups
            return made.certify(blobs, '_r')
        self.assertEqual(build(None)[0]['_r']['rva'], 0x1100)                       # stripped image: nothing to compare
        self.assertEqual(build({0x1103: 3, 0x10fc: 3, 0x110c: 3})[0]['_r']['rva'], 0x1100)     # neighbours do not touch it
        for wrong in ({}, {0x1104: 3}, {0x1103: 3, 0x1109: 3}, {0x1103: 3, 0x10fd: 3}, {0x1103: 2},
                      {0x1103: 3, 0x2200: 3}, {0x1103: 3, 0x2207: 3}):
            with self.assertRaises(ValueError, msg=str(wrong)):
                build(wrong)

    def test_common_with_a_loader_fixup_is_refuted(self):
        blobs = {'l': archive(('r', member('_r', LOAD, [(3, 1, 6)], symbols=[('_v', 4, 0, 0, 2)])))}
        for fixups, good in (({0x1103: 3}, True), ({0x1103: 3, 0x2202: 3}, False)):
            made = Build().put(0x1100, LOAD, (3, 0x2200, 6))
            made.fixups = fixups
            if good:
                self.assertEqual(made.certify(blobs, '_r')[0]['_r']['rva'], 0x1100)
            else:
                with self.assertRaises(ValueError):
                    made.certify(blobs, '_r')

    def test_malformed_members_are_errors(self):
        good = member('_a', LEAF_A)
        with self.assertRaises(ValueError):
            lc.parse(coff([(b'.text', LEAF_A, CODE, [(6, 2, 20)])], [('_a', 0, 1, 0x20, 2)]))   # field crosses the end
        self.assertIsNone(lc.parse(b'/\0' + good))


DOCUMENT = ROOT / 'evidence/velocity_y_refsx_library_closure.json'


class RecordedDocument(unittest.TestCase):
    def test_recorded_claims_are_derived_again(self):
        image = ROOT / lc.TARGET
        if not DOCUMENT.exists() or not image.exists() or not lc.RTM.exists():
            self.skipTest('needs the original executable, the pinned toolchain and the recorded document')
        old = json.loads(DOCUMENT.read_bytes())
        self.assertEqual(lc.sha(image.read_bytes()), lc.TARGET_SHA)
        archives, loaded = lc.Archives.load(), lc.Image.load(image)
        self.assertEqual(json.loads(json.dumps(lc.document(archives, loaded, list(old['claims']), lc.TARGET_SHA))), old)
        # The four byte-equal forwarders that stopped the 2026-10-27 audit: only one of them reaches the real _free.
        delete = old['claims']['??3@YAXPAX@Z']
        self.assertEqual((delete['rva'], delete['refuted_placements']['count']), (0x11b00, 3))
        # One flipped original byte below a claim refutes it.
        broken = bytearray(loaded.memory)
        broken[old['claims']['_free']['rva'] + 1] ^= 1
        bad = lc.Image(bytes(broken), loaded.sections, loaded.imports, loaded.base)
        with self.assertRaises(ValueError):
            lc.Resolver(archives, bad).resolve('??3@YAXPAX@Z')


class ModuleDocuments(unittest.TestCase):
    """The DLL documents are small enough to be derived again here; HERCULES.EXE has its own test above."""

    def test_recorded_dll_claims_are_derived_again(self):
        for name in ('eng1', 'eng3', 'title'):
            path = ROOT / ('evidence/library_closure_%s.json' % name)
            if not (ROOT / lc.MODULES[name.upper() + '.DLL'][0]).exists() or not lc.RTM.exists():
                self.skipTest('needs the original modules and the pinned toolchain')
            module, document = lc.rederived(path, ROOT)
            self.assertEqual(module, name.upper() + '.DLL')
            self.assertFalse(document['union']['open_comdats'])

    def test_one_moved_loader_fixup_refutes_a_dll_claim(self):
        target, _, block = lc.MODULES['ENG1.DLL']
        if not (ROOT / target).exists() or not lc.RTM.exists():
            self.skipTest('needs the original module and the pinned toolchain')
        image, archives = lc.Image.load(ROOT / target, block), lc.Archives.load()
        placed = lc.Resolver(archives, image).resolve('_sprintf')[1].placed
        inside = next(f for key, at in placed.items() for f in image.touching(at, archives.members[key[:2]].sections[key[2] - 1].size))
        moved = {f + (f == inside): kind for f, kind in image.fixups.items()}
        broken = lc.Image(image.memory, image.sections, image.imports, image.base, block, moved)
        with self.assertRaises(ValueError):
            lc.certify(archives, broken, ['_sprintf'])


if __name__ == '__main__':
    unittest.main()
