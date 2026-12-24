"""Strict verification guard regressions and old/new failure differential."""
from pathlib import Path
import subprocess
import ast
import inspect
import sys
import types
import struct
import os
import json
from unittest.mock import patch
import unittest
from unittest.mock import Mock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / 'scripts'))
sys.path.insert(0, str(PROJECT_ROOT / 'tests'))
import match
import pe as pe_module
import test_relocated_acceptance as fixture_module
import test_matching as match_fixture
import test_zero_storage as zero_fixture
import zero_storage
import masked
import indexed_masked
import indexed_zero_storage
from verification_hashes import HashPool


def pristine_pe_module():
    source = subprocess.check_output(
        ['git', 'show', 'HEAD:scripts/pe.py'], cwd=PROJECT_ROOT, text=True)
    module = types.ModuleType('_fastverify_pristine_pe')
    module.__file__ = str(PROJECT_ROOT / 'scripts/pe.py@HEAD')
    exec(compile(source, module.__file__, 'exec'), module.__dict__)
    return module


def pristine_match_module():
    """Load HEAD's verifier without touching the checkout or importing a second tree."""
    source = subprocess.check_output(
        ['git', 'show', 'HEAD:scripts/match.py'], cwd=PROJECT_ROOT, text=True)
    module = types.ModuleType('_fastverify_pristine_match')
    module.__file__ = str(PROJECT_ROOT / 'scripts/match.py@HEAD')
    exec(compile(source, module.__file__, 'exec'), module.__dict__)
    return module


class FastVerifyGuardTests(unittest.TestCase):
    def make_accepted_fixture(self):
        fixture = fixture_module.RelocatedAcceptanceTests(methodName='runTest')
        fixture.setUp()
        candidate = fixture.add_relocated_candidate('alpha', 0x1000, 0x1100)
        fixture.write_state([candidate])
        fixture.promote(['alpha'])
        fixture.compiler.reset_mock()
        return fixture, fixture.accepted_row('alpha')

    def verify_with_mutation(self, verifier, fixture, accepted, category):
        paths = {
            'source': fixture.root / accepted['source'],
            'header': fixture.header,
            'evidence': fixture.reference_note,
            'target': fixture.root / accepted['target'],
            'manifest': fixture.root / 'toolchains/manifest.json',
        }
        path = paths[category]
        before = path.read_bytes()
        verifier.ROOT = fixture.root
        tool_verifier = Mock(return_value='synthetic-vc5')
        tool_verifier.cache_clear = Mock()
        verifier.verify_toolchain = tool_verifier
        real_compile = fixture.compile_fixture
        changed = False

        def compile_and_mutate(source, flags, toolchain=verifier.DEFAULT_TOOLCHAIN):
            nonlocal changed
            result = real_compile(source, flags, toolchain)
            if not changed:
                path.write_bytes(before + b'\nchanged during compile\n')
                changed = True
            return result

        verifier.compile_source = compile_and_mutate
        try:
            with self.assertRaises(ValueError) as raised:
                verifier.verify_rows([accepted], fixture.root / 'synthetic-toolchain')
            self.assertTrue(changed)
            return type(raised.exception).__name__, str(raised.exception)
        finally:
            path.write_bytes(before)

    def test_all_five_mutations_match_pristine_refusal(self):
        pristine = pristine_match_module()
        self.assertEqual(inspect.signature(match.verify_rows), inspect.signature(pristine.verify_rows))
        fixture, accepted = self.make_accepted_fixture()
        try:
            for category in ('source', 'header', 'evidence', 'target', 'manifest'):
                with self.subTest(category=category):
                    # Each run starts from byte-identical inputs and mutates at the same
                    # point (immediately after the pinned compiler returns).
                    old_result = self.verify_with_mutation(pristine, fixture, accepted, category)
                    new_result = self.verify_with_mutation(match, fixture, accepted, category)
                    self.assertEqual(new_result, old_result)
                    prefix = {
                        'source': 'Compile inputs changed during verification: ',
                        'header': 'Compile inputs changed during verification: ',
                        'evidence': 'Independent reference input changed during verification: ',
                        'target': 'Target hash mismatch or mutation: ',
                        'manifest': 'Toolchain manifest changed during verification',
                    }[category]
                    self.assertEqual(new_result[0], 'ValueError')
                    self.assertTrue(new_result[1].startswith(prefix))
        finally:
            fixture.doCleanups()

    def test_wrong_byte_result_matches_pristine_pe_and_match(self):
        fixture = match_fixture.MatchingGateTests(methodName='runTest')
        fixture.setUp()
        try:
            data = bytearray(fixture.target.read_bytes())
            data[0x400] ^= 0x01
            fixture.target.write_bytes(data)
            old_pe = pristine_pe_module()
            old_match = pristine_match_module()
            old_match.PE = old_pe.PE
            old_result = old_match.compare(fixture.obj, '_sample', fixture.target, 0x1000, len(match_fixture.CODE))
            match.PE = pe_module.PE
            new_result = match.compare(fixture.obj, '_sample', fixture.target, 0x1000, len(match_fixture.CODE))
            self.assertEqual(new_result, old_result)
            self.assertFalse(new_result['exact'])
        finally:
            fixture.doCleanups()

    def test_wrong_anchor_and_fixup_storage_refusals_match_pristine_pe(self):
        old_pe = pristine_pe_module()
        fixture = zero_fixture.ZeroStorageTests(methodName='runTest')
        fixture.setUp()
        try:
            identity = dict(fixture.record['identity'])
            identity['sha256'] = '0' * 64
            old_anchor = str(self.native_error(old_pe, fixture, identity))
            new_anchor = str(self.native_error(__import__('pe'), fixture, identity))
            self.assertEqual(new_anchor, old_anchor)
            self.assertIn('identity instruction hash changed', new_anchor)

            image = bytearray(fixture.target.read_bytes())
            struct.pack_into('<I', image, 0x98 + 96 + 5 * 8 + 4, 24)
            struct.pack_into('<IIHH', image, 0x80c, 0x2000, 12, 0x3200, 0)
            fixture.target.write_bytes(image)
            old_fixup = self.native_error(old_pe, fixture, fixture.record['identity'])
            new_fixup = self.native_error(__import__('pe'), fixture, fixture.record['identity'])
            self.assertEqual((type(new_fixup), str(new_fixup)), (type(old_fixup), str(old_fixup)))
            self.assertIn('original loader fixup', str(new_fixup))
        finally:
            fixture.doCleanups()

    def test_base_relocation_index_keeps_duplicates_padding_and_original_query_order(self):
        fixture = match_fixture.MatchingGateTests(methodName='runTest')
        fixture.setUp()
        try:
            data = bytearray(fixture.target.read_bytes())
            # Original block order deliberately differs from RVA sort order and
            # includes ABSOLUTE padding plus duplicate HIGHLOW entries.
            struct.pack_into('<II', data, 0x98 + 96 + 5 * 8, 0x3000, 36)
            struct.pack_into('<IIHH', data, 0x800, 0x3000, 12, 0x3200, 0)
            struct.pack_into('<IIHH', data, 0x80c, 0x3000, 12, 0x3200, 0)
            struct.pack_into('<IIHH', data, 0x818, 0x1000, 12, 0x3000, 0)
            fixture.target.write_bytes(data)
            pe_module._PARSES.clear()

            image = pe_module.PE(fixture.target)
            self.assertEqual(image.base_relocations,
                             ((0x1000, 0), (0x1000, 3), (0x3000, 0),
                              (0x3000, 0), (0x3200, 3), (0x3200, 3)))
            self.assertEqual(image.relocations_in(0x1000, 0x3300),
                             ((0x3200, 3), (0x3200, 3), (0x1000, 3)))
            self.assertEqual(image.relocations_in(0x3200, 0x3201),
                             ((0x3200, 3), (0x3200, 3)))
            self.assertEqual(image.relocations_in(0x3201, 0x4000), ())
            with self.assertRaises(TypeError):
                image.base_relocations[0] = (1, 1)
            self.assertEqual(pe_module.PE(fixture.target).base_relocations,
                             image.base_relocations)
        finally:
            pe_module._PARSES.clear()
            fixture.doCleanups()


    def test_eager_pe_sequences_keep_primitive_and_mixed_values(self):
        facts = pe_module._freeze_parse([1, 'text', None, b'bytes', [2, 3]])
        view = pe_module._consumer_view(facts, b'')
        self.assertEqual(list(view[:4]), [1, 'text', None, b'bytes'])
        self.assertEqual(list(view[4]), [2, 3])

    @unittest.skipUnless(os.name == 'nt', 'Windows junction identity regression')
    def test_memoized_confinement_is_checked_again_even_when_bytes_match(self):
        import _winapi
        directory = match_fixture.workspace_temporary_directory('fast-path-guard-')
        root = Path(directory.name)
        origin, kept = root / 'provenance', root / 'kept'
        origin.mkdir()
        note = origin / 'note.txt'
        note.write_bytes(b'identical bytes across replacement')
        bindings = root / 'bindings.json'
        bindings.write_text(json.dumps({'schema': 1,
            'evidence_files': {'provenance/note.txt': match.digest(note.read_bytes())},
            'functions': {'sample': {'symbols': {}}}}), encoding='utf8')
        try:
            with patch.object(match, 'ROOT', root):
                snapshot = match.ReferenceSnapshot()
                snapshot.read('bindings.json', {'id': 'sample'})
                self.assertTrue(origin.resolve().is_relative_to(root.resolve()))
                self.assertTrue(kept.resolve().is_relative_to(root.resolve()))
                origin.rename(kept)
                _winapi.CreateJunction(str(kept), str(origin))
                self.assertEqual(match.digest(note.read_bytes()), next(h for p, h in snapshot.files.items() if p.name == 'note.txt'))
                with self.assertRaisesRegex(ValueError, 'through a link'):
                    snapshot.assert_unchanged()
        finally:
            if origin.is_dir() and kept.is_dir():
                origin.rmdir()
            directory.cleanup()

    def test_hash_pool_rereads_each_guard_and_reuses_workers_after_zip(self):
        fixture = match_fixture.MatchingGateTests(methodName='runTest')
        fixture.setUp()
        try:
            paths = [fixture.target] * 128
            before = match.digest(fixture.target.read_bytes())
            with HashPool() as pool:
                self.assertEqual(list(zip(paths, pool.hashes(paths))), [(fixture.target, before)] * 128)
                workers = tuple(pool._workers)
                self.assertEqual(len(workers), 7)
                fixture.target.write_bytes(b'changed even with unchanged path')
                after = match.digest(fixture.target.read_bytes())
                self.assertEqual(list(zip(paths, pool.hashes(paths))), [(fixture.target, after)] * 128)
                self.assertEqual(tuple(pool._workers), workers)
            self.assertTrue(all(worker.poll() is not None for worker in workers))
        finally:
            fixture.doCleanups()

    def test_hash_pool_preserves_earlier_mismatch_before_later_read_error(self):
        fixture = match_fixture.MatchingGateTests(methodName='runTest')
        fixture.setUp()
        try:
            missing = fixture.target.with_name('missing.dll')
            paths = [fixture.target] * 128
            paths[1] = missing
            workers = ()
            with self.assertRaisesRegex(ValueError, 'earlier mismatch'):
                with HashPool() as pool:
                    for actual in pool.hashes(paths):
                        workers = tuple(pool._workers)
                        self.assertEqual(actual, match.digest(fixture.target.read_bytes()))
                        raise ValueError('earlier mismatch')
            self.assertTrue(all(worker.poll() is not None for worker in workers))
            with HashPool() as pool:
                with self.assertRaises(FileNotFoundError) as error:
                    list(pool.hashes(paths))
                self.assertEqual(error.exception.filename, str(missing))
        finally:
            fixture.doCleanups()

    @staticmethod
    def function_ast(source, name):
        if isinstance(source, Path):
            source = source.read_text(encoding='utf-8')
        tree = ast.parse(source)
        return next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == name)

    def test_indexed_sources_are_exact_prescribed_transformations(self):
        masked_source = Path(PROJECT_ROOT / 'scripts/masked.py').read_text(encoding='utf-8')
        indexed_source = Path(PROJECT_ROOT / 'scripts/indexed_masked.py').read_text(encoding='utf-8')
        old_import = 'from zero_storage import verify_common, verify_zero_section, verify_native'
        new_import = ('from zero_storage import verify_common, verify_zero_section\n'
                      '            from indexed_zero_storage import verify_native')
        old_loop = ("        native_relocs = [(e.rva - rva, e.type) for block in getattr(pe.pe, 'DIRECTORY_ENTRY_BASERELOC', [])\n"
                    "                         for e in block.entries if e.type and rva - 3 <= e.rva < rva + size]")
        new_loop = "        native_relocs = [(at - rva, kind) for at, kind in pe.relocations_in(rva - 3, rva + size)]"
        self.assertIn(old_import, masked_source)
        self.assertIn(old_loop, masked_source)
        transformed_masked = masked_source.replace(old_import, new_import).replace(old_loop, new_loop)
        self.assertEqual(ast.dump(self.function_ast(indexed_source, 'relocated_compare'), include_attributes=False),
                         ast.dump(self.function_ast(transformed_masked, 'relocated_compare'), include_attributes=False))

        zero_source = Path(PROJECT_ROOT / 'scripts/zero_storage.py').read_text(encoding='utf-8')
        indexed_zero_source = Path(PROJECT_ROOT / 'scripts/indexed_zero_storage.py').read_text(encoding='utf-8')
        old_storage = ("    relocations = [entry for block in getattr(pe.pe, 'DIRECTORY_ENTRY_BASERELOC', [])\n"
                       "                   for entry in block.entries if entry.type]\n"
                       "    if any(entry.rva < end and rva < entry.rva + 4 for entry in relocations):")
        new_storage = ("    relocations = pe.relocations_in(rva - 3, end)\n"
                       "    if any(at < end and rva < at + 4 for at, kind in relocations):")
        old_identity = "[(e.rva, e.type) for e in relocations if e.rva < field + 4 and field < e.rva + 4]"
        new_identity = "[(at, kind) for at, kind in pe.relocations_in(field - 3, field + 4)]"
        self.assertIn(old_storage, zero_source)
        self.assertIn(old_identity, zero_source)
        transformed_zero = zero_source.replace(old_storage, new_storage).replace(old_identity, new_identity)
        self.assertEqual(ast.dump(self.function_ast(indexed_zero_source, 'verify_native'), include_attributes=False),
                         ast.dump(self.function_ast(transformed_zero, 'verify_native'), include_attributes=False))

    def test_indexed_comparator_matches_pinned_comparator_and_refusals(self):
        fixture = zero_fixture.ZeroStorageTests(methodName='runTest')
        fixture.setUp()
        try:
            def run(comparator):
                return comparator(fixture.caller, '_sample', fixture.target, 0x1000, 6,
                    {'symbols': {'_cell': fixture.record}}, storage_owners={'_cell': fixture.owner})

            self.assertEqual(run(indexed_masked.relocated_compare), run(masked.relocated_compare))
            wrong_anchor = dict(fixture.record)
            wrong_anchor['identity'] = dict(fixture.record['identity'], sha256='0' * 64)
            fixture.record = wrong_anchor
            def outcome(comparator):
                try:
                    return ('result', run(comparator))
                except ValueError as error:
                    return ('refusal', type(error).__name__, str(error))
            self.assertEqual(outcome(indexed_masked.relocated_compare), outcome(masked.relocated_compare))

            fixture.record = dict(wrong_anchor)
            fixture.record['identity'] = dict(wrong_anchor['identity'])
            fixture.record['identity']['sha256'] = zero_fixture.hashlib.sha256(
                fixture.target.read_bytes()[0x500:0x505]).hexdigest()
            data = bytearray(fixture.target.read_bytes())
            struct.pack_into('<I', data, 0x98 + 96 + 5 * 8 + 4, 24)
            struct.pack_into('<IIHH', data, 0x80c, 0x2000, 12, 0x3200, 0)
            fixture.target.write_bytes(data)
            self.assertEqual(outcome(indexed_masked.relocated_compare), outcome(masked.relocated_compare))
        finally:
            fixture.doCleanups()

    @staticmethod
    def native_error(pe_module, fixture, identity):
        try:
            zero_storage.verify_native(pe_module.PE(fixture.target), 0x2200, 4, identity, 0x1000, 6)
        except ValueError as error:
            return error
        raise AssertionError('Expected native storage refusal')

    def test_wrong_pin_refusal_matches_pristine_match(self):
        pristine = pristine_match_module()
        fixture, accepted = self.make_accepted_fixture()
        try:
            fixture.reference_note.write_bytes(b'wrong pinned evidence bytes\n')
            old_result = self.pin_error(pristine, fixture, accepted)
            new_result = self.pin_error(match, fixture, accepted)
            self.assertEqual(new_result, old_result)
            self.assertIn('Independent reference evidence changed', new_result[1])
        finally:
            fixture.doCleanups()

    def test_malformed_pin_values_keep_the_baseline_refusal(self):
        fixture, accepted = self.make_accepted_fixture()
        pristine = pristine_match_module()
        try:
            path = fixture.root / accepted['proof']['bindings_path']
            original = json.loads(path.read_text(encoding='utf8'))
            for invalid in ([], {}, 0, None):
                document = json.loads(json.dumps(original))
                document['evidence_files'][next(iter(document['evidence_files']))] = invalid
                path.write_text(json.dumps(document), encoding='utf8')
                with self.subTest(value=invalid):
                    self.assertEqual(self.pin_error(match, fixture, accepted),
                                     self.pin_error(pristine, fixture, accepted))
        finally:
            fixture.doCleanups()

    @staticmethod
    def pin_error(verifier, fixture, accepted):
        verifier.ROOT = fixture.root
        tool_verifier = Mock(return_value='synthetic-vc5')
        tool_verifier.cache_clear = Mock()
        verifier.verify_toolchain = tool_verifier
        try:
            verifier.verify_rows([accepted], fixture.root / 'synthetic-toolchain')
        except ValueError as error:
            return type(error).__name__, str(error)
        raise AssertionError('Expected wrong evidence pin refusal')


if __name__ == '__main__':
    unittest.main()
