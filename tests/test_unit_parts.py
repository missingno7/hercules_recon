"""Fixture views of reconstructed units (scripts/unit_parts.py): exactly the named definitions, and nothing retyped."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import unit_parts as parts  # noqa: E402

UNIT = '''/* unit { with ; marks */
#include <windows.h>
#include "own.h"
#define PAIR(a) { a, \\
                 a }
typedef struct Slot { long a; char b[2]; } Slot;
extern int g_first;   /* } */
extern void __cdecl leaf(void (*hook)(int));

int __cdecl first(int value)
{
    const char *text = "}{;";
    if (value) { return '}'; }
    return g_first;
}
void __cdecl
second(void (*hook)(int), long n)
{
    leaf(hook);
}
/* @data begin */
int g_first = 1;
char *g_names[2] = {
    "a;", "b}"
};
/* @data end */
Slot g_slots[4] = {0};
'''


class UnitPartTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        for name, text in (('src/pc/u1.c', UNIT), ('src/pc/own.h', ''), ('src/pc/rest.cpp', 'extern "C" {\nint g_rest = 0;\n}\n')):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, 'utf-8')

    def table(self, **items):
        path = self.root / parts.TABLE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(parts={'src/pc/' + k.replace('_c', '.c'): v for k, v in items.items()})), 'utf-8')

    def test_definitions(self):
        functions, cells = parts.definitions(UNIT)
        self.assertEqual((list(functions), list(cells)), (['first', 'second'], ['g_first', 'g_names', 'g_slots']))
        self.assertEqual(list(parts.definitions('extern "C" {\nint g_rest = 0;\nvoid f(void) { }\n}\n')[0]), ['f'])

    def test_a_function_part_keeps_bodies_and_declares_the_others(self):
        self.table(old_c=[dict(file='src/pc/u1.c', functions=['second'])])
        path = parts.part('src/pc/old.c', self.root)
        text = path.read_text('utf-8')
        self.assertEqual(path.name, 'old.c')
        self.assertTrue(path.is_relative_to(self.root / 'build'))
        self.assertIn('int __cdecl first(int value);', text)
        self.assertIn('second(void (*hook)(int), long n)\n{\n    leaf(hook);\n}', text)
        self.assertIn('#include "%s"' % (self.root / 'src/pc/own.h').as_posix(), text)
        self.assertEqual({k: len(v) for k, v in zip('fc', parts.definitions(text))}, dict(f=1, c=0))

    def test_a_cell_above_a_function_stays_declared(self):
        (self.root / 'src/pc/u2.c').write_text('int g_top[2] = {0};\nint first(void) { return g_top[1]; }\nint g_end = 0;\n', 'utf-8')
        self.table(old_c=[dict(file='src/pc/u2.c', functions=['first'])])
        text = parts.part('src/pc/old.c', self.root).read_text('utf-8')
        self.assertIn('extern int g_top[2];\nint first(void) { return g_top[1]; }\n', text)
        self.assertNotIn('g_end', text)

    def test_a_cell_part_declares_what_its_value_names(self):
        (self.root / 'src/pc/u2.c').write_text('extern int g_other;\nextern int g_more;\nint *g_cell = &g_other;\n', 'utf-8')
        self.table(old_c=[dict(file='src/pc/u2.c', cells=['g_cell'])])
        text = parts.part('src/pc/old.c', self.root).read_text('utf-8')
        self.assertIn('extern int g_other;\nint *g_cell = &g_other;\n', text)
        self.assertNotIn('g_more', text)

    def test_a_cell_part_has_its_types_and_no_functions(self):
        self.table(cells_cpp=[dict(file='src/pc/rest.cpp'), dict(file='src/pc/u1.c', cells=['g_slots', 'g_names'])])
        text = parts.part('src/pc/cells.cpp', self.root).read_text('utf-8')
        self.assertIn('typedef struct Slot', text)
        self.assertEqual([list(x) for x in parts.definitions(text)], [[], ['g_rest', 'g_names', 'g_slots']])
        self.assertEqual(text.count('extern "C" {'), 2)

    def test_an_unlisted_path_is_the_canonical_file(self):
        self.assertEqual(parts.part('src/pc/u1.c', self.root), self.root / 'src/pc/u1.c')      # no table at all
        self.table()
        self.assertEqual(parts.part('src/pc/u1.c', self.root), self.root / 'src/pc/u1.c')

    def test_stale_tables_are_refused(self):
        for item, message in ((dict(functions=['gone']), 'does not define gone'), (dict(cells=['gone']), 'does not define gone')):
            self.table(old_c=[dict(item, file='src/pc/u1.c')])
            with self.assertRaisesRegex(ValueError, message):
                parts.part('src/pc/old.c', self.root)

    def test_a_part_has_the_language_of_its_unit(self):
        self.table(old_cpp=[dict(file='src/pc/u1.c', functions=['first'])], cells_c=[dict(file='src/pc/rest.cpp', cells=['g_rest'])])
        path = parts.part('src/pc/old.cpp', self.root)
        self.assertEqual(path.name, 'old.c')
        self.assertNotIn('extern "C"', path.read_text('utf-8'))
        self.table(old_c=[dict(file='src/pc/u1.c', functions=['first']), dict(file='src/pc/rest.cpp')])     # both languages
        path = parts.part('src/pc/old.c', self.root)
        self.assertEqual((path.name, path.read_text('utf-8').count('extern "C" {\n')), ('old.cpp', 2))
        self.table(cells_c=[dict(file='src/pc/rest.cpp', cells=['g_rest'])], cells_cpp=[dict(file='src/pc/rest.cpp', cells=['g_rest'])])
        self.assertIn('extern "C" {\nint g_rest = 0;', parts.part('src/pc/cells.cpp', self.root).read_text('utf-8'))
        path = parts.part('src/pc/cells.c', self.root)      # cells only: the fixture's own language
        self.assertEqual((path.name, 'extern "C"' in path.read_text('utf-8')), ('cells.c', False))

    def test_a_renamed_cell_keeps_the_name_that_fixtures_know(self):
        self.table(old_c=[dict(file='src/pc/u1.c', functions=['first'])], cells_c=[dict(file='src/pc/u1.c', cells=['g_slots'])])
        path = self.root / parts.TABLE
        path.write_text(json.dumps(dict(json.loads(path.read_text('utf-8')), renamed=dict(g_first='g_exe_1000'))), 'utf-8')
        self.assertIn('#define g_first g_exe_1000\n', parts.part('src/pc/old.c', self.root).read_text('utf-8'))
        self.assertNotIn('#define g_first', parts.part('src/pc/cells.c', self.root).read_text('utf-8'))

    def test_a_shared_string_stays_the_literal_of_the_fragment(self):
        (self.root / 'src/pc/u2.c').write_text('extern char g_mode[];     /* "rb" of the file unit */\nchar *mode(void)\n{\n    return g_mode;\n}\n', 'utf-8')
        (self.root / 'src/pc/u3.c').write_text('char *use(void)\n{\n    return 0;\n}\n\nchar g_mode[] = "rb";\n', 'utf-8')
        self.table(old_c=[dict(file='src/pc/u2.c', functions=['mode'])], cells_c=[dict(file='src/pc/u3.c', cells=['g_mode'])])
        path = self.root / parts.TABLE
        path.write_text(json.dumps(dict(json.loads(path.read_text('utf-8')), literals=dict(g_mode='"rb"'))), 'utf-8')
        text = parts.part('src/pc/old.c', self.root).read_text('utf-8')
        self.assertEqual((text.count('g_mode'), text.count('return "rb";')), (0, 1))
        self.assertIn('char g_mode[] = "rb";', parts.part('src/pc/cells.c', self.root).read_text('utf-8'))      # its owner

    def test_every_entry_of_the_repository_table_resolves(self):
        for name, items in parts.table().items():
            with self.subTest(name):
                text = parts.compose(Path(name).name, items, parts.ROOT)
                functions, cells = parts.definitions(text)
                for item in items:
                    self.assertLessEqual(set(item.get('functions', [])), set(functions))
                    self.assertLessEqual(set(item.get('cells', [])), set(cells))


if __name__ == '__main__':
    unittest.main()
